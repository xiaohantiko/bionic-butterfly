// Geometry corrections from actual52part183padinventory: localYmirror onBOTTOM; interface origin=pad1.
// Position/rotation only. No routing, copper, nets, footprints or manufacturing output changed.
(async()=>{
await eda.dmt_EditorControl.openDocument('2133dc1715d7a92f');
await new Promise(r=>setTimeout(r,500));
const MM=n=>n/.0254;
const FIX={
  "C2": {
    "xMm": 6.1999999999999975,
    "yMm": 6.400000000000001,
    "rotation": 180,
    "layer": 2
  },
  "C11": {
    "xMm": 12.849999999999994,
    "yMm": 2.5,
    "rotation": 180,
    "layer": 2
  },
  "C12": {
    "xMm": 19.71999999999999,
    "yMm": 2.3499999999999996,
    "rotation": 0,
    "layer": 2
  },
  "C18": {
    "xMm": 19.8,
    "yMm": 8.300000000000004,
    "rotation": 0,
    "layer": 2
  },
  "C19": {
    "xMm": 14.600000000000001,
    "yMm": 8.800000000000006,
    "rotation": 180,
    "layer": 2
  },
  "C20": {
    "xMm": 12.3,
    "yMm": 7.3999999999999995,
    "rotation": 180,
    "layer": 2
  },
  "C21": {
    "xMm": 13.999999999999998,
    "yMm": 7.3999999999999995,
    "rotation": 180,
    "layer": 2
  },
  "J5": {
    "xMm": 11.54,
    "yMm": 12.7,
    "rotation": 180,
    "layer": 2
  },
  "J6": {
    "xMm": 10,
    "yMm": 1.2,
    "rotation": 180,
    "layer": 2
  },
  "R1": {
    "xMm": 8.5,
    "yMm": 10.8,
    "rotation": 180,
    "layer": 2
  },
  "R2": {
    "xMm": 7.0000000000000036,
    "yMm": 10.0,
    "rotation": 180,
    "layer": 2
  },
  "R3": {
    "xMm": 12.399999999999995,
    "yMm": 9.0,
    "rotation": 180,
    "layer": 2
  },
  "R4": {
    "xMm": 15.800000000000002,
    "yMm": 10.199999999999998,
    "rotation": 180,
    "layer": 2
  },
  "R7": {
    "xMm": 16.300000000000004,
    "yMm": 8.800000000000002,
    "rotation": 180,
    "layer": 2
  },
  "R8": {
    "xMm": 12.3,
    "yMm": 4.8,
    "rotation": 180,
    "layer": 2
  },
  "R9": {
    "xMm": 12.3,
    "yMm": 6.099999999999999,
    "rotation": 180,
    "layer": 2
  },
  "R10": {
    "xMm": 14.000000000000002,
    "yMm": 5.0,
    "rotation": 180,
    "layer": 2
  },
  "R11": {
    "xMm": 13.999999999999998,
    "yMm": 6.1999999999999975,
    "rotation": 180,
    "layer": 2
  },
  "R12": {
    "xMm": 12.2,
    "yMm": 10.0,
    "rotation": 180,
    "layer": 2
  },
  "R13": {
    "xMm": 13.8,
    "yMm": 10.0,
    "rotation": 180,
    "layer": 2
  },
  "R14": {
    "xMm": 12.2,
    "yMm": 11.3,
    "rotation": 180,
    "layer": 2
  },
  "R15": {
    "xMm": 13.8,
    "yMm": 11.3,
    "rotation": 180,
    "layer": 2
  },
  "U3": {
    "xMm": 16.0,
    "yMm": 3.299999999999999,
    "rotation": 180,
    "layer": 2
  },
  "U5": {
    "xMm": 17.500000000000004,
    "yMm": 6.500000000000002,
    "rotation": 180,
    "layer": 2
  },
  "U2": {
    "xMm": 9.5,
    "yMm": 11.88,
    "rotation": 180,
    "layer": 1
  },
  "C13": {
    "xMm": 11.3,
    "yMm": 13.56,
    "rotation": 0,
    "layer": 1
  },
  "C6": {
    "xMm": 5.4,
    "yMm": 3.7,
    "rotation": 270,
    "layer": 1
  },
  "J1": {
    "xMm": 20.8,
    "yMm": 6.6,
    "rotation": 90,
    "layer": 1
  },
  "J2": {
    "xMm": 16.7,
    "yMm": 12.8,
    "rotation": 0,
    "layer": 1
  },
  "J3": {
    "xMm": 16.7,
    "yMm": 1.2,
    "rotation": 0,
    "layer": 1
  },
  "J4": {
    "xMm": 12.9,
    "yMm": 12.8,
    "rotation": 0,
    "layer": 1
  },
  "ANT1": {
    "xMm": 1.2,
    "yMm": 6.9,
    "rotation": 90,
    "layer": 1
  }
};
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
