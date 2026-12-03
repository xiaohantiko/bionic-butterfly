# MB0.5 PCB 实体评审板

赵栩晗 · 2026-12-03。打开 [KiCad 工程](placement.kicad_pro)，进入 [四层板](placement.kicad_pcb)。此处是可检查的电路板工程；不得据此下单。配套的[嘉立创 EDA 原理图](../Butterfly-MB05-integrated-review.epro2)和[设计网络定义](../design.json)在上一级。[原生读回](native-audit.json)核对整块板实际加载后的位号、全部电气脚和网络归属；[KiCad 原生 DRC](native-drc.json)分别列出几何违规与仍缺少的电气连接。

[顶层铜图](top-copper.svg)。该紧凑方案有 1,619 段铜线、221 个过孔，KiCad 原生填铜并回读后有 **37 处未连接、6 处间距不足**。机械/飞重探索保留本版，完整电连接实验改用[独立台架板](../layout-bench/README.md)。

## 尺寸、飞重与安装

板框中心线尺寸 42 × 36 mm，标称 0.60 mm，四层。USB 插口朝板边，位置用 GCT 官方封装内的 PCB Edge 标记确定，4 只壳脚和 2 只定位孔单独存在。规格为 16 接点 USB4105-GF-A，并非通用“16 脚 Type-C”；不能替换为其他外形。J1/J7/J8 用大焊线焊盘，J4 为遥控接收机。专用焊线、测试用裸焊盘均无钢网开窗；需要线束固定和拉力验证，未指定安装孔或机身固定点。没有完成真实翼轴的三维绕线/插头拔插干涉检查。

**3 g 只是原设计给装好 USB 的整板预算。** 粗估 FR-4 基材体积 0.9072 cm³，如按 1.85 g/cm³，其质量约 1.68 g（用整板厚度估算基材，略高估）；即便暂取每层 18 µm、面积覆铜率 25% 至 65%、铜密度 8.96 g/cm³，四层铜仍约有 0.24–0.63 g。二者合计约 1.92–2.31 g，USB、晶体、电感、IC、焊锡等尚未计入。该估算不采用实物覆铜率，也没有证实整板低于 3 g。必须先取得样板实重和装完的重心，才能回填整机飞行模型。

## 封装与网络

来源为 [KiCad 官方封装库 9.0.0](https://gitlab.com/kicad/libraries/kicad-footprints/-/tree/9.0.0)，使用其中指定封装并本地化实例库。许可随[本地封装库说明](library-license.md)。脚号审核包含 U1 的中心盘 49→EP，U3 的 9→EP，U11 的 7→EP，以及 USB 四个壳体焊盘 S1→SH。U5 采用同一组 DRV 焊盘几何，保留其独立电气图的中心脚号 7。通过编号核查并不自动证明封装适合量产；焊膏面积、焊盘公差、DFN 栅格热通孔、主电流和 ESD 回流须另行评审。

- USB 逐脚对照 [GCT 外形与推荐焊盘](https://gct.co/files/drawings/usb4105.pdf)；U1 对照 [STM32F411 厂商资料](https://www.st.com/en/microcontrollers-microprocessors/stm32f411ce.html)，选用 7 mm、0.5 mm 节距、5.6 mm 热盘。
- L1 使用现成 XAL4020 双焊盘，其 0.98 × 3.4 mm、中心距 2.37 mm 与 [XGL4020 厂商推荐图，第 3 页](https://www.coilcraft.com/getmedia/76c9c081-4945-4c85-9129-9356e1ad6734/xgl4020.pdf)一致，料号仍为 XGL4020。L2 由 [XFL3012 厂商推荐图，第 1 页](https://www.coilcraft.com/getmedia/f76a3c9b-4fff-4397-8028-ef8e043eb200/xfl3012.pdf)生成两块 1.0 × 2.90 mm 铜盘，中心距 2.03 mm。
- U21 选用 [LTC4079 DD](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4079.pdf) 的 3 × 3 mm、0.50 mm 节距、1.65 × 2.38 mm 中心焊盘；U2 用 ST 式 3×4 脚边界 LGA 候选，最终需用实际采购批次的推荐 land pattern 和 pin 1 对照。
- 放置按电源、射频接口、控制与充电区分组。脚号/网络自动比对覆盖 NC。板上只含接收机接口，没有 2.4 GHz 射频走线或天线；收讯仍取决于外接接收机和整机安装。
- 制程候选约束：最小间距/走线 0.15 mm，常规线宽 0.18 mm，动力网络默认 0.55 mm，普通孔盘 0.55 / 0.25 mm、动力孔盘 0.65 / 0.30 mm，孔到异网铜 0.18 mm。此为审核起点，不是板厂能力确认或温升额定。须逐项检查电源热回路/开关节点、分流电阻 Kelvin 采样、模拟地与 MCU 去耦、内层地平面及回流路径；自动布线不能替代这些工作。

## 复现

1. 保留此目录配套的 `MB05.pretty` 和 `fp-lib-table`。如要重新生成**未布线底板**，先从上述 KiCad 官方库解压 9.0.0，再运行 `python3 build_layout.py --library /path/to/kicad-footprints-9.0.0 --output /path/to/scratch`。不要把审查后带铜的版本覆盖掉。
2. 使用 KiCad 自带的 Python/pcbnew 从上述底板导出 Specctra DSN：`python3 native_checks.py /path/to/scratch/placement.kicad_pcb --export-dsn /path/to/input.dsn`。用 [Freerouting 官方版](https://github.com/freerouting/freerouting/releases/tag/v2.6.0) 读取 DSN、输出 SES。
3. 使用 KiCad 的 Python 导回输出文件：`python3 native_checks.py placement.kicad_pcb --import-ses /path/to/output.ses`。用 `python3 finalize.py placement.kicad_pcb` 添加地和电源覆铜，然后 `kicad-cli pcb drc --format json --refill-zones --save-board --exit-code-violations --output native-drc.json placement.kicad_pcb`。最后 `python3 native_checks.py placement.kicad_pcb --result native-audit.json`。未连接或还有错误时返回非零属正常，不可忽略。网表回读脚本按相对路径读取上级 `design.json`。
4. 已安装嘉立创 EDA 专业版的 Mac 可以直接看上级原理图；要按原生格式检查此处 PCB，下载 [KiCad for macOS](https://www.kicad.org/download/macos/)。本次用 KiCad 10.0.8 在临时只读镜像里执行，不要求把它装进系统。
