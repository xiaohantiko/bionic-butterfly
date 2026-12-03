#!/usr/bin/env python3
"""Reproduce software tests and optional MicroPython bytecode compilation."""
import argparse
import hashlib
import json
from pathlib import Path
import py_compile
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("--mpy-cross",help="optional explicit path to MicroPython 1.29 compiler")
args=p.parse_args()
out=HERE/"validation"
out.mkdir(exist_ok=True)
tests=subprocess.run([sys.executable,"-m","unittest","discover","-s",str(HERE/"tests"),"-v"],capture_output=True,text=True)
(out/"unittest.txt").write_text(tests.stdout+tests.stderr)
report=dict(scope="Software-only; no USB, GPIO, powered actuator, printing or flight tests",
            unittest_exit_code=tests.returncode,cpython_version=sys.version.split()[0],
            micropython_compile="NOT_RUN",files_sha256={})
sources=[HERE/"firmware/bench_core.py",HERE/"firmware/main.py",HERE/"host/bench_cli.py"]
with tempfile.TemporaryDirectory(prefix="butterfly-compile-") as temp:
    for index,source in enumerate(sources):
        py_compile.compile(str(source),cfile=str(Path(temp)/(str(index)+".pyc")),doraise=True)
        report["files_sha256"][str(source.relative_to(HERE))]=hashlib.sha256(source.read_bytes()).hexdigest()
    report["cpython_syntax"]="PASS"
    if args.mpy_cross:
        version=subprocess.run([args.mpy_cross,"--version"],capture_output=True,text=True,check=True)
        report["mpy_cross_version"]=(version.stdout+version.stderr).strip()
        for source in sources[:2]:
            subprocess.run([args.mpy_cross,"-o",str(Path(temp)/(source.stem+".mpy")),str(source)],capture_output=True,text=True,check=True)
        report["micropython_compile"]="PASS_BYTECODE_SYNTAX_ONLY"
simulation=subprocess.run([sys.executable,str(HERE/"host/bench_cli.py"),"simulate","--out",str(out/"simulation.jsonl")],capture_output=True,text=True)
report["simulation_exit_code"]=simulation.returncode
records=[json.loads(line) for line in (out/"simulation.jsonl").read_text().splitlines()]
assert all(r["kind"]=="SIMULATION" and r["measured_angle_deg"] is None and r["measured_current_a"] is None for r in records)
assert records[0]["commanded_pulse_us"]==1500
assert records[-1]["commanded_pulse_us"] is None and records[-1]["state"]=="FAULT"
report["simulation_records"]=len(records)
report["overall"]="PASS_DIGITAL_CHECKS_ONLY" if tests.returncode==simulation.returncode==0 else "FAIL"
(out/"software-validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(report,ensure_ascii=False,indent=2))
raise SystemExit(0 if report["overall"]=="PASS_DIGITAL_CHECKS_ONLY" else 1)
