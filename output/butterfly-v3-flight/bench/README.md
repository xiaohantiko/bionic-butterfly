# V3 单翼地面试验台制作包

署名：赵栩晗。文档版本：1.1，2026-09-08。

当前按用户要求先推进[核心主板、驱动与翼材](../next-step.md)，本实验台后移至核心样件具备之后。以下文件保留作后续测试工具。

2026-09-08。已做出测试固件、电脑控制程序、信号接口接线图和四个可打印夹具零件。它们用于先验证一侧动力；**Pico 2、桌面夹具和实验电源均不安装到蝴蝶上，不计入飞行重量**。最终长条自研飞控、胸部扑翼机构和轻量外壳仍按执行器实测结果设计。

当前可以做：离线运行控制仿真，把 STL 导入 H2C 的切片软件，制作地面夹具和核对逻辑接口。已提供独立的[无执行器示波器入口](scope-only/README.md)，可在接线与默认关闭检查后开展首次波形实测；本轮尚未连接硬件。原舵机程序的交付配置仍禁止输出：BlueArrow D30T MG HV 尚缺准确厂家电气参数，KST X06 的输入帧率也未确认，不能把候选参数直接写成已验证配置。

## 文件入口

| 内容 | 文件 | 验证到哪一步 |
|---|---|---|
| H2C 四个打印件与装配图 | [cad/README.md](cad/README.md) | STL 闭合、尺寸、装配坐标；未切片/打印/承载测试 |
| Blender 可编辑夹具 | [模型与使用说明](blender/README.md) | 四件独立网格、装配/分解动画、平铺场景；原STL保持不变 |
| 接线图及逐针连接 | [electronics/wiring.md](electronics/wiring.md)、[PNG](electronics/wiring.png) | 依厂家针脚/逻辑范围设计；未接线通电 |
| 首次无执行器示波器工具 | [scope-only/README.md](scope-only/README.md) | 独立协议与维护启动；38项离线测试及编译通过，未实测波形 |
| 原舵机台架 Pico 2 固件 | [main.py](firmware/main.py)、[bench_core.py](firmware/bench_core.py) | 状态机测试与 MicroPython 语法编译；未在 RP2350 上运行 |
| 驱动器配置模板 | [servo_profile.json](firmware/servo_profile.json) | `confirmed:false`，无法解锁输出 |
| 电脑端 CLI | [bench_cli.py](host/bench_cli.py) | 假串口与虚拟时钟交互测试；未开真实串口 |
| 原舵机台架测试记录 | [软件报告](validation/software-validation.json)、[详细输出](validation/unittest.txt) | 原有33项纯软件测试；不是电流/角度/升力记录 |
| 地面件准备清单 | [parts.md](parts.md) | 选型清单，未下单，不含虚构报价 |

## 先运行离线仿真

在终端进入解压后的 `bench` 目录；以下命令不访问硬件，系统 Python 3 即可：

```sh
python3 host/bench_cli.py simulate --out validation/my-simulation.jsonl
python3 verify.py
```

仿真使用明确标记为 `SIMULATION-NO-HARDWARE` 的虚构配置，模拟 3 秒、小幅正弦指令及结束禁能。`commanded_pulse_us` 是指令脉宽，不是测得角度；角度、电流字段均为空。不要把仿真配置复制到实体控制板。

以上是原舵机台架的33项测试。新的scope-only工具另有[38项测试与321条仿真证据](scope-only/validation/software-validation.json)，两套程序和协议分别验证；新工具的实测字段也全部为空。

`verify.py` 会覆盖 `validation` 内的测试报告。若需重做 MicroPython 编译，在独立 Python 虚拟环境安装 `mpy-cross==1.29.0.post2`，再传 `python3 verify.py --mpy-cross /实际路径/mpy-cross`。省略该参数时报告会明确标为未做 MicroPython 编译。

## 首次安装入口与原舵机固件边界

目标为 **Pico 2 非 W、RP2350 ARM 版 MicroPython v1.29.0**。使用 [MicroPython 官方 Pico 2 下载页](https://micropython.org/download/RPI_PICO2/)的稳定 ARM UF2；按官方 BOOTSEL 方法安装。此包没有刷写任何已连接设备，也不包含来源不明的 UF2。

首次波形检查按[scope-only安装与维护启动](scope-only/README.md)使用独立的main.py与scope_core.py；它不读取servo_profile.json。安装前备份已有文件，所有执行器的电源、地和信号线均拔除。BOOTSEL盘用于UF2，不能用普通磁盘复制.py文件替代MicroPython文件系统上传。

本目录原有firmware/main.py、bench_core.py和servo_profile.json属于后续舵机复测工具，本轮未修改。其WDT安装/恢复入口问题未被修复；已运行旧程序的设备不能套用新工具的维护启动，恢复边界见[scope-only说明](scope-only/README.md)。当前原配置保持禁能，首次接舵机的受限无翼资格验证仍未完成，不进入下节的舵机动作示例。

## 配置字段怎样填写

`confirmed` 表示已经查到资料并完成相应台架验收，不是跳过检查的开关。其余字段也必须全部填写且通过程序校验。电压字段只是已核实条件的记录，软件不会设置实验电源，也没有电压传感器。

这些字段描述最终已确认配置。无执行器波形和停止检查已有[独立scope-only入口](scope-only/README.md)，实际检查尚未进行；接舵机后的受限无翼资格验证仍须按准确厂家资料另行实现，最后用实测边界形成配置。现有`confirmed:false`会阻止原舵机程序建立PWM，不能为了完成波形验收而直接改成true。

| 字段 | 必须依据什么 |
|---|---|
| `servo_model`、`evidence` | 准确型号/版号和资料、验收记录编号，各不超过160字符 |
| `supply_v`、`logic_high_v` | 实际动力工作点与信号高电平，符合确切型号允许范围；CH2按接线文档单独设置 |
| `pulse_min_us`、`pulse_center_us`、`pulse_max_us` | 厂家协议与无翼机械中位/限位检查，不能仅照抄常见1500 µs |
| `frame_hz` | 厂家允许的输入脉冲刷新率；不是扑翼频率，也不是舵机内部电机PWM频率 |
| `max_amplitude_us`、`max_flap_hz` | 当前无翼/翼组版本已允许的小幅试验范围；角度与脉宽关系另测 |
| `max_pulse_slew_us_s`、`max_pulse_accel_us_s2` | 当前机构允许的指令变化率/加速度；根据角度映射和可跟踪轨迹设置 |

固件另有不可由配置放宽的地面限制：脉宽500–2500 µs、帧率40–400 Hz、幅度≤200 µs、扑翼频率≤2 Hz、每次3–10秒，并检查每周期至少20个命令帧及含起落斜坡的变化率。这些是本测试工具的限制，**不表示任意舵机在范围内都可使用，也不是最终飞行能力指标**。中心测试要求幅度和扑翼频率同时为0。

## 当前静态检查与后续动作示例

先按[接线验收流程](electronics/wiring.md)测逻辑电源、默认低电平和S1输入。交付配置不产生PWM。未来只使用GP2，GP3始终低；输出轴可能在收到首个中位脉冲时迅速转动，软件斜坡只平滑后续运动，无法知道首次上电轴的位置。

电脑的 Python 环境安装 `pip install -r host/requirements.txt`。所有实体操作必须给出明确串口路径，不扫描和自动选择设备。用实际路径替换下面示意名称：

```sh
python3 host/bench_cli.py status --port /dev/cu.实际Pico串口
python3 host/bench_cli.py stop --port /dev/cu.实际Pico串口
```

以下是首次接舵机的受限无翼资格验证流程补齐并完成、实物参数确认后的复测命令示例，当前不执行。scope-only波形检查不代替该资格验证。固定夹具且无翼时，才可在经验证的配置内复测中位：

```sh
python3 host/bench_cli.py run --port /dev/cu.实际Pico串口 --enable-output --amplitude-us 0 --flap-hz 0 --duration-ms 3000
```

中位与方向确认后，小幅低频指令示例为 `--amplitude-us 20 --flap-hz 0.5 --duration-ms 3000`，仍须在已验证配置限制内。程序执行 RESET→配置→ARM→挑战应答→RUN；ARM 本身没有输出。正常结束、错误或 Ctrl-C 都会请求停止。`--log 任意路径.jsonl` 只记录协议，不是采样数据。

电脑睡眠、USB关闭或失联后不能继续保持运行。不要同时用多个程序占用同一串口；`status` 不提供运行心跳，不能用它维持另一个控制进程。电脑的 `stop` 首先发送停止命令，但通信故障时可能送不到；卡滞或拆装时用 S2 断动力。

## 停止机制及实际边界

- GP5 常闭回路正常高，按下/断线低；硬件 NAND 禁止信号，固件下降沿 IRQ 还把 GP4 拉低并锁定。恢复按钮不会自动启动，接点稳定200 ms后仍需全新 RESET/ARM/RUN。
- 主循环检查300 ms心跳、200 ms挑战有效期；挑战是设备随机64位一次性值，旧会话和重复回复被拒绝。它是本地连接新鲜度检查，不是无线认证协议。
- 正常循环到达单次运行时长即禁能，不允许重复 RUN 或修改配置延长当前运行。循环中断、异常和退出路径也撤销输出许可。
- **以上是软件定时，不是严格实时停止保证。** MicroPython USB写入/运行时若阻塞，主循环无法及时检查；1000 ms硬件看门狗是兜底，禁能可能延迟约一秒并受实际复位时序影响。50 ms循环延迟检测只能在循环恢复后生效。真实脉宽、急停延迟、USB拥塞和复位瞬态仍须示波器验证。
- GP4关闭或PWM消失只代表撤信号，不保证舵机撤力。S2在独立动力回路物理断开；电容残能、负载惯性和舵机内部失信号策略仍影响实际停止。

相关运行时行为参考 [MicroPython PWM](https://docs.micropython.org/en/v1.29.0/library/machine.PWM.html)与[看门狗](https://docs.micropython.org/en/v1.29.0/library/machine.WDT.html)。编译通过不能替代上述实体电气测试。

## 下一件必须落实的事

先按[scope-only说明](scope-only/README.md)开展无执行器波形实测。同时取得准确驱动器的电压、输入脉宽/帧率、连接器线序、重量与外形资料，补齐首次接舵机的受限无翼资格验证流程；完成相应实物验证后才形成已确认配置，并确定翼根连接。现有[执行器核查记录](../research/independent-actuator-candidates.md)保留已知值和缺项；不以论文的工作点替代厂家额定值。

这套夹具不测升力。无翼和单翼动态验证后，还需完整翼组的力测试、整机实际称重、重心调整与闭环姿态控制，才进入自由飞行。当前没有声称飞机已能飞，也没有可投板的新版 Gerber。
