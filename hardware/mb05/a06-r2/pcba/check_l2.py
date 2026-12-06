"""Replay the charging boost converter with the released YSMC0315H-100MB."""
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from power_checks import boost


def simulate(params, step):
    vin, limit, load, microhenries, dcr, off_ns, ron = params
    row, _ = boost(vin, limit, load, dt=step, inductance=microhenries*1e-6, copper=dcr,
                   trip_delay=1e-7, measure_current=True, soft_start=True,
                   off_time=off_ns*1e-9, switch_resistance=ron)
    row.update(inductance_uH=microhenries, winding_DCR_ohm=dcr, off_time_ns=off_ns,
               switch_on_resistance_ohm=ron)
    return row


def check():
    combinations = list(itertools.product((4.65, 5.25), (.35, .45), (.010, .038),
                                          (5.6, 8, 12), (.185, .215), (250, 550), (.6, 1.)))
    cases = [simulate(params, 1e-8) for params in combinations]
    min_v = min(cases, key=lambda r: r["steady_Vmin"])
    peak = max(cases, key=lambda r: r["startup_and_steady_peak_A"])
    refined_v = simulate(combinations[cases.index(min_v)], 2e-9)
    refined_i = simulate(combinations[cases.index(peak)], 2e-9)
    cold_case = simulate((5.25, .45, .038, 5.6, .14, 250, .3), 2e-9)
    assert abs(min_v["steady_Vmin"]-refined_v["steady_Vmin"]) < .1
    assert all(r["steady_Vmin"] > 8.361+.20 and r["startup_and_steady_peak_A"] < 2.5
               and r["steady_rms_A"] < 1.5 for r in [*cases, refined_v, refined_i, cold_case])
    return {
        "MPN": "YSMC0315H-100MB", "code": "C41405942",
        "model": "RLC switch replay from input precharge, fixed load, 1.5 ms; no physical samples",
        "soft_start_threshold_per_TI": "ILIM/4 for 256 cycles, then ILIM/2 for 256, then ILIM",
        "assumed_typical_propagation_delay_ns": 100,
        "inductance_note": "8 and 12 uH represent +/-20%; 5.6 uH adds 30% DC-bias sensitivity",
        "rating_note": "inductor Isat 2.5 A at approx 30% inductance loss; temperature-rise rated current 1.5 A (25C ambient)",
        "case_count": len(cases), "minimum_output_V": min_v["steady_Vmin"],
        "maximum_output_V": max(r["steady_Vmax"] for r in cases),
        "highest_peak_A": peak["startup_and_steady_peak_A"],
        "highest_steady_rms_A": max(r["steady_rms_A"] for r in cases),
        "refined_minimum_output_case": refined_v, "refined_maximum_peak_case": refined_i,
        "additional_low_resistance_sensitivity": cold_case, "cases": cases,
    }


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
