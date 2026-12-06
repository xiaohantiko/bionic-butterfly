# A06-R2 六层台架主板

[嘉立创首件贴片资料](pcba/README.md)包含生产 BOM、坐标、钢网和单板顶视图。L2 已定大陆现货益嘉源 C41405942。首轮贴五块，U3、U10 先按原型号代采，U21 和 Y1 核对工单分配。

赵栩晗 · 四翼仿生蝴蝶 MB0.5 · 2026-12-06

**本版可将裸板制造包送交板厂 CAM 审核，工厂确认层叠和工艺后，可打样做台架验证。** A06-R2 沿用 A06-R1 的双舵机控制电路，R49 为 105 kΩ。这一版修订了过孔、器件焊盘、U10 附近走线和图板同步信息。整机带翼飞行及焊接后的功能需分别验证。[裸板制造包](Butterfly-MB05-A06-R2-Bare-PCB-CAM.zip) · [制板参数、层序和传感器装配注意事项](FABRICATION.md)

| 用途 | 对应文件 |
|---|---|
| 在嘉立创专业版打开八张原理图及六层 PCB | [A06-R2 嘉立创工程](Butterfly-MB05-PCB-Bench-A06-R2.epro2) |
| 查看修改前后 DRC、软件截图及测试数据 | [复测记录](../../../verification/2026-12-06-pcb-drc/README.md) · [对照报告 PDF](../../../verification/2026-12-06-pcb-drc/drc-comparison.pdf) |
| 修改布线、复查铜层或重新生成 Gerber | [KiCad 可编辑工程](Butterfly-MB05-PCB-Bench-A06-R2-KiCad.zip) · [源板 DRC](kicad-drc.json) |
| 核对 147 个器件的规格和更换 R49 的原因 | [本版沿用的 R1 完整 BOM](../a06-r1/bom.csv) · [低电量下的电压和双舵机波形](../../../verification/2026-12-06-a06-pwm/README.md) |

在嘉立创 EDA 专业版用「文件 → 导入 → 嘉立创 EDA（专业版）」将本页的 `.epro2` 导入新工程，打开工程树中的 **MB05 PCB**。在底部 DRC 面板点击「检查DRC」。在铺铜管理器重建全部六个铜区后，可再执行一次检查。发布版本在 4.1.126 的这两次检查均为 0 项，原版在同一版本软件和相同规则下为 229 项。独立逐针核对覆盖了 86 个网络、437 个已连接端点。裸板生产使用本页的已核对 Gerber 与钻孔 ZIP。[图板逐针核对](native-net-check.json) · [制造输出独立核对](../../../verification/2026-12-06-pcb-drc/cam/README.md)

## 从源文件重建嘉立创工程

在仓库根目录运行以下命令，需要 Python 3 和 unzip。脚本从 A06-R1 的原理图、正式 R2 KiCad 归档中的布线板及嘉立创 4.1.126 导出的 R1 同步预览恢复器件值、通道 ID 和板上几何。复核时，重建的嘉立创工程和原生回读记录均与正式文件逐字节相同。[生成脚本](build_eda.py) · [嘉立创同步预览 CSV](../../../verification/2026-12-06-pcb-drc/gui/r1-schematic-changes.csv) · [几何读回及文件哈希](native-readback.json)

```sh
board_dir=hardware/mb05/a06-r2
project=Butterfly-MB05-PCB-Bench-A06-R2
evidence=verification/2026-12-06-pcb-drc/gui/r1-schematic-changes.csv
build_dir=$(mktemp -d)
unzip -q "$board_dir/$project-KiCad.zip" -d "$build_dir"
python3 "$board_dir/build_eda.py" . "$build_dir/$project/Butterfly-MB05.kicad_pcb" "$build_dir/out" --eco "$evidence"
cmp "$board_dir/$project.epro2" "$build_dir/out/$project.epro2"
cmp "$board_dir/native-readback.json" "$build_dir/out/native-readback.json"
```

正式嘉立创工程的 SHA-256 为 `4c0df4151a266d41f9257835d504340d8e0f7a015781c68bcd51edc5c299e2a9`。
