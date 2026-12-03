#!/usr/bin/env python3
from pathlib import Path
import json
p=Path(__file__).resolve().parent
place=json.loads((p/'actual-schematic-placements.json').read_text())
wiring=json.loads((p/'actual-schematic-wiring.json').read_text())
parts=json.loads((p/'selected-parts.json').read_text())['parts']
interfaces=json.loads((p/'Butterfly-V1-with-interfaces.merge-report.json').read_text())['connections']
data=[]
for page in place['pages']:
 wpage=next(x for x in wiring['pages'] if x['uuid']==page['uuid'])
 pageparts=[]
 for c in page['parts']:
  ref=c['ref'];pr=parts[ref];props=dict(pr.get('device',{}).get('otherProperty',{}));props.update(pr.get('instanceProperties',{}))
  value=props.get('Value') or (pr.get('value') if ref.startswith(('C','R','L','Y')) else None)
  pageparts.append({'ref':ref,'id':c['id'],'value':value if ref.startswith(('C','R','L','Y')) else None})
 data.append({'uuid':page['uuid'],'name':page['name'],'parts':pageparts,'wires':wpage['wired'],
 'interfaces':[{'wire':i['wireId'],'net':i['net'],'x':i['pinEndpoint'][0],'y':-i['pinEndpoint'][1],'ex':i['wireEnd'][0],'ey':-i['wireEnd'][1]} for i in interfaces if i['page']==page['name']]})
header='''/* LCEDA Pro V3.2.186: minimal schematic presentation cleanup.
 * Official APIs: sch_PrimitiveAttribute.{getAll,modify}, sch_PrimitiveWire.{get,modify},
 * sch_PrimitiveComponent.{get,delete}, sch_ManufactureData.getNetlistFile.
 * All NET strings preserved. Component, pin and interface positions preserved.
 * 3-page preflight before edits; ENET compared after first port deletion and again at end.
 * API schematic Y increases upward (native source Y uses the opposite sign).
 */
(async()=>{
'''
code=r'''
const result={startedAt:new Date().toISOString(),pages:[],errors:[],connectivityUnchanged:false};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const canonicalNet=n=>n==='nRESET'?'NRESET':n;
const fail=m=>{throw new Error(m);};
const same=(a,b)=>Math.abs(a-b)<0.001;
const attrSnapshot=a=>({x:a.getState_X(),y:a.getState_Y(),rotation:a.getState_Rotation(),color:a.getState_Color(),fontName:a.getState_FontName(),fontSize:a.getState_FontSize(),bold:a.getState_Bold(),italic:a.getState_Italic(),underLine:a.getState_UnderLine(),alignMode:a.getState_AlignMode(),fillColor:a.getState_FillColor(),key:a.getState_Key(),value:a.getState_Value(),keyVisible:a.getState_KeyVisible(),valueVisible:a.getState_ValueVisible()});
async function netlist(name){
 const file=await eda.sch_ManufactureData.getNetlistFile(name,'JLCEDA');
 if(!file)fail('Actual ENET export failed: '+name);
 const data=JSON.parse(await file.text());
 if(!data.components)fail('Unexpected ENET schema');
 return {file,data};
}
function electricalSignature(d){
 const rows=Object.values(d.components).map(c=>({ref:c.props.Designator,device:c.props.Device,footprint:c.props.Footprint,bom:c.props['Add into BOM'],pcb:c.props['Convert to PCB'],mpn:c.props['Manufacturer Part'],pins:Object.entries(c.pinInfoMap).map(([pin,v])=>[pin,v.net]).sort((a,b)=>a[0].localeCompare(b[0]))}));
 rows.sort((a,b)=>a.ref.localeCompare(b.ref));return JSON.stringify(rows);
}
function oneSegment(w){
 let l=w.getState_Line();if(Array.isArray(l)&&l.length===1&&Array.isArray(l[0]))l=l[0];
 if(!Array.isArray(l)||l.length!==4||l.some(x=>typeof x!=='number'))fail('Expected one straight wire: '+w.getState_PrimitiveId());
 return l;
}
async function attrsFor(id){return await eda.sch_PrimitiveAttribute.getAll(id);}
async function netAttribute(id,expected){
 // V3.2.186 exposes native ATTR NET through the public API as key Name.
 const aa=(await attrsFor(id)).filter(a=>a.getState_Key()==='NET'||a.getState_Key()==='Name');
 if(aa.length!==1)fail('Expected exactly one wire Name/NET attr: '+id);
 if(canonicalNet(aa[0].getState_Value())!==canonicalNet(expected))fail('NET does not match reviewed wire: '+id);
 return aa[0];
}
const plans=[];
try{
 await eda.dmt_EditorControl.openDocument(DATA[0].uuid);await sleep(250);
 const before=await netlist('Butterfly-V1-before-polish');
 const signature=electricalSignature(before.data);
 if(Object.keys(before.data.components).length!==52)fail('Expected 52 electrical components before polish');
 result.beforeSignature=signature;
 // Preflight every target on all 3 pages. No mutation occurs in this loop.
 for(const pg of DATA){
  await eda.dmt_EditorControl.openDocument(pg.uuid);await sleep(200);
  const plan={uuid:pg.uuid,name:pg.name,wires:[],attrs:[],ports:[]};plans.push(plan);
  const pinByRef={};
  for(const rec of pg.parts){
   const c=await eda.sch_PrimitiveComponent.get(rec.id);if(!c)fail('Missing component '+rec.ref);
   const aa=await attrsFor(rec.id),ref=aa.find(a=>a.getState_Key()==='Designator');
   if(!ref||ref.getState_Value()!==rec.ref)fail('Wrong component ref '+rec.ref);
   const pins=await c.getAllPins();pinByRef[rec.ref]=pins;
   if(rec.value){
    const value=aa.find(a=>a.getState_Key()==='Value'),name=aa.find(a=>a.getState_Key()==='Name');
    if(!value)fail('Missing Value attr for '+rec.ref);
    const actualValue=value.getState_Value();
    const displayValue=actualValue&&String(actualValue).trim()?actualValue:rec.value;
    const xs=pins.map(p=>p.getState_X()),ys=pins.map(p=>p.getState_Y());
    const x=(Math.min(...xs)+Math.max(...xs))/2,y=Math.min(...ys)-18;
    plan.attrs.push({id:value.getState_PrimitiveId(),before:attrSnapshot(value),patch:{value:String(displayValue),valueVisible:true,keyVisible:false,x,y,rotation:0,alignMode:4,fontSize:7,fontName:'Arial',color:'#172B3A',bold:false}});
    if(name)plan.attrs.push({id:name.getState_PrimitiveId(),before:attrSnapshot(name),patch:{valueVisible:false,keyVisible:false}});
   }
  }
  for(const rec of pg.wires){
   const w=await eda.sch_PrimitiveWire.get(rec.wire);if(!w)fail('Missing reviewed wire '+rec.wire);
   const pin=pinByRef[rec.ref].find(p=>String(p.getState_PinNumber())===rec.pin);if(!pin)fail('Missing reviewed pin '+rec.ref+'.'+rec.pin);
   const x=pin.getState_X(),y=pin.getState_Y(),r=pin.getState_Rotation();
   const dx=Math.round(Math.cos(r*Math.PI/180)),dy=Math.round(Math.sin(r*Math.PI/180));
   const old=oneSegment(w),oldEnd=[x+30*dx,y+30*dy],newEnd=[x+40*dx,y+40*dy];
   const match=(a,b,c,d)=>same(old[0],a)&&same(old[1],b)&&same(old[2],c)&&same(old[3],d);
   const original=match(x,y,...oldEnd)||match(...oldEnd,x,y),already=match(x,y,...newEnd)||match(...newEnd,x,y);
   if(!original&&!already)fail('Wire path changed since review '+rec.ref+'.'+rec.pin);
   const na=await netAttribute(rec.wire,rec.net);
   const ex=newEnd[0],ey=newEnd[1];
   const patch={x:ex+(dx>=0?4:-4),y:ey+4,rotation:0,alignMode:dx<0?9:3,fontSize:7,fontName:'Arial',color:'#264F3C',bold:false,keyVisible:false,valueVisible:true};
   if(dy!==0){patch.x=ex+4;patch.y=ey+dy*4;patch.alignMode=3;}
   plan.wires.push({id:rec.wire,before:old,line:[x,y,ex,ey],net:na.getState_Value()});
   plan.attrs.push({id:na.getState_PrimitiveId(),before:attrSnapshot(na),patch});
   const port=await eda.sch_PrimitiveComponent.get(rec.port);
   if(port){
    const pa=await attrsFor(rec.port),name=pa.find(a=>a.getState_Key()==='Name'),des=pa.find(a=>a.getState_Key()==='Designator'),symbol=pa.find(a=>a.getState_Key()==='Symbol');
    if(des&&des.getState_Value())fail('Refusing to delete a real component '+rec.port);
    if(!name||canonicalNet(name.getState_Value())!==canonicalNet(rec.net)||!symbol||symbol.getState_Value()!=='7172c89380aaa3ef')fail('Unexpected port identity '+rec.port);
    plan.ports.push({id:rec.port,wire:rec.wire,net:name.getState_Value(),x:port.getState_X(),y:port.getState_Y(),rotation:port.getState_Rotation()});
   }
  }
  // Existing real copper-interface wires stay in place; only their NET text is restyled.
  for(const rec of pg.interfaces){
   const w=await eda.sch_PrimitiveWire.get(rec.wire);if(!w)fail('Missing interface wire '+rec.wire);
   const na=await netAttribute(rec.wire,rec.net);
   plan.attrs.push({id:na.getState_PrimitiveId(),before:attrSnapshot(na),patch:{x:rec.ex-4,y:rec.ey+4,rotation:0,alignMode:9,fontSize:7,fontName:'Arial',color:'#264F3C',bold:false,keyVisible:false,valueVisible:true}});
  }
 }
 // Delete one confirmed redundant GND port, then prove names still drive the same ENET.
 const trial=plans.flatMap(p=>p.ports.map(t=>({...t,page:p.uuid}))).find(t=>t.net==='GND');
 if(trial){
  await eda.dmt_EditorControl.openDocument(trial.page);await sleep(150);
  if(!await eda.sch_PrimitiveComponent.delete(trial.id))fail('Trial netport deletion failed');
  await eda.sch_Document.save();await sleep(250);
  const test=await netlist('Butterfly-V1-polish-trial');
  if(electricalSignature(test.data)!==signature){
   await eda.sch_PrimitiveComponent.createNetPort('BI',trial.net,trial.x,trial.y,trial.rotation,false);
   await eda.sch_Document.save();fail('Trial changed ENET; trial port restored; no bulk changes applied');
  }
  result.trialConnectivityUnchanged=true;
 }
 for(const pg of plans){
  await eda.dmt_EditorControl.openDocument(pg.uuid);await sleep(150);
  for(const w of pg.wires){
   // No net/name argument is supplied: only the outer endpoint changes.
   if(!await eda.sch_PrimitiveWire.modify(w.id,{line:w.line}))fail('Wire presentation edit failed '+w.id);
  }
  for(const a of pg.attrs)if(!await eda.sch_PrimitiveAttribute.modify(a.id,a.patch))fail('Attribute presentation edit failed '+a.id);
  for(const port of pg.ports){
   if(trial&&port.id===trial.id)continue;
   if(await eda.sch_PrimitiveComponent.get(port.id))if(!await eda.sch_PrimitiveComponent.delete(port.id))fail('Port deletion failed '+port.id);
  }
  await eda.sch_Document.save();
  await eda.dmt_EditorControl.zoomToAllPrimitives();
  result.pages.push({name:pg.name,wiresExtended:pg.wires.length,attributesEdited:pg.attrs.length,netportsRemoved:pg.ports.length});
 }
 await sleep(350);
 const after=await netlist('Butterfly-V1-polished');
 result.afterSignature=electricalSignature(after.data);
 if(result.afterSignature!==signature)fail('FINAL ENET CHANGED. Keep project open for diagnosis; do not update PCB. Before/after signatures are in the result file.');
 result.connectivityUnchanged=true;
 result.drc=await eda.sch_Drc.check(true,false,true);
 await eda.sys_FileSystem.saveFile(after.file);
 result.status='PASS: 52-component ENET unchanged; values and label positions updated';
}catch(e){result.errors.push(String(e));result.status='FAILED';}
result.finishedAt=new Date().toISOString();
await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}),'Butterfly-V1-polish-result.json');
await eda.sys_MessageBox.showInformationMessage(JSON.stringify({status:result.status,connectivityUnchanged:result.connectivityUnchanged,pages:result.pages,errors:result.errors}), 'Schematic polish', 'OK');
})().catch(e=>eda.sys_MessageBox.showInformationMessage(String(e),'Schematic polish error','OK'));
'''
(p/'24-polish-schematic.js').write_text(header+'const DATA='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n'+code)
print(p/'24-polish-schematic.js',sum(len(d['wires']) for d in data),'wires',sum(len(d['interfaces']) for d in data),'interface wires')
