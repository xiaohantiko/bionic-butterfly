// Read-only LCEDA Pro V3 standalone script.
// Menu: 高级 > 运行脚本 > 导入 (or paste) > 运行.
(async () => {
  const keys = ['nRF52832-QFAA', 'LSM6DSO', 'TPS70933DBVR', 'TPS22810DRV', 'INA180A2IDBVR', '0402 100nF', '0402 10k'];
  const results = [];
  for (const key of keys) {
    try {
      const found = await eda.lib_Device.search(key, undefined, undefined, undefined, 3, 1);
      results.push({query: key, matches: found.map(d => ({name: d.name, uuid: d.uuid, libraryUuid: d.libraryUuid, footprintName: d.footprintName, symbolUuid: d.symbolUuid, otherProperty: d.otherProperty}))});
    } catch (e) { results.push({query:key,error:String(e)}); }
  }
  await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(results,null,2)],{type:'application/json'}), 'butterfly-library.json');
})();
