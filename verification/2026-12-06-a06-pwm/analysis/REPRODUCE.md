# 电气复测脚本

`compare.py` 从电源和控制两张图的嘉立创桌面导出读取 12 路电压，依图页把探针名映射回真实网络。它逐点比较两页的输出，依据 1.65 V 的线性插值边沿，从左、右两路上游指令各自寻找对应插座脉冲。开始与宽度误差限均为 2 µs。电平判据采用 KST A06 V6.0 的高电平 3.3–5.0 V、低电平 0–1.5 V 和脉宽 900–2100 µs；另检查同一时刻舵机供电大于等于指令高电平。平台测量排除各边沿 5 µs 的过渡区，对数值零的下限容许 1 µV 计算误差。[KST 原厂技术规格](https://cdn.shopify.com/s/files/1/0712/1472/7353/files/A06_Technical_Specifcation_2026_1.pdf?v=1776068873)

从仓库根目录执行下列命令。安装 Python 3.9 或更高版本。同一套输入可复算主表、重新生成对照图。

```sh
REV=verification/2026-12-06-a06-pwm
TEST="$REV/analysis"
AFTER="$REV/gui"
AFTER_CIR="$AFTER/power-gui.cir"
BEFORE=verification/2026-12-06-erc4/gui
python3 "$TEST/compare.py" "$BEFORE" "$AFTER" "$TEST/gui-comparison.json"
python3 "$TEST/check_margins.py" . "$AFTER_CIR" "$TEST"
python3 "$TEST/replay_arm.py" . "$BEFORE" "$AFTER" "$TEST"
```

`compare.py` 只用 Python 标准库。`check_margins.py` 复用仓库中的 ngspice 运行接口，需要 PATH 中的 ngspice 或者 `NGSPICE_LIBRARY` 指向它的共享库。本次独立复核使用 ngspice 47。`replay_arm.py` 复用现有固件台架仿真，需要 Python 的 unicorn 和 pyelftools。它在 1 ms 节拍把嘉立创的供电良好波形输入仓库发布的 STM32 ARM 二进制，记录两个 TIM4 比较寄存器及许可状态。CRSF 输入、GPIO 和时钟由台架提供。电气模型的 1.50/1.54 ms 指令源与固件测试的遥控指令分别驱动两项测试。

额外工况包括监测器最高与最低关断门限角落、每只 1.5 A 持续 15 ms 的应力负载、333 Hz 指令下四次双舵机电流启动，以及 35 ms 时注入主控轨严重过载的复位对照。333 Hz 辅助工况观察 100 ms。负载和时序按脚本指定，实物的保护板、稳压器高频响应和舵机输入钳位仍需台架测量。[TI TPS3700 数据表](https://www.ti.com/lit/ds/symlink/tps3700.pdf)

可选用 ReportLab 和支持中文的 TrueType 字体重绘图册。Mac 上可使用脚本预设字体，其他系统通过 `--font /path/to/font.ttf` 指定。

```sh
python3 "$TEST/render_comparison.py" "$BEFORE" "$AFTER" "$REV/comparison.pdf"
```
