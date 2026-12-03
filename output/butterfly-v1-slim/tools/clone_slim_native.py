#!/usr/bin/env python3
"""Create a new LCEDA Pro V3 native project; never write back to the source.

The source is an official GUI .epro2 export. Native atoms, tombstones, library
definitions and PCB/SCH associations are preserved. Only local document UUIDs,
project titles, the outline, an explicit full placement plan and blank PCB
Value fields are changed. GUI import and exported ENET remain acceptance gates.
"""
import argparse
import copy
import hashlib
import json
import math
import uuid
import zipfile
from collections import Counter
from pathlib import Path


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_native(data):
    import io
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None, 'Bad input ZIP CRC'
        entries = {name: z.read(name) for name in z.namelist()}
    names = [name for name in entries if name.endswith('.epru')]
    assert len(names) == 1 and 'project2.json' in entries
    docs, current = [], None
    for lineno, line in enumerate(entries[names[0]].decode().splitlines(), 1):
        if not line.strip():
            continue
        outer, body = line.split('||', 1)
        outer = json.loads(outer)
        deleted = body == '|'
        if deleted:
            body = None
        else:
            body, end = json.JSONDecoder().raw_decode(body)
            assert line.split('||', 1)[1][end:] in ('|', ''), lineno
        if outer['type'] == 'DOCHEAD':
            assert not deleted
            current = {'envelope': outer, 'head': body, 'rows': []}
            docs.append(current)
        else:
            assert current is not None
            current['rows'].append({'envelope': outer, 'data': body,
                                    'deleted': deleted})
    assert len({d['head']['uuid'] for d in docs}) == len(docs), 'Repeated doc block: review CRDT first'
    return entries, names[0], docs


def remap(value, mapping):
    if isinstance(value, str):
        return mapping.get(value, value)
    if isinstance(value, list):
        return [remap(v, mapping) for v in value]
    if isinstance(value, dict):
        return {mapping.get(k, k): remap(v, mapping) for k, v in value.items()}
    return value


def live(doc, kind):
    return [r for r in doc['rows'] if not r['deleted'] and r['envelope']['type'] == kind]


def attrs_by_parent(doc):
    result = {}
    for r in live(doc, 'ATTR'):
        d = r['data']
        result.setdefault(d.get('parentId'), {})[d['key']] = r
    return result


def serialize(docs):
    lines = []
    # EOF BLOB in the real export is unterminated. Every output atom is terminated.
    for doc in sorted(docs, key=lambda d: d['head']['docType'] == 'BLOB'):
        lines.append(compact(doc['envelope']) + '||' + compact(doc['head']) + '|\n')
        for r in doc['rows']:
            body = '' if r['deleted'] else compact(r['data'])
            lines.append(compact(r['envelope']) + '||' + body + '|\n')
    return ''.join(lines).encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--layout', type=Path, required=True)
    p.add_argument('--enet', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--title', default='Butterfly_V1_Slim')
    args = p.parse_args()
    assert args.source.resolve() != args.output.resolve()
    assert not args.output.exists(), 'Refusing to overwrite an existing project package'
    report_path = args.output.with_suffix('.report.json')
    assert not report_path.exists(), 'Refusing to overwrite an existing report'
    original_bytes = args.source.read_bytes()
    entries, old_log, source_docs = read_native(original_bytes)
    layout = json.loads(args.layout.read_text())
    placements = layout['placements']
    assert isinstance(placements, dict) and len(placements) == 52
    expected_enet = json.loads(args.enet.read_text())
    enet_refs = {v['props']['Designator']: v for v in expected_enet['components'].values()}
    assert len(enet_refs) == 52

    nonce = uuid.uuid4().hex
    mapping = {d['head']['uuid']: sha((nonce + ':' + d['head']['uuid']).encode())[:16]
               for d in source_docs if d['head']['uuid'] not in ('CONFIG', 'BLOB')}
    assert len(set(mapping.values())) == len(mapping)
    assert not set(mapping).intersection(mapping.values())
    docs = remap(copy.deepcopy(source_docs), mapping)
    allowed_rows = set()
    pcb = next(d for d in docs if d['head']['docType'] == 'PCB')
    pcb_uuid = pcb['head']['uuid']
    by_id = {d['head']['uuid']: d for d in docs}
    components = live(pcb, 'COMPONENT')
    assert len(components) == 52 and len(live(pcb, 'PAD_NET')) == 183
    attrs = attrs_by_parent(pcb)
    pcb_refs = {attrs[r['envelope']['id']]['Designator']['data']['value']: r for r in components}
    assert set(pcb_refs) == set(placements) == set(enet_refs)

    def allow(doc, row):
        allowed_rows.add((doc['head']['uuid'], row['envelope']['type'], row['envelope'].get('id')))

    for d in docs:
        kind = d['head']['docType']
        if kind in ('BOARD', 'SCH', 'PCB'):
            row = live(d, 'META')[0]
            row['data']['title'] = {'BOARD': 'Slim_Board_10x28', 'SCH': args.title,
                                   'PCB': args.title + '_DRAFT'}[kind]
            allow(d, row)

    outlines = [r for r in live(pcb, 'POLY') if r['data'].get('layerId') == 11]
    assert len(outlines) == 1
    outlines[0]['data']['path'] = [0, 0, 'L', 0, round(28 / .0254, 8),
                                  round(10 / .0254, 8), round(28 / .0254, 8),
                                  round(10 / .0254, 8), 0, 0, 0]
    allow(pcb, outlines[0])

    fills, missing_value_fields = [], []
    layer_pairs = {1: 2, 2: 1, 3: 4, 4: 3, 5: 6, 6: 5, 7: 8, 8: 7, 9: 10, 10: 9}
    for ref, row in pcb_refs.items():
        plan, old = placements[ref], copy.deepcopy(row['data'])
        assert plan.get('ref', ref) == ref
        assert plan.get('id', row['envelope']['id']) == row['envelope']['id'], ('ID mismatch', ref)
        assert plan['layer'] in (1, 2)
        assert all(math.isfinite(plan[k]) for k in ('xMm', 'yMm', 'rotation'))
        assert 0 <= plan['xMm'] <= 10 and 0 <= plan['yMm'] <= 28, ('Origin outside outline', ref)
        row['data'].update(x=round(plan['xMm'] / .0254, 8), y=round(plan['yMm'] / .0254, 8),
                           angle=plan['rotation'] % 360, layerId=plan['layer'])
        desired_value = enet_refs[ref]['props'].get('Value')
        at = row['data'].get('attrs', {})
        if desired_value not in (None, ''):
            if 'Value' in at and at['Value'] in (None, ''):
                at['Value'] = desired_value
                fills.append({'ref': ref, 'value': desired_value})
            elif 'Value' not in at:
                missing_value_fields.append(ref)
        allow(pcb, row)
        for ar in attrs[row['envelope']['id']].values():
            ad = ar['data']
            if ad.get('x') is not None or ad.get('y') is not None:
                assert ad.get('key') == 'Designator', ('Unexpected positioned property', ref, ad)
                assert abs(ad['x'] - old['x']) < .001 and abs(ad['y'] - old['y']) < .001
                ad.update(x=row['data']['x'], y=row['data']['y'])
            if old['layerId'] != plan['layer'] and ad.get('layerId') in layer_pairs:
                ad['layerId'] = layer_pairs[ad['layerId']]
            allow(pcb, ar)

    # Actual V1 fixes must survive the new project intact.
    sch_refs = {}
    pages = [d for d in docs if d['head']['docType'] == 'SCH_PAGE']
    assert len(pages) == 3
    for page in pages:
        at = attrs_by_parent(page)
        for row in live(page, 'COMPONENT'):
            props = at.get(row['envelope']['id'], {})
            ref = props.get('Designator', {}).get('data', {}).get('value')
            if ref in enet_refs:
                assert ref not in sch_refs
                sch_refs[ref] = props
        assert not any(isinstance(r['data'].get('fontSize'), (int, float)) and
                       r['data']['fontSize'] >= 100 for r in live(page, 'ATTR'))
        meta = live(page, 'META')[0]['data']
        assert meta['schematic'] in by_id
    assert len(sch_refs) == 52
    for ref, value in {'C1': '100nF', 'C11': '1uF', 'C13': '100nF'}.items():
        assert sch_refs[ref]['Value']['data']['value'] == value
    board_uuid = live(pcb, 'META')[0]['data']['board']
    assert by_id[board_uuid]['head']['docType'] == 'BOARD'
    sch = next(d for d in docs if d['head']['docType'] == 'SCH')
    assert live(sch, 'META')[0]['data']['board'] == board_uuid
    # Exhaustive semantic check: all atoms outside the explicit edit set unchanged.
    inverse = {v: k for k, v in mapping.items()}
    normalized = remap(docs, inverse)
    for before, after, cloned in zip(source_docs, normalized, docs):
        assert before['head'] == after['head'] and before['envelope'] == after['envelope']
        assert len(before['rows']) == len(after['rows'])
        for br, ar, cr in zip(before['rows'], after['rows'], cloned['rows']):
            ident = (cloned['head']['uuid'], cr['envelope']['type'], cr['envelope'].get('id'))
            assert br['envelope'] == ar['envelope'] and br['deleted'] == ar['deleted']
            if ident not in allowed_rows:
                assert br == ar, ('Unexpected native change', ident)
            else:
                expected = copy.deepcopy(br['data'])
                kind = cr['envelope']['type']
                fields = {'META': ('title',), 'POLY': ('path',),
                          'COMPONENT': ('x', 'y', 'angle', 'layerId'),
                          'ATTR': ('x', 'y', 'layerId')}[kind]
                for field in fields:
                    if field in ar['data']:
                        expected[field] = ar['data'][field]
                if kind == 'COMPONENT' and expected.get('attrs', {}).get('Value') in (None, ''):
                    if 'Value' in expected.get('attrs', {}):
                        expected['attrs']['Value'] = ar['data']['attrs']['Value']
                assert expected == ar['data'], ('Unexpected edit inside permitted row', ident)
    source_pcb = next(d for d in source_docs if d['head']['docType'] == 'PCB')
    for kind in ('PAD_NET', 'NET', 'LAYER', 'LAYER_PHYS', 'RULE', 'RULE_TEMPLATE'):
        assert live(source_pcb, kind) == remap(live(pcb, kind), inverse), kind
    assert not any(live(pcb, kind) for kind in ('TRACK', 'VIA', 'FILL', 'POUR'))

    project = json.loads(entries['project2.json'])
    project['title'] = args.title
    out_entries = {'project2.json': (json.dumps(project, ensure_ascii=False, indent=2) + '\n').encode(),
                   args.title + '.epru': serialize(docs)}
    old_pcb_uuid = source_pcb['head']['uuid']
    for name, data in entries.items():
        if name in ('project2.json', old_log):
            continue
        if name.endswith('/'):
            out_entries[name] = data
            continue
        if name.startswith('IMAGE/'):
            path = Path(name)
            if path.stem == old_pcb_uuid:
                continue  # Old 22x14 PCB thumbnail is misleading; GUI regenerates it.
            name = str(path.with_name(mapping.get(path.stem, path.stem) + path.suffix))
        out_entries[name] = data
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents accidental replacement of an existing export.
    with zipfile.ZipFile(args.output, 'x', zipfile.ZIP_DEFLATED) as z:
        for name, data in out_entries.items():
            z.writestr(name, data)
    _, _, reread = read_native(args.output.read_bytes())
    assert reread == sorted(docs, key=lambda d: d['head']['docType'] == 'BLOB')
    assert args.source.read_bytes() == original_bytes, 'Source was changed externally during operation'
    report = {
        'source': str(args.source.resolve()), 'sourceSha256': sha(original_bytes),
        'output': str(args.output.resolve()), 'outputSha256': sha(args.output.read_bytes()),
        'projectTitle': args.title, 'layout': str(args.layout.resolve()),
        'layoutSha256': sha(args.layout.read_bytes()), 'allLocalDocumentUuidsRemapped': mapping,
        'pcbUuid': pcb_uuid, 'boardUuid': board_uuid, 'schematicUuid': sch['head']['uuid'],
        'schematicPages': [{'uuid': d['head']['uuid'], **live(d, 'META')[0]['data']} for d in pages],
        'documentCounts': dict(Counter(d['head']['docType'] for d in docs)),
        'schematicComponents': 52, 'pcbComponents': 52, 'pcbPadNets': 183,
        'pcbNets': len(live(pcb, 'NET')), 'outlineMm': [10, 28],
        'pcbBlankValuesFilled': fills, 'pcbMissingValueFieldsPreserved': missing_value_fields,
        'correctedSchematicValuesPreserved': {'C1': '100nF', 'C11': '1uF', 'C13': '100nF'},
        'tombstoneCountPreserved': sum(r['deleted'] for d in docs for r in d['rows']),
        'allNonEditedNativeAtomsSemanticallyPreserved': True,
        'librariesUnchangedExceptLocalDocumentReferenceRemapping': True,
        'pinNetAssignmentsUnchanged': True, 'physicalStackUnchanged': True,
        'originalSourceUnchanged': True, 'stalePcbThumbnailOmitted': True,
        'actualGuiImportVerified': False, 'actualGuiENETVerified': False,
        'manufacturingRelease': False,
        'importInstruction': 'Import into a NEW local project named Butterfly_V1_Slim; never select or merge into the V1 project.'
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('output', 'pcbUuid', 'boardUuid', 'schematicUuid', 'schematicPages', 'pcbBlankValuesFilled')}, ensure_ascii=False, indent=2))
    print('Report:', report_path.resolve())


if __name__ == '__main__':
    main()
