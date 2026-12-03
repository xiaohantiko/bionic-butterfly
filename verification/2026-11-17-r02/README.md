# R02 四翼系统验证记录

2026-11-17，Asia/Shanghai。原始基线为私库提交 `84537ca70769b1fdc7578d4a79a56a055ffcbb3a`。本次复跑包括两项修正，源文件与证据摘要见[校验清单](manifest.json)。

**图纸复核和软件验证已跑完。四翼计算未达到平飞承重，实物七项仍待测。** 实际充电、续航、整机重量、扑翼卡滞和射频覆盖都没有填写模拟值作为实测。

| 验证项 | 本次数据和结论 | 需要怎样做实物确认 |
| --- | --- | --- |
| Type-C 充电 | MB0.3 USB 输入静态限流估算 **298.35–423.62 mA**。9.5 V 升压、假设 4.75 V 输入和 75% 效率，32.7 mA 充电例约需 **87.2 mA** 输入，未计辅助负载和浪涌。USB 插入时逻辑模型清除动力和 PWM。[充电算例](system/charge-input-model.csv) · [互锁原始回放](board-bench/board-interlock-edge-cases.json) | 先按实际电芯定充电和保护，再用电池模拟器及匹配电芯，记录输入峰值、每节电压、电流、温度、终止和插拔后的动力状态。 |
| 电池续航 | 给定 2S 平均 7.4 V、100 mAh、70% 可用能量和 8 W 电池端负载，只有能量算例 **3.885 分钟**。电池尚未确定，不能当作可飞时间。另扫描电压跌落。[能量算例](system/battery-energy-model.csv) · [跌落算例](system/battery-sag-model.csv) | 以选定实物在完整四翼工况下记录端电压、电流、温度和从充满到停机的时间，核对两只舵机换向的瞬态压降。 |
| 整机重量 | **35.0 g 是质量预算**。每侧两片的膜和碳杆合计 **2.031 g**，每侧完整翼组预算 3.2 g，余 **1.169 g** 给胶和安装件。[质量分配表](system/mass-budget.csv) | 分称四片翼、摇臂夹座和电池，再称完整装机并测重心。 |
| 能否飞起来 | 84 个外层工况合计 **472,500** 组，双倍分辨率再跑同样组合，均 **0 组通过**承重、净推进及 A06 限制。最有利工况平均竖直力 **0.20666 N**，加密后 **0.20663 N**。35 g 平飞需 **0.34323 N**，含余量目标 **0.41188 N**。当前模型筛查未通过。[重建与复算](wing/r02-methods.md) · [逐工况 CSV](wing/r02-grid-convergence.csv) | 先在同一来流、姿态下测完整四翼的平均竖直力、净推进和俯仰力矩。实际构型通过后再做受控试飞。 |
| 扇动是否卡滞 | 四片轮廓独立，左右两侧前后翼静态最小间隙 **4.00 mm**，全部 **32 根**碳杆的中心线在对应翼片内。共轴刚性模型中相对拍动不缩小点间距，板厚、装配和柔性会改变实物间隙。[图纸检查](wing/r02-wing-verification.json) · [间隙算例](system/wing-clearance-envelope.csv) | 先断电手扫全行程，再从低频小幅带右侧两片同步拍摄，测最小运动间隙。检查夹座、胶接和后翼 H6 的剥离。 |
| 遥控指令能否收到 | 从 CRSF 字节到虚拟 PWM，**33 个检查点**通过。无有效帧 **251 ms** 时输出已撤销，旧解锁高位不能恢复。按 R02 翼面积和惯量做 3 段 **65 秒模拟回放**。[故障与回放 JSON](control/r02-command-result.json) · [轨迹 CSV](control/r02-command-trace.csv) · [超时边界](system/virtual-rx-timeouts.csv) | 实物 Pocket 与 EP2 配对后测通道映射、失联和恢复。用接收记录及示波器对比丢帧、停机时延、旧高位和重新解锁。 |
| 射频信号强弱 | 2.4 GHz 自由空间路径损耗在 10 m / 30 m 为 **60.05 / 69.59 dB**。当前未测真实 RSSI、LQ 或可靠距离。路径损耗不包含天线匹配、碳杆遮挡、机姿及舵机干扰。[路径损耗表](system/radio-free-space-model.csv) | 先固定整机，保持已确定的功率/包率，测多个朝向和距离。舵机静止和扑翼状态都记录 RSSI、LQ、最长断帧和误停机。达到预定试飞区域的实测要求后离地。 |

## 本轮发现和修正

- 原仿真在一批有效 UART 数据里先看到 LQ=0、随后恢复时，会只保留最后的链路状态。现在失联优先，立即撤销虚拟输出。恢复后仍需新的低位再升高。公开仓库与私库使用同一处修复。[修复前后原始记录](control/batch-link-loss-before-after.json)
- MB0.3 原先导出漏掉 **37 项封装候选备注**。修复后二次回读确认所有 **117 个**元件的设备属性和图纸实例备注与设计一致，**379 引脚、69 个网络**的连接与电气计算保持一致。备注是评审信息，实体焊盘和 ERC/DRC 待完成。[封装备注明细](board-bench/board-footprint-metadata-fix-recheck.json)
- 动力轨单独下降时，硬件模型遮断 PWM。若恢复时飞控仍保留旧解锁，输出会重新出现。已验证由飞控清除 `ARM_HOLD_REQ` 的仿真路径，可保证直到新解锁才恢复。正式固件及真实首板须实现和测量这一步。[动力轨恢复数据](board-bench/board-interlock-edge-cases.json)

## 程序和驱动结果

混控 22 项、原地面台架 33 项、无执行器波形工具 38 项单元测试通过。两种台架模拟各生成 321 条。四个设备文件通过 MicroPython 交叉编译。以上验证使用主机、模拟串口和计算模型。原台架交付配置仍禁用实体舵机输出。

| R02 回放 | 模拟行程 | 模型扭矩限幅比例 |
| --- | --- | --- |
| 7.4 V、直行 | 双侧各约 ±38.79° | 0.00% |
| 6.0 V、降额及较高阻力假设，直行 | 双侧各约 ±37.03° | 42.34% |
| 7.4 V、左右满转向 | 左约 ±48.21°、右约 ±48.20° | 0.00% |

共同摇臂的回放采用侧向合并模型，给出的行程和限幅比例取决于舵机、负载与结构假设。实物可能不同。完整计算和原始回放在 [control](control/)、[wing](wing/)、[board-bench](board-bench/) 和 [system](system/)。

## 下载与复跑

- [验证报告 PDF](r02-system-verification.pdf) · [七项实物记录表](hardware-checks-r02.csv)
- [R02 制作与验证流程](../../docs/build-and-validation.md) · [MB0.3 主板评审](../../output/butterfly-v3-flight/mainboard-v0.3/README.md)

从私库根目录运行。两个命令默认通过电脑文件进行计算，输出目录由参数指定。

```sh
python3 -B verification/2026-11-17-r02/replay_r02.py --output /tmp/r02-control-replay
python3 -B verification/2026-11-17-r02/system_sensitivity.py --output /tmp/r02-sensitivity-replay
```

元件与信号资料。[A06 原厂参数](https://kstservos.com/products/a06-v6-0-coreless-metal-gear-micro-servo-2-4kgf-cm-0-06sec-60-for-f3k-gliders) · [LTC4079 候选资料](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4079.pdf) · [CRSF 规范](https://github.com/tbs-fpv/tbs-crsf-spec) · [ExpressLRS 信号指标](https://www.expresslrs.org/info/signal-health/)
