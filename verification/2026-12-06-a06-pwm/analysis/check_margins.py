"""Independent transient variants from the selected native EDA after-netlist. Use ngspice CLI or NGSPICE_LIBRARY and the repository's analog runner."""
import argparse
import itertools
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from compare import measure

def once(text,old,new):
    if text.count(old)!=1:
        raise ValueError(old)
    return text.replace(old,new)

def pulse_pair(net,old,new):
    if net.count(old)!=2:
        raise ValueError(old)
    return net.replace(old,new)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('repo',type=Path);ap.add_argument('netlist',type=Path);ap.add_argument('out',type=Path)
    args=ap.parse_args()
    sys.path.insert(0,str((args.repo/'hardware/mb05/analog').resolve()))
    from run import simulate
    net=args.netlist.read_text()
    assert 'R49 act_v act_mon 105k' in net and 'R50 act_mon 0 10k' in net
    channels='bat_raw rail5 rail3 nrst act_v gate pwm_in pwm_l pwm_r rail_ok pwm_in_r bor_ref'.split()
    # Use datasheet bounds, resistor tolerance and a conservative input-leakage bound.
    extrema={}
    for label,limit in [('fall',(0.387,0.400)),('rise',(0.396,0.404))]:
        vals=[th*(1+top/bot)+bias*top for th,top,bot,bias in itertools.product(limit,(104895,105105),(9990,10010),(-25e-9,25e-9))]
        extrema[label]={'min_V':min(vals),'max_V':max(vals)}
    tests={}
    tests['nominal']=(net,True)
    # Upper-falling corner, VIH also set to max; sink bias increases ACT_V required for trip.
    corner=once(net,'R49 act_v act_mon 105k','R49 act_v act_mon 105105')
    corner=once(corner,'R50 act_mon 0 10k','R50 act_mon 0 9990\nIbias act_mon 0 25n')
    corner=once(corner,'Vt=0.39725 Vh=0.00275','Vt=0.402 Vh=0.002')
    tests['highest_falling_threshold']=(corner,True)
    # Drop the servo rail below the new threshold, hold then recover inside the 48 ms window.
    tests['larger_load_trip']=(pulse_pair(net,'PULSE(0.04 1 22m 100u 100u 9m 1)','PULSE(0.04 1.50 22m 100u 100u 15m 1)'),False)
    # Restore even weaker protection corner, then check exactly the same deep fault.
    low=once(net,'R49 act_v act_mon 105k','R49 act_v act_mon 104895')
    low=once(low,'R50 act_mon 0 10k','R50 act_mon 0 10010\nIbias act_mon 0 -25n')
    low=once(low,'Vt=0.39725 Vh=0.00275','Vt=0.3915 Vh=0.0045')
    tests['lowest_trip_larger_load']=(pulse_pair(low,'PULSE(0.04 1 22m 100u 100u 9m 1)','PULSE(0.04 1.50 22m 100u 100u 15m 1)'),False)
    # 333 Hz signal and four 9 ms load pulses. This is an independent additional case.
    rep=pulse_pair(net,'0.04 1 22m 100u 100u 9m 1)','0.04 1 22m 100u 100u 9m 20m)')
    rep=once(rep,'1.50m 20m)','1.50m 3.003003003m)')
    rep=once(rep,'1.54m 20m)','1.54m 3.003003003m)')
    rep=once(rep,'.tran 5u 48m 0','.tran 5u 100m 0')
    tests['repeated_load_333Hz']=(rep,True)
    # Exercise the reset model independently of a servo-rail dip.
    fault=once(net,'.ends MB05_R49_105K','Vtest testctl 0 PULSE(0 3.3 35m 10u 10u 6m 1)\nStest rail3 testload testctl 0 logic_sw\nRtest testload 0 1\n.ends MB05_R49_105K')
    tests['injected_core_overload_reset']=(once(fault,'.tran 5u 48m 0','.options method=gear maxord=2\n.tran 5u 48m 0'),False)
    summary={'source_netlist_sha256':hashlib.sha256(args.netlist.read_bytes()).hexdigest(), 'source':'Independent ngspice run. TPS3700 Rev G table 6.5 input thresholds (0.396-0.404 V rising and 0.387-0.400 V falling). ±25 nA input leakage allowance from the datasheet test condition and ±0.1% each resistor. Controller delay model uses nominal values.', 'http_source':'https://www.ti.com/lit/ds/symlink/tps3700.pdf','resistor_corner_bounds':extrema,'cases':{}}
    for name,(test,expected) in tests.items():
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'case.cir'
            write='\n.control\nset wr_singlescale\nset wr_vecnames\nset numdgt=15\nrun\nwrdata trace.dat '+' '.join('v('+c+')' for c in channels)+'\n.endc\n.end\n'
            file.write_text(re.sub(r'\n\.end\s*$',lambda m:write,test,flags=re.I))
            simulate(file)
            path=file.parent/'trace.dat'
            with path.open() as f:
                next(f)
                data=dict(zip(['time',*channels],zip(*([float(x) for x in line.split()] for line in f))))
            result=measure(data)
            assert abs(result['duration_ms']-(100 if name=='repeated_load_333Hz' else 48))<1e-5
            assert result['bor_asserted']==(name=='injected_core_overload_reset')
            assert result['nrst_asserted']==(name=='injected_core_overload_reset')
            for side in result['channels'].values():
                assert side['valid_all']==expected,(name,side)
                if name=='repeated_load_333Hz':
                    assert side['commands']==33
            result['steady_gate_at_end_V']=data['gate'][-1]
            result['steady_rail_ok_at_end_V']=data['rail_ok'][-1]
            if not expected:
                assert min(data['gate'])<1.65 and data['rail_ok'][-1]>3.0 and data['gate'][-1]<1.65
                assert all(not ch['frames'][-1]['present'] for ch in result['channels'].values())
            summary['cases'][name]=result
            print(name,[(k,x['outputs'],x['valid_all']) for k,x in result['channels'].items()],result['rails']['act_v']['event_min_V'])
    (args.out/'independent-margins.json').write_text(json.dumps(summary,indent=2)+'\n')

if __name__=='__main__':
    main()
