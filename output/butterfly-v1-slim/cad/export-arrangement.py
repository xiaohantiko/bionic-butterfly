#!/usr/bin/env python3
"""Render the additional spatial-arrangement study, leaving existing cover files unchanged."""
from pathlib import Path
import os
import subprocess

HERE = Path(__file__).resolve().parent
OPENSCAD = os.environ.get("BUTTERFLY_OPENSCAD", "/usr/local/bin/openscad")
for name, view, camera in [
    ("assembly-arrangement.png", "assembled", "0,5,-10,71,0,28,130"),
    ("assembly-arrangement-separated.png", "separated", "0,5,-10,73,0,43,140"),
]:
    cmd=[OPENSCAD,"--hardwarnings","-o",str(HERE/name),"-D",f'VIEW="{view}"',
         "--imgsize","1800,1600","--camera",camera,"--projection","o", "--viewall",
         "--autocenter","--colorscheme","Tomorrow",str(HERE/"assembly-arrangement.scad")]
    result=subprocess.run(cmd,cwd=HERE,capture_output=True,text=True)
    (HERE/(name+".log")).write_text(result.stdout+result.stderr)
    if result.returncode:
        raise RuntimeError(result.stderr)
    print(f"Rendered {name}")
