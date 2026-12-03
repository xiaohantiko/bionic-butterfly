"""Translate MB05's real KiCad copper/pad geometry and schematic documents to LCEDA Pro V3."""
import copy
import hashlib
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
MB=HERE.parent
sys.path.insert(0,str(MB/"layout"))
from build_layout import parse,entries,get,name

bench="--bench" in sys.argv
layout=MB/("layout-bench" if bench else "layout")
label="Butterfly-MB05-PCB"+("-Bench" if bench else "")
L={"F.Cu":1,"B.Cu":2,"In1.Cu":15,"In2.Cu":16,"In3.Cu":17,"In4.Cu":18,"F.SilkS":3,"F.Paste":7,"F.Fab":9,"F.CrtYd":48}
def uid(key):return hashlib.sha256(("MB05-native-v2:"+key).encode()).hexdigest()[:32]
def compact(obj):return json.dumps(obj,ensure_ascii=False,separators=(",",":"))
def mil(mm):return round(float(mm)/.0254,6)
def point(x,y):return (mil(x),-mil(y))
def boardpoint(x,y):return point(float(x)-100,float(y)-100)
def props(item):return {name(p[1]):name(p[2]) for p in entries(item,"property")}
def read(raw):
    docs=[]
    for line in raw.splitlines():
        if not line.strip():continue
        left,right=line.rstrip("|").split("||",1)
        h,v=json.loads(left),json.loads(right)
        if h["type"]=="DOCHEAD":
            docs.append(dict(head=v,rows=[]));continue
        docs[-1]["rows"].append([h["type"],h["id"],v])
    return docs
def doc(kind,key):
    return dict(head=dict(docType=kind,client="MB05",uuid=uid(key),updateTime=1796306400000,version="1796306400000",
                          editVersion="3.2.186",user={"uuid":uid("author")}),rows=[])
def add(d,t,v,identifier=None):
    identifier=identifier or "e"+str(len(d["rows"])+1)
    d["rows"].append([t,identifier,v])
    return identifier
def meta(d):return next(v for t,_,v in d["rows"] if t=="META")
def renumber(d):
    old={k:"e"+str(i) for i,(t,k,v) in enumerate(d["rows"],1) if t not in ("META","CANVAS","PART")}
    for row in d["rows"]:
        row[1]=old.get(row[1],row[1])
        for attr in ("lineGroup","parentId"):
            if attr in row[2]:
                row[2][attr]="-".join(old.get(s,s) for s in row[2][attr].split("-"))
    return old
def xyline(points,close=False):
    points=list(points)
    if close and points[-1]!=points[0]:points.append(points[0])
    return list(points[0])+["L"]+[n for pt in points[1:] for n in pt]
def poly(d,layer,pts,width,close=False):
    return add(d,"POLY",dict(groupId=0,netName="",layerId=layer,width=mil(width),path=xyline(pts,close),
                              locked=False,zIndex=len(d["rows"]),polyType="NORMAL"))
def attr(d,parent,key,value,visible=False):
    return add(d,"ATTR",dict(groupId=0,parentId=parent,layerId=3,x=None,y=None,key=key,value=value,keyVisible=False,
                             valueVisible=visible,fontFamily="default",fontSize=32,strokeWidth=4,bold=False,italic=False,
                             origin="LEFT_BOTTOM",angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=len(d["rows"])))
def base(d,pcb=False):
    for t,rid,v in layer_rows:
        lyr=json.loads(rid)[1]
        if lyr>(18 if bench else 16) and lyr not in (47,48,49,56,57):continue
        v=dict(v)
        if lyr in (15,16,17,18):v.update(use=pcb,show=pcb)
        add(d,t,v,rid)
    add(d,"CANVAS",dict(originX=0,originY=0,unit="mm",gridXSize=5,gridYSize=5,snapXSize=1,snapYSize=1,
                        gridType="OUTLETS",multiGridType="NONE",highlightValue=.5),"CANVAS")
    add(d,"ACTIVE_LAYER",{"layerId":1},"ACTIVE_LAYER")


def footprint_geom(d,f):
    members={}
    for piece in entries(f,"pad"):
        number=name(piece[1]);kind,shape=piece[2:4]
        at=get(piece,"at")[1:]
        x,y=point(*at[:2])
        w,h=map(mil,get(piece,"size")[1:])
        layers=[name(item) for item in get(piece,"layers")[1:]]
        radius=min(w,h)*float(get(piece,"roundrect_rratio")[1]) if shape=="roundrect" else 0
        if layers==["F.Paste"]:
            assert not number and len(at)==2
            add(d,"FILL",dict(groupId=0,netName="",layerId=7,width=0,fillStyle="SOLID",
                              path=[["R",x-w/2,y+h/2,w,h,0,0,radius]],locked=False,zIndex=len(d["rows"]),
                              isBridgingCopper=False,networkList=[],refs=[]))
            continue
        solid={"padType":{"rect":"RECT","roundrect":"RECT","circle":"ELLIPSE","oval":"OVAL"}[shape],"width":w,"height":h}
        if solid["padType"]=="RECT":
            # LCEDA stores the rounded-corner diameter as a percentage of the shorter side.
            solid["radius"]=round(200*float(get(piece,"roundrect_rratio")[1]),6) if shape=="roundrect" else 0
        hole=None
        if entries(piece,"drill"):
            drill=get(piece,"drill")[1:]
            hole=({"holeType":"SLOT","width":mil(drill[1]),"height":mil(drill[2])} if drill[0]=="oval"
                  else {"holeType":"ROUND","width":mil(drill[0]),"height":mil(drill[0])})
        pad=add(d,"PAD",dict(groupId=0,netName="",layerId=(12 if hole else 1),num=number,
             centerX=x,centerY=y,padAngle=float(at[2]) if len(at)>2 else 0,hole=hole,defaultPad=solid,specialPad=[],
             padOffsetX=0,padOffsetY=0,relativeAngle=0,plated=kind=="thru_hole",padType="NORMAL",topSolderExpansion=None,
             bottomSolderExpansion=None,topPasteExpansion=None if "F.Paste" in layers else -3937,bottomPasteExpansion=-3937,
             locked=False,zIndex=len(d["rows"]),connectMode=None,spokeSpace=None,spokeWidth=None,spokeAngle=None,
             unusedInnerLayers=[],padLen=0))
        if number:members.setdefault(number,[]).append(pad)
    for kind in ("fp_line","fp_rect","fp_poly"):
        for obj in entries(f,kind):
            layer=L.get(name(get(obj,"layer")[1]))
            if layer is None:continue
            width=float(get(get(obj,"stroke"),"width")[1])
            if kind=="fp_poly":
                pts=[point(*s[1:]) for s in get(obj,"pts")[1:]]
            else:
                x,y=point(*get(obj,"start")[1:]);xx,yy=point(*get(obj,"end")[1:])
                pts=[(x,y),(xx,yy)] if kind=="fp_line" else [(x,y),(xx,y),(xx,yy),(x,yy)]
            if kind=="fp_poly" and name(get(obj,"fill")[1])=="solid":
                add(d,"FILL",dict(groupId=0,netName="",layerId=layer,width=mil(width),fillStyle="SOLID",
                    path=[xyline(pts,True)],locked=False,zIndex=len(d["rows"]),isBridgingCopper=False,networkList=[],refs=[]))
            else:poly(d,layer,pts,width,kind!="fp_line")
    return members


source=MB/"Butterfly-MB05-integrated-review.epro2"
with zipfile.ZipFile(source) as z:
    docs=read(z.read(next(i for i in z.namelist() if i.endswith(".epru"))).decode())
    project=json.loads(z.read("project2.json"))
project.update(title=label,description="Physical copper layout translation; refill, stack approval and DRC required")
layer_rows=json.loads((HERE/"layers.json").read_text())
board=parse((layout/"placement.kicad_pcb").read_text())
features=entries(board,"footprint")
refs={props(item)["Reference"]:item for item in features}
models=dict()
for ref,item in refs.items():
    footprint=name(item[1]).split(":")[-1]
    if footprint in models:continue
    d=doc("FOOTPRINT","fp:"+footprint);base(d)
    f=parse((layout/"MB05.pretty"/(footprint+".kicad_mod")).read_text())
    members=footprint_geom(d,f)
    attr(d,"","Footprint",footprint);attr(d,"","Designator","U?")
    add(d,"META",dict(title=footprint,description="MB05 local KiCad land pattern",tags=["MB05"],source=""),"META")
    models[footprint]=(d,members);docs.append(d)

devices={}
symbols={}
pages=[]
boardid=None
for d in docs:
    kind=d["head"]["docType"]
    if kind=="BOARD":boardid=d["head"]["uuid"];meta(d)["title"]="MB05"
    if kind=="SYMBOL":
        ref=meta(d)["title"].split("_")[-1]
        pin_ids=renumber(d)
        symbols[ref]=pin_ids
        for t,rid,v in d["rows"]:
            if t=="ATTR" and v.get("key")=="Designator":v["value"]=ref.rstrip("0123456789")+"?"
        meta(d)["description"]="MB05 review schematic symbol."
    if kind=="SCH_PAGE":pages.append(d)
    if kind=="DEVICE":
        values=meta(d)["attributes"];ref=values["Designator"];fp=name(refs[ref][1]).split(":")[-1]
        values.update(Designator=ref.rstrip("0123456789")+"?",Footprint=models[fp][0]["head"]["uuid"],
                      Qualification="ENGINEERING_REVIEW")
        values.update({"Footprint Name":fp,"Convert to PCB":"yes","Add into BOM":"yes"})
        devices[ref]=d["head"]["uuid"]

byref={}
for d in pages:
    mapping=renumber(d)
    parents={v.get("parentId"):v["value"] for t,_,v in d["rows"] if t=="ATTR" and v.get("key")=="Designator"}
    values={}
    for typ,rid,v in d["rows"]:
        if typ!="ATTR":continue
        parent=v.get("parentId")
        if parent in parents:
            values.setdefault(parent,{})[v["key"]]=v
        elif parent and "-" in parent and parent.split("-")[0] in parents:
            cid,oldpin=parent.split("-",1)
            v["parentId"]=cid+"-"+symbols[parents[cid]].get(oldpin,oldpin)
    for pid,ref in parents.items():
        va=values[pid];fp=name(refs[ref][1]).split(":")[-1]
        va["Convert to PCB"]["value"]="yes";va["Add into BOM"]["value"]="yes"
        va["Qualification"]["value"]="ENGINEERING_REVIEW"
        template=va["Device"]
        for key,val in (("Footprint",models[fp][0]["head"]["uuid"]),("Footprint Name",fp)):
            add(d,"ATTR",dict(template,key=key,value=val))
        byref[ref]=va["Unique ID"]["value"]

pcb=doc("PCB","pcb");base(pcb,True)
net_names=sorted({name(get(pad,"net")[1]) for ft in features for pad in entries(ft,"pad") if entries(pad,"net")})
for netname in [""]+net_names:
    add(pcb,"NET",dict(netType=None,specialColor=None,retLine=True,differentialName=None,isPositiveNet=False,
                      equalLengthGroupName=None),compact(["NET",netname]))

for ref,item in refs.items():
    fp=name(item[1]).split(":")[-1];foot,members=models[fp]
    x,y=boardpoint(*get(item,"at")[1:3])
    cid=add(pcb,"COMPONENT",dict(partitionId="",groupId=0,layerId=1,x=x,y=y,angle=0,attrs={"Unique ID":byref[ref],
                                 "Reuse Block":"","Group ID":"","Channel ID":""},locked=False,zIndex=len(pcb["rows"])))
    for tag,val in (("Footprint",foot["head"]["uuid"]),("Device",devices[ref]),("Designator",ref)):
        attr(pcb,cid,tag,val)
    numbers=Counter()
    for pad in entries(item,"pad"):
        number=name(pad[1]);n=numbers[number];numbers[number]+=1
        if not number:continue
        net=name(get(pad,"net")[1]) if entries(pad,"net") else ""
        add(pcb,"PAD_NET",dict(partitionId="",padNet=net,padLen=0),compact(["PAD_NET",cid,number,members[number][n]]))

def layer(item):return L[name(get(item,"layer")[1])]
for segment in entries(board,"segment"):
    x,y=boardpoint(*get(segment,"start")[1:]);xx,yy=boardpoint(*get(segment,"end")[1:])
    add(pcb,"LINE",dict(partitionId="",groupId=0,netName=name(get(segment,"net")[1]),layerId=layer(segment),
                        startX=x,startY=y,endX=xx,endY=yy,width=mil(get(segment,"width")[1]),locked=False,zIndex=len(pcb["rows"])))
for via in entries(board,"via"):
    x,y=boardpoint(*get(via,"at")[1:])
    add(pcb,"VIA",dict(partitionId="",groupId=0,netName=name(get(via,"net")[1]),ruleName="",centerX=x,centerY=y,
                       holeDiameter=mil(get(via,"drill")[1]),viaDiameter=mil(get(via,"size")[1]),viaType="NORMAL",
                       topSolderExpansion=None,bottomSolderExpansion=None,locked=False,zIndex=len(pcb["rows"]),unusedInnerLayers=[]))
outline=get(board,"gr_rect");x,y=boardpoint(*get(outline,"start")[1:]);xx,yy=boardpoint(*get(outline,"end")[1:])
poly(pcb,11,[(x,y),(xx,y),(xx,yy),(x,yy)],.05,True)
for index,zone in enumerate(entries(board,"zone")):
    def points(polygon):
        return xyline([boardpoint(*p[1:]) for p in get(polygon,"pts")[1:]],True)
    border=points(get(zone,"polygon"))
    add(pcb,"POUR",dict(partitionId="",groupId=0,netName=name(get(zone,"net")[1]),layerId=layer(zone),width=0,
                        name="GND"+str(index+1),order=index,path=[border],pourType={"pourType":"SOLID","fineness":8},
                        keepIsland=False,locked=False,zIndex=len(pcb["rows"])))
add(pcb,"META",dict(title="MB05 PCB",parent="",source="",board=boardid,zIndex=1),"META")
docs.append(pcb)
def serialize(docs):
    lines=[]
    for d in docs:
        lines.append(compact(dict(type="DOCHEAD",ticket=len(d["rows"])+1))+"||"+compact(d["head"])+"|")
        seen=set()
        for i,(t,rid,v) in enumerate(d["rows"],1):
            assert (t,rid) not in seen,(t,rid);seen.add((t,rid))
            lines.append(compact(dict(type=t,id=rid,ticket=i))+"||"+compact(v)+"|")
    return "\n".join(lines)+"\n"
raw=serialize(docs)
with zipfile.ZipFile(HERE/(label+".epro2"),"w",compression=zipfile.ZIP_DEFLATED) as z:
    for filename,data in (("project2.json",compact(project)),(label+".epru",raw)):
        info=zipfile.ZipInfo(filename,(2026,12,3,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
counts=Counter(t for t,_,v in pcb["rows"])
archfile=HERE/(label+".epro2")
with zipfile.ZipFile(archfile) as archive:
    assert archive.testzip() is None
    readback=read(archive.read(label+".epru").decode())
des={c["ref"]:{str(pin["number"]):pin["net"] or "" for pin in c["pins"]} for c in json.loads((MB/"design.json").read_text())["components"]}
assert set(des)==set(refs)==set(byref)
lookup={d["head"]["uuid"]:d for d in readback}
checked={}
for sch in (d for d in readback if d["head"]["docType"]=="SCH_PAGE"):
    role={rid:{} for typ,rid,v in sch["rows"] if typ=="COMPONENT"}
    for typ,rid,v in sch["rows"]:
        if typ=="ATTR" and v["parentId"] in role:role[v["parentId"]][v["key"]]=v["value"]
    for cid,attrs in role.items():
        ref=attrs["Designator"];assert attrs["Footprint"]==meta(lookup[attrs["Device"]])["attributes"]["Footprint"]
        sy=lookup[attrs["Symbol"]]
        assert set(des[ref])=={v["value"] for t,r,v in sy["rows"] if t=="ATTR" and v["key"]=="Pin Number"}
        checked[ref]=attrs
pcb_read=next(d for d in readback if d["head"]["docType"]=="PCB")
role={rid:{} for typ,rid,v in pcb_read["rows"] if typ=="COMPONENT"}
for typ,rid,v in pcb_read["rows"]:
    if typ=="ATTR":role[v["parentId"]][v["key"]]=v["value"]
pinsets={k:{} for k in des}
seen_pad_links=0
radius_checks=0
for typ,rid,v in pcb_read["rows"]:
    if typ!="PAD_NET":continue
    _,cid,num,padid=json.loads(rid);attrs=role[cid];ref=attrs["Designator"]
    assert attrs["Footprint"]==checked[ref]["Footprint"]
    fpdoc=lookup[attrs["Footprint"]]
    actual=next(data for t,ident,data in fpdoc["rows"] if t=="PAD" and ident==padid)
    assert actual["num"]==num and v["padNet"]==des[ref][num],(ref,num,v)
    shape=actual["defaultPad"]
    if shape["padType"]=="RECT":
        src=next(p for p in entries(refs[ref],"pad") if name(p[1])==num)
        r_src=(min(map(float,get(src,"size")[1:]))*float(get(src,"roundrect_rratio")[1])
               if src[3]=="roundrect" else 0.0)
        r_eda=min(shape["width"],shape["height"])*.0254*shape["radius"]/200
        assert abs(r_src-r_eda)<1e-6,(ref,num,r_src,r_eda)
        radius_checks+=1
    pinsets[ref][num]=v["padNet"];seen_pad_links+=1
assert pinsets==des
evidence=dict(source_kicad_sha256=hashlib.sha256((layout/"placement.kicad_pcb").read_bytes()).hexdigest(),
              project_sha256=hashlib.sha256(archfile.read_bytes()).hexdigest(),
              footprints=len(models),refs=len(checked),logical_pins=sum(map(len,des.values())),
              matching_board_pad_links=seen_pad_links,matching_rectangular_corner_radii=radius_checks,
              nets=len(net_names),segments=counts["LINE"],vias=counts["VIA"],
              copper_layers=6 if bench else 4,pour_outlines=counts["POUR"],precomputed_pour_results=0,
              native_drc_status="not asserted by generator",source_layout=layout.name)
(HERE/(label+"-readback.json")).write_text(json.dumps(evidence,indent=2)+"\n")
print(json.dumps(evidence,indent=2))
