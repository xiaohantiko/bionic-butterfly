#!/usr/bin/env python3
"""Export the slim PCB-only cover and check mesh topology; Python stdlib only."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict, deque
import json
import math
import os
import struct
import subprocess

HERE = Path(__file__).resolve().parent
MODEL = HERE / "pcb_cover_slim.scad"
OPENSCAD = os.environ.get("BUTTERFLY_OPENSCAD", "/usr/local/bin/openscad")
JOBS = [
    ("top_thin_02_concept.stl", "top", 0.2),
    ("bottom_thin_02_concept.stl", "bottom", 0.2),
    ("top_ground_06.stl", "top", 0.6),
    ("bottom_ground_06.stl", "bottom", 0.6),
    ("pcb_10x28_placeholder.stl", "pcb", 0.2),
    ("assembled.png", "assembled", 0.2),
    ("exploded.png", "exploded", 0.2),
    ("ground_clearance_section.png", "section", 0.6),
]

def export(job):
    name, part, wall = job
    cmd = [OPENSCAD, "--hardwarnings", "-o", str(HERE / name),
           "-D", f'PART="{part}"', "-D", f"wall={wall}"]
    if name.endswith(".png"):
        camera = "0,0,3,65,0,28,76"
        if part == "exploded":
            camera = "0,0,3,62,0,24,90"
        if part == "section":
            camera = "0,0,3,85,0,92,76"
        cmd += ["--imgsize", "1800,1400", "--camera", camera,
                "--projection", "o", "--viewall", "--autocenter",
                "--colorscheme", "Tomorrow"]
    else:
        cmd += ["--export-format", "binstl", "--backend", "CGAL"]
    cmd.append(str(MODEL))
    result = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    (HERE / (name + ".log")).write_text(result.stdout + result.stderr)
    if result.returncode:
        raise RuntimeError(f"Export failed for {name}: {result.stderr}")
    print(f"Exported {name}", flush=True)
    return name

def inspect(path):
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + 50*n:
        raise ValueError(f"Unexpected STL format: {path}")
    vertices = set()
    edge_faces = defaultdict(list)
    directed = Counter()
    volume = 0.0
    degenerate = 0
    mins = [math.inf]*3
    maxs = [-math.inf]*3
    for i in range(n):
        row = struct.unpack_from("<12fH", data, 84 + 50*i)
        a, b, c = [tuple(row[j:j+3]) for j in (3,6,9)]
        for p in (a,b,c):
            vertices.add(p)
            for axis in range(3):
                mins[axis] = min(mins[axis], p[axis])
                maxs[axis] = max(maxs[axis], p[axis])
        ab = [b[j]-a[j] for j in range(3)]
        ac = [c[j]-a[j] for j in range(3)]
        cross = [ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2], ab[0]*ac[1]-ab[1]*ac[0]]
        if sum(x*x for x in cross) < 1e-18:
            degenerate += 1
        volume += (a[0]*(b[1]*c[2]-b[2]*c[1])
                   - a[1]*(b[0]*c[2]-b[2]*c[0])
                   + a[2]*(b[0]*c[1]-b[1]*c[0]))/6
        for p,q in ((a,b),(b,c),(c,a)):
            edge_faces[tuple(sorted((p,q)))].append(i)
            directed[(p,q)] += 1
    manifold = all(len(fs)==2 for fs in edge_faces.values())
    winding = all(directed[(p,q)] == directed[(q,p)] for p,q in directed)
    adjacent = defaultdict(set)
    for fs in edge_faces.values():
        if len(fs)==2:
            adjacent[fs[0]].add(fs[1]); adjacent[fs[1]].add(fs[0])
    remaining = set(range(n))
    components = 0
    while remaining:
        components += 1
        queue = deque([remaining.pop()])
        while queue:
            for j in adjacent[queue.popleft()]:
                if j in remaining:
                    remaining.remove(j); queue.append(j)
    return {
        "triangles": n,
        "bounds_mm": [[round(x,6) for x in mins], [round(x,6) for x in maxs]],
        "size_mm": [round(b-a,6) for a,b in zip(mins,maxs)],
        "signed_volume_mm3": round(volume,6),
        "every_edge_has_two_incident_faces": manifold,
        "opposed_winding_on_shared_edges": winding,
        "degenerate_triangles": degenerate,
        "connected_surface_components": components,
        "euler_characteristic": len(vertices)-len(edge_faces)+n,
        "mesh_checks_pass": manifold and winding and degenerate==0 and components==1 and volume>0,
    }

def clearance(wall):
    # XY check includes the rounded cavity corners; component zones conservatively
    # occupy the full board footprint, each extending 2.05 mm away from its face.
    iw, il, ir = 12-2*wall, 30-2*wall, 1.2-wall
    corner_dx = max(0, 5-(iw/2-ir))
    corner_dy = max(0, 14-(il/2-ir))
    corner_margin = ir-math.hypot(corner_dx, corner_dy)
    return {
        "outer_mm": [12,30,6],
        "wall_mm": wall,
        "cavity_xy_mm": [round(iw,3),round(il,3)],
        "board_bottom_z_mm": 2.8,
        "board_top_z_mm": 3.2,
        "available_above_board_mm": round(6-wall-3.2,3),
        "available_below_board_mm": round(2.8-wall,3),
        "assumed_component_height_each_side_mm": 2.05,
        "remaining_component_to_shell_each_side_mm": round(2.8-wall-2.05,3),
        "board_to_side_flat_clearance_mm": round((iw-10)/2,3),
        "board_to_end_flat_clearance_mm": round((il-28)/2,3),
        "board_corner_radial_margin_mm": round(corner_margin,6),
        "nominal_envelopes_fit": corner_margin>0 and 2.8-wall-2.05>0,
        "note": "Nominal envelopes only; excludes tolerances, adhesive, insulation, solder and wires.",
    }

if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=3) as pool:
        names = list(pool.map(export,JOBS))
    meshes = {n:inspect(HERE/n) for n in names if n.endswith(".stl")}
    masses = {}
    for key,a,b in [("thin_02", "top_thin_02_concept.stl", "bottom_thin_02_concept.stl"),
                    ("ground_06", "top_ground_06.stl", "bottom_ground_06.stl")]:
        vol = meshes[a]["signed_volume_mm3"] + meshes[b]["signed_volume_mm3"]
        masses[key] = {
            "two_shell_halves_volume_mm3": round(vol,6),
            "assumed_density_g_cm3": 1.4,
            "ideal_mass_g_at_assumed_density": round(vol*0.0014,4),
            "note": "Illustrative density, not a selected material or weighed flight mass. Excludes tape, insulation, strain relief, PCB and wires.",
        }
    report = {
        "scope": "PCB-only protective cover; not the complete butterfly",
        "status": "Concept geometry; no physical test or manufacturing validation",
        "meshes": meshes,
        "clearance": {"thin_02":clearance(0.2), "ground_06":clearance(0.6)},
        "ideal_geometric_mass": masses,
        "limits": ["No self-intersection or manufacturing-tolerance guarantee from basic mesh checks",
                   "No retention, insulation, strain relief, thermal or flight validation"],
    }
    (HERE/"geometry_check.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    assert all(m["mesh_checks_pass"] for m in meshes.values()), "Mesh check failed"
    assert all(c["nominal_envelopes_fit"] for c in report["clearance"].values()), "Envelope fit failed"
    print("Wrote geometry_check.json. Geometry checks do not establish manufacturability or flight.")
