"""Produce a portable KiCad project and prove its native exported netlist matches the design."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
import zipfile

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path.insert(0,str(BASE/'layout'))
from build_layout import parse,entries,name,serialize

PROJ='Butterfly-MB05'
DES=json.loads((BASE/'design.json').read_text())
Q=lambda s:json.dumps(str(s),ensure_ascii=False)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_DNS,'butterfly.mb05.sch.'+s))
def num(v):return f'{v:.5f}'.rstrip('0').rstrip('.') or '0'
def at(x,y,o=0):return f'(at {num(x)} {num(y)} {o})'
def eff(sz=.95,align='',hidden=False):return f'(effects (font (size {sz} {sz})) '+(f'(justify {align})' if align else '')+(' (hide yes)' if hidden else '')+')'
def prop(key,val,x,y,hidden=False):
    return f'(property {Q(key)} {Q(val)} {at(x,y)} {eff(1.0,hidden=hidden)})'
def quant(v):return round(v/1.27)*1.27
def safe_display(c):
    return c['value']


def geometry(comp):
    pins=comp['pins']
    split=(len(pins)+1)//2
    length=(split-1)*2.54
    half=quant(length/2+2.54)
    positions=[]
    for i,pin in enumerate(pins):
        right=i>=split
        positions.append((pin,right,(-1 if not right else 1)*17.78,half-2.54-2.54*(i%split)))
    return half,positions


def sym(comp,fp,embedded):
    ref=comp['ref']; half,positions=geometry(comp)
    lib='C_'+ref
    parts=[f'(symbol {Q(("MB05:" if embedded else "")+lib)} (pin_names (offset 0.65)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
           prop('Reference',re.match('[A-Za-z]+',ref).group(),0,half+3.81),prop('Value',safe_display(comp),0,half+1.27),
           prop('Footprint',fp,0,0,True),f'(symbol {Q(lib+"_0_1")} (rectangle (start -15.24 {num(half)}) (end 15.24 {num(-half)}) (stroke (width 0.254) (type default)) (fill (type background))))',
           f'(symbol {Q(lib+"_1_1")}']
    types={'IN':'input','OUT':'output','BI':'bidirectional','Passive':'passive'}
    for pin,right,x,y in positions:
        parts.append(f'(pin {types[pin["type"]]} line {at(x,y,180 if right else 0)} (length 2.54) (name {Q(pin["name"])} {eff(.9)}) (number {Q(pin["number"])} {eff(.85)}))')
    return '\n'.join(parts)+'))'


def instance(comp,fp,x,y,container):
    ref=comp['ref'];half,positions=geometry(comp)
    uid_comp=uid('component/'+ref)
    data=[f'(symbol (lib_id {Q("MB05:C_"+ref)}) {at(x,y)} (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {uid_comp})',
          prop('Reference',ref,x,y-half-4),prop('Value',safe_display(comp),x,y-half-1.8),
          prop('Footprint',fp,x,y,True),
          *(f'(pin {Q(pin["number"])} (uuid {uid(ref+"/"+pin["number"])}))' for pin in comp['pins']),
          f'(instances (project {Q(PROJ)} (path {Q(container)} (reference {Q(ref)}) (unit 1)))))']
    for pin,right,offset,offset_y in positions:
        pin_x,pin_y=x+offset,y-offset_y; end=pin_x+(2.54 if right else -2.54)
        key=ref+pin['number']
        if not pin['net']:
            data.append(f'(no_connect {at(pin_x,pin_y).replace(" 0)",")")} (uuid {uid("nc/"+key)}))')
            continue
        data.append(f'(wire (pts (xy {num(pin_x)} {num(pin_y)}) (xy {num(end)} {num(pin_y)})) (stroke (width 0) (type default)) (uuid {uid("wire/"+key)}))')
        data.append(f'(global_label {Q(pin["net"])} (shape passive) {at(end,pin_y,0 if right else 180)} {eff(.85,"left" if right else "right")} (uuid {uid("label/"+key)}))')
    return '\n'.join(data)


def text_item(s,x,y,key):
    return f'(text {Q(s)} {at(x,y)} {eff(1.5,"left")} (uuid {uid(key)}))'


def setup(sheetid,paper,title):
    return f'(kicad_sch (version 20231120) (generator mb05) (uuid {uid(sheetid)}) (paper {Q(paper)}) (title_block (title {Q(title)}) (date "2026-12-03") (rev "MB0.5") (company "赵栩晗"))'


def make_source(layout):
    pcb=(layout/'placement.kicad_pcb').read_text()
    pcb_parts=entries(parse(pcb),'footprint')
    packages={next(name(p[2]) for p in entries(f,'property') if name(p[1])=='Reference'):name(f[1]) for f in pcb_parts}
    assert len(packages)==len(DES['components'])
    root=[setup('root','A4','R02 Butterfly | MB0.5'),'(lib_symbols)',
          text_item('USB-C rechargeable four-panel butterfly | MB0.5 schematic review',20,22,'title'),
          text_item('Open a sheet to inspect numbered pins. Global labels join the eight sheets.',20,30,'note'),
          text_item('Switch power disconnected while charging. No hardware or flight release.',20,38,'gate')]
    for i,sheet in enumerate(DES['sheets']):
        key=sheet['id'];sheetinstance=uid('page/'+key);path='/'+uid('root')+'/'+sheetinstance
        comps=[c for c in DES['components'] if c['sheet']==key]
        child=[setup(key,'A2',sheet['title']),'(lib_symbols',*(sym(c,packages[c['ref']],True) for c in comps),')',
               text_item(sheet['title'],20,15,'sheet-title/'+key)]
        heights=[30.48]*4
        for comp in comps:
            col=min(range(4),key=heights.__getitem__)
            half,_=geometry(comp);x=quant(72+col*142);y=quant(heights[col]+half+5.08)
            child.append(instance(comp,packages[comp['ref']],x,y,path))
            heights[col]=y+half+12.7
        assert max(heights)<385,(key,heights)
        (HERE/(key+'.kicad_sch')).write_text('\n'.join(child)+')\n')
        px=22+(i%2)*130;py=55+(i//2)*29
        tags=[f'(sheet {at(px,py).replace(" 0)",")")} (size 113 18) (stroke (width 0.254) (type default)) (fill (color 0 0 0 0.0000)) (uuid {sheetinstance})',
              f'(property "Sheetname" {Q(sheet["title"])} {at(px,py-1.2)} {eff(1.15,"left bottom")})',
              f'(property "Sheetfile" {Q(key+".kicad_sch")} {at(px,py+19.2)} {eff(.95,"left top")})',
              f'(instances (project {Q(PROJ)} (path {Q("/"+uid("root"))} (page {Q(i+2)})))))']
        root.extend(tags)
        for comp in comps:
            ref=comp['ref']
            pattern=r'(\(footprint "[^"]+"\s*\n\s*\(layer "[^"]+"\))(?=(?:(?!\(footprint ).)*?\(property "Reference" "'+ref+r'")'
            pcb,changes=re.subn(pattern,lambda m:m.group(1)+f'\n\t\t(path "{"/"+sheetinstance+"/"+uid("component/"+ref)}")',pcb,flags=re.S)
            assert changes==1,(ref,changes)
    root.extend(['(sheet_instances (path "/" (page "1")))',' )'])
    (HERE/(PROJ+'.kicad_sch')).write_text('\n'.join(root)+'\n')
    lib=['(kicad_symbol_lib (version 20231120) (generator mb05)',*(sym(c,packages[c['ref']],False) for c in DES['components']),')']
    (HERE/'MB05.kicad_sym').write_text('\n'.join(lib)+'\n')
    (HERE/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "MB05")(type "KiCad")(uri "${KIPRJMOD}/MB05.kicad_sym")(options "")(descr "MB0.5 portable review symbols")))\n')
    return pcb,packages


def main():
    global PROJ
    parser=argparse.ArgumentParser();parser.add_argument('--cli',default='kicad-cli')
    parser.add_argument('--bench',action='store_true');args=parser.parse_args()
    layout=BASE/('layout-bench' if args.bench else 'layout')
    suffix='-bench' if args.bench else ''
    zip_name=PROJ+('-Bench' if args.bench else '')+'-KiCad.zip'
    pcb,packages=make_source(layout)
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)
        for source in [*HERE.glob('*.kicad_sch'),HERE/'MB05.kicad_sym',HERE/'sym-lib-table',layout/'fp-lib-table']:
            shutil.copyfile(source,path/source.name)
        shutil.copytree(layout/'MB05.pretty',path/'MB05.pretty')
        (path/(PROJ+'.kicad_pcb')).write_text(pcb)
        prj=json.loads((layout/'placement.kicad_pro').read_text());prj['meta']['filename']=PROJ+'.kicad_pro'
        (path/(PROJ+'.kicad_pro')).write_text(json.dumps(prj,indent=2)+'\n')
        net=path/'net.xml';erc=path/'erc.json'
        base_sch=str(path/(PROJ+'.kicad_sch'))
        subprocess.run([args.cli,'sch','export','netlist','--format','kicadxml','-o',str(net),base_sch],check=True)
        xml=ET.parse(net)
        found={(n.attrib['ref'],n.attrib['pin']):node.attrib['name'] for node in xml.findall('nets/net') for n in node.findall('node')}
        expected={(c['ref'],p['number']):p['net'] for c in DES['components'] for p in c['pins']}
        assert set(found)==set(expected),(len(found),set(expected)-set(found),set(found)-set(expected))
        for key,value in expected.items():
            assert (found[key]==value if value else found[key].startswith('unconnected-')),(key,found[key],value)
        for comp in xml.findall('components/comp'):
            assert comp.findtext('footprint')==packages[comp.attrib['ref']]
        linked=parse(pcb)
        for footprint in entries(linked,'footprint'):
            ref=next(name(p[2]) for p in entries(footprint,'property') if name(p[1])=='Reference')
            for pad in entries(footprint,'pad'):
                key=(ref,name(pad[1]))
                if key in expected and expected[key] is None:
                    assert not entries(pad,'net')
                    pad.append(['net',Q(found[key])])
        (path/(PROJ+'.kicad_pcb')).write_text(serialize(linked)+'\n')
        subprocess.run([args.cli,'sch','erc','--format','json','-o',str(erc),base_sch],check=True)
        er=json.loads(erc.read_text());allerr=[e for sh in er['sheets'] for e in sh['violations']]
        for sh in er['sheets']:
            sh['path']=sh.get('path','/')
        if 'source' in er:er['source']=PROJ+'.kicad_sch'
        if 'date' in er:er.pop('date')
        (HERE/('native-erc'+suffix+'.json')).write_text(json.dumps(er,indent=2,ensure_ascii=False)+'\n')
        parity=path/'board-drc.json'
        subprocess.run([args.cli,'pcb','drc','--schematic-parity','--format','json','-o',str(parity),str(path/(PROJ+'.kicad_pcb'))],check=True)
        differences=json.loads(parity.read_text());assert not differences['schematic_parity'],differences['schematic_parity'][:1]
        if not args.bench:
            subprocess.run([args.cli,'sch','export','pdf','--exclude-pdf-property-popups','-o',str(HERE/'MB05-schematic.pdf'),base_sch],check=True)
        release=[*sorted(path.glob('*.kicad_sch')),*sorted(path.glob('*.kicad_sym')),*sorted(path.glob('*.kicad_pcb')),*sorted(path.glob('*.kicad_pro')),
                 path/'fp-lib-table',path/'sym-lib-table',*sorted((path/'MB05.pretty').glob('*.kicad_mod'))]
        with zipfile.ZipFile(HERE/zip_name,'w') as output:
            for filename in release:
                inf=zipfile.ZipInfo(PROJ+('-Bench' if args.bench else '')+'/'+filename.relative_to(path).as_posix(),(2026,12,3,0,0,0))
                output.writestr(inf,filename.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
            inf=zipfile.ZipInfo(PROJ+('-Bench' if args.bench else '')+'/library-license.md',(2026,12,3,0,0,0))
            output.writestr(inf,(BASE/'layout/library-license.md').read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
        data=dict(kicad=subprocess.check_output([args.cli,'version'],text=True).strip(),symbol_count=len(packages),
                  pin_count=len(expected),named_nets=len(set(expected.values())-{None}),
                  nc_count=sum(value is None for value in expected.values()),pin_membership_match=True,
                  erc_counts=dict(collections.Counter(e['type'] for e in allerr)),layout_sha256=hashlib.sha256((layout/'placement.kicad_pcb').read_bytes()).hexdigest(),
                  native_pcb_schematic_parity_issues=len(differences['schematic_parity']),
                  board_drc_other_counts=dict(collections.Counter(e['type'] for e in differences['violations'])),
                  pcb_unconnected_items=len(differences['unconnected_items']),
                  board_change='footprint-to-schematic path links and isolated KiCad synthetic NC pad names; no copper changes',manufacturing_release=False)
        (HERE/('native-report'+suffix+'.json')).write_text(json.dumps(data,indent=2)+'\n')
        print(data)


if __name__=='__main__':main()
