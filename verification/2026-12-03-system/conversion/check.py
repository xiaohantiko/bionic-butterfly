"""Compare serialized LCEDA copper with actual KiCad geometry at the three native DRC examples."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import zipfile
from shapely import Point, LineString, box

def outline(x,y,w,h,r):
    if r < 1e-10:
        return box(x-w/2,y-h/2,x+w/2,y+h/2)
    return box(x-w/2+r,y-h/2+r,x+w/2-r,y+h/2-r).buffer(r,quad_segs=128)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('checkout',type=Path)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--archive',type=Path,help='LCEDA bench file; defaults to the one in this checkout')
    ap.add_argument('--allow-mismatch',action='store_true',help='collect evidence on the older conversion')
    args=ap.parse_args()
    mb=args.checkout.resolve()/'hardware/mb05'
    sys.path.insert(0,str(mb/'layout'))
    from build_layout import parse,entries,get,name
    root=parse((mb/'layout-bench/placement.kicad_pcb').read_text())
    def xy(item,tag):
        px,py=map(float,get(item,tag)[1:3])
        return px-100,py-100
    kig={}
    for f in entries(root,'footprint'):
        ref=next(name(p[2]) for p in entries(f,'property') if p[1]=='"Reference"')
        cx,cy=xy(f,'at')
        assert len(get(f,'at'))==3
        for pad in entries(f,'pad'):
            num=name(pad[1])
            if not num or num=='SH':continue
            x,y=map(float,get(pad,'at')[1:3]); w,h=map(float,get(pad,'size')[1:3])
            r=min(w,h)*float(get(pad,'roundrect_rratio')[1]) if entries(pad,'roundrect_rratio') else 0.
            kig[f'{ref}.{num}']=[cx+x,cy+y,w,h,r]
    ka_lines=[(name(get(s,'net')[1]),float(get(s,'width')[1]),xy(s,'start'),xy(s,'end')) for s in entries(root,'segment') if name(get(s,'layer')[1])=='F.Cu']
    ka_vias=[(name(get(v,'net')[1]),float(get(v,'size')[1]),xy(v,'at'),float(get(v,'drill')[1])) for v in entries(root,'via')]
    archive = args.archive or mb/'native/Butterfly-MB05-PCB-Bench.epro2'
    with zipfile.ZipFile(archive) as z:
        lines=z.read(next(n for n in z.namelist() if n.endswith('.epru'))).decode().splitlines()
    docs={}
    for line in lines:
        hdr,v=map(json.loads,line.rstrip('|').split('||',1))
        if hdr['type']=='DOCHEAD':
            rows=[];docs[v['uuid']]=(v['docType'],rows)
        else:rows.append((hdr['type'],hdr['id'],v))
    pcb=next(rows for kind,rows in docs.values() if kind=='PCB')
    components={i:(v,{}) for t,i,v in pcb if t=='COMPONENT'}
    for t,i,v in pcb:
        if t=='ATTR':components[v['parentId']][1][v['key']]=v['value']
    scale=.0254
    def lpt(v,x,y):return v[x]*scale,-v[y]*scale
    lc={}
    for comp,att in components.values():
        cx,cy=lpt(comp,'x','y')
        for t,i,p in docs[att['Footprint']][1]:
            if t!='PAD' or not p['num'] or p['num']=='SH':continue
            dp=p['defaultPad'];x,y=lpt(p,'centerX','centerY')
            assert p['padAngle']==0 and dp['padType']=='RECT'
            lc[att['Designator']+'.'+p['num']]=[cx+x,cy+y,dp['width']*scale,dp['height']*scale,min(dp['width'],dp['height'])*scale*dp.get('radius',0)/200]
    lc_lines=[(v['netName'],v['width']*scale,lpt(v,'startX','startY'),lpt(v,'endX','endY')) for t,i,v in pcb if t=='LINE' and v['layerId']==1]
    lc_vias=[(v['netName'],v['viaDiameter']*scale,lpt(v,'centerX','centerY'),v['holeDiameter']*scale) for t,i,v in pcb if t=='VIA']
    assert set(kig)==set(lc)
    delta=max(abs(a-b) for ref in lc for a,b in zip(lc[ref][:4],kig[ref][:4]))
    assert delta<.000001
    mismatches = [k for k in lc if abs(lc[k][4]-kig[k][4])>1e-6]
    radii_error = max(abs(lc[k][4]-kig[k][4]) for k in kig)
    max_routing_error=0.
    for aa,bb in zip(ka_lines,lc_lines):
        assert aa[0]==bb[0]
        max_routing_error=max(max_routing_error,*(abs(a-b) for a,b in zip([aa[1], *aa[2],*aa[3]], [bb[1], *bb[2],*bb[3]])))
    assert len(ka_lines)==len(lc_lines) and len(ka_vias)==len(lc_vias)
    for aa,bb in zip(ka_vias,lc_vias):
        assert aa[0]==bb[0]
        max_routing_error=max(max_routing_error,*(abs(a-b) for a,b in zip([aa[1],*aa[2],aa[3]],[bb[1],*bb[2],bb[3]])))
    assert max_routing_error<.000001
    def results(pads,lines,vias):
        def pr(p):return [round(x,7) for x in p]
        out={}
        for key,feature,net in [('C23.1','line','GND'),('C47.1','via','ACT_PWR_EN')]:
            geom=pads[key]
            scenarios={}
            for scenario,radius in [('effective_rounded_pad',geom[4])]:
                shape=outline(*geom[:4],radius)
                if feature=='line':
                    possibilities=[(shape.distance(LineString((a,b)))-w/2,pr(a)+pr(b)+[round(w,7)]) for n,w,a,b in lines if n==net]
                else:
                    possibilities=[(shape.distance(Point(a))-w/2,pr(a)+[round(w,7)]) for n,w,a,d in vias if n==net]
                dist,where=min(possibilities)
                scenarios[scenario]={'gap_mm':round(dist,6),'candidate_xy_width_mm':where,'pad_radius_mm':round(radius,7)}
            out[key]=dict(center_dimensions_radius_mm=pr(geom),**scenarios)
        out['U2.4_to_U2.3_mm']=round(outline(*pads['U2.4']).distance(outline(*pads['U2.3'])),6)
        return out
    vcount=Counter((round(v[1],4),round(v[3],4)) for v in lc_vias)
    data={'pad_parameter_max_abs_error_mm':delta,'checked_numbered_top_rectangular_pads':len(lc),'mismatched_effective_corner_radii':len(mismatches),'max_abs_corner_radius_error_mm':radii_error,'checked_top_tracks':len(lc_lines),'checked_vias':len(lc_vias),'max_abs_track_via_coordinate_or_width_error_mm':max_routing_error,'via_diameter_drill_counts':{str(k):v for k,v in vcount.items()},'KiCad':results(kig,ka_lines,ka_vias),'LCEDA_records':results(lc,lc_lines,lc_vias)}
    args.out.write_text(json.dumps(data,indent=2)+'\n')
    print(f'{len(lc)} numbered surface rectangular pads; {len(mismatches)} effective corner-radius differences')
    assert args.allow_mismatch or not mismatches
if __name__=='__main__':
    main()
