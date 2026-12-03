"""Blender 5.1: build an editable, dimension-faithful ground fixture scene.

Run with Blender --background --factory-startup --python this_file.py -- --render
STL source vertices remain unchanged; all dimensions are metres in Blender.
"""
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector

HERE=Path(__file__).resolve().parent
CAD=HERE.parent/"cad"
parser=argparse.ArgumentParser()
parser.add_argument("--render",action="store_true")
parser.add_argument("--samples",type=int,default=48)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
spec=importlib.util.spec_from_file_location("source_mesh_check",CAD/"mesh_check.py")
check=importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

MM=.001
for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
assembly=bpy.context.scene
assembly.name="01_Assembly"
for scene in list(bpy.data.scenes):
    if scene!=assembly:bpy.data.scenes.remove(scene)
for collection in list(bpy.data.collections):bpy.data.collections.remove(collection)


def collection(scene,name):
    group=bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


def material(name,color,metallic=0,roughness=.35,alpha=1):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*color,alpha)
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=(*color,alpha)
    bsdf.inputs["Metallic"].default_value=metallic
    bsdf.inputs["Roughness"].default_value=roughness
    bsdf.inputs["Alpha"].default_value=alpha
    return mat


slate=material("01 | Slate polymer",(.065,.10,.15),roughness=.38)
steelblue=material("02 | Steel-blue polymer",(.115,.20,.28),roughness=.38)
teal=material("03 | Teal polymer",(.035,.42,.43),roughness=.34)
amber=material("04 | Amber polymer",(.96,.47,.06),roughness=.36)
metal=material("Reference | brushed steel",(.40,.47,.55),.78,.25)
placeholder_mat=material("Reference | transparent envelope",(.95,.28,.055),roughness=.24,alpha=.18)
wire_mat=material("Reference | envelope outline",(.70,.16,.025),roughness=.34)
floor_mat=material("Studio | warm white",(.76,.79,.81),roughness=.65)
ink=material("Studio | annotation",(.09,.15,.20),roughness=.7)

parts_collection=collection(assembly,"01 | PRINT PARTS / four editable meshes")
rig_collection=collection(assembly,"00 | CONTROLS / height + explode")
reference_collection=collection(assembly,"02 | REFERENCES / not printable")
hardware_collection=collection(assembly,"03 | HARDWARE / illustrative only")
studio_collection=collection(assembly,"90 | STUDIO / cameras + lighting")

ctrl=bpy.data.objects.new("CTRL_Assembly",None)
rig_collection.objects.link(ctrl)
ctrl.empty_display_type="PLAIN_AXES"
ctrl.empty_display_size=.012
ctrl["plate_height_mm"]=40.0
ctrl.id_properties_ui("plate_height_mm").update(min=26,max=54,soft_min=26,soft_max=54,description="Plate bottom height above table; existing SCAD range, millimetres")
ctrl["explode"]=0.0
ctrl.id_properties_ui("explode").update(min=0,max=1,soft_min=0,soft_max=1,description="0=assembled; 1=separated presentation. Animated frames 1/60/120.")
ctrl["usage"]="Frame 1 or 120: assembly. Frame 60: exploded. Height is adjustable 26–54 mm."
for frame,value in ((1,0),(60,1),(120,0)):
    ctrl["explode"]=value
    ctrl.keyframe_insert(data_path='["explode"]',frame=frame)


def driver(obj,index,expression):
    curve=obj.driver_add("location",index)
    d=curve.driver
    d.type="SCRIPTED"
    for name,prop in (("e","explode"),("h","plate_height_mm")):
        var=d.variables.new();var.name=name;var.type="SINGLE_PROP"
        var.targets[0].id=ctrl
        var.targets[0].data_path='["'+prop+'"]'
    d.expression=expression


def mesh_object(name,vertices,faces,group,mat=None):
    mesh=bpy.data.meshes.new(name+" | mesh")
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    group.objects.link(obj)
    if mat:obj.data.materials.append(mat)
    return obj


def box(name,size_mm,group,mat):
    x,y,z=[v*MM for v in size_mm]
    vertices=[(0,0,0),(x,0,0),(x,y,0),(0,y,0),(0,0,z),(x,0,z),(x,y,z),(0,y,z)]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return mesh_object(name,vertices,faces,group,mat)


def cylinder(name,radius,length,location,group,mat=metal,axis=(0,0,1),sides=32):
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=sides,
                         radius1=radius*MM,radius2=radius*MM,depth=length*MM)
    mesh=bpy.data.meshes.new(name+" | mesh")
    bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh);group.objects.link(obj)
    obj.location=Vector(location)*MM
    obj.rotation_mode="QUATERNION"
    obj.rotation_quaternion=Vector(axis).to_track_quat("Z","Y")
    obj.data.materials.append(mat)
    obj["reference_only"]=True
    obj["note"]="Illustrative fastener, not a validated supplier part; no modelled threads."
    return obj


def bevel(obj,width=.18):
    mod=obj.modifiers.new("DISPLAY ONLY | edge softening — source mesh unchanged","BEVEL")
    mod.width=width*MM
    mod.segments=3
    mod.limit_method="ANGLE"
    mod.angle_limit=math.radians(35)
    # Exact triangulated CAD faces can create bevel seams; keep this optional effect off.
    mod.show_viewport=False
    mod.show_render=False


source_reports={}
parts={}
names={"base":"01_Base | 底座 120×100×8 mm", "riser":"02_Riser | 立架 76×36×110 mm",
       "plate":"03_Plate | 安装板 68×80×6 mm", "clamp_bar":"04_Clamp | 压条 42×8×4 mm"}
mats={"base":slate,"riser":steelblue,"plate":teal,"clamp_bar":amber}
for part in ("base","riser","plate","clamp_bar"):
    path=CAD/(part+".stl")
    source_reports[part]=check.inspect(path)
    faces_mm=check.stl_faces(path)
    unique={};vertices=[];faces=[]
    for face in faces_mm:
        indexes=[]
        for v in face:
            key=tuple(round(c,5) for c in v)
            if key not in unique:
                unique[key]=len(vertices)
                vertices.append(tuple(c*MM for c in v))
            indexes.append(unique[key])
        faces.append(indexes)
    obj=mesh_object(names[part],vertices,faces,parts_collection,mats[part])
    obj.parent=ctrl
    obj["part_id"]=part
    obj["is_print_part"]=True
    obj["source_stl"]=part+".stl"
    obj["source_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    obj["local_size_mm"]=source_reports[part]["size_mm"]
    obj["fabrication_note"]="Source mesh equals delivered STL. Bevel is display-only; use original STL for the current print design."
    bevel(obj)
    parts[part]=obj

parts["riser"].location=(0,.060,.008)
for part in ("plate","clamp_bar"):
    parts[part].rotation_euler=(math.pi/2,0,0)
parts["plate"].location.x=-.034
driver(parts["plate"],1,"(60-18*e)/1000")
driver(parts["plate"],2,"min(max(h,26),54)/1000")
parts["clamp_bar"].location.x=-.021
driver(parts["clamp_bar"],1,"(46-36*e)/1000")
driver(parts["clamp_bar"],2,"(min(max(h,26),54)+36)/1000")

envelope=box("REF_Envelope | 20×8×18 mm 占位，非实际舵机",(20,8,18),reference_collection,placeholder_mat)
envelope.parent=ctrl
envelope.location.x=-.010
driver(envelope,1,"(46-27*e)/1000")
driver(envelope,2,"(min(max(h,26),54)+31)/1000")
envelope["reference_only"]=True
envelope["not_a_selected_servo"]=True
envelope["note"]="Stationary body envelope only; excludes moving shafts, wires, sensors and wing sweep."
outline=bpy.data.objects.new("REF_Envelope outline",envelope.data.copy())
reference_collection.objects.link(outline)
outline.parent=envelope
outline.data.materials.clear();outline.data.materials.append(wire_mat)
wire=outline.modifiers.new("Envelope edges","WIREFRAME")
wire.thickness=.16*MM
outline["reference_only"]=True

# Illustration only: washers, heads and shanks. Actual supplier hardware remains unverified.
for x in (-26,26):
    for z in (62,94):
        anchor=bpy.data.objects.new("REF_Plate fastener %d %d"%(x,z),None)
        hardware_collection.objects.link(anchor);anchor.parent=ctrl
        driver(anchor,1,"-18*e/1000")
        for label,radius,length,y in (("shank",1.5,20,63.4),("head",2.75,2.8,52), ("washer",4.25,.6,53.7)):
            obj=cylinder("REF_M3_plate_%s_%d_%d"%(label,x,z),radius,length,(x,y,z),hardware_collection,axis=(0,1,0))
            obj.parent=anchor
        for label,radius,length,y in (("rear washer",4.25,.6,66.3),("nut",3.15,2.4,67.8)):
            obj=cylinder("REF_M3_plate_%s_%d_%d"%(label,x,z),radius,length,(x,y,z),hardware_collection,axis=(0,1,0),sides=6 if label=="nut" else 32)
            obj.parent=ctrl

for x in (-16,16):
    anchor=bpy.data.objects.new("REF_Clamp fastener %d"%x,None)
    hardware_collection.objects.link(anchor);anchor.parent=ctrl
    driver(anchor,1,"-36*e/1000")
    driver(anchor,2,"(min(max(h,26),54)+40)/1000")
    for label,radius,length,y in (("shank",1.5,25,53.9),("head",2.75,2.8,40),("washer",4.25,.6,41.7)):
        obj=cylinder("REF_M3_clamp_%s_%d"%(label,x),radius,length,(x,y,0),hardware_collection,axis=(0,1,0));obj.parent=anchor
    rear=bpy.data.objects.new("REF_Clamp rear fastener %d"%x,None)
    hardware_collection.objects.link(rear);rear.parent=ctrl
    driver(rear,1,"-18*e/1000")
    driver(rear,2,"(min(max(h,26),54)+40)/1000")
    for label,radius,length,y in (("rear washer",4.25,.6,60.3),("nut",3.15,2.4,61.8)):
        obj=cylinder("REF_M3_clamp_%s_%d"%(label,x),radius,length,(x,y,0),hardware_collection,axis=(0,1,0),sides=6 if label=="nut" else 32);obj.parent=rear

for x in (-22,22):
    for y in (74,88):
        for label,radius,length,z in (("shank",1.5,16,11),("head",2.75,2.8,1.6),("washer",4.25,.6,14.3),("nut",3.15,2.4,15.8)):
            obj=cylinder("REF_M3_base_%s_%d_%d"%(label,x,y),radius,length,(x,y,z),hardware_collection,sides=6 if label=="nut" else 32);obj.parent=ctrl


def configure_scene(scene):
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1.0
    scene.unit_settings.length_unit="MILLIMETERS"
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=args.samples
    scene.cycles.use_denoising=True
    scene.render.resolution_x=1600
    scene.render.resolution_y=1200
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    scene.view_settings.view_transform="AgX"
    world=bpy.data.worlds.new(scene.name+" | world")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.7,.78,.85,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.3
    scene.world=world
    scene["scope"]="GROUND MOTION TEST FIXTURE. No flight or force validation."
    scene["unit_note"]="Mesh coordinates are metres; viewport dimension display is millimetres."


def aim(obj,point):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()


def studio(scene,group,target,cam_position,scale):
    floor=box(scene.name+" | studio floor",(2000,2000,3),group,floor_mat)
    floor.location=(-1,-1,-.0035)
    floor.hide_select=True
    floor["not_a_print_part"]=True
    data=bpy.data.cameras.new(scene.name+" | orthographic camera")
    cam=bpy.data.objects.new(scene.name+" | Camera",data)
    group.objects.link(cam)
    cam.location=cam_position
    data.type="ORTHO";data.ortho_scale=scale
    data.clip_start=.001;data.clip_end=10
    aim(cam,target);scene.camera=cam
    for name,pos,energy,size in (("Key",(-.25,-.22,.35),1.5,.25),
                                  ("Fill",(.28,-.05,.22),.875,.22),
                                  ("Rim",(.05,.30,.35),2,.18)):
        light=bpy.data.lights.new(scene.name+" | "+name,"AREA")
        light.energy=energy;light.shape="DISK";light.size=size
        obj=bpy.data.objects.new(light.name,light);group.objects.link(obj)
        obj.location=pos;aim(obj,target)
    return cam


configure_scene(assembly)
studio(assembly,studio_collection,(0,.045,.060),(.24,-.33,.24),.255)
assembly.frame_start=1;assembly.frame_end=120;assembly.render.fps=30
for frame,label in ((1,"ASSEMBLED / 装配"),(60,"EXPLODED / 分解"),(120,"ASSEMBLED / 装配")):
    assembly.timeline_markers.new(label,frame=frame)

# A second scene contains only copies of the four printable meshes, flat on their print faces.
layout=bpy.data.scenes.new("02_Parts")
configure_scene(layout)
layout_group=collection(layout,"01 | FOUR PARTS / print orientation")
layout_studio=collection(layout,"90 | STUDIO")
layout_positions={"base":(-100,-45,0),"riser":(40,-45,0),"plate":(90,-45,0),"clamp_bar":(102,53,0)}
for part,original in parts.items():
    obj=bpy.data.objects.new(original.name+" | flat",original.data)
    layout_group.objects.link(obj)
    obj.location=Vector(layout_positions[part])*MM
    obj["part_id"]=part;obj["is_print_part"]=True
    obj["source_sha256"]=original["source_sha256"]
    obj["note"]="Shared source mesh with assembly: editing vertices updates both scenes. No modifiers applied."
    bevel(obj)
studio(layout,layout_studio,(0,.008,.022),(.18,-.30,.39),.39)
layout.render.resolution_x=1800;layout.render.resolution_y=1200

guide="""蝴蝶 V3 — 单翼地面夹具 Blender 模型

这是前一版四个地面夹具STL的可编辑Blender场景，不是可飞行蝴蝶整机。
数据单位为米，显示单位为毫米；底座120×100×8 mm。

01_Assembly：装配。第1帧/120帧为装配，第60帧为分解。Space播放展示。
选择CTRL_Assembly，在对象属性/自定义属性调整plate_height_mm（26—54）。
explode属性已做动画；查看分解建议直接跳第60帧，不必改动画关键帧。
02_Parts：四个零件按打印方向平铺。两个场景共享原始网格。

左侧集合：PRINT PARTS为四个实际零件，REFERENCES为20×8×18 mm主体占位，
HARDWARE为五金示意，STUDIO为渲染用地面/相机/灯光。只有四个零件属于打印件。
橙色透明占位不是选定舵机，不含活动轴、导线、翼根或完整运动范围。
螺栓螺母未建螺纹，仅展示；真实供货件和打印装配尚未验证。

四件的mesh数据与原STL一致，可选倒角修改器默认关闭且未应用。
既有打印设计请继续使用原STL；从Blender再导出时必须检查单位、修改器和选中对象。
此场景是桌面测试工具，质量不计入飞行器。

制作与接线说明见同目录README.md以及上级bench/README.md。
"""
text=bpy.data.texts.new("START_HERE_先读说明.txt");text.write(guide)
source=bpy.data.texts.new("build_blender.py");source.write(Path(__file__).read_text())

# Set an immediately useful modelling view; no studio plane obscuring object selection.
bpy.context.window.scene=assembly
assembly.frame_set(1)
bpy.context.view_layer.update()
for obj in assembly.objects:obj.select_set(False)
parts["plate"].select_set(True)
bpy.context.view_layer.objects.active=parts["plate"]
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.clip_start=.001;space.clip_end=10
            space.shading.type="MATERIAL"
            space.overlay.show_floor=False
            space.overlay.show_axis_x=False;space.overlay.show_axis_y=False
            space.overlay.show_extras=False
            space.region_3d.view_distance=.28
            space.region_3d.view_location=(0,.045,.060)
            space.region_3d.view_rotation=assembly.camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective="PERSP"
            space.lens=50
        elif area.type=="PROPERTIES":
            area.spaces.active.context="OBJECT"

blend=HERE/"Butterfly-V3-Bench.blend"
# Blender 5.1 can reset the inactive scene's length display during scene switching.
# Reapply display units after all switches, before each save; metre geometry never changes.
for s in bpy.data.scenes:s.unit_settings.length_unit="MILLIMETERS"
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
report={"blender_version":bpy.app.version_string,"blend_file":blend.name,
        "metres_per_unit":1,"display_length":"MILLIMETERS","editable_print_meshes":4,
        "scenes":[assembly.name,layout.name],"source_geometry":source_reports,
        "source_stl_modified":False,"hardware_tested":False,"actually_printed":False,
        "rendered":False}
if args.render:
    for scene,frame,name in ((assembly,1,"assembly-render.png"),
                             (assembly,60,"exploded-render.png"),
                             (layout,1,"parts-render.png")):
        bpy.context.window.scene=scene;scene.frame_set(frame)
        scene.render.filepath=str(HERE/name)
        bpy.ops.render.render(write_still=True,scene=scene.name)
    report["rendered"]=True
    report["render_files"]=["assembly-render.png","exploded-render.png","parts-render.png"]
bpy.context.window.scene=assembly
assembly.frame_set(1)
for s in bpy.data.scenes:s.unit_settings.length_unit="MILLIMETERS"
bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
(HERE/"build-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
print("BLENDER_BUILD_COMPLETE",blend)
