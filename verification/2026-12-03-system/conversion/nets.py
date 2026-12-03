"""Compare schematic wire geometry and pad-net records in one EPRO2, then compare the editor TEL export."""
import argparse
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import zipfile


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('checkout',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--diff',type=Path,help='Original native import-preview CSV in UTF-16')
    args=ap.parse_args()
    mb=args.checkout/'hardware/mb05'
    with zipfile.ZipFile(mb/'native/Butterfly-MB05-PCB-Bench.epro2') as archive:
        src=archive.read(next(n for n in archive.namelist() if n.endswith('.epru'))).decode()
    docs={}
    for line in src.splitlines():
        h,v=map(json.loads,line.rstrip('|').split('||',1))
        if h['type']=='DOCHEAD':
            rs=[];docs[v['uuid']]=(v['docType'],rs)
        else: rs.append((h['type'],h['id'],v))
    def attrs(rows):
        byid=defaultdict(dict)
        for t,i,v in rows:
            if t=='ATTR':
                byid[v['parentId']][v['key']]=v['value']
        return byid
    sch={}
    for kind,rs in docs.values():
        if kind!='SCH_PAGE':continue
        a=attrs(rs)
        end=defaultdict(list)
        for t,i,v in rs:
            if t!='LINE':continue
            net=a[v['lineGroup']]['NET']
            for which in ('start','end'):end[v[which+'X'],v[which+'Y']].append(net)
        for t,i,v in rs:
            if t!='COMPONENT':continue
            comp=a[i]
            symbol=docs[comp['Symbol']][1]
            pa=attrs(symbol)
            for st,si,s in symbol:
                if st!='PIN':continue
                pin=f"{comp['Designator']}.{pa[si]['Pin Number']}"
                assert pin not in sch
                touching=end[v['x']+s['x'],v['y']+s['y']]
                assert len(touching)<=1,(pin,touching)
                if not touching:assert 'NO_CONNECT' in a[i+'-'+si],pin
                sch[pin]=touching[0] if touching else ''
    pcb=next(rs for k,rs in docs.values() if k=='PCB')
    a=attrs(pcb)
    bp={}
    raw=0
    for t,i,v in pcb:
        if t!='PAD_NET':continue
        _,parent,num,pad=json.loads(i);ref=a[parent]['Designator'];name=ref+'.'+num
        fp=docs[a[parent]['Footprint']][1]
        pd=next(w for ft,fi,w in fp if ft=='PAD' and fi==pad)
        assert pd['num']==num and bp.setdefault(name,v['padNet'])==v['padNet']
        raw+=1
    # Telesis continuation lines terminate in a comma; the USB shell is one logical pin.
    tel_source=(mb/'review/lceda-export.tel').read_text().split('$NETS')[1].split('$SCHEDULE')[0]
    tel_source=re.sub(r',\s*\n\s*',' ',tel_source)
    tel={}
    for line in tel_source.splitlines():
        if not line.strip():continue
        net,pins=line.split(';')
        for pin in pins.split():
            assert pin not in tel;tel[pin]=net.strip().strip("'")
    assert sch==bp
    assert {k:v for k,v in sch.items() if v}==tel
    project=json.loads((mb/'layout-bench/placement.kicad_pro').read_text())
    rules=project['board']['design_settings']['rules']
    r={'logical_pins':len(bp),'numbered_pad_instances':raw,'explicit_nc':sum(not v for v in sch.values()),
       'named_nets':len(set(tel.values())),'matched_tel_endpoints':len(tel),'hardware_net_differences':[],
       'source_KiCad_rules_mm':{k:rules[k] for k in ('min_clearance','min_through_hole_diameter','min_via_diameter','min_via_annular_width')}}
    if args.diff:
        with args.diff.open(encoding='utf-16') as f: rows=list(csv.reader(f,delimiter='\t'))[1:]
        by_kind=Counter(row[1] for row in rows if row[1]);fields=Counter(row[2].split(':',1)[1] for row in rows if row[1] in ('新增属性','修改属性'))
        r['original_native_import_preview_actions']=by_kind;r['component_fields_in_preview']=fields
    args.out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(f"{len(sch)} logical pins; {len(tel)} connected endpoints, {r['named_nets']} nets, no differences")
if __name__=='__main__':main()
