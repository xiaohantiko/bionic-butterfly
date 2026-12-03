# 蝴蝶 V3 主板功能审查：MCU、启动与传感接口

署名：赵栩晗  
日期：2026-09-08  
对象：V3-MB-0.1；只读审查电路，本报告不修改连接。

## 结论

**当前主控引脚与外设分配没有发现确定的硬接线冲突，但尚不能把这份工程交给板厂并期望装配后即可运行。** 已核对的电气拓扑可以继续完成；制造封装、晶体选型和 STM32 固件仍是实际运行的前置缺口。资料核对、数值计算和原理图归档回读均不等同于实板功能验收。

本次检查了 `design.json`、`mcu-pins.json`、`tools/build_design.py`、`tools/build_eda.py`、原生归档及现有验证记录，并搜索整个 `output/butterfly-v3-flight` 的固件和构建文件。审查起点 `design.json` SHA-256 为 `d3ed541681280f59ee0f87f20330ddd5f5b4e6788dd24bd0fe49c01d5b65fe57`；`mcu-pins.json` 为 `c47c5c138b9a7b004a7f254b262c2a72f8fff06837b7e27066a27f3ad675566c`。之后新增的时钟数值检查不代表运行过固件。

## 必须解决的运行缺口

| 编号 | 发现及具体后果 | 关闭条件 |
|---|---|---|
| MCU-01 | **无 STM32 可执行固件。** 未找到本板启动文件、链接脚本、构建工程、ELF/HEX/BIN 或已适配的飞控目标。现有 `bench/firmware/main.py` 明确为 Pico 2 / MicroPython，使用 GP2/GP4/GP5，不能直接下载到 F411 主板；其配置也保持 `confirmed=false`。制造后不会自动解码 CRSF、读取 IMU 或输出飞控轨迹。 | 建立匹配本板的构建工程，先交付禁能状态下的启动与外设诊断程序，再完成控制固件；保存构建日志、二进制哈希及实板记录。 |
| MCU-02 | **没有实际焊盘映射。** 所有器件的 `Convert to PCB=no`，归档无 FOOTPRINT/PCB；U1 的 `EP` 只是符号脚号，尚未绑定实际中心焊盘。直接解除禁转标记并随意选库，可能造成电源脚、EP、IMU 或晶体映射错误。 | 按精确料号绑定厂家机械尺寸和引脚方向，逐脚核对，包括 U1 1–48 与中心焊盘、U2 底视图方向及 Y1；获得原生逐针网表、ERC/DRC 与装配图。 |
| MCU-03 | **HSE 起振尚不可判定。** Y1 只有“8 MHz、CL=8 pF、2016 四焊盘候选”，没有型号、ESR、C0、最大驱动功率或实际脚图。C14/C15=12 pF 仅由假定 2 pF 杂散推得。晶体脚序或负载不匹配可使 HSE 不起振，程序若无限等待 HSERDY 就无法进入应用。 | 冻结晶体型号；检查负载、驱动功率与起振条件，必要时调整电容和晶体尺寸；固件超时保持禁能并报告故障。验证冷启动、反复上电及工作温度/电压边界。 |
| MCU-04 | **时钟和故障处理尚无实现证据。** 原文只有分频建议。若升频前不设置 Flash 等待周期，可能取指失败；若 ADC 使用默认 `/2`，84 MHz PCLK2 会产生 42 MHz ADC 时钟，超过 36 MHz 上限。 | 本轮已明确 ADC 必须显式至少 `/4`，初版 `/4=21 MHz`；实现并读回时钟、Flash、ADC 寄存器。新增 `clock-plan.json` 或算术检查仅为设计约束，仍需固件及测量。 |
| MCU-05 | **外部下拉不等于程序失控时自动停机。** R12/R17 能在 GPIO 高阻或复位时拉低 EN；若程序卡死而 PB12/PB13 持续输出高电平，47 kΩ 下拉不会战胜 GPIO。TIM4 也不能被当成带 TIM1 式 BKIN 的功率保护器。 | 实现 IWDG、时钟故障/CSS 与故障处理中的禁能动作，核验复位时延、掉电、下载和程序停滞；需要的硬件电流切断由动力保护设计另行落实。 |

HSE 判断依据为 [ST DS10314 Rev 8 表 37，第 85 页](https://www.st.com/resource/en/datasheet/stm32f411ce.pdf#page=85) 和 [ST AN2867 晶振设计指南](https://www.st.com/resource/en/application_note/an2867-oscillator-design-guide-for-stm8afals-stm32-mcus-and-mpus-stmicroelectronics.pdf)。F411 给出的是 `Gm_crit_max=1 mA/V`，应比较所选晶体回路的 `gmcrit`，不能把这个数误当作直接用于除以 5 的普通放大器跨导。负载计算 `12×12/(12+12)+2=8 pF` 在所列假设下成立，但不是板上寄生参数的测量值。

## 已检查：真实引脚与支持电路

U1 按 **STM32F411CEU6、UFQFPN48、7×7 mm、0.5 mm 间距**核对，未套用 64/100 脚封装。逐脚名称序列已重新与 [DS10314 Figure 10（顶视图），第 35 页](https://www.st.com/resource/en/datasheet/stm32f411rc.pdf#page=35) 对照；`mcu-pins.json` 的 U1/U2 条目与 `design.json` 完全一致。

| 范围 | 本板实际连接核查结果 |
|---|---|
| U1 1、8、9、22–24、35–36、47–48 与 EP | VBAT(1) 接 3V3，未接 2S；VSSA(8) 接 GND；VDDA(9) 经 R2=0 Ω 接 3V3；VCAP_1(22) 仅接 C9 与地；三组 VDD/VSS 分别在 24/23、36/35、48/47；EP 网络为 GND，物理焊盘尚未绑定。 |
| 去耦与复位 | C5/C6/C7 为三组 VDD 的 100 nF；C8=4.7 µF 储能；VDDA 有 C10=100 nF 和 C11=1 µF；VBAT 有 C12=100 nF。NRST(7) 经 R3=10 kΩ 上拉并有 C13=100 nF，对外到 J2.5。数量与网络成立，距离和回流无法在未布线状态下验收。 |
| VCAP | C9=4.7 µF，VCAP1 没有接到 3V3 或外部负载，符合单 VCAP 封装的标称要求；实际电容料号、有效容值和 ESR 仍未定。单 VCAP 要求为 4.7 µF、ESR<1 Ω，见 [DS10314 表 16，第 66 页](https://www.st.com/resource/en/datasheet/stm32f411ce.pdf#page=66)。 |
| 启动 | BOOT0(44) 经 R4=10 kΩ 下拉，维护焊盘 JP1 默认不短接；PB2/BOOT1(20) 经 R24=10 kΩ 下拉。正常启动选择 Flash。PB2 没有被误用为输出许可。 |
| 调试 | PA13(34)→J2.3 SWDIO、PA14(37)→J2.4 SWCLK；J2 另有 3V3 参考、地和 NRST。主固件不能将 PA13/PA14 重新配置为普通 GPIO。SWD 可承担首次下载；本版 PA11/PA12 不接 USB，不能要求插 USB 就能下载。 |
| 时钟与未用脚 | PH0/PH1(5/6) 接 Y1 与两个负载电容。PC13/14/15、PB1、PB10、PB15、PA11/12/15、PB3/4/5 为明确 NC，没有发现这些空脚被误连。 |

中心焊盘的机械尺寸、散热焊接与地连接还要按 [DS10314 §7.3，UFQFPN48 机械图](https://www.st.com/resource/en/datasheet/stm32f411ce.pdf#page=129) 落实。MCU 所需 3V3 来自本板逻辑电源；本审查核对负载端连接，降压/LDO 瞬态和失电回灌由电源审查共同关闭。

## 已检查：串口、IMU 与 PWM 资源

| 功能 | 实际引脚与分频核查 | 硬限制或待实现事项 |
|---|---|---|
| CRSF | PA9(30) AF7 USART1_TX→R6 100 Ω→J4.4→接收机 RX；PA10(31) AF7 USART1_RX←R7 100 Ω←J4.3←接收机 TX。 | 是两线非反相 UART，没有 TX/TX 误接。接收机真实版本的 I/O 电平、绑定和协议配置仍待验收。 |
| 日志 | PA2(12)/PA3(13) AF7 USART2 TX/RX→J3；与 CRSF 独立。 | J3 不供电，使用共同地和 3.3 V 逻辑；不能接 RS-232 电平。日志不可阻塞控制任务。 |
| 主 SPI | PA4(14) 为软件片选，R5=10 kΩ 上拉；PA5/6/7(15/16/17) AF5 分别 SCK/MISO/MOSI。 | 软件 NSS 管理要设 SSM/SSI 等正确状态，避免主模式 MODF；这是待写的固件配置。 |
| IMU | U2.1→MISO，12→CS，13→SCK，14→MOSI；INT1(4)→PA8(29)/EXTI8。VDDIO(5)、VDD(8) 均接 3V3 且各有 100 nF；6/7 接地；SDx/SCx(2/3) 接地；OCS_Aux/SDO_Aux(10/11) 为 NC。 | 符合 LSM6DSO 的连接功能 Mode 1；此名称不要与 SPI 时钟模式混淆。辅助接口不能在软件中意外启用。 |
| 左右 PWM | PB6(42)/PB7(43) AF2→TIM4_CH1/CH2→U7/U8。PB12(25) 是 ACT_PWR_EN，PB13(26) 是 ACT_SIG_EN；PB14(27) 接 5V_PG。 | TIM4 两通道共用 PSC/ARR，能独立设置脉宽，不能获得两路不同的硬件帧率。机械拍翼相位取决于轨迹与执行器，不等同于电气 PWM 边沿相位。 |
| 反馈预留 | PB8(45)/PB9(46) 可选 AF4 I2C1 SCL/SDA，当前仅到 J5。 | J5 没有上拉、电源脚或已选反馈传感器；当前不能把它宣称为可即插即用的 I2C 或裸电机反馈。若启用需补正确上拉及外设供电。 |

U2 接线依据为 [LSM6DSO DS12140 Rev 3 表 1，第 8 页](https://www.st.com/resource/en/datasheet/lsm6dso.pdf#page=8)；3.3 V 供电在额定范围内。SPI 使用 **CPOL=1、CPHA=1、8 位、MSB first**，84 MHz/16=5.25 MHz；/8=10.5 MHz 超过该 IMU 的 10 MHz 上限。读 WHO_AM_I(0x0F)=0x6C、BDU、地址递增、ODR、量程、数据就绪中断和失效处理均未在本板执行。依据：[DS12140 表 5 时序](https://www.st.com/resource/en/datasheet/lsm6dso.pdf#page=12)。

## 已检查：时钟与 ADC 的计算边界

设计为 HSE=8 MHz，PLLM=8、PLLN=336、PLLP=4、PLLQ=7；得到 PLL 输入 1 MHz、VCO 336 MHz、HCLK=84 MHz、PCLK1=42 MHz、PCLK2=84 MHz。电压调节选 Scale 1，升频前配置并读回 Flash 2 WS；2 WS 的使用条件是实际供电维持对应的 2.7–3.6 V 电压范围，不能把“标称 3.3 V”当作掉电期间仍成立。启用 HSE/PLL 要有超时，并确认 HSERDY、PLLRDY 与 SWS；CSS 失败后不得沿用旧分频继续驱动。

| 项目 | 算术核验 |
|---|---|
| USART1 | OVER8=0，BRR=0x00C8：84,000,000/200=420,000 baud，位宽 2.380952 µs。理想分频误差为零，仍有晶体误差。 |
| USART2 日志 | BRR=0x016D：42,000,000/365=115,068.49 baud，相对 115200 误差约 −0.1142%。 |
| TIM4 | APB1 /2 时定时器时钟为 84 MHz；PSC=83→1 MHz，即 1 µs/计数；ARR=19999→50 Hz 仅为接口例子，执行器实际帧率和限位未定。 |
| ADC 时钟 | **显式 ADCPRE=/4→21 MHz，低于 3.3 V 条件下的 36 MHz 上限；禁止默认 /2→42 MHz。** 这是本轮补充明确的要求，无固件实施证据。 |
| 总压采样 | PA0/ADC1_IN0，R8/R9=100 kΩ/33 kΩ，8.4 V→2.08421 V；等效源电阻 24.812 kΩ，C19=10 nF 时常数约 0.248 ms。 |
| 中点采样 | PA1/ADC1_IN1，R10/R11=68 kΩ/33 kΩ，4.2 V→1.37228 V；等效源电阻 22.218 kΩ，C20=10 nF 时常数约 0.222 ms。 |
| 电流采样 | PB0/ADC1_IN8，经 R15=1 kΩ、C25=10 nF 接 INA180A2 输出；10 mΩ×50=0.5 V/A 为理想比例，不是过流保护和实测标定。 |

ADC 的高源阻抗必须匹配采样时间，不能直接套最快采样。可先用 480 cycles 作为低速诊断起点，扫描顺序、采样频率、参考电压与误差须实测。上电外部 RC 充电与 ADC 内部采样保持是两个不同的过程；不能用一个 RC 常数替代完整采样验算。依据：[DS10314 表 65，第 114 页](https://www.st.com/resource/en/datasheet/stm32f411cc.pdf#page=114)，[ST RM0383，Flash/RCC/ADC/USART/TIM 章节](https://www.st.com/resource/en/reference_manual/dm00119316.pdf)。

**电池存在、3V3 失效或跌落时的采样输入仍待关闭。** 分压常接 BAT_RAW/BAT_MID，正常工作时低于 3.3 V 不足以证明整个上电/掉电过程合格。ST 的 FT 数字耐受不能直接套用于模拟模式；也不能假定每个输入都有普通 VDD+0.3 V 钳位，按该假设算出微安电流后就宣告“一定损坏”或“一定安全”。本报告不作这两种结论。须核实际模拟配置与供电时序并测量；需要时采用有明确失电隔离特性的采样方案。另应避免在电池输入高于 VDD 时使用 PA0 的 Standby 状态，见 [ES0287 Rev 6 §2.2.14](https://www.st.com/resource/en/errata_sheet/es0287-stm32f411xcxe-device-errata-stmicroelectronics.pdf#page=11)。

## 已执行检查与没有执行的检查

已执行：独立 U1 1–48 名称序列比对通过；U1/U2 两份定义完全一致；本次重新以只读 `validate_native()` 回读归档，76 个器件、246 脚、17 个 NC、47 个网络通过文件几何/连接一致性检查。归档确实没有制造封装或 PCB。现有原生应用导出只有 0 个器件，因此不能用该 ENET 宣称原生逐针等价性已通过。

未执行：实物上电、SWD 连接/烧写、HSE 起振与驱动功率测量、逻辑分析仪串口/SPI/PWM 测量、IMU 读回、ADC 校准、复位/棕断/失联/卡死测试、制造 ERC/DRC、带翼动态与飞行测试。未生成或伪称 ERC 通过。

最小功能验收应依次留下证据：①动力不接，测所有电源、VCAP、NRST 与两个 EN；②SWD 识别、擦写及独立断电启动；③诊断固件确认 84 MHz 与各外设分频，读取 IMU 并验证 ADC；④无执行器时检查左右 PWM、禁能、看门狗、HSE 故障和 CRSF 失联；⑤才接经规格与台架确认的执行器。缺少其中一项时，不将“原理图看起来成立”升级为“主板能运行”。

资料访问说明：本次从 ST 官方源重新取回 DS10314 Rev 8 的引脚图及电气表、DS12140 Rev 3、AN2867 和 ES0287 Rev 6 的相关内容。ST 英文 RM0383 Rev 4 的全文抓取多次失败，最新版身份由[官方文档目录](https://www.st.com/en/microcontrollers-microprocessors/stm32f411/documentation.html)核对，分频/Flash/TIM 关系另以 [ST 可读 RM0383 旧镜像](https://www.st.com/resource/zh/reference_manual/dm00119316-stm32f411xc-e-advanced-arm-based-32-bit-mcus-stmicroelectronics.pdf)核算；该镜像正文标 Rev 1，不能冒称完成 Rev 4 全文差异审查。固件冻结时仍须对最新手册与相关勘误逐项核对，尤其 RCC 使能后的读回延迟、ADC 噪声和外设错误恢复。
