#!/usr/bin/env python3
"""Append interface libraries and instances to a COPY of a native .epro2 export.
Preserves every original ZIP entry and original .epru bytes as an exact prefix.
Uses only public V3 records and wire/NET records observed in the actual export.
"""
from pathlib import Path
import argparse,copy,datetime,hashlib,json,zipfile,collections
BASE=Path(__file__).resolve().parent
ENG=BASE.parent
parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,default=(Path.home() / 'Downloads' / 'Butterfly-V1.epro2'))
parser.add_argument('--output',type=Path,default=ENG/'Butterfly-V1-with-interfaces.epro2')
args=parser.parse_args()
if args.source.resolve()==args.output.resolve():raise SystemExit('Refusing in-place modification.')
if args.output.exists():raise SystemExit('Output exists; choose a new path. No overwrite performed.')
source_bytes=args.source.read_bytes();source_sha=hashlib.sha256(source_bytes).hexdigest()
def j(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def uid(s):return hashlib.sha256(('butterfly-main-interface-v1:'+s).encode()).hexdigest()[:16]
def parse_blocks(raw):
    blocks=[];current=None
    for line in raw.splitlines(keepends=True):
        if line.startswith('{"type":"DOCHEAD"') or line.startswith('{ "type": "DOCHEAD"'):
            a,b=line.split('||',1);head=json.JSONDecoder().raw_decode(b)[0]
            if current:blocks.append(current)
            current={'header':head,'raw':line,'rows':[]}
        elif current:
            current['raw']+=line
            if '||' in line:
                try:a,b=line.split('||',1);a=json.loads(a);b=json.JSONDecoder().raw_decode(b)[0]
                except (ValueError,json.JSONDecodeError):continue
                current['rows'].append((a,b))
    if current:blocks.append(current)
    return blocks
with zipfile.ZipFile(args.source) as z:
    if z.testzip() is not None:raise SystemExit('Original ZIP CRC failed.')
    logs=[n for n in z.namelist() if n.endswith('.epru')]
    if len(logs)!=1:raise SystemExit('Expected one project .epru log.')
    log_name=logs[0];original_log=z.read(log_name).decode('utf-8');original_entries={n:z.read(n) for n in z.namelist()}
blocks=parse_blocks(original_log)
all_uuids={b['header']['uuid'] for b in blocks}
pages={}
existing_refs=set()
for b in blocks:
    if b['header']['docType']!='SCH_PAGE':continue
    for a,v in b['rows']:
        if a['type']=='META' and isinstance(v,dict) and v.get('title'):pages[v['title']]=b
        if a['type']=='ATTR' and isinstance(v,dict) and v.get('key')=='Designator':existing_refs.add(v.get('value'))
interfaces=json.loads((ENG/'pin-net-review.json').read_text())['interfaces']
manifest=json.loads((BASE/'interface-manifest.json').read_text())
specs={s['name']:s for s in manifest['specs']}
where={
 'J1':('02_POWER_SERVO','BF_SOLDER3_2P2',180,-1200),
 'J2':('02_POWER_SERVO','BF_SOLDER3_2P2',500,-1200),
 'J3':('02_POWER_SERVO','BF_SOLDER3_2P2',820,-1200),
 'J4':('02_POWER_SERVO','BF_SOLDER2_2P2',1140,-1200),
 'J5':('03_IMU_IO_SENSE','BF_SWD5_POGO_1P27',300,-1200),
 'J6':('03_IMU_IO_SENSE','BF_SOLDER3_2P2',820,-1200),
 'ANT1':('01_MCU_RF','BF_SOLDER2_2P2',500,-1200)
}
if any(ref in existing_refs for ref in where):raise SystemExit('An interface reference already exists; refusing duplicate insertion.')
with zipfile.ZipFile(BASE/'Butterfly-Copper-Interfaces-V1.epro2') as z:
    liblog=z.read('Butterfly-Copper-Interfaces-V1.epru').decode()
libblocks=[b for b in parse_blocks(liblog) if b['header']['docType'] in ('SYMBOL','FOOTPRINT','DEVICE')]
if len(libblocks)!=12:raise SystemExit('Expected 12 library document blocks.')
if any(b['header']['uuid'] in all_uuids for b in libblocks):raise SystemExit('Library UUID collision; refusing blind replacement.')
# Actual V3.2.186 export wire shape is WIRE + LINE + ATTR(Relevance) + ATTR(NET).
wire_template=line_template=net_template=relevance_template=text_template=None
for b in blocks:
    if b['header']['docType']!='SCH_PAGE':continue
    for a,v in b['rows']:
        if a['type']=='WIRE' and wire_template is None:wire_template=copy.deepcopy(v)
        elif a['type']=='LINE' and isinstance(v,dict) and v.get('lineGroup') and line_template is None:line_template=copy.deepcopy(v)
        elif a['type']=='ATTR' and isinstance(v,dict) and v.get('key')=='NET' and net_template is None:net_template=copy.deepcopy(v)
        elif a['type']=='ATTR' and isinstance(v,dict) and v.get('key')=='Relevance' and relevance_template is None:relevance_template=copy.deepcopy(v)
        elif a['type']=='TEXT' and text_template is None:text_template=copy.deepcopy(v)
if any(v is None for v in [wire_template,line_template,net_template,relevance_template,text_template]):raise SystemExit('Cannot establish wire/NET/TEXT templates from actual native export.')
append='\n'+''.join(b['raw'] for b in libblocks)
new_rows={};insertions=[]
for it in interfaces:
    ref=it['ref'];page_name,sname,x,y=where[ref];spec=specs[sname]
    if page_name not in pages:raise SystemExit('Missing page '+page_name)
    if set(it['pins'])!={str(i+1) for i in range(spec['count'])}:raise SystemExit('Interface pins mismatch '+ref)
    rows=new_rows.setdefault(page_name,[])
    def add(kind,key,value):rows.append((kind,uid(ref+':'+key),value))
    cid=uid(ref+':component')
    add('COMPONENT','component',{'partId':spec['part'],'x':x,'y':y,'rotation':0,'isMirror':False,'attrs':{},'zIndex':2000+len(rows)})
    vals={'Symbol':spec['symbolUuid'],'Device':spec['deviceUuid'],'Footprint':spec['footprintUuid'],
          'Designator':ref,'Name':sname,'Unique ID':'BF_MAIN_INTERFACE_'+ref,
          'Add into BOM':'no','Convert to PCB':'yes','Description':it['purpose'],
          'Reuse Block':'','Group ID':'','Channel ID':'','Manufacturer':'','Manufacturer Part':'','Supplier':'','Supplier Part':''}
    for key,value in vals.items():
        visible=key in ('Designator','Name')
        ay=y+(spec['count']*10+12 if key=='Designator' else -spec['count']*10-12)
        add('ATTR','attr:'+key,{'x':x if visible else None,'y':ay if visible else None,'rotation':0,
             'color':None,'fontFamily':None,'fontSize':10 if visible else None,'fontWeight':False,'italic':False,
             'underline':False,'align':'LEFT_MIDDLE' if visible else None,'value':value,'keyVisible':False,
             'valueVisible':visible,'key':key,'fillColor':None,'parentId':cid,'zIndex':2000+len(rows),'locked':False})
    for number,net in it['pins'].items():
        i=int(number)-1;px=x-20;py=y+(spec['count']-1)*10-i*20;ex=x-165
        wid=uid(ref+':wire:'+number)
        w=copy.deepcopy(wire_template);w['zIndex']=2000+len(rows);add('WIRE','wire:'+number,w)
        line=copy.deepcopy(line_template);line.update(startX=px,startY=py,endX=ex,endY=py,lineGroup=wid);add('LINE','line:'+number,line)
        relevance=copy.deepcopy(relevance_template);relevance.update(parentId=wid,value='[]');add('ATTR','relevance:'+number,relevance)
        label=copy.deepcopy(net_template);label.update(parentId=wid,value=net,x=ex+2,y=py+4,fontSize=10,align='LEFT_BOTTOM',valueVisible=True,keyVisible=False);add('ATTR','net:'+number,label)
        insertions.append({'reference':ref,'page':page_name,'pin':number,'net':net,'pinEndpoint':[px,py],'wireEnd':[ex,py],'componentId':cid,'wireId':wid,'libraryDeviceUuid':spec['deviceUuid']})
    text=copy.deepcopy(text_template);text.update(x=x-165,y=y-spec['count']*10-38,value=it['purpose'],fontSize=10,fontWeight=False,color='#555555',fillColor=None,zIndex=3000+len(rows));add('TEXT','purpose',text)
now=int(datetime.datetime.now(datetime.timezone.utc).timestamp()*1000)
for page_name,rows in new_rows.items():
    b=pages[page_name];max_ticket=max(a.get('ticket',0) for a,v in b['rows'])
    head=copy.deepcopy(b['header']);head.update(client='bfinterfacesv1',updateTime=now,version=str(now))
    append+=j({'type':'DOCHEAD','ticket':max_ticket+len(rows)+1})+'||'+j(head)+'|\n'
    for i,(kind,key,value) in enumerate(rows,1):append+=j({'type':kind,'ticket':max_ticket+i,'id':key})+'||'+j(value)+'|\n'
merged=original_log+append
with zipfile.ZipFile(args.output,'w',zipfile.ZIP_DEFLATED) as z:
    for name,data in original_entries.items():z.writestr(name,merged.encode() if name==log_name else data)
# Validate exact preservation and append-only record graph.
with zipfile.ZipFile(args.output) as z:
    assert z.testzip() is None
    assert set(z.namelist())==set(original_entries)
    for name,data in original_entries.items():
        if name!=log_name:assert z.read(name)==data
    assert z.read(log_name).decode().startswith(original_log)
assert hashlib.sha256(args.source.read_bytes()).hexdigest()==source_sha
merged_blocks=parse_blocks(merged)
merged_libraries={b['header']['uuid']:b for b in merged_blocks if b['header']['docType'] in ('SYMBOL','FOOTPRINT','DEVICE')}
for ins in insertions:assert ins['libraryDeviceUuid'] in merged_libraries
assert len(insertions)==21
for ref in where:
    expected=next(x['pins'] for x in interfaces if x['ref']==ref)
    actual={x['pin']:x['net'] for x in insertions if x['reference']==ref}
    assert actual==expected
for pname,rows in new_rows.items():
    existing={(a['type'],a.get('id')) for a,v in pages[pname]['rows']}
    assert not any((kind,key) in existing for kind,key,v in rows)
report={'status':'APPEND_ONLY_MERGE_STRUCTURAL_CHECKS_PASS','source':str(args.source),'sourceSha256':source_sha,
        'output':str(args.output),'outputSha256':hashlib.sha256(args.output.read_bytes()).hexdigest(),
        'originalEntriesUnchangedExceptAppendToLog':True,'sourceFileUnchanged':True,'libraryDocumentsAdded':12,
        'componentsAdded':7,'wireStubsAdded':21,'namedElectricalNets':sorted({x['net'] for x in insertions}),
        'pageAdditions':{k:len(v) for k,v in new_rows.items()},'connections':insertions,
        'appImportVerified':False,'exportedNetlistVerified':False,'pcbImportVerified':False,
        'note':'NET attribute and WIRE/LINE shape cloned from actual V3.2.186 native export. Existing source content and files preserved byte-for-byte. Requires GUI re-import and netlist verification.'}
(ENG/'Butterfly-V1-with-interfaces.merge-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='connections'},ensure_ascii=False,indent=2))
