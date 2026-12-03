# 蝴蝶 V3 主板：STM32F411CEU6 / LSM6DSO 引脚审查

状态：原理图连接建议，2026-09-08。已对照 ST 官方资料核查封装引脚、复用关系、供电和串口分频；**未做实物上电、飞行验证、EDA ERC 或 PCB DRC**。本文件不构成可直接投板的确认。

## 1. 锁定器件与设计取舍

- MCU：**STM32F411CEU6**，UFQFPN48，7 × 7 mm，0.5 mm 引脚间距。外设分配保留双 UART、SPI IMU、两路硬件 PWM、SWD、三路 ADC 和两路独立执行器使能。
- 初版工作频率选 **84 MHz**；8 MHz HSE → PLLM = 8、PLLN = 336、PLLP = 4、PLLQ = 7。AHB /1、APB1 /2、APB2 /1；USART1 的 84 MHz 外设时钟可整数分频得到 **420000 baud**。
- 双 PWM 采用同一 TIM4 的 CH1/CH2，同频率、各自脉宽。适合左右相同型号伺服驱动；这不是裸电机驱动器，也不包含裸电机位置环。
- PB8/PB9 只预留测试焊盘，未来可配置 I²C1 或 GPIO；不宣称已完成执行器反馈硬件。

选型和封装依据：[ST STM32F411CE 产品页](https://www.st.com/en/microcontrollers-microprocessors/stm32f411ce.html)。引脚、复用和电源依据：[DS10314 Rev 8](https://www.st.com/resource/en/datasheet/stm32f411ce.pdf)，Figure 10、Table 8/9、Figure 17、Table 16 和 §7.3。时钟与 USART 分频依据：[RM0383 Rev 4](https://www.st.com/resource/en/reference_manual/dm00119316-stm32f411xce-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)，RCC、USART 章节。

## 2. MCU 完整逐脚连接

以下编号专指 **UFQFPN48 顶视图**，不可套用 LQFP64、LQFP100 或 WLCSP49 编号。`NC` 表示原理图明确放置不连接标记；固件将非调试的未用 GPIO 配为模拟输入、无上下拉。

| 管脚 | ST 引脚名 | V3 网络 / 连接 | 模式与要求 |
|---:|---|---|---|
| 1 | VBAT | +3V3 | 无独立 RTC 电池；不得接 2S 电池；近脚 100 nF 对地 |
| 2 | PC13 | NC | 不用 |
| 3 | PC14-OSC32_IN | NC | 不装 LSE |
| 4 | PC15-OSC32_OUT | NC | 不装 LSE |
| 5 | PH0-OSC_IN | HSE_IN | 8 MHz 晶体输入 |
| 6 | PH1-OSC_OUT | HSE_OUT | 8 MHz 晶体输出 |
| 7 | NRST | NRST | SWD 复位焊盘；100 nF 对地；10 kΩ 上拉 +3V3 可装 |
| 8 | VSSA/VREF− | GND | 接连续地平面，不与主地电气分离 |
| 9 | VDDA/VREF+ | +3V3_A | 由 +3V3 的 0 Ω 连接点供电；近脚 100 nF + 1 µF 对地 |
| 10 | PA0 | VBAT_TOTAL_ADC | ADC1_IN0；2S 总压经分压和 RC 后输入 |
| 11 | PA1 | CELL1_ADC | ADC1_IN1；电池中点相对 GND，经分压和 RC 后输入 |
| 12 | PA2 | LOG_TX | USART2_TX，AF7；3.3 V 日志接口 |
| 13 | PA3 | LOG_RX | USART2_RX，AF7；3.3 V 日志接口 |
| 14 | PA4 | IMU_CS_N | 普通 GPIO 推挽；10 kΩ 上拉 +3V3；软件片选 |
| 15 | PA5 | IMU_SCK | SPI1_SCK，AF5 |
| 16 | PA6 | IMU_MISO | SPI1_MISO，AF5 |
| 17 | PA7 | IMU_MOSI | SPI1_MOSI，AF5 |
| 18 | PB0 | ACT_CURRENT_ADC | ADC1_IN8；接电流检测放大器受限输出 |
| 19 | PB1 | NC | 不用 |
| 20 | PB2 | BOOT1 | 10 kΩ 下拉 GND；不用作驱动使能 |
| 21 | PB10 | NC | 不用 |
| 22 | VCAP_1 | MCU_VCAP | **4.7 µF** 低 ESR 陶瓷电容对地；独立网络，不接 +3V3，不带外部负载 |
| 23 | VSS | GND | 近 24 脚去耦回路 |
| 24 | VDD | +3V3 | 100 nF 对地 |
| 25 | PB12 | ACT_PWR_EN | GPIO 推挽，高有效；外部 47 kΩ 下拉；执行器电源开关使能 |
| 26 | PB13 | ACT_SIG_EN | GPIO 推挽，高有效；外部 47 kΩ 下拉；独立 PWM 信号缓冲/隔离使能 |
| 27 | PB14 | +5V_PG | GPIO 输入；若 PG 为开漏，10 kΩ 上拉 **+3V3**；不可上拉至 5 V |
| 28 | PB15 | NC | 不用 |
| 29 | PA8 | IMU_INT1 | GPIO 输入 / EXTI8；IMU 数据就绪 |
| 30 | PA9 | CRSF_TX | USART1_TX，AF7；接 EP2 的 RX |
| 31 | PA10 | CRSF_RX | USART1_RX，AF7；接 EP2 的 TX |
| 32 | PA11 | NC | 本版不接 USB |
| 33 | PA12 | NC | 本版不接 USB |
| 34 | PA13 | SWDIO | 保留调试 AF0；不复用给执行器 |
| 35 | VSS | GND | 近 36 脚去耦回路 |
| 36 | VDD | +3V3 | 100 nF 对地 |
| 37 | PA14 | SWCLK | 保留调试 AF0 |
| 38 | PA15 | NC | 无 JTAG 接口 |
| 39 | PB3 | NC | 未引出 SWO |
| 40 | PB4 | NC | 无 JTAG 接口 |
| 41 | PB5 | NC | 不用 |
| 42 | PB6 | PWM_L_RAW | TIM4_CH1，AF2；输出到受 ACT_SIG_EN 控制的缓冲级输入端 |
| 43 | PB7 | PWM_R_RAW | TIM4_CH2，AF2；输出到受 ACT_SIG_EN 控制的缓冲级输入端 |
| 44 | BOOT0 | BOOT0 | 10 kΩ 下拉 GND；测试焊盘可临时拉高至 +3V3 |
| 45 | PB8 | TP_FB_SCL | 仅测试焊盘；未来 I²C1_SCL AF4 / GPIO，当前无外部上拉 |
| 46 | PB9 | TP_FB_SDA | 仅测试焊盘；未来 I²C1_SDA AF4 / GPIO，当前无外部上拉 |
| 47 | VSS | GND | 近 48 脚去耦回路 |
| 48 | VDD | +3V3 | 100 nF 对地 |
| EP | exposed pad | GND | 焊接至地焊盘；封装库若编号 49，则符号也显式增加 49/EP 并接 GND |

EP 的电气连接依据是 [DS10314 §7.3，Figure 49 注 3](https://www.st.com.cn/resource/en/datasheet/stm32f411ce.pdf#page=129)，中心焊盘应焊接并连接 PCB 地。EP 不属于外围 1–48 编号，不能因符号只显示 48 脚就遗漏。

## 3. 供电、复位与时钟具体连接

### MCU 电源

1. VDD 24、36、48 分别放 100 nF，并在 MCU 局部 +3V3 电源入口加一只 4.7 µF。每个去耦电容都需要短、低电感地回路。
2. VDDA 通过 0 Ω 接 +3V3，近脚加 100 nF + 1 µF；初版不加入未经阻抗分析的串联磁珠。VSSA 与数字地共享连续平面，按走线控制功率回流远离 ADC/IMU。
3. VBAT 接 +3V3，不能把芯片 `VBAT` 引脚名与飞行电池网络混同；后者应命名 `VBAT_2S`。
4. **UFQFPN48 只有 VCAP_1，必须用 4.7 µF、ESR < 1 Ω**；2 × 2.2 µF 是两个 VCAP 脚封装的方案。用有直流偏压数据的电容，布在 22 脚附近，不能把此网当作 1.2 V 外部电源。
5. 所有 MCU、IMU、SWD 和 UART 数字网络采用 3.3 V 逻辑。电源地与 2S 电池负极共地。

依据：[DS10314 Figure 17 / Table 16](https://www.st.com/resource/en/datasheet/stm32f411ce.pdf#page=60)。

### 复位与下载

- SWD 测试口最少五个焊盘：`+3V3_REF, GND, SWDIO, SWCLK, NRST`。`+3V3_REF` 是调试器目标电压参考，默认不作为反向供电入口。
- NRST：100 nF 对地，10 kΩ 外部上拉作为板级选择；测试复位只短接至 GND，不强推高电平。
- BOOT0：10 kΩ 下拉。BOOT1/PB2：10 kΩ 下拉，供 BOOT0 拉高时进入系统存储器选择所需。
- 启动程序最先把两个 EN 的输出数据预置为 0，再切换成输出模式。SWD 下载、复位、失链和时钟故障时必须保持执行器禁止状态。

### HSE 初版方案

晶体跨 PH0/PH1，目标 **8 MHz**。两个负载电容各自接地，晶体与电容紧贴 MCU；电机/舵机电源和 PWM 不从晶体下方穿越。

晶体 MPN 尚待 BOM 锁定，不应把负载电容值冒充已验证。设计起点可采用 CL = 8 pF 的晶体，若估计总杂散 Cstray = 2 pF，则 C1 = C2 ≈ 2 × (CL − Cstray) = 12 pF；实际要按确定型号的 ESR、负载、驱动功率及板上杂散复核起振余量并上板测量。遵循 [ST AN2867 晶振设计指南](https://www.st.com/resource/en/application_note/an2867-guidelines-for-oscillator-design-on-stm8afals-and-stm32-mcusmpus-stmicroelectronics.pdf)。晶体方案 `HSEBYP = 0`；只有改为有源外部时钟且断开晶体/负载电容时才启用 bypass，外部时钟接 PH0，PH1 留空。

84 MHz 的初版配置：PLL 输入 1 MHz，VCO 336 MHz，SYSCLK/HCLK 84 MHz、PCLK1 42 MHz、PCLK2 84 MHz、TIM4 时钟 84 MHz。可设置电压调节 Scale 1，在升频前配置适用 3.3 V 的 Flash 等待周期；84 MHz 可使用 2 WS，见 [ST AN4616 Table 15](https://www.st.com/resource/en/application_note/an4616-migrating-from-stm32f401-and-stm32f411-lines-to-stm32l4-series-and-stm32l4-series-microcontrollers-stmicroelectronics.pdf#page=39)。PLLQ = 7 产生 48 MHz 域，但本版没有 USB 电路，不能宣称已有 USB 功能。

HSE 故障启用 CSS，时钟故障处理必须关闭信号/电源 EN，不允许回退 HSI 后继续使用原分频飞行；看门狗复位还需通过外部 EN 下拉恢复禁止状态。

## 4. CRSF、日志和 PWM

EP2 必须工作在普通 CRSF 串行模式：非反相、全双工、420000、8N1。主板 `CRSF_RX/PA10` ← 接收机 `TX`；主板 `CRSF_TX/PA9` → 接收机 `RX`。引出接收机独立供电和 GND；EP2 的供电电压按最终实购接收机版本官方要求核对，供电 5 V 不意味着 UART 逻辑是 5 V。不要在接收 UART 上添加 SBUS 反相器或默认下拉。可在两根 UART 线上各预留 33–100 Ω 串阻用于信号完整性调整。

依据：[ExpressLRS 接收机接线](https://www.expresslrs.org/quick-start/receivers/wiring-up/)、[非反相全双工要求](https://www.expresslrs.org/quick-start/receivers/configuring-fc/)、[420 kbaud 说明](https://www.expresslrs.org/quick-start/ardupilot-setup/)。

| 功能 | 参数 | 计算得到的结果 |
|---|---|---|
| CRSF / USART1 | PCLK2 = 84 MHz，OVER8 = 0，BRR = `0x00C8` | 84000000 / 200 = **420000 baud**；理想分频误差 0，实际仍受 HSE 容差影响 |
| 对照：100 MHz 系统 | PCLK2 = 100 MHz，BRR = `0x00EE` | 420168.07 baud，约 +0.0400%；不是数学上精确 420000 |
| 日志 / USART2 | PCLK1 = 42 MHz，115200，BRR = `0x016D` | 115068.49 baud，约 −0.1142% |
| PWM / TIM4 | 84 MHz，PSC = 83 | 1 MHz 计数器，即 1 µs 分辨率 |
| 50 Hz 举例 | ARR = 19999 | 20 ms 周期；CCR1/CCR2 是左右脉宽，实际上下限须由执行器台架确定 |

不得仅把 UART 配置对象写成 `420000` 就认为检查通过；固件应核查 APB 时钟和 BRR，并以逻辑分析仪确认位宽、帧错误及失链行为。PWM 频率也必须按执行器额定规格，50 Hz 仅为初始接口例子。

可用无 DMA 流冲突的分配如下，依据 [RM0383 Table 27/28](https://www.st.com/resource/en/reference_manual/dm00119316-stm32f411xce-advanced-armbased-32bit-mcus-stmicroelectronics.pdf#page=171)：

| 数据流 | DMA / stream / channel |
|---|---|
| USART1 RX | DMA2 / Stream5 / Channel4 |
| USART1 TX | DMA2 / Stream7 / Channel4 |
| SPI1 RX | DMA2 / Stream0 / Channel3 |
| SPI1 TX | DMA2 / Stream3 / Channel3 |
| ADC1 扫描 | DMA2 / Stream4 / Channel0 |
| USART2 RX（可选） | DMA1 / Stream5 / Channel4 |
| USART2 TX（可选） | DMA1 / Stream6 / Channel4 |

初版 TIM4 可直接更新 CCR，无需 PWM DMA。UART1 RX 用循环 DMA / IDLE 接收，日志发送不可阻塞飞控周期。以上是资源建议，尚无实测吞吐证据。

## 5. LSM6DSO 完整连接

器件为 **LSM6DSO / LSM6DSOTR，LGA-14L 2.5 × 3 mm**。使用主 SPI 四线、Mode 1 功能连接，未启用辅助 SPI/I²C sensor hub。这里“Mode 1”是资料的接线功能模式，不是 SPI 时钟 mode 1。封装图有底视图标注，制板时要用 pad 编号核对，不能镜像抄图。

| 管脚 | ST 引脚名 | 连接 |
|---:|---|---|
| 1 | SDO/SA0 | IMU_MISO → MCU PA6 |
| 2 | SDx | GND |
| 3 | SCx | GND |
| 4 | INT1 | IMU_INT1 → MCU PA8 |
| 5 | VDDIO | +3V3；100 nF 对地 |
| 6 | GND | GND |
| 7 | GND | GND |
| 8 | VDD | +3V3；100 nF 对地，局部再放 1 µF 为板级储能选择 |
| 9 | INT2 | NC |
| 10 | OCS_Aux | NC，仍正常焊接其独立 PCB 焊盘 |
| 11 | SDO_Aux | NC，仍正常焊接其独立 PCB 焊盘 |
| 12 | CS | IMU_CS_N → MCU PA4；10 kΩ 上拉 +3V3 |
| 13 | SCL | IMU_SCK ← MCU PA5 |
| 14 | SDA | IMU_MOSI ← MCU PA7 |

依据：[LSM6DSO DS12140 Rev 3，Table 1](https://www.st.com/resource/en/datasheet/lsm6dso.pdf#page=8)。辅助管脚的默认连接逐脚依据该表：SDx/SCx 可接 GND 或 VDDIO；OCS_Aux 悬空；SDO_Aux 可接 VDDIO 或悬空。本设计选择 2/3 接地、10/11 悬空，不能把 10/11 接地。

SPI 上电先用 ≤ 5.25 MHz（84 MHz / 16）核查寄存器；LSM6DSO SPI 最大时钟为 10 MHz，禁止直接使用 84 MHz / 8 = 10.5 MHz。初版固定 **SPI mode 3，CPOL = 1、CPHA = 1**，8 位、MSB first、软件片选，按资料 Table 5 / Figure 5 的 mode 3 时序设计并以读回验证；本审查不保证 mode 0。复位后读 WHO_AM_I（0x0F）应为 0x6C，然后设置 BDU、自动地址递增、量程、ODR、滤波及数据就绪中断。ODR/滤波最终须由扑翼振动频谱决定，不能用静态桌面姿态效果代替飞行验证。依据：[DS12140 的 SPI 时序及 WHO_AM_I 寄存器章节](https://www.st.com/resource/en/datasheet/lsm6dso.pdf)。

## 6. ADC 和默认禁止驱动的边界

- 三路 ADC 以 VDDA 为参考，模拟输入设计目标 0–3.0 V，绝不能把 8.4 V 总压或 4.2 V 中点直接接 MCU。
- 总压和中点是**分别对 GND 测量**；第二节电池电压由 `Vtotal − Vcell1` 计算，不可将 MCU 模拟地接到电池中点。
- 分压阻值由电源页统一锁定并进入误差预算；每路 ADC 节点可预留 1 kΩ 串联和 10 nF 对地 RC。采用慢速采样、较长采样时间，并在实板确认分压源阻抗、参考漂移及电机启动噪声。
- 明确检查 `电池存在而 +3V3 = 0` 情况；常接电池的分压可能经 ADC 钳位反向供电。需要整板主开关同时断开分压上端，或有明确断电隔离能力的采样前端；仅加串阻不等于已消除反灌。
- 电流 ADC 仅作监测；限流/过流切断必须由电源保护器件承担，不能只依赖 MCU 周期采样。
- `ACT_PWR_EN` 和 `ACT_SIG_EN` 是两根独立高有效网络，均外部下拉；信号缓冲器若是低有效 `/OE`，必须通过逻辑转换保持整体高有效使能，不能直接套用本表网络。
- 上电程序先禁止两个 EN。验证时钟、IMU、PG、有效 CRSF 帧和解锁条件后，按确定的执行器供电/信号时序开启。禁止把预设 PWM 中位脉冲视为机械安全动作；左右限位和中位尚需实际机构标定。

## 7. 后续实板必须验收的事项

1. 逐脚网表与封装焊盘复核，包括 EP、VCAP、未用辅助 IMU 管脚；在实际 EDA 工程运行 ERC/DRC 后保留真实报告。
2. 限流上电测 +3V3、VCAP、复位与两个 EN，特别是 3.3 V 掉电、SWD 下载和看门狗复位时的输出。
3. 核查 HSE 起振、84 MHz/外设时钟和 UART 实际位宽；连接 EP2 验证双向 CRSF、断连恢复和失链停机。
4. 读回 IMU ID、静态各轴和数据就绪；扑翼状态测振动饱和、采样混叠和通信错误。
5. ADC 两点标定并测试总压/单节异常，验证电流启动尖峰及掉电反灌。
6. 左右执行器拆除负载或固定台架，先测 PWM 缓冲级和 EN 时序，再连接机构进行限位、温升和峰值电流测试。

以上是待执行验收项目，不是已通过的测试报告。
