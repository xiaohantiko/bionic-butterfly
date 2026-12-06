# A06-R2 贴片用料与缺料备货

赵栩晗 · 2026-12-06 · 成都台架首件

[下单上传的 BOM](A06-R2-BOM.csv) 按 67 个具体原厂型号归并 130 个顶层贴装位号，与 [CPL 坐标表](A06-R2-CPL.csv) 的位号集合逐一对应。每行的 Comment 是完整制造商料号，LCSC Part # 是相应的立创 C 编号。在国内页面的「规格型号」「位号」「封装」「立创商品编号」栏目分别映射 Comment、Designator、Footprint、LCSC Part #。坐标单位为 mm，每个实装位号在坐标文件中独占一行。提交时用完整的 BOM。逐料核对用的 [采购审计表](parts-audit.csv) 列出原厂、参数、实物 PCB 封装、目录封装、用量、库存字段与两个查询链接。[嘉立创 BOM 文件说明](https://www.jlc.com/portal/server_guide_48022.html)

工程共有 147 个位号。J1、J2、J3、J4、J5、J7、J8 是供板外线缆的裸焊盘，JP1、JP2 是服务或板外开关焊盘，TP1–TP5、TP41、TP42、TP60 是测试点。这 17 处保留铜和阻焊开窗，贴片数量为零；USB-C 插座 J11 计入 130 件。

## 首批备料

以下按 5 片计算净用量。投料总数由贴片厂按盘装、剪带、上机损耗及备损规则确定。2026-12-06 核对了 67 种型号的嘉立创国际站公开 SMT 料库库存字段，另读取到 59 种型号在立创商城的国内立即可发字段。采购审计表的空白项表示当次未取得该字段。两个数字来自不同库存池。可分配给成都收件的国内生产订单的数量、报价和交期以国内匹配页及工厂备料确认为准。[嘉立创标准贴片服务](https://www.jlc.com/portal/q7i53182.html)

| 位号 | 确定型号和 C 编号 | 5 板净用量 | 公开 SMT / 商城国内立即可发 | 推荐备料路径 |
|---|---|---:|---:|---|
| U3 | TPS62163DSGR · C97534 | 5 | 0 / 0 | 让工厂按原型号代购，或就授权商的编带料确认客供。固定 5 V、8 引脚 WSON。 [TI 订购页](https://www.ti.com/product/TPS62163/part-details/TPS62163DSGR) · [DigiKey](https://www.digikey.com/en/products/detail/texas-instruments/TPS62163DSGR/2782704) |
| U10 | LT3008ITS8#TRMPBF · C579988 | 5 | 0 / 0 | 按 I 温度等级、可调输出、TSOT-23-8 备料。 [ADI](https://www.analog.com/en/products/lt3008.html) · [DigiKey](https://www.digikey.com/en/products/detail/analog-devices-inc/LT3008ITS8-TRMPBF/2002269) |
| L2 | XFL3012-103MEC · C3911417 | 5 | 0 / 0 | 按原型号向 Coilcraft 或贸泽询价备料。原厂区分 7 英寸与 13 英寸机贴盘，散样和剪带须先确认工厂收料形式。 [Coilcraft 订购页](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xfl/xfl3012/xfl3012-103/) · [贸泽](https://www.mouser.com/ProductDetail/Coilcraft/XFL3012-103MEC) |
| U21 | LTC4079EDD#PBF · C580833 | 5 | 5 / 0 | 公开 SMT 数仅等于净用量；请工厂同时锁定备损。来料包装和贴片厂是否接受管装或需编带一并确认。 [ADI](https://www.analog.com/en/products/ltc4079.html) · [立创商城](https://www.lcsc.com/product-detail/C580833.html) |
| Y1 | ECS-80-12-30-JGN-TR · C6548035 | 5 | 7 / 7 | 锁定 8 MHz、CL 12 pF、两焊端 5032 的原型号和所需损耗数。 [立创商城](https://www.lcsc.com/product-detail/C6548035.html) |

已核对三个包装备选。TI 的 TPS62163DSGT（C201706）为小盘装，公开库存亦为 0；ADI 的同级可调 LT3008ITS8#TRPBF（C666140）公开 SMT 仅 1 只；Coilcraft 的 XFL3012-103MED 为 13 英寸盘，公开贴片库未查到可分配的同型号备料渠道。[TI 包装表](https://www.ti.com/ods/sysadd/pm/symlink/tps62162_pm.pdf) · [ADI 订货表，第 3 页](https://www.analog.com/media/en/technical-documentation/data-sheets/3008fc.pdf#page=3) · [Coilcraft 包装说明](https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xfl/xfl3012/xfl3012-103/)

另在大陆嘉立创 SMT 公开选型页直接查到 U3（C97534）的“库存(PCS)”为 0，可购买的共享库存为 0 条。U10、L2、U21 和 Y1 在上表列示的是国际 SMT 和商城快照；大陆 SMT 工单的分配数量仍需在订单内核对。[大陆嘉立创 SMT 的 U3 查询入口](https://www.jlc-smt.com/lcsc/search?q=C97534)

不足行交由工厂确认指定型号的代购或客供周期、需送数量、可接受的包装和入库编码，再放行贴片。保留五块板的完整电源、保护、充电和晶振电路。

## 相对原设计清单的定料说明

- C1、C3、C4、C29、C30、C52 用 C76661。TDK 目录号 C3216X7R1E106K160AB 和嘉立创收录的 TDK 型号 C3216X7R1E106KT000N 是同一型号对照。均为 10 µF、25 V、±10%、X7R、1206。C2 用 C361176，对应 TDK 目录号 C3216X5R1E226M160AB、TDK 型号 C3216X5R1E226MTJ00N，22 µF、25 V、±20%、X5R、1206。该做法保留了原设计选用的具体电容，公开 SMT 库分别显示 13,206、1,203 只。板上有效电容和带载行为仍由首件测量核对。[TDK 通知的 Catalog PN 与 TDK PN 对照，第 12–13 页](https://media.futureelectronics.com/PCN/95306_SPCN.PDF) · [10 µF 原厂规格](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X7R1E106K160AB) · [22 µF 原厂规格](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C3216X5R1E226M160AB)
- C14、C15 两侧都改用三星电机 CL10C180JB8NNNC，C1647。与原村田 GRM1885C1H180JA01D 具有相同标称 18 pF、±5%、C0G、50 V 和 0603 封装，两个位置使用同一型号。原板的晶体负载近似为 18 pF / 2 加寄生电容，3 pF 等效寄生是假设；首件用缓冲时钟输出测频率，并检查冷启动。公开 SMT 库显示 520,443 只。[三星料号与参数](https://jlcpcb.com/partdetail/C1647) · [原村田料号](https://jlcpcb.com/partdetail/C77027)
- R13 选用松下 100 Ω、±1%、0.20 W 的抗浪涌型号 C427297。R14 选用 Vishay WSL0805R0100FEA18（C844478），10 mΩ、±1%、0.25 W、0805。R49 维持 105 kΩ、±0.1%，使用 Yageo RT0603BRD07105KL（C861072）。[R13 放电计算与首件条件](r13.md) · [R14 规格](https://jlcpcb.com/partdetail/C844478) · [R49 规格](https://jlcpcb.com/partdetail/C861072)
- C54 用 KEMET C0805C104J4JACAUTO（C3852666）。贴片版本明确采用 100 nF、±5%、16 V、0805 的 U2J 一级陶瓷。原设计建议 C0G；本次对不同的温度系数、充电计时和首件漏电测试条件作了单独复核。[C54 定时计算与首件验收](c54.md)
- L1 板上沿用 XAL4020 命名的焊盘，实贴 Coilcraft XGL4020-222MEC。两焊盘中心距 2.37 mm，每盘 0.98 × 3.40 mm，符合 XGL4020 原厂的推荐焊盘。J11 采购 GCT USB4105-GF-A，16 个触点在板端形成 12 处信号及电源焊盘位置，另有四个金属壳固定槽；核对时用原厂图上的 A/B 脚名与板边朝向。[Coilcraft 尺寸图，第 3 页](https://www.coilcraft.com/getmedia/76c9c081-4945-4c85-9129-9356e1ad6734/xgl4020.pdf) · [GCT 安装图](https://gct.co/files/drawings/usb4105.pdf)
