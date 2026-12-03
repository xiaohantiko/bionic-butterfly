"""Calculate design sensitivities. No USB, serial, radio, or hardware I/O."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "output/butterfly-v3-flight"
R02 = PROJECT / "first-prototype-r01"
sys.path.insert(0, str(R02 / "control"))
from simulate_r01 import RcInput, control_sample, new_controller, rc_bytes, virtual_pwm


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        writer.writerows(rows)


def timeout_replay():
    rows = []
    for gap in (.05, .15, .24, .25, .251, .30, .40, 1.0):
        receiver, mixer = RcInput(), new_controller(50., 2.5)
        control_sample(receiver, mixer, rc_bytes(), .00)
        control_sample(receiver, mixer, rc_bytes(arm=True), .01)
        assert virtual_pwm(control_sample(receiver, mixer, rc_bytes(.6, arm=True), .02))
        answer = control_sample(receiver, mixer, b"", .02 + gap)
        held_after_restore = control_sample(receiver, mixer, rc_bytes(.6, arm=True), .021 + gap)
        cutoff = virtual_pwm(answer) is None
        held_can_drive = virtual_pwm(held_after_restore) is not None
        # Check a regular fresh low-to-high arm sequence after restoring frames.
        control_sample(receiver, mixer, rc_bytes(), .030 + gap)
        rearmed = control_sample(receiver, mixer, rc_bytes(arm=True), .050 + gap)
        assert cutoff == (gap > .25)
        if gap >= .25:
            assert not held_can_drive
        assert virtual_pwm(rearmed) is not None
        rows.append([gap * 1000, "OFF" if cutoff else "ON", answer["reason"],
                     "ON" if held_can_drive else "OFF", "ON"])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    dest = parser.parse_args().output
    dest.mkdir(parents=True, exist_ok=True)

    baseline = json.loads((R02 / "design-r01.json").read_text(encoding="utf-8"))
    wings = json.loads((R02 / "four-wing-r02.json").read_text(encoding="utf-8"))
    board = json.loads((PROJECT / "mainboard-v0.3/electrical-checks.json").read_text())
    planned_g = math.fsum(row[1] for row in baseline["mass_budget"])
    assert math.isclose(planned_g, 35.)
    bare_side_g = math.fsum(p["film_mass_g"] + p["rods_mass_g"] for p in wings["panels"].values())
    write_csv(dest / "mass-budget.csv", ("item", "planned_mass_g", "basis"),
              baseline["mass_budget"])

    # 9.5 V is an assumed upstream boost rail. The multiplication includes the
    # linear charging stage's current demand, not only battery terminal power.
    charge = []
    minimum_fuse_current_a = board["efuse_static_limit_mA_min_typ_max_estimate"][0] / 1000
    for v_usb, efficiency, current_ma in itertools.product((4.75, 5., 5.25), (.65, .75, .85),
                                                          (10., 32.7, 65., 100., 150.)):
        demand_ma = 9.5 * current_ma / (efficiency * v_usb)
        charge.append([v_usb, efficiency, current_ma, round(demand_ma, 3),
                       round(minimum_fuse_current_a * 1000 - demand_ma, 3)])
    write_csv(dest / "charge-input-model.csv",
              ("usb_voltage_V", "assumed_boost_efficiency", "assumed_CC_mA",
               "boost_input_mA_excludes_auxiliary_and_inrush", "margin_to_estimated_minimum_efuse_limit_mA"),
              charge)

    runtime = []
    for capacity, usable, watts in itertools.product((65, 100, 150), (.50, .70, .85), (4., 8., 12.)):
        energy_wh = 7.4 * capacity / 1000 * usable
        runtime.append([capacity, usable, watts, round(energy_wh, 5),
                        round(60 * energy_wh / watts, 3), round(watts / 7.4, 3)])
    write_csv(dest / "battery-energy-model.csv",
              ("example_capacity_mAh", "assumed_usable_fraction", "assumed_battery_terminal_load_W",
               "estimated_energy_Wh", "energy_only_minutes", "example_mean_current_A"),
              runtime)
    sag = [[voc, resistance, amps, round(voc - resistance * amps, 3)]
           for voc, resistance, amps in itertools.product((6.8, 7.4, 8.4), (.10, .20, .40), (.5, 1., 2., 3.))]
    write_csv(dest / "battery-sag-model.csv",
              ("example_open_circuit_voltage_V", "example_total_R_ohm", "example_peak_current_A",
               "linear_load_voltage_V"), sag)

    # For shared axes and rigid panels, every distance squared is its flat value
    # plus 2*rF*rH*(1-cos(delta)), nonnegative for outboard radii.
    gap_mm = wings["static_gap_mm"]
    clearance = [[assembly, fore, hind, round(gap_mm - assembly - fore - hind, 3)]
                 for assembly, fore, hind in itertools.product((0., .5, 1.), (0., .5, 1., 2.), (0., .5, 1., 2.))]
    write_csv(dest / "wing-clearance-envelope.csv",
              ("example_assembly_error_mm", "example_fore_point_max_displacement_mm",
               "example_hind_point_max_displacement_mm", "separation_lower_bound_mm_not_measured"), clearance)

    fspl = [(d, 20 * math.log10(4 * math.pi * d * 2.4e9 / 299792458.)) for d in (1, 3, 5, 10, 20, 30, 50, 100)]
    assert math.isclose(20 * math.log10(2), fspl[-1][1] - fspl[-2][1], abs_tol=1e-9)
    write_csv(dest / "radio-free-space-model.csv", ("example_distance_m", "fspl_at_2p4_GHz_dB"),
              [[d, round(loss, 3)] for d, loss in fspl])
    timeouts = timeout_replay()
    write_csv(dest / "virtual-rx-timeouts.csv",
              ("no_valid_frame_ms", "virtual_pwm_at_checkpoint", "state_reason",
               "pwm_after_one_arm_held_high_frame", "pwm_after_new_low_then_high"), timeouts)

    result = {
        "scope": "Computed scenarios and host-only failure replay",
        "measured_physical_values": None,
        "usb_charging": {"estimated_static_input_limit_mA": board["efuse_static_limit_mA_min_typ_max_estimate"],
                         "example_input_mA_at_4p75V_75pct_32p7mA": 9.5 * 32.7 / (.75 * 4.75),
                         "candidate_output_status": "unvalidated and not finalized"},
        "weight": {"planning_total_g": planned_g, "side_film_and_rods_g_calculated": bare_side_g,
                   "remaining_side_assembly_budget_g": 3.2 - bare_side_g, "actual_airframe_g": None},
        "power": {"example_100mAh_70pct_8W_energy_minutes": 60 * 7.4 * .1 * .7 / 8.,
                  "assumed_terminal_average_voltage_V": 7.4,
                  "actual_battery_runtime_s": None},
        "wing": {"rigid_planar_minimum_gap_mm": gap_mm,
                 "actual_minimum_loaded_gap_mm": None, "clamp_and_body_clearance": "unmeasured"},
        "radio": {"virtual_timeout_s": .25, "timeout_checkpoints_ms": [r[0] for r in timeouts],
                  "fspl_dB_10m": dict(fspl)[10], "fspl_dB_30m": dict(fspl)[30],
                  "actual_RF_signal_strength_dBm": None, "actual_reliable_range_m": None},
    }
    (dest / "system-sensitivity.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print("Computed", len(charge), "charge,", len(runtime), "energy,", len(sag), "sag,",
          len(clearance), "clearance,", len(fspl), "RF and", len(timeouts), "timeout examples.")
    print("No hardware measurements are populated.")


if __name__ == "__main__":
    main()
