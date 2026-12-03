"""Create the MB0.3 schematic review archive and sweep engineering bounds."""

from itertools import product
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "mainboard-v0.2"
sys.path.insert(0, str(BASE / "tools"))
import build_eda


SOURCES = {
    "connector": "https://gct.co/connector/usb4105",
    "input_limit": "https://www.ti.com/lit/ds/symlink/tps25200.pdf",
    "sense": "https://www.ti.com/lit/ds/symlink/tps3700.pdf",
    "reset": "https://www.ti.com/lit/ds/symlink/tps3808.pdf",
    "schmitt_gate": "https://www.ti.com/lit/ds/symlink/sn74lvc1g57.pdf",
    "latch": "https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf",
    "dual_and": "https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf",
    "and": "https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf",
    "low_current_charger": "https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4079.pdf",
    "boost_candidate": "https://www.ti.com/lit/ds/symlink/tps61040.pdf",
}


def schematic():
    design = json.loads((BASE / "design.json").read_text())
    design.update(title="Butterfly V3 MB0.3 - USB and inhibit schematic review",
                  revision="V3-MB-0.3", date="2026-11-17")
    design["sources"].extend(SOURCES.values())
    design["sheets"] += [
        {"id": "usb", "title": "05 USB-C PROTECTED INPUT (CHARGER CORE OPEN)"},
        {"id": "inhibit", "title": "06 FLIGHT POWER AND PWM INHIBIT"},
    ]
    components = {c["ref"]: c for c in design["components"]}

    def move(ref, pin, new_net, role=None):
        target = next(p for p in components[ref]["pins"] if p["number"] == str(pin))
        target["net"] = new_net
        if role is not None:
            target["type"] = role

    def add(ref, value, sheet, pins, footprint, note):
        if ref in components:
            raise ValueError(f"Reference already in use: {ref}")
        entry = {"ref": ref, "value": value, "sheet": sheet, "footprint_candidate": footprint,
                 "note": note,
                 "pins": [dict(number=str(n), name=name, net=net, type=role)
                          for n, name, net, role in pins]}
        components[ref] = entry
        design["components"].append(entry)

    def passive(ref, value, sheet, pos, neg, footprint="0603", note=""):
        add(ref, value, sheet, [(1, "1", pos, "Passive"), (2, "2", neg, "Passive")],
            footprint, note)

    # Existing U5 input remains physically separate until the load/rail study.
    move("U1", 25, "ACT_PWR_REQ")
    move("U1", 26, "ACT_SIG_REQ")
    move("U1", 21, "ARM_HOLD_REQ", "OUT")
    move("U1", 28, "ARM_CLK", "OUT")
    move("U1", 19, "FLIGHT_READY_N", "IN")
    move("U1", 2, "ACT_RAIL_OK", "IN")
    components["U5"]["note"] += " Interlock drives EN; ACT_IN still a separate bench input."
    components["U7"]["note"] += " OE also conditioned on ACT_V voltage and power enable."

    usb = "usb"
    receptacle = [
        ("A1", "GND", "GND"), ("A4", "VBUS", "VBUS_PORT"), ("A5", "CC1", "CC1"),
        ("A6", "DP1", None), ("A7", "DM1", None), ("A8", "SBU1", None),
        ("A9", "VBUS", "VBUS_PORT"), ("A12", "GND", "GND"),
        ("B1", "GND", "GND"), ("B4", "VBUS", "VBUS_PORT"), ("B5", "CC2", "CC2"),
        ("B6", "DP2", None), ("B7", "DM2", None), ("B8", "SBU2", None),
        ("B9", "VBUS", "VBUS_PORT"), ("B12", "GND", "GND"),
    ]
    add("J11", "GCT USB4105-GF-A", usb,
        [(n, name, net, "Passive") for n, name, net in receptacle]
        + [("SH", "Shell mounting tabs", "GND", "Passive")],
        "GCT 16-contact top mount. Verify actual shell pads, mechanical support and ESD layout.",
        "5V sink only. Socket-side VBUS goes independently to inhibit detector.")
    passive("R41", "5.1k 1%", usb, "CC1", "GND")
    passive("R42", "5.1k 1%", usb, "CC2", "GND")
    passive("C41", "1uF 25V X7R", usb, "VBUS_PORT", "GND")
    add("U11", "TPS25200DRVR", usb,
        [(1, "OUT", "USB_PROTECTED", "OUT"), (2, "ILIM", "USB_ILIM", "OUT"),
         (3, "FAULT_N", "USB_FAULT_N", "OUT"), (4, "EN", "USB_LIMIT_EN", "IN"),
         (5, "GND", "GND", "Passive"), (6, "IN", "VBUS_PORT", "IN"),
         ("EP", "PowerPAD", "GND", "Passive")],
        "WSON-6 DRV + EP",
        "270k limit resistor. Inrush, transient clamp and reverse-current fault review pending.")
    passive("R43", "270k 1%", usb, "USB_ILIM", "GND")
    passive("R44", "22k 1%", usb, "VBUS_PORT", "USB_LIMIT_EN")
    passive("R45", "10k 1%", usb, "USB_LIMIT_EN", "GND")
    passive("C42", "1uF 16V X7R", usb, "USB_PROTECTED", "GND")
    passive("R46", "47k 1%", usb, "USB_PROTECTED", "USB_FAULT_N")
    add("TP41", "USB protected input probe", usb, [(1, "V", "USB_PROTECTED", "Passive")],
        "Probe pad", "Open boundary. No charge core or battery connection in this archive.")
    add("TP42", "USB eFuse fault probe", usb, [(1, "FAULT_N", "USB_FAULT_N", "Passive")],
        "Probe pad", "Active low while pull-up supply is present.")

    lock = "inhibit"
    add("U12", "TPS3700DDCR", lock,
        [(1, "OUTA", "ACT_RAIL_OK", "OUT"), (2, "GND", "GND", "Passive"),
         (3, "INA+", "ACT_MON", "IN"), (4, "INB-", "USB_MON", "IN"),
         (5, "VDD", "3V3", "IN"), (6, "OUTB", "USB_ABSENT", "OUT")],
        "SOT-23-6 DDC, use DDC numbering",
        "A qualifies powered servo output. B pulls USB_ABSENT low when socket VBUS is present.")
    passive("R47", "68.1k 0.1%", lock, "VBUS_PORT", "USB_MON")
    passive("R48", "10k 0.1%", lock, "USB_MON", "GND")
    passive("R49", "127k 0.1%", lock, "ACT_V", "ACT_MON")
    passive("R50", "10k 0.1%", lock, "ACT_MON", "GND")
    passive("R51", "10k", lock, "3V3", "ACT_RAIL_OK")
    passive("R52", "10k", lock, "3V3", "USB_ABSENT")
    add("U13", "TPS3808G33DBVR", lock,
        [(1, "RESET_N", "FLIGHT_READY_N", "OUT"), (2, "GND", "GND", "Passive"),
         (3, "MR_N", "USB_ABSENT", "IN"), (4, "CT", None, "Passive"),
         (5, "SENSE", "3V3", "IN"), (6, "VDD", "3V3", "IN")],
        "SOT-23-6 DBV",
        "CT open gives nominal 20ms release delay. Separate from STM32 NRST.")
    passive("R53", "10k", lock, "3V3", "FLIGHT_READY_N")
    add("U14", "SN74LVC1G57DBVR", lock,
        [(1, "IN1", "FLIGHT_READY_N", "IN"), (2, "GND", "GND", "Passive"),
         (3, "IN0", "3V3", "IN"), (4, "Y", "LATCH_CLR_N", "OUT"),
         (5, "VCC", "3V3", "IN"), (6, "IN2", "ARM_HOLD_REQ", "IN")],
        "SOT-23-6 DBV",
        "With IN0 high, Y is Schmitt AND of IN1 and IN2; low clears latch.")
    add("U15", "SN74LVC1G74DCUR", lock,
        [(1, "CLK", "ARM_CLK", "IN"), (2, "D", "3V3", "IN"), (3, "Q_N", None, "OUT"),
         (4, "GND", "GND", "Passive"), (5, "Q", "ARM_LATCHED", "OUT"),
         (6, "CLR_N", "LATCH_CLR_N", "IN"), (7, "PRE_N", "3V3", "IN"),
         (8, "VCC", "3V3", "IN")],
        "VSSOP-8 DCU",
        "Q is pin 5. Only a new rising clock can arm after clear releases.")
    add("U16", "SN74LVC2G08DCUR", lock,
        [(1, "1A", "ARM_LATCHED", "IN"), (2, "1B", "ACT_PWR_REQ", "IN"),
         (3, "2Y", "ACT_SIG_PRE", "OUT"), (4, "GND", "GND", "Passive"),
         (5, "2A", "ARM_LATCHED", "IN"), (6, "2B", "ACT_SIG_REQ", "IN"),
         (7, "1Y", "ACT_PWR_EN", "OUT"), (8, "VCC", "3V3", "IN")],
        "VSSOP-8 DCU",
        "Dedicated gate output drives existing U5 EN.")
    for ref, a, b, out in [
        ("U17", "ACT_SIG_PRE", "ACT_PWR_EN", "ACT_SIG_POWERED"),
        ("U18", "ACT_SIG_POWERED", "ACT_RAIL_OK", "ACT_SIG_EN"),
    ]:
        add(ref, "SN74LVC1G08DBVR", lock,
            [(1, "A", a, "IN"), (2, "B", b, "IN"), (3, "GND", "GND", "Passive"),
             (4, "Y", out, "OUT"), (5, "VCC", "3V3", "IN")], "SOT-23-5 DBV",
            "Separate gated path for TXU0102 OE. Route ACT_RAIL_OK locally.")
    for ref, net in [("R54", "ARM_HOLD_REQ"), ("R55", "ARM_CLK"),
                     ("R56", "ACT_PWR_REQ"), ("R57", "ACT_SIG_REQ")]:
        passive(ref, "10k", lock, net, "GND", note="Default low on MCU reset.")
    # The inherited R12/R17 stay on the driven enables.
    for j in range(43, 50):
        passive(f"C{j}", "100nF 16V X7R", lock, "3V3", "GND", "0402",
                f"One bypass close to U{j - 31}.")
    return design


class Interlock:
    def __init__(self):
        self.latch = False
        self.last_clock = False
        self.ready_ms = 0

    def tick(self, *, usb, rail_ok, arm_hold, clock, power, signal, act_ok, dt_ms=1):
        delay_was_met = self.ready_ms >= 28
        if usb or not rail_ok:
            self.ready_ms = 0
        else:
            self.ready_ms += dt_ms
        ready = not usb and rail_ok and self.ready_ms >= 28
        if not ready or not arm_hold:
            self.latch = False
        elif delay_was_met and clock and not self.last_clock:
            self.latch = True
        self.last_clock = clock
        enabled = bool(ready and self.latch and power)
        return enabled, bool(enabled and self.latch and signal and act_ok)


def electrical_report(design):
    def pins(ref):
        return {p["number"]: p["net"] for p in next(
            c for c in design["components"] if c["ref"] == ref)["pins"]}

    def require(valid, reason):
        if not valid:
            raise RuntimeError(reason)

    require(pins("U1")["25"] != pins("U5")["5"] == pins("U16")["7"], "Power gate bypass")
    require(pins("U1")["26"] != pins("U7")["6"] == pins("U18")["4"], "PWM gate bypass")
    require(pins("U11")["6"] == "VBUS_PORT" and pins("U11")["1"] == "USB_PROTECTED",
            "Raw and protected input are conflated")
    require(pins("R41")["1"] != pins("R42")["1"], "CC pins must have independent Rd")
    require(pins("U12")["6"] == pins("U13")["3"] and pins("U14")["4"] == pins("U15")["6"],
            "USB inhibit must reach the asynchronous clear")

    def thresholds(top, bottom, lo_v, hi_v, bias):
        values = [threshold * (1 + rt / rb) + current * rt
                  for rt, rb, threshold, current in product(
                      [top * .995, top * 1.005], [bottom * .995, bottom * 1.005],
                      [lo_v, hi_v], [-bias, bias])]
        return [min(values), max(values)]

    usb_rise = thresholds(68_100, 10_000, .396, .404, 15e-9)
    usb_fall = thresholds(68_100, 10_000, .387, .400, 15e-9)
    act_rise = thresholds(127_000, 10_000, .396, .404, 25e-9)
    act_fall = thresholds(127_000, 10_000, .387, .400, 25e-9)
    # Data sheet Eq. (1): exponents apply to R in kohms, at the 1% resistor limits.
    ilim = [97399 / (270 * 1.01)**1.015 - 30, 98322 / 270**1.003,
            96754 / (270 * .99)**.985 + 30]
    en_min = 4.75 * (10 * .99) / (22 * 1.01 + 10 * .99)
    en_at_20_max = 20 * (10 * 1.01) / (22 * .99 + 10 * 1.01)
    require(usb_rise[1] < 4.75 and act_rise[1] < 6.0, "Divider margin")
    require(ilim[-1] < 450 and en_at_20_max < 6.5 and en_min > 1.2, "USB paper limits")

    count = 0
    for usb, rail, hold, power, sig, act_good in product((False, True), repeat=6):
        gate = Interlock()
        gate.tick(usb=usb, rail_ok=rail, arm_hold=hold, clock=False, power=power,
                  signal=sig, act_ok=act_good, dt_ms=28)
        result = gate.tick(usb=usb, rail_ok=rail, arm_hold=hold, clock=True, power=power,
                           signal=sig, act_ok=act_good)
        expected = not usb and rail and hold and power
        require(result == (expected, expected and sig and act_good), "Gating truth table")
        count += 1
    gate = Interlock()
    sequence = [
        ("boot resetting",       False, True,  True,  False, True,  True,  1,  (False, False)),
        ("clock at release must wait", False, True, True, True, True, True, 27, (False, False)),
        ("stale clock at ready", False, True,  True,  True,  True,  True,  30, (False, False)),
        ("clock low",            False, True,  True,  False, True,  False, 1,  (False, False)),
        ("power before PWM",     False, True,  True,  True,  True,  False, 1,  (True, False)),
        ("power settled",        False, True,  True,  True,  True,  True,  1,  (True, True)),
        ("USB while armed",      True,  True,  True,  True,  True,  True,  1,  (False, False)),
        ("USB release stale",    False, True,  True,  True,  True,  True,  30, (False, False)),
        ("fresh low",            False, True,  True,  False, True,  True,  1,  (False, False)),
        ("fresh arm",            False, True,  True,  True,  True,  True,  1,  (True, True)),
        ("power request drops", False, True,  True,  True,  False, True,  1,  (False, False)),
        ("servo rail collapses", False, True,  True,  True,  True,  False, 1,  (True, False)),
        ("logic rail low",       False, False, True,  True,  True,  False, 1,  (False, False)),
        ("logic rail restarts",  False, True,  True,  True,  True,  True,  30, (False, False)),
        ("loss holds CLR low",   False, True,  False, False, True,  True,  1,  (False, False)),
    ]
    for label, usb, logic_ok, hold, clk, power, act_ok, dt, expected in sequence:
        actual = gate.tick(usb=usb, rail_ok=logic_ok, arm_hold=hold, clock=clk, power=power,
                           signal=True, act_ok=act_ok, dt_ms=dt)
        require(actual == expected, label)
    return {
        "scope": "Connection readback, datasheet-based arithmetic and Boolean timing; hardware and full charger open.",
        "usb_det_rise_v": usb_rise, "usb_det_fall_v": usb_fall,
        "act_pg_rise_v": act_rise, "act_pg_fall_v": act_fall,
        "efuse_static_limit_mA_min_typ_max_estimate": ilim,
        "efuse_en_v_at_4p75_min": en_min, "efuse_en_v_at_20_max": en_at_20_max,
        "bor_nominal_v": 3.07, "reset_release_typ_ms": 20,
        "corner_note": "Divider 0.5% combined allowances; eFuse steady-current formula only; not surge/charging approval.",
        "logic_truth_table_states": count, "timing_checkpoints": [row[0] for row in sequence],
        "actual_hardware_data": None, "manufacturing_release": False,
    }


def main():
    design = schematic()
    report = electrical_report(design)
    path = HERE / "design.json"
    path.write_text(json.dumps(design, ensure_ascii=False, indent=2) + "\n")
    (HERE / "electrical-checks.json").write_text(json.dumps(report, indent=2) + "\n")
    build_eda.PROJECT = "Butterfly-V3-MB0.3-usb-interlock-review"
    build_eda.NAMESPACE = "butterfly-mb03-usb-interlock-20261117:"
    sys.argv = ["build_eda", "--input", str(path), "--output-dir", str(HERE / "eda")]
    build_eda.main()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
