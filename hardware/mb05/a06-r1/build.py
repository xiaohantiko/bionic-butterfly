"""Apply the R49 assembly change to MB0.5's frozen six-layer sources."""
import csv
import hashlib
import json
from itertools import product
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

OUT = Path(__file__).resolve().parent
BASE = OUT.parent
MODEL = 'Butterfly-MB05-PCB-Bench-A06-R1'
OLD, NEW = '127k 0.1%', '105k 0.1%'
PART = 'YAGEO RT0603BRD07105KL'
NATIVE = BASE / 'native/Butterfly-MB05-PCB-Bench.epro2'
KICAD = BASE / 'kicad/Butterfly-MB05-Bench-KiCad.zip'


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def save_zip(path, files):
    with ZipFile(path, 'w') as archive:
        for name, content in files.items():
            info = ZipInfo(name, (2026, 12, 6, 0, 0, 0))
            archive.writestr(info, content, compress_type=ZIP_DEFLATED)


def read_native(archive):
    with ZipFile(archive) as z:
        project = json.loads(z.read('project2.json'))
        text = z.read(next(n for n in z.namelist() if n.endswith('.epru'))).decode()
    docs = []
    for line in text.splitlines():
        header, data = map(json.loads, line.removesuffix('|').split('||', 1))
        if header['type'] == 'DOCHEAD':
            docs.append([])
        docs[-1].append([header, data])
    return project, docs


def kind(doc):
    return doc[0][1]['docType']


def meta(doc):
    return next(v for h, v in doc if h['type'] == 'META')


def instance(doc, ref):
    attrs = [v for h, v in doc if h['type'] == 'ATTR']
    owner = [v['parentId'] for v in attrs if v['key'] == 'Designator' and v['value'] == ref]
    if not owner:
        return None
    assert len(owner) == 1
    return {v['key']: v for v in attrs if v['parentId'] == owner[0]}


def build_native():
    project, docs = read_native(NATIVE)
    symbols = {kind(d): d for d in docs if meta(d).get('title') in ('BFV3_R49', 'BFV3_R49_DEVICE')}
    device, symbol = symbols['DEVICE'], symbols['SYMBOL']
    renamed = {doc[0][1]['uuid']: hashlib.sha256((MODEL + key).encode()).hexdigest()[:32]
               for key, doc in symbols.items()}
    meta(device)['title'] += '_A06R1'
    meta(symbol)['title'] += '_A06R1'
    assert meta(device)['attributes']['Name'] == OLD
    meta(device)['attributes']['Name'] = NEW
    symbol_name = next(v for h, v in symbol if h['type'] == 'ATTR' and v['key'] == 'Name')
    assert symbol_name['value'] == OLD
    symbol_name['value'] = NEW
    sheet_instance, = [r for d in docs if kind(d) == 'SCH_PAGE' and (r := instance(d, 'R49'))]
    for key in ('Name', 'Value'):
        assert sheet_instance[key]['value'] == OLD
        sheet_instance[key]['value'] = NEW
    pcb, = [d for d in docs if kind(d) == 'PCB']
    pcb_r49 = instance(pcb, 'R49')
    assert 'Value' not in pcb_r49
    ticket = max(h['ticket'] for h, _ in pcb[1:]) + 1
    pcb[0][0]['ticket'] = ticket + 1
    pcb.append([{'type':'ATTR','id': f'e{ticket}', 'ticket':ticket},
                dict(pcb_r49['Designator'], key='Value', value=NEW, zIndex=ticket - 1)])
    project.update(title=MODEL, introduction='MB0.5 A06-R1, six-layer bench board, R49 = 105 kOhm.')
    lines = [compact(h)+'||'+compact(v)+'|' for doc in docs for h, v in doc]
    text = '\n'.join(lines) + '\n'
    for old, new in renamed.items():
        text = text.replace(old, new)
    archive = OUT / (MODEL + '.epro2')
    save_zip(archive, {'project2.json': compact(project), MODEL+'.epru': text})
    return archive


def build_kicad():
    # The released six-layer package contains its editable sheets, routed board and libraries.
    changed = {'inhibit.kicad_sch': 2, 'MB05.kicad_sym': 1, 'Butterfly-MB05.kicad_pcb': 1}
    files = {}
    with ZipFile(KICAD) as z:
        for name in z.namelist():
            content = z.read(name)
            qty = changed.get(name.split('/')[-1], 0)
            assert content.count(OLD.encode()) == qty
            files[name.replace('Butterfly-MB05-Bench/', MODEL+'/')] = content.replace(OLD.encode(), NEW.encode())
    archive = OUT / (MODEL + '-KiCad.zip')
    save_zip(archive, files)
    return archive


def build_parts():
    design = json.loads((BASE/'design.json').read_text())
    r49, = [c for c in design['components'] if c['ref'] == 'R49']
    assert r49['value'] == OLD and [p['net'] for p in r49['pins']] == ['ACT_V','ACT_MON']
    r49.update(value=NEW, note=PART+'; KST A06 V6.0 assembly.')
    design.update(revision='V3-MB-0.5-A06-R1', title='Butterfly MB0.5 A06-R1 six-layer bench board', date='2026-12-06')
    save_json(OUT/'design.json', design)
    with (BASE/'power-bom.csv').open(newline='') as old, (OUT/'bom.csv').open('w', newline='') as new:
        reader = csv.DictReader(old)
        writer = csv.DictWriter(new, fieldnames=reader.fieldnames, lineterminator='\n')
        writer.writeheader()
        for row in reader:
            if row['Ref'] == 'R49':
                assert row['Value'] == OLD
                row.update(Value=NEW, Engineering_note=r49['note'])
            writer.writerow(row)
    return design


def check(archive, kicad, design):
    _, before = read_native(NATIVE)
    _, after = read_native(archive)
    old_board, = [d for d in before if kind(d) == 'PCB']
    board, = [d for d in after if kind(d) == 'PCB']
    copper = {'PAD_NET', 'LINE', 'VIA', 'POLY', 'POUR', 'NET', 'LAYER'}
    before_geometry = [row for row in old_board if row[0]['type'] in copper]
    assert [row for row in board if row[0]['type'] in copper] == before_geometry
    footprints = [d for d in after if kind(d) == 'FOOTPRINT']
    assert footprints == [d for d in before if kind(d) == 'FOOTPRINT']
    refs = [v['value'] for h, v in board if h['type']=='ATTR' and v['key']=='Designator']
    assert set(refs) == {c['ref'] for c in design['components']} and len(refs)==147
    sheets = [d for d in after if kind(d) == 'SCH_PAGE']
    doc_by_id = {d[0][1]['uuid']: d for d in after}
    sch, = [r for d in sheets if (r := instance(d,'R49'))]
    pcb = instance(board, 'R49')
    assert sch['Value']['value'] == pcb['Value']['value'] == NEW
    assert pcb['Device']['value'] == sch['Device']['value']
    device = meta(doc_by_id[sch['Device']['value']])['attributes']
    assert device['Name'] == NEW and device['Symbol'] == sch['Symbol']['value']
    pins = {json.loads(h['id'])[2]:v['padNet'] for h,v in board if h['type']=='PAD_NET' and json.loads(h['id'])[1]==pcb['Value']['parentId']}
    assert pins == {'1':'ACT_V','2':'ACT_MON'}
    with (OUT/'bom.csv').open(newline='') as stream:
        bom = {c['Ref']: c['Value'] for c in csv.DictReader(stream)}
    assert bom == {c['ref']: c['value'] for c in design['components']}
    with ZipFile(kicad) as z:
        assert z.testzip() is None
        assert z.read(MODEL+'/Butterfly-MB05.kicad_pcb').count(NEW.encode()) == 1
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    return {'baseline_native_sha256':sha(NATIVE), 'native_sha256':sha(archive), 'kicad_zip_sha256':sha(kicad),
            'native_schematics':len(sheets), 'parts':len(refs), 'R49_schematic_and_pcb_instance_and_bom':NEW,
            'R49_mpn':PART,'R49_pad_nets':pins,'same_footprint_definitions':len(footprints),
            'unchanged_pcb_records':{t:sum(h['type']==t for h,_ in before_geometry) for t in sorted(copper)},
            'check':'Archive readback; no new board fabrication DRC or physical measurement.'}


def check_nets(archive):
    # Reuse the independent reader for actual line endpoints and PAD_NET geometry.
    checker = BASE.parents[1]/'verification/2026-12-03-system/conversion/nets.py'
    with TemporaryDirectory() as directory:
        virtual = Path(directory)/'hardware/mb05'
        (virtual/'native').mkdir(parents=True)
        (virtual/'native'/NATIVE.name).symlink_to(archive)
        for directory_name in ('review', 'layout-bench'):
            (virtual/directory_name).symlink_to(BASE/directory_name, target_is_directory=True)
        subprocess.run([sys.executable, str(checker), directory, '--out', str(OUT/'net-check.json')], check=True)


def threshold_bounds(thresholds):
    # Conservative sensitivity using initial 0.1% resistor tolerances and +/-25 nA at INA+.
    return [round(fn(v * (1 + upper/lower) + bias*upper
                     for v, upper, lower, bias in product(thresholds, (104895,105105),
                                                          (9990,10010), (-25e-9,25e-9))), 6)
            for fn in (min,max)]


if __name__ == '__main__':
    design = build_parts()
    archive = build_native()
    kicad = build_kicad()
    result = check(archive, kicad, design)
    check_nets(archive)
    result['falling_trip_V_typical'] = round(0.3945 * 11.5, 6)
    result['rising_trip_V_typical'] = round(0.400 * 11.5, 6)
    result['falling_trip_V_sensitivity'] = threshold_bounds((0.387,0.400))
    result['rising_trip_V_sensitivity'] = threshold_bounds((0.396,0.404))
    save_json(OUT/'hardware-readback.json', result)
    print(json.dumps(result, indent=2))
