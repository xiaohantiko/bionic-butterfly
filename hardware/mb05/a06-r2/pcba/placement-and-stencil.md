# A06-R2 的贴装坐标、方向与钢网

赵栩晗 · 2026-12-06 · 70 × 56 mm 六层台架主板

**用顶面单面贴片**。PCB 上传 [含顶层锡膏的完整 Gerber 和钻孔 ZIP](A06-R2-PCBA-CAM.zip)，坐标栏上传 [130 行 CPL](A06-R2-CPL.csv)。独立制作钢网或工厂索取单独锡膏资料时，可使用[含外形的顶层钢网 ZIP](A06-R2-Top-Stencil.zip)。拼板时由工厂将本单板的坐标、钢网、工艺边及定位标记同步拼成一套。工厂 DFM 预览应与下图匹配。[嘉立创坐标文件格式](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) · [工艺边与定位标记](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order)

![A06-R2 顶面装配方向与 1 脚](assembly-top.svg)

## 对照预览与首件

从顶面看，把 USB-C 插口朝下。X 正向向右，Y 正向向上，坐标单位为 mm。图纸原始 Gerber 外形范围为 X＝100 至 170、Y＝−156 至 −100，CPL 使用同一原点。某些预览会自动移动视图原点，可用板边量距定位。所有芯片和 MOSFET 在板上的 1 脚均在器件中心的左上方向。图中的橙点标在实际铜焊盘，厂商器件照片上的标志位置以相应数据手册为准。

| 器件 | 在工厂的顶视图核对 |
|---|---|
| U1 STM32 | 芯片中心距左边 38.180 mm、距上边 18.600 mm。1 脚为 3V3，相对中心向左 3.4375 mm、向上 2.750 mm。中心散热焊盘接地。 |
| U2 LSM6DSO | 1 脚为 SPI_MISO，从中心左移 1.1625 mm、上移 0.750 mm。ST 手册的引脚图含底视图，镜像到板顶面核对。既有三段顶层地线穿过传感器底部，飞行姿态数据仍需另做温漂、振动与零偏验证。[ST LSM6DSO 手册](https://www.st.com/resource/en/datasheet/lsm6dso.pdf) · [原板工艺审查](../FABRICATION.md) |
| D1 | 肖特基二极管**色带朝左板边**，焊盘 1 为 BOOST_OUT 阴极，焊盘 2 为 CHG_SW 阳极。 |
| Q1、Q2、Q3 | 焊盘 1（栅极）朝器件左上，焊盘 2 朝左下，单脚一侧朝右。 |
| J11 | 插口正对下板边，两只定位柱对准两个非金属化孔，四根金属固定脚对准四个镀铜槽。外壳几何中心 X＝114.000、Y＝−152.325 mm，A1/B12 在中心左 3.20 mm、上 3.68 mm。 |
| L1、L2、Y1、片式 R/C | 普通两端器件按焊端轴对齐，两焊端连线在本板上左右排列。Y1 为双焊盘晶体，L1、L2 的两个端子也要对正；R13 为无极性 0603 电阻。106 个两端器件中，103 个已按对应 C 号 EDA 端子核对，另 3 个按封装两端几何核对。[长轴核对表](two-terminal-axes.csv) |

[各器件中心、1 脚坐标、网络与相对偏移](orientation.csv)给出独立于料库角度的实物目标。坐标文件的 Rotation 按逆时针角度；24 个方向敏感器件先按采购 C 号匹配嘉立创 EDA 封装，再以已取得的原厂编带方向和嘉立创零位对照覆盖 CPL。其中 21 个位号已核对编带，J11、U6、U10、U12、U14、U20 的最终 CPL 与 EDA 库角不同。U1 的精确采购号 STM32F411CEU6 采用托盘，U4、U21 采用管装，这三个位置需在工厂预览或首件上确认上料零位。J11 在同一料号下发生过卷带转向 90° 的变更，应以 Rev B 或后续 B 系列及下板边开口目标确认批次。EDA 封装零度和工厂贴片机零度有可能不同，确认前把实际匹配的厂家型号和预览逐一与橙点对齐，预览缺少模型时请工程师按顶视图确认。工厂预览中的红点可能仅表示方向标记。[原厂编带角度及 CPL](tape-angles.csv) · [逐个 C 号的 EDA 角度与拟合误差](library-angles.csv) · [ST 托盘订货页](https://estore.st.com/en/stm32f411ceu6-cpn.html) · [GCT 料带变更通知，第 3 页](https://gct.co/files/pcns/gct%20usb4105%20b%20pcn%2020210607.pdf#page=3) · [嘉立创对方向标记和零度的说明](https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2)

## 实装范围与坐标验证

- 从正式 KiCad 10.0.8 工程导出顶层位置，核对 147 个封装锚点和 462 个有编号焊盘实例对应的成品顶层 Gerber 坐标。130 个实装器件的装配范围框之间没有重叠。底面无贴片。
- 17 个裸铜焊接或测试位置无需取放，也没有锡膏开口。它们是 J1/J2/J3/J4/J5/J7/J8、JP1/JP2、TP1/TP2/TP3/TP4/TP5/TP41/TP42/TP60。电池与舵机接口须按电路的线序另焊线束。板上的实装连接器为 J11。
- 组合制造 ZIP 的 13 份既有光绘和钻孔与此前放行文件逐字节相同，工单清单只增加顶面锡膏条目。正反面、层序及原点保持一致。单独的钢网 ZIP 与制造 ZIP 用的是同一张顶层锡膏图和同一外形线。[原板制造工艺](../FABRICATION.md) · [机读校核结果](placement-stencil-check.json)

## 钢网与 USB-C 固定脚

按 **0.10 mm 激光钢网、顶面**核算。全部 443 个独立开口中心与 R2 焊盘或散热焊盘的分窗逐个匹配。Gerber 有 447 条闪绘指令，其中 J11 的四组复用触点各叠绘两次，实际每组只有一个开口。全板开口外包框间距最小 0.150 mm；按实际圆角面积及周长，最小面积比为 **0.8735**，出现在 U3 的 0.50 × 0.25 mm 开口。这里的面积比为开口面积除以开口周长与钢网厚度的乘积，设计检查参考值为 0.66。U2 各开口面积为铜焊盘的 **83.313%**，落入 ST 推荐的 70–90%。实际印刷转移率和回流效果由首件检验确认。[嘉立创钢网选项](https://jlcpcb.com/help/article/instructions-for-stencil-order) · [TI 钢网面积比说明](https://www.ti.com/lit/an/spraav2a/spraav2a.pdf) · [ST MEMS 装联指南](https://www.st.com/resource/en/technical_note/tn0018-handling-mounting-and-soldering-guidelines-for-mems-devices-stmicroelectronics.pdf)

| 芯片 | 接地散热盘 | 开口数 | 锡膏覆盖铜盘面积 |
|---|---|---:|---:|
| U1 | EP | 16 | 62.411% |
| U3 | EP | 2 | 67.708% |
| U5 | 7 | 2 | 62.053% |
| U11 | EP | 2 | 62.053% |
| U21 | 11 | 4 | 63.063% |

这五个散热盘内均无过孔中心。订单工程备注可填写 **“U2 按附图的 MEMS 开口，U1/U3/U5/U11/U21 保留散热盘分窗；J11 为 GCT USB4105-GF-A，12 组贴片接触焊盘和 4 个镀铜外壳槽均请焊接，确认后再投产。”** GCT 明确列出该连接器适用通孔回流。所选无长度后缀的 USB4105-GF-A 固定脚名义长 0.95 mm，装入 1.20 mm 板时名义上距背面约 0.25 mm；验收应看槽内润湿与插座机械固定，不能以背面露脚作为唯一判断。0.10 mm 钢网的薄膏不足以单凭几何证明槽内填锡率，请工厂确认局部补膏、通孔回流或补焊方案，并在首件检查四个槽的焊脚和插座贴合。两枚塑料柱定位孔没有开口。[GCT 连接器](https://gct.co/connector/usb4105) · [GCT 对该型号通孔回流的说明](https://gct.co/news/pin-in-paste) · [嘉立创钢网开口规范](https://jlcpcb.com/help/article/opening-process-standard-of-stencil)

## L2 换料后的钢网

生产 BOM 指定益嘉源 YSMC0315H-100MB（C41405942）。钢网使用该件推荐区域与既有铜的交集，左右各 0.985 × 2.900 mm，开口中心距 2.015 mm。单板 CPL 的 L2 中心仍为 (108.300, −124.025) mm，0°；裸板上的焊盘名沿用 Coilcraft_XFL3012，SMT 匹配应选 BOM 中的益嘉源料号。生产前请工程核对原厂推荐焊盘约 95.22% 的覆盖和中央阻焊桥，首件检验两端润湿。[L2 设计和验证数据](l2.md)

## 重建

在仓库根目录执行下列命令。工具固定对照正式 R2 源板与裸板制造包，输出写入新目录。需要 Python 3 和 KiCad CLI 10.0.8。

```sh
python3 hardware/mb05/a06-r2/pcba/build_placement.py --kicad-cli kicad-cli --output /tmp/a06-r2-smt-check
```
