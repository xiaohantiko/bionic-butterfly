# KiCad 圆角焊盘转换与嘉立创复核

赵栩晗 · 2026-12-03。原始六层布局经转换后，嘉立创 3.2.186 的默认 DRC 报出 290 项。针对原生报告点名的实际器件和导线，重新读取两种文件的几何，找到了两个不同的原因。

| 嘉立创点名的位置 | 旧 EPRO2 的计算间距 | 修复后 EPRO2 / KiCad 原值 | 嘉立创原报告显示 |
|---|---:|---:|---:|
| C23.1 的 ACT_V 焊盘至顶层 GND 导线 | 0.094271 mm | 0.177440 mm | 0.094 mm |
| C47.1 的 3V3 焊盘至 ACT_PWR_EN 过孔 | 0.128343 mm | 0.170684 mm | 0.128 mm |
| U2.4 的 IMU_INT 焊盘至 U2.3 的 GND 焊盘 | 0.150000 mm | 0.150000 mm | 0.150 mm |

**圆角。** KiCad 中 C23.1 宽 1.00 mm、长 1.45 mm，圆角半径 0.25 mm。原转换器将半径换算为 9.84252 mil 后，直接写入嘉立创的圆角比例字段。嘉立创接受 0–100 的比例。按照短边一半乘以该比例，旧编码得到 0.049213 mm，恰能重现原生报告中的 0.094 mm。修正为 50 后，圆角半径恢复至 0.25 mm。C47.1 的计算独立重现了第二个原生结果。[嘉立创焊盘说明](https://prodocs.lceda.cn/cn/pcb/place-pad/) · [圆角字段范围](https://prodocs.easyeda.com/cn/footprint/pad-layer-size/)

对 458 个有编号的顶层矩形焊盘逐个比对，原转换有 413 个有效圆角与源板不符；正确转换后，458 个均在 0.000001 mm 的序列化误差容限内。比较了 928 段顶层导线和全部 237 个过孔的位置与尺寸。计算采用 128 段/四分之一圆的圆角近似，局部距离取最近铜边。两个实际示例的原始间距和焊盘参数见[原始几何](geometry-before.json)及[修复后几何](geometry-after.json)。新六层检查输入的 SHA-256 为 `e98bfa0810080fb05d0c9281e8639353ae5c5ba5d5e3539485047feea646beec`。

**规则。** KiCad 项目以 `.kicad_pro` 设置 0.15 mm 最小铜间距、0.25 mm 最小通孔钻径、0.12 mm 最小过孔环宽。嘉立创此次显示 0.152 mm 的间距下限以及 0.30 mm 的钻孔下限。原板 196 个过孔使用 0.25 mm 钻孔，另有 41 个使用 0.30 mm；前者恰好对应 196 项。U2 的 0.150 mm 脚间距在两个文件中相同。圆角修正保留原钻孔、走线和规则，因而实际适用的工艺能力、默认间距及微小余量仍须核对。

**网表。** 逐一从归档原理图的符号引脚与导线端点、PCB 封装焊盘映射、此前实际导出的 TEL 三处读取并核对，86 个命名网络的 437 个已接端点一致，另有 22 个明确 NC。原生“导入更新”的导出列有 147 个值、147 个通道 ID，以及 3 项可选规则动作。预览未列出新增、删去或改网的焊盘。[逐针对照](netlist-compare.json) · [紧凑版生成记录](compact-build.json) · [六层生成记录](bench-build.json)

## 复跑

在本说明所在目录运行。几何脚本需要 Python 3 和 Shapely 2，本次使用 2.1.2。网表脚本仅用标准库。

```sh
PROJECT=$(git rev-parse --show-toplevel)
git show b14b20f:hardware/mb05/native/Butterfly-MB05-PCB-Bench.epro2 > /tmp/mb05-old-conversion.epro2
python3 check.py "$PROJECT" --archive /tmp/mb05-old-conversion.epro2 --allow-mismatch --out /tmp/geometry-before.json
python3 check.py "$PROJECT" --out /tmp/geometry-after.json
python3 nets.py "$PROJECT" --out /tmp/conversion-nets.json
```

解析原生导出操作表可为最后一条命令增加 `--diff` 和原始 UTF-16 表路径。该脚本回读数据及计算几何；制造判断仍使用各目标编辑器、实际板厂条件及首板检查。
