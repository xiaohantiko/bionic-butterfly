# 原理图实际布线导出复查

## 完整接口与属性修复后的最终网表

最新原生网表已保存为 `engineering/Butterfly-V1-complete.enet`。启用 `--include-interfaces`，并仅应用明确记录的 `NRESET → nRESET` 名称别名后，检查通过：**52/52 器件、183 个引脚、0 错误**。报告为 `netlist-validation-complete.json`。

J1–J6 与 ANT1 共 7 组接口的 21 个引脚全部匹配既定网络；EP49/EP7 正确接地；C2/JP1/JP2 保持 BOM 不装、PCB 保留焊盘。C2、L1、Y1 之前缺失的属性均已恢复；45 个核心器件的全部指定非空 `instanceProperties` 与计划一致，详见 `actual-property-validation-complete.json`。

上述结果确认原理图网表完整且与当前设计意图一致，不代表 PCB 已布通或可生产。

## 最新原生 ENET 结果

随后通过新版 API 成功导出 `exports/Butterfly-V1-actual.enet`，原样保存为 `engineering/Butterfly-V1-actual.enet`。该文件是 EDA 的原生 `version/components/pinInfoMap` 网表。

- 完整覆盖 45 个器件、162 个引脚、38 个已命名网络。
- 严格逐字名称比较仅发现 `nRESET` 在导出中变为 `NRESET`；U1.24 与 R2.1 的连接仍一致。原始报告 `netlist-validation.json` 保留两个引脚名称差异和一个原名缺失，共 3 项。
- 用明确记录的 `netlist-name-aliases.json`（仅 `{ "NRESET": "nRESET" }`）再次核对：**PASS，0 错误**。报告 `netlist-validation-aliased.json`。未做其它大小写折叠或放宽规则。
- U1.49、U4.7 均实际连接 GND；25 个预期 NC 均未连接。未发现预期网络被误并。
- C2、JP1、JP2 的原生属性均为 `Add into BOM = no`、`Convert to PCB = yes`，保持了默认不装与 PCB 保留焊盘。

此轮 45 器件不包含尚待加入的外部接口。加入接口后应再执行带 `--include-interfaces` 的完整比对。

## 实际属性需补齐

在原生网表中逐器件核对全部非空 `instanceProperties`，发现以下回写值丢失，其余 42 个器件一致：

| 位号 | 要恢复的属性 |
| --- | --- |
| C2 | Value = DNP；Qualification = UNQUALIFIED |
| L1 | Value = 3.9nH |
| Y1 | Value = 32MHz CL8pF UNQUALIFIED；Load Capacitance = 8pF；Frequency = 32MHz；Qualification = UNQUALIFIED |

详细结果见 `actual-property-validation.json`。这些属性缺失不改变本轮连接结果，但会影响原理图可读性和 BOM，尤其 Y1 的频率/负载要求，须补齐后再制作物料单。

## 之前操作日志的历史检查

源文件：`exports/Butterfly-V1-schematic-wiring-3.json`，已原样保存为 `engineering/actual-schematic-wiring.json`。

### 历史操作日志结果

文件包含 `pages`、`errors`、`drc`，**不包含 `netlist` 字段**。`errors = ["undefined"]`，`drc = [{"type":"warn","count":7}]`。

各页操作记录共 137 个已布线引脚和 25 个 NC 引脚，覆盖 45 个器件、162 个引脚、38 个已命名网络。逐引脚与独立设计表比对：无遗漏、重复或预期网络不符。结果见 `wiring-log-validation.json`。这里验证的是创建操作记录，不是 EDA 电气连接引擎生成的实际网表。

使用严格原生网表验证脚本读取同一文件，按预期返回 FAIL：`No native ENET components found; refusing vacuous pass`。结果见 `netlist-validation.json`。不能声称实际网表已经验收通过。

7 条 DRC 警告仅有汇总数量，当前无法定位到具体器件、网络或规则。虽然操作记录也有 7 个待加接口的单端点网络，数量相等并不能证明警告原因相同。

### 已采用的导出修复

先保存工程，再独立导出原生 ENET。原调用 `sch_Netlist.getNetlist('JLCEDA')` 在官方文档已弃用；官方替代接口为：

```javascript
const f = await eda.sch_ManufactureData.getNetlistFile('Butterfly-V1', 'JLCEDA');
if (!f) throw new Error('Empty native netlist');
await eda.sys_FileSystem.saveFile(f, 'Butterfly-V1.enet');
```

若导出仍失败，应导出详细 DRC 结果与异常信息再定位，不能用操作日志重建一个“实际网表”代替导出。API 返回 `File`，必要时用 `await f.text()`获取原始文本；直接 JSON.stringify(File) 会丢失文件内容。

官方接口依据：[getNetlistFile](https://prodocs.lceda.cn/cn/api/reference/pro-api.sch_manufacturedata.getnetlistfile.html)、[已弃用的 getNetlist](https://prodocs.lceda.cn/cn/api/reference/pro-api.sch_netlist.getnetlist.html)、[JLCEDA 枚举值](https://prodocs.lceda.cn/cn/api/reference/pro-api.esys_netlisttype.html)。
