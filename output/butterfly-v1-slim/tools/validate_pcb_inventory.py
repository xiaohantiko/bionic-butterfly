#!/usr/bin/env python3
"""Validate actual exported PCB pad networks and geometric clearances (not full DRC)."""
import argparse,json,pathlib,math,collections,sys
from validate_netlist import load_expected,compare
ROOT=pathlib.Path(__file__).resolve().parents[1]
def pad_box(q,scale):
 s=q['shape'];ang=math.radians(q.get('rotation',0));w,h=float(s[1])*scale,float(s[2])*scale
 # Conservative rectangular envelope for rounded/oval/ellipse pads. Exact for right-angle rectangles.
 ex=(abs(math.cos(ang))*w+abs(math.sin(ang))*h)/2;ey=(abs(math.sin(ang))*w+abs(math.cos(ang))*h)/2
 x,y=q['x']*scale,q['y']*scale
 return [x-ex,y-ey,x+ex,y+ey]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('inventory',type=pathlib.Path);ap.add_argument('--width-mm',type=float,default=10);ap.add_argument('--height-mm',type=float,default=28);ap.add_argument('--report',type=pathlib.Path,default=ROOT/'engineering/pcb-inventory-validation.json');args=ap.parse_args()
 d=json.loads(args.inventory.read_text());scale=d.get('mmPerUnit',.0254);a={};pads=[];refs=[]
 for c in d['components']:
  r=c['ref'];refs.append(r);a[r]={'pins':{str(q['number']):q.get('net') or None for q in c['pads']}}
  for q in c['pads']:pads.append({'ref':r,'pin':str(q['number']),'net':q.get('net') or None,'layer':q['layer'],'bbox':pad_box(q,scale)})
 conn=compare(load_expected(ROOT/'engineering/schematic-design.json',True),a,aliases={'NRESET':'nRESET'})
 conflicts=[];edges=[]
 for i,q in enumerate(pads):
  b=q['bbox'];edge=min(b[0],b[1],args.width_mm-b[2],args.height_mm-b[3])
  if edge<.15:edges.append({'ref':q['ref'],'pin':q['pin'],'clearanceMm':round(edge,6),'bboxMm':b})
  for z in pads[i+1:]:
   if q['ref']==z['ref'] or q['layer']!=z['layer']:continue
   dist=gap(q['bbox'],z['bbox'])
   if dist<.15:conflicts.append({'a':q['ref']+'.'+q['pin'],'b':z['ref']+'.'+z['pin'],'layer':q['layer'],'gapMm':round(dist,6),'sameNet':q['net']==z['net'],'aNet':q['net'],'bNet':z['net']})
 geom=json.loads((ROOT/'engineering/source-footprint-local-geometry.json').read_text())['components'];mirror={}
 for mode in ['X','Y']:
  errs=[]
  for c in d['components']:
   if c['layer']!=2 or c['ref'] not in geom:continue
   local={x['number']:x for x in geom[c['ref']]['pads']};a0=math.radians(c['rotation']);co,si=math.cos(a0),math.sin(a0)
   for q in c['pads']:
    v=local[str(q['number'])];x=v['xMm']*(-1 if mode=='X' else 1);y=v['yMm']*(-1 if mode=='Y' else 1)
    px=c['x']*scale+co*x-si*y;py=c['y']*scale+si*x+co*y;errs.append(math.hypot(px-q['x']*scale,py-q['y']*scale))
  mirror[mode]={'maxErrorMm':max(errs,default=None),'meanErrorMm':sum(errs)/len(errs) if errs else None,'padCount':len(errs)}
 # Returned primitive bbox includes text and pads; report as conservative extents, not body geometry.
 bbox_issues=[]
 for c in d['components']:
  b=c.get('bbox')
  if b:
   bb=[b[k]*scale for k in ['minX','minY','maxX','maxY']];edge=min(bb[0],bb[1],args.width_mm-bb[2],args.height_mm-bb[3])
   if edge<0:bbox_issues.append({'ref':c['ref'],'bboxMm':bb,'note':'Primitive bbox may include labels/silkscreen; not proof physical body exceeds outline.'})
 # Nominal package-body check: mechanical body sizes, not primitive bboxes with text.
 # Does not include maximum-tolerance courtyard, connector leads, shell or solder height.
 bodies={};body_edges=[];body_collisions=[]
 ic_sizes={'U1':(6,6),'U2':(3,2.5),'U3':(1.7,3),'U4':(2,2),'U5':(3,1.7),'Y1':(2,1.6)}
 for c in d['components']:
  r=c['ref'];name=geom.get(r,{}).get('footprintName','');dim=ic_sizes.get(r)
  if dim is None:
   for token,size in [('0402',(1,.5)),('0603',(1.6,.8)),('0805',(2,1.25))]:
    if token in name:dim=size;break
  if dim is None:continue
  w,h=dim;angle=math.radians(c['rotation']);ex=(abs(math.cos(angle))*w+abs(math.sin(angle))*h)/2;ey=(abs(math.sin(angle))*w+abs(math.cos(angle))*h)/2;x,y=c['x']*scale,c['y']*scale;b=[x-ex,y-ey,x+ex,y+ey]
  bodies[r]={'layer':c['layer'],'bboxMm':b,'nominalLocalBodyMm':dim}
  edge=min(b[0],b[1],args.width_mm-b[2],args.height_mm-b[3])
  if edge<0:body_edges.append({'ref':r,'outsideMm':-edge})
 for i,(r,a) in enumerate(bodies.items()):
  for s,b in list(bodies.items())[i+1:]:
   if a['layer']!=b['layer']:continue
   aa,bb=a['bboxMm'],b['bboxMm'];gx=max(aa[0]-bb[2],bb[0]-aa[2]);gy=max(aa[1]-bb[3],bb[1]-aa[3])
   if gx<0 and gy<0:body_collisions.append({'a':r,'b':s,'overlapXmm':-gx,'overlapYmm':-gy})
 out={'source':str(args.inventory),'evidence':d.get('evidence','Actual GUI-exported PCB inventory'),'components':len(d['components']),'pads':len(pads),'duplicateRefs':[r for r,n in collections.Counter(refs).items() if n>1],'connectivity':conn,'bottomMirrorFit':mirror,'padClearanceThresholdMm':.15,'crossComponentPadClearanceIssues':conflicts,'padEdgeIssues':edges,'primitiveBoundingBoxOutsideBoard':bbox_issues,'nominalBodyCheck':{'checkedComponents':len(bodies),'overlaps':body_collisions,'outsideBoard':body_edges,'limitation':'Nominal package dimensions only; maximum mechanical tolerances, courtyards, connector wires, height and shell still require separate review.'},'scope':'Actual pad-net and copper-pad envelope plus nominal-body checks only. No tracks/pours, maximum-tolerance courtyard, soldermask/paste, drill or full DRC validation.'}
 out['boardTargetMm']=[args.width_mm,args.height_mm]
 out['passed']=bool(conn['passed'] and not out['duplicateRefs'] and not conflicts and not edges and not body_collisions and not body_edges)
 args.report.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k not in ['connectivity','primitiveBoundingBoxOutsideBoard']},ensure_ascii=False,indent=2));print('Connectivity',conn['passed'],conn['actual_components'],conn['compared_pins']);print('Report',args.report)
 return 0 if out['passed'] else 1
if __name__=='__main__':sys.exit(main())
