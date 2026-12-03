// LCEDA Pro V3.2.186, official APIs only. Run with the desired SCHEMATIC page active.
// Creates ONE new PCB: run only once, after saving the completed schematic.
(async () => {
  const mm = value => value / 0.0254; // PCB API is mil, unlike SCH API (10 mil).
  const sch = await eda.dmt_Schematic.getCurrentSchematicInfo();
  if (!sch || !sch.uuid) throw new Error('Open the completed schematic page first.');
  await eda.sch_Document.save();
  const pcbUuid = await eda.dmt_Pcb.createPcb(sch.parentBoardName || undefined);
  if (!pcbUuid) throw new Error('PCB creation failed.');
  await new Promise(r => setTimeout(r, 1500));
  await eda.dmt_Pcb.modifyPcbName(pcbUuid, 'Butterfly-V1-Flight-PCB');
  if (!sch.parentBoardName) await eda.dmt_Board.createBoard(sch.uuid, pcbUuid);
  await eda.dmt_EditorControl.openDocument(pcbUuid);
  await new Promise(r => setTimeout(r, 1000));
  const imported = await eda.pcb_Document.importChanges(sch.uuid);
  if (!imported) throw new Error('Schematic-to-PCB import failed; inspect missing footprints / update dialog.');
  const fourLayers = await eda.pcb_Layer.setTheNumberOfCopperLayers(4);
  if (!fourLayers) throw new Error('Cannot set 4 copper layers.');
  // Explicit vertices avoid ambiguity about rectangle top-left and Y direction.
  // Engineering outline target only; actual part inventory may show it needs enlargement.
  const w = mm(22), h = mm(14);
  const polygon = eda.pcb_MathPolygon.createPolygon([0,0,'L',w,0,w,h,0,h,0,0]);
  if (!polygon) throw new Error('Outline polygon creation failed.');
  const outline = await eda.pcb_PrimitivePolyline.create('',11,polygon,mm(0.1),true);
  if (!outline) throw new Error('Outline placement failed.');
  await eda.pcb_Document.save();
  await eda.dmt_EditorControl.zoomToAllPrimitives();
  eda.sys_MessageBox.showInformationMessage(JSON.stringify({pcbUuid,schematicUuid:sch.uuid,imported,fourLayers,outlineId:outline.getState_PrimitiveId(),targetSizeMm:[22,14]},null,2),'PCB import and outline','OK');
})();
