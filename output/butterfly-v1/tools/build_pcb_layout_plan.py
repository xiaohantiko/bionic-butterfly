import json,math,pathlib
p=pathlib.Path(__file__).resolve().parents[1]/'engineering'
docs=json.loads((p/'references/exported-library-docs.json').read_text())
net=json.loads((p/'Butterfly-V1-actual.enet').read_text());parts={c['props']['Designator']:c for c in net['components'].values()}
# mm, top-view positive y, counter-clockwise positive angle. Bottom local-Y mirroring confirmed from actual183padinventory. Interface origin=pad1.
raw={
'U1':(9,7,90,1),'U2':(9.5,11.88,180,1),'U3':(16.0,3.299999999999999,180,2),'U4':(16.8,7.2,180,1),'U5':(17.500000000000004,6.500000000000002,180,2),
'C1':(13.3,4.2,0,1),'C2':(6.1999999999999975,6.400000000000001,180,2),'C3':(4.65,5.6,180,1),'C4':(10,2.3,270,1),'C5':(12,10.85,90,1),'C6':(5.4,3.7,270,1),'C7':(12,2.95,270,1),
'Y1':(4,4,270,1),'C8':(2.2,4.2,180,1),'C9':(4.35,2,270,1),'C10':(5,6.7,270,1),'L1':(3.7,7.2,180,1),
'C11':(12.849999999999994,2.5,180,2),'C12':(19.71999999999999,2.3499999999999996,0,2),'C13':(11.3,13.56,0,1),'C14':(6.95,12.8,180,1),'R1':(8.5,10.8,180,2),'R2':(7.0000000000000036,10.0,180,2),
'JP1':(14.8,10.3,90,1),'JP2':(16.5,10.3,90,1),'R3':(12.399999999999995,9.0,180,2),'R4':(15.800000000000002,10.199999999999998,180,2),'C15':(19,8,0,1),'C16':(14.35,6.6,90,1),'C17':(18,3,0,1),'R5':(18.4,9.5,0,1),'R6':(18.8,4.7,0,1),
'C18':(19.8,8.300000000000004,0,2),'R7':(16.300000000000004,8.800000000000002,180,2),'C19':(14.600000000000001,8.800000000000006,180,2),'R8':(12.3,4.8,180,2),'R9':(12.3,6.099999999999999,180,2),'C20':(12.3,7.3999999999999995,180,2),'R10':(14.000000000000002,5.0,180,2),'R11':(13.999999999999998,6.1999999999999975,180,2),'C21':(13.999999999999998,7.3999999999999995,180,2),
'R12':(12.2,10.0,180,2),'R13':(13.8,10.0,180,2),'R14':(12.2,11.3,180,2),'R15':(13.8,11.3,180,2),
'J1':(20.8,6.6,90,1),'J2':(16.7,12.8,0,1),'J3':(16.7,1.2,0,1),'J4':(12.9,12.8,0,1),'J5':(11.54,12.7,180,2),'J6':(10,1.2,180,2),'ANT1':(1.2,6.9,90,1)}
assert len(raw)==52
neighbors={
'U1':'ANT30 points left; XC34/35 left-lower; VDD13 upper-right; VDD48 lower-right; VDD36 lower-left. See actual local pads.',
'U2':'Top quiet region; rotation180 puts SPI12/13/14 toward U1. Keep servo return on right.',
'U3':'Bottom power zone to free edge-wire pads. Verify mirrored IN/OUT pad orientation after import; C11/C12 targets use actual bottom Y mirror with rotation180.',
'U4':'Rotation180: VIN6 left-lower, VOUT1 right-lower; input cap C16 left, shunt R6 lower-right.',
'U5':'Bottom near R6; Kelvin pair changes layers together. Verify actual mirrored pad locations before routing.',
'C1':'U1.1 DEC1, outward from right-lower edge; pin1 toward U1.',
'C2':'U1.32 DEC2 DNP, bottom footprint. Avoid RF return and EP via locations.',
'C3':'U1.33 DEC3; pin1 faces right toward MCU. Same top side, ground via adjacent.',
'C4':'U1.46 DEC4 at lower edge; pin1 toward top/MCU.',
'C5':'U1.13 VDD upper-right; pin1 toward bottom/MCU.',
'C6':'U1.36 VDD left-lower; pin1 toward top/MCU.',
'C7':'U1.48 VDD lower-right; pin1 toward top/MCU.',
'Y1':'U1.34/.35; actual 2016 footprint rotated270. Keep routes direct with C8/C9 branches; candidate crystal still UNQUALIFIED.',
'C8':'Y1.1 HFXO_1 load cap.', 'C9':'Y1.3 HFXO_2 load cap.',
'C10':'Pin1 at (5,7.12) RF_SOC, pin2 at (5,6.28) GND; short RF to U1.30, ground path toward U1.31.',
'L1':'Pin1 at (4.12,7.2) RF_SOC, pin2 at (3.28,7.2) RF_50OHM; inline between C10/U1 and ANT1.',
'C11':'U3.IN; placement provisional until actual bottom mirroring verified.', 'C12':'U3.OUT; placement provisional until actual bottom mirroring verified.',
'C13':'U2.5 VDDIO (10,12.892), cap above-right; body clearance reviewed.', 'C14':'U2.8 VDD (8.238,12.63), cap on left side.',
'R1':'IMU CS pull-up underside near MCU-to-IMU SPI exit.', 'R2':'U1.24 reset upper-left, bottom near test pads.',
'JP1':'BAT_RAW to SERVO_IN option; default DNP/open. Never close both JP1 and JP2.',
'JP2':'SERVO_EXT to SERVO_IN option; default DNP/open. Never close both JP1 and JP2.',
'C15':'U4.3 CT on right-upper side.', 'C16':'VIN bulk cap left of U4; keep feed/return local.',
'C17':'Servo output reservoir between R6 and lower servo solder pads.', 'R5':'U4 QOD resistor adjacent right side; keep discharge loop short.',
'R6':'High-current shunt before servo outputs; use inner pad Kelvin taps to U5 below.',
'C18':'U5 VS decoupling same bottom face.', 'R7':'Current ADC series R after U5.', 'C19':'Current ADC filter near MCU ADC path.',
'R8':'Battery total divider upper arm in bottom quiet corridor.', 'R9':'Battery total lower arm adjacent R8.', 'C20':'Battery total ADC filter adjacent divider.',
'R10':'Battery midpoint divider upper arm.', 'R11':'Midpoint lower arm adjacent R10.', 'C21':'Midpoint ADC filter adjacent divider.',
'R12':'Left servo PWM series.', 'R13':'Right servo PWM series.', 'R14':'Left servo PWM default low.', 'R15':'Right servo PWM default low.',
'J1':'Right edge vertical BAT_RAW/BAT_MID/GND solder3; 1.4x1.8 pads at2.2 pitch assumed.',
'J2':'Upper-right edge left servo GND/SERVO_V/PWM_L solder3.', 'J3':'Lower-right edge right servo GND/SERVO_V/PWM_R solder3.',
'J4':'Upper edge external servo input SERVO_EXT/GND solder2. External lead routes beside right edge.',
'J5':'Bottom upper edge SWD5 at1.27 pitch: 3V3,GND,SWDIO,SWDCLK,NRESET. Flat pads, no pins.',
'J6':'Bottom lower edge UART3 solder pads. Keep strain relief away from crystal.',
'ANT1':'Front copper feed port only, NOT a qualified antenna. Two solder pads assumed; keep actual radiator solution open.'}
geom={}
for ref,c in parts.items():
 f=docs[c['props']['Footprint']]
 geom[ref]={'localFootprintUuid':c['props']['Footprint'],'footprintName':c['props'].get('FootprintName'),'pads':[{'number':q['data']['num'],'xMm':round(q['data']['centerX']*.0254,6),'yMm':round(q['data']['centerY']*.0254,6),'angle':q['data']['padAngle'],'widthMm':round(q['data']['defaultPad']['width']*.0254,6),'heightMm':round(q['data']['defaultPad']['height']*.0254,6),'net':c['pinInfoMap'][q['data']['num']]['net']} for q in f['items'] if q['head']['type']=='PAD']}
(p/'footprint-local-geometry.json').write_text(json.dumps({'source':'Downloads/Butterfly-V1.epro2 actual exported associated footprints; units converted mil to mm','components':geom},ensure_ascii=False,indent=2)+'\n')
placements={r:{'xMm':v[0],'yMm':v[1],'rotation':v[2],'layer':v[3],'zSide':'top' if v[3]==1 else 'bottom','notes':neighbors.get(r,'')} for r,v in raw.items()}
keypads={}
for q in geom['U1']['pads']:
 if q['number'] in ['1','13','30','31','32','33','34','35','36','45','46','48','49']:
  keypads[q['number']]={'xMm':round(9-q['yMm'],6),'yMm':round(7+q['xMm'],6),'net':q['net']}
plan={'schema':'butterfly.v1.pcb-layout-draft/1','status':'UNROUTED_ENGINEERING_DRAFT','board':{'widthMm':22,'heightMm':14,'copperLayers':4,'thicknessMm':None},'coordinates':'mm, component origin, top-view y positive, positive rotation counter-clockwise; bottom mirror is localY; interfaces origin atpad1; client pad readback required','sourceFootprints':'footprint-local-geometry.json','u1RotationBasis':{'rotation':90,'localFootprintUuid':geom['U1']['localFootprintUuid'],'predictedKeyPads':keypads},'placements':placements,'limits':['No copper routing, pours, pad edits, board thickness assignment, or manufacturing export.','Interface geometry inferred from existing copper-interface package (solder3/solder2/SWD5); actual imported interface footprint must be checked.','Bottom local-Y mirror and interface pad1 origins corrected from actual inventory; rerun actual validation after any edit.','Actual actuator, antenna and RF matching not yet qualified. This is a placement start, not a production layout.']}
(p/'pcb-layout-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
layoutjson=json.dumps(placements,ensure_ascii=False,indent=2)
script='''// Butterfly V1 / 22 x 14 mm / four layers / UNROUTED ENGINEERING DRAFT.
// Generated from actual exported footprint geometry; does not route, pour, alter pads or export manufacturing data.
// First run requires all52references. Follow with21-pcb-inventory.js and overlap review.
(async () => {
  const mm = n => n / 0.0254;
  const LAYOUT = __LAYOUT__;
  const KEY_PADS = __KEYPADS__;
  const parts = await eda.pcb_PrimitiveComponent.getAll();
  const byRef = new Map();
  for (const c of parts) {
    const ref = c.getState_Designator();
    if (byRef.has(ref)) throw new Error('Duplicate PCB reference '+ref);
    byRef.set(ref,c);
  }
  const missing = Object.keys(LAYOUT).filter(ref=>!byRef.has(ref));
  if(missing.length) throw new Error('Import all schematic interfaces before layout: '+missing.join(', '));
  const unexpected = [...byRef.keys()].filter(ref=>!LAYOUT[ref]);
  if(unexpected.length) throw new Error('Unexpected PCB references; review before placement: '+unexpected.join(', '));
  const out = {status:'UNROUTED_ENGINEERING_DRAFT',boardMm:[22,14],placed:[],errors:[]};
  const getPads = async ref => await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(byRef.get(ref).getState_PrimitiveId()) || [];
  const state = (o,k) => typeof o['getState_'+k] === 'function' ? o['getState_'+k]() : o[k.charAt(0).toLowerCase()+k.slice(1)];
  try {
    // Move U1 first, then verify client rotation and footprint origin before moving other parts.
    for (const [ref,p] of Object.entries(LAYOUT)) {
      const placed = await eda.pcb_PrimitiveComponent.modify(byRef.get(ref),{x:mm(p.xMm),y:mm(p.yMm),rotation:p.rotation,layer:p.layer});
      if (!placed) throw new Error('Placement failed: '+ref);
      out.placed.push({ref,...p});
      if(ref==='U1'){
        const pads=await getPads(ref);
        for(const [number,want] of Object.entries(KEY_PADS)){
          const q=pads.find(q=>String(state(q,'PadNumber'))===number);
          if(!q) throw new Error('U1 pad missing after move: '+number);
          const dx=state(q,'X')*.0254-want.xMm,dy=state(q,'Y')*.0254-want.yMm;
          if(Math.hypot(dx,dy)>0.05) throw new Error('U1 rotation/origin mismatch at pad'+number+'; export actual PCB inventory before proceeding');
        }
      }
    }
    await eda.pcb_Document.save();
    await eda.dmt_EditorControl.zoomToAllPrimitives();
  }catch(e){out.errors.push({message:String(e),stack:e&&e.stack||''});}
  await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}),'Butterfly-V1-PCB-layout-DRAFT.json');
  if(out.errors.length) throw new Error(out.errors[0].message);
})();
'''.replace('__LAYOUT__',layoutjson).replace('__KEYPADS__',json.dumps(keypads))
(p/'22-pcb-layout-template.js').write_text(script)
print('Generated52component draft; key U1 pads:',json.dumps(keypads))
