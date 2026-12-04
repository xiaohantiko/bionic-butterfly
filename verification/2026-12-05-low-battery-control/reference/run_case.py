"""Execute local bundled ngspice (or ngspice on PATH), preserving full node data."""
from pathlib import Path
import argparse, os, sys, json, ctypes, shutil, subprocess
base = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('mode', nargs='?', default='normal', choices=['normal', 'below_trip_control', 'positive_control', 'fine'])
mode = parser.parse_args().mode
case = base/mode; case.mkdir(exist_ok=True)
pins = 'bat_raw rail5 rail3 nrst act_v gate pwm_in pwm_l pwm_r rail_ok pwm_in_r'
model = (base/'model.lib').read_text()
if mode=='positive_control':
    # Inject a deliberate 3V3 overload to exercise the BOR indicator.
    # Its effect depends on the assumed U4 current limit, not a device guarantee.
    fault = 'Vfault loadctl 0 PULSE(0 3.3 35m 100u 100u 20m 1)\nSfault rail3 xtest loadctl 0 logic_sw\nRfault xtest 0 1\n'
    model = model.replace('.ends MB05',fault+'.ends MB05')
if mode=='below_trip_control':
    model = model.replace('PULSE(0.04 1 22m', 'PULSE(0.04 0.25 22m')
if mode=='fine':
    step='1u'
else: step='5u'
options = '.options method=gear maxord=2\n' if mode=='positive_control' else ''
net = 'MB05 reference\n' + options + model + '\nX1 '+pins+' MB05\n' + f'.tran {step} 48m\n.control\nset wr_singlescale\nset wr_vecnames\nrun\nwrdata trace.dat ' + ' '.join('v('+s+')' for s in pins.split())+'\n.endc\n.end\n'
(case/'case.cir').write_text(net)
os.chdir(case)
(case/'trace.dat').unlink(missing_ok=True)
if shutil.which('ngspice'):
    p=subprocess.run(['ngspice','-b','case.cir'],text=True,capture_output=True)
    messages=[p.stdout,p.stderr]
    status=p.returncode
else:
    path=os.environ.get('NGSPICE_LIBRARY')
    if not path:
        sys.exit('Install the ngspice command or set NGSPICE_LIBRARY to its shared library.')
    lib = ctypes.CDLL(path)
    cbtype=ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    messages=[]
    @cbtype
    def cb(raw, ident, user):
        messages.append(raw.decode(errors='replace'))
        return 0
    lib.ngSpice_Init(cb,None,None,None,None,None,None)
    status=lib.ngSpice_Command(b'source case.cir')
(case/'engine.log').write_text('\n'.join(messages)+'\n')
if status != 0 or not (case/'trace.dat').exists() or 'aborted' in ' '.join(messages) or 'Error:' in ' '.join(messages):
    print('\n'.join(messages)[-8000:]);raise RuntimeError('ngspice did not finish')
import csv,bisect
data=[[float(v) for v in row.split()] for row in (case/'trace.dat').read_text().splitlines()[1:]]
ts=[r[0] for r in data]
assert ts[-1]>=0.04799999
def snapshot(t):
    row=data[max(0,bisect.bisect_right(ts,t)-1)]
    return dict(zip(('time_s '+pins).split(),row))
summary={'samples':len(data),'min_volts':dict(zip(pins.split(),map(min,zip(*[r[1:] for r in data])))),'snapshots':{str(t):snapshot(t) for t in [0.002,0.0225,0.024,0.034,0.042,0.047]}}
def edges(name,th):
    c=pins.split().index(name)+1
    return [{'dir':'rise' if b[c]>a[c] else 'fall','ms':1e3*(a[0]+(b[0]-a[0])*(th-a[c])/(b[c]-a[c]))} for a,b in zip(data,data[1:]) if (a[c]>th)!=(b[c]>th)]
summary['edges']={k:edges(k,1.65) for k in ['rail_ok','gate','nrst','pwm_in','pwm_in_r','pwm_l','pwm_r']}
(case/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(mode, len(data), snapshot(.024), {k:summary['edges'][k] for k in ['rail_ok','gate','nrst','pwm_l','pwm_r']})
