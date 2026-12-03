"""Quasi-steady force and root-load screen for the actual R01 membrane outline."""

import itertools
import json
import math
from pathlib import Path

import numpy as np


CONTROL = Path(__file__).resolve().parent
DESIGN = CONTROL.parent / "design-r01.json"
G = 9.80665
SERVO_SPEED = math.radians(60 / 0.07)
SERVO_TORQUE = 2.10 * .0980665
# Sensitivity polars, not measured fits: CL gain, zero-incidence and broadside CD.
POLARS = {"conservative": (.80, .12, 1.95), "reference": (1.05, .085, 1.70),
          "optimistic": (1.35, .055, 1.45)}
SPEEDS = (0., 1., 1.5, 2., 2.5, 3., 3.5)
BODY_CDA_M2 = .0012  # placeholder, includes fuselage and exposed hardware
BODY_INDUCED_E = .72  # rough finite-wing drag correction


def section_areas(poly_mm, count):
    points = np.asarray(poly_mm) / 1000.
    end = float(np.max(points[:, 0]))
    dr = end / count
    r = (np.arange(count) + .5) * dr
    lengths = []
    for radius in r:
        hits = []
        for a, b in zip(points, np.roll(points, -1, axis=0)):
            if min(a[0], b[0]) <= radius < max(a[0], b[0]):
                hits.append(a[1] + (radius - a[0]) * (b[1] - a[1]) / (b[0] - a[0]))
        hits.sort()
        if len(hits) % 2 or not hits:
            raise ValueError(f"Invalid section at {radius} m")
        lengths.append(sum(hi - lo for lo, hi in zip(hits[::2], hits[1::2])))
    return r, np.array(lengths) * dr, end


def material_inertia(data, r, d_area):
    membrane_density = 1418.
    membrane_thickness = 12e-6
    carbon_density = 1500.
    film_mass = float(np.sum(d_area)) * membrane_density * membrane_thickness
    film_inertia = float(np.sum(r**2 * d_area)) * membrane_density * membrane_thickness
    rod_mass = rod_inertia = 0.
    for _, diameter, raw_a, raw_b in data["rods_mm"]:
        a, b = np.asarray(raw_a) / 1000, np.asarray(raw_b) / 1000
        mass = carbon_density * math.pi * (diameter / 2000.)**2 * math.dist(a, b)
        rod_mass += mass
        rod_inertia += mass * (a[0]**2 + a[0] * b[0] + b[0]**2) / 3.
    other_mass = .0032 - film_mass - rod_mass
    assert other_mass > 0
    return {"nominal_film_g": film_mass * 1000, "nominal_rods_g": rod_mass * 1000,
            "film_rod_inertia_kgm2": film_inertia + rod_inertia,
            "wing_inertia_if_reserve_near_root_kgm2":
                film_inertia + rod_inertia + other_mass * .035**2,
            "prior_3p2g_at_160mm_inertia_kgm2": .0032 * .16**2}


def profiles(r, da, span, rho, ar, U, f, half_angle, dihedral, n=192):
    phase = 2 * math.pi * np.arange(n) / n
    t = phase[:, None]
    stroke = math.radians(dihedral) + math.radians(half_angle) * np.sin(t)
    omega = math.tau * f * math.radians(half_angle) * np.cos(t)
    accel = -(math.tau * f)**2 * math.radians(half_angle) * np.sin(t)
    w = omega * r[None, :]
    airspeed = np.hypot(U, w)
    safe_v = np.maximum(airspeed, 1e-12)
    incident_flow = np.arctan2(w, U)
    q = .5 * rho * airspeed**2 * da[None, :]
    return (r[None, :], r[None, :] / span, t, np.cos(stroke), omega, accel,
            incident_flow, q, U / safe_v, w / safe_v, ar)


def evaluate(profile, polar, bias, twist_tip, lag, inertia, rho, U):
    r, relative_r, t, z_proj, omega, accel, flow, q, u_hat, t_hat, ar = profile
    cl_gain, cd_zero, cd_broad = polar
    # Prescribed spanwise twist proxy. Its actual amplitude/phase are unknown.
    pitch = math.radians(bias) + math.radians(twist_tip) * relative_r * np.cos(t - math.radians(lag))
    alpha = pitch - flow
    cl = cl_gain * np.sin(2 * alpha)
    cd = cd_zero + cd_broad * np.sin(alpha)**2 + cl**2 / (math.pi * BODY_INDUCED_E * ar)
    lift = q * cl
    drag = q * cd
    force_x = -lift * t_hat - drag * u_hat
    force_t = lift * u_hat - drag * t_hat
    z = 2 * float(np.mean(np.sum(force_t * z_proj, axis=1)))
    x = 2 * float(np.mean(np.sum(force_x, axis=1))) - .5 * rho * U**2 * BODY_CDA_M2
    demand = inertia * accel[:, 0] - np.sum(r * force_t, axis=1)
    omega = omega[:, 0]
    motor = demand * omega > 0.
    available = SERVO_TORQUE * np.where(motor, np.maximum(0, 1 - abs(omega) / SERVO_SPEED), 1.)
    work = 2 * float(np.mean(np.maximum(0, demand * omega)))
    return {"vertical_N": z, "net_forward_N": x, "peak_root_torque_Nm": float(np.max(abs(demand))),
            "drive_limit_fraction": float(np.mean(abs(demand) > available)),
            "positive_mech_power_both_W": work}


def relaxed_force_outer_screen(profile, goal):
    # Each strip/instant can choose its own arbitrary attack angle independently.
    # Induced/body drag and motor limit omitted, favoring the design.
    _, _, _, z_proj, _, _, _, q, u_hat, t_hat, _ = profile
    alpha = np.radians(np.linspace(-45, 45, 91))
    cl = 1.15 * np.sin(2 * alpha)
    cd = .035 + 1.8 * np.sin(alpha)**2
    z = (q * z_proj)[..., None] * (u_hat[..., None] * cl - t_hat[..., None] * cd)
    x = q[..., None] * (-t_hat[..., None] * cl - u_hat[..., None] * cd)

    def both_force(field):
        return 2 * float(np.mean(np.sum(np.max(field, axis=2), axis=1)))

    max_z = both_force(z)
    max_x_bound = None
    if max_z >= goal:
        # For lambda >= 0, max(Fx + lambda*Fz) - lambda*goal bounds
        # Fx of all choices meeting Fz>=goal on this discretized angle grid.
        max_x_bound = min(both_force(x + lam * z) - lam * goal
                          for lam in (0., *np.geomspace(.025, 24, 42)))
    return {"max_vertical_ignoring_forward_N": max_z,
            "forward_upper_bound_if_meeting_vertical_goal_N": max_x_bound}


def main():
    data = json.loads(DESIGN.read_text())
    calc = data["calculations"]
    target = calc["weight_plus_20pct_N"]
    rho, ar = calc["air_density_assumed_kg_m3"], calc["aspect_ratio"]
    r, da, span = section_areas(data["outline_outboard_and_aft_mm"], 96)
    one_side = calc["total_area_m2"] / 2
    assert abs(float(np.sum(da)) / one_side - 1) < .001
    inertias = material_inertia(data, r, da)
    base_j = inertias["wing_inertia_if_reserve_near_root_kgm2"]
    conservative_j = inertias["prior_3p2g_at_160mm_inertia_kgm2"]
    sweep = []
    for hz, amplitude, dihedral in ((2.5, 32, 0), (2.5, 40, 0), (2.5, 40, 25),
                                    (2.5, 50, 25), (3, 45, 25)):
        for name, polar in POLARS.items():
            for speed in SPEEDS:
                p = profiles(r, da, span, rho, ar, speed, hz, amplitude, dihedral)
                options = []
                for bias, twist, lag in itertools.product((0, 5, 10, 15, 20), (0, 10, 20, 30, 40), (0, 30, 60)):
                    values = evaluate(p, polar, bias, twist, lag, base_j, rho, speed)
                    options.append({"bias_deg": bias, "tip_twist_amplitude_deg": twist, "lag_deg": lag, **values})
                valid = [o for o in options if o["net_forward_N"] >= 0 and o["drive_limit_fraction"] == 0]
                peak = max(valid, key=lambda o: o["vertical_N"], default=None)
                # Both gross force and simultaneous force/drive condition are reported.
                row = {
                    "freq_hz": hz, "half_stroke_deg": amplitude, "mean_dihedral_deg": dihedral,
                    "hypothetical_polar": name, "prescribed_forward_speed_m_s": speed,
                    "most_vertical_of_all": max(options, key=lambda o: o["vertical_N"]),
                    "best_with_nonnegative_net_forward_and_no_speed_torque_clip": peak,
                    "feasible_cases_at_1p2_weight_in_model": sum(o["vertical_N"] >= target for o in valid),
                }
                if peak:
                    worst = evaluate(p, polar, peak["bias_deg"], peak["tip_twist_amplitude_deg"], peak["lag_deg"],
                                     conservative_j, rho, speed)
                    row["same_candidate_with_inertia_at_160mm"] = worst
                sweep.append(row)
    check_profile = profiles(r, da, span, rho, ar, 2., 2.5, 40, 0)
    even = evaluate(check_profile, POLARS["reference"], 0, 20, 0, base_j, rho, 2.)
    assert abs(even["vertical_N"]) < 1e-12
    refined = profiles(*section_areas(data["outline_outboard_and_aft_mm"], 192), rho, ar, 2., 2.5, 40, 0, 384)
    coarse_z = evaluate(check_profile, POLARS["reference"], 15, 20, 30, base_j, rho, 2.)["vertical_N"]
    fine_z = evaluate(refined, POLARS["reference"], 15, 20, 30, base_j, rho, 2.)["vertical_N"]
    assert abs(coarse_z - fine_z) < .002
    relaxed = [{"assumed_U_m_s": U, **relaxed_force_outer_screen(
                    profiles(r, da, span, rho, ar, U, 2.5, 40, 0, 96), target)}
               for U in (2., 2.5, 3., 3.5, 4.)]
    result = {
        "physical_flight": "UNVERIFIED",
        "interpretation": "Prescribed motion, twist, airspeed and polars. Feasible cases are only model candidates.",
        "limitations": "No deformation solution, rotation or wake forces, startup, pitching equilibrium, stability, temperature or battery.",
        "target_mass_g": calc["mass_budget_g"], "vertical_goal_N": target,
        "total_discretized_area_m2": float(2 * np.sum(da)), "material_inertia": inertias,
        "source_for_method": "https://arxiv.org/html/2302.09602v2",
        "polar_parameters_are_illustrative": POLARS,
        "assumed_body_drag_area_m2": BODY_CDA_M2, "assumed_span_efficiency": BODY_INDUCED_E,
        "numerical_check_vertical_delta_N": abs(coarse_z - fine_z),
        "force_outer_screen": relaxed,
        "conditions": sweep,
    }
    (CONTROL / "wing-aero-result-r01.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(f"{len(sweep)} conditions × 75 twist settings. Area {2 * np.sum(da):.6f} m², goal {target:.3f} N.")
    for row in sweep:
        if (row["freq_hz"], row["half_stroke_deg"], row["mean_dihedral_deg"],
                row["hypothetical_polar"]) != (2.5, 40, 0, "reference"):
            continue
        v = row["prescribed_forward_speed_m_s"]
        best = row["best_with_nonnegative_net_forward_and_no_speed_torque_clip"]
        print(v, "best matched" if best else "no matched candidate", best, "max vertical",
              round(row["most_vertical_of_all"]["vertical_N"], 4))


if __name__ == "__main__":
    main()
