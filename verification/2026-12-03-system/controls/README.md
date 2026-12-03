# 主控、红外与无线扩展复测

赵栩晗 · 2026-12-03。起点为公开提交 `b14b20f`。新检出的两项问题均影响状态显示。实物样本数为零。

| 验证对象 | 实际执行与结果 |
|---|---|
| STM32 台架控制 | 从源码重建 Cortex-M4 固件，执行 7 组串口、联锁与定时器回放。正常测试在 29 ms 首次出现模型许可；USB 条件在 70 ms、动力轨跌落在 72 ms、同批先失联再恢复在 75 ms 撤销。最后有效遥控帧约 70 ms，断流时 321 ms 观察到关断，连续坏帧时 322 ms 观察到关断。恢复后需重新低位、再解锁。 |
| 主板到手机扩展的状态 | 另建只发状态的 STM32 程序，7 组共 21 帧逐条送入 ESP 固件的真实 C++ 协议解析函数，序号和两个状态位全部相符。故障若恰好落在本次采样，原版曾将上次许可和当下轨压拼在一起。5V_PG、FLIGHT_READY_N、ACT_RAIL_OK 或 ACT_SIG_EN 在 200 ms 失效时，原版均给出 run=1；修复后四例均为 run=0，健康对照仍为 1。见[原版 UART 输出](sample-edge-before.json)与[修复输出](sample-edge-after.json)。这些是台架模型中的输入变化；真实拔电时 MCU 也可能立即失去发送能力。 |
| 红外试动 | 重新编译并执行另一份 STM32 镜像，11 组测试通过。持续收到约定帧时，模型在 275 ms 首次允许动作，1276 ms 为最后一个许可样本；记录到两路定时器设置 1508–1532 µs。拔维修跳线、USB 和掉轨试验中，434 ms 为最后许可样本；没有短帽、地址错误、反码错误及没有准备命令均未启动。 |
| ESP32-C3 | 重新编译真实目标并生成 Flash 镜像。修复版链接程序 1,455,404 / 1,966,080 字节，静态 RAM 60,460 字节。主机测试执行实际的启动、主循环、HTTP GET 回调和 BLE 值更新，并模拟分段 UART、异常输入、红外灯、断线与重连。旧版在最后一条状态之后经过一个 32 位毫秒周期（约 49.7 天）时会短暂接受旧数据。改为 64 位启动计时后，逾 1000 ms 的旧数据持续失效，且不影响新帧接收。 |
| 信号与电源分工 | 重新生成扩展 EDA 并从归档读取 11 个器件、31 脚、9 个网络。主控与 J3/J4/J5/J7/J8 的指定针脚逐一比对；扩展仅有主板 TX 与 GND 两根回线。J4 的 ELRS 接收机、遥测 USB 供电及专用红外试动各依其接线和固件工作。 |

[程序数据、固件尺寸与哈希](results.json) · [复跑日志](run-log.txt) · [复跑程序](run.py)

该回放将串口字节、GPIO、电源反馈和时间作为可控输入。真实无线收包率、距离、天线方向、红外光强与遮挡、不同电源间的电流、定时器引脚实测波形及断电时序仍需样机。C3 固件有实际链接结果；手机 BLE、浏览器、射频、Flash 及舵机均未连接。

## 复现

使用临时克隆，先安装 Python 3、`unicorn==2.1.4`、`pyelftools`、C++ 编译器、支持 ARM 目标的 Clang、LLD、LLVM objcopy 与 PlatformIO Core。两个交叉编译脚本可通过 `LD_LLD`、`LLVM_OBJCOPY` 指定工具。PlatformIO 按工程文件安装固定平台。运行器会在该克隆重新生成固件及数据。

在本说明所在目录执行下面一行，结果写入指定的临时输出目录。

```sh
python3 run.py "$(git rev-parse --show-toplevel)" --out /tmp/butterfly-controls-results --pio pio
```

要复核采样边界在旧固件中的表现，在根目录执行：

```sh
mkdir -p /tmp/butterfly-original-log
git show b14b20f:hardware/mb05/extensions/telemetry/mb05-scope-log.bin > /tmp/butterfly-original-log/original.bin
git show b14b20f:hardware/mb05/extensions/telemetry/mb05-scope-log.elf > /tmp/butterfly-original-log/original.elf
python3 hardware/mb05/extensions/telemetry/test_sample_edge.py --image /tmp/butterfly-original-log/original
```

最后一条在旧固件上按预期报告断言失败；删除 `--image` 及其路径参数，就能检查修复后的当前镜像。要复核无线旧版时钟问题，将当前 `hardware/mb05/extensions/comms/tests/status_flow.py` 复制到旧提交的同一相对路径，在两版分别运行。原版会报告 `stale sample reappeared after millis wrap`。
