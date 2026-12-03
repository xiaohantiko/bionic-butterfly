# 主板现场演示的电源与遥控波形

赵栩晗 · 2026-12-03 23:24:32（北京时间） · MB0.5 六层台架板

这次从公开提交 `88bf304` 重新构建 STM32 台架固件，并在电脑上分别执行 ngspice 瞬态求解与 ARM 固件指令回放。图中三个时间轴均从各自工况开始。实物采样数为 0。[本次运行记录](summary.json)

![电源与主控的三组仿真波形](本次运行波形.png)

| 观察什么 | 结果 | 原始数据 |
|---|---|---|
| 插入 Type-C 时动力会不会关断 | 保持 JP2 闭合，电池按 7.40 V 建模。8 ms 时 BAT_RAW 为 7.39189 V。10 ms 输入开始升至 5 V，27 ms 时 BAT_RAW 为 0.000249 V。30 ms 开始拔除 USB，38 ms 时 BAT_RAW 回到 7.39189 V。这一过程只验证动力前级，舵机另需飞控输出许可。 | [USB、电源开关与动力前级](usb-override.csv) |
| 舵机的脉冲电流会不会拉低供电 | 初始负载 0.08 A，2 ms 开始切换至脉冲负载。给定开路电压、供电阻抗及平台电流分别为 7.4 V / 0.15 Ω / 1.25 A、7.4 V / 0.35 Ω / 2 A、6.6 V / 0.60 Ω / 2 A。三组轨压分别为 7.06249、6.45998、5.15997 V。第三组低于设计门限 5.48 V。 | [低阻抗](stiff.csv) · [中阻抗](mid.csv) · [高阻抗](soft.csv) |
| 指令丢失后舵机会不会继续收到动作许可 | 固件在模型时钟 29 ms 首次获得 PWM 许可。最后一帧有效遥控指令在 70 ms 送达，321 ms 许可变为关，两者相差 251 ms。另一工况保持满油门，3032 ms 时台架固件也撤销许可。8 组回放执行了各自的断言。 | [失联记录](arm-timeout.csv) · [持续指令记录](arm-held-throttle.csv) |

电源模型使用简化 MOS、等效内阻、电容和电流负载。ARM 模拟器执行实际编译的程序，串口、计时器及供电反馈由测试夹具模拟；CSV 中 CCR 为寄存器命令值。真实电池内阻、充电温升、两只舵机的换向尖峰、发射机覆盖、翅膀运动与实飞能力仍待样机测量。[USB 测试电路](../electronics/usb-override.cir) · [舵机轨模型](../../../hardware/mb05/analog/servo-rail.cir) · [主控固件与回放](../../../hardware/mb05/control/)

[在嘉立创原生窗口运行的 R49/R50 分压测试](jlc-native/README.md)包含独立工程、软件截图、实际网表和返回的采样。

## 在独立目录复跑

在仓库根目录使用带完整提交历史的 Git 副本。需要 Python 3.9+、unicorn 2.1.4、pyelftools、ngspice 及用于交叉编译的 Clang/LLVM。构建脚本支持用 `LD_LLD` 和 `LLVM_OBJCOPY` 指定链接工具；仅安装 ngspice 共享库时可用 `NGSPICE_LIBRARY` 指定实际文件。绘图另需 matplotlib 及中文字体；可用 `CJK_FONT` 指向字体文件。

```sh
python3 -B verification/2026-12-03-system/live/replay.py --out /tmp/butterfly-live-replay
python3 -B verification/2026-12-03-system/live/plot_waveforms.py /tmp/butterfly-live-replay
```

脚本在临时检出中编译固件。结果的生成时间随复跑更新。若求解器或编译器不同，先比较管脚、负载平台、许可变化时刻，再核对文件摘要。[嘉立创实机检查记录](../easyeda/README.md)
