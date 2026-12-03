#!/usr/bin/env python3
from pathlib import Path
import json,math,sys
R=Path(__file__).resolve().parents[1]
a=json.loads((R/'engineering/actual-slim-pcb-inventory.json').read_text())
b=json.loads((R/'engineering/predicted-slim-inventory.json').read_text())
A={c['ref']:c for c in a['components']};B={c['ref']:c for c in b['components']}
errors=[];deltas=[]
if set(A)!=set(B):errors.append({'component_set_mismatch':True})
for ref,c in A.items():
 if ref not in B:continue
 d=B[ref]
 if c['layer']!=d['layer']:errors.append({'ref':ref,'layer_mismatch':True})
 ap={str(q['number']):q for q in c['pads']};bp={str(q['number']):q for q in d['pads']}
 if set(ap)!=set(bp):errors.append({'ref':ref,'pad_set_mismatch':True});continue
 for pin,x in ap.items():
  y=bp[pin];err=math.hypot(x['x']-y['x'],x['y']-y['y'])*.0254;deltas.append(err)
  if err>.006:errors.append({'ref':ref,'pin':pin,'position_delta_mm':err})
  if (x.get('net') or '')!=(y.get('net') or ''):errors.append({'ref':ref,'pin':pin,'net_mismatch':[x.get('net'),y.get('net')]})
  if x['shape']!=y['shape']:
   # Native import may round numeric pad shape dimensions by sub-micron amounts.
   if x['shape'][0]!=y['shape'][0] or len(x['shape'])!=len(y['shape']) or any(abs(float(xx)-float(yy))*.0254>.003 for xx,yy in zip(x['shape'][1:],y['shape'][1:])):errors.append({'ref':ref,'pin':pin,'shape_mismatch':True})
r={'passed':not errors,'actual_components':len(A),'checked_pads':len(deltas),'max_pad_position_delta_mm':max(deltas,default=None),'errors':errors,'scope':'GUI readback vs planned transformed actual pads; not routing or full DRC.'}
(R/'engineering/import-position-validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));sys.exit(0 if r['passed'] else 1)
