"""Check the operating points independently by DC power balance and verify frame counts."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
def read(mode):
    return json.loads((root/mode/'summary.json').read_text())
def dc_two_servo(amps_each):
    # 5 V and 3V3 budgets by resistive/regulated output operating point.
    # Solve the pack KCL in the upper stable operating interval with bisection.
    def values(raw):
        current5=0.503
        for _ in range(5):
            rail5=min(5-0.04*current5,raw-0.35*current5)
            rail3=(3.3+0.01*(rail5-5)-0.04*0.0989)/(1+0.04/3000)
            current5=0.403+0.0989+rail3/3000
        act=(raw-0.12*2*amps_each)/(1+0.12/137000)
        error=(6.6-raw)/0.60-(2*amps_each+act/137000)-current5*rail5/(0.85*raw)
        return error, dict(bat_raw=raw,rail5=rail5,rail3=rail3,act_v=act)
    lo,hi=4.0,6.6
    for _ in range(64):
        mid=(lo+hi)/2
        if values(mid)[0]>0:
            lo=mid
        else:
            hi=mid
    return values(hi)[1]
normal=read('normal'); low=read('below_trip_control'); reset=read('positive_control'); fine=read('fine')
outputs={}
for mode,case,amps in [('normal',normal,1.0),('below_trip_control',low,0.25)]:
    point=dc_two_servo(amps)
    residual=max(abs(measured-case['snapshots']['0.024'][key]) for key,measured in point.items())
    assert residual<0.0001
    outputs[mode]={'DC_analytic':point,'largest_abs_spice_residual_V':residual}
for p in ['pwm_l','pwm_r']:
    assert [s['dir'] for s in normal['edges'][p]]==['rise','fall','rise','fall']
    assert len(low['edges'][p])==6
    assert 22.10 < normal['edges'][p][-1]['ms'] <22.13
assert [s['dir'] for s in normal['edges']['gate']]==['fall']
assert [s['dir'] for s in normal['edges']['rail_ok']]==['fall','rise']
assert normal['min_volts']['rail3']>2.88 and not normal['edges']['nrst']
assert not low['edges']['gate'] and not low['edges']['nrst']
assert reset['min_volts']['rail3']<2.88 and len(reset['edges']['nrst'])==1
outputs['time_step']={'normal_us':5,'fine_us':1,'gate_time_difference_us':1000*abs(normal['edges']['gate'][0]['ms']-fine['edges']['gate'][0]['ms']),
    'TP3_minimum_difference_V':abs(normal['min_volts']['rail3']-fine['min_volts']['rail3'])}
outputs['conditions']={'threshold_typical_V':{'rising':0.4*13.7,'falling':0.3945*13.7},'highest_BOR_falling_bound_V':2.88,'BOR_margin_at_TP3_min_V':normal['min_volts']['rail3']-2.88}
(root/'validated.json').write_text(json.dumps(outputs,indent=2)+'\n')
print(json.dumps(outputs,indent=2))
