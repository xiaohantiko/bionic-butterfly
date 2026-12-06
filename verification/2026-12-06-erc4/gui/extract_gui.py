"""Measure the event separately from cold start on native GUI-exported traces."""
import bisect
import csv
import hashlib
import json
import sys
from pathlib import Path

base = Path(__file__).resolve().parent
def analyze(src):
    name_maps = {
        "power": dict(zip(range(1, 6), ("act_v", "rail5", "rail3", "nrst", "bor_ref"))),
        "pwm": dict(zip(range(1, 7), ("gate", "pwm_in", "pwm_in_r", "pwm_l", "pwm_r", "rail_ok"))),
    }
    with src.open(encoding="utf-8-sig") as f:
        rows = csv.reader(f)
        header = next(rows)
        headers_lower={x.lower() for x in header}
        n = name_maps["power" if "v(rail3) (v)" not in headers_lower else "pwm"]
        def canonical(field):
            value = field.partition(" (")[0].lower().removeprefix("v(").removesuffix(")")
            return n[int(value[3:])] if value.startswith("prv") else value
        labels = [canonical(x) for x in header[1:]]
        assert len(set(labels)) == len(labels), labels
        arrays = list(zip(*([float(x) for x in r] for r in rows)))
    t = [1000*v for v in arrays[0]]
    assert all(a<b for a,b in zip(t,t[1:])) and abs(t[-1]-48)<1e-5
    y = dict(zip(labels, arrays[1:]))
    def sample(name,v):
        i = bisect.bisect_right(t,v)
        if i==0:return y[name][0]
        if i==len(t):return y[name][-1]
        return y[name][i-1]+(y[name][i]-y[name][i-1])*(v-t[i-1])/(t[i]-t[i-1])
    def extrema(name,start,stop):
        slab=y[name][bisect.bisect_left(t,start):bisect.bisect_right(t,stop)]
        return [min(*slab,sample(name,start),sample(name,stop)),max(*slab,sample(name,start),sample(name,stop))]
    def transitions(name,th):
        event=[]
        for x0,x1,y0,y1 in zip(t,t[1:],y[name],y[name][1:]):
            if (y0<th) != (y1<th):event.append({'edge':'rising' if y1>y0 else 'falling','t_ms':x0+(x1-x0)*(th-y0)/(y1-y0)})
        return event
    b0,b1=20.,21.999
    out={'file':src.name,'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'column_to_net':dict(zip(header[1:],labels)),
         'samples_per_column':len(t),'first_time_ms':t[0],'last_time_ms':t[-1],'start_state_note':'The minimum before stabilization includes power-up; assess the 22 ms load separately.' if min(y['rail3'][:3])<2.88 else 'The rails begin in an already settled state.',
         'window_definitions_ms':{'pre_fault_steady':[b0,b1],'fault_including_both_slopes':[22,31.2],'post_fault':[32,48]},
         'rail_metrics':{},'threshold_crossings_ms':{},'pulse_width_ms_at_1p65V':{},'trace_only_reboot_conclusion':'Only model-indicated supply brownout or external reset can be assessed; no CPU execution or watchdog measured.'}
    for label in ['rail3','rail5','nrst','act_v','bat_raw']:
        pre = extrema(label,b0,b1)
        fault = extrema(label,22,31.2)
        out['rail_metrics'][label]={'full_record_min_V':min(y[label]),'pre_fault_min_max_V':pre,'at_21p9_ms_V':sample(label,21.9),'during_event_min_max_V':fault,'end_of_load_plateau_30ms_V':sample(label,30),'event_drop_from_21p9ms_V':sample(label,21.9)-fault[0],'after_32ms_min_max_V':extrema(label,32,48)}
    for label,th in [('rail3',2.88),('nrst',1.65),('gate',1.65),('rail_ok',1.65),('act_v',5.40465),('act_v',5.48),('pwm_in',1.65),('pwm_in_r',1.65),('pwm_l',1.65),('pwm_r',1.65)]:
        events=transitions(label,th);out['threshold_crossings_ms'][label+'@'+str(th)+'V']=events
        if label.startswith('pwm_'):
            assert len(events)%2==0 and all(x['edge']==('rising' if i%2==0 else 'falling') for i,x in enumerate(events))
            out['pulse_width_ms_at_1p65V'][label]=[b['t_ms']-a['t_ms'] for a,b in zip(events[::2],events[1::2])]
    return out
inputs = [Path(x) for x in sys.argv[1:]] or sorted(base.glob('*-gui.csv'))
out={'method':'Linear interpolation of threshold crossings on GUI-exported transient samples; no ideal-waveform substitution. Cold start and loaded event are distinct.', 'files':[analyze(f) for f in inputs]}
(base/'gui-measurements.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
for r in out['files']:
    print(r['file'],r['samples_per_column'],{k:round(r['rail_metrics'][k]['during_event_min_max_V'][0],7) for k in r['rail_metrics']})
    for k,v in r['threshold_crossings_ms'].items():print(k,[(x['edge'],round(x['t_ms'],5)) for x in v])
    print(r['pulse_width_ms_at_1p65V'])
