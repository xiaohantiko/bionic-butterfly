// Read-only PCB geometry/net inventory through official APIs. Saves JSON through GUI.
(async () => {
  const toMm = n => typeof n === 'number' ? n * 0.0254 : n;
  const state = (o,k) => typeof o['getState_'+k] === 'function' ? o['getState_'+k]() : o[k.charAt(0).toLowerCase()+k.slice(1)];
  const out = {units:'mil',mmPerUnit:0.0254,pcb:await eda.dmt_Pcb.getCurrentPcbInfo(),layers:await eda.pcb_Layer.getAllLayers(),components:[]};
  for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
    const id = state(c,'PrimitiveId');
    const bbox = await eda.pcb_Primitive.getPrimitivesBBox([id]);
    const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id) || [];
    out.components.push({id,ref:state(c,'Designator'),name:state(c,'Name'),layer:state(c,'Layer'),x:state(c,'X'),y:state(c,'Y'),xMm:toMm(state(c,'X')),yMm:toMm(state(c,'Y')),rotation:state(c,'Rotation'),bbox,pads:pads.map(p=>({id:state(p,'PrimitiveId'),number:state(p,'PadNumber'),net:state(p,'Net'),x:state(p,'X'),y:state(p,'Y'),xMm:toMm(state(p,'X')),yMm:toMm(state(p,'Y')),rotation:state(p,'Rotation'),layer:state(p,'Layer'),shape:state(p,'Pad'),hole:state(p,'Hole')}))});
  }
  out.rules = await eda.pcb_Drc.getCurrentRuleConfiguration();
  out.netRules = await eda.pcb_Drc.getNetRules();
  out.regionRules = await eda.pcb_Drc.getRegionRules();
  await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}),'Butterfly-V1-PCB-inventory.json');
})();
