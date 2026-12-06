# 嘉立创 EDA 专业版：原理图、封装和 PCB 对应工程

**双 KST A06 的当前六层台架板为 A06-R2。** 可在嘉立创专业版导入整板或下载经过核验的制造包。[修订版六层 EDA 工程](../a06-r2/Butterfly-MB05-PCB-Bench-A06-R2.epro2) · [制板与复测结果](../a06-r2/README.md) · [R1 的门限计算与沿用的 BOM](../a06-r1/README.md)

赵栩晗 · 2026-12-03。本目录从 [MB0.5 主电路](../power-review.md)与实际 KiCad PCB 的焊盘、放置、走线和过孔生成独立 EDA 工程。**用于审图，不用这两个文件直接制板**。

在专业版 3.2.186 中新建独立工程，实际导入上版六层文件并执行 PCB DRC。默认规则首检报告 290 项，分为过孔尺寸 196 项、焊盘至走线或过孔的间距 61 项、同封装焊盘间距 32 项及图板网表差异 1 项。修正圆角编码后的两个对照样例恢复源板几何；重新导入六层包，默认规则 DRC 降至 229 项。61 项焊盘至走线或过孔的间距报警全部消失。余下 1 条图板提示的更新预览列出属性与规则动作，437 个已接端点核对一致。[本次完整复测与原生检查记录](../../../verification/2026-12-03-system/README.md)

| 文件 | 用途 | 原始 PCB 的检验 |
|---|---|---|
| [Butterfly-MB05-PCB-Bench.epro2](Butterfly-MB05-PCB-Bench.epro2) | 六层、70 × 56 mm 的台架电路；R49 为 127 kΩ 的基线 | [KiCad 原始台架工程](../layout-bench/placement.kicad_pcb) · [原始台架 DRC](../layout-bench/native-drc.json) |
| [Butterfly-MB05-PCB.epro2](Butterfly-MB05-PCB.epro2) | 四层、42 × 36 mm 的早期机载布局；仍有未通网络与间距错误 | [KiCad 原始机载工程](../layout/placement.kicad_pcb) · [原始机载 DRC](../layout/native-drc.json) |

两个包均含 31 个封装文档，而非以封装名作为注释。器件和原理图实例都指向真实封装；设备的通用位号采用前缀加问号，原理图及 PCB 实例使用 U1、C1 等实际位号。以压缩内的记录重新解析，逐一核对了 147 个器件、459 个逻辑脚、462 个编号焊盘实例和 86 条命名网络。数量差来自 Type-C 壳体的四个同编号焊脚。查阅[台架转换读回](Butterfly-MB05-PCB-Bench-readback.json)与[早期机载转换读回](Butterfly-MB05-PCB-readback.json)中的源 PCB 哈希；成功读回不等于原生 ERC 或 DRC 通过。

同一原理图已在真实专业版 3.2.186 [运行原理图 DRC](../review/corrected-native-sch-drc.txt)，致命错误、错误、警告均为零，另有 1 条 J11 的空编号机械孔提示。Type-C 两个 NPTH 定位孔保留，无对应电气引脚。[编辑器实际导出网表](../review/lceda-export.tel)的 86 条命名网络和 437 个有网端子与源设计[逐条相同](../review/app-netlist-check.json)。本项不代表 PCB 编辑器的 DRC；六层台架 KiCad 对冻结版已单独实跑，0 违规、0 未连。

KiCad 内坐标、长度与焊盘尺寸按 1 mil = 0.0254 mm 转换。铜焊盘、槽孔、NPTH、中央裸露焊盘的独立锡膏窗、板外形、覆铜边界、走线与过孔分别转换。非铜图形未完整转换，包括晶振胶点和部分辅助文字；物理叠层、间距/过孔/阻焊规则以及 KiCad 的已填实地铜未导入。请在 EDA 载入时设置实际板厂规则和叠层、重建全部覆铜并再跑 DRC。该转换不能继承原工具的制造放行结论。所有层和铜形状的正式对照均以 KiCad 源文件为基准。

复现：在仓库根目录运行 `python3 -B hardware/mb05/native/build_native.py`，再加 `--bench` 生成台架包。脚本使用归档的本板层表 layers.json和 Python 标准库。[上游封装来源与许可](../layout/library-license.md)。
