"""Build the five-board handoff archive using the released BOM, CPL, CAM and checks."""

import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[3] / "verification/2026-12-06-pcba-supply"
UPLOAD = ("A06-R2-PCBA-CAM.zip", "A06-R2-BOM.csv", "A06-R2-CPL.csv")
REVIEW = ("order-guide.pdf", "A06-R2-Top-Stencil.zip", "orientation.csv", "assembly-top.svg",
          "parts-audit.csv", "release-check.json", "placement-stencil-check.json", "l2-boost-check.json")
NOTE = """A06-R2 六层台架主板 · 嘉立创五板首件
赵栩晗  2026-12-06

先读 02-review/order-guide.pdf。01-upload 内的三个文件分别上传到 PCB、BOM、坐标栏。
单板 67 种、130 件，六层、顶面单面贴装。L2 选 YSMC0315H-100MB（C41405942），使用新版顶面钢网。
U3、U10 按原型号申请代采或寄原厂连续带。U21 与 Y1 预计各需 5 颗，工单核对“使用”及分配库存。
02-review 的 parts-audit.csv 可按位号查阅五板净用量、各渠道快照、国内贴片查询网址。第三方库存随时间变化。
首件检查 L2 双端焊接和充电启动浪涌、方向件和 USB-C 外壳脚，再限流上电。

下单说明 https://github.com/xiaohantiko/bionic-butterfly/tree/main/hardware/mb05/a06-r2/pcba
取证与试验 https://github.com/xiaohantiko/bionic-butterfly/tree/main/verification/2026-12-06-pcba-supply
"""


def main():
    files = {"01-upload/" + name: (HERE / name).read_bytes() for name in UPLOAD}
    files.update({"02-review/" + name: (HERE / name).read_bytes() for name in REVIEW})
    for source in EVIDENCE.glob("*.json"):
        files["03-evidence/" + source.name] = source.read_bytes()
    for source in (EVIDENCE / "mainland").glob("*.webp"):
        files["03-evidence/mainland/" + source.name] = source.read_bytes()
    files["先读我.txt"] = NOTE.encode()
    output = HERE / "A06-R2-SMT-handoff.zip"
    with zipfile.ZipFile(output, "w") as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 6, 0, 0, 0))
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as archive:
        assert set(archive.namelist()) == set(files)
        assert archive.testzip() is None and all(archive.read(k) == v for k, v in files.items())


if __name__ == "__main__":
    main()
