"""Fixed-body, two-rocker/four-panel dynamic screening for the R02 wing."""

import argparse
import csv
from dataclasses import asdict, dataclass
import hashlib
from itertools import chain
import json
import math
from pathlib import Path
import sys

import numpy as np


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DESIGN_DIR = REPO / "output/butterfly-v3-flight/first-prototype-r01"
DESIGN = DESIGN_DIR / "four-wing-r02.json"
EXACT = REPO / "verification/2026-11-17-r02/wing/r02-wing-verification.json"
sys.path.insert(0, str(DESIGN_DIR / "control"))
from wing_aero_screen import BODY_CDA_M2, BODY_INDUCED_E, POLARS, section_areas


GRAVITY = 9.80665
RHO = 1.17
WEIGHT = 0.035 * GRAVITY
INITIAL_RAMP_S = 0.4
SECONDS = 3
ANALYSIS_START_S = 1
TRACE_HZ = 200
PANELS = ("fore", "hind")
CHANNELS = ("L_root", "LF", "LH", "R_root", "RF", "RH")
RATINGS = {6.0: (0.08, 1.80), 7.4: (0.07, 2.10), 8.4: (0.06, 2.40)}


@dataclass(frozen=True)
class Case:
    name: str
    rail_v: float = 7.4
    airspeed_m_s: float = 2.5
    polar: str = "reference"
    frequency_hz: float = 2.5
    left_amplitude_deg: float = 40.
    right_amplitude_deg: float = 40.
    modal_scale: float = 1.
    drive_scale: float = 1.
    jam_right: bool = False


CASES = [
    Case("reference"), Case("optimistic", polar="optimistic"),
    Case("low_rail_derated", rail_v=6., drive_scale=0.75),
    Case("still_air", airspeed_m_s=0.), Case("soft_wings", modal_scale=0.65),
    Case("faster", frequency_hz=3.), Case("differential", right_amplitude_deg=30.),
    Case("right_stop", jam_right=True), Case("conservative", polar="conservative"),
]


def first_area_moment(polygon):
    points = np.asarray(polygon) * .001
    pairs = zip(points, np.roll(points, -1, axis=0))
    return abs(sum((first[0] + second[0]) * (first[0] * second[1] - second[0] * first[1])
                   for first, second in pairs)) / 6


class Model:
    def __init__(self, cases, count):
        self.cases = cases
        design = json.loads(DESIGN.read_text())
        geometry = json.loads(EXACT.read_text())["four_panel_geometry"]
        radii, areas, relative, moments, inertias = [], [], [], [], []
        for key in PANELS:
            panel = design["panels"][key]
            radius, area, span = section_areas(panel["outline_outboard_aft_mm"], count)
            radii.append(radius)
            areas.append(area)
            relative.append(radius / span)
            moment = first_area_moment(panel["outline_outboard_aft_mm"]) * 1418 * 12e-6
            for _, diameter, start, end in panel["rods_mm"]:
                rod_mass = 1500 * math.pi * (diameter / 2000)**2 * math.dist(start, end) * .001
                moment += rod_mass * (start[0] + end[0]) / 2000
            moments.append(moment)
            inertias.append(geometry["panels"][key]["film_and_rods_inertia_kg_m2"])
        remainder = .0032 - geometry["side_film_and_rods_g"] * .001
        self.panel_inertia = np.array(inertias)
        self.root_inertia = remainder * .035**2
        self.root_g = GRAVITY * remainder * .035
        self.panel_g = GRAVITY * np.array(moments)
        side_inertia = self.root_inertia + sum(inertias)
        assert abs(side_inertia - geometry["side_inertia_with_hardware_assumption_kg_m2"]) < 1e-12
        self.radius = np.array(radii)
        self.area = np.array(areas)
        self.fraction = np.array(relative)
        self.bias = np.deg2rad([10., 15.])[:, None]
        self.aspect = .6**2 / design["four_panels_total_area_m2"]
        self.stream = np.array([case.airspeed_m_s for case in cases])[:, None, None, None]
        self.polar = [np.array([POLARS[case.polar][index] for case in cases])[:, None, None, None]
                      for index in range(3)]
        self.drive_rate = np.array([case.frequency_hz * math.tau for case in cases])[:, None]
        self.amp = np.deg2rad([(case.left_amplitude_deg, case.right_amplitude_deg) for case in cases])
        self.speed_limit = np.array([case.drive_scale * math.pi / 3 / RATINGS[case.rail_v][0]
                                     for case in cases])[:, None]
        self.torque_limit = np.array([case.drive_scale * RATINGS[case.rail_v][1] * .0980665
                                      for case in cases])[:, None]
        natural = (np.array([case.modal_scale for case in cases])[:, None, None]
                   * np.array([10., 8.]) * math.tau)
        self.stiffness = self.panel_inertia * natural**2
        self.damping = 2 * .25 * self.panel_inertia * natural
        self.drive_kp = side_inertia * (math.tau * 10)**2
        self.drive_kd = 2 * .8 * side_inertia * (math.tau * 10)
        self.stop = np.array([(False, case.jam_right) for case in cases])

    def aero(self, angle, speed):
        tangent_speed = speed[..., None] * self.radius
        combined = np.hypot(self.stream, tangent_speed)
        ref_speed = np.deg2rad(40.) * self.drive_rate[:, :, None]
        twist = np.clip(speed / ref_speed, -1., 1.)[..., None] * self.fraction * np.deg2rad(30.)
        alpha = self.bias + twist - np.arctan2(tangent_speed, self.stream)
        gain, cd_zero, cd_broad = self.polar
        lift = gain * np.sin(2 * alpha)
        drag = cd_zero + cd_broad * np.sin(alpha)**2 + lift**2 / (math.pi * BODY_INDUCED_E * self.aspect)
        scale = .5 * RHO * self.area * combined
        tangent = scale * (lift * self.stream - drag * tangent_speed)
        forward = scale * (-lift * tangent_speed - drag * self.stream)
        return ((tangent * self.radius).sum(axis=-1), tangent.sum(axis=-1) * np.cos(angle),
                forward.sum(axis=-1))

    def rhs(self, clock, state, observe=False, *, target=None):
        angle, speed = state
        root, panel = angle[..., 0], angle[..., 1:]
        root_speed, panel_speed = speed[..., 0], speed[..., 1:]
        if target is None:
            target = self.amp * np.sin(self.drive_rate * clock) * min(clock / INITIAL_RAMP_S, 1.)
        demand = self.drive_kp * (target - root) - self.drive_kd * root_speed
        available = self.torque_limit * np.where(demand * root_speed > 0,
                    np.maximum(0, 1 - abs(root_speed) / self.speed_limit), 1.)
        drive = np.clip(demand, -available, available)
        elastic = self.stiffness * (root[..., None] - panel) + self.damping * (root_speed[..., None] - panel_speed)
        penetration = root - np.deg2rad(12.)
        stop_torque = np.where(self.stop & (penetration > 0), np.maximum(0., .9 * penetration + .001 * root_speed), 0.)
        air_moment, vertical, forward = self.aero(panel, panel_speed)
        elapsed = np.empty_like(state)
        elapsed[0] = speed
        elapsed[1, ..., 0] = (drive - elastic.sum(axis=-1) - self.root_g * np.cos(root) - stop_torque) / self.root_inertia
        elapsed[1, ..., 1:] = (elastic + air_moment - self.panel_g * np.cos(panel)) / self.panel_inertia
        if not observe:
            return elapsed
        forward_total = forward.sum(axis=(1, 2)) - .5 * RHO * self.stream[:, 0, 0, 0]**2 * BODY_CDA_M2
        return dict(target=target, angle=angle, speed=speed, drive=drive, limit=available,
                    clipped=abs(drive - demand) > 1e-10, stop=stop_torque,
                    fz_panel=vertical, fz=vertical.sum(axis=(1, 2)), fx=forward_total)


def simulate(cases, count, step_us):
    model = Model(cases, count)
    state = np.zeros((2, len(cases), 2, 3))
    dt = step_us * 1e-6
    cadence = round(1 / TRACE_HZ / dt)
    steps = round(SECONDS / dt)
    assert abs(dt * cadence - 1 / TRACE_HZ) < 1e-12
    recording = {}
    for step in range(steps + 1):
        clock = step * dt
        if step % cadence == 0:
            frame = model.rhs(clock, state, True)
            for name, item in frame.items():
                recording.setdefault(name, []).append(item.copy())
        if step < steps:
            midpoint = state + .5 * dt * model.rhs(clock, state)
            state += dt * model.rhs(clock + .5 * dt, midpoint)
    arrays = {name: np.array(rows) for name, rows in recording.items()}
    if not all(np.isfinite(item).all() for item in arrays.values()):
        raise ArithmeticError("Nonfinite integration state")
    return arrays


def metrics(cases, data):
    window = slice(ANALYSIS_START_S * TRACE_HZ, SECONDS * TRACE_HZ)
    rows = []
    for index, case in enumerate(cases):
        angles = np.rad2deg(data["angle"][window, index])
        vertical = float(data["fz"][window, index].mean())
        forward = float(data["fx"][window, index].mean())
        row = dict(case=case.name)
        row.update({key + "_half_pkpk_deg": float(value)
                    for key, value in zip(CHANNELS, (np.ptp(angles, axis=0) / 2).flatten())})
        row.update(mean_Fz_N=vertical, mean_net_Fx_N=forward,
                   force_weight_ratio=vertical / WEIGHT, net_vertical_deficit_N=WEIGHT - vertical,
                   mean_positive_shaft_W=float(np.maximum(0., data["drive"][window, index] *
                       data["speed"][window, index, :, 0]).sum(axis=1).mean()),
                   L_peak_drive_Nm=float(abs(data["drive"][window, index, 0]).max()),
                   R_peak_drive_Nm=float(abs(data["drive"][window, index, 1]).max()),
                   R_root_tracking_RMS_deg=float(np.sqrt(np.mean((np.rad2deg(
                       data["target"][window, index, 1]) - angles[:, 1, 0])**2))),
                   R_saturation_fraction=float(np.mean(data["clipped"][window, index, 1])),
                   R_stop_peak_reaction_Nm=float(np.max(data["stop"][window, index, 1])),
                   R_stop_contact_fraction=float(np.mean(data["stop"][window, index, 1] > 0)),
                   R_fore_hind_peak_separation_deg=float(abs(angles[:, 1, 1] - angles[:, 1, 2]).max()),
                   force_screen_1p2W_and_Fx=bool(vertical >= 1.2 * WEIGHT and forward >= 0))
        rows.append(row)
    return rows


def trace_rows(cases, data):
    for index, case in enumerate(cases):
        for frame in range(SECONDS * TRACE_HZ + 1):
            row = dict(case=case.name, time_s=frame / TRACE_HZ)
            for side, key in enumerate(("L", "R")):
                row[key + "_target_deg"] = math.degrees(data["target"][frame, index, side])
            row.update({key + "_deg": value for key, value in zip(CHANNELS,
                        np.rad2deg(data["angle"][frame, index]).flatten())})
            row.update({key + "_deg_s": value for key, value in zip(CHANNELS,
                        np.rad2deg(data["speed"][frame, index]).flatten())})
            row.update({key + "_Fz_N": value for key, value in zip(("LF", "LH", "RF", "RH"),
                        data["fz_panel"][frame, index].flatten())})
            row.update(Fz_N=data["fz"][frame, index], net_Fx_N=data["fx"][frame, index],
                       L_drive_Nm=data["drive"][frame, index, 0], R_drive_Nm=data["drive"][frame, index, 1],
                       R_stop_Nm=data["stop"][frame, index, 1])
            yield row


def write_csv(path, rows):
    iterator = iter(rows)
    first = next(iterator)
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        for row in chain((first,), iterator):
            writer.writerow({key: format(value, ".9g") if isinstance(value, (float, np.floating)) else value for key, value in row.items()})


def prescribed_benchmark():
    case = Case("rigid_reference", polar="optimistic")
    model = Model([case], 160)
    phase = np.arange(384) / 384 * math.tau
    forces = []
    for instant in phase:
        angle = np.full((1, 2, 2), np.deg2rad(40.) * math.sin(instant))
        speed = np.full_like(angle, np.deg2rad(40.) * math.tau * case.frequency_hz * math.cos(instant))
        _, vertical, forward = model.aero(angle, speed)
        forces.append((vertical.sum(), forward.sum() - .5 * RHO * case.airspeed_m_s**2 * BODY_CDA_M2))
    value = np.mean(forces, axis=0)
    baseline = json.loads(EXACT.read_text())["aerodynamic_screen"]["refined_grid_160x384"]["best"]["best_with_thrust_and_drive"]
    diffs = value - np.array([baseline["force_z_N"], baseline["net_force_x_N"]])
    assert abs(diffs).max() < 1e-10
    return dict(prescribed_mean_Fz_N=value[0], prescribed_mean_net_Fx_N=value[1], max_abs_error_N=float(abs(diffs).max()))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    benchmark = prescribed_benchmark()
    base = simulate(CASES, 24, 125)
    rows = metrics(CASES, base)
    refined = metrics(CASES, simulate(CASES, 48, 62.5))
    convergence = []
    for first, second in zip(rows, refined):
        convergence.append(dict(case=first["case"], coarse_Fz_N=first["mean_Fz_N"], refined_Fz_N=second["mean_Fz_N"],
                delta_Fz_N=second["mean_Fz_N"] - first["mean_Fz_N"],
                delta_net_Fx_N=second["mean_net_Fx_N"] - first["mean_net_Fx_N"],
                max_abs_panel_amp_delta_deg=max(abs(second[key+"_half_pkpk_deg"] - first[key+"_half_pkpk_deg"]) for key in ("LF","LH","RF","RH")),
                same_force_screen=first["force_screen_1p2W_and_Fx"] == second["force_screen_1p2W_and_Fx"]))
    assert all(abs(row["delta_Fz_N"]) < .002 and abs(row["delta_net_Fx_N"]) < .002
               and row["max_abs_panel_amp_delta_deg"] < .5 and row["same_force_screen"] for row in convergence)
    assert np.max(abs(base["angle"][:, 0, 0] - base["angle"][:, 0, 1])) < 1e-10
    assert abs(base["fz"] - base["fz_panel"].sum(axis=(2,3))).max() < 1e-12
    assert (abs(base["drive"]) <= base["limit"] + 1e-12).all()
    assert rows[7]["R_stop_contact_fraction"] > .05 and rows[7]["R_root_half_pkpk_deg"] < rows[0]["R_root_half_pkpk_deg"] - 3
    assert all(row["R_stop_contact_fraction"] == 0 for row in rows if row["case"] != "right_stop")
    assert np.max(abs(base["angle"][:, 0, 0] - base["angle"][:, 7, 0])) < 1e-10
    assert rows[6]["RF_half_pkpk_deg"] < rows[6]["LF_half_pkpk_deg"] - 3.
    assert abs(rows[0]["mean_Fz_N"] - rows[1]["mean_Fz_N"]) > .01
    assert abs(rows[0]["R_fore_hind_peak_separation_deg"]) > .1
    write_csv(out / "trace.csv", trace_rows(CASES, base))
    write_csv(out / "cases.csv", rows)
    write_csv(out / "convergence.csv", convergence)
    summary = dict(status="MODELED_ONLY", hardware_trials=0, free_flight_simulated=False,
            software=dict(python=sys.version.split()[0], numpy=np.__version__),
            inputs_sha256={str(path.relative_to(REPO)):hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in (DESIGN, EXACT, DESIGN_DIR / "control/wing_aero_screen.py")},
            source_anchor="4b3bd4251bc542b68af552ce86202ec557eaf741",
            config=[asdict(case) for case in CASES], steps_per_case=24000, refined_steps_per_case=48000,
            sim_seconds_per_case=SECONDS, analysis_window_s="[1.0,3.0)", trace_hz=TRACE_HZ,
            trace_rows=(SECONDS * TRACE_HZ + 1)*len(CASES), weight_N=WEIGHT, reserve_target_N=1.2*WEIGHT,
            passing_scenarios=sum(row["force_screen_1p2W_and_Fx"] for row in rows),
            prescribed_benchmark=benchmark, cases=rows, convergence=convergence,
            checks_passed=["finite full sweep","refined time and strip convergence in every case",
                           "rigid prescribed R02 archived force benchmark","symmetric nominal",
                           "four vertical forces sum","drive torque bounded","injected stop engages and reduces travel",
                           "no contact without injected stop","left unaffected by right stop at fixed body",
                           "right differential amplitude falls","polar sensitivity","distinct fore and hind responses"])
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    print(f"{len(rows)} cases; {summary['trace_rows']} frames; {summary['passing_scenarios']} force screens passed")
    for row in rows:
        print(f"{row['case']:<18}{row['mean_Fz_N']:.6f} N  Fx={row['mean_net_Fx_N']:+.6f} N  RH={row['RH_half_pkpk_deg']:.2f} deg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE)
    run(parser.parse_args().out)
