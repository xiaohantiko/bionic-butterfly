#!/usr/bin/env python3
"""Repair native export termination and make each custom symbol self-identifying.
Reads only files; changes a new package. Actual ENET remains the acceptance check.
"""
import json,zipfile,hashlib,copy
from pathlib import Path
from collections import OrderedDict
eng=Path(__file__).resolve().parent.parent
source=eng/'Butterfly-V1-with-interfaces-reviewed.epro2'
out=eng/'Butterfly-V1-interfaces-fixed.epro2'
if out.exists():raise SystemExit('Refusing overwrite.')
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read(p):
 with zipfile.ZipFile(p) as z:entries={n:z.read(n) for n in z.namelist()}
 log=next(n for n in entries if n.endswith('.epru'))
 docs=OrderedDict();d=None
 for lineno,l in enumerate(entries[log].decode().splitlines(),1):
  if not l.strip():continue
  if '||' not in l:raise ValueError(('Unparsed nonempty line',lineno))
  a,b=l.split('||',1);a=json.loads(a);b,end=json.JSONDecoder().raw_decode(b)
  if a['type']=='DOCHEAD':
   d=docs.setdefault(b['uuid'],{'head':b,'rows':OrderedDict()})
   d['head']=b
  else:
   key=(a['type'],a.get('id'))
   prior=d['rows'].get(key)
   if prior is None or a.get('ticket',0)>=prior[0].get('ticket',0):d['rows'][key]=(a,b)
 return entries,log,docs
entries,log,docs=read(source)
_,_,original=read((Path.home() / 'Downloads' / 'Butterfly-V1.epro2'))
custom=[]
for key,d in docs.items():
 if d['head']['docType']!='SYMBOL':continue
 meta=d['rows'][('META','META')][1]
 if not meta['title'].startswith('BF_'):continue
 part_records=[(k,v) for k,v in d['rows'].items() if k[0]=='PART'];assert len(part_records)==1
 part_key,(part_envelope,part_value)=part_records[0];part=part_key[1]
 b=part_value['BBOX'];part_value['BBOX']=[min(b[0],b[2]),min(b[1],b[3]),max(b[0],b[2]),max(b[1],b[3])]
 parentless=[v for a,v in d['rows'].values() if a['type']=='ATTR' and v.get('parentId')=='']
 assert not any(v.get('key')=='Symbol' for v in parentless)
 attr=copy.deepcopy(parentless[0]);attr.update(key='Symbol',value=meta['title'],x=None,y=None,keyVisible=False,valueVisible=False,align='LEFT_BOTTOM',fontSize=None,zIndex=0)
 ticket=max(a.get('ticket',0) for a,b in d['rows'].values())+1
 aid=hashlib.sha256(('interface-root-symbol:'+key).encode()).hexdigest()[:16]
 d['rows'][('ATTR',aid)]=({'type':'ATTR','ticket':ticket,'id':aid},attr)
 d['head']['editVersion']='3.2.186'
 custom.append({'uuid':key,'title':meta['title'],'part':part,'pins':sum(a['type']=='PIN' for a,b in d['rows'].values()),'rootSymbolAdded':True})
assert len(custom)==4
# Export one logical block per document. BLOB must be last; every record is terminated.
ordered=[d for d in docs.values() if d['head']['docType']!='BLOB']+[d for d in docs.values() if d['head']['docType']=='BLOB']
lines=[]
for d in ordered:
 max_ticket=max(a.get('ticket',0) for a,b in d['rows'].values())
 lines.append(j({'type':'DOCHEAD','ticket':max_ticket+1})+'||'+j(d['head'])+'|\n')
 for a,b in d['rows'].values():lines.append(j(a)+'||'+j(b)+'|\n')
entries[log]=''.join(lines).encode()
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for name,data in entries.items():z.writestr(name,data)
_,_,check=read(out)
# Original libraries stay semantically identical, including every original pin/part/pad.
checked=0
for key,d in original.items():
 if d['head']['docType'] in ('SYMBOL','FOOTPRINT','DEVICE'):
  assert d['rows']==check[key]['rows'],('Original library changed',key)
  checked+=1
# Every custom instance resolves through its symbol/part/pins and footprint/pads.
instances=[]
for d in check.values():
 if d['head']['docType']!='SCH_PAGE':continue
 attrs={}
 for a,b in d['rows'].values():
  if a['type']=='ATTR' and isinstance(b,dict):attrs.setdefault(b.get('parentId'),{})[b['key']]=b['value']
 for a,b in d['rows'].values():
  if a['type']!='COMPONENT':continue
  at=attrs.get(a['id'],{});ref=at.get('Designator')
  if ref not in ('J1','J2','J3','J4','J5','J6','ANT1'):continue
  sym=check[at['Symbol']];fp=check[at['Footprint']]
  pins={v['value'] for e,v in sym['rows'].values() if e['type']=='ATTR' and v.get('key')=='Pin Number' and v.get('partId')==b['partId']}
  pads={v['num'] for e,v in fp['rows'].values() if e['type']=='PAD'}
  assert pins==pads,(ref,pins,pads)
  assert ('PART',b['partId']) in sym['rows']
  instances.append({'ref':ref,'pins':sorted(pins),'pads':sorted(pads)})
assert len(instances)==7 and sum(len(i['pins']) for i in instances)==21
report={'output':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'rootCause':'Source EOF BLOB had no trailing pipe delimiter; append swallowed first custom SYMBOL DOCHEAD in LCEDA import. Fixed by full record serialization with terminators and BLOB last.','originalLibraryDocumentsSemanticallyUnchanged':checked,'customSymbols':custom,'interfaceInstances':instances,'logicalDocumentCount':len(check),'zipCRC':None,'actualAppImportVerified':False,'actualENETVerified':False}
with zipfile.ZipFile(out) as z:report['zipCRC']=z.testzip();assert report['zipCRC'] is None
(eng/'Butterfly-V1-interfaces-fixed.report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
