#!/usr/bin/env python3
"""Generate a supplemental LCEDA Pro V3 .epro2 project using the public format.
Contains original copper-only interface symbols, footprints, and device records.
No application database or existing project is modified.
"""
from pathlib import Path
import copy, datetime, hashlib, json, zipfile

OUT = Path(__file__).resolve().parent
NAME = 'Butterfly-Copper-Interfaces-V1'
CLIENT = 'bfcopper20260908'
NOW = int(datetime.datetime.now(datetime.timezone.utc).timestamp()*1000)

def uid(key): return hashlib.sha256(('butterfly-copper-v1:'+key).encode()).hexdigest()[:16]
def mil(value): return round(value/0.0254,8)
def j(value): return json.dumps(value,ensure_ascii=False,separators=(',',':'))

docs=[]
def new_doc(kind,key):
    d={'kind':kind,'uuid':uid(key),'rows':[]}; docs.append(d); return d

def add(d,kind,key,data): d['rows'].append((kind,key,data))

def attr(d,key,value,parent='',part=None,x=None,y=None,visible=False,size=10):
    i='a'+str(len(d['rows'])+1)
    a={'groupId':'','locked':False,'zIndex':len(d['rows'])+1,'parentId':parent,
       'key':key,'value':value,'keyVisible':False,'valueVisible':visible,
       'x':x,'y':y,'rotation':0,'color':None,'fillColor':None,'fontFamily':None,
       'fontSize':size,'strikeout':None,'underline':None,'italic':None,
       'fontWeight':None,'align':'LEFT_MIDDLE','version':'2.0'}
    if part is not None:a['partId']=part
    add(d,'ATTR',i,a)

specs=[
    dict(name='BF_SOLDER3_2P2',ref='J1',count=3,pitch=2.2,w=1.4,h=1.8,shape='RECT'),
    dict(name='BF_SOLDER2_2P2',ref='J2',count=2,pitch=2.2,w=1.4,h=1.8,shape='RECT'),
    dict(name='BF_SWD5_POGO_1P27',ref='J3',count=5,pitch=1.27,w=0.9,h=0.9,shape='ELLIPSE'),
    dict(name='BF_TP1_0P9',ref='TP1',count=1,pitch=0,w=0.9,h=0.9,shape='ELLIPSE')
]
# Structural layer declarations use the same public V3 keys as the official sample.
layer_specs=[(1,'TOP','Top Layer','#FF0000'),(2,'BOTTOM','Bottom Layer','#0000FF'),
             (3,'TOP_SILK','Top Silkscreen Layer','#FFCC00'),(4,'BOT_SILK','Bottom Silkscreen Layer','#66CC33'),
             (5,'TOP_SOLDER_MASK','Top Solder Mask Layer','#800080'),(6,'BOT_SOLDER_MASK','Bottom Solder Mask Layer','#AA00FF'),
             (7,'TOP_PASTE_MASK','Top Paste Mask Layer','#808080'),(8,'BOT_PASTE_MASK','Bottom Paste Mask Layer','#800000'),
             (9,'TOP_ASSEMBLY','Top Assembly Layer','#33CC99'),(10,'BOT_ASSEMBLY','Bottom Assembly Layer','#5555FF'),
             (11,'OUTLINE','Board Outline Layer','#FF00FF'),(12,'MULTI','Multi-Layer','#C0C0C0'),
             (13,'DOCUMENT','Document Layer','#FFFFFF'),(14,'MECHANICAL','Mechanical Layer','#F022F0')]
for spec in specs:
    name=spec['name'];n=spec['count'];part=name+'.1';spec['part']=part
    sym=new_doc('SYMBOL',name+':symbol');spec['symbolUuid']=sym['uuid']
    add(sym,'CANVAS','CANVAS',{'originX':0,'originY':0})
    add(sym,'PART',part,{'BBOX':[-20,n*10,50,-n*10],'title':part})
    add(sym,'RECT','body',{'partId':part,'groupId':'','locked':False,'zIndex':1,
        'dotX1':0,'dotY1':-n*10,'dotX2':50,'dotY2':n*10,
        'radiusX':0,'radiusY':0,'rotation':0,'strokeColor':None,'strokeStyle':'SOLID',
        'fillColor':None,'strokeWidth':1,'fillStyle':None})
    for i in range(n):
        pinid='p'+str(i+1); y=(n-1)*10-i*20
        add(sym,'PIN',pinid,{'partId':part,'groupId':'','locked':False,'zIndex':len(sym['rows'])+1,
             'display':True,'x':-20,'y':y,'length':20,'rotation':0,'color':None,'pinShape':'NONE'})
        attr(sym,'Pin Name',str(i+1),pinid,part,3,y,False)
        attr(sym,'Pin Number',str(i+1),pinid,part,-10,y+4,True)
        attr(sym,'Pin Type','Passive',pinid,part,visible=False)
    attr(sym,'Designator',spec['ref'],part=part,x=0,y=n*10+12,visible=True)
    attr(sym,'Name',name,part=part,x=0,y=-n*10-12,visible=True)
    add(sym,'META','META',{'title':name+'_SYM','description':'Original passive copper-interface symbol; pin numbers match footprint pads.','tags':['Butterfly V1','Copper interfaces'],'docType':2,'source':''})

    fp=new_doc('FOOTPRINT',name+':footprint');spec['footprintUuid']=fp['uuid']
    for lid,ltype,lname,color in layer_specs:
        add(fp,'LAYER',j(['LAYER',lid]),{'layerType':ltype,'layerName':lname,'use':True,'show':True,'locked':False,
              'activeColor':color,'activateTransparency':1,'inactiveColor':color,'inactiveTransparency':0.5})
    add(fp,'CANVAS','CANVAS',{'originX':0,'originY':0,'unit':'mm','gridXSize':10,'gridYSize':10,'snapXSize':0.5,
        'snapYSize':0.5,'gridType':'NONE','multiGridType':'NONE','highlightValue':0.5})
    for i in range(n):
        shape={'padType':spec['shape'],'width':mil(spec['w']),'height':mil(spec['h'])}
        if spec['shape']=='RECT':shape['radius']=mil(0.15)
        add(fp,'PAD','pad'+str(i+1),{'groupId':0,'netName':'','layerId':1,'num':str(i+1),
            'centerX':mil(i*spec['pitch']),'centerY':0,'padAngle':0,'hole':None,
            'defaultPad':shape,'specialPad':[],'padOffsetX':0,'padOffsetY':0,'relativeAngle':0,
            'plated':False,'padType':'NORMAL','topSolderExpansion':mil(0.05),'bottomSolderExpansion':None,
            # Official supplied V3 sample uses -3937 for suppressed paste openings.
            'topPasteExpansion':-3937,'bottomPasteExpansion':-3937,'locked':False,'zIndex':i+1,
            'connectMode':None,'spokeSpace':None,'spokeWidth':None,'spokeAngle':None,'unusedInnerLayers':[],'padLen':0})
    # A small silk dot outside pin 1 identifies the origin without a connector body.
    add(fp,'FILL','pin1_mark',{'groupId':0,'netName':'','layerId':3,'width':mil(0.1),'fillStyle':'SOLID',
        'path':[['CIRCLE',mil(-spec['w']/2-0.35),0,mil(0.1)]],
        'locked':False,'zIndex':n+1,'isBridgingCopper':False,'networkList':[],'refs':[]})
    add(fp,'META','META',{'title':name+'_FP','description':'Copper-only pads. No fitted connector. Top paste suppressed; verify imported mask and Gerber.','tags':['Butterfly V1','Copper interfaces'],'source':''})
    dev=new_doc('DEVICE',name+':device');spec['deviceUuid']=dev['uuid']
    add(dev,'META','META',{'title':name,'tags':['Butterfly V1','Copper interfaces'],'source':'','images':[],
        'attributes':{'Name':name,'Designator':spec['ref'],'Footprint Name':name+'_FP',
            'Add into BOM':'no','Convert to PCB':'yes','Symbol':sym['uuid'],'Footprint':fp['uuid'],
            '3D Model':'','3D Model Title':'','3D Model Transform':'','Description':'Copper pads only; no purchased/fitted connector.',
            'Manufacturer':'','Manufacturer Part':'','Supplier':'','Supplier Part':'','Copper only':'yes'}})

board=new_doc('BOARD','board');add(board,'META','META',{'title':'Copper-Interfaces','zIndex':1})
sch=new_doc('SCH','sch');add(sch,'META','META',{'title':'Copper-Interface-Library','source':'','board':board['uuid'],'zIndex':1})
page=new_doc('SCH_PAGE','page');add(page,'CANVAS','CANVAS',{'originX':0,'originY':0})
for index,spec in enumerate(specs):
    x=100+(index%2)*400;y=-100-(index//2)*300;cid='interface'+str(index+1)
    add(page,'COMPONENT',cid,{'locked':False,'zIndex':len(page['rows'])+1,'partId':spec['part'],'groupId':'','x':x,'y':y,'rotation':0,'isMirror':False,'attrs':{}})
    values={'Symbol':spec['symbolUuid'],'Device':spec['deviceUuid'],'Footprint':spec['footprintUuid'],
            'Designator':spec['ref'],'Name':spec['name'],'Unique ID':'BF_INTERFACE_'+str(index+1),
            'Add into BOM':'no','Convert to PCB':'yes','Reuse Block':'','Group ID':'','Channel ID':''}
    for key,value in values.items():
        visible=key in ('Designator','Name');ay=y+(spec['count']*10+12 if key=='Designator' else -spec['count']*10-12)
        attr(page,key,value,cid,x=x,y=ay,visible=visible)
add(page,'META','META',{'title':'Original Copper Interfaces - copy into target schematic','schematic':sch['uuid'],'source':'','zIndex':1})

lines=[]
for d in docs:
    header={'docType':d['kind'],'client':CLIENT,'uuid':d['uuid'],'updateTime':NOW,'version':str(NOW),'user':{'uuid':d['uuid']}}
    lines.append(j({'type':'DOCHEAD','ticket':len(d['rows'])+1})+'||'+j(header)+'|')
    for ticket,(kind,key,data) in enumerate(d['rows'],1):
        lines.append(j({'type':kind,'ticket':ticket,'id':key})+'||'+j(data)+'|')
log='\n'.join(lines)+'\n'
metadata={'title':NAME,'cbb_project':False,'editorVersion':'3.2.186',
          'introduction':'Supplemental copper-only interface project. Four custom devices, no purchased BOM items.',
          'description':'Original generated interface symbols and footprints for copying into the Butterfly V1 main schematic. No PCB routing or production approval.','tags':'["Butterfly V1","Copper interfaces"]'}
OUT.mkdir(parents=True,exist_ok=True)
(OUT/(NAME+'.epru')).write_text(log)
(OUT/'project2.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
(OUT/'interface-manifest.json').write_text(json.dumps({'project':NAME,'specs':specs,'schematicUuid':sch['uuid'],'pageUuid':page['uuid'],'boardUuid':board['uuid'],'generatedAt':NOW},ensure_ascii=False,indent=2)+'\n')
archive=OUT/(NAME+'.epro2')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('project2.json',json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    z.writestr(NAME+'.epru',log)
print(archive)
print('documents',len(docs),'rows',len(lines),'bytes',archive.stat().st_size)
