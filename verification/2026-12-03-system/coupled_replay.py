"""Feed the bench ARM program's timer registers into the existing R02 panel model."""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hardware/mb05/control"))
sys.path.insert(0, str(ROOT / "verification/2026-11-18-dynamics/motion"))
from emulate import trial
from run_motion import Case, Model, WEIGHT
from simulate_r01 import CENTER_US, US_PER_DEG


def panel_replay(registers, step_us):
    # Two assumed 50 Hz update phases, using the same controller and R02 parameters.
    phases_ms = np.array([0, 10])
    model = Model([Case("phase0"), Case("phase10")], 24)
    state = np.zeros((2, 2, 2, 3))  # angle/speed, case, side, root/fore/hind
    data = []
    step_s = step_us * 1e-6
    for tick_ns in range(60_000_000, 2_800_000_000, round(step_us * 1000)):
        clock_ms = tick_ns // 1_000_000
        clock_s = tick_ns * 1e-9
        sample_ms = clock_ms - ((clock_ms - phases_ms) % 20)
        assert np.all(registers[sample_ms, 2] == 1)
        pulses = registers[sample_ms, 3:5]
        targets_deg = (pulses - CENTER_US) * np.array([1, -1]) / US_PER_DEG
        targets = np.deg2rad(targets_deg)
        if tick_ns % 5_000_000 == 0:
            frame = model.rhs(clock_s, state, observe=True, target=targets)
            for i, phase in enumerate(phases_ms):
                data.append([clock_ms, int(phase), *pulses[i], *targets_deg[i],
                             *np.rad2deg(frame["angle"][i, :, 1:]).flatten(),
                             frame["fz"][i], frame["fx"][i]])
        first = model.rhs(clock_s, state, target=targets)
        midpoint = state + 0.5 * step_s * first
        state += step_s * model.rhs(clock_s + 0.5 * step_s, midpoint, target=targets)
    values = np.asarray(data)
    assert np.isfinite(values).all()
    summaries = []
    for phase in phases_ms:
        window = values[(values[:, 0] >= 800) & (values[:, 1] == phase)]
        assert len(window) == 400
        upward, forward = window[:, -2:].mean(axis=0)
        summaries.append(dict(phase_ms=int(phase), mean_vertical_N=upward,
                              mean_net_forward_N=forward, force_weight_ratio=upward / WEIGHT,
                              panel_peak_to_peak_deg=np.ptp(window[:, 6:10], axis=0).tolist(),
                              passes_level_screen=bool(upward >= WEIGHT and forward >= 0)))
    return data, summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    output = parser.parse_args().out
    output.mkdir(exist_ok=True, parents=True)
    trace = []
    run = trial("held-throttle", trace=trace)
    registers = np.asarray(trace)
    active = registers[(registers[:, 2] == 1) & (registers[:, 3] != 0)]
    assert len(active) and np.all(active[:, 3] + active[:, 4] == 2 * CENTER_US)
    assert int(active[:, 3:].min()) == 1488 and int(active[:, 3:].max()) == 1552
    assert np.all(registers[3050:, 2:] == 0)
    with (output / "arm-held-command.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["time_ms", "power_request", "model_pwm_gate", "tim4_ccr1_us", "tim4_ccr2_us"])
        writer.writerows(trace)
    _, coarse = panel_replay(registers, 125)
    data, fine = panel_replay(registers, 62.5)
    delta = max(abs(a["mean_vertical_N"] - b["mean_vertical_N"]) for a, b in zip(fine, coarse))
    assert delta < 1e-4
    with (output / "coupled-panels.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["time_ms", "update_phase_ms", "held_L_us", "held_R_us", "target_L_deg",
                         "target_R_deg", "LF_deg", "LH_deg", "RF_deg", "RH_deg", "model_Fz_N",
                         "model_net_Fx_N"])
        writer.writerows(data)
    result = dict(arm=run, simulated_duration_ms=3400, timer_observed_minmax_us=[1488, 1552],
                  weight_N=WEIGHT, target_mass_g=35, travel_calibration_assumed_us_per_deg=US_PER_DEG,
                  modeled_panel_order=["LF", "LH", "RF", "RH"], mean_window_ms=[800, 2800],
                  fine_step_us=62.5, coarse_step_us=125, max_step_difference_mean_vertical_N=delta,
                  cases=fine, interpretation="Fixed body at imposed 2.5 m/s, 7.4 V, reference polar; "
                  "two assumed timer phases; motion begins at model time 60 ms. "
                  "Servo slope is the host model assumption. No RF, physical waveform, battery, or flight measurement.")
    (output / "coupled-result.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
