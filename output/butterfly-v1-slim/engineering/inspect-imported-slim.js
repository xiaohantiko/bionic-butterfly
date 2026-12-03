// Read-only GUI verification: actual placed pads and schematic netlist in the imported copy.
(async()=>{
 const st=(o,k)=>typeof o['getState_'+k]==='function'?o['getState_'+k]():o[k.charAt(0).toLowerCase()+k.slice(1)];
 const pcb=await eda.dmt_Pcb.getCurrentPcbInfo();
 if(!JSON.stringify(pcb).includes('Slim'))throw new Error('Open the Slim PCB before inspecting.');
 const out={units:'mil',mmPerUnit:0.0254,pcb,layers:await eda.pcb_Layer.getAllLayers(),components:[]};
 for(const c of await eda.pcb_PrimitiveComponent.getAll()){
  const id=st(c,'PrimitiveId'),pads=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id)||[];
  out.components.push({id,ref:st(c,'Designator'),name:st(c,'Name'),layer:st(c,'Layer'),x:st(c,'X'),y:st(c,'Y'),xMm:st(c,'X')*.0254,yMm:st(c,'Y')*.0254,rotation:st(c,'Rotation'),pads:pads.map(p=>({id:st(p,'PrimitiveId'),number:st(p,'PadNumber'),net:st(p,'Net'),x:st(p,'X'),y:st(p,'Y'),xMm:st(p,'X')*.0254,yMm:st(p,'Y')*.0254,rotation:st(p,'Rotation'),layer:st(p,'Layer'),shape:st(p,'Pad'),hole:st(p,'Hole')}))});
 }
 const f=new File([JSON.stringify(out,null,2)],'Butterfly-V1-Slim-actual-inventory.json',{type:'application/json'});eda.sys_FileSystem.saveFile(f);
})().catch(e=>eda.sys_MessageBox.showInformationMessage(String(e),'Slim verification','OK'));
