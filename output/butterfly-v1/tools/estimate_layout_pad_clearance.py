import json,pathlib,math
p=pathlib.Path(__file__).resolve().parents[1]/'engineering';plan=json.loads((p/'pcb-layout-plan.json').read_text());geom=json.loads((p/'footprint-local-geometry.json').read_text())['components'];review=json.loads((p/'pin-net-review.json').read_text());pn={c['ref']:c['pins'] for c in review['interfaces']}
for r,n in [('J1',3),('J2',3),('J3',3),('J4',2),('J5',5),('J6',3),('ANT1',2)]:
 pitch=1.27 if r=='J5' else 2.2;w=.9 if r=='J5' else 1.4;h=.9 if r=='J5' else 1.8
 geom[r]={'pads':[{'number':str(i+1),'xMm':i*pitch,'yMm':0,'angle':0,'widthMm':w,'heightMm':h,'net':pn[r][str(i+1)]} for i in range(n)]}
pads=[]
for r,l in plan['placements'].items():
 a=l['rotation']*math.pi/180;co,si=math.cos(a),math.sin(a)
 for q in geom[r]['pads']:
  x,y=q['xMm'],q['yMm'];ang=q['angle']+l['rotation']
  if l['layer']==2:y=-y;ang=l['rotation']-q['angle']
  xw=l['xMm']+co*x-si*y;yw=l['yMm']+si*x+co*y;t=ang*math.pi/180
  w=abs(math.cos(t))*q['widthMm']+abs(math.sin(t))*q['heightMm'];h=abs(math.sin(t))*q['widthMm']+abs(math.cos(t))*q['heightMm']
  pads.append({'ref':r,'pin':q['number'],'net':q['net'],'layer':l['layer'],'x':xw,'y':yw,'bbox':[xw-w/2,yw-h/2,xw+w/2,yw+h/2]})
problems=[]
for i,a in enumerate(pads):
 for b in pads[i+1:]:
  if a['ref']==b['ref'] or a['layer']!=b['layer']:continue
  aa,bb=a['bbox'],b['bbox'];gx=max(aa[0]-bb[2],bb[0]-aa[2],0);gy=max(aa[1]-bb[3],bb[1]-aa[3],0);gap=math.hypot(gx,gy)
  if gap<.15:problems.append({'a':a['ref']+'.'+a['pin'],'b':b['ref']+'.'+b['pin'],'gap':round(gap,4),'sameNet':a['net']==b['net']})
print(json.dumps(problems,indent=2));print('edge',[(q['ref'],q['pin'],q['bbox']) for q in pads if min(q['bbox'][0],q['bbox'][1],22-q['bbox'][2],14-q['bbox'][3])<.15]);
(p/'pcb-layout-estimated-padcheck.json').write_text(json.dumps({'basis':'Pre-import estimate from actual exported footprint local pad geometry. Bottom uses actual confirmed Y mirror; does NOT replace actual inventory/DRC. Interfaces use imported pad1-origin copper templates.','problems':problems,'pads':pads},indent=2))
