# 首次示波器测试：不接执行器

署名：赵栩晗  
日期：2026-09-08  
目的：在真实舵机参数未知时，先验证Pico和台架信号。代码与软件测试不等于硬件验收。

本工具独立于原来的舵机程序，不读取或修改servo_profile.json。固定指令为GP2输出50Hz、1000µs高电平，正常运行3秒后关闭；GP3始终低。**这些是诊断波形，不是舵机允许的参数。所有执行器的电源、地、信号三根线都必须拔除。**操作员声明不能替代实际拔线，程序没有负载检测功能。

## 先用最少接线开始

A阶段可只用Pico 2非W、Micro-USB数据线、NC常闭按钮S1、四只10kΩ外部下拉电阻、接线材料和示波器，不用自研主板，也不用给逻辑缓冲器供电。

| 节点 | Pico物理针号 | A阶段接法 |
|---|---:|---|
| GP2 | 4 | 对GND接10kΩ下拉；示波器探头测这里 |
| GP3 | 5 | 对GND接10kΩ下拉；保持低 |
| GP4 | 6 | 对GND接10kΩ下拉；测输出许可，暂不接动力 |
| GP5 | 7 | 对GND接10kΩ下拉；经S1常闭干接点接3V3 |
| 3V3(OUT) | 36 | 仅接S1回路起点 |
| GND | 3或8等地脚 | 所有电阻下端、探头地及回路共同地 |

USB只给Pico供电；不外接VBUS/VSYS，不接电池、舵机或电机。A阶段没有外部硬件信号门，只能验证原始GPIO与固件行为，不能用它证明完整台架禁能功能。物理针号按[Pico 2原厂图](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf)核对。

B阶段在A阶段后加入[已有AHCT/HCT逻辑接口](../electronics/wiring.md)。沿用该图的全部阻容与硬件禁能门；A阶段已装的四个10kΩ下拉对应原图R5/R6/R7/R8，不重复并联。外部逻辑CH2=4.75V、限流0.1A，U1/U2供电脚实测4.65–4.85V；CH1关闭、S2断开、J1/J2动力端不接。电源采用独立模式，所有正极分开。B阶段测量J1输出和硬件/OE，不把GP2裸输出测量当作接口已验证。

## 首次安装与维护启动

首轮目标是新Pico或已确认没有自动运行看门狗程序的MicroPython板。安装Pico 2非W对应的MicroPython v1.29.0稳定ARM固件，来源为[官方Pico 2页面](https://micropython.org/download/RPI_PICO2/)。BOOTSEL盘用于UF2，不用于直接复制以下.py文件。

先把S1按下，断开所有执行器。在确认的Pico串口上用mpremote列出板上文件；如已有main.py、scope_core.py，先分别备份到电脑带日期的文件名，保留恢复副本。随后将本目录firmware/scope_core.py和firmware/main.py上传到板上根目录。所有命令必须指定实际串口，不能自动选择其他设备：

```sh
mpremote connect /dev/cu.实际Pico串口 fs ls
mpremote connect /dev/cu.实际Pico串口 fs cp firmware/scope_core.py :scope_core.py
mpremote connect /dev/cu.实际Pico串口 fs cp firmware/main.py :main.py
```

命令在本scope-only目录执行。传输完成后关闭mpremote/编辑器串口。实际首次安装与上板验证尚未执行。

新诊断固件提供两个冷启动状态：

- S1按下或回路断开，GP5低：GP2/3/4保持低，不创建PWM和WDT，进入维护REPL。释放S1不会自动运行。可以在此备份、更换文件；恢复原main.py后通过断电重启生效。
- S1闭合、GP5高：进入诊断待机，默认FAULT且输出关闭；必须由专用CLI重新RESET、声明ARM和RUN才有波形。

因此第一次上电用S1按下验证维护状态；随后拔USB，释放S1使NC闭合，再接USB，等至少200ms后检查诊断状态。B阶段这两次USB操作期间，先确认CH2已开且合格；不得先给Pico高电平、后开欠压的逻辑芯片。

已经运行旧bench看门狗固件的板子不适用“直接中断后上传”的假设。WDT启动后不能停止，软复位不等于把它关闭；本工具的维护入口也不能反向修复尚未安装该入口的旧程序。遇到这种已有设备需先制定恢复步骤，不能抢1秒上传或擅自擦除文件。[WDT原厂说明](https://docs.micropython.org/en/v1.29.0/library/machine.WDT.html)、[mpremote上传与软复位说明](https://docs.micropython.org/en/v1.29.0/reference/mpremote.html)

## 电脑端运行

Python环境安装host/requirements.txt中的pyserial。普通舵机bench_cli.py不会驱动这个独立协议。明确进入诊断待机后使用：

```sh
python3 host/scope_cli.py status --port /dev/cu.实际Pico串口
python3 host/scope_cli.py run --port /dev/cu.实际Pico串口 --scope-only --actuator-disconnected
python3 host/scope_cli.py stop --port /dev/cu.实际Pico串口
```

第二条命令只可在所有执行器线均拔除、探头接好、默认关闭已确认时使用。它没有可调频率、脉宽或运动幅度选项。status不会续心跳，不能用另一个status进程维持运行。正常完成、故障、S1按下及断线均需新的RESET/ARM才能重测；S1释放、USB恢复不会自动开始输出。

每次run发起3秒指令序列，心跳300ms、挑战200ms超时，运行循环延迟检查和1秒WDT作为附加保护。正常3秒结束是程序目标；运行时阻塞、GPIO复位和实际停止延迟仍须测量，不能当成严格3秒硬件截止。软件stop和Ctrl-C通过串口尽力撤销信号；S1及实际断电仍用于处理异常。A阶段未接硬件门，尤其不能据此宣称有独立硬件急停。

## 示波器怎么接与记录

探头设10×，示波器通道倍率也设10×、直流耦合；所有探头地夹只接共同GND，不夹信号或正电源。先以GP2上升沿、约1.5V触发；观察脉冲时可从5ms/div开始，捕捉整个burst时调整到能覆盖3秒以上的时基与足够采样深度，实际值以仪器为准。

A阶段可四通道测GP2、GP3、GP4、GP5。B阶段首轮改测GP2、J1信号（220Ω之后）、GP4、GP5；第二轮增加或替换为/OE。供电4.65–4.85V不是J1高电平验收窗口，串阻和10kΩ下拉产生的压降要计入。

记录[空白测量表](measurements-template.json)的实际周期、高电平时间、高低电压和峰值，不把CLI日志或仿真填成实测。首轮时间目标为20ms周期和1ms高电平；可用±1%作为本诊断的初筛目标，最终同时核仪器误差。该目标不定义任何舵机协议。完整接口电平应按当前电源和器件输出负载条件复核，不能仅凭有方波判合格。

按顺序重复短测试：正常结束；运行中按S1；断开S1回路；恢复S1不自行重启；关闭CLI/中断心跳；复位；USB断开及恢复。记录实际停止延迟与是否出现非预期脉冲。复位/失电后的重新运行必须是显式新命令。GP3在所有测试中保持低。

完成后先停止，按S1，再拔USB；B阶段最后关闭CH2。本测试不能代替舵机无翼中位资格验证，后者仍需要准确型号、电压和输入协议以及独立受限动作流程。

## 离线检查

```sh
python3 host/scope_cli.py simulate --out validation/scope-simulation.jsonl
python3 -m unittest discover -s tests -v
```

2026-09-08复核：本独立工具的38项单元测试通过，覆盖控制状态、维护启动、模拟GPIO/串口及正常结束边界的在途pong；CPython语法检查通过。main.py与scope_core.py通过MicroPython v1.29.0的mpy-cross编译，输出为mpy v6.3，仅证明语法可编译，尚未在RP2350上执行。

离线仿真共321条，模拟0–3200ms、步长10ms；前300条记录1000µs指令，3000ms起关闭输出。measured_pulse_us与measured_voltage_v全部为null。仿真和测试没有打开真实串口，实际GPIO、USB、逻辑波形和硬件急停没有在本机实测。

证据：[含SHA256的软件验证报告](validation/software-validation.json)、[38项测试输出](validation/unittest.txt)、[编译输出](validation/compile.txt)、[321条仿真记录](validation/scope-simulation.jsonl)。原舵机bench的33项测试属于另一套程序，不能替代本工具或实物验收；首次接舵机的无翼资格验证仍未完成。
