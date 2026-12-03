---
author: 赵栩晗
date: 2026-09-08
revision: V3-MB-0.2
scope: passive selection transcription and native record validation review
manufacturing_release: false
---

# V3 MB 0.2 无源器件选料与文件证据复核

署名：赵栩晗  
本次只读比较旧 `mainboard/design.json` 与新 `mainboard-v0.2/design.json`，重点核查 L1、C1–C4 的准确型号、封装文本和原生文件校验含义。未修改设计，未采购，未操作 EDA 应用，未进行实物测试。

## 复核结论

**L1、C1–C4 的选料转录通过，未发现型号、标称容量、电压、介质或封装尺寸类别写错。** 原生归档回读检查也通过。通过的范围是选料文字及文件连接一致性；有效容量、动态限流、真实焊盘映射和制造资格仍未关闭，不能据此制造放行。

新 `design.json` 的 `author` 为赵栩晗、`revision` 为 V3-MB-0.2、`manufacturing_ready` 为 false，与审核版定位一致。

## 1. 旧版至新版的实际差异

旧版 76 个元件，新版 80 个元件。本次完整比较得到：

- 新增 8 个位号：C29、C30、R25、R26、R27、R28、TP5、U10。
- 删除 4 个位号：C28、R16、U8、U9。
- 修改 15 个原有元件：C1、C2、C3、C4、C14、C15、C26、C27、L1、R1、R18、R19、U4、U7、Y1。

除选定无源器件外，本轮还替换 U4 逻辑 LDO、U7 电平转换器，新增 U10 信号电源，调整 HSE 晶体和串联调节位置。因此，旧版导入、网表或测试证据不得直接继承到 0.2。这些主动器件及晶振的完整电气资格由相应专项复核负责，本文件不重复给出整板已合格结论。

## 2. L1 与 C1–C4 的转录核对

| 位号 | 旧版 | 0.2 实际记录 | 本次判断 |
|---|---|---|---|
| L1 | 2.2 µH，型号及封装 TBD | Coilcraft XGL4020-222MEC；2.2 µH；XGL4020 land pattern、4×4 mm body | 型号和系列正确；4×4 mm 是标称本体尺寸，不是焊盘外形或最大尺寸 |
| C1 | 10 µF、16 V、X7R、0805 | TDK C3216X7R1E106K160AB；10 µF、25 V、X7R、1206 | 正确；仍接 BAT_RAW—GND |
| C2 | 22 µF、10 V、X7R、0805 | TDK C3216X5R1E226M160AB；22 µF、25 V、X5R、1206 | 正确；介质已随新型号改为 X5R，仍接 5V—GND |
| C3 | 1 µF、10 V、X7R、0603 | TDK C3216X7R1E106K160AB；10 µF、25 V、X7R、1206 | 正确；仍接 U4 输入 5V—GND |
| C4 | 4.7 µF、10 V、X7R、0603 | TDK C3216X7R1E106K160AB；10 µF、25 V、X7R、1206 | 正确；仍接 3V3—GND，U4 OUT/SENSE 连接到该输出网络 |

以上五个元件的两个引脚所接网络没有因型号替换而意外改变。`connections.md`、生成脚本中相应定义和 JSON 内容一致。`footprint_candidate` 仍是候选文本，不能读成真实库封装已经绑定。

原厂数据补充：XGL4020-222MEC 电感容差为 ±20%，DCR 为 19.5 mΩ typ、21.5 mΩ max；25°C 时，电感量下降 10%/20%/30% 对应 2.7/4.4/6.2 A。新版 note 正确保留了 DCR max、25°C 和降感百分比，未把温升参考电流当作板级额定。其本体横向尺寸为 4.0±0.3 mm，高度 2.10 mm max；后续须采用原厂独立给出的 land pattern。[Coilcraft 原厂手册](https://www.coilcraft.com/getmedia/76c9c081-4945-4c85-9129-9356e1ad6734/xgl4020.pdf)

TDK 两款电容的本体均为 3.20±0.20 × 1.60±0.20 × 1.60±0.20 mm，对应 EIA 1206。10 µF 型号的 K 是 **±10%**，22 µF 型号的 M 是 **±20%**；采购及容差计算应明确这一区别，不能统一套用 ±10%。X7R 温度类别为 −55 至 +125°C、±15%；X5R 为 −55 至 +85°C、±15%。这些温度类别不是各直流偏压下有效容量的保证。[10 µF 型号页](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X7R1E106K160AB)、[22 µF 型号页](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X5R1E226M160AB)

同一 10 µF 型号也已正确写入新增的 C29、C30，两者均为 1206，分别接 BAT_RAW—GND 和 VIO_PWM—GND。它们分别是 U10 输入、输出电容，不与执行器动力电源 ACT_V 混同。

## 3. 仍需保留的无源器件资格条件

1. **直流偏压有效容量未闭合。** C1/C29 对应 8.4 V；C2/C3 对应本轮采用的 5.20 V 核验点；C4 对应 3.38 V；C30 对应信号电源上界约 4.61 V。不得因使用 25 V 型号或较大 1206 封装就宣称有效容量充足。应保留曲线或模型版本、温度、测试频率/幅值、初始容差、老化假设及最终有效值。原厂特性图是参考数据，不能直接当作保证下限。[10 µF 特性图](https://product.tdk.com/system/files/dam/doc/product/capacitor/ceramic/mlcc/charasheet/c3216x7r1e106k160ab_200122.pdf)、[22 µF 特性图](https://product.tdk.com/en/system/files?file=dam%2Fdoc%2Fproduct%2Fcapacitor%2Fceramic%2Fmlcc%2Fcharasheet%2Fc3216x5r1e226m160ab.pdf)
2. **LDO 最低容量条件不能误读为已达到。** C4 的 note 写“有效容量 ≥3.3 µF、ESR ≤3 Ω、无 BYP”，与 LT1962 的当前无旁路条件相符；其 pin 3 在 JSON 中明确 NC。若以后增加 BYP 电容，必须重查容量/ESR稳定区域。C30 写“有效容量 ≥2.2 µF、ESR ≤3 Ω”，与 LT3008 要求相符。当前 10 µF 均为标称值，尚没有通过这些条件的有效容量证据。[LT1962 手册第 12–13 页](https://www.analog.com/media/en/technical-documentation/data-sheets/1962fb.pdf)、[LT3008 手册第 13 页](https://www.analog.com/media/en/technical-documentation/data-sheets/3008fc.pdf)
3. **电感动态及热条件未闭合。** 新版 note 正确写明动态限流过冲与高温需要验证。TPS62163 限流表中 2.45 A 的测试条件以及典型传播延迟，不能扩展成全温、全输入下的动态峰值保证。C2 还须与 L1、实际布局及负载共同验证轻载纹波、启动和负载阶跃稳定性。[TPS6216x 手册](https://www.ti.com/lit/ds/symlink/tps62160.pdf)

本次没有新增有效容量读数、器件温升结果或首板功能实测；上述未关闭项应继续阻断制造。

## 4. 新原生校验记录的实际含义

本次实际运行现有只读命令，退出码为 0：

```sh
python3 -B output/butterfly-v3-flight/mainboard-v0.2/tools/build_eda.py \
  --input output/butterfly-v3-flight/mainboard-v0.2/design.json \
  --validate-only output/butterfly-v3-flight/mainboard-v0.2/eda/Butterfly-V3-MB0.2-review-draft.epro2
```

回读结果为 `NATIVE_RECORD_PIN_NET_CHECKS_PASS`：80 个元件、257 个引脚，其中 238 个接网、19 个明确 NC，共 49 个命名网络。ZIP CRC 通过；包含 80 个 SYMBOL、80 个 DEVICE、4 个 SCH_PAGE 和必要容器，共 4360 条记录。存档中的 `networkMembers` 与本次重新解析结果完全一致。

**`networkMembers` 是本项目校验器根据归档线段端点、网络属性和引脚生成的成员表，不是嘉立创客户端导出的原生网表。** 检查涵盖文件结构、引用、引脚及网络几何回读，不检查厂家物料资格、负载稳定性、焊盘物理尺寸、布线或固件功能。生成器与校验器同属本项目，不能排除输入设计与生成归档一致地存在电气设计错误。

记录中的以下字段全部为 false，含义准确：`nativeAppImportVerified`、`exportedNetlistVerified`、`ercRun`、`pcbGenerated`、`footprintsGenerated`、`manufacturingRelease`。本次检查时，新目录没有 0.2 的应用导入证明或 ENET。

所有 80 个器件及其实例仍各自设置 `Add into BOM=no`、`Convert to PCB=no`，只有 `Footprint Candidate`，没有真实 Footprint 绑定。校验器还明确拒绝 PCB/FOOTPRINT 文档。这是草案边界的检查结果，不是可采购 BOM 或制造文件。旧版应用导入记录以及旧版“零元件”的 ENET 均不能为本次变更提供原生逐针验证。

## 5. 证据基线

```text
mainboard-v0.2/design.json SHA256
f6f1329d77025e6703e74284b74eef9dd56d3bd2fb0dd1034146abf25a444af3

mainboard-v0.2/eda/Butterfly-V3-MB0.2-review-draft.epro2 SHA256
ae2e3a9726ec042bcf12918fd38e0d8829409bc7dd55c5fbc7e204e469fca1e0
```

本报告只适用于以上基线。后续修改型号、网络、封装或程序后，应重新核对受影响项目，不应沿用本次通过状态作为新版本证据。
