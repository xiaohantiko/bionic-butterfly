# 8 MHz HSE 晶体定料与时钟配置复核

署名：赵栩晗  
日期：2026-09-08  
范围：仅研究与选型建议，未修改电路、未布线、未实测。

## 推荐落实到首板的唯一方案

**Y1 推荐 ECS Inc. `ECS-80-12-30-JGN-TR`，C14/C15 首板起始料均为 Murata `GRM1885C1H180JA01D`（18 pF）。** 晶体型号可据原厂资料冻结；18 pF 是明确假设下的首板调试值，不能在 PCB 杂散尚未获得时宣称已经关闭最终负载校准。必须允许调换两个电容，并在 OSC_OUT 串联位置保留 0 Ω 调试电阻的焊盘。

| 项目 | 核到的原厂参数 |
|---|---|
| 精确晶体型号 | ECS-80-12-30-JGN-TR；8.000 MHz、基频 |
| 负载与损耗 | CL=12 pF；8.000–9.999 MHz 档 ESR 最大 100 Ω；C0 最大 5 pF |
| 驱动限制 | 最大 100 µW；厂家此表没有提供可冒充保证值的“典型驱动功率” |
| 频率规格 | 初始容差 ±20 ppm；温度稳定度 ±30 ppm；工作温度 −40 至 +85°C；系列首年老化 ±5 ppm |
| 封装 | ECX-53，5.0±0.2 × 3.2±0.2 mm，高度最大 1.1 mm，**两个焊盘** |
| 引脚 | 1、2 均为晶体端，互换不影响电气性能；无接地壳体引脚，不能沿用原四焊盘占位符的 2/4 接地定义 |
| 厂家建议焊盘 | 两个 1.9 × 2.4 mm 焊盘，水平内缘间距 2.2 mm，中心距 4.1 mm；实际封装须按厂家机械图复核 |
| C14、C15 起始料 | GRM1885C1H180JA01D，18 pF、±5%、50 V、C0G、0603/1608M，1.6×0.8×0.8 mm 标称；D 为纸带卷装 |

晶体型号自身的 CL/温度/容差来自 [ECS 精确料号页](https://ecsxtal.com/products/crystals/surface-mount-crystals/ecs-80-12-30-jgn-tr/)，通用 ESR/C0/驱动与机械图来自该页实际链接的 [ECX-53 原厂资料，Rev.2021，第 1 页](https://ecsxtal.com/store/pdf/ecx-53r.pdf)。已下载并实际打开该页图像，确认是两焊盘器件。不能误取官网相关型号推荐表中其他行的 8 pF 或 18 pF 参数。电容依据 [Murata 2025-01-06 参考规格，第 2 页](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM1885C1H180JA01-01A.pdf)。

## 起振纸面初筛

[F411 DS10314 Rev 8 表 37，第 85 页](https://www.st.com/resource/en/datasheet/stm32f411cc.pdf#page=85) 给出 HSE 频率 4–26 MHz、`Gm_crit_max=1 mA/V`。依据 [ST AN2867 §3.4](https://www.st.com/resource/en/application_note/an2867-guidelines-for-oscillator-design-on-stm8afals-and-stm32-mcusmpus-stmicroelectronics.pdf)，等值负载电容且负载匹配时：

`gmcrit = 4 × ESR × (2πf)² × (C0 + CL)²`

直接使用厂家 ESR 最大 100 Ω、C0 最大 5 pF、CL=12 pF，得到 **0.292077 mA/V < 1 mA/V**。这里比较的是允许的最大临界跨导；不能再把 1 mA/V 当作放大器 gm 后重复除以 5。

为避免不同资料对 ESR 与动支路 Rm 的命名混淆，再做保守包络：若把厂家 100 Ω 视作 Rm，则按 AN2867 §3.5 的负载换算，`ESR_loaded = 100×(1+5/12)² = 200.694 Ω`，所得 **gmcrit=0.586183 mA/V，仍小于 1 mA/V**。这是保守解释下的额外核算，不是声称厂家保证值变成了 200.694 Ω。最终应保存厂家对应测量定义或样品参数记录。

这些结果支持选择该型号进入首板验证，不能保证具体 PCB 一定起振。F411 表中 2 ms 启动时间为典型值，不是软件可无限等待或把 2 ms 当硬上限的依据。

## 负载、电阻与实物关闭条件

用端口等效杂散 `Cs_eq` 明确表示晶体看到的附加负载：

`CL_effective = C14×C15/(C14+C15) + Cs_eq`

首板假设 `Cs_eq=3 pF`，故 18/18 pF 对应 `9+3=12 pF`。**3 pF 没有测量证据，只是用于使起始配值可审查的设计假设。** 它包含封装/焊盘/走线的端口等效影响；不能把某个单脚输入电容、两脚电容之和或晶体 C0 混入后再次重复计数。F411 资料给出的 10 pF 粗估同样不是本板实测值，不能据此证明 18 pF 已匹配。按 AN2867 的方法，要结合实际 PCB 与已知偏差的参考晶体调校频率。

- 电容变化敏感性：相同电容 C 每改变 2 pF，串联等效项改变 1 pF。若 `Cs_eq` 实际为 2/3/4/5 pF，对应目标 C 分别是 20/18/16/14 pF。这些是计算目标，只有上表 18 pF 型号在本报告中完成具体定料核对。
- 建议网络：PH0/OSC_IN→Y1.1，并从该节点接 C14 到地；PH1/OSC_OUT→串联调试电阻→Y1.2，并从晶体侧接 C15 到地。首板电阻装 0 Ω，**不是已经证明不需要限驱动电阻**。
- 若增加串阻，必须把电阻加入 ESR 重算。保守负载模型下，0 Ω、100 Ω、220 Ω 分别得到 0.586、0.878、1.229 mA/V；220 Ω 不通过该纸面条件。因此不能机械套用 AN2867 举例中的千欧电阻，也不能靠不断增大电阻来解决过驱动。
- 驱动功率按原厂方法测晶体电流或用低电容探头测算；须小于 100 µW，并留测量误差余量。普通约十几 pF 被动探头会显著改变负载，不能把探上去后的波形当作无扰动状态。[AN2867 §3.5](https://www.st.com/resource/en/application_note/cd00221665-oscillator-design-guide-for-stm8af-al-s-stm32-mcus-and-mpus-stmicroelectronics.pdf)
- 晶体和电容紧靠 PH0/PH1，回路短，远离电源开关节点与执行器脉冲回流；不在振荡节点挂长测试支线。完成冷/热、供电边界、重复上电、驱动功率与停振恢复测量后才关闭 HSE 项。改电容或串阻后重做起振与驱动检查。

若任何允许的电容/串阻组合都不能同时满足起振、频差和驱动限制，应重新选晶体或改用有源时钟，不能把“不好测”作为放行理由。

## clock-plan.json 复核与需补字段

本次只读检查到：8 MHz、PLLM/N/P/Q=8/336/4/7、84 MHz HCLK、APB1 /2、APB2 /1、USART1 BRR=200、SPI1 /16、ADC 公共分频 /4 均一致。**目前文件缺少 VOS 和 Flash 延迟字段，应补上；不需要改变现有 PLL 或 ADC /4 取值。**

| 建议明确的字段/行为 | 判断 |
|---|---|
| voltage_scale=1，PWR_CR.VOS=0b11 | 84 MHz 可用；Scale 2 的上限也为 84 MHz，但本方案锁 Scale 1，避免文档与实现不一致 |
| flash_latency_ws=2 | 仅在 VDD=2.7–3.6 V 条件下适用 84 MHz；供电跌落不能沿用“标称 3.3 V”论证。2.4–2.7 V 时 84 MHz 至少需 3 WS |
| 升频顺序 | 先启用 PWR 外设时钟并完成读回；PLL 关闭时设置 VOS；配置/启用 HSE、PLL 并带超时检查；切换高频前写 FLASH_ACR.LATENCY=2 并读回；切换后确认 SWS。PLL 关闭时实际调压状态为 Scale 3，不能在此状态无限等 VOSRDY 后才肯打开 PLL |
| adc_common_prescaler_required=4 | 正确；ADC_CCR.ADCPRE=0b01，84 MHz/4=21 MHz；默认 0b00 对应 /2=42 MHz，不允许 |
| ADC 电压与采样边界 | 36 MHz 上限适用于 VDDA=2.4–3.6 V；低于 2.4 V 时上限为 18 MHz。采样周期仍需按当前分压源阻抗及开关方案明确，不将 null 当默认已合格 |
| 故障行为 | HSE/PLL/时钟切换超时、CSS 故障或参考电压不合格时保持 ACT_PWR_EN/ACT_SIG_EN 禁止；HSI 降级诊断必须重配波特率和定时器，不能继续套 84 MHz 分频 |

以上 VOS、Flash、ADC 位域已从 [RM0383 Rev 4 原厂内容，第 45、86、240 页](https://www.st.com/resource/en/reference_manual/rm0383-stm32f411xce-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)重新核到，不再仅依赖旧版镜像；ADC 电气边界依据 [DS10314 Rev 8 表 65，第 114 页](https://www.st.com/resource/en/datasheet/stm32f411ce.pdf#page=114)。这仍是配置要求审查，尚无本板 STM32 可执行固件或实测记录。
