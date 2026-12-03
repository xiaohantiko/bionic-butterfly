# 可拆台架扩展：手机蓝牙、Wi-Fi 状态页与红外遥控

赵栩晗 · COMMS 0.1 · 2026-12-03。此方案保留已有 MB0.5 的全部铜线。增加一块 [ESP32-C3-DevKitM-1](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32c3/esp32-c3-devkitm-1/user_guide.html)（带 PCB 天线的 MINI-1，4 MB Flash）、一个红外接收头和指示灯，用两根线读主板状态。主板不装蓝牙或 Wi-Fi 芯片，原有 J4 的 ELRS/CRSF 仍负责飞行遥控。

| 想做什么 | 动作和可看到的结果 |
|---|---|
| 蓝牙看到主板状态 | 手机在支持 GATT 的 BLE 浏览器中搜索 **Butterfly-Bench**。打开 UUID 以 0001 结尾的自定义服务，读取以 0002 结尾的特征（完整 UUID 见源码）。`s123 r0 p1 l0` 依次是序号、控制输出许可、动力轨达标、扩展灯。此蓝牙为 BLE，并非传统蓝牙串口。 |
| Wi-Fi 看到同一信息 | 用扩展板 USB 串口监视器（115200）查看本次开机随机生成的密码；手机连接本地热点 **Butterfly-Bench** 并打开串口打印的 HTTP 地址。首页每两秒刷新；`/status` 给出 JSON，含红外完整帧计数。无需家庭路由器、没有互联网控制端。 |
| 用红外遥控器切换灯 | 让 38 kHz **标准 NEC、8 位地址**遥控器对准 TSOP38438 接收窗。地址 0x00、命令 0x45 点亮扩展板 D1；0x46 熄灭。TTL 端已解调，只需用 ESP 的 RMT 硬件测高低脉宽。完整帧验地址与命令反码，短重复帧忽略。其他遥控器先看串口报告，再按实测键码改源码；38 kHz 本身并不保证协议相同。 |
| 主板没装或已拔线 | Wi-Fi 与蓝牙仍可测，红外仍操作扩展灯；没有合法主板帧或逾一秒无新帧时明确显示 NO DATA，网页将主板状态置为 null。BLE 值每 200 ms 更新。无线仅发布状态，不能远程解锁/控制舵机。 |

## 接线与供电

[嘉立创 EDA 可编辑扩展接线原理图](Butterfly-MB05-COMMS-Bench-Accessory.epro2) · [材料清单](bom.csv) · [引脚定义](wiring.json)。这是开发板、面包板与转接板的台架接线图：仅画用到的开发板排针，未画厂家板内电路，无封装/PCB/制造文件。独立接线图尚未在嘉立创 GUI 做 DRC。本目录位号仅对扩展件有效；以下表将 MB 与 A1 的同名排针区分开。

| 板端 / 器件 | 怎么接 | 原因 |
|---|---|---|
| A1 乐鑫开发板 | 用 **A1 自带的 Micro-USB** 数据线供电；3.3 V 从 A1.J1.2 引出，仅给 U1、U2、D1 使用 | 不把增加的 Wi-Fi 发射脉冲电流压在蝴蝶主板电源上。开发板也可独立演示。 |
| MB0.5 的 J3 | J3.1（PA2 LOG_TX）→R1 1 kΩ→U1.2；J3.3→A1.J1.1 共地；**J3.2 留空** | 只有主板→扩展板方向。A1 无线不能把命令写进主板，合法遥控输入仍来自 J4。MB 和 A1 的 5 V、3.3 V、USB VBUS 不并联。 |
| U1 施密特缓冲器 | [SN74LVC1G17DBVR](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf)：1 NC，2 A，3 GND，4 Y→A1.J3.11/GPIO4，5 VCC 接 A1 3.3 V。C1 100 nF 跨 5/3，R2 100 kΩ 从 2 接地 | 支持 Ioff 局部断电，主板先上电时不应经数据线给未上电的扩展板送电。R2 避免主板断电时 A 悬空；接入点只适用 3.3 V 逻辑。U1 选已焊在 0.95 mm 转接板上的小件更方便。 |
| U2 接收头 | [Vishay TSOP38438](https://www.vishay.com/docs/82491/tsop382.pdf)：1 OUT→A1.J1.5/GPIO3，2 GND，3 VS 由 A1 3.3 V 经 R3 100 Ω 输入；C2 1 µF 就近跨 3/2 | 光信号必须能照到深色接收窗；对照厂家正视图确认 1 脚。R3、C2 减轻扩展电源纹波。 |
| D1 红色指示灯 | A1.J3.10/GPIO5→R4 680 Ω→LED 正极，负极接 A1.GND。A1 的 GPIO7 作 UART1 未用 TX，不接任何线 | 红外的可见操作对象，按键不会改变扑翼角度。 |
| MB0.5 电池与 USB | 主板 J1.1=P+、J1.2=温感、J1.3=P−，仍接完整受保护 2S 包或台架模拟器。主板 J11 仍是 Type-C 充电口 | A1 上的 Micro-USB 不给蝴蝶电池充电。主板插 Type-C 会禁用飞行动力并关断运行电源，扩展板应报告无新数据。 |

本方案不会增加原主板 PCB 面积；扩展件、线束和它的独立供电**不计入原机载重量**，只用于台架。若日后装机要重新核算供电峰值、天线净空、重量与重心。[ESP32-C3 Wi-Fi/BLE 共存说明](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/coexist.html)：两种协议共享同一个 2.4 GHz 射频，不能视为两条独立可靠的飞控链路。与外置 ELRS 天线共处的影响须实测；台架先在拆下舵机、断开扑翼的状态验证。没有测量遥控距离、红外太阳光抗扰、Wi-Fi/BLE 吞吐或真实电流。

## 烧录与检查

1. 要使用开发板，安装 [PlatformIO IDE](https://platformio.org/install/ide?install=vscode) 或 PlatformIO Core，打开本目录（含 `platformio.ini`）。仅编译执行 `pio run`。选与开发板匹配的数据端口后，以 `pio run -t upload --upload-port <该端口>` 写入 **A1**，再用 `pio device monitor -b 115200`。不要把扩展固件烧入 STM32。默认分区容不下 Wi-Fi 和 BLE 同时启用的程序，因此工程锁定 4 MB 芯片的 `min_spiffs.csv` 分区。
2. 先保持与 MB 断开，只测试 A1 的两种无线查看及两个红外按键。在 USB 监视器检查接收的键码、LED 状态及网络名；网页与 BLE 均应显示无新主板数据。
3. 两板断电接两根线，先给扩展板上电，再给主板上电。主板必须运行带 **PA2 / USART2、115200、8N1、LF 换行**状态输出的配套版本；未增加日志功能的旧 `mb05-scope` 不会发状态。合法格式为 `MB05,seq=123,run=0,rail=1\n`。重复和断电等情况不应产生解锁或改变 ELRS 许可；测设置线 J3.2 保持断开。
4. 对比 USB 串口日志、Wi-Fi 页面、BLE 读数。拔 J3.1 后等待超过 1.2 s，应只见 NO DATA / null，不能把上次数值当当前数据。分别只给一块板上电，测另一块的 3.3 V 与地间电压/电流，记录背供与两地电势；若异常，断开连接再检查。连续高网络流量下复测串口与红外丢帧。

[固件源文件](src/main.cpp)、[协议解析](src/protocol.h)、[构建及检查记录](validation.json)。在电脑上可用 `c++ -std=c++11 -Wall -Wextra -Werror tests/protocol.cpp -o /tmp/mb05-protocol && /tmp/mb05-protocol` 复跑串口与 NEC 校验，并用 `python3 -B make_schematic.py` 从本仓库重建并核对 9 条网。[接线回读](wire-check.json)仅是文件格式/引脚对照。ESP 固件已实际编译，未烧板。网页、GATT 广播/读取、红外与遥控共存均待实物端到端验证。

运行 `python3 tests/status_flow.py` 可在电脑上执行固件的初始化、主循环以及状态页回调，检查拆分串口行、灯的独立动作、超时和长时间断线。夹具代替蓝牙、HTTP 传输和红外硬件。过时处理使用 64 位启动计时，断开的扩展不会因 32 位毫秒计数回绕重新显示旧数据。
