"""Cross-check the order inputs against the released source, manufacturing films and supplier data."""
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def contents(archive):
    with ZipFile(archive) as z:
        assert z.testzip() is None, archive
        return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def check():
    bom = rows("A06-R2-BOM.csv")
    cpl = rows("A06-R2-CPL.csv")
    audit = {r["MPN"]: r for r in rows("parts-audit.csv")}
    bare = contents(ROOT.parent / "Butterfly-MB05-A06-R2-Bare-PCB-CAM.zip")
    cam = contents(ROOT / "A06-R2-PCBA-CAM.zip")
    stencil = contents(ROOT / "A06-R2-Top-Stencil.zip")
    source_report = json.loads((ROOT / "placement-stencil-check.json").read_text())
    catalog = {r["Designator"]: r for r in rows("library-angles.csv")}
    tape = {r["Designator"]: r for r in rows("tape-angles.csv")}
    axis = {ref: r for r in rows("two-terminal-axes.csv") for ref in r["Designators"].split(",")}
    source_refs = {r["Ref"] for r in rows("../../a06-r1/bom.csv")}

    refs = {}
    for r in bom:
        detail = audit[r["Comment"]]
        families = r["Designator"].split(",")
        assert families == detail["Designators"].split(",")
        assert int(detail["Qty per board"]) == len(families)
        assert r["LCSC Part #"] == detail["LCSC Part #"]
        for ref in families:
            assert ref not in refs, ref
            refs[ref] = r
    assert len(bom) == len(audit) == 67
    assert len(refs) == len(cpl) == 130
    assert sorted(refs) == sorted(r["Designator"] for r in cpl)
    assert set(source_report["excluded_bare_pads"]) == source_refs - set(refs)
    assert set(axis).isdisjoint(catalog) and set(axis) | set(catalog) == set(refs)
    assert set(tape) <= set(catalog)
    for r in cpl:
        ref = r["Designator"]
        x, y, rotation = (float(r[k]) for k in ("Mid X", "Mid Y", "Rotation"))
        assert all(math.isfinite(v) for v in (x, y, rotation))
        assert 100 <= x <= 170 and -156 <= y <= -100 and r["Layer"] == "Top", ref
        if ref in catalog:
            assert catalog[ref]["C code"] == refs[ref]["LCSC Part #"], ref
            target = tape[ref]["CPL rotation deg"] if ref in tape else catalog[ref]["Library to board CCW deg"]
            assert rotation % 360 == float(target) % 360, ref
        else:
            assert axis[ref]["Component code"] == refs[ref]["LCSC Part #"], ref
            assert rotation % 180 == float(axis[ref]["Rotation modulo 180 deg"]), ref
    assert refs["R13"]["Comment"] == "ERJP03F1000V" and refs["R13"]["LCSC Part #"] == "C427297"
    assert refs["C54"]["LCSC Part #"] == "C3852666"
    assert refs["L2"]["Comment"] == source_report["L2_assembly_MPN"] == "YSMC0315H-100MB"
    assert refs["L2"]["LCSC Part #"] == "C41405942"
    assert source_report["L2_paste_openings_mm"] == [[107.2925, -124.025, .985, 2.9],
                                                    [109.3075, -124.025, .985, 2.9]]
    assert refs["R49"]["LCSC Part #"] == audit["RT0603BRD07105KL"]["LCSC Part #"]
    job, = (n for n in bare if n.endswith(".gbrjob"))
    original, fitted = (json.loads(x[job]) for x in (bare, cam))
    base_layers, new_layers = (j.pop("FilesAttributes") for j in (original, fitted))
    assert original == fitted and new_layers[:-1] == base_layers
    paste, = set(cam) - set(bare)
    assert new_layers[-1]["Path"] == paste and "Paste" in new_layers[-1]["FileFunction"]
    assert cam[paste] == stencil[paste]
    assert all(cam[n] == bare[n] for n in bare if n != job)
    assert hashlib.sha256(cam[paste]).hexdigest() == source_report["paste_sha256"]
    for n, data in stencil.items():
        assert cam[n] == data
    assert source_report["matched_numbered_pad_contacts"] == 462
    assert source_report["unique_stencil_openings"] == 443
    files = ["A06-R2-PCBA-CAM.zip", "A06-R2-BOM.csv", "A06-R2-CPL.csv", "A06-R2-Top-Stencil.zip"]
    return {
        "board": "A06-R2", "author": "赵栩晗", "date": "2026-12-06",
        "bom_groups": len(bom), "placed": len(refs), "unpopulated_land_groups": sorted(source_refs - refs.keys()),
        "side_counts": dict(Counter(r["Layer"] for r in cpl)),
        "orientation_review": {"directional_locations": len(catalog), "supplier_packaging_checked": len(tape),
                               "original_tray_or_tube_review_at_factory": sorted(set(catalog) - set(tape)),
                               "two_terminal_locations": len(axis)},
        "source_cam_films_and_drills_byte_identical": len(bare) - 1, "paste_openings": 443,
        "local_preflight": "passed", "factory_dfm_and_inventory_allocated": False,
        "sha256": {n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in files}
    }


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False, indent=2))
