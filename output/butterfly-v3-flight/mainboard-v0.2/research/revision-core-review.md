# V0.2 主控、晶体及配置复核

author：赵栩晗  
日期：2026-09-08  
范围：只读核对 `design.json` 与 `clock-plan.json`，不修改设计。

**结论：本次 HSE 连接与时钟字段修改符合前次建议，未发现新增连接错误。** 这关闭了四脚占位晶体和缺少 VOS/Flash 配置字段的问题；没有关闭实板起振、负载调校、驱动功率或固件运行验收。

## 连接与定料

已逐项检查 Y1、R28、C14/C15 与 U1，并回溯三个 HSE 网络的全部端点：

| 网络 | 实际端点 | 判断 |
|---|---|---|
| HSE_IN | U1.5 PH0/OSC_IN、Y1.1、C14.1 | 正确 |
| HSE_OUT | U1.6 PH1/OSC_OUT、R28.1 | 正确，没有绕过串阻的晶体连接 |
| HSE_XTAL_OUT | R28.2、Y1.2、C15.1 | 正确，C15 在晶体侧 |

Y1 为 `ECS-80-12-30-JGN-TR`，仅有 1/2 两个晶体端；不再保留原占位器件的接地 2/4 脚。封装候选明确为 ECX-53 两焊盘、5.0×3.2 mm。C14/C15 均为 `GRM1885C1H180JA01D`、18 pF、0603，另一端接地。R28=0 Ω，并明确它只是预留驱动调节位置。两个 18 pF 配合 3 pF 等效杂散的假设与前次建议一致，设计已注明这是起始调试值。

U1、U2 的完整 pin 数组与上一版逐项比较完全一致，没有因本次晶体修改误动供电、VCAP、BOOT、SWD、UART、SPI、ADC 或 PWM 引脚。

器件参数及两焊盘定义依据 [ECS 精确料号页](https://ecsxtal.com/products/crystals/surface-mount-crystals/ecs-80-12-30-jgn-tr/)、[ECX-53 原厂机械与电气资料](https://ecsxtal.com/store/pdf/ecx-53r.pdf)及 [Murata 电容规格](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM1885C1H180JA01-01A.pdf)。实际焊盘库和位置仍需随后核对。

## 时钟字段

已执行独立数值计算和字段断言，全部通过：

| 项目 | V0.2 实际设置 | 判断 |
|---|---|---|
| PLL/HCLK | 8 MHz，M/N/P/Q=8/336/4/7，HCLK=84 MHz | 一致 |
| APB/TIM4 | APB1=42 MHz、APB2=84 MHz、TIM4=84 MHz | 一致；两路 TIM4 仍共用帧周期 |
| USART1 | BRR=200，84 MHz/200=420000 baud | 一致 |
| SPI1 | /16=5.25 MHz，mode 3 | 一致 |
| 电压档 | voltage_scale=1、PWR_CR.VOS=0b11 | 已补正确 |
| Flash | 2 WS，供电范围 2.7–3.6 V | 已补正确；不适用于低于 2.7 V 时继续运行 84 MHz |
| ADC | /4、ADC_CCR.ADCPRE=0b01、21 MHz | 正确；36 MHz 上限仍要求 VDDA≥2.4 V |

配置已保留：PLL 关闭时设置 VOS；高频切换前设置 Flash 延迟并读回；就绪标志等待带超时；不在 PLL 关闭状态无限等待 VOSRDY。依据 [ST RM0383 Rev 4，第 45、86、240 页](https://www.st.com/resource/en/reference_manual/rm0383-stm32f411xce-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)。

后续固件还必须明确采用**晶体模式 HSEBYP=0**，不能把此两端无源晶体配置成外部有源时钟旁路。初次复核时 `clock-plan.json` 尚未单列 HSEBYP 字段；这是应在固件配置中落实的要求，不是已发现的接线错误。

## 尚未验证

`firmware_implemented=false`、`hardware_tested=false`、`hse_hardware_qualified=false` 保留正确。ADC 采样周期仍为 null，不代表默认采样合格。18 pF 负载、0 Ω 串阻、实际振荡频率和低于 100 µW 的驱动功率须在完成布板后测量；以 Rm 命名差异作保守包络的 0.586 mA/V 起振初筛只属于纸面计算。掉电/棕断、时钟故障禁能及外设实际工作均未测试。未执行或宣称 ERC/DRC、烧写或实板运行通过。

初次审查文件 SHA-256：

- design.json：`bafde34667441397acb8086b81ee79536ee37498c17a5b372bfd47d3b15f4d81`
- clock-plan.json：`2595f78f01f162dd1087c15fa777f0e9c29ce913b2ea7a3808a4c285373eadf0`


2026-09-08 补充复核：现已在 clock-plan.json 中加入 `hse_mode=crystal` 和 `rcc_cr_hsebyp=0`，tools/audit_revision.py 已从保存文件读取并核对；其他配置不变。更新后 clock-plan SHA-256：`58c18da3104ab7d0c2b827ab7913a0811fadfecdd60a6d8cc12f963deffbff14`。固件仍未实现。
