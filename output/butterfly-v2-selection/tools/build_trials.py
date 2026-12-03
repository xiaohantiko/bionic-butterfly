#!/usr/bin/env python3
"""Export ground-only process trials; check STL closure, volume and bounds."""
import collections
import json
import math
from pathlib import Path
import re
import shutil
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CAD = ROOT / "cad"
OPENSCAD = shutil.which("openscad") or "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD"

def stl_faces(path):
    data = path.read_bytes()
    if len(data) >= 84 and len(data) == 84 + 50 * struct.unpack_from("<I", data, 80)[0]:
        return [[struct.unpack_from("<3f", data, offset + 12 + k*12) for k in range(3)]
                for offset in range(84, len(data), 50)]
    verts = [tuple(map(float, v)) for v in re.findall(
        r"vertex\s+([-+\deE.]+)\s+([-+\deE.]+)\s+([-+\deE.]+)", data.decode())]
    assert len(verts) % 3 == 0
    return [verts[i:i+3] for i in range(0,len(verts),3)]

def inspect(path):
    faces = stl_faces(path)
    edges = collections.Counter()
    vol = 0.0
    coords = []
    for a,b,c in faces:
        coords.extend((a,b,c))
        vol += (a[0]*(b[1]*c[2]-b[2]*c[1]) + a[1]*(b[2]*c[0]-b[0]*c[2])
                + a[2]*(b[0]*c[1]-b[1]*c[0])) / 6
        for u,v in ((a,b),(b,c),(c,a)):
            edges[tuple(sorted((tuple(round(x,5) for x in u),tuple(round(x,5) for x in v))))] += 1
    low = [min(p[i] for p in coords) for i in range(3)]
    high = [max(p[i] for p in coords) for i in range(3)]
    assert all(n==2 for n in edges.values()), (path,"nonmanifold edges")
    assert vol > 0 and math.isfinite(vol), (path,"invalid volume")
    return {"file":path.name,"triangles":len(faces),"closed_edges":True,
            "bounds_mm":[low,high],"size_mm":[round(b-a,5) for a,b in zip(low,high)],
            "volume_mm3":round(vol,4),
            "ideal_mass_g_at_assumed_PLA_density_1_24":round(vol/1000*1.24,4),
            "mass_is_measured":False}

def main():
    outputs=[]
    for t in (0.4,0.6,0.8):
        outputs.append((f"plate_t{t:.2f}.stl",["PART=\"plate\"",f"T={t}"], [30,10,t]))
    for w in (0.45,0.6,0.8):
        outputs.append((f"tray_wall{w:.2f}.stl",["PART=\"tray\"",f"WALL={w}"],[30,12,4]))
    outputs.append(("rod_hole_gauge.stl",["PART=\"gauge\""],[64,26,2]))
    checks=[]
    for name,defines,size in outputs:
        args=[OPENSCAD,"-o",str(CAD/name)]
        for define in defines: args += ["-D",define]
        subprocess.run(args+[str(CAD/"h2c_process_trials.scad")],check=True,capture_output=True)
        item=inspect(CAD/name)
        assert all(abs(a-b)<0.002 for a,b in zip(item["size_mm"],size)), item
        checks.append(item)
    subprocess.run([OPENSCAD,"-o",str(CAD/"process-trials.png"),"--imgsize","1500,1000",
                    "--viewall","--autocenter","--projection","o","--colorscheme","Tomorrow",
                    str(CAD/"h2c_process_trials.scad")],check=True,capture_output=True)
    report={"status":"PASS_GEOMETRY_ONLY","scope":"Ground process coupons; no slicer, printer or flight validation",
            "parts":checks}
    (ROOT/"engineering"/"trial-geometry-validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
