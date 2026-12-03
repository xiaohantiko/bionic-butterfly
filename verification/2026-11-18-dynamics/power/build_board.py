"""Generate the MB0.4 review schematic and read back its native records."""

import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2] / "output/butterfly-v3-flight"
sys.path.insert(0, str(PROJECT / "mainboard-v0.2/tools"))
import build_eda


def main():
    source = PROJECT / "mainboard-v0.3/design.json"
    original = json.loads(source.read_text())
    design = copy.deepcopy(original)
    design.update(revision="V3-MB-0.4", title="Butterfly V3 MB0.4 - sticky PWM permit review", date="2026-11-18")
    items = {item["ref"]: item for item in design["components"]}

    def pin(ref, number):
        return next(row for row in items[ref]["pins"] if row["number"] == str(number))

    def clone(source_ref, target_ref, nets, note):
        assert target_ref not in items
        item = copy.deepcopy(items[source_ref])
        item.update(ref=target_ref, note=note)
        for terminal in item["pins"]:
            terminal["net"] = nets[terminal["number"]]
        items[target_ref] = item
        design["components"].append(item)

    assert pin("U1", 41)["name"] == "PB5" and pin("U1", 41)["net"] is None
    assert pin("U1", 33)["name"] == "PA12" and pin("U1", 33)["net"] is None
    pin("U1", 41).update(net="PWM_ARM_CLK", type="OUT")
    pin("U1", 33).update(net="ACT_SIG_EN", type="IN")
    assert pin("U18", 4)["net"] == pin("U7", 6)["net"] == "ACT_SIG_EN"
    pin("U18", 4)["net"] = "PWM_CLR_N"
    items["U18"]["note"] = "Active low asynchronous clear of U19 when ACT_RAIL_OK or output permission falls."
    items["U7"]["note"] += " MB0.4: U19 Q drives OE; PA12 reads this same logic level."
    clone("U15", "U19", {"1":"PWM_ARM_CLK", "2":"3V3", "3":None, "4":"GND",
                          "5":"ACT_SIG_EN", "6":"PWM_CLR_N", "7":"3V3", "8":"3V3"},
          "Sticky PWM permit. Active-low clear wins. No re-enable on power-good return until a new clock edge.")
    clone("R55", "R58", {"1":"PWM_ARM_CLK", "2":"GND"}, "Default secondary clock low during MCU reset.")
    clone("C49", "C50", {"1":"3V3", "2":"GND"}, "U19 local bypass.")
    build_eda.PROJECT = "Butterfly-V3-MB0.4-sticky-PWM-review"
    build_eda.NAMESPACE = "butterfly-v3-mb04-pwm-rearm-20261118:"
    dest = HERE / "board"
    dest.mkdir(exist_ok=True)
    definition = dest / "design.json"
    definition.write_text(json.dumps(design, indent=2, ensure_ascii=False) + "\n")
    design = build_eda.load_design(definition)
    review_file = dest / (build_eda.PROJECT + ".epro2")
    records = build_eda.build_documents(design)
    stamp = int(datetime(2026, 11, 18, tzinfo=timezone.utc).timestamp()) * 1000
    documents, count = re.subn(r'"updateTime":\d+,"version":"\d+"',
                              f'"updateTime":{stamp},"version":"{stamp}"', build_eda.serialize(records))
    assert count == len(records)
    metadata = {"title":build_eda.PROJECT, "cbb_project":False, "editorVersion":"3.2.186",
                "introduction":design["title"], "tags":'["Butterfly V3","Schematic draft"]',
                "description":"Review only. No PCB, manufacturing release, native ERC or verified charger."}
    with zipfile.ZipFile(review_file, "w") as archive:
        for filename, data in (("project2.json", json.dumps(metadata,indent=2)+"\n"),
                               (build_eda.PROJECT+".epru", documents)):
            info = zipfile.ZipInfo(filename, date_time=(2026,11,18,0,0,0))
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    report = build_eda.validate_native(review_file, design)
    members = report["networkMembers"]
    expected = {"PWM_ARM_CLK":{"U1.41", "U19.1", "R58.1"}, "PWM_CLR_N":{"U18.4", "U19.6"},
                "ACT_SIG_EN":{"U1.33", "U19.5", "U7.6", "R17.1"}}
    for net, terminals in expected.items():
        assert set(members[net]) == terminals, (net, members[net])
    report["baseline_design_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    report["description"] = "Offline geometric readback only. ACT_IN separate; USB charge core still absent."
    (dest / "netlist-readback.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n")
    print(report["status"], report["components"], report["pins"], report["namedNets"])


if __name__ == "__main__":
    main()
