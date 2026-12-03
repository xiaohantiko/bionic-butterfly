"""Run the actuator-output slice in ngspice; accepts a CLI or NGSPICE_LIBRARY path."""
import csv
import ctypes
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent


def simulate(path):
    if shutil.which("ngspice"):
        subprocess.run(["ngspice", "-b", path.name], cwd=path.parent, check=True, capture_output=True)
    else:
        lib = ctypes.CDLL(os.environ["NGSPICE_LIBRARY"])
        callback_type = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
        messages = []
        def message(raw, ident, user):
            messages.append(raw.decode(errors='replace'))
            return 0
        callback = callback_type(message)
        lib.ngSpice_Init(callback, None, None, None, None, None, None)
        old = Path.cwd()
        try:
            os.chdir(path.parent)
            assert lib.ngSpice_Command(b'source case.cir') == 0, messages
        finally:
            os.chdir(old)
        assert (path.parent/'trace.dat').exists(), messages


def main():
    template = (BASE/'servo-rail.cir').read_text()
    cases = []
    for name,voltage,resistance,peak in [('stiff',7.4,.15,1.25),('soft',6.6,.6,2),('mid',7.4,.35,2)]:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'case.cir'
            path.write_text(template.replace('source_v=7.4',f'source_v={voltage}').replace('feed_r=0.15',f'feed_r={resistance}').replace('peak_a=1.25',f'peak_a={peak}'))
            simulate(path)
            rows = [[float(z) for z in line.split()] for line in (path.parent/'trace.dat').read_text().splitlines()[1:]]
        load = [r for r in rows if .004 <= r[0] <= .0099]
        low = min(r[1] for r in load)
        expected = (voltage-peak*(resistance+.11+.01))/(1+(resistance+.11+.01)/137000)
        assert abs(low-expected)<.001 and max(abs(r[2]-r[1]*10/137) for r in load) < 1e-5
        assert (low < 5.48) == (name=='soft')
        cases.append(dict(case=name,open_V=voltage,source_equiv_ohm=resistance,pulse_A=peak,loaded_ACT_V=round(low,5),analytic_V=round(expected,5),below_nominal_5V48=bool(low<5.48)))
        with (BASE/(name+'.csv')).open('w',newline='') as out:
            writer=csv.writer(out);writer.writerow(['t_s','ACT_V_V','ACT_MON_V','feed_A']);writer.writerows(rows[::10])
    (BASE/'results.json').write_text(json.dumps(cases,indent=2)+'\n')
    print(json.dumps(cases,indent=2))


if __name__=='__main__':
    main()
