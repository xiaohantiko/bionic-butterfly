# V3-MB-0.2 电源与 PWM 修订独立复核

作者：赵栩晗  
日期：2026-09-08  
性质：静态文档与网表审查；未上电、未测波形、未做实体验证。

审查对象为本目录上一级 `design.json`，版本 V3-MB-0.2，80 个元件，`manufacturing_ready=false`。最终复核时 SHA-256：`f6f1329d77025e6703e74284b74eef9dd56d3bd2fb0dd1034146abf25a444af3`。本次审查人员仅写审查记录，没有修改设计。

## 结论

U4、U7、U10 共 24 个引脚的编号、名称和网名逐项核对通过；未发现此次替换产生的接反、漏接供电、左右通道串换或错误电源短接。外围连接与本轮方案一致，可以保留为审核草案。此结论只支持静态转写正确，不支持制板放行或整板功能合格。

最终复读确认：U4 的 `footprint_candidate` 已写为“MSOP-8 MS8”，与原厂图纸名称一致；U7 的 DCU 与 U10 的 TS8 候选标识也正确。这些仍是未绑定封装的候选文字，不能视为焊盘已核验。

## 实际逐针核对

以下均为实际 JSON 网名，不是拟议接线。原厂依据：[LT1962 p2、p11](https://www.analog.com/media/en/technical-documentation/data-sheets/1962fb.pdf)、[TXU0102 表6-1](https://www.ti.com/lit/ds/symlink/txu0102.pdf)、[LT3008 p2、p11](https://www.analog.com/media/en/technical-documentation/data-sheets/3008fc.pdf)。

| 器件 | 脚 | 名称 | 实际网名 | 结果 |
|---|---:|---|---|---|
| U4 LT1962EMS8-3.3#PBF | 1 | OUT | 3V3 | 通过 |
| U4 | 2 | SENSE | 3V3 | 通过；Kelvin 布局尚未实现 |
| U4 | 3 | BYP | 未连接 | 通过；不用时必须悬空 |
| U4 | 4 | GND | GND | 通过 |
| U4 | 5 | /SHDN | 5V | 通过；常开 |
| U4 | 6 | NC | 未连接 | 通过 |
| U4 | 7 | NC | 未连接 | 通过 |
| U4 | 8 | IN | 5V | 通过 |
| U7 TXU0102DCUR | 1 | B2Y | PWM_R_BUF | 通过 |
| U7 | 2 | GND | GND | 通过 |
| U7 | 3 | VCCA | 3V3 | 通过 |
| U7 | 4 | A2 | PWM_R_MCU | 通过 |
| U7 | 5 | A1 | PWM_L_MCU | 通过 |
| U7 | 6 | OE | ACT_SIG_EN | 通过；高电平使能 |
| U7 | 7 | VCCB | VIO_PWM | 通过 |
| U7 | 8 | B1Y | PWM_L_BUF | 通过 |
| U10 LT3008ITS8#TRMPBF | 1 | /SHDN | BAT_RAW | 通过；常开 |
| U10 | 2 | GND | GND | 通过 |
| U10 | 3 | GND | GND | 通过 |
| U10 | 4 | GND | GND | 通过 |
| U10 | 5 | IN | BAT_RAW | 通过 |
| U10 | 6 | OUT | VIO_PWM | 通过 |
| U10 | 7 | ADJ | VIO_ADJ | 通过 |
| U10 | 8 | NC | 未连接 | 通过；此器件没有 BYP 脚 |

U10 的完整 mini-reel 料号有 [ADI 官方物料声明](https://www.analog.com/media/en/material-declaration/LT3008ITS8%23TRMPBF.PDF)，不能仅因旧数据手册订货表未逐列此后缀就判为不存在。本次未核库存、价格或交期。

## 外围和连通性

| 项目 | 实际值及连接 | 核对结论 |
|---|---|---|
| U4 输入 C3 | 10µF/25V X7R，TDK C3216X7R1E106K160AB，5V–GND | 与当前方案一致；不是早期建议的4.7µF。有效容量资格未通过 |
| U4 输出 C4 | 同型号10µF，3V3–GND | 无 BYP；至少3.3µF有效容量、ESR≤3Ω的要求已写明 |
| U4 最小负载 R25 | 3.0kΩ/1%，3V3–GND | 正确；计入100mA总预算 |
| U10 分压 | R26=130kΩ/0.1%，VIO_PWM–VIO_ADJ；R27=20kΩ/0.1%，VIO_ADJ–GND | 上下臂正确，名义约4.5V；分压约30µA |
| U10 C29/C30 | 同型号10µF/25V X7R，分别BAT_RAW–GND及VIO_PWM–GND | 正确；C30有效容量≥2.2µF、ESR≤3Ω要求正确 |
| U7 去耦 C26/C27 | 各100nF，分别3V3–GND及VIO_PWM–GND | 两电源均有去耦；近端布局待完成 |
| U7 使能 R17 | 47kΩ，ACT_SIG_EN–GND | 正确；直接由U1.26控制，无旧反相器残留 |
| U7 输入 R22/R23 | 各100kΩ，PWM_L_MCU/PWM_R_MCU–GND | 正确；MCU对应U1.42/U1.43 |
| U7 输出 R18/R19 | 各470Ω/1%，BUF网到接口PWM网 | 正确；确已替换旧100Ω |
| U7 输出 R20/R21 | 各100kΩ，接口PWM网–GND | 正确；下拉在串阻之后 |

以上电容阈值依据 [LT1962 p11–13](https://www.analog.com/media/en/technical-documentation/data-sheets/1962fb.pdf) 和 [LT3008 p13](https://www.analog.com/media/en/technical-documentation/data-sheets/3008fc.pdf)。标称容量与有效容量不是同一结论。

`VIO_PWM` 只连接 U10.6、U7.7、R26.1、C30.1、C27.1 和 TP5.1；没有接入 ACT_IN/ACT_V 或短接 BAT_RAW。两路 PWM 各自到 J7.3/J8.3；旧 U8、U9、Q1、R16、C28 均不在新元件清单，无重复位号。

## 数值与保护边界

1. **U4 反向工况按器件规定得到改善。**OUT>IN 的保护不依赖 /SHDN；这关闭了旧 TLV755 的 OUT≤IN+0.3V 限制缺口，但不代表所有接口都消除了掉电供电路径。其 E 级温度保证范围及100mA总预算已在实际注释中正确限定。[LT1962 p4、p15](https://www.analog.com/media/en/technical-documentation/data-sheets/1962fb.pdf)
2. **R25 预算正确。**按3V3静态3.220–3.380V及初始电阻误差，负载约1.063–1.138mA；若100mA为总预算，其余负载应相应扣除。以100mA总输出、5.20V输入、3.22V输出及3mA地电流估算，U4耗散约0.2136W；这不是板上热测结果。
3. **VIO_PWM 不是精确4.500V。**使用 `VOUT=VADJ×(1+R26/R27)−IADJ×R26`，参考范围0.588–0.612V、初始电阻0.1%、偏置假设±10nA时算得4.4011–4.5993V。偏置表项仅标25°C，电阻TCR尚未绑定；该数值不能写为全温保证，也不能包括动态峰值。[LT3008 p4–6、p12](https://www.analog.com/media/en/technical-documentation/data-sheets/3008fc.pdf)
4. **470Ω 的单脚限制计算成立，但适用范围有限。**按本轮声明的5.0V边界和初始1%误差，`I≤5/(470×0.99)=10.746mA`，低于TXU每脚25mA连续绝对限值。串阻耗散上界约53.7mW，仍须选择并核定具体电阻的额定功率、降额及温漂。这不是外部过压保护，也不是正常输出电平已合格。[TXU0102 §7.1](https://www.ti.com/lit/ds/symlink/txu0102.pdf)
5. **两路同时故障的整路预算仍未关闭。**同样按5.0V，上述两路合计21.49mA，已超过U10的20mA额定输出，尚未计翻译器和分压电流。因此单脚电流受限不能推广为“双路短路时VIO_PWM仍稳压”。在前述有条件4.5993V上界下，仅串阻总电流也已约19.77mA，余量很小。正常高阻输入下没有由此产生的硬冲突；两路故障下的压降、重启和热行为需要单独验收。
6. **U7 隔离功能不能替代整机时序。**任一电源接近0V或断开时的高阻/Ioff条件及OE逻辑方向与方案相符；执行器电源关闭但3V3/VIO_PWM仍在、OE仍高时，PWM依然可能给执行器输入供电。保持“先关OE、后关动力”，上电时先确认动力和信号电源可用，再使能PWM。实际固件/执行器尚未据此验收。[TXU0102 §9.3](https://www.ti.com/lit/ds/symlink/txu0102.pdf)

## 下一道放行条件

本次未发现 U4/U7/U10 的针表转写硬错误。制板前仍需完成实际封装绑定与原生连通/ERC核对、布局与DRC、电容偏压/温度资格、分压电阻TCR及信号电阻功率规格、执行器输入电流和VIH/VIL、470Ω与实际线束/负载下边沿、空载/启动/负载阶跃/快速断电/重启波形，以及相应故障下的温升和恢复测试。电源低压/关断尾段、外部供电接口和动力回灌还需整机验证。

最终设计以实际 `design.json` 及后续经核对的原生工程为准；本记录对应上列哈希。当前仍为未上电审核草案，候选资格与制造放行均未通过。
