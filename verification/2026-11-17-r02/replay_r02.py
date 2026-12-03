"""Replay the host control path with inertia and area moments of the four R02 panels."""

import argparse
import csv
import json
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
R02 = ROOT / "output/butterfly-v3-flight/first-prototype-r01"
sys.path.insert(0, str(R02 / "control"))
from simulate_r01 import Drive, Wing, replay, run_faults


def span_moment(points_mm, order):
    """Integrate x**order over the outline by Green's theorem, in SI units."""
    points = [(x / 1000, y / 1000) for x, y in points_mm]
    power = order + 1
    return abs(sum(
        (b[1] - a[1]) * sum(a[0]**i * b[0]**(power - i) for i in range(power + 1))
        / (power * (power + 1))
        for a, b in zip(points, points[1:] + points[:1])
    ))


def r02_inputs():
    data = json.loads((R02 / "four-wing-r02.json").read_text(encoding="utf-8"))
    assert data["panels_total"] == 4 and data["drives_total"] == 2
    panel = {}
    for name, wing in data["panels"].items():
        points = wing["outline_outboard_aft_mm"]
        m = [span_moment(points, order) for order in (0, 2, 3)]
        assert math.isclose(m[0], wing["single_area_m2"], rel_tol=1e-10)
        panel[name] = {"area_m2": m[0], "area_moment2_m4": m[1], "area_moment3_m5": m[2]}
    data_m2 = sum(x["area_m2"] for x in panel.values())
    area_r2 = math.sqrt(sum(x["area_moment2_m4"] for x in panel.values()) / data_m2)
    model = Wing(2 * data_m2, area_r2, sum(x["area_moment3_m5"] for x in panel.values()),
                 data["target_weight_N"], 1.17)
    inertia = data["side_inertia_with_remainder_near_root_kgm2"]
    radius = math.sqrt(inertia / .0032)
    return model, panel, radius, inertia


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)

    wing, panels, radius, inertia = r02_inputs()
    fault = run_faults()
    assert len(fault) == 33 and next(f for f in fault if f["time_s"] == .55)["virtual_pwm_us"] is None
    nominal = Drive(7.4, radius, 1.2, 12., 1.)
    derated = Drive(6., .16, 1.6, 9., .75)
    results = {"straight_7p4V": replay(wing, 65, 50, 2.5, nominal),
               "straight_6V_derated": replay(wing, 65, 50, 2.5, derated)}
    trace_path = output / "r02-command-trace.csv"
    with trace_path.open("w", newline="", encoding="utf-8") as stream:
        trace = csv.writer(stream)
        trace.writerow(["time_s", "state", "left_pwm_us_virtual", "right_pwm_us_virtual",
                        "left_drive_angle_deg_model", "right_drive_angle_deg_model"])
        results["full_turn_7p4V"] = replay(wing, 65, 50, 2.5, nominal, maneuver=True, trace=trace)
    for result in results.values():
        assert result["elapsed_simulated_s"] - result["analysis_start_s"] == 60
        assert result["final_virtual_pwm_disabled"]
    with trace_path.open(newline="", encoding="utf-8") as stream:
        samples = list(csv.DictReader(stream))
    assert float(samples[0]["time_s"]) == 0 and float(samples[-1]["time_s"]) == 65
    assert all(float(a["time_s"]) < float(b["time_s"]) for a, b in zip(samples, samples[1:]))
    assert not samples[-1]["left_pwm_us_virtual"] and not samples[-1]["right_pwm_us_virtual"]
    result = {
        "evidence_type": "host simulation",
        "physical_measurements": None,
        "flight_status": "unverified",
        "limits": "Two common drive axes; no separate motion, wing interaction, balancing flight, or measured load.",
        "r02_panels_per_side": panels,
        "aggregate_aero_model": wing.__dict__,
        "estimated_inertia_per_side_kg_m2": inertia,
        "fault_checkpoints": fault,
        "elapsed_s_per_replay": 65,
        "trace_rows": len(samples),
        "cases": results,
    }
    out_path = output / "r02-command-result.json"
    out_path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"{len(fault)} fault checkpoints, {len(results)} 65 s replays, {len(samples)} trace rows")
    for name, case in results.items():
        print(name, ", ".join(f"{side} ±{detail['simulated_half_range_deg']:.2f}°, "
                              f"torque clamp {detail['torque_clip_pct']:.2f}%"
                              for side, detail in case["sides"].items()))
    print("Host replay complete. Wing loads and flight remain unmeasured.")


if __name__ == "__main__":
    main()
