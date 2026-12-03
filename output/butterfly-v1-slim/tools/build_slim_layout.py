#!/usr/bin/env python3
"""52component10x28mm un-routed placement draft, transformed from actual imported pads."""
import json,pathlib,math,copy
ROOT=pathlib.Path(__file__).resolve().parents[1];P=ROOT/'engineering';S=.0254
source=json.loads((P/'source-v1-final-inventory.json').read_text());byref={c['ref']:c for c in source['components']}
RAW={
'U1':(5,19,0,1),'U2':(7.5,12.5,0,1),'U3':(3,7.1,0,2),'U4':(5,6,270,1),'U5':(7,6.3,0,2),
'C1':(2.2,14.7,270,1),'C2':(4.4,21.8,90,2),'C3':(3.68,23.35,90,1),'C4':(.95,18.4,90,1),'C5':(8.85,16,0,1),'C6':(1.7,22.6,180,1),'C7':(.95,16,270,1),
'Y1':(2.08,24,180,1),'C8':(2.2,25.8,90,1),'C9':(.48,23.45,90,1),'C10':(4.8,23,180,1),'L1':(5.2,24.3,90,1),
'C11':(6.3,8.7,0,2),'C12':(1.8,10.5,90,2),'C13':(7,11,270,2),'C14':(9.15,10.6,270,1),'R1':(8.8,19.5,90,2),'R2':(8,21,90,2),
'JP1':(3.3,13.05,90,1),'JP2':(5,13.05,90,1),'R3':(3.5,5.7,90,1),'R4':(2.8,4.5,90,1),'C15':(3,7,180,1),'C16':(5,3.3,180,1),'C17':(4,11,180,1),'R5':(3.2,8.6,90,1),'R6':(6.8,8.6,90,1),
'C18':(4.6,5,180,2),'R7':(5,9.7,0,2),'C19':(5,11.2,0,2),'R8':(2.8,15.7,90,2),'R9':(4.1,15.7,90,2),'C20':(5.4,15.7,90,2),'R10':(3,14,90,2),'R11':(4.2,14,90,2),'C21':(5.4,14,90,2),
'R12':(8,15.8,90,2),'R13':(8,14.2,90,2),'R14':(9.3,15.8,90,2),'R15':(9.3,14.2,90,2),
'J1':(2.8,1.2,0,1),'J2':(1.2,3.4,90,1),'J3':(8.8,3.4,90,1),'J4':(6.1,1.2,180,2),'J5':(2.46,27,0,2),'J6':(2.8,3.5,0,2),'ANT1':(4.9,26.8,0,1)}
assert set(RAW)==set(byref), (set(RAW)-set(byref),set(byref)-set(RAW))
placements={r:{'ref':r,'id':byref[r]['id'],'xMm':v[0],'yMm':v[1],'rotation':v[2],'layer':v[3]} for r,v in RAW.items()}
plan={'schema':'butterfly.slim-layout-plan/1','status':'PREDICTED_UNROUTED_LAYOUT_DRAFT','widthMm':10,'heightMm':28,'copperLayers':4,'source':'source-v1-final-inventory.json','coordinates':'mm, component origin, y positive up, angle CCW; bottom localYmirror; interface origin pin1','placements':placements,'constraints':{'componentsPreserved':52,'padsPreserved':183,'padClearanceMm':.15,'padToEdgeMm':.15,'routingCompleted':False,'copperPourCompleted':False,'footprintsChanged':False,'padSizesChanged':False},'notes':['MCU at(5,19)rotation0; RF and crystal face the y28tip, power and actuator wires occupy y0..10end.','C4/C7left-side capacitors rotated vertically for narrow width; all MCU main decoupling retained top.','C13 IMU supply bypass moves bottom with a short paired-via route required.','No manufactured stackup/RF antenna/current-carrying traces/flight success validated.']}
(P/'slim-layout-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
# Work from actual pad vectors; inverse old rotation/side, then apply new side/rotation.
d=copy.deepcopy(source)
for c in d['components']:
 p=placements[c['ref']];a=math.radians(c['rotation']);co,si=math.cos(a),math.sin(a);b=math.radians(p['rotation']);cb,sb=math.cos(b),math.sin(b)
 for q in c['pads']:
  dx=(q['x']-c['x'])*S;dy=(q['y']-c['y'])*S;u=co*dx+si*dy;v=-si*dx+co*dy
  if c['layer']==2:v=-v
  base_angle=(q['rotation']-c['rotation'])*(-1 if c['layer']==2 else 1)
  if p['layer']==2:v=-v
  q['x']=(p['xMm']+cb*u-sb*v)/S;q['y']=(p['yMm']+sb*u+cb*v)/S;q['rotation']=(p['rotation']+base_angle*(-1 if p['layer']==2 else 1))%360;q['layer']=p['layer']
 c.update({'x':p['xMm']/S,'y':p['yMm']/S,'rotation':p['rotation'],'layer':p['layer'],'bbox':None})
d['evidence']='PREDICTED10x28mm geometry from actual v1 pads; require actual Slim PCB GUI readback after import';d['boardTargetMm']=[10,28]
(P/'predicted-slim-inventory.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print('Wrote52placements and183predicted actual-shape pads.')
