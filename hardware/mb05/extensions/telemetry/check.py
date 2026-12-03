import json
from pathlib import Path
import re
import sys

base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parents[1]/'control'))
from emulate import trial

results=[]
for case in ('normal','boot-high','usb','dip','timeout','bad-crc','lq-batch'):
    received=bytearray()
    replay=trial(case,base/'mb05-scope-log',received)
    lines=received.decode('ascii').splitlines()
    assert len(lines)==3,(case,lines)
    for index,line in enumerate(lines):
        match=re.fullmatch(r'MB05,seq=(\d+),run=([01]),rail=([01])',line)
        assert match and int(match[1])==index
        expect=case in ('normal','timeout','bad-crc')
        assert int(match[2])==int(expect) and int(match[3])==int(expect),(case,line)
    results.append({**replay,'uart_lines':lines})
(base/'results.json').write_text(json.dumps(results,indent=2)+'\n')
print('Seven ARM runs; 21 decoded telemetry snapshots.')
