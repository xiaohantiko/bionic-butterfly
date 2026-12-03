# MB0.5 完整布线的台架板

赵栩晗 · 2026-12-03。打开 [台架 PCB](placement.kicad_pcb) 或 [项目配置](placement.kicad_pro)；[器件位置图](assembly-map.svg)和[顶层铜图](top-copper.svg)可直接浏览。此版供验证整套控制、Type-C 充电和动力回路的连接及板级设计，不是机载尺寸样板。

| 使用原生工具实跑的检查 | 结果 |
|---|---|
| [KiCad 10.0.8 原生读回](native-audit.json) | 147 个位号、459 个逻辑引脚、86 个命名网络与上级电路定义逐项匹配，四个 USB 壳脚共同对应 SH |
| 逐层铜与孔 | 70 × 56 mm、1.2 mm、六层；1,445 段走线、237 个通孔式过孔。按实际走线、焊盘和覆铜重算 |
| [完整原生 DRC JSON](native-drc.json) | 0 处已启用规则违规，0 处未连接；无手动排除。配置中 5 个默认未启用项目列在报告的 `ignored_checks` 中 |
| 重量 | 用 1.85 g/cm³ 和 1.2 mm 计算的等效整厚 FR-4 板坯估算约 8.70 g；未含装配，远超 3 g 机载主板预算 |

板框用 70 × 56 mm 留出扇出空间以验证完整设计。在 R02 尺寸候选中，已有 [42 × 36 mm 的四层稿](../layout/README.md)，尚有未连线，此台架结果不能替代机载稿的数据。两版均没有飞行或上电实测记录。

## 电气评审边界

原生 DRC 可以检出当前规则下的短路、间距、过孔、开路等错误，未检验厂商模拟参数、电源环路稳定性、带载温升或保护器件实物阈值。特别应核对以下内容：

- 扑翼电源在 ACT_V 网上为 0.55 mm；ACT_SW 有 0.375 mm 局部缩窄，PACK_P 与 BAT_RAW 各有约 0.250 mm 的缩窄。地覆铜用于回流，四个相关内外层各有 GND/3V3/5V 等区域。实际铜重、镀孔、电流、脉冲温升和地弹尚无台架数据，**不能把这些线宽当作已保证的双舵机载流量**。
- 自动布局中 U20 与输入电容 C51 的中心距约 8.20 mm，U3–C1 约 4.96 mm，U1–C5 约 9.05 mm。器件中心距不等于实际回路面积；应复核并收紧升压/降压开关回路、逐电源脚去耦及跨层回流。需检查 R14 的采样点确实在分流电阻焊盘内侧、L1/L2 的高 dv/dt 端方向以及示波器实测开关振铃。
- 台架上须先从限流电源和模拟电芯开始，不可用未知 2S 裸电芯作为验证负载。参见[充电与电气测试](../power-review.md)。不在本包提供生产 Gerber 或“可直接打样”的承诺。

## 重建

电气定义来自 [design.json](../design.json)；[放置清单](placement.json)逐位号给出来源及位置。[封装说明和数据手册](../layout/README.md)与[官方库许可](../layout/library-license.md)同紧凑板。将 KiCad 官方封装库 9.0.0 解压，使用 [生成器](../layout/build_layout.py) 的 `--bench` 建立新工作目录。用 [KiCad Python 读写工具](../layout/native_checks.py) 将板导出 DSN，使用 Freerouting 2.6.0 本地 CLI 布线（扇出启用、优化关闭、最小颈宽 150 µm、22 轮上限），导入 SES，再用 [finalize.py](../layout/finalize.py) 建立覆铜。用 `kicad-cli pcb drc --refill-zones --save-board --exit-code-violations --format json -o native-drc.json placement.kicad_pcb` 独立验证；[归档的布线会话](route.ses)允许跳过重新寻找全局路径，重作原生导入。
