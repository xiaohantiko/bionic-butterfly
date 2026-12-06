# A06-R2 六层台架板的制板文件

赵栩晗 · 2026-12-06

[下载裸 PCB 制造包](Butterfly-MB05-A06-R2-Bare-PCB-CAM.zip) · [下载可编辑 KiCad 工程](Butterfly-MB05-PCB-Bench-A06-R2-KiCad.zip) · [查看本版放行结论](README.md)

裸板制造包由 KiCad 10.0.8 直接从修订源板生成。ZIP 含 6 张铜层、2 张阻焊、2 张丝印、1 张外形、2 份 Excellon 钻孔和 1 份 Gerber 工单。底层丝印为空白。本包用于制板，钢网和贴装另行准备。

| 打样参数 | 数值或选择 |
|---|---|
| 结构 | 六层 FR-4、成品厚 1.2 mm、机械贯穿孔、无盲埋孔或阻抗控制要求 |
| 外形 | 铣刀依 Edge.Cuts 矩形中心线成板，70.00 × 56.00 mm。线宽 0.05 mm；某些软件显示线条外包络 70.05 × 56.05 mm。 |
| 铜重 | 工单标称外层 1 oz、内层 1 oz。嘉立创可选通用叠构 JLC061211-7628，成品 1.20 mm ±10%。其叠层表采用外铜 0.035 mm、内铜 0.030 mm 的工艺值。 |
| 板面 | 绿油、白色标记、双面过孔盖油、沉金 ENIG；连接器金属脚槽保留镀铜 |
| 自上至下 | L1 F.Cu、L2 In1.Cu、L3 In2.Cu、L4 In3.Cu、L5 In4.Cu、L6 B.Cu。对应覆铜网依次为 GND、GND、3V3、5V、GND、GND。 |
| 钻孔 | PTH 含 237 个 Ø0.30 mm 过孔及 4 个 Ø0.60 mm 刀具铣出的连接器金属脚槽。NPTH 为 2 个 Ø0.65 mm 定位孔。钻孔为公制、十进制、绝对坐标。 |

2026-12-06 在嘉立创大陆在线计价页面以 70 × 56 mm、5 片试选，确认 FR-4、六层、1.2 mm、外铜和内铜各 1 oz、JLC061211-7628、1 µin 沉金可同时选中。此通用叠构标注“免费”，仅适用于选择叠构本身，沉金另收费。此次只核对配置，最终价格、交期及文件审核由工厂受理订单后确定。[嘉立创在线计价](https://pcb.jlc.com/newOrder/) · [官方叠构查询](https://tools.jlc.com/jlcTools/index.html#/impedanceCalculatenew) · [JLC061211-7628 官网叠构截图](jlc061211-7628.png) · [六层板沉金说明](https://www.jlc.com/portal/q7i58671.html)

将 ZIP 整包导入板厂 CAM 预览后，核对层序、板边和 J11 的六个机械特征。四个金属脚槽的成品外形分别为 0.60 × 1.70 mm（2 个）、0.60 × 1.40 mm（2 个），两枚独立定位孔不镀铜。实际供应商的工程复核、能力匹配和最终 CAM 确认由下单方与工厂完成。底层无装配件。[源板钻孔报告](drill-report.txt) · [嘉立创刚性 PCB 生产能力](https://jlcpcb.com/capabilities/Capabilities)

## 修订的焊盘与走线

- 196 个原 Ø0.25 mm 钻孔改为 Ø0.30 mm，保留 Ø0.55 mm 铜盘，名义单边环宽 0.125 mm。其余一个 Ø0.55/0.30 mm 和 40 个 Ø0.65/0.30 mm 过孔沿用原规格。全板共有 237 个贯穿过孔。
- U7、U15、U16、U19 的 TI DCU 各 8 个焊盘采用 0.85 × 0.30 mm、排中心距 3.10 mm、0.05 mm 圆角，脚间铜距 0.20 mm。[TI DCU 封装图，第 2 页](https://www.ti.com/lit/ml/mpds050e/mpds050e.pdf)
- U10 的 8 个焊盘采用 ADI TS8 推荐图 05-08-1637 Rev A，1.22 × 0.40 mm、排中心距 2.62 mm、内边缘相隔 1.40 mm。VIO_PWM 在 U10.6 的 5 段顶层走线有 4 个折点向外移动 0.22 mm，保留原网络与连接关系。[LT3008 数据表，第 18 页](https://www.analog.com/media/en/technical-documentation/data-sheets/3008fc.pdf)
- U2 的 14 个焊盘采用相同的 0.625 × 0.34 mm 标称铜尺寸，脚间铜距 0.16 mm。相对原 0.35 mm 宽铜，每边收窄 0.005 mm。按器件厂商给出的名义引脚宽度加 0.10 mm 的方法，理论焊盘宽约 0.35 mm；这里收窄 0.01 mm 以给制板规则留余量。源工程在每边将锡膏开口再内缩 0.020 mm；应由贴装厂结合钢网厚度、锡膏及首件回流确认。ST 的建议开口面积为铜焊盘的 70–90%。[ST LSM6DSO 封装图](https://www.st.com/resource/en/datasheet/lsm6dso.pdf) · [ST TN0018，第 3.3、3.7 节](https://www.st.com/resource/en/technical_note/tn0018-handling-mounting-and-soldering-guidelines-for-mems-devices-stmicroelectronics.pdf)
- J11 上 A1/B12 与 A12/B1 四个标号对应两块地焊盘，长度从 1.15 mm 调至 1.12 mm。孔到铜最小间距调至 0.20 mm，阻焊开口至相邻铜的规则加严至 0.09 mm，全板重铺。过孔模板同步设为 Ø0.30 mm，以便再次编辑时沿用。

## 惯性传感器的试制限制

U2 封装中心下方仍有三段顶层地线。ST 建议在传感器底部顶层设置禁布区，以减少回流应力引起的零偏变化。本版适用于裸板和基础接口的台架试制。若样机依赖惯性数据进行姿态控制，应在飞行版上把这三段线移出封装、设置顶层禁布区，并在焊接和装配后实测静态零偏及扑翼时的振动误差。[ST TN0018，第 3.2、3.9、3.11 节](https://www.st.com/resource/en/technical_note/tn0018-handling-mounting-and-soldering-guidelines-for-mems-devices-stmicroelectronics.pdf)

## 贴片和首次上电

贴片订单需要先把 [BOM](../a06-r1/bom.csv) 中的 R13（100 Ω、0603）落实到有脉冲额定值的具体料号，按实际负载电容复核放电能量。用最终贴片坐标、器件方向和钢网资料与贴装厂核对首件，并确认电池线束端序。收到裸板后先核对板厂电测；焊好后按[分步上电流程](../power-review.md)验证充电、主控电源和双舵机带载行为。

## 重跑并核对输出

从仓库根目录执行 `python3 hardware/mb05/a06-r2/build_kicad.py --output /path/to/new-output`。程序使用 KiCad CLI，可以通过 `--kicad-cli` 指定实际路径，使用临时目录处理 R1 源板；新目录保存修订工程、DRC 报告、钻表和裸板 CAM。重建实测中，KiCad 工程包的全部 46 个文件逐字节一致；14 个 CAM 文件在忽略导出时间后逐字节一致。KiCad 启用原理图一致性、报告严重性“全部”、重铺并保存所有铜区。本次得到 0 处违规、0 项未接、0 处图板差异。[原生 KiCad DRC](kicad-drc.json)

成品资料校验值：

| 工件 | SHA-256 |
|---|---|
| 裸板制造 ZIP | `c538b459d3fa73b9f42544c76fe614d603c2b4d73bbc15bbcc62a62984e1b9c4` |
| 完整 KiCad ZIP | `1de23094ed416a6b9b59a67523d09343151193776a4db7c08334203ca87b945f` |
| ZIP 内 Butterfly-MB05.kicad_pcb | `707fa0be8cf0299ff4b33e00a5759e5d7a76ea44f82c6338c2c00e0df250adb1` |
