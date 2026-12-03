# 蝴蝶 V1 电路引脚核对与落图输入

2026-09-08。独立核对官方数据手册与 Nordic 官方 QFAx 参考设计包。此文件用于初版原理图，未代表 ERC、PCB 布线、RF 调谐、量产或飞行验证。元件位号是本核对文档的建议位号，主设计可以另行编号。

## 立即影响原理图的结论

- TPS70933DBVR 的 EN 最大允许 6.5 V，禁止接 2S 满电 8.4 V；按厂商允许的 EN 悬空即启用接法。逻辑供电与舵机供电分支分开。
- TPS22810 必须锁定 DRVR（WSON6）才能引用 3 A 器件额定；SOT23 的 DBV 版本是 2 A，且引脚顺序不同。3 A 不是本薄板密闭壳中已经验证的连续电流。
- MCU 采用内部 LDO 模式，DCC 保持未连接，固件必须保持 DCDCEN=0；DEC4 不可以短接 DCC，也不可以当 3.3 V 输出给其他器件。
- 执行器电压未确认，JP1/JP2 均默认断开。JP1 只允许已确认支持 8.4 V 的执行器；JP2 对应匹配的外部稳压电源；不得同时闭合，外部电源负极与电池负极共地。
- 3.3 V PWM 是否被执行器识别、断电后信号回灌行为、PWM帧率和脉宽范围仍需真实型号资料及台架确认。串阻与下拉不是隔离器。

## IC pin-net 映射

### U1 — nRF52832-QFAA-R7

QFN48 6x6mm exposed GND pad。Internal LDO mode only; DCDCEN=0. EP may be numbered 49 by chosen EDA footprint; map explicitly. Null nets are intentional no-connect, except P0.00/P0.01 can become optional LFXO on a later variant.

| 物理脚 | 引脚名称 | 本版网络 |
|---|---|---|
| 1 | DEC1 | DEC1 |
| 2 | P0.00/XL1 | NC（明确不连接） |
| 3 | P0.01/XL2 | NC（明确不连接） |
| 4 | P0.02/AIN0 | VBAT_SENSE |
| 5 | P0.03/AIN1 | VMID_SENSE |
| 6 | P0.04/AIN2 | ISERVO_SENSE |
| 7 | P0.05/AIN3 | NC（明确不连接） |
| 8 | P0.06 | NC（明确不连接） |
| 9 | P0.07 | NC（明确不连接） |
| 10 | P0.08 | NC（明确不连接） |
| 11 | P0.09/NFC1 | NC（明确不连接） |
| 12 | P0.10/NFC2 | NC（明确不连接） |
| 13 | VDD | 3V3 |
| 14 | P0.11 | PWM_L_MCU |
| 15 | P0.12 | PWM_R_MCU |
| 16 | P0.13 | SERVO_EN_MCU |
| 17 | P0.14 | IMU_INT |
| 18 | P0.15 | IMU_CS |
| 19 | P0.16 | SPI_SCK |
| 20 | P0.17 | SPI_MOSI |
| 21 | P0.18 | SPI_MISO |
| 22 | P0.19 | UART_TX |
| 23 | P0.20 | UART_RX |
| 24 | P0.21/nRESET | nRESET |
| 25 | SWDCLK | SWDCLK |
| 26 | SWDIO | SWDIO |
| 27 | P0.22 | NC（明确不连接） |
| 28 | P0.23 | NC（明确不连接） |
| 29 | P0.24 | NC（明确不连接） |
| 30 | ANT | RF_SOC |
| 31 | VSS | GND |
| 32 | DEC2 | DEC2_DNP |
| 33 | DEC3 | DEC3 |
| 34 | XC1 | HFXO_1 |
| 35 | XC2 | HFXO_2 |
| 36 | VDD | 3V3 |
| 37 | P0.25 | NC（明确不连接） |
| 38 | P0.26 | NC（明确不连接） |
| 39 | P0.27 | NC（明确不连接） |
| 40 | P0.28/AIN4 | NC（明确不连接） |
| 41 | P0.29/AIN5 | NC（明确不连接） |
| 42 | P0.30/AIN6 | NC（明确不连接） |
| 43 | P0.31/AIN7 | NC（明确不连接） |
| 44 | NC | NC（明确不连接） |
| 45 | VSS | GND |
| 46 | DEC4 | DEC4 |
| 47 | DCC | NC（明确不连接） |
| 48 | VDD | 3V3 |
| EP | VSS | GND |

来源：[官方数据手册](https://docs.nordicsemi.com/r/bundle/ps_nrf52832/page/pin.html)。

### U2 — LSM6DSOTR

LGA14 2.5x3.0mm。Mode 1, 4-wire SPI. Unconnected pins remain physically soldered to their pads.

| 物理脚 | 引脚名称 | 本版网络 |
|---|---|---|
| 1 | SDO/SA0 | SPI_MISO |
| 2 | SDx | GND |
| 3 | SCx | GND |
| 4 | INT1 | IMU_INT |
| 5 | VDDIO | 3V3 |
| 6 | GND | GND |
| 7 | GND | GND |
| 8 | VDD | 3V3 |
| 9 | INT2 | NC（明确不连接） |
| 10 | OCS_Aux | NC（明确不连接） |
| 11 | SDO_Aux | NC（明确不连接） |
| 12 | CS | IMU_CS |
| 13 | SCL/SPC | SPI_SCK |
| 14 | SDA/SDI | SPI_MOSI |

来源：[官方数据手册](https://www.st.com/resource/en/datasheet/lsm6dso.pdf)。

### U3 — TPS70933DBVR

SOT23-5 DBV。EN floating is manufacturer-supported always-on configuration. EN must never connect to 8.4V BAT_RAW; its maximum is 6.5V. Do not substitute TPS709A or TPS709B pinouts.

| 物理脚 | 引脚名称 | 本版网络 |
|---|---|---|
| 1 | IN | BAT_RAW |
| 2 | GND | GND |
| 3 | EN | NC（明确不连接） |
| 4 | NC | NC（明确不连接） |
| 5 | OUT | 3V3 |

来源：[官方数据手册](https://www.ti.com/lit/ds/symlink/tps709.pdf)。

### U4 — TPS22810DRVR

WSON6 DRV 2x2mm + thermal pad。DRV has 3A device rating. DBV SOT23 has 2A rating and different pin numbering. EP may be pad 7 in EDA. Not a current limiter or complete battery protector.

| 物理脚 | 引脚名称 | 本版网络 |
|---|---|---|
| 1 | VOUT | SERVO_SW |
| 2 | QOD | QOD |
| 3 | CT | SW_CT |
| 4 | GND | GND |
| 5 | EN/UVLO | SERVO_EN |
| 6 | VIN | SERVO_IN |
| EP | THERMAL | GND |

来源：[官方数据手册](https://www.ti.com/lit/ds/symlink/tps22810.pdf)。

### U5 — INA180A2IDBVR

SOT23-5 DBV pinout A。Gain=50, Rshunt=10mΩ => 0.5V/A nominal. This is INA180A2, not INA180B2 (different pinout).

| 物理脚 | 引脚名称 | 本版网络 |
|---|---|---|
| 1 | OUT | CURRENT_OUT |
| 2 | GND | GND |
| 3 | IN+ | SERVO_SW |
| 4 | IN- | SERVO_V |
| 5 | VS | 3V3 |

来源：[官方数据手册](https://www.ti.com/lit/ds/symlink/ina180.pdf)。

## 被动器件与连接建议

| 位号 | 类型 / 数值 | 封装 | 两端网络 | 默认装配 | 说明 |
|---|---|---|---|---|---|
| C1 | 100nF X7R 10V | 0402 | DEC1 ↔ GND | 装 |  |
| C2 | DNP | 0402 | DEC2_DNP ↔ GND | 不装/断开 | Optional footprint only; official QFAA internal-LDO reference leaves this capacitor unmounted. |
| C3 | 100pF C0G 50V | 0402 | DEC3 ↔ GND | 装 |  |
| C4 | 1uF X7R 10V | 0603 | DEC4 ↔ GND | 装 |  |
| C5 | 100nF X7R 10V | 0402 | 3V3 ↔ GND | 装 | Place at U1 pin13. |
| C6 | 100nF X7R 10V | 0402 | 3V3 ↔ GND | 装 | Place at U1 pin36. |
| C7 | 4.7uF X5R 10V | 0603 | 3V3 ↔ GND | 装 | Place at U1 pin48. |
| C8 | 12pF C0G 50V | 0402 | HFXO_1 ↔ GND | 装 | Initial value for crystal CL8pF; verify stray capacitance and crystal selected. |
| C9 | 12pF C0G 50V | 0402 | HFXO_2 ↔ GND | 装 |  |
| C10 | 0.8pF C0G 50V | 0402 | RF_SOC ↔ GND | 装 | Ground directly via U1 VSS31 path per Nordic RF layout, not an arbitrary distant ground via. |
| L1 | 3.9nH RF ±5% | 0402 | RF_SOC ↔ RF_50OHM | 装 | Use high-Q RF inductor, Nordic reference placement and tuned final PCB stackup. |
| C11 | 1uF X7R 25V | 0603 | BAT_RAW ↔ GND | 装 | At U3 IN; verify effective capacitance and BAT transients. |
| C12 | 4.7uF X7R 10V | 0805 | 3V3 ↔ GND | 装 | At U3 OUT; selected part must retain >=2.2uF at 3.3V DC bias including tolerance; size can shrink only after capacitor characterization. |
| C13 | 100nF X7R 10V | 0402 | 3V3 ↔ GND | 装 | At U2 pin5. |
| C14 | 100nF X7R 10V | 0402 | 3V3 ↔ GND | 装 | At U2 pin8. |
| R1 | 47k 1% | 0402 | IMU_CS ↔ 3V3 | 装 |  |
| R2 | 10k 1% | 0402 | nRESET ↔ 3V3 | 装 |  |
| R3 | 1k 1% | 0402 | SERVO_EN_MCU ↔ SERVO_EN | 装 |  |
| R4 | 100k 1% | 0402 | SERVO_EN ↔ GND | 装 |  |
| C15 | 10nF X7R 25V | 0402 | SW_CT ↔ GND | 装 | Initial slew capacitor, bench-tune for chosen actuator; not validated inrush design. |
| C16 | 10uF X7R 16V | 0805 | SERVO_IN ↔ GND | 装 | Input bypass at U4; account for DC bias. |
| C17 | 22uF X5R 16V | 0805 | SERVO_V ↔ GND | 装 | Initial actuator bulk capacitance; measured peak currents determine final value. |
| R5 | 100R 1% | 0603 | SERVO_SW ↔ QOD | 装 | Connect external QOD resistor; quantify output discharge and pulse energy. |
| R6 | 10mΩ 1% >=0.25W | 0805 | SERVO_SW ↔ SERVO_V | 装 | Kelvin route INA180 input from pad interiors. 3A gives90mW, actual pulse/thermal rating must be verified. |
| C18 | 100nF X7R 10V | 0402 | 3V3 ↔ GND | 装 | At U5 pin5. |
| R7 | 1k 1% | 0402 | CURRENT_OUT ↔ ISERVO_SENSE | 装 |  |
| C19 | 10nF X7R 10V | 0402 | ISERVO_SENSE ↔ GND | 装 |  |
| R8 | 1M 0.1% | 0402 | BAT_RAW ↔ VBAT_SENSE | 装 |  |
| R9 | 330k 0.1% | 0402 | VBAT_SENSE ↔ GND | 装 |  |
| C20 | 10nF X7R 10V | 0402 | VBAT_SENSE ↔ GND | 装 |  |
| R10 | 680k 0.1% | 0402 | BAT_MID ↔ VMID_SENSE | 装 |  |
| R11 | 330k 0.1% | 0402 | VMID_SENSE ↔ GND | 装 |  |
| C21 | 10nF X7R 10V | 0402 | VMID_SENSE ↔ GND | 装 |  |
| R12 | 1k 1% | 0402 | PWM_L_MCU ↔ PWM_L | 装 |  |
| R13 | 1k 1% | 0402 | PWM_R_MCU ↔ PWM_R | 装 |  |
| R14 | 100k 1% | 0402 | PWM_L ↔ GND | 装 |  |
| R15 | 100k 1% | 0402 | PWM_R ↔ GND | 装 |  |
| JP1 | OPEN | solder bridge 2 pads | BAT_RAW ↔ SERVO_IN | 不装/断开 | Close only if both chosen actuators are explicitly 2S/8.4V compatible. Mutually exclusive with JP2. |
| JP2 | OPEN | solder bridge 2 pads | SERVO_EXT ↔ SERVO_IN | 不装/断开 | Close only for matched external regulated actuator rail; JP1 must remain open. Ground is common. Never bridge both. |

Y1：32 MHz、CL=8 pF、全误差预算 ≤40 ppm、2016 晶体；示意按 1/3 振子、2/4 外壳接地。尚未锁定实际晶体料号，必须用所购料号图纸核对引脚、ESR、激励与焊盘；不能将任意“32M晶振”直接替换。两只 12 pF 是 Nordic 参考起始值，需计入 PCB 寄生。可选 32.768 kHz 此版省略，RC 校准纳入固件。

射频初值由 Nordic 官方参考提供：ANT 侧并联 0.8 pF，再串联 3.9 nH 到 50 Ω 天线参考面。0.8 pF 的地回路必须沿厂商参考的 VSS31 短路径布置。天线参考面不是已经实现的天线；PCB 天线/线天线、净空和带壳调谐需要另行完成。官方原理图和 PCB 文件已保存在 `references/nrf_ref/`，完整来源见下。

## 接口

| 位号 | 用途 | 顺序 |
|---|---|---|
| J1 | battery pads | 1=BAT_RAW, 2=BAT_MID, 3=GND |
| J2 | left servo pads | 1=GND, 2=SERVO_V, 3=PWM_L |
| J3 | right servo pads | 1=GND, 2=SERVO_V, 3=PWM_R |
| J4 | external matched servo supply pads | 1=SERVO_EXT, 2=GND |
| J5 | SWD pads | 1=3V3, 2=GND, 3=SWDIO, 4=SWDCLK, 5=nRESET |
| J6 | UART pads | 1=UART_TX, 2=UART_RX, 3=GND |
| ANT1 | 50ohm antenna feed design port, not a finished antenna | 1=RF_50OHM, 2=GND |

## 供电、信号与验证边界

满电时总压分压约 2.0842 V，中点分压约 1.3723 V。两节电压应由标定后的 MID 与 BAT-MID 分别判断，不能把总压阈值当成单节保护。SAADC 初版使用 40 µs 采集，开机延迟至少 25 ms 后开始分压采样，并在实际板上核对高阻源误差。MCU 无电而 BAT/MID 已接时会存在分压向芯片保护结构注入的路径；高阻值限制电流，但这不是失电隔离验证。插接时先地后信号，检查供电异常情况。

10 mΩ × 50 得到 0.5 V/A 标称传递系数；3 A 对应 1.5 V。分流电阻两端独立 Kelvin 取样；禁止电机回流经过测量地或 IMU 地的细线。INA180 是测量放大器，TPS22810 是开关，均不能充当完整的电池过流、短路、单节过放保护。台架应使用限流源并记录启动、换向和短时受阻峰值，电池的额定倍率、保护和线束容量随后锁定。

TPS22810 CT=10 nF 为起始值。厂商典型台架中，VIN=5 V 时约 864 µs、9 V 时约 1540 µs（10–90%），并不代表真实舵机带载启动结果。输出大电容与慢启动可能影响舵机内部复位；必须实测后调整。QOD 会放电，但电机机械惯性不会因此立刻为零。

默认关断依赖 U4 EN 外部 100 kΩ 下拉及 MCU 复位态。固件先将 PWM 拉低、再允许电源，关闭时先禁止PWM、切断电源并锁存未解锁。串阻/下拉不能证明执行器断电时没有信号回灌；若选定执行器实测存在回灌，需要追加合适的缓冲或隔离电路并重做质量预算。无线停止命令仍需要链路和 MCU 正常；独立看门狗与超时策略必须实际实现。

LDO 满电时若逻辑耗电 15 mA，耗散约 76.5 mW；实际软件、无线发射与温度下测量后复核。C12 的容量必须以 3.3 V 直流偏压后的有效容量满足最低 2.2 µF，不能只读外壳标称。所有电容的耐压也要覆盖瞬态。

22×14×0.4 mm、四层与 ≤1.4 g 为原占位指标，此核对不证明所有器件、天线、焊盘与大电流走线能在该尺寸完成，也不证明 PCB 加壳可飞。若微型天线/供电布局拥挤，应先增大台架板完成验证，再收缩到机载版本。

## 核对证据

- [nrf_pins](https://docs.nordicsemi.com/r/bundle/ps_nrf52832/page/pin.html)
- [nrf_ref](https://docs.nordicsemi.com/r/bundle/ps_nrf52832/page/ref_circuitry.html)
- [nrf_layout](https://www.nordicsemi.com/products/nrf52832/download)
- [nrf_layout_zip](https://nsscprodmedia.blob.core.windows.net/prod/software-and-other-downloads/reference-layouts/nrf52832qfaxreflayoutv11.zip)
- [imu](https://www.st.com/resource/en/datasheet/lsm6dso.pdf)
- [ldo](https://www.ti.com/lit/ds/symlink/tps709.pdf)
- [switch](https://www.ti.com/lit/ds/symlink/tps22810.pdf)
- [sense](https://www.ti.com/lit/ds/symlink/ina180.pdf)

已下载本地官方资料：TPS709、INA180、LSM6DSO 数据手册；Nordic 官方 QFAx layout v1.1 ZIP及解压文件。TPS22810网络读取成功用于引脚和功能核对，单独PDF下载曾超时；网页来源可复查。所有结论以本文明确锁定的封装为准。

结构化版本：`pin-net-review.json`。仍缺真实执行器型号、最终晶体与天线料号、各被动件采购料号；文件不属于可直接下单的完整生产BOM。
