"""Feed the EDA engine's rail-good waveform to the published STM32 bench image at 1 ms ticks."""
import bisect
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "hardware/mb05/control"))
from emulate import trial

def main():
    data = json.loads((HERE / "page-2-response.json").read_text())
    rail = next(v["voltData"] for v in data["ngspiceWaveVector"]
                if v["id"].lower().removeprefix("v(").removesuffix(")") == "rail_ok")
    times, volts = zip(*rail)
    # Fixture sends fresh CRSF and enters RUN first; only then apply the electrical simulation window.
    start_tick = 70
    def rail_valid(tick):
        t = (tick - start_tick) / 1000
        if t < times[0] or t > times[-1]:
            return True
        return volts[bisect.bisect_right(times, t)-1] > 1.65

    baseline, stressed = [], []
    trial("normal", trace=baseline)
    trial("wave-replay", trace=stressed, rail_valid=rail_valid)
    window = range(start_tick, start_tick + int(round(times[-1] * 1000)) + 1)
    first_low = next(t for t in window if not rail_valid(t))
    first_locked = next(t for t in window if not stressed[t][2])
    assert stressed[first_low-1][2] and first_low == first_locked
    assert all(row[1:] == [0,0,0,0] for row in stressed[first_locked:330])
    assert all(row[2] for row in baseline[start_tick:window.stop])
    assert any(row[2] for row in stressed[331:]), "new disarm/arm command should allow recovery"
    with (HERE / "firmware-1ms.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["electrical_t_ms", "arm_tick_ms", "rail_ok_input", "power_request",
                         "permit_fixture", "tim4_ccr1_us","tim4_ccr2_us","baseline_permit"])
        for tick in window:
            writer.writerow([tick-start_tick,tick,int(rail_valid(tick)),*stressed[tick][1:],
                             baseline[tick][2]])
    print(f"Bench code withdrew power and set both TIM4 compare registers to zero at "
          f"t={first_locked-start_tick} ms (firmware tick {first_locked}).")

if __name__ == "__main__":
    main()
