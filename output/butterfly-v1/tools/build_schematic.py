import json,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
parts=json.load(open(root/'engineering/selected-parts.json'))['parts']
review=json.load(open(root/'engineering/pin-net-review.json'))
nets={c['ref']:{p['number']:p['net'] for p in c['pins']} for c in review['ics']}
nets['U1']['49']=nets['U1'].pop('EP','GND');nets['U4']['7']=nets['U4'].pop('EP','GND')
for p in review['passives']:nets[p['ref']]={str(i+1):n for i,n in enumerate(p['nets'])}
nets['Y1']=review['crystal']['pins']
# Three readable sheets, positions in 10mil. y increases upward.
sheets=[{'name':'01_MCU_RF','title':'01  MCU / RADIO / CLOCK','placements':{
 'U1':[300,550,0],'C1':[150,850,0],'C2':[340,850,0],'C3':[530,850,0],'C4':[720,850,0],
 'C5':[150,250,0],'C6':[350,250,0],'C7':[550,250,0],
 'Y1':[900,580,0],'C8':[790,400,0],'C9':[1010,400,0],'C10':[770,720,0],'L1':[1030,720,0],'R2':[900,250,0]},
 'notes':['nRF52832-QFAA-R7 / Internal LDO (DCDCEN=0)','32 MHz CL=8pF candidate; C8/C9=12pF starting values','Internal LFRC must be calibrated. EP49 and VSS to GND.','RF matching / antenna / crystal MPN require hardware qualification.']},
 {'name':'02_POWER_SERVO','title':'02  POWER / ACTUATOR SAFETY','placements':{
 'U3':[260,750,0],'C11':[90,580,0],'C12':[360,580,0],
 'JP1':[120,400,0],'JP2':[390,400,0],
 'U4':[800,750,0],'C16':[570,560,0],'C15':[790,560,0],'C17':[1020,560,0],
 'R3':[620,400,0],'R4':[900,400,0],'R5':[1020,870,0],'R6':[800,250,0],
 'U5':[300,200,90],'C18':[90,80,0],'R7':[590,80,0],'C19':[910,80,0]},
 'notes':['BAT_RAW: 2S, 8.4V maximum. Logic: 3.3V.','TPS709 EN intentionally floating (internal pull-up); never connect EN to 8.4V.','JP1 & JP2 default OPEN / DNP. Select ONLY ONE after actuator voltage is confirmed.','TPS22810 is NOT a current limiter. R6 Kelvin sense. C12 effective capacitance >=2.2uF.']},
 {'name':'03_IMU_IO_SENSE','title':'03  IMU / BATTERY SENSE / PWM','placements':{
 'U2':[330,730,0],'C13':[110,530,0],'C14':[330,530,0],'R1':[600,650,0],
 'R8':[800,820,0],'R9':[1040,820,0],'C20':[1040,670,0],
 'R10':[800,500,0],'R11':[1040,500,0],'C21':[1040,350,0],
 'R12':[240,320,0],'R14':[510,320,0],'R13':[240,100,0],'R15':[510,100,0]},
 'notes':['LSM6DSO: Mode 1, four-wire SPI. SDx/SCx tied to GND.','ADC divider resistors: 0.1%; MPN unqualified. Acquisition=40us, settle>=25ms.','PWM outputs: series 1k and 100k pull-down. No camera load on aircraft.','Firmware not implemented: arm/hold-to-run, 150ms link timeout, watchdog, latched stop.']}]
rows=[]
for sheet in sheets:
 sheet['parts']=[]
 for ref,xy in sheet.pop('placements').items():
  v=parts[ref]; d=v['device']; props=v.get('instanceProperties',{})
  row={'ref':ref,'device':d,'props':props,'x':xy[0],'y':xy[1],'rotation':xy[2],'nets':nets[ref]}
  sheet['parts'].append(row)
# No schematic wiring in placement phase; export actual pin geometry first.
js='''// Butterfly V1. Generated from reviewed pin map and observed library objects.
// Local engineering draft; not released for production.
(async()=>{
const DATA=__DATA__;
const schUuid='7f20ceb0e2e4178d',firstPage='5e143def43d87f4d';
const out={schematic:schUuid,pages:[],errors:[]};
try {
 await eda.dmt_EditorControl.openDocument(firstPage);
 // Replace only the five initial research placements in our newly created project.
 const initial=await eda.sch_PrimitiveComponent.getAll();
 for(const c of initial){if(['U1','U2','U3','U4','U5'].includes(c.getState_Designator()))await eda.sch_PrimitiveComponent.delete(c);}
 await eda.dmt_Schematic.modifySchematicName(schUuid,'Butterfly_Flight_V1');
 for(let idx=0;idx<DATA.length;idx++){
  const s=DATA[idx];const page=idx===0?firstPage:await eda.dmt_Schematic.createSchematicPage(schUuid);
  if(!page)throw Error('Cannot create page '+s.name);
  await eda.dmt_Schematic.modifySchematicPageName(page,s.name);
  await eda.dmt_EditorControl.openDocument(page);
  await new Promise(r=>setTimeout(r,800));
  const pageOut={uuid:page,name:s.name,parts:[]};out.pages.push(pageOut);
  await eda.sch_PrimitiveText.create(20,990,'BUTTERFLY V1  |  '+s.title,0,'#153A60','Arial',20,true);
  await eda.sch_PrimitiveText.create(20,-70,'ENGINEERING DRAFT  /  2026-09-08  /  NOT FLIGHT-TESTED',0,'#9D331F','Arial',12,true);
  for(let i=0;i<s.notes.length;i++)await eda.sch_PrimitiveText.create(20,-105-i*22,s.notes[i],0,'#414B57','Arial',10);
  for(const r of s.parts){
   const c=await eda.sch_PrimitiveComponent.create(r.device,r.x,r.y,undefined,r.rotation,false,!['C2','JP1','JP2'].includes(r.ref),true);
   if(!c)throw Error('Create failed '+r.ref);
   const p={designator:r.ref,otherProperty:r.props};
   if(r.props.Qualification==='UNQUALIFIED')Object.assign(p,{manufacturer:'',manufacturerId:'',supplier:'',supplierId:'',name:r.props.Value});
   await eda.sch_PrimitiveComponent.modify(c,p);
   const pins=await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
   pageOut.parts.push({ref:r.ref,id:c.getState_PrimitiveId(),nets:r.nets,pins});
  }
  await eda.sch_Document.save();await eda.dmt_EditorControl.zoomToAllPrimitives();
 }
}catch(e){out.errors.push(String(e));}
await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}),'Butterfly-V1-schematic-placements.json');
})().catch(e=>eda.sys_MessageBox.showInformationMessage(String(e),'Build error','OK'));
'''.replace('__DATA__',json.dumps(sheets,ensure_ascii=False,separators=(',',':')))
(root/'engineering/10-place-schematic.js').write_text(js)
(root/'engineering/schematic-design.json').write_text(json.dumps(sheets,ensure_ascii=False,indent=2))
print('Generated',sum(len(s['parts']) for s in sheets),'parts;',len(js),'characters')
