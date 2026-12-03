import json,pathlib,math
p=pathlib.Path(__file__).resolve().parents[1]/'engineering';d=json.loads((p/'actual-pcb-inventory.json').read_text());plan=json.loads((p/'pcb-layout-plan.json').read_text());fix={}
for c in d['components']:
 if c['layer']==2:fix[c['ref']]={'xMm':c['x']*.0254,'yMm':c['y']*.0254,'rotation':(c['rotation']+180)%360,'layer':2}
for r,x,y,rot,layer in [('U2',9.5,11.88,180,1),('C13',11.3,13.56,0,1),('C6',5.4,3.7,270,1),('J1',20.8,6.6,90,1),('J2',16.7,12.8,0,1),('J3',16.7,1.2,0,1),('J4',12.9,12.8,0,1),('ANT1',1.2,6.9,90,1),('J5',11.54,12.7,180,2),('J6',10,1.2,180,2)]:fix[r]={'xMm':x,'yMm':y,'rotation':rot,'layer':layer}
for r,v in fix.items():
 plan['placements'][r].update(v)
plan['status']='UNROUTED_ENGINEERING_DRAFT_REV2_ACTUAL_ORIGINS';plan['coordinates']='mm, component origin, top-view y positive, positive rotation CCW. Actual bottom footprint mirror is local Y. Copper interface origin is pad1.'
plan['correctionFromActualInventory']={'source':'actual-pcb-inventory.json','bottomMirror':'Y; original X-mirror plan restored by adding180deg to bottom rotations','interfaceOrigin':'pin1, not row center','changedRefs':list(fix)}
(p/'pcb-layout-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
(p/'pcb-layout-corrections.json').write_text(json.dumps(fix,ensure_ascii=False,indent=2)+'\n')
js='''// Geometry corrections from actual52part183padinventory: localYmirror onBOTTOM; interface origin=pad1.
// Position/rotation only. No routing, copper, nets, footprints or manufacturing output changed.
(async()=>{
const MM=n=>n/.0254;
const FIX=__FIX__;
const items=await eda.pcb_PrimitiveComponent.getAll();
const map=new Map(items.map(c=>[c.getState_Designator(),c]));
for(const ref of Object.keys(FIX)) if(!map.has(ref))throw Error('Missing '+ref);
const out={status:'UNROUTED_DRAFT_REV2',moved:[],errors:[]};
try{
 for(const[ref,p]of Object.entries(FIX)){
  const c=await eda.pcb_PrimitiveComponent.modify(map.get(ref),{x:MM(p.xMm),y:MM(p.yMm),rotation:p.rotation,layer:p.layer});
  if(!c)throw Error('Move failed '+ref);out.moved.push({ref,...p});
 }
 await eda.pcb_Document.save();await eda.dmt_EditorControl.zoomToAllPrimitives();
}catch(e){out.errors.push(String(e));}
await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}),'Butterfly-V1-PCB-layout-corrections.json');
})();
'''.replace('__FIX__',json.dumps(fix,ensure_ascii=False,indent=2));(p/'23-fix-pcb-layout-actual.js').write_text(js)
# Update fresh layout script with the corrected plan; preserve U1 actual-pad guard.
s=(p/'22-pcb-layout-template.js').read_text();start=s.index('  const LAYOUT = ')+len('  const LAYOUT = ');end=s.index(';\n  const KEY_PADS',start);s=s[:start]+json.dumps(plan['placements'],ensure_ascii=False,indent=2)+s[end:];(p/'22-pcb-layout-template.js').write_text(s)
# Predict positions by transforming actual pad coordinates, not reusing nominal footprint models.
for c in d['components']:
 if c['ref'] not in fix:continue
 v=fix[c['ref']];theta=math.radians(v['rotation']-c['rotation']);co,si=math.cos(theta),math.sin(theta)
 for q in c['pads']:
  dx=q['x']-c['x'];dy=q['y']-c['y'];q['x']=v['xMm']/.0254+co*dx-si*dy;q['y']=v['yMm']/.0254+si*dx+co*dy;q['rotation']=(q['rotation']+v['rotation']-c['rotation'])%360
 c.update({'x':v['xMm']/.0254,'y':v['yMm']/.0254,'rotation':v['rotation'],'bbox':None})
d['evidence']='PREDICTED corrected inventory transformed from actual pad coordinates; needs GUI readback, not actual validation'
(p/'predicted-pcb-inventory-corrected.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print('Corrections',len(fix))
