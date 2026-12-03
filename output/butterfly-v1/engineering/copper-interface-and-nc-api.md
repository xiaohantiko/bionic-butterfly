# 铜焊盘接口、NC 与可见网名：V3.2 实施说明

## 1. 不装连接器的真实器件

已提供 `30-create-copper-interface-library.js`。通过公开库 API 创建符号、封装及关联器件，不直接写数据库：

1. `lib_LibrariesList.getPersonalLibraryUuid()` 获取可写个人库。
2. `lib_Symbol.create(libUuid,name,[],2,description)` 建普通元件符号。
3. `lib_Symbol.openInEditor(symUuid,libUuid)` 打开符号；`sch_PrimitivePin.create(x,y,'1','1',0,20,null,'None','Passive')` 建电气引脚；`sch_Document.save()`。
4. `lib_Footprint.create` + `openInEditor`；`pcb_PrimitivePad.create` 建真实铜焊盘，并以相同字符串编号逐一匹配；`pcb_Document.save()`。
5. `lib_Device.create(libUuid,name,[],{symbol:{uuid:symUuid,libraryUuid:libUuid},footprint:{uuid:fpUuid,libraryUuid:libUuid}},description,{designator:'J',addIntoBom:false,addIntoPcb:true})`。
6. 用新 deviceUuid 放入原理图，`addIntoBom=false, addIntoPcb=true`，通过正常 `PCB_Document.importChanges` 进入 PCB。

模板生成：

| 名称 | 铜焊盘 | 用途 |
|---|---|---|
| BF_SOLDER3_2P2 | 3 个 1.4 × 1.8 mm 圆角矩形，2.2 mm 间距 | 直接焊接三根引线，编号 1/2/3；实际信号由原理图定义 |
| BF_SWD5_POGO_1P27 | 5 个直径 0.9 mm 圆焊盘，1.27 mm 间距 | 五线 SWD 弹针接触；脚序由原理图固定 |
| BF_TP_0P9 | 1 个直径 0.9 mm 圆焊盘 | 单独测试点 |

这省去的是板端连接器的实体和采购物料，不代表接口完全无重量；引线、焊锡与机械应力释放仍占重量。电池接口是否允许直接焊线由整机维护方案决定，不应默认把用户可拆卸电池焊死。

脚本仅建库并保存 UUID/源码 JSON，不会自动删除原连接器或擅自重命名网络。第一脚旁有短丝印标记。当前铜焊盘采用默认阻焊/助焊参数，**钢网必须核对并去除无需上锡的测试点开口**；不能因为 addIntoBom=false 就假定钢网不会开孔。`IPCB_PrimitiveSolderMaskAndPasteMaskExpansion` 公开键名为 `topPasteMask/bottomPasteMask/topSolderMask/bottomSolderMask`，但不宜在未测行为前用过大负扩展冒充取消钢网层。

官方来源：[创建符号](https://prodocs.lceda.cn/cn/api/reference/pro-api.lib_symbol.create.html)、[创建符号引脚](https://prodocs.lceda.cn/cn/api/reference/pro-api.sch_primitivepin.create.html)、[创建封装](https://prodocs.lceda.cn/cn/api/reference/pro-api.lib_footprint.create.html)、[创建焊盘](https://prodocs.lceda.cn/cn/api/reference/pro-api.pcb_primitivepad.create.html)、[创建器件关联](https://prodocs.lceda.cn/cn/api/reference/pro-api.lib_device.create.html)。

文档中的一个不一致：`LIB_Symbol.create` 示例用 `'1'` 当普通符号，但 [ELIB_SymbolType](https://prodocs.lceda.cn/cn/api/reference/pro-api.elib_symboltype.html) 枚举定义普通元件 COMPONENT 为 **2**；脚本按枚举传 2。不要混淆 ELIB_LibraryType 的字符串 `'2'`（符号库类型）与元件符号类型数值 2。

## 2. 对实例引脚打 NC

建议使用 `component.getAllPins()` 获取有公开方法的对象；`getAllPinsByPrimitiveId` 部分文档示例称其结果可直接读属性，但不能保证纯对象有 setter。

```js
const parts = await eda.sch_PrimitiveComponent.getAll();
const u1 = parts.find(c=>c.getState_Designator()==='U1');
const approvedNcNumbers = new Set(['替换成经原厂数据手册确认的引脚编号']);
const pins = await u1.getAllPins();
for (const pin of pins) {
  if (!approvedNcNumbers.has(pin.getState_PinNumber())) continue;
  const editing = pin.toAsync();
  editing.setState_NoConnected(true);
  await editing.done();
}
const check = (await u1.getAllPins()).map(p=>({
  number:p.getState_PinNumber(),name:p.getState_PinName(),
  noConnected:p.getState_NoConnected()
}));
await eda.sch_Document.save();
```

`setState_NoConnected` 设置状态，`done` 提交实例引脚变化。器件引脚只允许改 pinNumber/noConnected，不可在实例中改任意坐标或长度。**EP、VSS、GND 不能因库命名“NC”就批量标 NC**；EP 是否必须接地取决于真实器件数据手册。本文不替代电路审查。

来源：[器件引脚 done 示例](https://prodocs.lceda.cn/cn/api/reference/pro-api.isch_primitivecomponentpin.done.html)、[setState_NoConnected](https://prodocs.lceda.cn/cn/api/reference/pro-api.isch_primitivepin.setstate_noconnected.html)、[实例 getAllPins](https://prodocs.lceda.cn/cn/api/reference/pro-api.isch_primitivecomponent.getallpins.html)。

## 3. V3 显示网络名称

`sch_PrimitiveAttribute.createNetLabel(x,y,net)` **ADD since EDA v4**，当前 V3.2.186 不应依赖。

V3 可采用真实电气端口：

```js
const wire = await eda.sch_PrimitiveWire.create([pinX,pinY,endX,endY],'I2C_SDA');
if (!wire) throw new Error('wire failed');
const port = await eda.sch_PrimitiveComponent.createNetPort('BI','I2C_SDA',endX,endY,0,false);
if (!port) throw new Error('port failed');
```

供电/地使用 `createNetFlag('Power','VDD',x,y)` / `createNetFlag('Ground','GND',x,y)`。普通文本不提供电气网络连接；不能用 `sch_PrimitiveText.create` 代替网标。

可通过属性接口调整端口实际网名文本显示：

```js
const attrs = await eda.sch_PrimitiveAttribute.getAll(port.getState_PrimitiveId());
// 先打印真实属性key；通常为Net，但不可盲猜未知键。
const netAttr = attrs.find(a=>a.getState_Key()==='Net');
if (netAttr) await eda.sch_PrimitiveAttribute.modify(netAttr,{
  valueVisible:true,keyVisible:false,fontSize:10
});
```

导线 `getState_Net()` 对刚修改的多页网络可能短暂过期，官方说明需等待异步刷新。最终以保存后的导出网表、PCB导入结果和ERC核对。

来源：[V4 的 createNetLabel](https://prodocs.lceda.cn/cn/api/reference/pro-api.sch_primitiveattribute.createnetlabel.html)、[V3 createNetPort](https://prodocs.lceda.cn/cn/api/reference/pro-api.sch_primitivecomponent.createnetport.html)、[属性 modify](https://prodocs.lceda.cn/cn/api/reference/pro-api.sch_primitiveattribute.modify.html)、[导线网络状态说明](https://prodocs.lceda.cn/cn/api/reference/pro-api.isch_primitivewire.html)。

## 4. 更换已经放置器件的封装

公开 `ISCH_PrimitiveComponent` 有 `getState_Footprint()`，但没有 `setState_Footprint()`。`sch_PrimitiveComponent.modify({otherProperty:{Footprint:uuid}})` 未获官方文档保证，不能仅看自定义属性字符串就认定物理封装替换成功。

可靠公开路径是**建立修正封装关联的个人器件，再以相同符号替换原实例**：

```js
const source = u1.getState_Component();
const targetLib = await eda.lib_LibrariesList.getPersonalLibraryUuid();
const sysLib = await eda.lib_LibrariesList.getSystemLibraryUuid();
const correctedUuid = await eda.lib_Device.copy(
  source.uuid,source.libraryUuid,targetLib,[],
  'NRF52832-C77540-checked-EP4p6-'+Date.now()
);
const ok = await eda.lib_Device.modify(
  correctedUuid,targetLib,undefined,undefined,
  {footprint:{uuid:'b26a9d2d59844d82874a32c47fe8a256',libraryUuid:sysLib}}
);
const corrected = await eda.lib_Device.get(correctedUuid,targetLib);
```

上述目标封装 UUID 来自主任务已找到的实际库记录。需要核实它确实属于 sysLib，并且全部 48 个周边焊盘及 EP49 的编号、尺寸、方向符合原厂图纸。复制器件保留原采购 MPN、供应商编号、符号等；核对 corrected.property/association，避免因借用 -R7 封装而把 BOM 采购型号也换掉。

然后先在空位置放置修正器件，比较原新符号的引脚编号及相对坐标；相同后删除原实例、把新实例移至原位置/旋转/镜像，并恢复 U1 位号。若 PCB 已存在，保存原 UniqueId 并在删除旧实例后赋给新实例；否则不要制造两个相同 UniqueId。所有导线保持原坐标，必须重新导出网表核对连接没有丢失。

来源：[component getter 列表](https://prodocs.lceda.cn/cn/api/reference/pro-api.isch_primitivecomponent.html)、[复制器件](https://prodocs.lceda.cn/cn/api/reference/pro-api.lib_device.copy.html)、[修改器件真实关联](https://prodocs.lceda.cn/cn/api/reference/pro-api.lib_device.modify.html)。

## 5. 半离线实测补充：个人库 UUID 为空

主任务实测 V3.2.186 半离线环境：`getPersonalLibraryUuid()` 返回 undefined，`getAllLibrariesList()` 返回空数组，`getProjectLibraryUuid()` 返回 `project`；原始 30 脚本在创建前停止，未创建任何库资源。

官方 `getAllLibrariesList` 明确**不包含系统库、个人库、工程库、收藏库**，所以空数组本身不能证明整个客户端没有库。公开库列表 API 中未发现“新建本地库文件”的方法。`registerExtendLibrary` 仅扩展包可用，独立脚本会抛错。

官方本地元件库建立入口：

- 开始页“新建元件库”；或
- 已打开文档后，“文件 → 新建 → 元件库”。

新库出现在底部左侧库列表，新建符号/封装/器件时可选保存到该库。半离线的库与工程存储在本地，默认库目录为 `Documents/LCEDA-Pro/libraries`。这些是正常 GUI 操作，不需要直接写 `.elib` 数据库。

当前工程库 UUID `project` 来自公开 getter，可以试用作 `lib_Symbol.create` 的参数；但官方未明确承诺所有库种类均允许直接 create，所以必须看实际返回与回读。若 create 不成功，用 GUI 创建本地库，或使用系统库已有的真实单焊盘测试点器件组成 3/5 点阵列。

系统测试点替代方案不依赖自定义库：搜索 `TestPoint` 或 `测试点`，检查器件确为裸铜焊盘并具有真实封装，放置时 `addIntoBom=false,addIntoPcb=true`，每个点有独立位号和网络。正常导入 PCB 后排成所需间距即可。

导入方案：官方支持 `.esym/.efoo/.elibz` 或工程 `.epro/.epro2`。`sys_FileManager.importProjectByProjectFile(file,'JLCEDA Pro',props,{operation:'Existing Project',existingProjectUuid})` 是公开导入入口，但文档注明库提取配置尚不完整，并且半离线调用仍需实际验证。不要将未找到公开文档的 `importDesignContent` 当成稳定公共 API。用 GUI“文件→导入→嘉立创EDA专业版”是官方支持路径。

来源：[客户端库建立教程](https://prodocs.lceda.cn/cn/faq/client/)、[getAllLibrariesList排除范围](https://prodocs.lceda.cn/cn/api/reference/pro-api.lib_librarieslist.getalllibrarieslist.html)、[外部库仅扩展可用](https://prodocs.lceda.cn/cn/api/reference/pro-api.lib_librarieslist.registerextendlibrary.html)、[公开工程导入 API](https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_filemanager.importprojectbyprojectfile.html)。
