# 嘉立创 EDA 专业版 V3：设计生成与保存路径

核实日期：2026-09-08。目标客户端：V3.2.186，macOS，半离线模式。

## 建议采用的路径

**在 GUI 建立空工程并打开原理图，然后通过“高级 → 运行脚本”调用官方扩展 API 生成工程。** 这是当前最直接的方案：器件来自真实系统库，元件自动带符号及封装关联，能以真实引脚位置接线，最终使用客户端原生存储及导出，不需要猜私有数据库结构。

当前已准备只读脚本 `01-search-library.js`：搜索 nRF52832-QFAA、LSM6DSO、TPS70933DBVR、TPS22810DRV、INA180A2IDBVR、0402 100nF、0402 10k，并在消息框显示返回的器件 UUID、库 UUID、关联封装及属性。此脚本不修改工程。

官方入口依据：[调用扩展 API](https://prodocs.lceda.cn/cn/api/guide/invoke-apis.html)。V3 的入口是“高级 → 运行脚本”；V2 才是“设置 → 扩展 → 独立脚本”。脚本根作用域提供 `eda` 对象，不能用未经文档声明的应用私有 API。

## 可用于项目的最小 API 片段

下列是官方声明接口组成的示例，尚需父任务在客户端运行并目视验证；不要把未执行示例当成已验证工程。

```js
(async () => {
  // 在已经打开的空工程中，先通过 GUI 打开原理图图页。
  const devices = await eda.lib_Device.search(
    'nRF52832-QFAA', undefined, undefined, undefined, 10, 1
  );
  // 先核对返回型号、封装、描述。正式生成不能盲选 devices[0]。
  const chosen = devices[0];
  if (!chosen) throw new Error('Library part not found');
  const component = await eda.sch_PrimitiveComponent.create(
    chosen, 400, 400, undefined, 0, false, true, true
  );
  if (!component) throw new Error('Part placement failed');
  await eda.sch_PrimitiveComponent.modify(component, {designator:'U1'});
  const pins = await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(
    component.getState_PrimitiveId()
  );
  eda.sys_MessageBox.showInformationMessage(
    JSON.stringify(pins, null, 2), 'Actual component pins', 'OK'
  );
  await eda.sch_Document.save();
  await eda.dmt_EditorControl.zoomToAllPrimitives();
})();
```

原理图单位是 **10 mil / 0.01 inch / 0.254 mm**，不要把 PCB 毫米坐标直接混入。以下接口均已查官方签名：

- `lib_Device.search(key, libraryUuid?, classification?, symbolType?, itemsOfPage?, page?)` → 器件数组。省略 `libraryUuid` 查询系统库。
- `lib_Device.get(deviceUuid, libraryUuid?)` → 完整器件属性。
- `sch_PrimitiveComponent.create(component, x, y, subPartName?, rotation?, mirror?, addIntoBom?, addIntoPcb?)` → 器件图元。
- `sch_PrimitiveComponent.modify(primitiveIdOrObject, {designator, name, x, y, rotation, ...})`。
- `sch_PrimitiveComponent.getAllPinsByPrimitiveId(primitiveId)` → 实际关联引脚。官方示例说明 `pinNumber` 等可直接读取；应先输出所选器件的真实数据再编写连线，避免猜符号形状。
- `sch_PrimitiveWire.create([x1,y1,x2,y2,...], netName)` → 有电气网络意义的导线，每段需水平或竖直。
- `sch_PrimitiveComponent.createNetFlag('Power'|'Ground'|'AnalogGround'|'ProtectGround', net, x, y, rotation?, mirror?)`。
- `sch_PrimitiveComponent.createNetPort('IN'|'OUT'|'BI', net, x, y, rotation?, mirror?)`。
- `sch_Document.save()` → 保存当前图页。
- `dmt_EditorControl.zoomToAllPrimitives()` → 适应全部图元。

`createNetFlag` 与 `createNetPort` 直接建立电气网络标记，可避免把纯文本误当作网络名。导线连接到冲突的已有显式网络时创建可能失败，生成脚本需要检查返回结果。

### 工程和图页

```js
const projectUuid = await eda.dmt_Project.createProject(
  '蝴蝶飞控 V1', 'butterfly-flight-v1', undefined, undefined,
  '首版飞控电路工程，需完成审查和试验后才可生产'
);
await eda.dmt_Project.openProject(projectUuid);
// 建议等待 GUI 明确进入工程后再执行下一阶段。
const schUuid = await eda.dmt_Schematic.createSchematic();
// createSchematic 自带 p1；不要无条件又创建第二个空页。
const info = await eda.dmt_Schematic.getSchematicInfo(schUuid);
const pages = await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
```

官方示例在创建工程/原理图后等待 1.5 秒同步并回读属性。半离线环境是否允许 `createProject` 需要实际验证；若不允许，用 GUI 建立工程即可，其余图元 API 不受这个步骤影响。

### 导出原生工程

```js
await eda.sch_Document.save();
const file = await eda.sys_FileManager.getProjectFile(
  'Butterfly-V1', undefined, 'epro2'
);
if (!file) throw new Error('Export failed');
await eda.sys_FileSystem.saveFile(file);
```

`getProjectFile` 的 `fileType` 官方允许 `'epro' | 'epro2'`；不指定密码避免无必要加密。`saveFile` 通过浏览器下载或 Electron 保存对话框落盘。也可直接使用 GUI 的“文件 → 另存为本地”导出工程归档。导出的工程包含设计所引用的器件、符号和封装。

参考：[SYS_FileManager.getProjectFile](https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_filemanager.getprojectfile.html)、[SYS_FileSystem.saveFile](https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_filesystem.savefile.html)。

## 原生 .epro2 格式研究

官方已公开 V3 文件格式，并提供真实范例。已保存至 `official-format-v3/`；这个目录仅作格式研究参考，不应作为蝴蝶交付工程分发。

- 官方格式入口：[嘉立创 EDA 文件格式](https://prodocs.lceda.cn/cn/format/index/)。
- 官方包：[V3 格式及范例 ZIP](https://image.lceda.cn/files/lceda-pro-file-format-v3_2025.10.21.zip)。
- 下载包含 Markdown、PDF 和泰山派金手指核心板 `.epro2` 范例。
- 实际 `.epro2` 是 ZIP，内含 `project2.json`、一个 `.epru` 工程日志及 `IMAGE/` 引用资源。
- `project2.json` 范例主要保存 title、cbb_project、editorVersion、introduction、description、tags。
- `.epru` 为逐条日志。每条用 `||` 分开两个 JSON，记录结尾为 `|`。用 `DOCHEAD` 开始一个文档，文档包含类型、UUID、client，记录的 type/id/ticket 决定最终有效状态。
- 工程类型包括 `PROJECT_CONFIG / BOARD / SCH / SCH_PAGE / PCB / SYMBOL / FOOTPRINT / DEVICE` 等。

以下片段保留了真实范例的形状，ID、名称已简化；它是语法展示，不是已测试可导入的完整工程：

```text
{"type":"DOCHEAD","ticket":1}||{"docType":"BOARD","client":"client1","uuid":"board1"}|
{"type":"META","ticket":2,"id":"META"}||{"title":"Butterfly Board","zIndex":null}|
{"type":"DOCHEAD","ticket":3}||{"docType":"SCH","client":"client1","uuid":"sch1"}|
{"type":"META","ticket":4,"id":"META"}||{"title":"Flight Control","source":"","board":"board1","zIndex":null}|
{"type":"DOCHEAD","ticket":5}||{"docType":"SCH_PAGE","client":"client1","uuid":"page1"}|
{"type":"CANVAS","ticket":6,"id":"CANVAS"}||{"originX":0,"originY":0}|
```

虽然可以从公开格式构造 `.epro2`，本次不优先选这个路径，因为还需完整处理符号、封装、器件关联、图元属性、工程/图页 META 和所有 UUID，且要进行实际导入往返测试。官方 API 可以让客户端自己生成这些关系。

## .eprj2 本地文件

只读检查 `LCEDA-Pro/example-projects/示例工程_快速入门.eprj2`：它是 SQLite 数据库，存在 projects、project_histories、history_data、documents、components 等表。**没有修改官方示例或用户工程数据库。** 不建议写 SQLite 来生成工程：数据库是客户端存储实现，应该通过官方导入或 API 保存。

## KiCad 备选路径

官方[导入 KiCad](https://prodocs.lceda.cn/cn/import-export/import-kicad/index.html)页面声明支持 KiCad 5.1 / 5.9，建议使用 KiCad 自带项目压缩功能，以包含原理图引用的符号库。可生成 legacy `.sch` + `.lib` + `.pro` 与 v5 `.kicad_pcb`，但必须包含符号、封装和项目库引用，不可只提供无封装的图形示意。

新版[格式转换助手](https://prodocs.lceda.cn/cn/import-export/easyeda-pro-format-converter/)还列出 `.kicad_sch/.kicad_sym/.kicad_pro` 等支持项；这不等于当前客户端直接导入对所有新版 KiCad 文件均兼容。若选择此路线，必须实际导入并检查原理图→PCB关联及铺铜变化。

## 验证要求

这份研究说明只确认公开路径和格式，并不证明蝴蝶电路电气正确、重量合格或可以稳定飞行。真正工程生成后，应检查：每个器件的实际型号与封装、所有引脚的网络、原理图 ERC、PCB DRC、完整导出重开。飞行能力需结合电机/电池/扑翼机构和实测确定。
