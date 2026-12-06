"""Audit MB05 fabrication plots against their KiCad source, with no GUI or CAM library."""

import argparse
import hashlib
import json
import math
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def materials(path):
    if path.is_dir():
        files = [p for p in path.rglob("*") if p.is_file()]
        require(len(files) == len(set(p.name for p in files)), "duplicate file names")
        return {p.name: p.read_bytes() for p in files}
    with zipfile.ZipFile(path) as archive:
        require(archive.testzip() is None, "damaged archive")
        files = [name for name in archive.namelist() if not name.endswith("/")]
        require(len(files) == len(set(Path(n).name for n in files)), "duplicate file names")
        return {Path(n).name: archive.read(n) for n in files}


def rounded(point):
    return tuple(round(x, 6) for x in point)


def board_geometry(path, repo):
    sys.path.insert(0, str(repo / "hardware/mb05/layout"))
    from build_layout import parse, entries, get, name

    raw = (
        next(data for fn, data in materials(path).items() if fn.endswith(".kicad_pcb"))
        if path.suffix == ".zip"
        else path.read_bytes()
    )
    tree = parse(raw.decode())
    vias = {}
    for via in entries(tree, "via"):
        x, y = map(float, get(via, "at")[1:3])
        vias[rounded((x, -y))] = (
            float(get(via, "size")[1]),
            float(get(via, "drill")[1]),
            name(get(via, "net")[1]),
        )
    pads = Counter()
    npth = []
    slots = []
    for fp in entries(tree, "footprint"):
        ref = next(name(v[2]) for v in entries(fp, "property") if name(v[1]) == "Reference")
        fx, fy, *rotation = map(float, get(fp, "at")[1:])
        phi = math.radians(rotation[0] if rotation else 0)
        for pad in entries(fp, "pad"):
            number = name(pad[1])
            px, py = map(float, get(pad, "at")[1:3])
            loc = rounded(
                (
                    fx + math.cos(phi) * px + math.sin(phi) * py,
                    -fy + math.sin(phi) * px - math.cos(phi) * py,
                )
            )
            if pad[2] == "np_thru_hole":
                npth.append((*loc, float(get(pad, "drill")[1])))
            if pad[2] == "thru_hole":
                drill = get(pad, "drill")
                require(drill[1] == "oval", f"unexpected mechanical hole: {ref}.{number}")
                dims = sorted(map(float, drill[2:4]))
                slots.append((*loc, *dims))
            if number:
                net = name(get(pad, "net")[1]) if entries(pad, "net") else ""
                pads[(ref, number, net, *loc)] += 1
    return tree, vias, pads, sorted(npth), sorted(slots), hashlib.sha256(raw).hexdigest()


def gerber(text):
    require(
        "%MOMM*%" in text and "%FSLAX46Y46*%" in text and "M02*" in text,
        "expected complete X2 millimetre 4.6 coordinate format",
    )
    function = re.search(r"%TF.FileFunction,([^*]+)", text)[1]
    apertures = {}
    shape = net = pin = ""
    selected = None
    points = []
    path = []
    for line in text.splitlines():
        if line.startswith("%TA.AperFunction,"):
            shape = line[17:-2].split(",")[0]
        elif line == "%TD*%":
            shape = net = pin = ""
        elif line.startswith("%TO.P,"):
            pin = tuple(line[6:-2].split(",")[:2])
        elif line.startswith("%TO.N,"):
            net = line[6:-2]
        elif m := re.fullmatch(r"%ADD(\d+)([\w]+),([^*]+)\*%", line):
            apertures[int(m[1])] = (shape, m[2], m[3])
        elif m := re.fullmatch(r"D(\d+)\*", line):
            selected = int(m[1])
        elif m := re.fullmatch(r"X(-?\d+)Y(-?\d+)D(0[123])\*", line):
            x, y = rounded((int(m[1]) / 1e6, int(m[2]) / 1e6))
            if m[3] == "03":
                points.append((x, y, apertures[selected], net, pin))
            elif function.startswith("Profile,"):
                path.append((m[3], x, y))
    return function, points, path


def excellon(text):
    require(
        "METRIC" in text and "G90" in text and "M30" in text, "expected complete absolute metric drills"
    )
    tools = {}
    selected = None
    hits = []
    slots = []
    tool_down = False
    route_start = None
    for line in text.splitlines():
        if m := re.fullmatch(r"T(\d+)C([.\d]+)", line):
            tools[int(m[1])] = float(m[2])
        elif m := re.fullmatch(r"T(\d+)", line):
            selected = tools[int(m[1])]
        elif m := re.fullmatch(r"G00X([-+.\d]+)Y([-+.\d]+)", line):
            route_start = (float(m[1]), float(m[2]))
        elif line == "M15":
            require(route_start is not None, "slot missing route start")
            tool_down = True
        elif m := re.fullmatch(r"G01X([-+.\d]+)Y([-+.\d]+)", line):
            require(tool_down and route_start is not None, "unexpected routing command")
            end = (float(m[1]), float(m[2]))
            mid = rounded(tuple((u + v) / 2 for u, v in zip(route_start, end)))
            slots.append((*mid, selected, round(math.dist(route_start, end) + selected, 6)))
        elif line == "M16":
            tool_down = False
            route_start = None
        elif m := re.fullmatch(r"X([-+.\d]+)Y([-+.\d]+)(?:G85X([-+.\d]+)Y([-+.\d]+))?", line):
            x, y = map(float, m.groups()[:2])
            if m[3] is None:
                hits.append((x, y, selected))
            else:
                x2, y2 = map(float, m.groups()[2:])
                slots.append(
                    (
                        *rounded(((x + x2) / 2, (y + y2) / 2)),
                        selected,
                        round(math.hypot(x2 - x, y2 - y) + selected, 6),
                    )
                )
    return sorted(hits), sorted(slots)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repo", type=Path)
    p.add_argument("board", type=Path, help="KiCad source PCB or KiCad project ZIP")
    p.add_argument("cam", type=Path, help="fabrication ZIP or directory containing Gerbers and both drills")
    p.add_argument("out", type=Path)
    a = p.parse_args()
    tree, vias, pads, npth, expected_slots, board_hash = board_geometry(a.board, a.repo.resolve())
    files = materials(a.cam)
    functions = {}
    for filename, data in files.items():
        if b"%TF.FileFunction," in data:
            typ, flashes, path = gerber(data.decode())
            require(typ not in functions, f"duplicate layer {typ}")
            functions[typ] = (filename, flashes, path)
    coppers = sorted(k for k in functions if k.startswith("Copper,"))
    expect = ["Copper,L1,Top", *(f"Copper,L{i},Inr" for i in range(2, 6)), "Copper,L6,Bot"]
    require(coppers == expect, f"six physical copper layers: {coppers}")
    for k in ("Soldermask,Top", "Soldermask,Bot", "Legend,Top", "Legend,Bot", "Profile,NP"):
        require(k in functions, f"missing {k}")
    for k in coppers:
        fn, flashes, _ = functions[k]
        require(b"%TF.FilePolarity,Positive*%" in files[fn], f"{k} polarity")
        require(b"G36*" in files[fn] and b"G37*" in files[fn], f"{k}: no plotted filled copper region")
        present = {
            (x, y): (float(par), net)
            for x, y, (f, sh, par), net, pin in flashes
            if f == "ViaPad" and sh == "C"
        }
        target = {xy: (outer, net) for xy, (outer, drill, net) in vias.items()}
        require(present == target, f"{k}: via copper flash locations, diameters or nets differ from source")
    top = functions[coppers[0]][1]
    flashed = Counter((pin[0], pin[1], net, x, y) for x, y, ap, net, pin in top if pin)
    require(
        flashed == pads,
        f"source vs X2 top pads mismatch {list((pads-flashed).items())[:3]} / {list((flashed-pads).items())[:3]}",
    )
    for f in ("Soldermask,Top", "Soldermask,Bot"):
        require(files[functions[f][0]].find(b"%TF.FilePolarity,Negative") >= 0, f"{f} polarity")
    mask_top = {(x, y) for x, y, *_ in functions["Soldermask,Top"][1]}
    require(
        all((x, y) in mask_top for ref, n, net, x, y in pads),
        "some component pads have no top mask opening",
    )
    drills = {
        ("NPTH" if b"TF.FileFunction,NonPlated," in raw else "PTH"): excellon(raw.decode())
        for fn, raw in files.items()
        if fn.lower().endswith(".drl")
    }
    require(set(drills) == {"PTH", "NPTH"}, "missing separate plated and nonplated drill files")
    actual_holes, actual_slots = drills["PTH"]
    require(actual_slots == expected_slots and len(actual_slots) == 4, "shell slots disagree with source")
    require(drills["NPTH"] == (npth, []) and len(npth) == 2, "USB locating holes differ from source")
    require(len(actual_holes) == len(vias), "source and drill via counts differ")
    # KiCad rounds Excellon decimal coordinates to 1 micrometre; compare with this tolerance.
    max_miss = 0.0
    remaining = set(vias)
    for x, y, diam in actual_holes:
        nearest = min(remaining, key=lambda xy: math.dist(xy, (x, y)))
        miss = math.dist(nearest, (x, y))
        require(miss <= 0.00072 and diam == vias[nearest][1], "via drill position or diameter mismatch")
        max_miss = max(max_miss, miss)
        remaining.remove(nearest)
    outline = functions["Profile,NP"][2]
    require(
        [op for op, x, y in outline] == ["02", "01", "01", "01", "01"]
        and outline[0][1:] == outline[-1][1:],
        "profile is not a single closed path",
    )
    xy = [r[1:] for r in outline[:4]]
    require(
        len(set(xy)) == 4 and len(set(x for x, y in xy)) == 2 and len(set(y for x, y in xy)) == 2,
        "expected rectangular board",
    )
    size = (max(x for x, y in xy) - min(x for x, y in xy), max(y for x, y in xy) - min(y for x, y in xy))
    require(size == (70, 56), "outline dimensions should be 70 x 56 mm")
    job_names = [n for n in files if n.endswith(".gbrjob")]
    if job_names:
        job = json.loads(files[job_names[0]])
        require(
            job["GeneralSpecs"]["LayerNumber"] == 6 and job["GeneralSpecs"]["BoardThickness"] == 1.2,
            "job layer count/thickness",
        )
        for rec in job["FilesAttributes"]:
            require(rec["Path"] in files, "job references a missing plot " + rec["Path"])
    ring = min((dia - drill) / 2 for dia, drill, net in vias.values())
    positions = list(vias)
    edge_gap_min = min(
        math.dist(a, b) - (vias[a][1] + vias[b][1]) / 2
        for i, a in enumerate(positions)
        for b in positions[:i]
    )
    require(edge_gap_min >= 0.2, f"via-to-via drill clearance: {edge_gap_min}")
    report = {
        "audit": "source->X2->Excellon; board-specific geometric cross-check, CAD-independent output reader",
        "source_pcb_sha256": board_hash,
        "cam_zip_sha256": hashlib.sha256(a.cam.read_bytes()).hexdigest() if not a.cam.is_dir() else None,
        "source_to_cam_verified": True,
        "units": "mm",
        "closed_profile_centerline": size,
        "job_thickness": 1.2 if job_names else None,
        "physical_copper_stack": [
            {"layer": k, "file": functions[k][0], "via_flashes_checked": len(vias), "has_fills": True}
            for k in coppers
        ],
        "matched_top_pad_instances_and_nets": sum(pads.values()),
        "with_top_mask_openings": sum(pads.values()),
        "usb_shield_plated_slot_centers_widths_overall_lengths_mm": actual_slots,
        "usb_nonplated_locator_centers_diameters_mm": npth,
        "via_count": len(vias),
        "via_OD_ID_counts": dict(sorted(Counter(f"{o:.2f}/{d:.2f}" for o, d, n in vias.values()).items())),
        "minimum_nominal_via_annular_ring_mm": round(ring, 6),
        "min_via_hole_to_hole_mm": round(edge_gap_min, 6),
        "max_via_drill_coordinate_roundoff_mm": round(max_miss, 7),
        "file_sha256": {n: hashlib.sha256(data).hexdigest() for n, data in sorted(files.items())},
    }
    a.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
