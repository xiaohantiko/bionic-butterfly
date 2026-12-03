#!/usr/bin/env python3
"""Build a self-contained, SCHEMATIC-ONLY LCEDA Pro V3 review project.

Usage: python3 tools/build_eda.py [--input design.json] [--output-dir eda]

No app, network, library database or third-party package is required. This script
uses the public V3 container structure plus record forms observed in the actual
V1 v3.2.186 export: WIRE + LINE(lineGroup) + ATTR(NET), and pin-scoped
ATTR(NO_CONNECT). It does not claim successful native import, ERC, PCB approval,
physical footprint verification, or manufacturing readiness.

References examined during implementation:
  ../../../../butterfly-v1/engineering/interface-package/generate_interfaces.py
  ../../../../butterfly-v1/engineering/interface-package/repair_native_interfaces.py
  ../../../../butterfly-v1/engineering/interface-package/merge_into_export.py
  ../../../../butterfly-v1/eda/Butterfly-V1-flight-layout-draft.epro2
  https://prodocs.lceda.cn/cn/format/index/

Input schema: {title, sheets:[{id,title}], components:[{ref,value,sheet,
pins:[{number,name,net,type}],footprint_candidate,note}], sources:[]}. A null net
is an intentional no-connect, never a string named 'NC'. Footprint candidates
are informational text only; no footprints or PCB documents are synthesized.
"""
import argparse
from collections import Counter, defaultdict
import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import textwrap
import zipfile

BASE = Path(__file__).resolve().parent.parent
PROJECT = "Butterfly-V3-MB0.2-review-draft"
NAMESPACE = "butterfly-v3-mb02-schematic-only-20260908:"
PIN_TYPES = {
    "passive": "Passive", "in": "IN", "input": "IN", "power_in": "IN",
    "power input": "IN", "out": "OUT", "output": "OUT", "power_out": "OUT",
    "power output": "OUT", "bi": "BI", "bidir": "BI", "bidirectional": "BI",
    "io": "BI", "i/o": "BI", "undefined": "Undefined", "unknown": "Undefined",
}


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def uid(key):
    return hashlib.sha256((NAMESPACE + str(key)).encode("utf-8")).hexdigest()[:32]


def normalize_pin_type(value):
    key = str(value or "Undefined").strip().lower()
    if key not in PIN_TYPES:
        raise ValueError("Unsupported pin type %r; use Passive, IN, OUT, BI or Undefined" % value)
    return PIN_TYPES[key]


def load_design(path):
    design = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(design.get("title"), str) and design["title"].strip(), "Missing title"
    assert isinstance(design.get("sheets"), list) and design["sheets"], "Missing sheets"
    sheet_ids = [str(s["id"]) for s in design["sheets"]]
    assert len(sheet_ids) == len(set(sheet_ids)), "Duplicate sheet id"
    refs = set()
    assert isinstance(design.get("components"), list) and design["components"], "Missing components"
    for comp in design["components"]:
        ref = comp["ref"]
        assert isinstance(ref, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", ref), "Invalid ref: %r" % ref
        assert ref not in refs, "Duplicate ref: " + ref
        refs.add(ref)
        assert str(comp["sheet"]) in sheet_ids, "Unknown sheet for " + ref
        assert isinstance(comp["value"], str), "Missing component value: " + ref
        assert isinstance(comp["pins"], list) and comp["pins"], "No pins: " + ref
        numbers = []
        for pin in comp["pins"]:
            assert str(pin["number"]), "Empty pin number: " + ref
            numbers.append(str(pin["number"]))
            assert isinstance(pin["name"], str), "Missing pin name: " + ref
            assert "net" in pin, "Missing net (use null for explicit NC): " + ref
            assert pin["net"] is None or (isinstance(pin["net"], str) and pin["net"].strip()), "Invalid net: " + ref
            if pin["net"] is not None:
                assert not any(c in pin["net"] for c in "\r\n\t"), "Control character in net"
            normalize_pin_type(pin.get("type"))
        assert len(numbers) == len(set(numbers)), "Duplicate pin number: " + ref
    return design


class Document:
    def __init__(self, kind, key):
        self.kind, self.uuid, self.rows = kind, uid("doc:" + key), []

    def add(self, kind, key, data):
        rid = uid(self.uuid + ":" + key) if key not in ("CANVAS", "META") else key
        self.rows.append((kind, rid, data))
        return rid

    def attr(self, key, value, parent="", part=None, x=None, y=None,
             visible=False, size=10, align="LEFT_BOTTOM", tag=None):
        data = dict(groupId="", locked=False, zIndex=len(self.rows) + 1,
                    parentId=parent, key=key, value=value, keyVisible=False,
                    valueVisible=visible, x=x, y=y, rotation=0, color=None,
                    fillColor=None, fontFamily="Arial" if visible else None,
                    fontSize=size if visible else None, strikeout=False,
                    underline=False, italic=False, fontWeight=False,
                    align=align, version="2.0")
        if part is not None:
            data["partId"] = part
        return self.add("ATTR", tag or ("attr:%s:%s:%s" % (parent, part, key)), data)

    def text(self, key, value, x, y, size=10, bold=False, color="#414B57"):
        return self.add("TEXT", key, dict(x=x, y=y, rotation=0, color=color,
                        fontFamily="Arial", fontSize=size, fontWeight=bold,
                        italic=False, underline=False, align="LEFT_BOTTOM",
                        value=value, fillColor=None, zIndex=len(self.rows) + 1))


def symbol_geometry(comp):
    count = len(comp["pins"])
    rows = math.ceil(count / 2) if count > 6 else count
    # Pin names stay inside a generous rectangle; net labels live outside it.
    max_name = max(len(p["name"]) for p in comp["pins"])
    half_width = max(90, 7 * max_name + 30) if count > 6 else max(90, 4 * max_name + 30)
    half_height = max(35, (rows - 1) * 12 + 25)
    positions = []
    for i, pin in enumerate(comp["pins"]):
        right = count > 6 and i >= rows
        row = i - rows if right else i
        positions.append((half_width + 20 if right else -half_width - 20,
                          (rows - 1) * 12 - row * 24, right))
    max_net = max((len(p["net"]) for p in comp["pins"] if p["net"] is not None), default=2)
    stub = max(160, max_net * 7 + 22)
    note_lines = textwrap.wrap(str(comp.get("note", "")), width=76)[:8]
    # Original full note is also retained as a hidden device/instance attribute.
    block_width = max(620, 2 * (half_width + 20 + stub) + 70)
    block_height = 2 * half_height + 110 + 14 * len(note_lines)
    return half_width, half_height, positions, stub, block_width, block_height, note_lines


def make_symbol(comp):
    ref = comp["ref"]
    symbol = Document("SYMBOL", "symbol:" + ref)
    title = "BFV3_" + ref
    part = title + ".1"
    hw, hh, positions, _, _, _, _ = symbol_geometry(comp)
    symbol.add("CANVAS", "CANVAS", dict(originX=0, originY=0))
    # PART ids are identifiers, not document UUIDs; keep them readable like V1.
    symbol.rows.append(("PART", part, dict(BBOX=[-hw-24, -hh-5, hw+24, hh+5], title=part)))
    symbol.attr("Symbol", title, part=part)
    symbol.attr("Designator", ref, part=part)
    symbol.attr("Name", comp["value"], part=part)
    symbol.add("RECT", "body", dict(partId=part, groupId="", locked=False,
               zIndex=len(symbol.rows)+1, dotX1=-hw, dotY1=-hh, dotX2=hw,
               dotY2=hh, radiusX=0, radiusY=0, rotation=0, strokeColor=None,
               strokeStyle="SOLID", fillColor=None, strokeWidth=1, fillStyle=None))
    for pin, (x, y, right) in zip(comp["pins"], positions):
        number = str(pin["number"])
        pid = symbol.add("PIN", "pin:" + number, dict(partId=part, groupId="",
                         locked=False, zIndex=len(symbol.rows)+1, display=True,
                         x=x, y=y, length=20, rotation=180 if right else 0,
                         color=None, pinShape="NONE"))
        symbol.attr("Pin Name", pin["name"], pid, part, x-24 if right else x+24,
                    y, True, 9, "RIGHT_MIDDLE" if right else "LEFT_MIDDLE")
        symbol.attr("Pin Number", number, pid, part, x-10 if right else x+10,
                    y+5, True, 8, "CENTER_BOTTOM")
        symbol.attr("Pin Type", normalize_pin_type(pin.get("type")), pid, part)
        symbol.attr("Source Pin Type", str(pin.get("type", "Undefined")), pid, part)
    symbol.add("META", "META", dict(title=title, description="Schematic review symbol; no verified footprint.",
               tags=["Butterfly V3", "Schematic draft"], docType=2, source=""))
    device = Document("DEVICE", "device:" + ref)
    attrs = dict(Name=comp["value"], Designator=ref, Symbol=symbol.uuid,
                 Description=str(comp.get("note", "")))
    attrs.update({"Add into BOM": "no", "Convert to PCB": "no",
                  "Footprint Candidate": str(comp.get("footprint_candidate", "")),
                  "Qualification": "SCHEMATIC_ONLY_NOT_MANUFACTURING_RELEASE"})
    device.add("META", "META", dict(title=title + "_DEVICE", tags=["Butterfly V3", "Schematic only"],
               source="", images=[], attributes=attrs))
    return symbol, device, part


def add_instance(page, comp, symbol, device, part, cx, cy):
    ref = comp["ref"]
    hw, hh, positions, stub, bw, bh, note_lines = symbol_geometry(comp)
    cid = page.add("COMPONENT", "component:" + ref, dict(partId=part, x=cx, y=cy,
                   rotation=0, isMirror=False, attrs={}, locked=False,
                   groupId="", zIndex=len(page.rows)+1))
    values = {"Symbol": symbol.uuid, "Device": device.uuid, "Designator": ref,
              "Name": comp["value"], "Value": comp["value"], "Unique ID": uid("instance:" + ref),
              "Add into BOM": "no", "Convert to PCB": "no", "Reuse Block": "",
              "Group ID": "", "Channel ID": "", "Description": str(comp.get("note", "")),
              "Footprint Candidate": str(comp.get("footprint_candidate", "")),
              "Qualification": "SCHEMATIC_ONLY_NOT_MANUFACTURING_RELEASE"}
    for key, value in values.items():
        visible = key in ("Designator", "Name")
        page.attr(key, value, cid, x=cx-hw if visible else None,
                  y=cy+hh+(31 if key=="Designator" else 13) if visible else None,
                  visible=visible, size=12 if key=="Designator" else 10)
    for pin, (dx, dy, right) in zip(comp["pins"], positions):
        number = str(pin["number"])
        px, py = cx+dx, cy+dy
        pid = uid(symbol.uuid + ":pin:" + number)
        if pin["net"] is None:
            # This is the native v3.2.186 electrical NC attribute, not a text X.
            page.add("ATTR", "nc:%s:%s" % (ref, number), dict(parentId=cid+"-"+pid,
                     key="NO_CONNECT", x=px, y=py, value="yes", zIndex=len(page.rows)+1))
            continue
        endx = px + (stub if right else -stub)
        wid = page.add("WIRE", "wire:%s:%s" % (ref, number), dict(zIndex=len(page.rows)+1))
        page.add("LINE", "line:%s:%s" % (ref, number), dict(fillColor=None, fillStyle=None,
                 strokeColor=None, strokeStyle=None, strokeWidth=None,
                 startX=px, startY=py, endX=endx, endY=py, lineGroup=wid))
        page.attr("Relevance", "[]", wid)
        # NET on the WIRE is the actual electrical network name. A TEXT record
        # would only draw a label and is deliberately not used for this purpose.
        page.attr("NET", pin["net"], wid, x=endx-2 if right else endx+2,
                  y=py+4, visible=True, size=9,
                  align="RIGHT_BOTTOM" if right else "LEFT_BOTTOM")
    for i, line in enumerate(note_lines):
        page.text("note:%s:%d" % (ref, i), line, cx-hw-stub, cy-hh-24-i*14, size=9)


def build_documents(design):
    docs, libraries = [], {}
    for comp in design["components"]:
        symbol, device, part = make_symbol(comp)
        docs.extend((symbol, device))
        libraries[comp["ref"]] = (symbol, device, part)
    board = Document("BOARD", "board")
    board.add("META", "META", dict(title=PROJECT, zIndex=1))
    sch = Document("SCH", "schematic")
    sch.add("META", "META", dict(title=design["title"], source="", board=board.uuid, zIndex=1))
    docs.extend((board, sch))
    for index, sheet in enumerate(design["sheets"], 1):
        sheet_id = str(sheet["id"])
        page = Document("SCH_PAGE", "sheet:" + sheet_id)
        page.add("CANVAS", "CANVAS", dict(originX=0, originY=0))
        page.text("title", sheet_id + " | " + sheet["title"], 0, 90, size=22, bold=True, color="#153A60")
        page.text("status", "SCHEMATIC DRAFT | NO PCB / NO FOOTPRINTS | NOT MANUFACTURING RELEASE", 0, 60, size=12, color="#9D331F")
        page.text("wiring", "Electrical labels: native WIRE / ATTR(NET). NC: native pin NO_CONNECT=yes.", 0, 37, size=10)
        comps = [c for c in design["components"] if str(c["sheet"]) == sheet_id]
        widths = [symbol_geometry(c)[4] for c in comps]
        column_width = max(widths, default=700)
        y_top = -60
        for start in range(0, len(comps), 2):
            pair = comps[start:start+2]
            max_height = max(symbol_geometry(c)[5] for c in pair)
            for column, comp in enumerate(pair):
                hh = symbol_geometry(comp)[1]
                cx, cy = column*column_width+column_width/2, y_top-hh-35
                add_instance(page, comp, *libraries[comp["ref"]], cx, cy)
            y_top -= max_height+65
        page.add("META", "META", dict(title=sheet_id+"_"+sheet["title"], schematic=sch.uuid,
                   source="", zIndex=index, description="Input sheet id: " + sheet_id))
        docs.append(page)
    return docs


def serialize(docs):
    now = int(datetime.datetime.now(datetime.timezone.utc).timestamp()*1000)
    lines = []
    for doc in docs:
        head = dict(docType=doc.kind, client="bfv3schematic20260908", uuid=doc.uuid,
                    updateTime=now, version=str(now), editVersion="3.2.186", user={"uuid": doc.uuid})
        lines.append(compact({"type":"DOCHEAD", "ticket":len(doc.rows)+1})+"||"+compact(head)+"|")
        for ticket, (kind, rid, data) in enumerate(doc.rows, 1):
            lines.append(compact(dict(type=kind, ticket=ticket, id=rid))+"||"+compact(data)+"|")
    return "\n".join(lines)+"\n"


def parse_archive(path):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None, "ZIP CRC failure"
        assert set(archive.namelist()) == {"project2.json", PROJECT+".epru"}, "Unexpected ZIP layout"
        metadata = json.loads(archive.read("project2.json"))
        raw = archive.read(PROJECT+".epru").decode("utf-8")
    docs, current = {}, None
    for lineno, line in enumerate(raw.splitlines(), 1):
        assert line.endswith("|"), "Missing record terminator at %d" % lineno
        envelope_raw, payload_raw = line[:-1].split("||", 1)
        envelope, payload = json.loads(envelope_raw), json.loads(payload_raw)
        if envelope["type"] == "DOCHEAD":
            assert payload["uuid"] not in docs, "Duplicate document UUID"
            current = {"head":payload, "rows":{}, "records":[]}
            docs[payload["uuid"]] = current
        else:
            assert current is not None, "Record before DOCHEAD"
            key = (envelope["type"], envelope["id"])
            assert key not in current["rows"], "Duplicate record id/type"
            current["rows"][key] = payload
            current["records"].append((envelope, payload))
    return metadata, docs, len(raw.splitlines())


def attrs_of(doc, parent):
    pairs = [(p["key"], p["value"]) for e,p in doc["records"]
             if e["type"] == "ATTR" and p.get("parentId", "") == parent]
    assert len(pairs) == len(dict(pairs)), "Duplicate attribute key on " + str(parent)
    return dict(pairs)


def point_on_segment(x, y, line):
    ax, ay, bx, by = line["startX"], line["startY"], line["endX"], line["endY"]
    return ((x-ax)*(by-ay) == (y-ay)*(bx-ax)
            and min(ax,bx) <= x <= max(ax,bx) and min(ay,by) <= y <= max(ay,by))


def validate_native(path, design):
    """Read back only serialized native records; independently derive pin nets."""
    metadata, docs, record_count = parse_archive(path)
    kinds = Counter(d["head"]["docType"] for d in docs.values())
    assert not any(k in kinds for k in ("PCB", "FOOTPRINT", "BLOB")), "Unexpected PCB/footprint document"
    expected = {c["ref"]: c for c in design["components"]}
    expected_kinds = {"SYMBOL":len(expected), "DEVICE":len(expected), "BOARD":1,
                      "SCH":1, "SCH_PAGE":len(design["sheets"])}
    assert dict(kinds) == expected_kinds, "Wrong document inventory"
    board_id = next(k for k,d in docs.items() if d["head"]["docType"] == "BOARD")
    sch_id = next(k for k,d in docs.items() if d["head"]["docType"] == "SCH")
    assert docs[sch_id]["rows"][("META","META")]["board"] == board_id
    actual, pins_checked, nc_count, net_count = {}, 0, 0, 0
    net_members = defaultdict(list)
    for page_id, page in docs.items():
        if page["head"]["docType"] != "SCH_PAGE":
            continue
        assert page["rows"][("META", "META")]["schematic"] == sch_id
        lines = [(e["id"],p) for e,p in page["records"] if e["type"] == "LINE"]
        wires = {e["id"]:p for e,p in page["records"] if e["type"] == "WIRE"}
        # Every electrical segment has a real WIRE parent and exactly one NET.
        assert len(lines) == len(wires), "Expected one simple segment per wire"
        for _, line in lines:
            assert line["lineGroup"] in wires, "Dangling lineGroup"
            assert line["startY"] == line["endY"] and line["startX"] != line["endX"], "Non-simple wire stub"
            wa = attrs_of(page, line["lineGroup"])
            assert wa.get("NET"), "Wire without electrical NET attribute"
            assert wa.get("Relevance") == "[]", "Unexpected wire relevance"
        # A label-only pin comparison can miss two stubs touching at their far
        # ends. All generated stubs are horizontal, so segment overlap is exact.
        for i, (_, first) in enumerate(lines):
            for _, second in lines[i+1:]:
                if first["startY"] != second["startY"]:
                    continue
                first_min, first_max = sorted((first["startX"], first["endX"]))
                second_min, second_max = sorted((second["startX"], second["endX"]))
                assert max(first_min,second_min) > min(first_max,second_max), "Unintended wire-stub intersection"
        used_wires, used_ncs = set(), set()
        for envelope, instance in page["records"]:
            if envelope["type"] != "COMPONENT":
                continue
            cid = envelope["id"]
            ca = attrs_of(page, cid)
            ref = ca["Designator"]
            assert ref in expected and ref not in actual, "Unexpected/duplicate component " + ref
            comp = expected[ref]
            assert page_id == uid("doc:sheet:"+str(comp["sheet"])), "Component on wrong sheet"
            assert ca["Value"] == comp["value"] and ca["Name"] == comp["value"]
            assert ca["Convert to PCB"] == "no" and ca["Add into BOM"] == "no"
            assert "Footprint" not in ca, "A candidate was incorrectly treated as a footprint"
            footprint_note = str(comp.get("footprint_candidate", ""))
            assert ca["Footprint Candidate"] == footprint_note, "Candidate lost at component " + ref
            symbol, device = docs[ca["Symbol"]], docs[ca["Device"]]
            assert symbol["head"]["docType"] == "SYMBOL" and device["head"]["docType"] == "DEVICE"
            da = device["rows"][("META","META")]["attributes"]
            assert da["Symbol"] == ca["Symbol"] and da["Convert to PCB"] == "no"
            assert "Footprint" not in da
            assert da["Footprint Candidate"] == footprint_note, "Candidate lost at device " + ref
            assert attrs_of(symbol, "").get("Symbol"), "Missing root Symbol attribute"
            part = symbol["rows"][("PART",instance["partId"])]
            bbox = part["BBOX"]
            assert bbox[0] <= bbox[2] and bbox[1] <= bbox[3], "Invalid BBOX ordering"
            assert instance["rotation"] == 0 and instance["isMirror"] is False
            expected_pins = {str(p["number"]):p for p in comp["pins"]}
            derived = {}
            for pe, pin in symbol["records"]:
                if pe["type"] != "PIN":
                    continue
                assert pin["partId"] == instance["partId"]
                assert bbox[0] <= pin["x"] <= bbox[2] and bbox[1] <= pin["y"] <= bbox[3]
                pa = attrs_of(symbol, pe["id"])
                number = str(pa["Pin Number"])
                assert number in expected_pins and number not in derived
                source_pin = expected_pins[number]
                assert pa["Pin Name"] == source_pin["name"]
                assert pa["Pin Type"] == normalize_pin_type(source_pin.get("type"))
                px, py = instance["x"]+pin["x"], instance["y"]+pin["y"]
                touching = [(lid,line) for lid,line in lines if point_on_segment(px,py,line)]
                ncs = [(e,p) for e,p in page["records"] if e["type"] == "ATTR"
                       and p.get("key") == "NO_CONNECT" and p.get("parentId") == cid+"-"+pe["id"]]
                if source_pin["net"] is None:
                    assert len(ncs) == 1 and not touching, "NC missing or wired: " + ref+"."+number
                    e, marker = ncs[0]
                    assert marker["value"] == "yes" and [marker["x"],marker["y"]] == [px,py]
                    used_ncs.add(e["id"])
                    result_net = None
                    nc_count += 1
                else:
                    assert len(touching) == 1 and not ncs, "Missing/multiple pin connection: " + ref+"."+number
                    wire = touching[0][1]["lineGroup"]
                    assert wire not in used_wires, "Unintended multi-pin wire stub"
                    used_wires.add(wire)
                    result_net = attrs_of(page,wire)["NET"]
                    assert result_net == source_pin["net"], "Pin-net mismatch: " + ref+"."+number
                    net_members[result_net].append(ref+"."+number)
                    net_count += 1
                derived[number] = dict(name=pa["Pin Name"], net=result_net,
                                       pinType=pa["Pin Type"], endpoint=[px,py])
                pins_checked += 1
            assert set(derived) == set(expected_pins), "Incomplete symbol pins: " + ref
            actual[ref] = dict(sheet=str(comp["sheet"]), value=comp["value"], pins=derived)
        all_ncs = {e["id"] for e,p in page["records"] if e["type"] == "ATTR" and p.get("key") == "NO_CONNECT"}
        assert used_wires == set(wires), "Orphan wire"
        assert used_ncs == all_ncs, "Orphan NC marker"
    assert set(actual) == set(expected), "Component inventory mismatch"
    return dict(status="NATIVE_RECORD_PIN_NET_CHECKS_PASS", project=metadata["title"],
                nativeAppImportVerified=False, exportedNetlistVerified=False, ercRun=False,
                pcbGenerated=False, footprintsGenerated=False, manufacturingRelease=False,
                outputSha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                documentCounts=dict(kinds), records=record_count, components=len(actual),
                pins=pins_checked, connectedPins=net_count, explicitNC=nc_count,
                namedNets=len(net_members), networkMembers=dict(sorted(net_members.items())),
                componentPinReview=actual,
                checks=["ZIP CRC and root entries", "Every record pipe-terminated",
                        "Unique document IDs and local record IDs", "BOARD/SCH/PAGE links",
                        "Self-contained symbol/device resolution and root Symbol attribute",
                        "Pin numbers/names/types match input", "No fake footprint or PCB document",
                        "Native WIRE/LINE/NET connectivity derived geometrically from pin endpoints",
                        "Native component-pin NO_CONNECT flags; no attached wire on NC pins",
                        "No orphan, intersecting or unintended multi-pin wire stubs"],
                limitation="Offline format/geometry and pin-net round trip only. Import into LCEDA Pro, export the native netlist and run ERC before relying on client connectivity. No fabrication files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=BASE/"design.json")
    parser.add_argument("--output-dir", type=Path, default=BASE/"eda")
    parser.add_argument("--validate-only", type=Path, help="Read existing .epro2 and compare against input")
    args = parser.parse_args()
    design = load_design(args.input)
    if args.validate_only:
        print(json.dumps(validate_native(args.validate_only, design), ensure_ascii=False, indent=2))
        return
    docs = build_documents(design)
    log = serialize(docs)
    metadata = dict(title=PROJECT, cbb_project=False, editorVersion="3.2.186",
                    introduction=design["title"], tags='["Butterfly V3","Schematic draft"]',
                    description="Self-contained schematic review package. No PCB or footprint documents. All devices excluded from PCB and purchasing BOM. Native app import and ERC not performed.")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = args.output_dir/(PROJECT+".epro2")
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("project2.json", json.dumps(metadata,ensure_ascii=False,indent=2)+"\n")
        archive.writestr(PROJECT+".epru", log)
    report = validate_native(archive_path, design)
    report["inputSha256"] = hashlib.sha256(args.input.read_bytes()).hexdigest()
    report["inputSources"] = design.get("sources", [])
    report["input"] = str(args.input.resolve())
    report["output"] = str(archive_path.resolve())
    (args.output_dir/(PROJECT+".epru")).write_text(log, encoding="utf-8")
    (args.output_dir/"project2.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    (args.output_dir/"native-validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    print(json.dumps({k:report[k] for k in ("status","components","pins","connectedPins","explicitNC","namedNets","output","nativeAppImportVerified","ercRun")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
