# MB0.5 蝴蝶电路板 · 看图与验证

[六层台架贴片资料](a06-r2/pcba/README.md)包含生产 BOM、坐标、钢网和单板顶视图。L2 已定大陆现货益嘉源 C41405942。首轮贴五块，U3、U10 先按原型号代采，U21 和 Y1 核对工单分配。

**双 KST A06 的当前六层台架整板为 A06-R2。** 该版沿用 R49 的 105 kΩ 门限修订，并修正实物板的过孔、焊盘、局部走线和原理图与 PCB 的元件对应关系。[工程与裸板打样文件](a06-r2/README.md) · [嘉立创六层工程](a06-r2/Butterfly-MB05-PCB-Bench-A06-R2.epro2) · [完整 BOM](a06-r1/bom.csv)

赵栩晗 · 2026-12-03。优先查看 **70 × 56 mm、六层台架版**，用于检查控制、充电及双舵机接口。它不是机载飞行板，未打样、未接电池、未做射频或真机测试。

**A06-R2 已通过裸板打样前的设计检查。** 嘉立创专业版 4.1.126 在原板和修订板重铺后按相同默认规则检查，229 项降至 0 项。原始 3.2.186 的 290 项首检记录保留作历史对照。贴片装配、带载上电和飞行分别需要后续验证。[软件实测、生产铜图和 PDF](../../verification/2026-12-06-pcb-drc/README.md) · [早期检查记录](../../verification/2026-12-03-system/README.md)

第一次看这块板，先看[中文实位导览图](guide/board-guide.png)或[逐件说明 PDF](guide/主板逐件说明与扩展.pdf)。[147 个器件](guide/components.md)和[86 条电气网络](guide/nets.md)分别列出用途，可在[器件坐标表](guide/components.csv)和[网络引脚表](guide/nets.csv)查找焊接位置与连接关系。[扩展接线](extensions/README.md)说明如何接手机状态显示、红外试动，以及[怎样放置电池](extensions/battery/README.md)。

![红色顶层、蓝色第一内层，隐藏大面积铺铜以显示真实走线](preview/board-traces.png)

原始 PCB 没有改动，这张顶视图仅显示两个信号层。亮点是孔，矩形是焊盘。从板子左下方的 Type-C 开始找，中央靠上的方形多脚器件是 STM32，上边从左到右有电池 J1、调试 J2、接收机 J4、左右舵机 J7/J8。[带中文标识的器件顶视图](layout-bench/assembly-map.svg) · [显示顶层铺铜的原始图](layout-bench/top-copper.svg)。

| 想看什么 | 文件与证据 |
|---|---|
| 在自己的嘉立创 EDA 里看布线 | 开始页选择**导入专业版**，选[A06-R2 六层工程](a06-r2/Butterfly-MB05-PCB-Bench-A06-R2.epro2)，选新建工程，展开工程树、双击 PCB。打开原理图可查看 8 张电路页。不要选第一轮仅含原理图的 review 包。 |
| 阅读全部图纸 | [旧版九页原理图 PDF，R49 为 127 kΩ](kicad/MB05-schematic.pdf) · [A06-R1 整板 BOM](a06-r1/bom.csv) · [电源设计与上电步骤](power-review.md) |
| 检查是否连对 | [嘉立创初查](review/first-native-drc.txt)有 147 个缺失封装；修正后[软件原生报告](review/corrected-native-sch-drc.txt)为 0 致命、0 错误、0 警告，有一条 J11 无编号焊盘信息。USB 封装含无电气引脚的定位孔；[原生导出网表](review/lceda-export.tel)与定义逐点对比 [86 个网络、437 个已接端点完全匹配](review/app-netlist-check.json)，另有 22 个明确 NC。 |
| 检查是否布通 | [六层 KiCad 完整 ZIP](kicad/Butterfly-MB05-Bench-KiCad.zip) 在独立目录打开，通过 [ERC、原理图与板一致性、PCB DRC](kicad/native-report-bench.json)；[实际铜层检查](layout-bench/native-drc.json)在已启用规则下 0 违规、0 未连。文件内列出默认未启用规则。[嘉立创转换说明与限制](native/README.md)独立列出。 |
| 测试逻辑和电源 | [编译出的 ARM 指令回放](control/README.md)涵盖七种用例；[ngspice 独立负载测试](analog/README.md)覆盖三种供电条件；[升压开关与充电边界](power-checks.json)以及[首板示波器检查](power-review.md)另列。 |
| 能否装进蝴蝶并飞行 | 台架版按板材估计约 8.70 g，已超过原机载主板 3 g 配额。42 × 36 mm 紧凑板仍有 37 个未连、6 个间距违规；双 A06 未通过飞行驱动筛选。[飞行验证 PDF](飞行验证.pdf)与[计算过程](../../verification/2026-12-03-flight/README.md)。 |

## 板外怎样连接

[一页看图接线 PDF](preview/接线与板图.pdf)可与编辑器并排打开，或打印带到台架。

以下为板端焊盘编号；不按商家线色猜脚序。第一轮使用能吸收充电电流的电池模拟器与假负载。[上板步骤及停止条件](power-review.md)。

| 位置 | 板端顺序 / 目标 |
|---|---|
| J11，左下边缘 | Type-C 只接 5 V 充电输入。USB 有电时硬件关闭飞行支路。 |
| J1，上边偏左 | 1 受保护包 P+；2 电池包的 10 kΩ NTC；3 P−。需要厂家确认内部逐节保护及均衡；2 脚绝不是电芯中点。 |
| JP2，中部 | 1、2 接外置保持型开关。断开为关机，闭合为飞行电源请求。 |
| J4，上边中部 | 1 接收机 5 V；2 GND；3 板 RX 接接收机 TX；4 板 TX 接接收机 RX。信号为 3.3 V 逻辑。 |
| J7、J8，上边右侧 | 各自 1 GND、2 ACT_V、3 PWM。J7 接左舵机带左前/左后翼，J8 接右舵机带右前/右后翼。不能把裸电机接在 PWM 脚。 |

等效供电阻抗 0.60 Ω、开路 6.6 V、2 A 负载时舵机电源模型降至 5.16 V，可触发欠压；不是任意电池都能带动。台架设计可继续评审，未授权生产放行。实物前置条件包括电池型号核准、核对极性与 3D 尺寸、电源热回路审核、充电及舵机换向示波器实测。没有实物飞行时间或收讯距离数据。
