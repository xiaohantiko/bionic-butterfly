// Butterfly V1 / 22 x 14 mm / four layers / UNROUTED ENGINEERING DRAFT.
// Generated from actual exported footprint geometry; does not route, pour, alter pads or export manufacturing data.
// First run requires all52references. Follow with21-pcb-inventory.js and overlap review.
(async () => {
  const mm = n => n / 0.0254;
  const LAYOUT = {
  "U1": {
    "xMm": 9,
    "yMm": 7,
    "rotation": 90,
    "layer": 1,
    "zSide": "top",
    "notes": "ANT30 points left; XC34/35 left-lower; VDD13 upper-right; VDD48 lower-right; VDD36 lower-left. See actual local pads."
  },
  "U2": {
    "xMm": 9.5,
    "yMm": 11.88,
    "rotation": 180,
    "layer": 1,
    "zSide": "top",
    "notes": "Top quiet region; rotation180 puts SPI12/13/14 toward U1. Keep servo return on right."
  },
  "U3": {
    "xMm": 16.0,
    "yMm": 3.299999999999999,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Bottom power zone to free edge-wire pads. Verify mirrored IN/OUT pad orientation after import; C11/C12 targets assume bottom x mirror."
  },
  "U4": {
    "xMm": 16.8,
    "yMm": 7.2,
    "rotation": 180,
    "layer": 1,
    "zSide": "top",
    "notes": "Rotation180: VIN6 left-lower, VOUT1 right-lower; input cap C16 left, shunt R6 lower-right."
  },
  "U5": {
    "xMm": 17.500000000000004,
    "yMm": 6.500000000000002,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Bottom near R6; Kelvin pair changes layers together. Verify actual mirrored pad locations before routing."
  },
  "C1": {
    "xMm": 13.3,
    "yMm": 4.2,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "U1.1 DEC1, outward from right-lower edge; pin1 toward U1."
  },
  "C2": {
    "xMm": 6.1999999999999975,
    "yMm": 6.400000000000001,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "U1.32 DEC2 DNP, bottom footprint. Avoid RF return and EP via locations."
  },
  "C3": {
    "xMm": 4.65,
    "yMm": 5.6,
    "rotation": 180,
    "layer": 1,
    "zSide": "top",
    "notes": "U1.33 DEC3; pin1 faces right toward MCU. Same top side, ground via adjacent."
  },
  "C4": {
    "xMm": 10,
    "yMm": 2.3,
    "rotation": 270,
    "layer": 1,
    "zSide": "top",
    "notes": "U1.46 DEC4 at lower edge; pin1 toward top/MCU."
  },
  "C5": {
    "xMm": 12,
    "yMm": 10.85,
    "rotation": 90,
    "layer": 1,
    "zSide": "top",
    "notes": "U1.13 VDD upper-right; pin1 toward bottom/MCU."
  },
  "C6": {
    "xMm": 5.4,
    "yMm": 3.7,
    "rotation": 270,
    "layer": 1,
    "zSide": "top",
    "notes": "U1.36 VDD left-lower; pin1 toward top/MCU."
  },
  "C7": {
    "xMm": 12,
    "yMm": 2.95,
    "rotation": 270,
    "layer": 1,
    "zSide": "top",
    "notes": "U1.48 VDD lower-right; pin1 toward top/MCU."
  },
  "Y1": {
    "xMm": 4,
    "yMm": 4,
    "rotation": 270,
    "layer": 1,
    "zSide": "top",
    "notes": "U1.34/.35; actual 2016 footprint rotated270. Keep routes direct with C8/C9 branches; candidate crystal still UNQUALIFIED."
  },
  "C8": {
    "xMm": 2.2,
    "yMm": 4.2,
    "rotation": 180,
    "layer": 1,
    "zSide": "top",
    "notes": "Y1.1 HFXO_1 load cap."
  },
  "C9": {
    "xMm": 4.35,
    "yMm": 2,
    "rotation": 270,
    "layer": 1,
    "zSide": "top",
    "notes": "Y1.3 HFXO_2 load cap."
  },
  "C10": {
    "xMm": 5,
    "yMm": 6.7,
    "rotation": 270,
    "layer": 1,
    "zSide": "top",
    "notes": "Pin1 at (5,7.12) RF_SOC, pin2 at (5,6.28) GND; short RF to U1.30, ground path toward U1.31."
  },
  "L1": {
    "xMm": 3.7,
    "yMm": 7.2,
    "rotation": 180,
    "layer": 1,
    "zSide": "top",
    "notes": "Pin1 at (4.12,7.2) RF_SOC, pin2 at (3.28,7.2) RF_50OHM; inline between C10/U1 and ANT1."
  },
  "C11": {
    "xMm": 12.849999999999994,
    "yMm": 2.5,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "U3.IN; placement provisional until actual bottom mirroring verified."
  },
  "C12": {
    "xMm": 19.71999999999999,
    "yMm": 2.3499999999999996,
    "rotation": 0,
    "layer": 2,
    "zSide": "bottom",
    "notes": "U3.OUT; placement provisional until actual bottom mirroring verified."
  },
  "C13": {
    "xMm": 11.3,
    "yMm": 13.56,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "U2.5 VDDIO (10,13.062), close right side."
  },
  "C14": {
    "xMm": 6.95,
    "yMm": 12.8,
    "rotation": 180,
    "layer": 1,
    "zSide": "top",
    "notes": "U2.8 VDD (8.238,12.8), close left side."
  },
  "R1": {
    "xMm": 8.5,
    "yMm": 10.8,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "IMU CS pull-up underside near MCU-to-IMU SPI exit."
  },
  "R2": {
    "xMm": 7.0000000000000036,
    "yMm": 10.0,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "U1.24 reset upper-left, bottom near test pads."
  },
  "JP1": {
    "xMm": 14.8,
    "yMm": 10.3,
    "rotation": 90,
    "layer": 1,
    "zSide": "top",
    "notes": "BAT_RAW to SERVO_IN option; default DNP/open. Never close both JP1 and JP2."
  },
  "JP2": {
    "xMm": 16.5,
    "yMm": 10.3,
    "rotation": 90,
    "layer": 1,
    "zSide": "top",
    "notes": "SERVO_EXT to SERVO_IN option; default DNP/open. Never close both JP1 and JP2."
  },
  "R3": {
    "xMm": 12.399999999999995,
    "yMm": 9.0,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": ""
  },
  "R4": {
    "xMm": 15.800000000000002,
    "yMm": 10.199999999999998,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": ""
  },
  "C15": {
    "xMm": 19,
    "yMm": 8,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "U4.3 CT on right-upper side."
  },
  "C16": {
    "xMm": 14.35,
    "yMm": 6.6,
    "rotation": 90,
    "layer": 1,
    "zSide": "top",
    "notes": "VIN bulk cap left of U4; keep feed/return local."
  },
  "C17": {
    "xMm": 18,
    "yMm": 3,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "Servo output reservoir between R6 and lower servo solder pads."
  },
  "R5": {
    "xMm": 18.4,
    "yMm": 9.5,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "U4 QOD resistor adjacent right side; keep discharge loop short."
  },
  "R6": {
    "xMm": 18.8,
    "yMm": 4.7,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "High-current shunt before servo outputs; use inner pad Kelvin taps to U5 below."
  },
  "C18": {
    "xMm": 19.8,
    "yMm": 8.300000000000004,
    "rotation": 0,
    "layer": 2,
    "zSide": "bottom",
    "notes": "U5 VS decoupling same bottom face."
  },
  "R7": {
    "xMm": 16.300000000000004,
    "yMm": 8.800000000000002,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Current ADC series R after U5."
  },
  "C19": {
    "xMm": 14.600000000000001,
    "yMm": 8.800000000000006,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Current ADC filter near MCU ADC path."
  },
  "R8": {
    "xMm": 12.3,
    "yMm": 4.8,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Battery total divider upper arm in bottom quiet corridor."
  },
  "R9": {
    "xMm": 12.3,
    "yMm": 6.099999999999999,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Battery total lower arm adjacent R8."
  },
  "C20": {
    "xMm": 12.3,
    "yMm": 7.3999999999999995,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Battery total ADC filter adjacent divider."
  },
  "R10": {
    "xMm": 14.000000000000002,
    "yMm": 5.0,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Battery midpoint divider upper arm."
  },
  "R11": {
    "xMm": 13.999999999999998,
    "yMm": 6.1999999999999975,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Midpoint lower arm adjacent R10."
  },
  "C21": {
    "xMm": 13.999999999999998,
    "yMm": 7.3999999999999995,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Midpoint ADC filter adjacent divider."
  },
  "R12": {
    "xMm": 12.2,
    "yMm": 10.0,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Left servo PWM series."
  },
  "R13": {
    "xMm": 13.8,
    "yMm": 10.0,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Right servo PWM series."
  },
  "R14": {
    "xMm": 12.2,
    "yMm": 11.3,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Left servo PWM default low."
  },
  "R15": {
    "xMm": 13.8,
    "yMm": 11.3,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Right servo PWM default low."
  },
  "J1": {
    "xMm": 20.8,
    "yMm": 6.6,
    "rotation": 90,
    "layer": 1,
    "zSide": "top",
    "notes": "Right edge vertical BAT_RAW/BAT_MID/GND solder3; 1.4x1.8 pads at2.2 pitch assumed."
  },
  "J2": {
    "xMm": 16.7,
    "yMm": 12.8,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "Upper-right edge left servo GND/SERVO_V/PWM_L solder3."
  },
  "J3": {
    "xMm": 16.7,
    "yMm": 1.2,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "Lower-right edge right servo GND/SERVO_V/PWM_R solder3."
  },
  "J4": {
    "xMm": 12.9,
    "yMm": 12.8,
    "rotation": 0,
    "layer": 1,
    "zSide": "top",
    "notes": "Upper edge external servo input SERVO_EXT/GND solder2. External lead routes beside right edge."
  },
  "J5": {
    "xMm": 11.54,
    "yMm": 12.7,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Bottom upper edge SWD5 at1.27 pitch: 3V3,GND,SWDIO,SWDCLK,NRESET. Flat pads, no pins."
  },
  "J6": {
    "xMm": 10,
    "yMm": 1.2,
    "rotation": 180,
    "layer": 2,
    "zSide": "bottom",
    "notes": "Bottom lower edge UART3 solder pads. Keep strain relief away from crystal."
  },
  "ANT1": {
    "xMm": 1.2,
    "yMm": 6.9,
    "rotation": 90,
    "layer": 1,
    "zSide": "top",
    "notes": "Front copper feed port only, NOT a qualified antenna. Two solder pads assumed; keep actual radiator solution open."
  }
};
  const KEY_PADS = {"1": {"xMm": 11.979674, "yMm": 4.800131, "net": "DEC1"}, "13": {"xMm": 11.200021, "yMm": 9.979572, "net": "3V3"}, "30": {"xMm": 6.02058, "yMm": 7.199923, "net": "RF_SOC"}, "31": {"xMm": 6.02058, "yMm": 6.800127, "net": "GND"}, "32": {"xMm": 6.02058, "yMm": 6.400077, "net": "DEC2_DNP"}, "33": {"xMm": 6.02058, "yMm": 6.000027, "net": "DEC3"}, "34": {"xMm": 6.02058, "yMm": 5.599977, "net": "HFXO_1"}, "35": {"xMm": 6.02058, "yMm": 5.199927, "net": "HFXO_2"}, "36": {"xMm": 6.02058, "yMm": 4.800131, "net": "3V3"}, "45": {"xMm": 10.000125, "yMm": 4.020478, "net": "GND"}, "46": {"xMm": 10.400175, "yMm": 4.020478, "net": "DEC4"}, "48": {"xMm": 11.200021, "yMm": 4.020478, "net": "3V3"}, "49": {"xMm": 9.000127, "yMm": 7.000025, "net": "GND"}};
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
