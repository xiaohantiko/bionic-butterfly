# Butterfly V1 原理图静态复查

日期：2026-09-08。范围：`tools/build_schematic.py`、`engineering/schematic-design.json`、独立官方资料引脚表 `pin-net-review.json`，以及 EDA 实库引脚导出 `actual-ic-pins.json`。此项检查针对设计意图与库引脚编号；尚未把原生导出网表作为实际连通性证据。

## 复查结论

- 3 张原理图页面共 45 个器件：5 个 IC、39 个无源器件、1 个晶体。无重复或遗漏位号；全部声明的引脚网络与独立复查表一致。
- U1 当前为 **nRF52832-QFAA-R7** 整体库器件，封装 QFN48、EP 4.6 mm。`49 = EP = GND`，31/45 也接地。R7 表示卷带包装差异，芯片引脚与 QFAA 一致。
- U4 当前为 **TPS22810DRVR**，WSON-6 的 `7 = EP = GND`。不可换成 SOT-23 的 DBV 版本而保留相同引脚表。
- EDA 实库引脚名称/编号与 5 个 IC 官方引脚表一致。多数字库引脚电气类型为 `Undefined`；ERC 无报错不足以证明电气连通性正确。
- nRF52832 采用内部 LDO，DCC 47 悬空，DEC1/3/4 对应电容齐备，DEC2 的 C2 保留 DNP。固件须保持 `DCDCEN = 0`。
- TPS709 的 EN 3 悬空使用内部上拉；不可把它接到最高 8.4 V 的 BAT_RAW。输出电容 C12 必须核对工作电压下有效容值至少 2.2 µF。
- TPS22810 的使能经 1 kΩ 串联、100 kΩ 下拉，默认关闭；JP1、JP2 默认开路。只允许选择一种已验证适合舵机的供电来源。
- INA180A2 的 IN+ 接分流器前侧 SERVO_SW，IN− 接后侧 SERVO_V，增益 50；10 mΩ 分流器对应约 0.5 V/A，布线需 Kelvin 取样。

## 尚待补齐的外部接口

UART_TX、UART_RX、SWDCLK、SWDIO、RF_50OHM、SERVO_EXT、BAT_MID 目前是单端点网络。它们属于待加入的外部接口；45 器件内部网络中未发现额外未解释的单端点。

应补齐 J1 电池三焊盘、J2/J3 舵机焊盘、J4 外部舵机供电焊盘、J5 SWD 焊盘、J6 UART 焊盘和 ANT1 端口。对应顺序在 `pin-net-review.json` 的 `interfaces` 中。ANT1 只是端口；最终天线及其匹配、位置和外壳影响仍需定义和验证。

## 网表验证方式

原生 EDA 导出 `.enet` 后执行：

```sh
python3 tools/validate_netlist.py exported.enet
```

接口全部加入后执行 `python3 tools/validate_netlist.py exported.enet --include-interfaces`。脚本默认以原理图设计 JSON 为意图，解析 EasyEDA Pro 的原生 `components / pinInfoMap`，逐一比对位号、引脚、网络，检查 EP 缺失、NC 误接和不同预期网络的短接；不会把仅有几何位置的引脚 dump 当成网表。输出报告为 `engineering/netlist-validation.json`。

脚本故障注入自检已通过：正确网表、误并电源与地、丢失 EP、NC 被连接、无法识别的空网表。尚未核对实际原生网表时，不能把此报告称为原理图连通性验收通过。

C2、JP1、JP2 的 DNP 是装配属性，不能因此从网表或 PCB 删除。脚本须仍然检查这些器件的所有焊盘和网络。

此检查不替代 PCB DRC、射频布线复查、实物供电/堵转试验和飞行验证。
