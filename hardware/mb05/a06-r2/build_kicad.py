"""Rebuild the edited KiCad land patterns, board, refill, DRC and bare-board CAM from A06-R1."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "layout"))
from build_layout import entries, get, name, parse, serialize

REV = "Butterfly-MB05-PCB-Bench-A06-R2"
LGA = "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y"
DCU = "VSSOP-8_2.3x2mm_P0.5mm"
TS8 = "TSOT-23-8"
USB = "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"
LAYERS = "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"

def change_footprint(footprint, package):
    count = 0
    for pad in entries(footprint, "pad"):
        size = get(pad, "size")
        if package == USB:
            if name(pad[1]) not in {"A1", "B12", "A12", "B1"}:
                continue
            assert size[1:] == ["0.6", "1.15"]
            size[2] = "1.12"
        elif package == LGA:
            assert size[1:] in (["0.625", "0.35"], ["0.35", "0.625"])
            size[size.index("0.35")] = "0.34"
            pad.append(["solder_paste_margin", "-0.02"])
        else:
            if package == DCU:
                assert size[1:] == ["1.25", "0.35"]
                size[1:] = ["0.85", "0.3"]
                get(pad, "roundrect_rratio")[1] = "0.166667"
                row_x = 1.55
            else:
                assert package == TS8 and size[1:] == ["1.325", "0.5"]
                size[1:] = ["1.22", "0.40"]
                row_x = 1.31
            xy = get(pad, "at")
            xy[1] = str(-row_x if float(xy[1]) < 0 else row_x)
        count += 1
    return count

def edit_project(folder):
    path = folder / "Butterfly-MB05.kicad_pcb"
    board = parse(path.read_text())
    changes = Counter()
    for footprint in entries(board, "footprint"):
        package = name(footprint[1]).partition(":")[2]
        if package in (LGA, DCU, TS8, USB):
            changes[package] += change_footprint(footprint, package)
    assert changes == {LGA: 14, DCU: 32, TS8: 8, USB: 4}
    for package in changes:
        master = folder / "MB05.pretty" / (package + ".kicad_mod")
        data = parse(master.read_text())
        change_footprint(data, package)
        master.write_text(serialize(data) + "\n")

    count = 0
    for via in entries(board, "via"):
        if get(via, "drill")[1] == "0.25":
            assert get(via, "size")[1] == "0.55"
            get(via, "drill")[1] = "0.3"
            count += 1
    assert count == 196

    # Extend the U10.6 fan-out outward, preserving the connected 45-degree bends.
    points = {("166.7902", "130.148"), ("166.7902", "130.7527"),
              ("166.4172", "129.775"), ("164.0429", "133.5")}
    moved = Counter()
    for line in entries(board, "segment"):
        if name(get(line, "net")[1]) != "VIO_PWM" or name(get(line, "layer")[1]) != "F.Cu":
            continue
        for field in ("start", "end"):
            xy = get(line, field)
            key = tuple(xy[1:])
            if key in points:
                moved[key] += 1
                xy[1] = str(round(float(xy[1]) + 0.22, 4))
    assert set(moved) == points and all(n == 2 for n in moved.values())
    path.write_text(serialize(board) + "\n")

    project = folder / "Butterfly-MB05.kicad_pro"
    config = json.loads(project.read_text())
    for c in config["net_settings"]["classes"]:
        if c.get("via_drill") == 0.25:
            c["via_drill"] = 0.30
    rules = config["board"]["design_settings"]["rules"]
    rules.update(min_through_hole_diameter=0.30, min_hole_clearance=0.20,
                 solder_mask_to_copper_clearance=0.09)
    project.write_text(json.dumps(config, indent=2) + "\n")

def pack(src, files, target, prefix=""):
    with ZipFile(target, "w", compression=ZIP_DEFLATED, compresslevel=9) as z:
        for item in sorted(files):
            info = ZipInfo(prefix + item.relative_to(src).as_posix(), (2026, 12, 6, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            z.writestr(info, item.read_bytes())

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kicad-cli", default="kicad-cli")
    ap.add_argument("--output", type=Path, required=True, help="Path to a new output directory")
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = HERE.parent / "a06-r1" / "Butterfly-MB05-PCB-Bench-A06-R1-KiCad.zip"
    with TemporaryDirectory() as temp:
        work = Path(temp)
        with ZipFile(source) as z:
            members = z.namelist()
            z.extractall(work)
        folder = work / members[0].split("/")[0]
        edit_project(folder)
        board = folder / "Butterfly-MB05.kicad_pcb"
        def kicad(*params):
            subprocess.run([args.kicad_cli, "pcb", *params, str(board)], check=True)
        kicad("drc", "--refill-zones", "--save-board", "--schematic-parity", "--severity-all",
              "--format", "json", "--exit-code-violations", "--output", str(out / "kicad-drc.json"))
        files = [work / rel for rel in members if not rel.endswith("/")]
        pack(folder, files, out / (REV + "-KiCad.zip"), REV + "/")
        cam = work / "cam"
        cam.mkdir()
        kicad("export", "gerbers", "--check-zones", "--no-protel-ext", "--layers", LAYERS,
              "--output", str(cam))
        kicad("export", "drill", "--excellon-separate-th", "--excellon-units", "mm",
              "--excellon-zeros-format", "decimal", "--excellon-oval-format", "route",
              "--generate-report", "--report-path", str(out / "drill-report.txt"), "--output", str(cam))
        pack(cam, cam.glob("*"), out / "Butterfly-MB05-A06-R2-Bare-PCB-CAM.zip")

if __name__ == "__main__":
    main()
