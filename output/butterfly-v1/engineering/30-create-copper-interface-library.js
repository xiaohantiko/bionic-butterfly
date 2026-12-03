// LCEDA Pro V3 official API template. Creates three custom COPPER ONLY devices.
// Run once from an open project. No purchased connector, no 3D connector body.
// Every symbol pin number matches a real footprint pad number; addIntoBom=false,
// addIntoPcb=true. Confirm paste-mask openings in GUI/Gerber before fabrication.
(async () => {
  const mm = n => n / 0.0254; // PCB mil
  const progress = [];
  const previousPage = await eda.dmt_Schematic.getCurrentSchematicPageInfo();
  const libraryUuid = await eda.lib_LibrariesList.getPersonalLibraryUuid();
  if (!libraryUuid) throw new Error('No writable personal library UUID.');
  const suffix = Date.now();
  const specs = [
    {name:'BF_SOLDER3_2P2',ref:'J',pins:['1','2','3'],pads:[[0,0],[2.2,0],[4.4,0]],w:1.4,h:1.8},
    {name:'BF_SWD5_POGO_1P27',ref:'J',pins:['1','2','3','4','5'],pads:[[0,0],[1.27,0],[2.54,0],[3.81,0],[5.08,0]],w:0.9,h:0.9},
    {name:'BF_SOLDER2_2P2',ref:'J',pins:['1','2'],pads:[[0,0],[2.2,0]],w:1.4,h:1.8},
    {name:'BF_TP_0P9',ref:'TP',pins:['1'],pads:[[0,0]],w:0.9,h:0.9}
  ];
  try {
    for (const spec of specs) {
      const base = spec.name+'_'+suffix;
      const record = {name:spec.name,libraryUuid,padsMm:spec.pads,padWidthMm:spec.w,padHeightMm:spec.h};
      progress.push(record);
      record.symbolUuid = await eda.lib_Symbol.create(libraryUuid,base+'_SYM',[],2,'Copper-only terminal; passive pins; no purchased connector.');
      if (!record.symbolUuid) throw new Error('Symbol creation failed '+spec.name);
      await eda.lib_Symbol.openInEditor(record.symbolUuid,libraryUuid);
      await new Promise(r=>setTimeout(r,400));
      for (let i=0;i<spec.pins.length;i++) {
        const pin = await eda.sch_PrimitivePin.create(-20,(spec.pins.length-1)*10-i*20,String(i+1),spec.pins[i],0,20,null,'None','Passive');
        if (!pin) throw new Error('Symbol pin failed '+spec.name+':'+(i+1));
      }
      await eda.sch_PrimitiveRectangle.create(0,spec.pins.length*10,40,spec.pins.length*20,0,0,null,'none',1);
      if (!await eda.sch_Document.save()) throw new Error('Symbol save failed '+spec.name);
      record.symbolSource = await eda.sys_FileManager.getDocumentSource();
      record.footprintUuid = await eda.lib_Footprint.create(libraryUuid,base+'_FP',[],'Bare exposed copper pads, no assembled connector. Units and pitch in name/data.');
      if (!record.footprintUuid) throw new Error('Footprint creation failed '+spec.name);
      await eda.lib_Footprint.openInEditor(record.footprintUuid,libraryUuid);
      await new Promise(r=>setTimeout(r,400));
      for (let i=0;i<spec.pads.length;i++) {
        const [x,y] = spec.pads[i];
        const shape = spec.w===spec.h ? ['ELLIPSE',mm(spec.w),mm(spec.h)] : ['RECT',mm(spec.w),mm(spec.h),mm(0.15)];
        const pad = await eda.pcb_PrimitivePad.create(1,String(i+1),mm(x),mm(y),0,shape,'',null,0,0,0,false,0);
        if (!pad) throw new Error('Footprint pad failed '+spec.name+':'+(i+1));
      }
      // Small dot/line to identify pin 1 without requiring a large connector outline.
      await eda.pcb_PrimitiveLine.create('',3,mm(-0.85),mm(0.5),mm(-0.85),mm(-0.5),mm(0.15),false);
      if (!await eda.pcb_Document.save()) throw new Error('Footprint save failed '+spec.name);
      record.footprintSource = await eda.sys_FileManager.getDocumentSource();
      record.deviceUuid = await eda.lib_Device.create(libraryUuid,base,[],{
        symbol:{uuid:record.symbolUuid,libraryUuid},
        footprint:{uuid:record.footprintUuid,libraryUuid}
      },'PCB copper-only interface. No purchased connector or fitted component.',{
        name:spec.name,designator:spec.ref,addIntoBom:false,addIntoPcb:true,
        otherProperty:{'Copper only':true,'Assembly note':'Do not fit connector; mask/paste reviewed separately'}
      });
      if (!record.deviceUuid) throw new Error('Device association failed '+spec.name);
      record.verifiedDevice = await eda.lib_Device.get(record.deviceUuid,libraryUuid);
    }
  } catch (e) {
    progress.push({error:String(e)});
  }
  if (previousPage && previousPage.uuid) await eda.dmt_EditorControl.openDocument(previousPage.uuid);
  await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(progress,null,2)],{type:'application/json'}),'Butterfly-V1-copper-interface-library.json');
  eda.sys_MessageBox.showInformationMessage(JSON.stringify(progress.map(({symbolSource,footprintSource,verifiedDevice,...r})=>r),null,2),'Copper interface library result','OK');
})();
