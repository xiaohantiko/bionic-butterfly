# 嘉立创 EDA 专业版 V3.2.186：PCB 官方 API 工作模板

研究日期：2026-09-08。以下均来自嘉立创公开 API 文档，未操作客户端 UI；必须由主任务在实际工程执行后核对。API 文档会随新版本更新，本文特别排除了标注 **EDA v4.2 才加入**的叠层与画布更新 API。

## 单位与坐标：最先核对

**PCB API 长度/坐标单位为 mil（0.0254 mm）。SCH API 单位为 10 mil。二者不同。** PCB 图形源码文件规范也不能直接代替扩展 API 的单位规则。

```js
const mm = n => n / 0.0254;
const toMm = n => n * 0.0254;
// 22 mm = 866.141732283... mil
// 14 mm = 551.181102362... mil
```

官方 [PCB_PrimitiveLine.create](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitiveline.create.html) 示例用 `lineWidth=10` 表示 10 mil；[PCB_PrimitiveComponent.modify](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitivecomponent.modify.html) 示例平移 500 表示 500 mil。元件 x/y 指封装基准点，非器件外形左上角。改元件旋转或面别后，必须重新获取焊盘坐标。

## 已提供脚本

- `20-create-pcb-template.js`：在目标原理图页激活时运行一次，保存原理图、新建关联 PCB、导入原理图、设置四层、放置 22 × 14 mm 闭合板框。无摆位、无自动布线、无覆铜。尺寸仅是布局目标，不能保证元件能放下。
- `21-pcb-inventory.js`：只读获取 PCB 元件、参考点、包围盒、每个焊盘的编号/网络/外形/实际坐标、当前规则，保存 JSON。用于计算摆位和后续检查。
- `22-pcb-layout-template.js`：填入已审阅的 `LAYOUT` 表后运行，以实际位号移动/旋转/翻面；不会重新创建元件，保留原理图关联。

## 从原理图进入 PCB

| 操作 | 官方签名与行为 |
|---|---|
| 新建 PCB | `eda.dmt_Pcb.createPcb(boardName?) → Promise<string\|undefined>`；参数是所属板子名称，不是 PCB 显示名称 |
| 修改名称 | `eda.dmt_Pcb.modifyPcbName(pcbUuid, pcbName)` |
| 将游离 SCH/PCB 关联成板子 | `eda.dmt_Board.createBoard(schematicUuid?, pcbUuid?) → Promise<string\|undefined>` 返回板子名称 |
| 打开 PCB | `eda.dmt_EditorControl.openDocument(pcbUuid)` |
| 导入电气变更 | `eda.pcb_Document.importChanges(schematicUuid?) → Promise<boolean>`；缺省取同一个 Board 下的 SCH；游离 PCB 可显式给 SCH UUID |
| 保存 | `eda.pcb_Document.save()` |

新建后官方示例等待约 1.5 秒再回读，打开页后等待约 1 秒再导入。不要通过独立 `pcb_PrimitiveComponent.create()` 把所有 PCB 器件重新放一遍；应先 `importChanges` 保留 SCH→PCB 的 Unique ID / 网表关联。

来源：[createPcb](https://prodocs.lceda.cn/cn/api/reference/pro-api.dmt_pcb.createpcb.html)、[importChanges](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_document.importchanges.html)、[createBoard](https://prodocs.lceda.cn/cn/api/reference/pro-api.dmt_board.createboard.html)。

## 铜层与 22 × 14 mm 板框

```js
const mm = n => n / 0.0254;
const ok = await eda.pcb_Layer.setTheNumberOfCopperLayers(4);
if (!ok) throw new Error('Cannot create 4 copper layers');
const w = mm(22), h = mm(14);
const outlinePolygon = eda.pcb_MathPolygon.createPolygon([
  0, 0, 'L', w, 0, w, h, 0, h, 0, 0
]);
const outline = await eda.pcb_PrimitivePolyline.create(
  '', 11, outlinePolygon, mm(0.1), true
);
```

这里使用显式闭合顶点，避开矩形 `R` 格式“左上点”与 y 轴方向的歧义。层 ID：顶铜 1、内层 1 为 15、内层 2 为 16、底铜 2、板框 11、顶丝印 3、底丝印 4、多层 12。层数修改后回读 `getAllLayers()` 确认。

若采用圆角矩形，公开多边形语法为 `['R',x,y,width,height,rotation,roundRadius]`；圆角以 mil 输入。也可 `pcb_PrimitiveArc.create(net,layer,startX,startY,endX,endY,arcAngle,lineWidth?,interactiveMode?,primitiveLock?)` 配合直线形成闭合轮廓。

**板厚**：`getCurrentPhysicalStackingConfiguration` 与 `overwriteCurrentPhysicalStackingConfiguration` 官方标注 **ADD since EDA v4.2**，不要在 V3.2.186 中假定可用。本次在 GUI 的图层管理器/物理堆叠设置目标 0.6 mm，并按制造商实际可供叠层核对。仅设置四层不代表已经设置 0.6 mm。

来源：[setTheNumberOfCopperLayers](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_layer.setthenumberofcopperlayers.html)、[图层枚举](https://prodocs.lceda.cn/cn/api/reference/pro-api.epcb_layerid.html)、[折线 create](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitivepolyline.create.html)、[多边形源码](https://prodocs.lceda.cn/cn/api/reference/pro-api.tpcb_polygonsourcearray.html)、[板框规则](https://prodocs.lceda.cn/cn/pcb/place-board-outline/)。

## 元件移动、翻面、读焊盘

```js
const components = await eda.pcb_PrimitiveComponent.getAll();
const u1 = components.find(c => c.getState_Designator() === 'U1');
if (!u1) throw new Error('U1 missing');
await eda.pcb_PrimitiveComponent.modify(u1, {
  x: mm(11), y: mm(7), rotation: 90, layer: 1
});
const refreshed = await eda.pcb_PrimitiveComponent.get(u1.getState_PrimitiveId());
const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(
  refreshed.getState_PrimitiveId()
);
const info = pads.map(p => ({
  number:p.getState_PadNumber(), net:p.getState_Net(),
  x:p.getState_X(), y:p.getState_Y(),
  layer:p.getState_Layer(), rotation:p.getState_Rotation(),
  shape:p.getState_Pad(), hole:p.getState_Hole()
}));
const bbox = await eda.pcb_Primitive.getPrimitivesBBox([
  refreshed.getState_PrimitiveId()
]);
```

`modify` 支持 `layer:1|2`、`x/y/rotation/primitiveLock/designator/name/uniqueId/addIntoBom` 等。底面不自行手算所有焊盘镜像，交给客户端，然后重新读焊盘位置。

包围盒为 `{minX,minY,maxX,maxY}`。它可能包含丝印/属性图元范围，不能自动当作器件实体的长宽高。实际本体间隙和高度还要对照封装机械图与 3D。

焊盘外形常见为 `['ELLIPSE',width,height]` 或 `[矩形枚举值,width,height,round]`（具体形状枚举以返回值为准；不要直接假定字符串），转动后形状宽高通常仍为局部坐标，配合 rotation 计算实际占位。

来源：[getAll](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitivecomponent.getall.html)、[getAllPinsByPrimitiveId](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitivecomponent.getallpinsbyprimitiveid.html)、[getPrimitivesBBox](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitive.getprimitivesbbox.html)、[焊盘属性](https://prodocs.lceda.cn/cn/api/reference/pro-api.ipcb_primitivepad.html)。

## 手工走线、过孔、地平面

```js
// 按经过审核的实际焊盘坐标走线；不能把任意相交当作安全路由。
await eda.pcb_PrimitiveLine.create(
  'VDD', 1, x1, y1, x2, y2, mm(0.2), false
);
// 通孔默认类型 0；孔径在外径前。
await eda.pcb_PrimitiveVia.create(
  'GND', x, y, mm(0.2), mm(0.45)
);
// 示例：内层1的GND覆铜轮廓；需按天线实际禁铜范围裁切。
const groundBoundary = eda.pcb_MathPolygon.createPolygon([
  mm(0.25),mm(0.25),'L',mm(21.75),mm(0.25),
  mm(21.75),mm(13.75),mm(0.25),mm(13.75),mm(0.25),mm(0.25)
]);
const pour = await eda.pcb_PrimitivePour.create(
  'GND',15,groundBoundary,'solid',false,'GND-L2',5,mm(0.15),false
);
```

`pour.create` 要求有效网络名，不接受空网络。`preserveSilos=false` 去除孤岛。此 API 创建的是**覆铜轮廓**，不是自动证明有效的铜连接。

未在公开接口中找到适用于 V3.2.186 的“重建所有覆铜”方法。应通过 GUI 完成重建覆铜，随后 `pcb_PrimitivePoured.getAll()`、DRC、导出 Gerber 检查实际填铜。不要假借 `triggerCanvasUpdateCalculation` 代替覆铜，该接口也标注 v4.2。

天线禁铜区可用公开区域 API：

```js
// antennaPolygon 必须根据所选实际天线和参考设计确定。
// 禁止走线=5, 禁止填充=6, 禁止覆铜=7, 禁止元件=2。
for (const layer of [1,15,16,2]) {
  await eda.pcb_PrimitiveRegion.create(
    layer, antennaPolygon, [5,6,7], 'ANTENNA-KEEP-CLEAR', mm(0.1), true
  );
}
```

天线所在位置不能无脑禁止所有器件，否则天线本身会冲突；元件避让与禁铜范围需要分别设计。PCB 区域规则枚举还包括 `NO_INNER_ELECTRICAL_LAYERS=8`、`FOLLOW_REGION_RULE=9`。

来源：[过孔 create](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitivevia.create.html)、[覆铜 create](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitivepour.create.html)、[区域 create](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitiveregion.create.html)、[区域枚举](https://prodocs.lceda.cn/cn/api/reference/pro-api.epcb_primitiveregionruletype.html)。

## 规则：先读取，不猜 schema

```js
const current = await eda.pcb_Drc.getCurrentRuleConfiguration();
const netRules = await eda.pcb_Drc.getNetRules();
const regionRules = await eda.pcb_Drc.getRegionRules();
// 导出/检查 current.config 内真实字段后，只修改确认过的字段。
// 注意：传 current.config，不是 current。
// await eda.pcb_Drc.overwriteCurrentRuleConfiguration(modifiedConfig);
// await eda.pcb_Drc.overwriteNetRules(modifiedNetRules);
// await eda.pcb_Drc.overwriteRegionRules(modifiedRegionRules);
```

当前规则 getter 返回 `{config,name}`；覆写接口接收内部 `config`。官方未给完整类型，仅 `Record<string,any>`，因此不能杜撰 `minTrackWidth` 等键后声称规则设置成功。最可靠做法是 GUI 修改一次规则，读取前后 JSON 对比，然后用公开 API 写同样结构。

可创建网络类供规则引用：

```js
await eda.pcb_Drc.createNetClass(
  'MOTOR_POWER', ['VBAT','MOTOR_PLUS','MOTOR_MINUS'],
  {r:235,g:100,b:40,alpha:1}
);
```

上述网名仅示例，替换为实际网络，不存在的网络不可想当然加入。创建网络类本身不会自动把线宽调大。高电流、RF、晶振和去耦回路必须单独确定走线约束。

来源：[规则读取](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_drc.getcurrentruleconfiguration.html)、[规则覆写](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_drc.overwritecurrentruleconfiguration.html)、[网络类](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_drc.createnetclass.html)。

## 自动布局/布线

`pcb_Document.autoLayout()` 与 `autoRouting(props?)` 均标注 **ADD since EDA v3.2.162**，目标 V3.2.186 版本号满足。RF、去耦、电机电流采样和 IMU 位置应按电气布局先手工确定，不能让自动布局改变关键回路。

```js
const result = await eda.pcb_Document.autoRouting({
  layers: [1,2],                // 保留内层用途，按实际叠层调整
  existingPrimitiveMode:'keep',// 保留已经审核的手工导线/过孔
  cornerStyle:0,               // 45度；1为90度
  optimization:1,              // 完成率优先；0为快速
  ignoreNets:['RF','XC1','XC2'] // 替换为实际需要手工走线的网络
});
eda.sys_MessageBox.showInformationMessage(
  JSON.stringify(result,null,2),'Routing result','OK'
);
```

公开接口 `IPCB_AutoRoutingProps` 写的是 `RoutingNets?: 'selected' | 'selectedComponents' | string[]`，但 autoRouting 页例子使用 `nets`；结果接口写的是 `successNetsCount/totalNetsCount`，例子使用 `routedNets/totalNets`。**存在文档不一致。** 第一次建议不指定网络筛选，仅传经过确认的 `ignoreNets/layers/...`，完整打印返回对象。需要精确网络筛选时，先在小规模现成线路上核验 `RoutingNets` 支持情况。

结果字段：`success` 仅表示成功启动；`duration` 毫秒，`failedNets` 未完成网络数组，`successNetsCount/totalNetsCount` 计数。启动成功不代表全部布完，更不代表 DRC 通过。

来源：[自动布线](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_document.autorouting.html)、[入参类型](https://prodocs.lceda.cn/cn/api/reference/pro-api.ipcb_autoroutingprops.html)、[结果类型](https://prodocs.lceda.cn/cn/api/reference/pro-api.ipcb_autoroutingresult.html)。

## DRC 检查及保存证据

```js
const details = await eda.pcb_Drc.check(true,true,true);
await eda.sys_FileSystem.saveFile(new Blob([
  JSON.stringify({checkedAt:new Date().toISOString(),details},null,2)
],{type:'application/json'}),'Butterfly-V1-PCB-DRC.json');
const passed = await eda.pcb_Drc.check(true,false,false);
```

第三参数 true 返回详细错误数组，false 返回 boolean。第一参数严格检查，PCB 当前统一严格模式；第二参数是否弹出 DRC UI。应保存实际结果，逐项检查焊盘编号、未连线、短路、距离、板框，不能把仅自动布线返回 success 当作检查通过。

来源：[PCB_Drc.check](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_drc.check.html)。

## 导出工程、装配和制造检查文件

这些操作只导出到本地，不下单。

```js
await eda.pcb_Document.save();
const exportAndSave = async file => {
  if (!file) throw new Error('Export returned no file');
  await eda.sys_FileSystem.saveFile(file);
};
await exportAndSave(await eda.sys_FileManager.getProjectFile(
  'Butterfly-V1',undefined,'epro2'
));
await exportAndSave(await eda.pcb_ManufactureData.getBomFile(
  'Butterfly-V1-BOM','csv'
));
await exportAndSave(await eda.pcb_ManufactureData.getPickAndPlaceFile(
  'Butterfly-V1-PickAndPlace','csv',ESYS_Unit.MILLIMETER
));
// 尚未审查完成时文件名应保留DRAFT，不能标为已可生产。
await exportAndSave(await eda.pcb_ManufactureData.getGerberFile(
  'Butterfly-V1-DRAFT-Gerber'
));
await exportAndSave(await eda.pcb_ManufactureData.get3DFile(
  'Butterfly-V1-DRAFT-3D','step',['Component Model'],'Outfit',true
));
```

Gerber 不指定 layers/objects 时按嘉立创默认制造需求导出；手工指定过少层可能漏掉阻焊、内层、钻孔。`get3DFile` 仅能在 STEP 输出中体现以 STEP 导入的元件模型；自动补模型依赖高度属性，不能替代真实外形验证。每次 `saveFile` 可能弹出保存框，主任务需顺序处理。

来源：[Gerber](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_manufacturedata.getgerberfile.html)、[BOM](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_manufacturedata.getbomfile.html)、[坐标文件](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_manufacturedata.getpickandplacefile.html)、[3D](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_manufacturedata.get3dfile.html)。
