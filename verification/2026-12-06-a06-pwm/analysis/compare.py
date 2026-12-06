"""Measure native EDA CSVs, or test trace dictionaries, against all expected pulses."""
import argparse
import bisect
import csv
import hashlib
import json
from pathlib import Path

PROBES = {
    "power": ("act_v", "rail5", "rail3", "nrst", "bor_ref"),
    "pwm": ("gate", "pwm_in", "pwm_in_r", "pwm_l", "pwm_r", "rail_ok"),
}


def read_gui(path, page):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        header = next(rows)
        names = ["time"]
        for field in header[1:]:
            raw = field.lower().split(" (")[0]
            assert raw.startswith("v(") and raw.endswith(")"), field
            name = raw[2:-1]
            names.append(PROBES[page][int(name[3:])-1] if name.startswith("prv") else name)
        assert len(names) == len(set(names)), names
        cols = list(zip(*([float(x) for x in row] for row in rows)))
    return dict(zip(names, cols))


def at(t, v, x):
    i = bisect.bisect_right(t, x)
    if i == 0:
        return v[0]
    if i == len(t):
        return v[-1]
    f = (x-t[i-1]) / (t[i]-t[i-1])
    return v[i-1] + f*(v[i]-v[i-1])


def segment(t, v, a, b):
    return [at(t, v, a), *v[bisect.bisect_right(t, a):bisect.bisect_left(t, b)], at(t, v, b)]


def pulses(t, v, threshold=1.65):
    events = []
    for i in range(1, len(t)):
        a, b = v[i-1], v[i]
        if (a >= threshold) != (b >= threshold):
            x = t[i-1] + (threshold-a) * (t[i]-t[i-1])/(b-a)
            assert (b > a) == (len(events) % 2 == 0), "unpaired edge"
            events.append(x)
    assert len(events) % 2 == 0, "incomplete last pulse at record end"
    return list(zip(events[::2], events[1::2]))


def measure(d):
    t = d["time"]
    assert t[0] <= 1e-8 and all(a < b for a,b in zip(t, t[1:]))
    at22 = {}
    for name in ("act_v", "rail5", "rail3", "nrst", "bat_raw"):
        v = d[name]
        pre = at(t,v,.0219)
        during = min(segment(t,v,.022,.0312))
        at22[name] = {"pre_V":pre, "event_min_V":during, "drop_V":pre-during, "record_min_V":min(v)}
    out = {"samples_per_trace":len(t),"duration_ms":1e3*t[-1],"rails":at22,
           "minimum_gate_V":min(d["gate"]),"minimum_rail_ok_V":min(d["rail_ok"]),
           "bor_asserted":min(d["rail3"])<2.88,"nrst_asserted":min(d["nrst"])<1.65,
           "channels":{}}
    for side,src,dst in (("left","pwm_in","pwm_l"),("right","pwm_in_r","pwm_r")):
        cmds = pulses(t,d[src])
        outputs = pulses(t,d[dst])
        assert cmds, "no stimulus"
        events=[]
        # Use command-indexed matching, so a clipped frame or extra edge cannot pass.
        for i,(a,b) in enumerate(cmds):
            next_cmd = cmds[i+1][0] if i+1<len(cmds) else t[-1]
            hit = [(x,y) for x,y in outputs if a-10e-6 < x < next_cmd-10e-6]
            assert len(hit)<=1, "extra pulse within one command frame"
            result={"start_ms":a*1e3,"input_width_us":1e6*(b-a),"present":bool(hit)}
            if hit:
                x,y = hit[0]
                result.update(rise_ms=1e3*x,fall_ms=1e3*y,width_us=1e6*(y-x),
                              width_error_us=1e6*((y-x)-(b-a)),rise_error_us=1e6*(x-a))
                if y-x>20e-6:
                    interior=segment(t,d[dst],x+5e-6,y-5e-6)
                    headroom=segment(t,[p-q for p,q in zip(d["act_v"],d[dst])],x+5e-6,y-5e-6)
                    result.update(high_min_V=min(interior),high_max_V=max(interior),min_supply_minus_high_V=min(headroom))
            low=segment(t,d[dst],b+5e-6,next_cmd-5e-6)
            result.update(low_min_V=min(low),low_max_V=max(low))
            events.append(result)
        assert sum(bool(e["present"]) for e in events)==len(outputs),"unmatched output pulse"
        valid=all(e["present"] and abs(e["width_error_us"])<=2 and abs(e["rise_error_us"])<=2
                  and 900<=e["width_us"]<=2100 and e.get("high_min_V",0)>=3.3
                  and e["high_max_V"]<=5 and e["min_supply_minus_high_V"]>=0
                  and e["low_min_V"]>=-1e-6 and e["low_max_V"]<=1.5 for e in events)
        out["channels"][side]={"commands":len(cmds),"outputs":len(outputs),"valid_all":valid,"frames":events}
    return out


def pair(directory):
    data = [read_gui(directory/(p+"-gui.csv"),p) for p in PROBES]
    assert data[0].keys()==data[1].keys(), "different page signals"
    for name in data[0]:
        assert data[0][name]==data[1][name], f"power/PWM page mismatch: {name}"
    result=measure(data[0])
    result["gui_page_agreement"]="All 12 voltage vectors and times identical across both pages."
    result["csv_sha256"]={p:hashlib.sha256((directory/(p+"-gui.csv")).read_bytes()).hexdigest() for p in PROBES}
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("before",type=Path);ap.add_argument("after",type=Path);ap.add_argument("out",type=Path)
    args=ap.parse_args()
    results={"method":"1.65 V interpolated pulse edges; +/-2 us edge/width tolerance. High/low platform samples exclude 5 us switching margins; up to 1 microvolt of numerical zero error is accepted on the low plateau. No extrapolation to real MCU execution.", "before":pair(args.before),"after":pair(args.after)}
    audit = {}
    for page in PROBES:
        old = (args.before/(page+"-gui.cir")).read_text()
        new = (args.after/(page+"-gui.cir")).read_text()
        assert old.count("R49 act_v act_mon 127k") == 1
        assert new.count("R49 act_v act_mon 105k") == 1 and new.count("MB05_R49_105K") == 3
        normal = new.replace("MB05_R49_105K","MB05").replace("R49 act_v act_mon 105k","R49 act_v act_mon 127k")
        assert old == normal, "Other netlist changes found on " + page
        audit[page]={"old_sha256":hashlib.sha256(old.encode()).hexdigest(),
                     "new_sha256":hashlib.sha256(new.encode()).hexdigest(),
                     "verified":"Exactly one electrical change: R49 127k to 105k, plus subcircuit identifier."}
    results["netlist_comparison"] = audit
    for rev in ("before","after"):
        case=results[rev]
        assert abs(case["duration_ms"]-48) < 1e-5
        for side in case["channels"].values():
            assert side["commands"]==3 and side["valid_all"]==(rev=="after"),(rev,side)
        assert not case["bor_asserted"] and not case["nrst_asserted"],rev
    args.out.write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
