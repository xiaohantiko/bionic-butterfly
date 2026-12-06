"""Build A06-R2's EasyEDA Pro project from the R1 schematic and the R2 routed KiCad board.

Run from a clone: python build_eda.py REPO_ROOT R2_ROUTED.kicad_pcb OUTPUT_DIRECTORY --eco PATH_TO_R1_V4_PREVIEW.csv.
The source footprint pad geometry and tracks are read from the routed board. No DRC settings are changed.
"""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("repo",type=Path);parser.add_argument("board",type=Path);parser.add_argument("out",type=Path)
parser.add_argument("--eco",type=Path,required=True,help="R1 native v4.1 change preview exported as UTF-16 tab-separated CSV")
args=parser.parse_args(); base=args.repo.resolve()/'hardware/mb05';out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(base/'layout'))
from build_layout import parse,get,entries,name
sys.path.insert(0,str(base/'a06-r1'))
from build import read_native,meta,kind,compact,save_zip,save_json
old_archive=base/'a06-r1/Butterfly-MB05-PCB-Bench-A06-R1.epro2'
old_zip=base/'a06-r1/Butterfly-MB05-PCB-Bench-A06-R1-KiCad.zip'
label='Butterfly-MB05-PCB-Bench-A06-R2'
def digest(data): return sha256(data).hexdigest()
def mil(mm): return round(float(mm)/.0254,6)
def xy(mm): return (mil(mm[0]),-mil(mm[1]))
def boardxy(mm): return xy([float(v)-100 for v in mm[:2]])
def pkey(pt): return (name(pt[1]),tuple(map(float,get(pt,'at')[1:3])))
def is_paste(p):return [name(x) for x in get(p,'layers')[1:]]==['F.Paste']
def feature_ref(f):return next(name(x[2]) for x in entries(f,'property') if name(x[1])=='Reference')
def shapes(p):
 size=list(map(float,get(p,'size')[1:]));rr=200*float(get(p,'roundrect_rratio')[1]) if p[3]=='roundrect' else 0
 return tuple(size),round(rr,6)
with zipfile.ZipFile(old_zip) as z:older=parse(z.read(next(n for n in z.namelist() if n.endswith('.kicad_pcb'))).decode())
new=parse(args.board.read_text()); old_f={feature_ref(f):f for f in entries(older,'footprint')};new_f={feature_ref(f):f for f in entries(new,'footprint')}
project,docs=read_native(old_archive)
pcb,=[d for d in docs if kind(d)=='PCB'];look={d[0][1]['uuid']:d for d in docs}
def attrs(d):
 groups=defaultdict(dict)
 for h,v in d:
  if h['type']=='ATTR': groups[v['parentId']][v['key']]=v
 return {v['Designator']['value']:v for v in groups.values() if 'Designator' in v}
pc=attrs(pcb);sch={}
for d in docs:
 if kind(d)=='SCH_PAGE':sch.update(attrs(d))
assert set(pc)==set(sch)==set(old_f)==set(new_f) and len(pc)==147
compiled_footprint={};updated={}
for ref in sorted(pc):
 oldf,newf=old_f[ref],new_f[ref];assert get(oldf,'at')==get(newf,'at') and not get(newf,'at')[3:]
 op=entries(oldf,'pad');np=entries(newf,'pad')
 assert [x[1:4] for x in op]==[x[1:4] for x in np],ref
 fid=pc[ref]['Footprint']['value'];assert fid==sch[ref]['Footprint']['value']
 modifications={}
 for p,q in zip(op,np):
  a,b=shapes(p),shapes(q)
  # Solder/paste expansions explicitly set on a pad require a separate translation.
  for prop in ('drill','layers','solder_mask_margin','solder_paste_margin_ratio','zone_connect'):
   assert entries(p,prop)==entries(q,prop),(ref,prop)
  assert len(get(q,'at'))==3
  before_paste=entries(p,'solder_paste_margin');after_paste=entries(q,'solder_paste_margin')
  if a!=b or pkey(p)!=pkey(q) or before_paste!=after_paste:
   assert not is_paste(q),ref
   modifications[pkey(p)]=(pkey(q),a,b,mil(after_paste[0][1]) if after_paste else None)
 if fid in compiled_footprint:
  assert compiled_footprint[fid]==modifications,ref
  continue
 compiled_footprint[fid]=modifications
 if not modifications: continue
 d=look[fid]; changed=0
 for h,v in d:
  if h['type']!='PAD': continue
  coord=(round(v['centerX']*.0254,5),round(-v['centerY']*.0254,5))
  matching=[value for (num,at),value in modifications.items() if num==v['num'] and all(abs(x-y)<1e-5 for x,y in zip(coord,at))]
  if not matching:continue
  (num,newat),((w0,h0),rr0),((w1,h1),rr),top_paste=matching[0];assert len(matching)==1
  pad=v['defaultPad'];assert abs(pad['width']-mil(w0))<1e-5 and abs(pad['height']-mil(h0))<1e-5 and abs(pad.get('radius',0)-rr0)<1e-4
  v['centerX'],v['centerY']=xy(newat);pad.update(width=mil(w1),height=mil(h1))
  if 'radius' in pad:pad['radius']=rr
  if top_paste is not None: v['topPasteExpansion']=top_paste
  changed+=1
 assert changed==len(modifications),(ref,changed,len(modifications))
 # A new library identifier prevents stale cached geometry on another project.
 updated[fid]=digest((label+':'+fid).encode())[:32]

# Use the actual netlist ECO exported by the desktop editor for its expected channel IDs.
chan={}
eco=args.eco
with eco.open(encoding='utf-16',newline='') as f:
 for row in csv.reader(f,delimiter='\t'):
  if len(row)>=5 and row[2].endswith(':通道ID'):chan[row[2].split(':')[0]]=row[4]
assert set(chan)==set(pc)
next_id=max(h['ticket'] for h,v in pcb[1:])+1
maxz=max((v.get('zIndex',0) for h,v in pcb),default=0)
def new_record(t,v):
 global next_id,maxz
 maxz+=1;v['zIndex']=maxz
 item=[dict(type=t,id='r2e'+str(next_id),ticket=next_id),v]
 next_id+=1
 return item
parts={h['id']:v for h,v in pcb if h['type']=='COMPONENT'}
for ref,at in pc.items():
 p=parts[at['Designator']['parentId']];p['attrs']['Channel ID']=chan[ref]
 if 'Value' in at:assert at['Value']['value']==sch[ref]['Value']['value']
 else:pcb.append(new_record('ATTR',dict(at['Designator'],key='Value',value=sch[ref]['Value']['value'])))

layer={'F.Cu':1,'B.Cu':2,'In1.Cu':15,'In2.Cu':16,'In3.Cu':17,'In4.Cu':18}
def copper(f,t):
 if t=='segment':
  x,y=boardxy(get(f,'start')[1:]);xx,yy=boardxy(get(f,'end')[1:])
  return dict(netName=name(get(f,'net')[1]),startX=x,startY=y,endX=xx,endY=yy,width=mil(get(f,'width')[1]),layerId=layer[name(get(f,'layer')[1])])
 assert [name(s) for s in get(f,'layers')[1:]]==['F.Cu','B.Cu']
 x,y=boardxy(get(f,'at')[1:]);return dict(netName=name(get(f,'net')[1]),centerX=x,centerY=y,holeDiameter=mil(get(f,'drill')[1]),viaDiameter=mil(get(f,'size')[1]))
def uuid(f):return name(get(f,'uuid')[1])
def network_geom_key(x):return tuple(sorted(x.items()))
counts={}
for typ,tag in [('LINE','segment'),('VIA','via')]:
 originals=entries(older,tag);current=entries(new,tag);rows=[(h,v) for h,v in pcb if h['type']==typ]
 assert len(rows)==len(originals)
 cache={}
 for f,(h,v) in zip(originals,rows):
  key=uuid(f);old=copper(f,tag)
  assert all(v[k]==val for k,val in old.items()),(tag,ref,old,v)
  cache[key]=(h,v)
 deleted=set(cache)-{uuid(f) for f in current}
 removed_ids={cache[x][0]['id'] for x in deleted}
 pcb[:]=[(h,v) for h,v in pcb if not (h['type']==typ and h['id'] in removed_ids)]
 changes=0
 for f in current:
  d=copper(f,tag);key=uuid(f)
  if key in cache:
   h,v=cache[key];changes+=int(any(v[k]!=val for k,val in d.items()));v.update(d)
  else:pcb.append(new_record(typ,dict(rows[0][1],**d)))
 counts[typ]=dict(old=len(rows),final=len(current),changed=changes,added=len(set(uuid(f) for f in current)-set(cache)),removed=len(deleted))
 assert Counter(network_geom_key(copper(f,tag)) for f in current)==Counter(network_geom_key({k:v[k] for k in copper(current[0],tag)}) for h,v in pcb if h['type']==typ)
oldzones=entries(older,'zone');zones=entries(new,'zone')
for z,n in zip(oldzones,zones):
 for prop in ('net','layer','polygon','connect_pads','fill','min_thickness'):assert entries(z,prop)==entries(n,prop),prop
assert len(oldzones)==len(zones)==6 and get(older,'gr_rect')==get(new,'gr_rect')
pcb[0][0]['ticket']=next_id+1
project.update(title=label,introduction='MB0.5 A06-R2 six-layer bench PCB; retains A06-R1 electrical design and 105 kOhm R49.',description='MB0.5 A06-R2 six-layer bench PCB, R49 105 kOhm. See accompanying native DRC and manufacturing review.')
text='\n'.join(compact(h)+'||'+compact(v)+'|' for d in docs for h,v in d)+'\n'
for before,after in updated.items():text=text.replace(before,after)
archive=out/(label+'.epro2');save_zip(archive,{'project2.json':compact(project),label+'.epru':text})
project2,checked=read_native(archive);board,=[d for d in checked if kind(d)=='PCB'];review=attrs(board);new_symbols={d[0][1]['uuid']:d for d in checked}
for ref in sorted(pc):
 at=review[ref];assert at['Value']['value']==sch[ref]['Value']['value']
 assert at['Footprint']['value'] in new_symbols
 assert meta(new_symbols[at['Device']['value']])['attributes']['Footprint']==at['Footprint']['value']
 assert parts[at['Value']['parentId']]['attrs']['Channel ID']==chan[ref]
assert review['R49']['Value']['value']=='105k 0.1%'
save_json(out/'native-readback.json',dict(source_board_sha256=digest(args.board.read_bytes()),baseline_native_sha256=digest(old_archive.read_bytes()),native_sha256=digest(archive.read_bytes()),copper=counts,via_sizes_mm=dict(Counter(get(v,'size')[1]+'/'+get(v,'drill')[1] for v in entries(new,'via'))),footprint_families_changed=len(updated),library_pads_changed=sum(len(v) for v in compiled_footprint.values()),r1_v4_eco_sha256=digest(eco.read_bytes()),instances_value_and_channel=len(review),layout_layers=len(zones),r49_ohm=105000,signals='Inherit R1 map; connected netlist checked independently in companion report.'))
print(archive)
