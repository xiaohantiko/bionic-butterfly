#!/usr/bin/env python3
"""Package only current bench deliverables; exclude caches and historical EDA."""
import hashlib
import json
from pathlib import Path
import re
import zipfile

BENCH=Path(__file__).resolve().parent
PROJECT=BENCH.parent
DEST=PROJECT.parent/"butterfly-v3-bench-package.zip"
PREFIX="Butterfly-V3-bench/"
entries={}
allowed={".py",".json",".jsonl",".md",".txt",".stl",".scad",".svg",".png",".blend"}
for directory in (BENCH,PROJECT/"research"):
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.suffix in allowed and "__pycache__" not in path.parts:
            entries[str(path.relative_to(PROJECT))]=path.read_bytes()
entries["README.md"]=("# 蝴蝶 V3 地面试验台制作包\n\n"
    "从[制作说明](bench/README.md)开始；[打印与装配](bench/cad/README.md)，"
    "[接线图](bench/electronics/wiring.md)。\n\n"
    "本包是单翼地面工具，含4个STL、OpenSCAD源、Pico 2测试固件、电脑CLI、"
    "离线仿真、测试源码及数字验证记录。新增[Blender可编辑夹具](bench/blender/README.md)。最终机载主控仍自研。\n\n"
    "配置默认禁止输出。未采购、未刷板、未打印/通电、未做带翼或飞行测试。"
    "驱动器准确规格及实物验收仍需完成。\n\n"
    "SHA256SUMS.txt可校验包内文件；重新打包可运行bench/package.py。\n").encode()
assert json.loads(entries["bench/firmware/servo_profile.json"])["confirmed"] is False
assert json.loads(entries["bench/validation/software-validation.json"])["overall"]=="PASS_DIGITAL_CHECKS_ONLY"
broken=[]
for name,data in entries.items():
    if not name.endswith(".md"):continue
    for target in re.findall(r"\]\(([^)]+)\)",data.decode("utf-8")):
        if "://" in target or target.startswith("#"):continue
        resolved=(PROJECT/Path(name).parent/target.split("#")[0]).resolve()
        relative=str(resolved.relative_to(PROJECT))
        if relative not in entries:broken.append((name,target))
assert not broken,broken
manifest="".join(hashlib.sha256(data).hexdigest()+"  "+name+"\n" for name,data in sorted(entries.items()))
entries["SHA256SUMS.txt"]=manifest.encode()
with zipfile.ZipFile(DEST,"w",zipfile.ZIP_DEFLATED) as archive:
    for name,data in entries.items():archive.writestr(PREFIX+name,data)
with zipfile.ZipFile(DEST) as archive:
    assert archive.testzip() is None
    for name,data in entries.items():assert archive.read(PREFIX+name)==data
report=dict(status="PASS_PACKAGE_CONTENTS",file=DEST.name,file_count=len(entries),
            bytes=DEST.stat().st_size,sha256=hashlib.sha256(DEST.read_bytes()).hexdigest(),
            crc_verified=True,internal_markdown_links_verified=True,
            unconfirmed_profile_preserved=True,physical_tests_performed=False)
DEST.with_suffix(".validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print(json.dumps(report,ensure_ascii=False,indent=2))
