"""Reconstruct copper connectivity from the MB05 fabrication artwork at 10 µm/pixel.

Takes the same positional arguments as audit_cam.py. Run the geometric audit first.
Dependencies: gerbonara, numpy, Pillow, scipy and the rsvg-convert executable.
"""

import argparse
from collections import defaultdict
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile

import gerbonara
import numpy as np
from PIL import Image
from scipy import ndimage

from audit_cam import board_geometry, materials


def check(repo, source, cam, pixel_um):
    _, vias, pads, _, slots, source_hash = board_geometry(source, repo.resolve())
    files = materials(cam)
    terminals = {(ref, number, x, y): net for ref, number, net, x, y in pads}
    plated = list(vias) + [(x, y) for x, y, _, _ in slots]
    width, height = round(70000 / pixel_um), round(56000 / pixel_um)
    parents = {}

    def root(region):
        parents.setdefault(region, region)
        while region != parents[region]:
            parents[region] = parents[parents[region]]
            region = parents[region]
        return region

    layer_stats = []
    plated_hits = []
    terminals_on_top = {}
    with tempfile.TemporaryDirectory() as temp:
        for layer in range(1, 7):
            attr = f"%TF.FileFunction,Copper,L{layer},".encode()
            name, data = next((name, data) for name, data in files.items() if attr in data)
            path = Path(temp) / name
            path.write_bytes(data)
            graphic = gerbonara.GerberFile.open(path)
            svg = str(graphic.to_svg(force_bounds=((100, -156), (170, -100)), fg="black", bg="white"))
            render = subprocess.run(
                [
                    "rsvg-convert",
                    "--width",
                    str(width),
                    "--height",
                    str(height),
                    "--background-color",
                    "white",
                ],
                input=svg.encode(),
                capture_output=True,
                check=True,
            )
            copper = np.asarray(Image.open(io.BytesIO(render.stdout)).convert("L")) < 128
            if copper.shape != (height, width):
                raise ValueError(f"Unexpected raster dimensions {copper.shape}")
            regions, count = ndimage.label(copper)

            def region_at(x, y):
                row = int((-100 - y) * height / 56)
                column = int((x - 100) * width / 70)
                tag = int(regions[row, column])
                if not tag:
                    raise ValueError(f"L{layer}: expected copper at {x:g},{y:g}")
                return layer, tag

            plated_hits.append([region_at(x, y) for x, y in plated])
            if layer == 1:
                terminals_on_top = {t: region_at(t[2], t[3]) for t in terminals}
            layer_stats.append(
                {
                    "layer": layer,
                    "file": name,
                    "positive_pixel_fraction": float(copper.mean()),
                    "regions_on_layer": int(count),
                }
            )
            del copper, regions

    for column in zip(*plated_hits):
        for region in column[1:]:
            parents[root(column[0])] = root(region)
    by_net, by_region = defaultdict(set), defaultdict(set)
    for terminal, net in terminals.items():
        region = root(terminals_on_top[terminal])
        by_net[net].add(region)
        by_region[region].add(net)
    return {
        "method": "Gerbonara + librsvg, 50% copper threshold; label 4-connected pixel islands on each physical layer; join islands only at plated holes and slots verified by audit_cam.py. The source supplies expected terminal nets. Gerber net labels are not used to infer conductivity.",
        "pixel_grid": {"width": width, "height": height, "nominal_um": pixel_um},
        "scope": "finished artwork sampled on a finite grid; no subpixel defect, plating quality or impedance guarantee",
        "pcb_sha256": source_hash,
        "cam_zip_sha256": hashlib.sha256(cam.read_bytes()).hexdigest() if cam.is_file() else None,
        "layers": layer_stats,
        "pad_contacts": len(terminals),
        "named_nets": sum(not n.startswith("unconnected-") for n in by_net),
        "individual_nc_contacts": sum(n.startswith("unconnected-") for n in by_net),
        "plated_via_sites": len(vias),
        "plated_slot_sites": len(slots),
        "opens": {n: len(regions) for n, regions in by_net.items() if len(regions) > 1},
        "shorts": [sorted(nets) for nets in by_region.values() if len(nets) > 1],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("repo", "source", "cam", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--pixel-um", type=int, default=10, choices=(10, 15, 20))
    args = parser.parse_args()
    result = check(args.repo, args.source, args.cam, args.pixel_um)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(args.out, "opens", result["opens"], "shorts", result["shorts"])
    if result["opens"] or result["shorts"]:
        raise SystemExit(1)
