# A06-R2 贴片用料与缺料备货

赵栩晗 · 2026-12-06 · 成都台架首件

[下单上传的 BOM](A06-R2-BOM.csv) 按 67 个具体原厂型号归并 130 个顶层贴装位号，与 [CPL 坐标表](A06-R2-CPL.csv) 的位号集合逐一对应。每行的 Comment 是完整制造商料号，LCSC Part # 是相应的立创 C 编号。在国内页面的「规格型号」「位号」「封装」「立创商品编号」栏目分别映射 Comment、Designator、Footprint、LCSC Part #。坐标单位为 mm，每个实装位号在坐标文件中独占一行。提交时用完整的 BOM。逐料核对用的 [采购审计表](parts-audit.csv) 列出原厂、参数、实物 PCB 封装、目录封装、用量、库存字段与两个查询链接。[嘉立创 BOM 文件说明](https://www.jlc.com/portal/server_guide_48022.html)

工程共有 147 个位号。J1、J2、J3、J4、J5、J7、J8 是供板外线缆的裸焊盘，JP1、JP2 是服务或板外开关焊盘，TP1–TP5、TP41、TP42、TP60 是测试点。这 17 处保留铜和阻焊开窗，贴片数量为零；USB-C 插座 J11 计入 130 件。

## 五块板的备料结论

每板下列五种各贴 1 颗。2026-12-06 在嘉立创**大陆 SMT 元器件库**读取了对应商品行的含税小批量参考价与库存。其余 62 种也逐一核对了料号和五板净用量。采购审计长表中旧的国际站或商城库存列保留原渠道口径。国内贴片订单能否投料看自助匹配页的“使用”数量和实际已分配库存。[大陆库存及各料号截图](../../../../verification/2026-12-06-pcba-supply/README.md) · [其余 62 种库存](../../../../verification/2026-12-06-pcba-supply/other-bom-stock.json) · [嘉立创损耗与上机规则](https://www.jlc.com/portal/q7i42767.html)

| 位号 | 装配型号 | C 编号 | 大陆公共贴片库存 | 五板净用量＋预计损耗 | 备料操作 |
|---|---|---|---:|---:|---|
| U3 | TI TPS62163DSGR | C97534 | 0 | 5＋0 | 保留原型号。TI 官网库存接口返回 2,890，向嘉立创申请代采；客供时使用连续剪带。 |
| U10 | ADI LT3008ITS8#TRMPBF | C579988 | 0 | 5＋0 | 保留可调、工业温度级、TS8 封装。ADI 对此完整型号显示在售有货，贸泽德国站该型号页面快照列出 285 颗，申请代采。 |
| L2 | 益嘉源 YSMC0315H-100MB | C41405942 | 2,802 | 5＋2＝7 | BOM 自助匹配该 C 号。10 µH，按新顶层锡膏开口贴装。[工程核对](l2.md) |
| U21 | ADI LTC4079EDD#PBF | C580833 | 5 | 5＋0＝5 | 申请分配 5 颗。DFN-10 管装，锁料后检查首脚方向。 |
| Y1 | ECS ECS-80-12-30-JGN-TR | C6548035 | 7 | 5＋0＝5 | 申请分配 5 颗。8 MHz、12 pF、5032 双端晶体，对齐两电极长轴。 |

**先看 U21 的“使用”一栏。** 若为 5 且订单可分配 5 颗，这批刚好够。Y1 的订单用量不超过 7 且完成分配也够。两者公开详情均未给出本单最小上机数。五板初算为零损耗，公共库存快照不占料。L2 单价 ¥0.882，对应双端扩展库 2 颗损耗。其余 62 种全部超过五块净用量，最少剩 14 颗；投料仍使用系统按各行包装与损耗计算的数量。[大陆库数据与各条件](../../../../verification/2026-12-06-pcba-supply/README.md)

## U3、U10 的代采与寄料步骤

1. 进入嘉立创大陆下单助手的 SMT **BOM 备料**，传完整 BOM，数量选 5。L2 选择 C41405942，U21、Y1 优先核对可分配数。系统显示 U3 或 U10 缺货时，分别选择代采并填写下表原厂型号、供应商链接。BOM 备料允许在 PCB 下单前进行。[大陆 BOM 备料说明](https://www.jlc.com/portal/server_guide_64583.html) · [代采和代购操作说明](https://www.jlc.com/portal/server_guide_64601.html)
2. 若走客供，在缺料行申请邮寄，取得该工单的收料编号和所需上机量。两款元件均为 **8 mm 宽编带、4 mm 料穴节距**。每种可按**同一连续带 20 颗**询价，料穴段名义长度约 80 mm，要求保留头尾载带及上膜并标注型号、批次。实际最小邮寄数或接带需求按工单；如它要求更多，按较大数量备货。[TI 载带表](https://www.ti.com/lit/ds/symlink/tps62163.pdf) · [ADI TS8 编带表](https://www.analog.com/media/en/package-pcb-resources/package/tape-reel-rev-o.pdf) · [嘉立创寄料答疑](https://www.jlc.com/portal/server_guide_40825.html)
3. 确认实物入库和工单分配，再核对 67 个型号、130 个单板位号。U3、U10 共需 10 个装机件，20 颗/型号是客供连续剪带的询价量。厂家交货期、剪带库存、跨境配送及最终报价以回单为准。[嘉立创寄料流程](https://www.jlc.com/portal/q7i38461.html)

| 原型号 | 可交给嘉立创的料源 | 核对结论 |
|---|---|---|
| TPS62163DSGR | [TI 具体型号及购买入口](https://www.ti.com/product/TPS62163/part-details/TPS62163DSGR) · [TI 官方库存查询](https://www.ti.com/storeservices/cart/opninventory?opn=TPS62163DSGR&site=CN&locale=zh-CN) | 原厂库存读数 2,890。TI 固定 5 V / 1 A，2 × 2 mm WSON；DSGT 是另一整盘数量，国内 C201706 同样为零，本次 BOM 使用 DSGR。 |
| LT3008ITS8#TRMPBF | [ADI 原厂选型](https://www.analog.com/en/products/lt3008.html) · [贸泽精确料号 584-LT3008ITS8TRMPBF](https://www.mouser.de/de/ProductDetail/Analog-Devices/LT3008ITS8TRMPBF?qs=ytflclh7QUVHxHd%2FkNfEug%3D%3D) · [得捷精确料号](https://www.digikey.com/en/products/detail/analog-devices-inc/LT3008ITS8-TRMPBF/2002269) | 原厂该 SKU 的商品信息为 InStock，未显示数量。285 为贸泽该地区页面快照。大陆另一工业级包装 C666140 仅 1 颗，E 级 C666115 仅 2 颗。使用同一原型号，保留 4.5 V 的 PWM 电平。 |

[原厂库存取证及时间](../../../../verification/2026-12-06-pcba-supply/original-sources.json) · [实际焊盘、网络、首脚与坐标数据](../../../../verification/2026-12-06-pcba-supply/supply-pins.json)

## 相对原设计清单的定料说明

- C1、C3、C4、C29、C30、C52 用 C76661。TDK 目录号 C3216X7R1E106K160AB 和嘉立创收录的 TDK 型号 C3216X7R1E106KT000N 是同一型号对照。均为 10 µF、25 V、±10%、X7R、1206。C2 用 C361176，对应 TDK 目录号 C3216X5R1E226M160AB、TDK 型号 C3216X5R1E226MTJ00N，22 µF、25 V、±20%、X5R、1206。该做法保留了原设计选用的具体电容，公开 SMT 库分别显示 13,206、1,203 只。板上有效电容和带载行为仍由首件测量核对。[TDK 通知的 Catalog PN 与 TDK PN 对照，第 12–13 页](https://media.futureelectronics.com/PCN/95306_SPCN.PDF) · [10 µF 原厂规格](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X7R1E106K160AB) · [22 µF 原厂规格](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X5R1E226M160AB)
- C14、C15 两侧都改用三星电机 CL10C180JB8NNNC，C1647。与原村田 GRM1885C1H180JA01D 具有相同标称 18 pF、±5%、C0G、50 V 和 0603 封装，两个位置使用同一型号。原板的晶体负载近似为 18 pF / 2 加寄生电容，3 pF 等效寄生是假设；首件用缓冲时钟输出测频率，并检查冷启动。公开 SMT 库显示 520,443 只。[三星料号与参数](https://jlcpcb.com/partdetail/C1647) · [原村田料号](https://jlcpcb.com/partdetail/C77027)
- R13 选用松下 100 Ω、±1%、0.20 W 的抗浪涌型号 C427297。R14 选用 Vishay WSL0805R0100FEA18（C844478），10 mΩ、±1%、0.25 W、0805。R49 维持 105 kΩ、±0.1%，使用 Yageo RT0603BRD07105KL（C861072）。[R13 放电计算与首件条件](r13.md) · [R14 规格](https://jlcpcb.com/partdetail/C844478) · [R49 规格](https://jlcpcb.com/partdetail/C861072)
- C54 用 KEMET C0805C104J4JACAUTO（C3852666）。贴片版本明确采用 100 nF、±5%、16 V、0805 的 U2J 一级陶瓷。原设计建议 C0G；本次对不同的温度系数、充电计时和首件漏电测试条件作了单独复核。[C54 定时计算与首件验收](c54.md)
- L1 板上沿用 XAL4020 命名的焊盘，实贴 Coilcraft XGL4020-222MEC。两焊盘中心距 2.37 mm，每盘 0.98 × 3.40 mm，符合 XGL4020 原厂的推荐焊盘。J11 采购 GCT USB4105-GF-A，16 个触点在板端形成 12 处信号及电源焊盘位置，另有四个金属壳固定槽；核对时用原厂图上的 A/B 脚名与板边朝向。[Coilcraft 尺寸图，第 3 页](https://www.coilcraft.com/getmedia/76c9c081-4945-4c85-9129-9356e1ad6734/xgl4020.pdf) · [GCT 安装图](https://gct.co/files/drawings/usb4105.pdf)
