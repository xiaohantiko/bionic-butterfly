"""Compare the Allegro TEL exported by the actual LCEDA Pro app to our design pins."""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

here=Path(__file__).resolve().parent
path=Path(sys.argv[1]) if len(sys.argv)>1 else here/'lceda-export.tel'
data=path.read_text().split('$NETS')[1].split('$SCHEDULE')[0].strip()
expected=defaultdict(set)
design=json.loads((here.parent/'design.json').read_text())
for comp in design['components']:
    for pin in comp['pins']:
        if pin['net']:
            expected[pin['net']].add(comp['ref']+'.'+pin['number'])
actual={}
for line in re.sub(r',\s*\n\s*',' ',data).splitlines():
    net,endpoints=line.split(';')
    actual[net.strip().strip("'")]=set(endpoints.split())
mismatch={net:dict(missing=sorted(expected.get(net,set())-actual.get(net,set())),extra=sorted(actual.get(net,set())-expected.get(net,set()))) for net in set(expected)|set(actual) if expected.get(net)!=actual.get(net)}
result=dict(real_editor='LCEDA Pro 3.2.186',exported_nets=len(actual),design_nets=len(expected),exported_terminals=sum(map(len,actual.values())),all_nets_match=not mismatch,differences=mismatch)
print(json.dumps(result,indent=2))
if mismatch: raise SystemExit(1)
