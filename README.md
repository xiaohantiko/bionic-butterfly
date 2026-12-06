# 四翼遥控仿生蝴蝶

赵栩晗 · 自研遥控扑翼玩具。左前、左后、右前、右后各有一片翼，每侧一只舵机带动同侧两片。现阶段使用 MB0.5 六层台架板验证供电和控制。35 g、双 A06 方案未通过持续平飞计算筛查，实物飞行仍待验证。

**3,000 元预算先做单侧带翼试验。** 手推翼样和工装材料参考 68–175 元，加入第一只 A06 后共 343–505 元，工具和运费另计。整套自有遥控试验配置、基础工具和先贴两片台架板的已计价低值约 3,559 元。可查逐料价格、在工作表填报价，或照下料表把碳杆从 15 根减到 5 根。[首轮总账与采购次序](docs/cost/README.md) · [成本 PDF](docs/cost/prototype-cost.pdf) · [可编辑预算](docs/cost/prototype-budget.xlsx)

**A06-R2 已发布嘉立创顶面贴片首件资料。** 67 个确定型号、130 个贴装位号，顶层钢网和带锡膏层的制造包均已核验。L2 已换成大陆有货的益嘉源 C41405942；U3、U10 已核到原型号货源，须代采或寄料。五板所需的 U21、Y1 待工单锁料。[贴片下单指引与上传文件](hardware/mb05/a06-r2/pcba/README.md) · [直接下载交厂资料包](hardware/mb05/a06-r2/pcba/A06-R2-SMT-handoff.zip) · [PDF](hardware/mb05/a06-r2/pcba/order-guide.pdf)

**A06-R2 六层台架裸板可以送厂小批打样。** 嘉立创 EDA 专业版 4.1.126 用相同默认规则复查，原板 229 项，修订板在六个铜区全部重铺后为 0 项。裸板制造包另通过铜图与钻孔核查。整机仍在研发，35 g 工况下四翼模型的平均竖直力为所需重力的 44.4%，尚未达到持续平飞要求。[下载裸板制造 ZIP](hardware/mb05/a06-r2/Butterfly-MB05-A06-R2-Bare-PCB-CAM.zip) · [打样参数与工程](hardware/mb05/a06-r2/README.md) · [DRC 对比 PDF](verification/2026-12-06-pcb-drc/drc-comparison.pdf) · [复测截图与数据](verification/2026-12-06-pcb-drc/README.md) · [飞行筛查](verification/2026-12-03-system/README.md)

**双舵机同时启动的最新仿真工程是 MB05-PWM-R49-105K。** 换用 105 kΩ 的 R49 后，同一低电工况下主控电源最低 3.2948 V，模拟复位脚保持高电平，左右各三帧完整输出。更深欠压仍会锁断。[修改前后波形 PDF](verification/2026-12-06-a06-pwm/comparison.pdf) · [原始数据及嘉立创复现](verification/2026-12-06-a06-pwm/README.md) · [A06-R1 六层整板与完整 BOM](hardware/mb05/a06-r1/README.md)

**127 kΩ 对照工程为 MB05-MCU-PWM-Run。** 这一版修复了仿真图页的信号源与接地回路，并设置双舵机从已解锁状态启动。[下载修订工程及查看两页桌面复测](verification/2026-12-06-erc4/README.md) · [波形与操作指引 PDF](verification/2026-12-06-erc4/gui-waveforms.pdf)

原版低电量下两只舵机按每只 1 A 同时启动，嘉立创本地引擎算得主控电源最低 3.295 V，模型未触发欠压复位。两路舵机控制脉冲被截短，下一帧未输出。[查看电源、复位和脉冲波形及 PDF](verification/2026-12-05-low-battery-control/README.md)

旧版的双舵机单独负载模型中，按每只 1 A 建模时，标称供电工况降到 6.460 V，低电高阻工况降到 5.160 V，跌破主板 5.48 V 门限。[双舵机动作的电源波形与原始数据](verification/2026-12-04-dual-servo/README.md)

[嘉立创专业版测试操作指南（PDF）](verification/2026-12-03-system/howto/嘉立创EDA主板测试操作指南.pdf) · [查看操作步骤和核对值](verification/2026-12-03-system/howto/README.md)

嘉立创原生仿真从 7.400 V 的舵机电源得到 0.540146 V 的监测电压。可下载独立工程、查看软件截图及 5,008 组采样。[原生现场记录](verification/2026-12-03-system/live/jlc-native/README.md) · [现场验证 PDF](verification/2026-12-03-system/live/jlc-native/嘉立创原生仿真现场记录.pdf)

[本次实际运行的仿真波形](verification/2026-12-03-system/live/README.md)展示了插入 USB 后的动力关断、舵机负载压降与遥控失联后撤销 PWM 的过程，并附原始 CSV。

**[下载《主板逐件说明与扩展》PDF（21 页）](https://raw.githubusercontent.com/xiaohantiko/bionic-butterfly/main/hardware/mb05/guide/主板逐件说明与扩展.pdf)**　·　[在线预览同一份手册](hardware/mb05/guide/主板逐件说明与扩展.pdf)

![MB0.5 六层台架板中文位置图](hardware/mb05/guide/board-guide.png)

| 想了解什么 | 从这里看 |
|---|---|
| 板上每个零件、每条线做什么 | [147 个器件逐号说明](hardware/mb05/guide/components.md) · [86 条电气网络与对应针脚](hardware/mb05/guide/nets.md) |
| 如何看板和电路 | [主板说明与规则检查](hardware/mb05/README.md) · [当前 A06-R2 六层台架工程](hardware/mb05/a06-r2/Butterfly-MB05-PCB-Bench-A06-R2.epro2) · [127 kΩ 原版原理图 PDF](hardware/mb05/kicad/MB05-schematic.pdf) |
| 蓝牙、Wi-Fi、红外怎样接 | [使用模式与接线](hardware/mb05/extensions/README.md) · [手机状态与扩展原理图](hardware/mb05/extensions/comms/README.md) · [红外舵机试动及 11 项测试](hardware/mb05/extensions/ir-motion/README.md) |
| 电池装在哪里 | [J1 正极、温感、负极以及板外托盘](hardware/mb05/extensions/battery/README.md) · [Type-C 充电与首板上电步骤](hardware/mb05/power-review.md) |
| 板的信号和动作验证到了哪一步 | [主控指令回放](hardware/mb05/control/README.md) · [串口遥测样本](hardware/mb05/extensions/telemetry/results.json) · [红外动作数据](hardware/mb05/extensions/ir-motion/result.json) · [飞行与驱动验证 PDF](hardware/mb05/飞行验证.pdf) |
| 怎么制作四片翼、分批采购与测试 | [制作与验证流程](docs/build-and-validation.md) · [采购与制作总册 PDF](output/pdf/butterfly-r02-four-wing-procurement-and-build.pdf) · [四片翼 A3 裁切图](output/pdf/butterfly-r02-four-wing-templates-a3.pdf) |
| 白皮书和两周学习安排 | [白皮书 PDF](output/pdf/butterfly-whitepaper-v1-1.pdf) · [工程操作说明 PDF](output/pdf/butterfly-engineering-operations-v1-1.pdf) · [新手两周指南 PDF](output/pdf/butterfly-beginner-two-week-guide-v1-0.pdf) · [可编辑 Word 文件](output/docx/) |
| 按版本查实验与历史资料 | [R02 四翼动态报告与实测记录模板](verification/2026-11-18-dynamics/engineering.md) · [动力与飞行筛查计算](verification/2026-12-03-flight/README.md) · [历版设计与材料](output/) |

## 更新记录

### 2026-12-06

- 右侧手推翼样按 175 元总预算拆出翼膜、五根半米碳杆、胶和打印辅料，三笔成都确认订单页合计 102.27 元，其中五根碳杆的顺丰运费共 7.58 元。加打印和辅料预计 102.27–112.27 元。附 16 段下料尺寸和翼根装配方法。[淘宝采购与核价依据](docs/cost/right-wing.md) · [可打印操作单及 A3 右翼图](output/pdf/butterfly-r02-right-wing-starter.pdf)

- 增加按成都交付的首轮成本核算，覆盖 67 种板料、工厂访客估价、两种缺料备料方式，以及机体、工具与耗材。[明细与裁切表](docs/cost/README.md)

- 复核五板在嘉立创大陆的 67 组用料。L2 更换为 10 µH 的益嘉源 YSMC0315H-100MB，并重出顶层锡膏和制造包。U3、U10 保留精确原型号。公布大陆库存截图、原厂供货信息、换料计算和 KiCad 原理图一致性复查。[五板备料与货源](hardware/mb05/a06-r2/pcba/sourcing.md) · [大陆库存数据](verification/2026-12-06-pcba-supply/README.md) · [电感复核](hardware/mb05/a06-r2/pcba/l2.md)

- 发布 A06-R2 单板 SMT BOM、顶层坐标、钢网和装配图。确定 R13 的实际料号，并记录 C54 的装配规格、24 个有方向位号的核对证据与缺料处理。[贴片工程与数据](hardware/mb05/a06-r2/pcba/README.md)

- 发布 A06-R2 六层台架板。修正 196 项过孔孔径、32 项同封装焊盘间距和 1 项图板同步提示。正式工程在嘉立创导入后、全板重铺后两次 DRC 均为零；六层制造铜图独立核验为零开路、零异网短接。[前后对照与实际制造包](verification/2026-12-06-pcb-drc/README.md)

- 修正双 KST A06 同时启动时的欠压误触发。两张嘉立创图页复测，加入电压、左右插座和固件许可的前后对照。[A06-R1 验证数据和工程](verification/2026-12-06-a06-pwm/README.md)

- 修复低电双舵机仿真在专业版 4.1.126 中的两项致命错误，补充初始工作点设置和波形读数。[修订工程与复测记录](verification/2026-12-06-erc4/README.md)

### 2026-12-03

- 公开 MB0.5 台架主板、中文看图手册、可拆 BLE/Wi-Fi 模块与红外试动固件。配套[入门说明](docs/board-and-radio.md)从充电口、电池和遥控信号开始读图。

- 新增[舵机速度与力矩的逐相位演示](verification/2026-12-03-drive/README.md)，比较慢速、快速、增速传动及回位弹簧。运行代码可重建周期数据；使用独立合成参数，仅解释驱动原理。

### 2026-11-18

- 新增[四片翼动态演示、慢放和原始数据](verification/2026-11-18-dynamics/README.md)。同一侧共用驱动，每片翼有独立的角度和惯量。五组情景演示对称扑翼、左右差动、右后翼碰到弹性挡块，以及撤销驱动后的衰减。使用合成参数，结果不能判断样机是否能飞或会不会卡。

### 2026-11-17

- 同步复测证据，覆盖同一批串口数据内先失联、再恢复的情况。修复后会撤销虚拟 PWM，重新解锁才恢复。公开数据包括 33 个控制检查点、22 项单元测试和 9 个独立封包检查。[验证与轨迹](verification/2026-11-17/README.md)
- 补充四片分体翼与同侧联动的结构说明。流程图展示遥控指令怎样转换成虚拟 PWM。
- 补充结果读取方法。综合仿真输出 5 组预设直飞情景和 1 组转向回放的模型结果。
- 补充公开模型的假设。前后翼按侧等效，使用合成几何。四翼相互影响、硬件断电保护及飞行表现需通过实测确认。

## 工作原理

左前翼、左后翼、右前翼、右后翼分别有翼膜、骨架和夹座。每侧一个驱动通过共轴摇臂带动同侧前后翼。油门改变两侧扑翼幅度，转向输入改变幅度差，俯仰输入调整翼根平均角。实际产生的推进及操纵力矩还取决于翼膜变形、来流和机身姿态。

```mermaid
flowchart LR
  RC[模拟遥控指令] --> Decode[CRSF 解码]
  Decode --> State[解锁与失联状态]
  State --> Mix[左右翼混控]
  Mix --> PWM[虚拟 PWM]
  PWM --> Actuator[带载舵机模型]
  Actuator --> Screen[气动力需求筛选]
```

上电后，状态机要求先收到有效的低解锁信号，再接收低油门下的解锁上升沿。命令超时、零链路质量或模拟检测到 USB 供电时，控制链撤销虚拟输出。链路恢复后需要新的解锁操作。真机设计中的舵机供电关断和 PWM 禁能需要由硬件实现并上机验证。

## 运行

使用 Python 3.9 或更新版本，无需第三方依赖。

```sh
python3 -B -m unittest discover -v
python3 -B run_sim.py --summary
python3 -B run_sim.py --input example-commands.jsonl
python3 -B simulate.py
python3 -B four_panel_demo.py
python3 -B drive_envelope_demo.py
```

- [`mixer_sim.py`](mixer_sim.py) 负责遥控状态机和左右扑翼混控。自动化测试覆盖解锁条件、失联和超时后的撤销输出、USB 互锁，以及角度和速度限幅。
- [`run_sim.py`](run_sim.py) 演示状态切换，也可回放 [JSONL 示例](example-commands.jsonl)。`--summary` 只显示状态或原因变化的事件。
- [`simulate.py`](simulate.py) 合成 CRSF 字节流，检查分段接收、无效数据包及故障恢复，并记录虚拟 PWM、模型中的舵机角度和负载情况。综合仿真生成 `output/simulation-trace.csv` 和 `output/simulation-result.json`，可用 `--output` 更改保存位置。JSON 中 `control_simulation` 记录控制检查结果，`flight_feasibility` 保持 `UNVERIFIED`。
- [`four_panel_demo.py`](four_panel_demo.py) 使用单独的合成指令和六个转动自由度演示面板变形与遇阻反应，输出到 `output/four-panel-demo/`。图像、脚本与 CSV 均可离线查看。

## 模型边界

`simulate.py` 的遥控仿真把同一侧的前后两片等效成一个理想三角翼，使用示例质量。它适合演示遥控程序与单侧合力计算。舵机模型将数据表的空载速度和扭矩端点连成简化包络。气动力筛选根据模型翼根角速度和给定前飞速度，反算达到承重目标所需的等效竖向力系数。`four_panel_demo.py` 单独建模四片翼的等效角度，未与串口、供电或升力模型联算。两者均未求解真实翼膜形状、翼间尾流、净推进或机身姿态。实际飞行可行性需用带翼角度、电流、力和力矩测量，以及整机试飞确认。

参考资料：[CRSF 协议](https://github.com/tbs-fpv/tbs-crsf-spec/blob/main/crsf.md) · [舵机数据表](https://cdn.shopify.com/s/files/1/0712/1472/7353/files/A06_Technical_Specifcation_2026_1.pdf?v=1776068873) · [AirPulse 研究](https://arxiv.org/html/2602.06811v1)
