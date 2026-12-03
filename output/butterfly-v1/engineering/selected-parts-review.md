# 实际器件库匹配检查

| 位号 | 状态 | 实际料号/模板 | 值/要求 |
|---|---|---|---|
| U1 | exact_mpn_package_match | NRF52832-QFAA-R7 | NRF52832-QFAA-R7 |
| U2 | exact_spec_match | LSM6DSOTR | LSM6DSOTR |
| U3 | exact_spec_match | TPS70933DBVR | TPS70933DBVR |
| U4 | exact_spec_match | TPS22810DRVR | TPS22810DRVR |
| U5 | exact_spec_match | INA180A2IDBVR | INA180A2IDBVR |
| C1 | exact_spec_match | CL05B104KO5NNNC | 100nF X7R 10V |
| C5 | exact_spec_match | CL05B104KO5NNNC | 100nF X7R 10V |
| C6 | exact_spec_match | CL05B104KO5NNNC | 100nF X7R 10V |
| C13 | exact_spec_match | CL05B104KO5NNNC | 100nF X7R 10V |
| C14 | exact_spec_match | CL05B104KO5NNNC | 100nF X7R 10V |
| C18 | exact_spec_match | CL05B104KO5NNNC | 100nF X7R 10V |
| C2 | generic_dnp_footprint_only | 通用模板 | DNP |
| C3 | exact_spec_match | 0402CG101J500NT | 100pF C0G 50V |
| C4 | exact_spec_match | CL10B105KA8NNNC | 1uF X7R 10V |
| C11 | exact_spec_match | CL10B105KA8NNNC | 1uF X7R 25V |
| C7 | exact_spec_match | CL10A475KO8NNNC | 4.7uF X5R 10V |
| C8 | value_match_tolerance_review | 0402CG120J500NT | 12pF C0G 50V |
| C9 | value_match_tolerance_review | 0402CG120J500NT | 12pF C0G 50V |
| C10 | rf_value_match_tuning_required | V0R8A0402HQC500NBT | 0.8pF C0G 50V |
| L1 | rf_value_match_tuning_required | LQG15HS3N9B02D | 3.9nH |
| C12 | generic_spec_placeholder | 通用模板 | 4.7uF X7R 10V UNQUALIFIED |
| C15 | exact_spec_match | CL05B103KB5NNNC | 10nF X7R 25V |
| C19 | exact_spec_match | CL05B103KB5NNNC | 10nF X7R 10V |
| C20 | exact_spec_match | CL05B103KB5NNNC | 10nF X7R 10V |
| C21 | exact_spec_match | CL05B103KB5NNNC | 10nF X7R 10V |
| C16 | generic_spec_placeholder | 通用模板 | 10uF X7R 16V UNQUALIFIED |
| C17 | exact_spec_match | CL21A226MAQNNNE | 22uF X5R 16V |
| R1 | exact_spec_match | 0402WGF4702TCE | 47k 1% |
| R2 | exact_spec_match | 0402WGF1002TCE | 10k 1% |
| R3 | exact_spec_match | 0402WGF1001TCE | 1k 1% |
| R7 | exact_spec_match | 0402WGF1001TCE | 1k 1% |
| R12 | exact_spec_match | 0402WGF1001TCE | 1k 1% |
| R13 | exact_spec_match | 0402WGF1001TCE | 1k 1% |
| R4 | exact_spec_match | 0402WGF1003TCE | 100k 1% |
| R14 | exact_spec_match | 0402WGF1003TCE | 100k 1% |
| R15 | exact_spec_match | 0402WGF1003TCE | 100k 1% |
| R5 | exact_spec_match | 0603WAF1000T5E | 100R 1% |
| R6 | generic_shunt_placeholder | 通用模板 | 10mΩ >=0.25W UNQUALIFIED |
| R8 | generic_precision_spec_placeholder | 通用模板 | 1MΩ 0.1% |
| R9 | generic_precision_spec_placeholder | 通用模板 | 330kΩ 0.1% |
| R10 | generic_precision_spec_placeholder | 通用模板 | 680kΩ 0.1% |
| R11 | generic_precision_spec_placeholder | 通用模板 | 330kΩ 0.1% |
| JP1 | generic_open_link | 通用模板 | OPEN / DNP |
| JP2 | generic_open_link | 通用模板 | OPEN / DNP |
| Y1 | generic_crystal_template | 通用模板 | 32MHz CL8pF 2016 UNQUALIFIED |
| J1 | missing_verified_device | 缺失 |  |
| J2 | missing_verified_device | 缺失 |  |
| J3 | missing_verified_device | 缺失 |  |
| J4 | missing_verified_device | 缺失 |  |
| J5 | missing_verified_device | 缺失 |  |
| J6 | missing_verified_device | 缺失 |  |
| ANT1 | missing_verified_device | 缺失 |  |

## 必须处理

- U1已整套切换为NRF52832-QFAA-R7器件及EP4.6封装。Nordic官方确认R7仅卷盘包装不同；无-G代码当前为NRND，后续采购评审-G。C77540错误的EP3.8库封装没有被选入。
- 12pF实际库件精度±5%，不是Nordic参考BOM的±2%；本文没有伪改实际料号精度。
- 所有通用模板已清除manufacturer/supplier元数据，保留sourceDevice作为证据。API若按UUID重载元数据，必须在创建后应用instanceProperties清空。
- 电压分压电阻要求0.1%；现有1M库件只有1%，不可当成已匹配。
- TestPoint模糊查询结果均不是所需的平面轻量焊盘。

## 尚缺的查询

- J1: `SolderPad` / `焊盘` / `TestPoint SMD 1mm` / `1P PAD`。Available TestPoint results are protruding through-hole test posts, spring pins or5mm switches, not lightweight flat wire/debug pads. Use custom pads or a verified generic planar symbol; do not populate physical headers.
- J2: `SolderPad` / `焊盘` / `TestPoint SMD 1mm` / `1P PAD`。Available TestPoint results are protruding through-hole test posts, spring pins or5mm switches, not lightweight flat wire/debug pads. Use custom pads or a verified generic planar symbol; do not populate physical headers.
- J3: `SolderPad` / `焊盘` / `TestPoint SMD 1mm` / `1P PAD`。Available TestPoint results are protruding through-hole test posts, spring pins or5mm switches, not lightweight flat wire/debug pads. Use custom pads or a verified generic planar symbol; do not populate physical headers.
- J4: `SolderPad` / `焊盘` / `TestPoint SMD 1mm` / `1P PAD`。Available TestPoint results are protruding through-hole test posts, spring pins or5mm switches, not lightweight flat wire/debug pads. Use custom pads or a verified generic planar symbol; do not populate physical headers.
- J5: `SolderPad` / `焊盘` / `TestPoint SMD 1mm` / `1P PAD`。Available TestPoint results are protruding through-hole test posts, spring pins or5mm switches, not lightweight flat wire/debug pads. Use custom pads or a verified generic planar symbol; do not populate physical headers.
- J6: `SolderPad` / `焊盘` / `TestPoint SMD 1mm` / `1P PAD`。Available TestPoint results are protruding through-hole test posts, spring pins or5mm switches, not lightweight flat wire/debug pads. Use custom pads or a verified generic planar symbol; do not populate physical headers.
- ANT1: `Antenna` / `天线`。This is a50ohm design interface; no finalized antenna is selected. Can render as a named net/testport at schematic stage without inventing an antenna MPN.
