#!/usr/bin/env python3
"""Fix reviewed values and remove only two positively identified A4 frames in a COPY."""
from pathlib import Path
import json,zipfile,hashlib,collections
eng=Path(__file__).resolve().parent.parent
source=eng/'Butterfly-V1-with-interfaces.epro2'
out=eng/'Butterfly-V1-with-interfaces-reviewed.epro2'
if out.exists():raise SystemExit('Output exists; will not overwrite.')
with zipfile.ZipFile(source) as z:
 entries={n:z.read(n) for n in z.namelist()}
logname=next(n for n in entries if n.endswith('.epru'))
lines=entries[logname].decode().splitlines(keepends=True)
parsed=[];doc=None
for line in lines:
 if '||' not in line:parsed.append((line,None,None,None));continue
 a,b=line.split('||',1);a=json.loads(a);b=json.JSONDecoder().raw_decode(b)[0]
 if a['type']=='DOCHEAD':doc=b
 parsed.append((line,doc,a,b))
refs={b['parentId']:b['value'] for l,d,a,b in parsed if d and d['docType']=='SCH_PAGE' and a['type']=='ATTR' and isinstance(b,dict) and b.get('key')=='Designator'}
fixes={'C2':{'Value':'DNP','Qualification':'UNQUALIFIED'},'L1':{'Value':'3.9nH'},'Y1':{'Value':'32MHz CL8pF UNQUALIFIED','Load Capacitance':'8pF','Frequency':'32MHz','Qualification':'UNQUALIFIED'}}
frames={'76744b91f20856d7':'aa25980641040816','442d13ae1600dedd':'e8e89b84e3846a9e'}
# Do not remove anything unless both frames match observed A4 metadata.
for page,cid in frames.items():
 attrs={b['key']:b['value'] for l,d,a,b in parsed if d and d['uuid']==page and a['type']=='ATTR' and isinstance(b,dict) and b.get('parentId')==cid}
 assert attrs.get('Symbol')=='e2c6a2d31522ac6b' and attrs.get('Page Size')=='A4' and attrs.get('Designator') is None
changed=[];removed=[];result=[]
for line,d,a,b in parsed:
 if d and d['docType']=='SCH_PAGE':
  frame=frames.get(d['uuid'])
  if frame and ((a['type']=='COMPONENT' and a.get('id')==frame) or (a['type']=='ATTR' and isinstance(b,dict) and b.get('parentId')==frame)):
   removed.append({'page':d['uuid'],'type':a['type'],'id':a.get('id')});continue
  if a['type']=='ATTR' and isinstance(b,dict):
   ref=refs.get(b.get('parentId'));key=b.get('key')
   if key in fixes.get(ref,{}):
    old=b['value'];b['value']=fixes[ref][key]
    line=json.dumps(a,ensure_ascii=False,separators=(',',':'))+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|\n'
    changed.append({'reference':ref,'key':key,'before':old,'after':b['value']})
 result.append(line)
assert len(changed)==7,changed
assert sum(r['type']=='COMPONENT' for r in removed)==2
entries[logname]=''.join(result).encode()
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for name,data in entries.items():z.writestr(name,data)
with zipfile.ZipFile(out) as z:assert z.testzip() is None
report={'output':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'attributeFixes':changed,'removedDrawingFrames':2,'removedFrameRecords':len(removed),'interfacesPreserved':7,'interfaceWiresPreserved':21,'appImportVerified':False,'note':'Contains complete exported project plus interfaces. Import as a new local project. Original export and previous merged copy remain unchanged.'}
(eng/'Butterfly-V1-with-interfaces-reviewed.report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
