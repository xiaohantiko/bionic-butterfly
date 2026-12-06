"""Rebuild the A06-R2 top assembly positions, paste film and registration checks."""

import argparse
import csv
import hashlib
import itertools
import json
import math
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
REPO = PROJECT.parents[2]
sys.path.insert(0, str(REPO / "hardware/mb05/layout"))
from build_layout import entries, get, name, serialize, uid

sys.path.insert(0, str(REPO / "verification/2026-12-06-pcb-drc/cam"))
from audit_cam import board_geometry, gerber

KI = "Butterfly-MB05-PCB-Bench-A06-R2-KiCad.zip"
BARE = "Butterfly-MB05-A06-R2-Bare-PCB-CAM.zip"
SOURCE_HASH = "707fa0be8cf0299ff4b33e00a5759e5d7a76ea44f82c6338c2c00e0df250adb1"
CAM_HASH = "c538b459d3fa73b9f42544c76fe614d603c2b4d73bbc15bbcc62a62984e1b9c4"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def zip_files(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, data in sorted(files.items()):
            info = zipfile.ZipInfo(fn, date_time=(2026, 12, 6, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)


def aperture_metrics(kind, dimensions):
    v = list(map(float, dimensions.split("X")))
    if kind == "RoundRect":
        r, pts = v[0], v[1:9]
        assert v[9] == 0
        w = max(pts[::2]) - min(pts[::2]) + 2 * r
        h = max(pts[1::2]) - min(pts[1::2]) + 2 * r
    else:
        assert kind in ("O", "R")
        w, h = v
        r = min(w, h) / 2 if kind == "O" else 0
    area = w * h - (4 - math.pi) * r * r
    perimeter = 2 * (w + h) - (8 - 2 * math.pi) * r
    return w, h, r, area, perimeter


def read_paste(text):
    assert "%TF.FileFunction,Paste,Top*%" in text
    assert "%MOMM*%" in text and "%FSLAX46Y46*%" in text
    sizes = {}
    flashes = {}
    count = 0
    ref = ""
    for s in text.splitlines():
        if m := re.fullmatch(r"%ADD(\d+)(\w+),([^*]+)\*%", s):
            sizes[m[1]] = aperture_metrics(m[2], m[3])
        elif m := re.fullmatch(r"D(\d+)\*", s):
            selected = m[1]
        elif m := re.fullmatch(r"%TO.C,([^*]+)\*%", s):
            ref = m[1]
        elif s == "%TD*%":
            ref = ""
        elif m := re.fullmatch(r"X(-?\d+)Y(-?\d+)D(0[123])\*", s):
            assert m[3] == "03" and ref, s
            key = (ref, int(m[1]) / 1e6, int(m[2]) / 1e6)
            assert key not in flashes or flashes[key] == sizes[selected]
            flashes[key] = sizes[selected]
            count += 1
    return flashes, count


def label(fp, field):
    return next(name(s[2]) for s in entries(fp, "property") if name(s[1]) == field)


def fit_l2_paste(tree):
    """Derive the two paste-only apertures from the PCB copper and YJYCOIN lands."""
    fp, = (f for f in entries(tree, "footprint") if label(f, "Reference") == "L2")
    assert name(fp[1]) == "MB05:Coilcraft_XFL3012"
    # YJYCOIN YSMC0315H: inner gap 1.00, each land 1.00 wide and 3.00 long.
    opens = []
    original_pads = entries(fp, "pad")
    assert len(original_pads) == 2
    copper = {"1": (-1.015, "USB_PROTECTED"), "2": (1.015, "CHG_SW")}
    for pad in original_pads:
        pin = name(pad[1])
        x, net = copper[pin]
        assert tuple(map(float, get(pad, "at")[1:])) == (x, 0)
        assert tuple(map(float, get(pad, "size")[1:])) == (1, 2.9)
        assert pad[3] == "rect" and name(get(pad, "net")[1]) == net
        assert set(get(pad, "layers")[1:]) == {'"F.Cu"', '"F.Mask"', '"F.Paste"'}
        inner = max(abs(x) - 0.5, 0.50)
        outer = min(abs(x) + 0.5, 0.50 + 1.00)
        center = round(math.copysign((inner + outer) / 2, x), 6)
        width = round(outer - inner, 6)
        get(pad, "layers").remove('"F.Paste"')
        fp.append(["pad", '""', "smd", "rect", ["at", center, 0],
                   ["size", width, 2.90], ["layers", '"F.Paste"'],
                   ["uuid", uid("A06-R2-YSMC0315H-paste-" + pin)]])
        opens.append(center)
    assert sorted(opens) == [-1.0075, 1.0075]
    # The 3.1 x 3.1 maximum body must fit in the routed footprint's courtyard.
    a, b, c, d = bounds(fp, "F.CrtYd")
    assert a < -1.55 and b < -1.55 and c > 1.55 and d > 1.55


def bounds(fp, layer):
    points = []
    for shape in entries(fp, "fp_rect") + entries(fp, "fp_line"):
        if name(get(shape, "layer")[1]) == layer:
            for k in ("start", "end"):
                points.append(tuple(map(float, get(shape, k)[1:3])))
    # The R2 design uses axis-parallel bodies and courtyards.
    if points:
        return tuple(
            fun(p[i] for p in points)
            for i, fun in [(0, min), (1, min), (0, max), (1, max)]
        )


def write_assembly_drawing(out, fp, placed):
    """Component-side view using board coordinates. Highlight actual copper at pin 1."""
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 870">',
        "<title>A06-R2 top assembly and pin orientation</title>",
        '<rect width="1000" height="870" fill="white"/>',
        '<g font-family="sans-serif" fill="#15342e"><text x="47" y="39" font-size="25">A06-R2 六层台架板 · 顶面装配方向</text>',
        '<text x="47" y="66" font-size="16">从元件面看。橙色点标出 IC / MOSFET 的 1 脚、D1 阴极及 J11 的 A1。</text></g>',
        '<g transform="translate(47 84) scale(12.9) translate(-100 -100)">',
        '<rect x="100" y="100" width="70" height="56" fill="#f4f9f6" stroke="#1c5f51" stroke-width=".18"/>',
    ]
    for r, f in fp.items():
        cx, cy = map(float, get(f, "at")[1:3])
        svg.append(f'<g transform="translate({cx} {cy})"><title>{r}</title>')
        for p in entries(f, "pad"):
            layers = {name(k) for k in get(p, "layers")[1:]}
            if not layers.intersection({"F.Cu", "*.Cu"}) or p[2] == "np_thru_hole":
                continue
            x, y = map(float, get(p, "at")[1:3])
            w, h = map(float, get(p, "size")[1:3])
            svg.append(
                f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx=".05" fill="#a9c7b8"/>'
            )
        if r in placed:
            body = bounds(f, "F.Fab") or bounds(f, "F.CrtYd")
            a, b, c, d = body
            dark = r.startswith(("U", "Q", "D", "J"))
            color = "#314942" if dark else "#dce8e1"
            svg.append(
                f'<rect x="{a}" y="{b}" width="{c-a}" height="{d-b}" rx=".1" fill="{color}" stroke="#738b80" stroke-width=".06"/>'
            )
            if dark or r in ("L1", "L2", "Y1", "R13"):
                ink = "white" if dark else "#234239"
                svg.append(
                    f'<text x="0" y=".26" text-anchor="middle" fill="{ink}" style="font:bold .82px sans-serif">{r}</text>'
                )
            if dark:
                first = "A1" if r == "J11" else "1"
                pad = next(p for p in entries(f, "pad") if name(p[1]) == first)
                px, py = map(float, get(pad, "at")[1:3])
                svg.append(
                    f'<circle cx="{px}" cy="{py}" r=".23" fill="#d14e16" stroke="white" stroke-width=".075"/>'
                )
        svg.append("</g>")
    svg.extend(
        [
            "</g>",
            '<text x="47" y="841" fill="#314942" font-family="sans-serif" font-size="15">板宽 70 mm × 高 56 mm。J11 插口向下板边。赵栩晗 · 2026-12-06</text>',
            "</svg>",
        ]
    )
    (out / "assembly-top.svg").write_text("\n".join(svg) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kicad-cli", default="kicad-cli")
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument(
        "--orientation",
        type=Path,
        default=HERE / "library-angles.csv",
        help="Selected part library pad-fit angles",
    )
    ap.add_argument(
        "--tape-angles",
        type=Path,
        default=HERE / "tape-angles.csv",
        help="Verified tape orientation overrides by orderable part",
    )
    args = ap.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        with zipfile.ZipFile(PROJECT / KI) as z:
            z.extractall(work)
        (pcb,) = work.rglob("*.kicad_pcb")
        assert (
            sha(pcb.read_bytes()) == SOURCE_HASH
            and sha((PROJECT / BARE).read_bytes()) == CAM_HASH
        )
        with zipfile.ZipFile(PROJECT / BARE) as z:
            original = {n: z.read(n) for n in z.namelist()}
        assert len(original) == 14
        tree, vias, contacts, holes, slots, _ = board_geometry(pcb, REPO)
        _, flashes, _ = gerber(original["Butterfly-MB05-F_Cu.gbr"].decode())
        actual_copper = {
            (pin[0], pin[1], x, y) for x, y, form, net, pin in flashes if pin
        }
        assert all((r, n, x, y) in actual_copper for r, n, net, x, y in contacts)
        l2_copper = {(pin[1], x, y, net, form[1], form[2]) for x, y, form, net, pin in flashes
                     if pin and pin[0] == "L2"}
        assert l2_copper == {("1", 107.285, -124.025, "USB_PROTECTED", "R", "1.000000X2.900000"),
                             ("2", 109.315, -124.025, "CHG_SW", "R", "1.000000X2.900000")}
        mask = original["Butterfly-MB05-F_Mask.gbr"].decode()
        assert "G36*" not in mask and not re.search(r"D01\*$", mask, re.M)
        _, mask_flashes, _ = gerber(mask)
        under_body = set()
        for x, y, (_, shape, dims), _, _ in mask_flashes:
            w, h = (float(dims),)*2 if shape == "C" else aperture_metrics(shape, dims)[:2]
            if abs(x-108.3) < 1.55+w/2 and abs(y+124.025) < 1.55+h/2:
                under_body.add((x, y, shape, w, h))
        assert under_body == {(107.285, -124.025, "R", 1, 2.9),
                              (109.315, -124.025, "R", 1, 2.9)}

        def cli(*arguments):
            subprocess.run(
                [args.kicad_cli, "pcb", "export", *arguments, str(pcb)],
                check=True,
                stdout=subprocess.DEVNULL,
            )

        positions_path = work / "positions.csv"
        cli(
            "pos",
            "--format",
            "csv",
            "--units",
            "mm",
            "--side",
            "front",
            "--exclude-dnp",
            "-o",
            str(positions_path),
        )
        fit_l2_paste(tree)
        pcb.write_text(serialize(tree) + "\n")
        cli(
            "gerbers",
            "-l",
            "F.Paste,B.Paste",
            "--no-protel-ext",
            "-o",
            str(work / "plots"),
        )
        version = subprocess.check_output(
            [args.kicad_cli, "version"], text=True
        ).strip()
        assert not list((work / "plots").glob("*-B_Paste.gbr"))
        (paste_file,) = (work / "plots").glob("*-F_Paste.gbr")
        # Preserve deterministic archives. The creation date is optional X2 metadata.
        paste = re.sub(rb"%TF.CreationDate,[^\r\n]*\r?\n", b"", paste_file.read_bytes())
        paste = re.sub(rb"G04 Created by KiCad [^\r\n]*\r?\n", b"", paste)
        text = paste.decode()
        apertures, flash_count = read_paste(text)
        fp = {label(f, "Reference"): f for f in entries(tree, "footprint")}
        with positions_path.open() as handle:
            positions = {row["Ref"]: row for row in csv.DictReader(handle)}
        assert fp.keys() == positions.keys() and len(fp) == 147
        assert all(
            len(get(f, "at")) == 3 for f in fp.values()
        ), "This certified board has no rotated CAD footprints"
        placed = {r for r, f in fp.items() if not name(f[1]).startswith("MB05:Wire_")}
        assert len(placed) == 130 and placed == {r for r, x, y in apertures}
        target = set()
        ep = {}
        courtyards = {}
        centers = {}
        for r, f in fp.items():
            cx, cy = map(float, get(f, "at")[1:3])
            pos = positions[r]
            assert (
                float(pos["PosX"]),
                float(pos["PosY"]),
                float(pos["Rot"]),
                pos["Side"],
            ) == (cx, -cy, 0, "top")
            if r in placed:
                centers[r] = (cx, -cy)
                a, b, c, d = bounds(f, "F.CrtYd")
                courtyards[r] = (cx + a, -cy - d, cx + c, -cy - b)
                if body := bounds(f, "F.Fab"):
                    # Body outline, including the chamfer on pin 1, has a centred bounding box.
                    assert (
                        math.hypot((body[0] + body[2]) / 2, (body[1] + body[3]) / 2)
                        < 0.05
                    ), (r, body)
            for pad in entries(f, "pad"):
                layers = {name(x) for x in get(pad, "layers")[1:]}
                px, py = map(float, get(pad, "at")[1:3])
                key = (r, round(cx + px, 6), round(-cy - py, 6))
                if "F.Paste" in layers:
                    target.add(key)
                if (
                    r in ("U1", "U3", "U5", "U11", "U21")
                    and px == py == 0
                    and ("F.Cu" in layers)
                ):
                    assert name(get(pad, "net")[1]) == "GND"
                    w, h = map(float, get(pad, "size")[1:3])
                    windows = [
                        a
                        for (part, x, y), a in apertures.items()
                        if part == r and abs(x - cx) < w / 2 and abs(y + cy) < h / 2
                    ]
                    via_centers = [
                        v
                        for v in vias
                        if abs(v[0] - cx) <= w / 2 and abs(v[1] + cy) <= h / 2
                    ]
                    ep[r] = {
                        "ground_pin": name(pad[1]),
                        "pad_mm": [w, h],
                        "windows": len(windows),
                        "coverage_percent": round(
                            100 * sum(a[3] for a in windows) / (w * h), 3
                        ),
                        "via_centers_in_ep": via_centers,
                    }
        assert set(apertures) == target, "missing/extraneous paste flashes"
        l2_windows = {(x, y): a[:3] for (ref, x, y), a in apertures.items() if ref == "L2"}
        assert l2_windows == {(107.2925, -124.025): (0.985, 2.9, 0),
                              (109.3075, -124.025): (0.985, 2.9, 0)}
        assert set(ep) == {"U1", "U3", "U5", "U11", "U21"}
        assert len(apertures) == 443 and flash_count == 447
        assert all(
            not (a < c2 and a2 < c and b < d2 and b2 < d)
            for (a, b, c, d), (a2, b2, c2, d2) in itertools.combinations(
                courtyards.values(), 2
            )
        )
        assert all(
            math.dist(p, q) > 0.2
            for p, q in itertools.combinations(centers.values(), 2)
        )
        offsets = {}
        if args.orientation:
            with args.orientation.open(encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    key = row["Designator"]
                    assert key in placed and key not in offsets
                    value = float(row["Library to board CCW deg"])
                    assert 0 <= value < 360
                    offsets[key] = value
        assert set(offsets) == {r for r in placed if r.startswith(("U", "Q", "J", "D"))}
        tape = {}
        with args.tape_angles.open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                ref = row["Designator"]
                assert ref in placed and ref not in tape
                value = float(row["CPL rotation deg"])
                assert 0 <= value < 360
                tape[ref] = value
        corrections = {r for r in tape if tape[r] != offsets.get(r, 0)}
        cpl_angles = {**offsets, **tape}

        def ref_order(r):
            match = re.fullmatch(r"([A-Z]+)(\d+)", r)
            return match[1], int(match[2])

        def num(x):
            return ("%.6f" % x).rstrip("0").rstrip(".")

        cpl = []
        physical = []
        for r in sorted(placed, key=ref_order):
            x, y = centers[r]
            cpl.append((r, num(x), num(y), "Top", num(cpl_angles.get(r, 0))))
            if not r.startswith(("U", "Q", "D", "J", "Y", "L")):
                continue
            first = "A1" if r == "J11" else "1"
            _, _, net, px, py = next(k for k in contacts if k[0:2] == (r, first))
            physical.append(
                (
                    r,
                    name(fp[r][1]).split(":")[-1],
                    num(x),
                    num(y),
                    first,
                    net,
                    num(px),
                    num(py),
                    num(px - x),
                    num(py - y),
                )
            )
        write_assembly_drawing(out, fp, placed)
        save_csv(
            out / "A06-R2-CPL.csv",
            ("Designator", "Mid X", "Mid Y", "Layer", "Rotation"),
            cpl,
        )
        save_csv(
            out / "orientation.csv",
            (
                "Designator",
                "Footprint",
                "Centre_X_mm",
                "Centre_Y_mm",
                "Pin",
                "Net",
                "Pin_X_mm",
                "Pin_Y_mm",
                "Pin_dx_mm",
                "Pin_dy_mm",
            ),
            physical,
        )
        zip_files(
            out / "A06-R2-Top-Stencil.zip",
            {
                paste_file.name: paste,
                "Butterfly-MB05-Edge_Cuts.gbr": original[
                    "Butterfly-MB05-Edge_Cuts.gbr"
                ],
            },
        )
        # The copper, drill, mask, silk and outline stay byte-identical.
        # Register the new film in the job manifest so readers using it see paste.
        (job_name,) = (n for n in original if n.endswith(".gbrjob"))
        job = json.loads(original[job_name])
        paste_job = json.loads((work / "plots" / job_name).read_bytes())
        (paste_entry,) = paste_job["FilesAttributes"]
        assert paste_entry["Path"] == paste_file.name
        assert paste_entry["FileFunction"] == "SolderPaste,Top"
        job["FilesAttributes"].append(paste_entry)
        combined = {
            **original,
            paste_file.name: paste,
            job_name: (json.dumps(job, indent=2) + "\n").encode(),
        }
        zip_files(out / "A06-R2-PCBA-CAM.zip", combined)
        with zipfile.ZipFile(out / "A06-R2-PCBA-CAM.zip") as z:
            assert all(z.read(n) == v for n, v in original.items() if n != job_name)
            readback = json.loads(z.read(job_name))
            assert readback["FilesAttributes"].pop() == paste_entry
            assert readback == json.loads(original[job_name])
        worst_key = min(apertures, key=lambda k: apertures[k][3] / apertures[k][4])
        worst = apertures[worst_key]
        cu_ap = next(form for x, y, form, net, pin in flashes if pin == ("U2", "1"))
        u2_fraction = (
            100
            * sum(a[3] for (r, x, y), a in apertures.items() if r == "U2")
            / (14 * aperture_metrics(cu_ap[1], cu_ap[2])[3])
        )
        # Bounding rectangles give a conservative lower bound on true stencil web.
        gaps = []
        for ((r, x, y), g), ((s, xx, yy), gg) in itertools.combinations(
            apertures.items(), 2
        ):
            dx = max(0, abs(x - xx) - (g[0] + gg[0]) / 2)
            dy = max(0, abs(y - yy) - (g[1] + gg[1]) / 2)
            gaps.append((math.hypot(dx, dy), r, s))
        web = min(gaps)
        summary = {
            "kicad": version,
            "routed_board_sha256": SOURCE_HASH,
            "bare_cam_sha256": CAM_HASH,
            "byte_identical_bare_films_and_drills": len(original) - 1,
            "bare_job_changes": "append Top paste to FilesAttributes only",
            "paste_sha256": sha(paste),
            "L2_assembly_MPN": "YSMC0315H-100MB",
            "L2_recommended_land_area_covered_by_copper_percent": 95.2167,
            "L2_mask_openings_under_max_body": len(under_body),
            "L2_nominal_mask_bridge_mm": 1.03,
            "L2_paste_openings_mm": [[x, y, data[0], data[1]] for (x,y),data in sorted(l2_windows.items())],
            "installed_positions": len(placed),
            "front_footprints": len(fp),
            "bottom_footprints": 0,
            "excluded_bare_pads": sorted(fp.keys() - placed, key=ref_order),
            "matched_numbered_pad_contacts": sum(contacts.values()),
            "unique_stencil_openings": len(apertures),
            "gerber_flash_records": flash_count,
            "duplicate_J11_signal_flashes": 4,
            "stencil_thickness_mm": 0.1,
            "minimum_area_ratio": round(worst[3] / (0.1 * worst[4]), 4),
            "minimum_ratio_component": worst_key[0],
            "minimum_ratio_aperture_mm": list(worst[:2]),
            "minimum_stencil_web_bounding_boxes_mm": round(web[0], 4),
            "limiting_refs": list(web[1:]),
            "U2_paste_coverage_percent": round(u2_fraction, 3),
            "ground_exposed_pads": ep,
            "overlapping_populated_courtyard_boxes": 0,
            "physical_courtyards_checked": len(courtyards),
            "J11_paste_shell_slots": 4,
            "J11_npth_locations": len(holes),
            "eda_library_angle_entries": len(offsets),
            "tape_angle_entries": len(tape),
            "tape_overrides_changing_eda_angle": sorted(corrections, key=ref_order),
        }
        (out / "placement-stencil-check.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
