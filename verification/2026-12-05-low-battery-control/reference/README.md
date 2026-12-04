# MB0.5 双舵机启动与主控电源

赵栩晗 · 2026-12-05

模型从电池上游同时求解三条路径：舵机支路 BAT_RAW → U5 / R14 → ACT_V，主控支路 BAT_RAW → U3 → 5 V → U4 → 3V3，以及 U12 → U18 → U19 → U7 → J7.3 / J8.3 的脉冲许可路径。U13 的 FLIGHT_READY_N 进入互锁逻辑，STM32 的 NRST 另经 R3 / C13 接到 J2.5。

## 输入和测量方法

- 2S 空载 6.60 V。电池、连接器、总开关和线束到 BAT_RAW 共用等效 0.60 Ω，U5 加 R14 另计 0.12 Ω。每只舵机从 40 mA 增至 1 A，22 ms 起、上升和下降各 100 µs、保持 9 ms。两次完整命令间隔 20 ms。测试信号为左 1.50 ms、右 1.54 ms，故意让第二个脉冲与电流冲击重叠，包含一个正常帧和一个故障后的帧。电机电流与信号相位为试验假设，A06 实物带载响应尚未测量。
- 主控按 100 mA 总预算（含 R25），U4 地脚另计 3 mA，接收机在 5 V 上预留 400 mA。U3 按平均模型和 85% 效率计算电池侧电流。上游负载比只测两舵机支路时更大。
- 测试起始已解锁、无 USB。令 U5 在 48 ms 测试中持续导通，以持续施加双舵机动力负载，单独检验模拟供电和异步硬件断脉冲路径。未在此模拟中执行固件关 U5 的后续操作。真实固件撤销动力请求后，示波器上不一定出现相同的舵机轨持续时间和回升波形。
- U3 按 25 S 调节、1 A 限流、0.35 Ω 全导通路径建模。U4 取 0.33 V/100 mA 的压差包络、40 mΩ 调节电阻、40 dB 的示例输入扰动抑制。所算 TP3 毫伏变化对假设敏感。模型不解析开关纹波及实际反馈环路，未计地弹、ESL、陶瓷降容、温漂、电池保护断开及反向电流。U10 近似有 0.30 V 压差余量；U7 的输入及输出上升时间采用简化模型，接口假设 100 pF 和板上的 100 kΩ 下拉，实际舵机输入电容与阈值未知。
- U12 使用 0.400 V 上升与 0.3945 V 下降门限，R49 = 127 kΩ、R50 = 10 kΩ，对应 ACT_V 上升约 5.480 V、下降约 5.405 V。上升与下降的示例响应时间分别取 29 µs 和 18 µs。该组延迟来自数据表的 5 V、10 mV 过驱动条件，未实测本板在 3.3 V、斜坡输入时的延迟。
- BOR 监视用 STM32F411 最高可选 BOR3 的下降上限 2.88 V，NRST 用 10 kΩ、100 nF 和复位下拉开关。读数表示这种电源跌落能否触发模型阈值，用户芯片的选项字节、看门狗、固件异常、噪声及实际重启记录仍须实板核查。

[TI TPS6216x 的 100% 占空比工作区](https://www.ti.com/lit/ds/symlink/tps62160.pdf) · [ADI LT1962 压差和稳压规格](https://www.analog.com/media/en/technical-documentation/data-sheets/1962fb.pdf) · [TI TPS3700 迟滞和延迟](https://www.ti.com/lit/ds/symlink/tps3700.pdf) · [ST STM32F411 的 BOR 门限](https://www.st.com/resource/en/datasheet/stm32f411ce.pdf) · [TI SN74LVC1G74 的异步清零](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf)

## 独立复算

安装 ngspice，或把 NGSPICE_LIBRARY 设为本机 ngspice 动态库的绝对路径。进入本目录执行以下命令。每个工况生成 case.cir、完整 trace.dat、summary.json 与 engine.log。trace.dat 首列为秒，其余各列是表头对应的节点电压（V）。check.py 使用直流电流与功率守恒独立计算两种负载的平台值，并核对锁存及脉冲边沿。

```sh
python3 run_case.py normal
python3 run_case.py below_trip_control
python3 run_case.py positive_control
python3 run_case.py fine
python3 check.py
```

| 检查 | 结果 |
|---|---|
| 各 1 A，未额外注入故障 | TP3 约 3.2958 → 3.2948 V，NRST 最低约 3.2948 V。舵机供电最低 4.8173 V，U19 在约 22.11 ms 清除许可；本次左右脉冲均缩短至约 1.12 ms，41 ms 两路均无脉冲。 |
| 各 0.25 A 的对照 | ACT_V 最低 5.9456 V，左右三个脉冲全部通过。 |
| 故意对 3V3 另加 11 Ω 负载的复位探测对照 | 在 35 ms 后施加故障，简化限流模型使 TP3 降至约 2.20 V，NRST 约 35.12 ms 拉低。这是故障注入，未对实物短接。 |
| 5 µs 收细至 1 µs | 主控最低电压读数相同；许可翻转时刻相差约 2.54 µs。 |

[仿真子电路](model.lib) · [独立复算与时间步检查](validated.json)
