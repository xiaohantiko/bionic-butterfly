#!/usr/bin/env python3
"""Structural/electrical-reference checks for generated supplementary .epro2.
These are file checks, not a substitute for loading in LCEDA and inspecting Gerber.
"""
from pathlib import Path
import json,zipfile,collections
p=Path(__file__).resolve().parent
archive=p/'Butterfly-Copper-Interfaces-V1.epro2'
manifest=json.loads((p/'interface-manifest.json').read_text())
checks=[]
def check(condition,message):
    if not condition:raise AssertionError(message)
    checks.append(message)
with zipfile.ZipFile(archive) as z:
    check(z.testzip() is None,'ZIP CRC passes')
    check(set(z.namelist())=={'project2.json','Butterfly-Copper-Interfaces-V1.epru'},'ZIP root contains project2.json and one epru; no extra enclosing folder')
    meta=json.loads(z.read('project2.json'));raw=z.read('Butterfly-Copper-Interfaces-V1.epru').decode('utf-8')
    check(meta['title']==manifest['project'],'Project title matches manifest')
docs={};cur=None
for line in raw.splitlines():
    check(line.endswith('|'),'Record terminator present')
    envelope,payload=line[:-1].split('||',1)
    a=json.loads(envelope);b=json.loads(payload)
    if a['type']=='DOCHEAD':
        check(b['uuid'] not in docs,'Document UUID is unique: '+b['uuid'])
        cur={'kind':b['docType'],'data':{},'rows':[]};docs[b['uuid']]=cur
    else:
        check(cur is not None,'Record belongs to a document')
        key=(a['type'],a['id']);check(key not in cur['data'],'No duplicate type/id in generated snapshot')
        cur['data'][key]=b;cur['rows'].append((a,b))
counts=collections.Counter(d['kind'] for d in docs.values())
check(counts=={'SYMBOL':4,'FOOTPRINT':4,'DEVICE':4,'BOARD':1,'SCH':1,'SCH_PAGE':1},'All expected 15 documents exist')
for spec in manifest['specs']:
    sym=docs[spec['symbolUuid']];fp=docs[spec['footprintUuid']];dev=docs[spec['deviceUuid']]
    pins={a['id'] for a,b in sym['rows'] if a['type']=='PIN'}
    numbers=[b['value'] for a,b in sym['rows'] if a['type']=='ATTR' and b.get('parentId') in pins and b['key']=='Pin Number']
    pads=[b for a,b in fp['rows'] if a['type']=='PAD'];expected={str(i+1) for i in range(spec['count'])}
    check(set(numbers)==expected and len(numbers)==spec['count'],spec['name']+': symbol pin numbers exact and unique')
    check({b['num'] for b in pads}==expected and len(pads)==spec['count'],spec['name']+': footprint pad numbers exact and match symbols')
    check(('PART',spec['part']) in sym['data'],spec['name']+': symbol part exists')
    for pad in pads:
        i=int(pad['num'])-1
        check(abs(pad['centerX']*.0254-i*spec['pitch'])<1e-6,spec['name']+': pad pitch in millimeters correct')
        check(abs(pad['defaultPad']['width']*.0254-spec['w'])<1e-6 and abs(pad['defaultPad']['height']*.0254-spec['h'])<1e-6,spec['name']+': pad size in millimeters correct')
        check(pad['layerId']==1 and pad['hole'] is None,spec['name']+': genuine top copper SMD pad with no drill')
        check(pad['topPasteExpansion']==-3937 and pad['bottomPasteExpansion']==-3937,spec['name']+': paste suppression encoded as in official V3 sample')
        check(pad['defaultPad']['width']+2*pad['topPasteExpansion']<0 and pad['defaultPad']['height']+2*pad['topPasteExpansion']<0,spec['name']+': paste opening contracts to empty under expansion semantics')
    attrs=dev['data'][('META','META')]['attributes']
    check(attrs['Symbol']==spec['symbolUuid'] and attrs['Footprint']==spec['footprintUuid'],spec['name']+': device points to correct symbol/footprint')
    check(attrs['Add into BOM']=='no' and attrs['Convert to PCB']=='yes',spec['name']+': excluded from purchased BOM, included in PCB')
page=docs[manifest['pageUuid']]
page_meta=page['data'][('META','META')]
check(page_meta['schematic']==manifest['schematicUuid'],'Sheet belongs to expected schematic')
check(docs[manifest['schematicUuid']]['data'][('META','META')]['board']==manifest['boardUuid'],'Schematic belongs to expected board')
components=[(a,b) for a,b in page['rows'] if a['type']=='COMPONENT']
check(len(components)==4,'Sheet has exactly four interface component instances')
unique=[]
for a,b in components:
    attrs={v['key']:v['value'] for e,v in page['rows'] if e['type']=='ATTR' and v.get('parentId')==a['id']}
    check(attrs['Device'] in docs and docs[attrs['Device']]['kind']=='DEVICE','Instance device reference resolves')
    check(attrs['Symbol'] in docs and ('PART',b['partId']) in docs[attrs['Symbol']]['data'],'Instance symbol subpart reference resolves')
    check(attrs['Footprint'] in docs and docs[attrs['Footprint']]['kind']=='FOOTPRINT','Instance footprint reference resolves')
    check(attrs['Add into BOM']=='no' and attrs['Convert to PCB']=='yes','Instance preserves copper-only BOM/PCB flags')
    unique.append(attrs['Unique ID'])
check(len(set(unique))==len(unique),'Placed component Unique IDs do not collide')
report={'status':'STRUCTURAL_CHECKS_PASS','archive':str(archive),'documentCounts':dict(counts),'checksPassed':len(checks),
        'pinCounts':{s['name']:s['count'] for s in manifest['specs']},
        'appImportVerified':False,'gerberPasteVerified':False,
        'notes':['No LCEDA GUI was operated by this generation task.','Native import/render, copy into target schematic, and PCB import remain to be checked.','No fabricated PCB or routed design is claimed.']}
(p/'validation-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
