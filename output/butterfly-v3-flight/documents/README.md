# 仿生蝴蝶白皮书与工程操作说明

## 公开版文件核对

2026 年 12 月 3 日公开版更新了五个文件。两份工程报告的 Word 版本改用相对链接，连同仓库下载后可打开对应工程资料。两周指南的 Word 和 PDF 把第 3 页的电脑路径改为 `~/butterfly-fw`。旧版主板导读第 1 页采用本项目重绘的四翼示意，图中标出左前翼、右前翼、左后翼和右后翼。两版白皮书沿用存档原件。

[公开版与存档原件的大小和 SHA-256](publication-artifacts.json) 可用于核对这五份文件。[白皮书和工程报告记录](artifact-validation-v1-1.json)、[旧版记录](artifact-validation-v1.json)及[两周指南记录](beginner-guide-validation-v1-0.json)列出公开文件的校验值。工程报告记录中的 `bytes` 是 PDF 字节数，`docx_bytes` 是 Word 字节数。下文保留 2026 年 9 月的排期和设计状态，当前主板和试验进度见[项目首页](../../../README.md)。

## 2026 年 9 月的资料

最新新增《新手学习与两周制作手册》v1.0，署名赵栩晗，共8页：[学习手册 Word](../../docx/butterfly-beginner-two-week-guide-v1-0.docx)、[学习手册 PDF](../../pdf/butterfly-beginner-two-week-guide-v1-0.pdf)。按用户每天4–6小时编排，日期为2026年9月9–22日；包含电学/PWM、读图与固件、Type-C、轻量翼组、操作练习、14天条件性排期和12条官方资料。已逐页检查，正文与全部表格文字回读完整。该排期替代下方历史白皮书的9月8–13日安排，不表示电路、采购或实物已经完成。

最新核心清单已独立排版，署名赵栩晗，共3页：[核心部件清单 Word](../../docx/butterfly-core-parts-v1-0.docx)、[核心部件清单 PDF](../../pdf/butterfly-core-parts-v1-0.pdf)。内容对应当前驱动与翼材样品、主板用料状态和采购核对；两种格式均已检查，以下长篇白皮书保留原版。

> 2026-09-08：新增[机载 USB-C 充电设计补充说明](../usb-c-charging.md)，署名赵栩晗，取代 v1.1 的“首版离机充电”产品方案。以下 Word/PDF 保留为 MB0.1 历史基线，须结合[MB0.2 电路修订](../mainboard-v0.2/README.md)及本次充电补充说明阅读；MB0.2 EDA 尚未加入充电电路。

署名：赵栩晗。文档版本1.1，2026年9月8日。设计依据为V3和主板V3 MB 0.1。

后续推进顺序以[当前核心部件选型](../next-step.md)为准：主板、扑翼驱动和翼膜/碳杆优先，实验台后移；新增KST A06 V6.0样品选择。以下v1.1文件保留原版，不把其中旧排期和旧候选顺序冒充本次更新。

- [白皮书 Word](../../docx/butterfly-whitepaper-v1-1.docx)
- [白皮书 PDF](../../pdf/butterfly-whitepaper-v1-1.pdf)
- [工程与操作说明 Word](../../docx/butterfly-engineering-operations-v1-1.docx)
- [工程与操作说明 PDF](../../pdf/butterfly-engineering-operations-v1-1.pdf)

白皮书共6页，工程与操作说明共25页，均已逐页检查。

白皮书说明项目目标、视频参照、飞行原理、系统架构、现状和里程碑。工程与操作说明保留详细工程报告内容，补齐H2C打印步骤、具体工具型号、地面接线表、静态检查、软件使用边界及本周安排；含气动公式、主板候选器件清单和接口定义，并加入主板功能复核、制板阻断项和首板验收步骤。厂家规格、设计选值、操作设置和待确认项分别标明。

已确认条件：拓竹H2C、成都收货、尚无可调温焊台，电源和测量工具需补齐，首轮暂不设预算上限，每天可投入4–6小时。旧文档中的2026年9月8日至13日单翼样机排期保留为历史，当前采用上方两周计划。当前未取得采购、打印或通电完成反馈，也没有带翼或自由飞行结果。

原舵机工具的交付配置保持禁能。现已另外提供[独立无执行器波形测试入口](../bench/scope-only/README.md)，38 项离线测试通过，尚未连接实物；首次无翼舵机资格验证仍需补齐，不能修改confirmed来绕过。配套[台架操作入口](../bench/README.md)、[接线说明](../bench/electronics/wiring.md)、[H2C首件步骤](../bench/cad/h2c-first-print.md)和[备料清单](../bench/parts.md)以各自最新说明为准，未将旧 Word/PDF 冒充同步更新版本。

原理图与地面工具见[项目说明](../README.md)。本文件不是采购订单或制造放行。旧1.0版Word和PDF保留作历史资料，不作为本轮操作依据。

## 可维护源文件

source保存两份正文和审核材料，assets保存原创架构图和公式。tools/build_documents.py生成两份Word，PDF从同一Word渲染并逐页检查；署名在首页、页脚和文件作者属性中一致。正文与表格可编辑，公式以高分辨率图像插入，其源式见tools/build_equations.cjs。中文渲染使用本机Arial Unicode字体，PDF嵌入所需字体。
