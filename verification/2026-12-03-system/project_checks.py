"""Re-run the public host, ground fixture, archive and document checks. No device I/O."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import unquote

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT / "output/butterfly-v3-flight/bench"
sys.path.insert(0, str(BENCH / "cad"))
from mesh_check import inspect


def run(args, cwd=ROOT):
    return subprocess.run(args, cwd=cwd, text=True, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT).stdout


def software(temp):
    counts = {}
    py = [sys.executable, "-B"]
    for name, directory in {
        "teaching_simulator": ROOT,
        "prototype_controller": ROOT / "output/butterfly-v3-flight/first-prototype-r01/control",
        "bench_controller": BENCH / "tests",
        "scope_only": BENCH / "scope-only/tests",
    }.items():
        log = run([*py, "-m", "unittest", "discover", "-s", ".", "-v"], directory)
        counts[name] = int(re.search(r"Ran (\d+) tests?", log).group(1))
        assert counts[name] > 0
    run([*py, "run_sim.py", "--input", "example-commands.jsonl"])
    for script, flag, folder in [
        ("simulate.py", "--output", "host"), ("four_panel_demo.py", "--output", "panels"),
        ("drive_envelope_demo.py", "--out", "drive"),
        ("verification/2026-11-17-r02/replay_r02.py", "--output", "r02"),
        ("verification/2026-11-17-r02/system_sensitivity.py", "--output", "sensitivity"),
    ]:
        run([*py, script, flag, temp / folder])
    traces = {}
    for name, script in [("fixture", BENCH / "host/bench_cli.py"),
                         ("scope_only", BENCH / "scope-only/host/scope_cli.py")]:
        dest = temp / (name + ".jsonl")
        run([*py, script, "simulate", "--out", dest])
        rows = [json.loads(line) for line in dest.read_text().splitlines()]
        assert all(r["kind"].startswith("SIMULATION") for r in rows)
        assert all(r.get("measured_current_a") is None and r.get("measured_voltage_v") is None for r in rows)
        assert rows[-1]["commanded_pulse_us"] is None
        traces[name] = len(rows)
    r02 = json.loads((temp / "r02/r02-command-result.json").read_text())
    assert len(r02["fault_checkpoints"]) == 33 and len(r02["cases"]) == 3
    return dict(unit_tests=counts, host_entrypoints=8, bench_simulated_rows=traces,
                r02_control_checkpoints=33, r02_replays=3, seconds_per_replay=r02["elapsed_s_per_replay"])


def mechanical(temp, openscad, blender):
    cad = BENCH / "cad"
    meshes = {}
    expected = {"base": [120,100,8], "riser": [76,36,110], "plate": [68,80,6],
                "clamp_bar": [42,8,4], "tray": [51.1,31.1,4.6]}
    for part, dimensions in expected.items():
        dest = temp / (part + ".stl")
        if part == "tray":
            source = ROOT / "hardware/mb05/extensions/battery/tray.scad"
            original = source.with_name("tray-dummy.stl")
            cmd = [openscad, "-o", dest, source]
        else:
            original = cad / (part + ".stl")
            cmd = [openscad, "-o", dest, "-D", 'PART="' + part + '"', cad / "single_wing_fixture.scad"]
        run(cmd)
        new, old = inspect(dest), inspect(original)
        assert all(abs(a-b) < .003 for a,b in zip(new["size_mm"], dimensions))
        assert all(abs(a-b) < .003 for a,b in zip(old["size_mm"], new["size_mm"]))
        assert abs(new["volume_mm3"]-old["volume_mm3"]) < max(.1, .0001*old["volume_mm3"])
        meshes[part] = {k: new[k] for k in ("size_mm","volume_mm3","triangles","singleConnectedShell","closed_edges")}
    fixture = temp / "bench"
    shutil.copytree(cad, fixture / "cad")
    shutil.copytree(BENCH / "blender", fixture / "blender")
    report = fixture / "blender/blender-validation.json"
    report.unlink()
    run([blender, "--background", "--python-exit-code", "1", "--python",
         fixture / "blender/verify_blender.py"])
    validation = json.loads(report.read_text())
    assert validation["check_count"] == len(validation["checks"]) and all(c["passed"] for c in validation["checks"])
    return dict(meshes=meshes, blender=validation["blender_version"], blender_checks=validation["check_count"])


def archives_and_documents():
    names = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().rstrip("\0").split("\0")
    archives = 0
    def check_archive(data):
        nonlocal archives
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            archives += 1
            assert z.testzip() is None
            for filename in z.namelist():
                if Path(filename).suffix.lower() in {".zip", ".epro2", ".docx"}:
                    check_archive(z.read(filename))
    for name in names:
        path = ROOT / name
        if path.suffix.lower() in {".zip", ".epro2", ".docx"}:
            check_archive(path.read_bytes())
        if path.suffix == ".md":
            for url in re.findall(r"!?\[[^\n\]]*\]\(([^ )]+)\)", path.read_text()):
                target = unquote(url.split("#")[0])
                if target and ":" not in target:
                    assert (path.parent / target).exists(), (name, target)
    hashes = 0
    for manifest in (ROOT / "output").glob("*/manifest-sha256.json"):
        for name, expected in json.loads(manifest.read_text()).items():
            assert hashlib.sha256((manifest.parent/name).read_bytes()).hexdigest() == expected
            hashes += 1
    guide = ROOT / "hardware/mb05/guide"
    pdf = PdfReader(guide / "主板逐件说明与扩展.pdf")
    assert len(pdf.pages) == 21 and pdf.metadata.author == "赵栩晗"
    text = "\n".join(page.extract_text() for page in pdf.pages)
    indexed = {}
    for filename, field, expected in [("components.csv","位号",147), ("nets.csv","网络名称",86)]:
        with (guide / filename).open(encoding="utf-8-sig") as stream:
            labels = [row[field] for row in csv.DictReader(stream)]
        assert len(set(labels)) == len(labels) == expected
        assert all(re.search(r"(?<![A-Za-z0-9_])" + re.escape(label) + r"(?![A-Za-z0-9_])",text) for label in labels)
        indexed[filename] = len(labels)
    sheet = PdfReader(ROOT / "output/pdf/butterfly-r02-four-wing-templates-a3.pdf")
    bars = []
    for page in sheet.pages:
        mm = 25.4 / 72
        size = [float(page.mediabox.width)*mm, float(page.mediabox.height)*mm]
        assert all(abs(a-b) < .01 for a,b in zip(size,[420,297]))
        previous = None
        legs = {}
        for operands, op in page.get_contents().operations:
            if op == b"cm":
                assert list(map(float,operands)) == [1,0,0,1,0,0]
            if op == b"m":
                previous = tuple(map(float,operands))
            if op == b"l" and previous:
                endpoint = tuple(map(float,operands))
                dx,dy = [(b-a)*mm for a,b in zip(previous,endpoint)]
                for axis,a,b in [("x",dx,dy),("y",dy,dx)]:
                    if abs(abs(a)-50)<.01 and abs(b)<.01:
                        legs.setdefault(previous,{})[axis]=abs(a)
                previous=endpoint
        corner=next(pair for pair in legs.values() if len(pair)==2)
        bars.append(corner)
    assert len(bars) == 2
    return dict(tracked_archives_including_nested=archives, historical_hashes=hashes,
                handbook_pages=len(pdf.pages), handbook_indexes=indexed, both_A3_calibration_bars_mm=bars)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"))
    parser.add_argument("--openscad", default=os.environ.get("OPENSCAD", "openscad"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as workspace:
        temp=Path(workspace)
        report=dict(software=software(temp), mechanical=mechanical(temp,args.openscad,args.blender),
                    documents=archives_and_documents(), physical_samples=0)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/"project-checks.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
