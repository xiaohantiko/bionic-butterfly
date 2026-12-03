# 蝴蝶 V1：纯铜接口原生工程包

`Butterfly-Copper-Interfaces-V1.epro2` 是独立的补充工程，包含四个自定义元件的原理图符号、真实焊盘封装、器件关联及一页放置示例。它不会覆盖主工程；需要通过嘉立创 EDA 的正常导入流程使用。

| 器件 | 封装铜焊盘 | 编号 |
|---|---|---|
| BF_SOLDER3_2P2 | 3 × 1.4 × 1.8 mm 圆角矩形，间距 2.2 mm | 1、2、3 |
| BF_SOLDER2_2P2 | 2 × 1.4 × 1.8 mm 圆角矩形，间距 2.2 mm | 1、2 |
| BF_SWD5_POGO_1P27 | 5 × 直径 0.9 mm，间距 1.27 mm | 1–5 |
| BF_TP1_0P9 | 直径 0.9 mm 单焊盘 | 1 |

各符号引脚均为 Passive，符号编号与封装编号严格一致。焊盘为顶层 SMD、无孔、阻焊扩展 0.05 mm。第一脚左边有小丝印圆点。没有连接器实体或 3D 连接器模型。

器件库与放置实例同时设置 `Add into BOM=no`、`Convert to PCB=yes`，所以是可进入 PCB 的电气接口，采购 BOM 不应增加连接器。接口信号未硬编码；将器件放入主原理图后按主设计连接，以免误用任意 SWD 脚序。

助焊层采用嘉立创公开 V3 范例中实际出现的 `topPasteExpansion=-3937`、`bottomPasteExpansion=-3937`，使钢网开口收缩为空。结构检查已确认编码存在，**最终仍需在导入后查看助焊层及 Gerber，确认目标客户端确实未产生开口**。

## 使用方法

1. 使用“文件 → 导入 → 嘉立创 EDA（专业版）”，选择 `.epro2`。
2. 可作为新工程先检查，也可选择保存到已有工程；为避免混淆，示例板子名为 `Copper-Interfaces`，原理图名为 `Copper-Interface-Library`。
3. 查看示例页四个器件，确认引脚编号、显示和封装关联。工程库中应出现四种新器件与对应符号/封装。
4. 从工程库把需要的器件放入主原理图，或复制示例器件到主原理图，设置实际位号与网络。
5. 从主原理图正常导入 PCB；检查 pad 编号与实际网络，按整机结构布局。

该补充工程未包含布线 PCB，不会产生一个可以直接生产的接口板。直接焊线、弹针工装与应力释放结构由主工程确定。

## 文件与验证

- `generate_interfaces.py`：生成器，使用 Python 标准库；依据官方 V3 公开文档及官方范例的结构，不读写客户端数据库。
- `validate_interfaces.py`：重新检查 ZIP 根层级、JSON 记录、15 个文档、器件关联、符号子部件、焊盘尺寸和间距、编号一致性、BOM/PCB 标志及助焊抑制。
- `validation-report.json`：本次校验结果，`STRUCTURAL_CHECKS_PASS`；`appImportVerified=false` 与 `gerberPasteVerified=false` 明确区分未完成的客户端验证。
- `interface-manifest.json`：所有器件、符号、封装及示例图页 UUID。
- `.epru` 与 `project2.json`：可读原生工程源文件，与包内数据一致。

生成与校验：

```sh
python3 generate_interfaces.py
python3 validate_interfaces.py
```

ZIP 根部为 `project2.json` 和 `Butterfly-Copper-Interfaces-V1.epru`，无额外套目录，无外部图片或模型资源依赖。每条日志是两个 JSON 对象，以 `||` 分隔、`|` 结尾；各文档由 `DOCHEAD` 划分。

官方依据：[V3 文件格式](https://prodocs.lceda.cn/cn/format/index/)、[官方格式包与范例](https://image.lceda.cn/files/lceda-pro-file-format-v3_2025.10.21.zip)、[专业版导入流程](https://prodocs.lceda.cn/cn/import-export/import-easyeda-pro/)。
