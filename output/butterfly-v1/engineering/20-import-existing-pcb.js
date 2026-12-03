// Run once after opening the merged Butterfly V1 project.
(async()=>{
  const mm=n=>n/0.0254;
  await eda.dmt_EditorControl.openDocument('2133dc1715d7a92f');
  await new Promise(r=>setTimeout(r,800));
  const imported=await eda.pcb_Document.importChanges('7f20ceb0e2e4178d');
  if(!imported)throw Error('Schematic import not completed');
  await eda.dmt_Pcb.modifyPcbName('2133dc1715d7a92f','Butterfly_V1_Flight_DRAFT');
  await eda.pcb_Layer.setTheNumberOfCopperLayers(4);
  const polygon=eda.pcb_MathPolygon.createPolygon([0,0,'L',mm(22),0,mm(22),mm(14),0,mm(14),0,0]);
  const outline=await eda.pcb_PrimitivePolyline.create('',11,polygon,mm(.1),true);
  if(!outline)throw Error('Outline not created');
  await eda.pcb_Document.save();
  await eda.dmt_EditorControl.zoomToAllPrimitives();
  eda.sys_MessageBox.showInformationMessage('PCB import complete. Four-layer 22 x 14 mm draft outline.','Butterfly V1','OK');
})().catch(e=>eda.sys_MessageBox.showInformationMessage(String(e),'PCB import error','OK'));
