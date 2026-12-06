"""Build the updated two-sheet simulation project and independent library.

Usage: python build_simulation.py ORIGINAL_RUN.epro2 ORIGINAL_MODELS.elib EMPTY_OUTPUT_DIR
Uses the Python standard library. It does not modify the input files or CAD installation.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile, ZIP_DEFLATED

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("portable_src", type=Path)
parser.add_argument("library_src", type=Path)
parser.add_argument("out", type=Path)
args = parser.parse_args()
portable_src, library_src, out = args.portable_src, args.library_src, args.out
out.mkdir(parents=True, exist_ok=True)
title = 'MB05-PWM-R49-105K'
library = title + '-Models'
model = 'MB05_R49_105K'
def uid(name, length=32):
    return sha256((title + '/' + name).encode()).hexdigest()[:length]
def compact(data):
    return json.dumps(data, separators=(',', ':'), ensure_ascii=False)
def open_db(path):
    return sqlite3.connect(f'file:{path}?mode=ro', uri=True)
def require_new(dest, template):
    if dest.exists(): raise FileExistsError(dest)
    with open_db(template) as src, sqlite3.connect(dest) as dst:
        src.backup(dst)
portable = out / (title + '.epro2')
dbfile = out / (library + '.elib')
if portable.exists():
    raise FileExistsError(portable)
require_new(dbfile, library_src)
with sqlite3.connect(dbfile) as db:
    rows = db.execute('select uuid,dataStr from components where docType=7').fetchall()
    assert len(rows) == 1
    old_model_id, raw = rows[0]
    spec = json.loads(raw)
    oldtext = spec['modelData']
    old = 'R49 act_v act_mon 127k'
    new = 'R49 act_v act_mon 105k'
    assert oldtext.count(old) == 1
    spec['modelData'] = oldtext.replace(old, new).replace('.subckt MB05 ', '.subckt ' + model + ' ').replace('.ends MB05', '.ends ' + model)
    spec['Name'] = model
    spec['description'] = 'R49 105 kΩ / R50 10 kΩ；两路舵机相同负载阶跃'
    model_id = uid('spice')
    db.execute('update components set uuid=?, title=?, display_title=?, description=?, dataStr=?, modifier_uuid=?, creator_uuid=?, owner_uuid=? where uuid=?',
               (model_id,model.lower(),model,spec['description'],compact(spec),library,library,library,old_model_id))
    db.commit()
    assert db.execute('pragma integrity_check').fetchone()==('ok',)

with ZipFile(portable_src) as src:
    meta = json.loads(src.read('project2.json'))
    records = src.read(next(n for n in src.namelist() if n.endswith('.epru'))).decode()
changes={'0002d85b94c6120847c93c28b8c28a0c':uid('symbol'),
         '7842dcbf4807099c0c5252dd5d9c67c7':uid('device'),
         'b84811e93d224efc':uid('power',16), 'b057bef6b71f2504':uid('pwm',16),
         old_model_id:model_id,'MB05-MCU-PWM-Models':library,'MB05':model,'MB05.1':model+'.1'}
for key,value in changes.items():
    assert ('"'+key+'"') in records, key
    records=records.replace('"'+key+'"','"'+value+'"')
# A readable identifier on each schematic leaves the original probe assignment intact.
oldcap='负载阶跃 22 ms；输入指令 1 / 21 / 41 ms；故障后无解锁沿。'
newcap='R49 = 105 kΩ，R50 = 10 kΩ。负载阶跃 22 ms，左右输入 1 / 21 / 41 ms。'
assert records.count(oldcap)==2
records=records.replace(oldcap,newcap)
with ZipFile(portable,'w',compression=ZIP_DEFLATED) as z:
    z.writestr('project2.json',compact(dict(meta,title=title)))
    z.writestr(title+'.epru',records)
