"""Build a deterministic four-layer engineering candidate from the MB05 netlist."""
import argparse
import collections
import hashlib
import json
import re
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT, THICKNESS = 42., 36., .6
Q = json.dumps


def parse(source):
    stack, root = [], []
    for token in re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+', source):
        if token == '(':
            item = []
            (stack[-1] if stack else root).append(item)
            stack.append(item)
        elif token == ')':
            stack.pop()
        else:
            stack[-1].append(token)
    assert not stack and len(root) == 1
    return root[0]


def serialize(item):
    return '('+' '.join(map(serialize,item))+')' if isinstance(item,list) else str(item)


def entries(item, tag):
    return [child for child in item if isinstance(child,list) and child[0]==tag]


def get(item, tag):
    return entries(item,tag)[0]


def name(value):
    return value.strip('"')


def uid(key):
    return Q(str(uuid.uuid5(uuid.NAMESPACE_URL,'bionic-butterfly/mb05/'+key)))


fixed = {
    'U1':'Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm',
    'U2':'Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y',
    'U3':'Package_SON:WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm',
    'U4':'Package_SO:MSOP-8_3x3mm_P0.65mm',
    'L1':'Inductor_SMD:L_Coilcraft_XAL4020-XXX',
    'Y1':'Crystal:Crystal_SMD_5032-2Pin_5.0x3.2mm',
    'J11':'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
    'U20':'Package_TO_SOT_SMD:SOT-23-5',
    'U21':'Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.65x2.38mm',
    'D1':'Diode_SMD:D_SMA',
    **dict.fromkeys(('Q1','Q2','Q3'),'Package_TO_SOT_SMD:SOT-23'),
}
for refs,foot in [
    ('U5 U11','Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm'),
    ('U6 U17 U18','Package_TO_SOT_SMD:SOT-23-5'),('U13 U14','Package_TO_SOT_SMD:SOT-23-6'),
    ('U12','Package_TO_SOT_SMD:TSOT-23-6'),('U10','Package_TO_SOT_SMD:TSOT-23-8'),
    ('U7 U15 U16 U19','Package_SO:VSSOP-8_2.3x2mm_P0.5mm')]:
    fixed.update(dict.fromkeys(refs.split(),foot))


def interface(ref,numbers,pitch,width,height):
    span = pitch*(len(numbers)-1)/2
    identifier=f'MB05:Wire_{len(numbers)}_{width}x{height}_{pitch}'
    item=['footprint',Q(identifier),['layer',Q('F.Cu')],['attr','smd']]
    item.extend([['property',Q(tag),Q(ref),['at',0,-height/2-1],['layer',Q(layer)],
                  ['effects',['font',['size',.6,.6],['thickness',.1]]]]
                  for tag,layer in [('Reference','F.SilkS'),('Value','F.Fab')]])
    item += [['fp_rect',['start',-span-width/2-.22,-height/2-.22],
              ['end',span+width/2+.22,height/2+.22],['stroke',['width',.05],['type','default']],
              ['fill','none'],['layer',Q('F.CrtYd')]]]
    for index,number in enumerate(numbers):
        item += [['pad',Q(number),'smd','rect',['at',index*pitch-span,0],
                  ['size',width,height],['layers',Q('F.Cu'),Q('F.Mask')]]]
    return identifier,item


def shape(comp, library):
    ref=comp['ref']
    path=fixed.get(ref)
    if ref=='L2':
        code,item=interface(ref,['1','2'],2.03,1.,2.9)
        code='MB05:Coilcraft_XFL3012';item[1]=Q(code)
        for pad in entries(item,'pad'):get(pad,'layers').append(Q('F.Paste'))
        return code,item
    if not path and re.match(r'^[RC]\d+$',ref):
        size=comp['footprint_candidate'].split()[0]
        if size in {'0402','0603','0805','1206'}:
            dims={'0402':'1005','0603':'1608','0805':'2012','1206':'3216'}[size]
            prefix='Resistor' if ref[0]=='R' else 'Capacitor'
            path=f'{prefix}_SMD:{ref[0]}_{size}_{dims}Metric'
    if not path and re.match(r'^(TP|JP|J)\d+$', ref):
        power=ref in ('J1','J6','J7','J8')
        nums=[p['number'] for p in comp['pins']]
        return interface(ref,nums,1.8 if power else 1.3,1.25 if power else .85,1.9 if power else 1.25)
    if not path:
        raise KeyError((ref,comp['value'],comp['footprint_candidate']))
    group,filename=path.split(':')
    item=parse((library/(group+'.pretty')/(filename+'.kicad_mod')).read_text())
    item[1]=Q(path)
    return path,item


def bounds(item):
    xs,ys=[],[]
    for feature in item:
        if not isinstance(feature,list) or not feature[0].startswith('fp_') or not entries(feature,'layer'):
            continue
        if 'CrtYd' not in get(feature,'layer')[1]: continue
        for tag in ('start','end','mid'):
            for xy in entries(feature,tag):
                xs.append(float(xy[1]));ys.append(float(xy[2]))
    assert xs and ys, item[1]
    return min(xs),min(ys),max(xs),max(ys)


def build(design, library, output, bench=False):
    global WIDTH,HEIGHT
    if bench: WIDTH,HEIGHT=70.,56.
    doc=json.loads(design.read_text())
    codes={net:i+1 for i,net in enumerate(sorted({p['net'] for c in doc['components'] for p in c['pins'] if p['net']}))}
    board=parse('(kicad_pcb (version 20241229) (generator mb05) (general (thickness .6)) (paper "A4") (layers (0 "F.Cu" signal)(2 "In1.Cu" signal)(4 "In2.Cu" signal)(31 "B.Cu" signal)(35 "F.Paste" user "F.Paste")(36 "B.SilkS" user "B.Silkscreen")(37 "F.SilkS" user "F.Silkscreen")(38 "B.Mask" user)(39 "F.Mask" user)(40 "Dwgs.User" user)(44 "Edge.Cuts" user)(46 "B.CrtYd" user "B.Courtyard")(47 "F.CrtYd" user "F.Courtyard")(48 "B.Fab" user)(49 "F.Fab" user)) (setup (pad_to_mask_clearance 0)))')
    if bench:
        get(board,'general')[1][1]='1.2';get(board,'layers')[4:4]=[['6',Q('In3.Cu'),'signal'],['8',Q('In4.Cu'),'signal']]
    board.extend([['net',0,Q('')]]+[['net',value,Q(key)] for key,value in codes.items()])
    ox,oy=100,100
    board.append(['gr_rect',['start',ox,oy],['end',ox+WIDTH,oy+HEIGHT],['stroke',['width',.05],['type','default']],['fill','none'],['layer',Q('Edge.Cuts')],['uuid',uid('edge')]])
    planned={'J11':(9,HEIGHT-3.675),'U1':(23,12),'U2':(28.5,10),'U3':(6,12),'U4':(12,12),'L1':(6.0,7.8),
             'U5':(34,15),'U6':(38.2,13),'U7':(34,10),'U10':(39,19),'U11':(9.5,24),'U12':(18,26),'U13':(21.8,24),
             'U14':(25.5,25),'U15':(28.5,29),'U16':(32.5,27),'U17':(36.8,26),'U18':(32.2,32),'U19':(37,31),
             'Y1':(15.5,7.0),'J1':(8,2.2),'J7':(32,2),'J8':(38.5,2),'J4':(24,2),'J2':(17,2.5),
             'U20':(5,19),'L2':(5,15.5),'D1':(9.7,17.3),'U21':(13.8,21),'Q1':(15.5,15)}
    groupcent={'core':(22,13),'power':(8,10),'actuator':(35,13),'sense':(25,12),'usb':(9,25),'inhibit':(29,27),'charge':(7,21)}
    if bench:
        planned={key:(val[0]*1.66,val[1]*1.55) for key,val in planned.items()}
        planned['J11']=(14.,HEIGHT-3.675)
        groupcent={key:(val[0]*1.66,val[1]*1.55) for key,val in groupcent.items()};groupcent['isolate']=(25,29)
    rows=[]; used=[]; padnets=[]; modules={}
    embedded={}
    for comp in doc['components']:
        ref=comp['ref']; fp,item=shape(comp,library);box=bounds(item);modules[ref]=(comp,fp,item,box)
    def sort_key(pair):
        comp,fp,item,box=pair[1]
        return (0 if pair[0] in planned else 1,-(box[2]-box[0])*(box[3]-box[1]),pair[0])
    for ref,(comp,fp,item,box) in sorted(modules.items(),key=sort_key):
        def absolute(x,y):return (x+box[0],y+box[1],x+box[2],y+box[3])
        def allowed(x,y):
            a,b,c,d=absolute(x,y)
            return (a>=.28 and b>=.28 and c<=WIDTH-.28 and (ref=='J11' or d<=HEIGHT-.28)
                    and all(c+space<=e or g+space<=a or d+space<=f or h+space<=b for e,f,g,h in used))
        space=.95 if bench else .12
        if ref in planned and allowed(*planned[ref]):
            x,y=planned[ref]
            assert allowed(x,y),(ref,x,y,box)
        else:
            tx,ty=planned.get(ref,groupcent.get(comp['sheet'],(12,20)))
            anchor={'C1':'U3','C2':'U3','C3':'U4','C4':'U4','C5':'U1','C6':'U1','C7':'U1','C8':'U1','C9':'U1','C10':'U1','C13':'U1','C14':'Y1','C15':'Y1','C16':'U2','C17':'U2','C22':'U5','C23':'U5','C24':'U6','C26':'U7','C27':'U7','C29':'U10','C30':'U10','C41':'J11','C42':'U11','C43':'U12','C44':'U13','C45':'U14','C46':'U15','C47':'U16','C48':'U17','C49':'U18','C50':'U19'}.get(ref)
            if anchor in planned:tx,ty=planned[anchor]
            options=((a*.5,b*.5) for a in range(1,round(WIDTH*2)) for b in range(1,round(HEIGHT*2)))
            x,y=next(((a,b) for a,b in sorted(options,key=lambda pt:(pt[0]-tx)**2+(pt[1]-ty)**2) if allowed(a,b)),(None,None))
            assert x is not None,ref
        used.append(absolute(x,y))
        item[:]=[child for child in item if not (isinstance(child,list) and child[0] in ('version','generator','generator_version','model','uuid','at','embedded_fonts'))]
        item.extend([['at',ox+x,oy+y],['uuid',uid(ref)]])
        for seq,elem in enumerate(item):
            if not isinstance(elem,list):continue
            if entries(elem,'uuid'):get(elem,'uuid')[1]=uid(f'{ref}/{seq}')
            if elem[0]=='property' and name(elem[1]) in ('Reference','Value'):
                elem[2]=Q(ref if name(elem[1])=='Reference' else comp['value'])
                elem[:]=[v for v in elem if not(isinstance(v,list) and v[0]=='hide')]
                elem.append(['hide','yes'])
        logical={p['number']:p['net'] for p in comp['pins']}
        aliases={('U1','49'):'EP',('U3','9'):'EP',('U11','7'):'EP',('J11','S1'):'SH'}
        actual=set()
        for pad in entries(item,'pad'):
            num=name(pad[1])
            if not num:continue
            num=aliases.get((ref,num),num);actual.add(num);pad[1]=Q(num);net=logical[num]
            if net: pad.append(['net',codes[net],Q(net)])
            padnets.append((ref,num,net))
        assert actual==set(logical),(ref,actual,set(logical))
        from copy import deepcopy
        local=deepcopy(item);codename=fp.split(':')[1]
        item[1]=Q('MB05:'+codename)
        local[1]=Q(codename)
        local[:]=[child for child in local if not(isinstance(child,list) and child[0] in ('at','uuid'))]
        local[2:2]=[['version','20241229'],['generator',Q('mb05')]]
        for child in local:
            if not isinstance(child,list):continue
            child[:]=[inner for inner in child if not(isinstance(inner,list) and inner[0] in ('uuid','net'))]
            if child[0]=='property' and name(child[1]) in ('Reference','Value'):
                child[2]=Q('REF**' if name(child[1])=='Reference' else codename)
        if codename in embedded and serialize(local)!=embedded[codename]:
            codename=codename+'_'+ref;item[1]=Q('MB05:'+codename);local[1]=Q(codename)
        embedded[codename]=serialize(local)
        rows.append(dict(ref=ref,x_mm=x,y_mm=y,footprint=fp,sheet=comp['sheet']))
        board.append(item)
    output.mkdir(parents=True,exist_ok=True)
    cadlib=output/'MB05.pretty';cadlib.mkdir(exist_ok=True)
    for code,blob in embedded.items(): (cadlib/(code+'.kicad_mod')).write_text(blob+'\n')
    (output/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "MB05")(type "KiCad")(uri "${KIPRJMOD}/MB05.pretty")(options "")(descr "MB05 embedded footprint library")))\n')
    classes=[dict(name='Default',clearance=.15,track_width=.18,via_diameter=.55,via_drill=.25)]
    plane_nets=[key for key in codes if key in ('PACK_P','SYS_BAT','BAT_RAW','ACT_IN','ACT_SW','ACT_V','GND')]
    classes.append(dict(name='Power',clearance=.15,track_width=.55,via_diameter=.65,via_drill=.30))
    project=dict(meta=dict(filename='placement.kicad_pro',version=1),board=dict(design_settings=dict(rules=dict(min_clearance=.15,min_track_width=.15,min_hole_clearance=.18,min_via_annular_width=.12,min_through_hole_diameter=.25,min_copper_edge_clearance=.25))),net_settings=dict(meta=dict(version=3),classes=classes,netclass_patterns=[dict(pattern=key,netclass='Power') for key in plane_nets]))
    (output/'placement.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
    (output/'placement.kicad_pcb').write_text('(kicad_pcb\n'+'\n'.join(serialize(v) for v in board[1:])+'\n)\n')
    (output/'placement.json').write_text(json.dumps(dict(units='mm',width=WIDTH,height=HEIGHT,thickness_nominal=1.2 if bench else THICKNESS,design_sha256=hashlib.sha256(design.read_bytes()).hexdigest(),parts=len(rows),nets=len(codes),numbered_pad_instances=len(padnets),rows=rows),indent=2)+'\n')


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--library',type=Path,required=True)
    args.add_argument('--design',type=Path,default=HERE.parent/'design.json')
    args.add_argument('--output',type=Path,default=HERE)
    args.add_argument('--bench',action='store_true')
    run=args.parse_args();build(run.design,run.library,run.output,run.bench)
