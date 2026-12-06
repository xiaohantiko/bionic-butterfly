# MB05 A06-R2 嘉立创大陆贴片库库存核查

赵栩晗 · 2026 年 12 月 6 日 · 5 块相同的单面贴装样板

## 五块板的备料判断

每个位号每块板贴 1 颗。下表按大陆 SMT 商品行的“库存(PCS)”和小批量参考单价核对。预计使用量包含贴装损耗，下单系统还会校验最小上机数量。库存快照拍于北京时间 12:33 至 12:56，并未占用库存。

| 位号 | 核对型号 | 大陆 SMT 库存 | 净用量 | 预计损耗 | 五板备料判断 |
| --- | --- | ---: | ---: | ---: | --- |
| U3 | TPS62163DSGR（C97534） | 0 | 5 | 0 | 需预订原型号或寄同型号原厂编带 |
| U10 | LT3008ITS8#TRMPBF（C579988） | 0 | 5 | 0 | 需预订原型号或寄同型号原厂编带 |
| L2 | YSMC0315H-100MB（C41405942） | 2,802 | 5 | 2 | 按当前小批量参考价预留 7 颗，数量充足 |
| U21 | LTC4079EDD#PBF（C580833） | 5 | 5 | 0 | 按净用量正好，订单“使用”须 ≤5 |
| Y1 | ECS-80-12-30-JGN-TR（C6548035） | 7 | 5 | 0 | 按净用量余 2 颗，订单“使用”须 ≤7 |

L2 是双端扩展库器件，页面 1+ 单价 ¥0.882，落在 ¥0.50 至 ¥1.00（不含上限）的损耗档。Y1 为双端器件，小批量单价 ¥9.22。U3、U10 的单价均超过 ¥1，U21 的 DFN 封装超过八个引脚。这对应表中的小批量预计损耗。计价依据为商城单价和封装，最终以大陆订单的“使用”栏为准。自寄编带还需要满足上机长度，厂方给出的规则是 8 cm。选择预订或寄料时，应核对实际收料编号、包装和该行使用量。[嘉立创贴片器件使用数量说明](https://www.jlc.com/portal/q7i42767.html) · [嘉立创 BOM 备料指引](https://www.jlc.com/portal/server_guide_64583.html)

## 已核对的 18 个料号

金额是 SMT 列表中的含税价或预售参考价。有价显示的缺货行也保留在记录中。可购买共享库存按平台显示的记录条数列在 JSON 中，和商品行的件数分别记录。例如 C41405942 的商品行有 2,802 颗，其可购买共享库存显示 0 条。

| 位号 | 型号 | SMT 料号及实时查询 | 库存快照 | 元/颗 | 页面存档 |
| --- | --- | --- | ---: | ---: | --- |
| U3 | TPS62163DSGR | [C97534](https://www.jlc-smt.com/lcsc/search?q=C97534) | 0 | 9.47 | [截图](mainland/C97534.webp) |
| U3 | TPS62163DSGT | [C201706](https://www.jlc-smt.com/lcsc/search?q=C201706) | 0 | 4.52 | [截图](mainland/C201706.webp) |
| U10 | LT3008ITS8#TRMPBF | [C579988](https://www.jlc-smt.com/lcsc/search?q=C579988) | 0 | 6.36 | [截图](mainland/C579988.webp) |
| U10 | LT3008ITS8#TRPBF | [C666140](https://www.jlc-smt.com/lcsc/search?q=C666140) | 1 | 169.05 | [截图](mainland/C666140.webp) |
| U10 | LT3008ETS8#TRPBF | [C666115](https://www.jlc-smt.com/lcsc/search?q=C666115) | 2 | 27.78 | [截图](mainland/C666115.webp) |
| U10 | LT3008ETS8#TRMPBF | [C666114](https://www.jlc-smt.com/lcsc/search?q=C666114) | 0 | 27.48 | [截图](mainland/C666114.webp) |
| U10 | LT3008MPTS8#TRPBF | [C666153](https://www.jlc-smt.com/lcsc/search?q=C666153) | 0 | 16.42 | [截图](mainland/C666153.webp) |
| U10 | LT3008MPTS8#TRMPBF | [C666152](https://www.jlc-smt.com/lcsc/search?q=C666152) | 0 | 16.72 | [截图](mainland/C666152.webp) |
| L2 | XFL3012-103MEC | [C3911417](https://www.jlc-smt.com/lcsc/search?q=C3911417) | 0 | 7.13 | [截图](mainland/C3911417.webp) |
| L2 | SWPA3015S100MT | [C45403](https://www.jlc-smt.com/lcsc/search?q=C45403) | 26,568 | 0.283 | [截图](mainland/C45403.webp) |
| L2 | SWPA3012S100MT | [C48668](https://www.jlc-smt.com/lcsc/search?q=C48668) | 1,254 | 0.265 | [截图](mainland/C48668.webp) |
| L2 | YSMC0315H-100MB | [C41405942](https://www.jlc-smt.com/lcsc/search?q=C41405942) | 2,802 | 0.882 | [截图](mainland/C41405942.webp) |
| L2 | ZETC303020D-100MT-LF | [C49009052](https://www.jlc-smt.com/lcsc/search?q=C49009052) | 61 | 0.354 | [截图](mainland/C49009052.webp) |
| L2 | DFE322512F-100M=P2 | [C1333678](https://www.jlc-smt.com/lcsc/search?q=C1333678) | 2,971 | 1.799 | [截图](mainland/C1333678.webp) |
| L2 | VLS3015CX-100M-1 | [C2044430](https://www.jlc-smt.com/lcsc/search?q=C2044430) | 2,310 | 0.858 | [截图](mainland/C2044430.webp) |
| L2 | DFE252012F-100M=P2 | [C703141](https://www.jlc-smt.com/lcsc/search?q=C703141) | 9,845 | 0.923 | [截图](mainland/C703141.webp) |
| U21 | LTC4079EDD#PBF | [C580833](https://www.jlc-smt.com/lcsc/search?q=C580833) | 5 | 35.11 | [截图](mainland/C580833.webp) |
| Y1 | ECS-80-12-30-JGN-TR | [C6548035](https://www.jlc-smt.com/lcsc/search?q=C6548035) | 7 | 9.22 | [截图](mainland/C6548035.webp) |

U3 两个已查包装的大陆商品行均为 0。U10 同工业等级的另一卷带型号只有 1 颗。E 级另一个包装有 2 颗，也无法独立贴齐 5 块。上述 U3、U10 料号的查询均显示可购买共享记录 0 条。原 L2 为 C3911417，库存 0。本次 L2 下单使用益嘉源 YSMC0315H-100MB（C41405942）。顺络候选在极端启动条件下的饱和电流余量不足，村田候选的器件底部铜箔要求与现有顶层铜箔不符。其余候选保留为选型记录。[主板贴片资料](../../hardware/mb05/a06-r2/pcba/)

另查候选料号 C46962068，按编号查询没有找到匹配商品行。直接访问官方详情显示页面不存在。该料未计入以上 18 个有库存读数的料号。[C46962068 大陆详情入口](https://www.jlc-smt.com/lcsc/detail/C46962068.html)

## 如何复核

打开表中对应的查询链接，核对型号、编号和封装。等到价格和库存都显示后读取商品行“库存(PCS)”。如果需要预约库存，在大陆下单平台选择 BOM 备料，核对系统给出的每行使用数量及可分配库存，尤其是 U21 的 5 颗。该平台可以在 PCB 下单之前备料。[嘉立创 BOM 备料指引](https://www.jlc.com/portal/server_guide_64583.html)

每行截图只保存公开商品表头和该料号所在行。机器可读记录包含北京时间、原始价格文本、公开查询网址和每张截图的 SHA-256，可用于检查本地副本。[库存数据](mainland-stock.json)

## 其余 62 组物料

12:52 至 12:54 按 BOM 的 C 编号逐一搜索，核对每组的完整制造商型号，再按单板位号数乘以 5 计算净用量。62 组的大陆商品行库存均超过五板净用量，其中余量最少的是 C107774，净用量 5 颗、库存 19 颗，余 14 颗。记录包含每组位号、净用量、件数、查询时间和官方入口，可按料号复查。[其余 62 组库存明细](other-bom-stock.json)

12:54 核查了 U21 和 Y1 的大陆商品详情及页面公开加载的商品详情、库存数据，两者均未给出该料号的最小上机数量。匹配订单后，U21 的“使用”不超过 5、Y1 不超过 7 且公共库存分配成功，才满足这次实际用量。[U21 大陆详情](https://www.jlc-smt.com/lcsc/detail/C580833.html) · [Y1 大陆详情](https://www.jlc-smt.com/lcsc/detail/C6548035.html) · [SMT 元器件邮寄答疑](https://www.jlc.com/portal/server_guide_40825.html)


## 换料后的电路和制造检查

在 KiCad 10.0.8 中对归档的六层 R2 源板执行 DRC 并启用原理图一致性检查。项目当前规则下违规、未连接和原理图不一致均为 0。报告含本次使用的严重级别和既有忽略规则。生产包另行核对了 13 份物理光绘与钻孔、130 个顶面坐标和 443 个锡膏开口。两个改变的开口均属于 L2，六层板铜和连接关系沿用原版。[本次 KiCad 报告](r2-kicad-drc.json) · [装配核验](../../hardware/mb05/a06-r2/pcba/release-check.json) · [L2 波形模型的逐项数据](../../hardware/mb05/a06-r2/pcba/l2-boost-check.json)

从实际 PCB 焊盘、顶铜 Gerber 和生产 CPL 再读回五个位号。U3 固定 5 V，第 5 脚 FB 和散热盘接 GND，第 6 脚 VOS 接 5V。U10 第 6 脚输出 VIO_PWM，第 7 脚 ADJ 接 130 kΩ / 20 kΩ 分压，标称 0.6 × (1 + 130/20) = 4.50 V。U21 的 1 脚接 BOOST_OUT、10 脚接 PACK_P、裸露焊盘接地。Y1 两端分别接 HSE_IN、HSE_XTAL_OUT。L2 的两端连接 USB_PROTECTED 和 CHG_SW。[五位号焊盘、首脚坐标与贴装角度](supply-pins.json) · [核对程序](../../hardware/mb05/a06-r2/pcba/check_supply_pins.py) · [TI 和 ADI 原型号供货证据](original-sources.json)
