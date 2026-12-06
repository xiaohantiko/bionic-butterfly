"""Replay native CSV rail-good inside the existing 1 ms ARM firmware fixture."""
import argparse
import bisect
import csv
import hashlib
import json
import sys
from pathlib import Path
from compare import read_gui

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("repo",type=Path);p.add_argument("before",type=Path);p.add_argument("after",type=Path);p.add_argument("out",type=Path)
args=p.parse_args()
fw=args.repo/"hardware/mb05/control"
sys.path.insert(0,str(fw.resolve()))
from emulate import trial

def replay(d):
    t,volts=d["time"],d["rail_ok"]
    start=70
    def rail_valid(tick):
        now=(tick-start)/1000
        return True if now<t[0] or now>t[-1] else volts[bisect.bisect_right(t,now)-1]>1.65
    rows=[]
    trial("gui-waveform",trace=rows,rail_valid=rail_valid)
    return [(r[0]-start,int(rail_valid(r[0])),*r[1:]) for r in rows[start:start+49]]

with (args.out/"arm-replay.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n");w.writerow(["version","elapsed_ms","PC13_rail_ok","power_request","feedback_permit","TIM4_CCR1_us","TIM4_CCR2_us"])
    meta={"image_sha256":hashlib.sha256((fw/"mb05-scope.bin").read_bytes()).hexdigest(),"engine":"Unicorn ARM Thumb; actual bench binary; fixture supplies CRSF, millisecond ticks, GPIO rail-good and latch feedback. Timer registers only; no CPU reset caused by analog voltage is emulated."}
    for version,directory in (("before",args.before),("after",args.after)):
        rows=replay(read_gui(directory/"pwm-gui.csv","pwm"));w.writerows((version,*r) for r in rows)
        ok=[r[3] and r[2] and 900<=r[4]<=2100 and 900<=r[5]<=2100 for r in rows]
        assert ok[0] and bool(all(ok))==(version=="after")
        meta[version]={"ticks":len(rows),"first_permit_or_timer_loss_ms":next((r[0] for r,v in zip(rows,ok) if not v),None),
                       "all_ticks_enabled":bool(all(ok)), "timer_compare_us_range":[min(x for r in rows for x in r[4:]),max(x for r in rows for x in r[4:])]}
(args.out/"arm-replay.json").write_text(json.dumps(meta,indent=2)+"\n")
