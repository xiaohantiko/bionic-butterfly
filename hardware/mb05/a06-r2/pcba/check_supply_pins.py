"""Check the five sourcing decisions against the routed board, top copper and CPL."""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "verification/2026-12-06-pcb-drc/cam"))
from audit_cam import board_geometry, gerber, materials

EXPECTED_NETS = {
    "U3": ["GND", "BAT_RAW", "BAT_RAW", "GND", "GND", "5V", "BUCK_SW", "5V_PG"],
    "U10": ["BAT_RAW", "GND", "GND", "GND", "BAT_RAW", "VIO_PWM", "VIO_ADJ", "unconnected-(U10-NC-Pad8)"],
    "U21": ["BOOST_OUT", "CHG_EN", "CHG_PROG", "NTCBIAS", "CHG_NTC", "CHG_TIMER", "CHRG_N", "CHG_FBG", "CHG_FB", "PACK_P", "GND"],
    "L2": ["USB_PROTECTED", "CHG_SW"],
    "Y1": ["HSE_IN", "HSE_XTAL_OUT"],
    "R26": ["VIO_PWM", "VIO_ADJ"],
    "R27": ["VIO_ADJ", "GND"],
}
PARTS = {
    "U3": ("TPS62163DSGR", "C97534", 0),
    "U10": ("LT3008ITS8#TRMPBF", "C579988", 0),
    "U21": ("LTC4079EDD#PBF", "C580833", 270),
    "L2": ("YSMC0315H-100MB", "C41405942", 0),
    "Y1": ("ECS-80-12-30-JGN-TR", "C6548035", 0),
}


def rows(name):
    with (HERE / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    source, = HERE.parent.glob("*KiCad.zip")
    _, _, pads, _, _, _ = board_geometry(source, REPO)
    expected = {ref: {str(i): net for i, net in enumerate(nets, 1)}
                for ref, nets in EXPECTED_NETS.items()}
    expected["U3"]["EP"] = "GND"
    board = {ref: {} for ref in expected}
    for ref, pin, net, x, y in pads:
        if ref in board:
            board[ref][pin] = net
    assert board == expected
    cam = materials(HERE / "A06-R2-PCBA-CAM.zip")
    _, flashes, _ = gerber(cam["Butterfly-MB05-F_Cu.gbr"].decode())
    copper = {(p[0], p[1], net, x, y) for x, y, _, net, p in flashes if p}
    assert all(p in copper for p in pads if p[0] in expected)
    bom = {r.strip(): line for line in rows("A06-R2-BOM.csv") for r in line["Designator"].split(",")}
    placement = {row["Designator"]: row for row in rows("A06-R2-CPL.csv")}
    target = {row["Designator"]: row for row in rows("orientation.csv")}
    selected = {}
    for ref, (mpn, code, angle) in PARTS.items():
        line, pos, mark = bom[ref], placement[ref], target[ref]
        assert line["Comment"] == mpn and line["LCSC Part #"] == code
        assert pos["Layer"] == "Top" and float(pos["Rotation"]) == angle
        center = [float(pos[k]) for k in ("Mid X", "Mid Y")]
        assert center == [float(mark[k]) for k in ("Centre_X_mm", "Centre_Y_mm")]
        x, y = (float(mark[k]) for k in ("Pin_X_mm", "Pin_Y_mm"))
        assert (ref, mark["Pin"], mark["Net"], x, y) in copper
        selected[ref] = {"MPN": mpn, "code": code, "top_CPL_deg": angle,
                         "center_mm": center, "pin1_mm": [x, y], "pad_nets": board[ref]}
    print(json.dumps({"source": source.name, "result": "PASS", "parts": selected,
                      "checked_divider_nets": {r: board[r] for r in ("R26", "R27")}},
                     indent=2))


if __name__ == "__main__":
    main()
