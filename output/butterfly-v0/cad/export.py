#!/usr/bin/env python3
"""Rebuild concept artifacts. Requires OpenSCAD; no third-party Python packages."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
import struct
import subprocess

HERE = Path(__file__).resolve().parent
OPENSCAD = os.environ.get("BUTTERFLY_OPENSCAD", "/usr/local/bin/openscad")
MODEL = HERE / "butterfly_v0.scad"

JOBS = [
    ("top_shell_ground_only.stl", 'PART="top_shell"', "shell_t=0.6"),
    ("bottom_shell_ground_only.stl", 'PART="bottom_shell"', "shell_t=0.6"),
    ("pcb_placeholder.stl", 'PART="pcb_placeholder"'),
    ("controller_top.stl", 'PART="controller_top"'),
    ("controller_bottom.stl", 'PART="controller_bottom"'),
    ("top_shell_film_012_concept.stl", 'PART="top_shell"', "shell_t=0.12"),
    ("bottom_shell_film_012_concept.stl", 'PART="bottom_shell"', "shell_t=0.12"),
    ("assembly.png", 'PART="assembly"'),
    ("exploded.png", 'PART="exploded"'),
    ("body_exploded.png", 'PART="body_exploded"'),
    ("controller.png", 'PART="controller"'),
]

def run_job(job):
    name, *definitions = job
    cmd = [OPENSCAD, "--hardwarnings", "-o", str(HERE / name)]
    for definition in definitions:
        cmd.extend(["-D", definition])
    if name.endswith(".png"):
        camera = "0,0,0,38,0,24,900"
        if name == "exploded.png":
            camera = "0,0,0,62,0,16,980"
        if name == "controller.png":
            camera = "0,0,0,36,0,22,260"
        if name == "body_exploded.png":
            camera = "0,0,0,70,0,44,250"
        cmd.extend(["--imgsize", "2200,1600", "--camera", camera,
                    "--projection", "o", "--viewall", "--autocenter",
                    "--colorscheme", "Tomorrow"])
    else:
        cmd.extend(["--export-format", "binstl"])
        # CGAL avoids zero-area sliver edges from the default backend in 0.6 mm shells.
        if "ground_only" in name:
            cmd.extend(["--backend", "CGAL"])
    cmd.append(str(MODEL))
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
    (HERE / (name + ".log")).write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f"{name}: {result.stderr}")
    print(f"exported {name}", flush=True)
    return name

def inspect_stl(path):
    data = path.read_bytes()
    count = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + 50*count:
        raise ValueError(f"Unexpected STL format: {path}")
    minimum = [math.inf]*3
    maximum = [-math.inf]*3
    volume = 0
    edges = {}
    for i in range(count):
        row = struct.unpack_from("<12fH", data, 84 + 50*i)
        a, b, c = [tuple(row[j:j+3]) for j in [3,6,9]]
        for p in [a,b,c]:
            for axis in range(3):
                minimum[axis] = min(minimum[axis],p[axis])
                maximum[axis] = max(maximum[axis],p[axis])
        volume += (a[0]*(b[1]*c[2]-b[2]*c[1])
                   -a[1]*(b[0]*c[2]-b[2]*c[0])
                   +a[2]*(b[0]*c[1]-b[1]*c[0]))/6
        for p,q in [(a,b),(b,c),(c,a)]:
            key = tuple(sorted((p,q)))
            edges[key] = edges.get(key,0)+1
    return {"triangles":count,
            "bounds_mm":[minimum,maximum],
            "size_mm":[round(b-a,5) for a,b in zip(minimum,maximum)],
            "signed_volume_mm3":round(volume,6),
            "every_edge_has_two_incident_faces":all(n==2 for n in edges.values())}

if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        names = list(pool.map(run_job,JOBS))
    report = {name:inspect_stl(HERE/name) for name in names if name.endswith(".stl")}
    (HERE/"geometry_check.json").write_text(json.dumps(report,indent=2))
    if not all(entry["every_edge_has_two_incident_faces"] for entry in report.values()):
        raise RuntimeError("An STL did not pass the two-faces-per-edge check; inspect geometry_check.json")
    print("Wrote geometry_check.json; topology check does not establish manufacturability or flight.")
