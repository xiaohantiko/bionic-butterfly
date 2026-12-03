# 导入已合并的原生工程副本

已通过 GUI 导入和真实 ENET 接口核对的完整副本是：
`../Butterfly-V1-interfaces-fixed.epro2`

它包含原 `Downloads/Butterfly-V1.epro2` 的完整工程，加上 J1–J6 和 ANT1、所需 4 种符号/封装/器件库，以及对应的 21 个电气网络连接。C2、L1、Y1 的待选型属性已补全，P2/P3 的两张重叠 A4 图框已移除。原始导出和正在编辑的工程没有被修改。

在嘉立创 EDA 专业版中通过“文件 → 导入 → 嘉立创 EDA 专业版”选择上述文件，作为一个新的本地工程导入。这是一个完整工程副本，不应再完整合并进原工程，以免得到第二套板及图页。

导入后应先检查：

1. 三页原理图分别保留原电路，并显示 J1–J4、J5/J6、ANT1 的接口组；新接口位于原电路下方 y=-1200 附近，适合通过查找位号定位。
2. 原 45 个采购/占位器件加 7 个铜焊盘接口，共 52 个电气器件；接口不加入 BOM，但转换 PCB。
3. 导出 ENET 网表，核对接口 21 个焊盘连接与 `../pin-net-review.json` 的 `interfaces` 完全一致；`nRESET` 可能由 EDA 规范化为 `NRESET`。
4. 重新运行原理图设计规则检查。原有单端网络警告应由相应接口的新增端点消除；实际结果以导入后检查为准。
5. 再将原理图更新导入 PCB，确认每个接口有真实编号的铜焊盘；不要把它们当作需要采购的连接器。
6. 在需要制造文件时，确认这些焊盘的阻焊开窗存在、钢网层没有开口。原生字段采用官方 V3 样例中的负缩量写法，但最终以实际导出的 Gerber 为准。

ANT1 是 RF_50OHM/GND 两焊盘的天线馈电设计接口，不等于已完成天线匹配或完成可飞验证。

## 生成与审计

- `merge_into_export.py`：读取原导出，仅在新的文件中追加库文档和接口。
- `finalize_merged_copy.py`：读取前述副本，修复 7 项属性，并仅移除精确识别的两张绘图框。
- `../Butterfly-V1-with-interfaces.merge-report.json`：接口、页码、网络端点与来源文件 SHA256。
- `../Butterfly-V1-with-interfaces-reviewed.report.json`：属性修复、绘图框移除数量及最终文件 SHA256。

生成阶段已经通过 ZIP CRC、引用图、接口编号与网络对应检查。尚未将结构检查视为嘉立创实际导入、网表或 PCB 验证。

使用的官方资料：
- [嘉立创专业版文件格式](https://prodocs.lceda.cn/cn/format/index/)
- [导入嘉立创 EDA 专业版文件](https://prodocs.lceda.cn/cn/import-export/import-easyeda-pro/)

## 实际导入结果更新

`Butterfly-V1-interfaces-fixed.epro2` 已由父任务通过嘉立创 GUI 导入，并成功导出 `Downloads/Butterfly-V1-complete.enet`。本任务已核对全部 7 接口、21 个引脚的真实网络，完全符合接口表（nRESET 被 EDA 规范化为 NRESET），且均不加入 BOM、均转换 PCB。整体电路网表由独立电路审查任务另行核对。PCB 实际导入及钢网检查仍由后续 PCB 阶段完成。

**较早的 `with-interfaces` 和 `with-interfaces-reviewed` 包已作废，请不要导入。** 它们暴露了原生源文件 EOF BLOB 无终止分隔符的拼接问题；fixed 包已将每条记录明确终止，BLOB 放到最后，并补全自定义符号的根 Symbol 属性。`repair_native_interfaces.py` 是修复生成器。
