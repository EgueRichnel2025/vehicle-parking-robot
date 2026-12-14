import bpy, json, math
from pathlib import Path
from mathutils import Vector

ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
DIR=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SOURCE=DIR/"elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v3.blend"
OUTPUT=DIR/"elantra_se_2025_robot_compact_v2_contact_shoe_kinematic_module_v1.blend"
REPORT=ROOT/"cad/reports/robot/contact_shoe_kinematic_module_v1.json"
DOC=ROOT/"docs/mechanical/contact-shoe-kinematic-module-v1.md"
RENDER=DIR/"renders/contact_shoe_kinematic_module_v1"
RENDER.mkdir(parents=True,exist_ok=True)

# Representative module: front-left axle, sx=+1. It uses the actual V3 shoe meshes.
RUBBER="Front_Left_sx+1_Stowed_Contact_Rubber"
BACKING="Front_Left_sx+1_Stowed_Contact_Backing"
SLIDE=0.060
ROTATION=math.pi/2
LIFT=0.009
F_SLIDE,F_ROTATE,F_EXTEND=21,41,61

bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene
src_r=bpy.data.objects.get(RUBBER)
src_b=bpy.data.objects.get(BACKING)
if not src_r or not src_b:
    raise RuntimeError("V3 reference shoe pair missing")
ref=sum((src_r.matrix_world @ v.co for v in src_r.data.vertices),Vector())/len(src_r.data.vertices)
shoe_meshes=[]
for src,label in ((src_r,"Rubber"),(src_b,"Backing")):
    verts=[tuple(src.matrix_world@v.co-ref) for v in src.data.vertices]
    faces=[list(p.vertices) for p in src.data.polygons]
    me=bpy.data.meshes.new(label+"_V3_Reference_Mesh")
    me.from_pydata(verts,[],faces); me.validate(); me.update()
    for m in src.data.materials:
        if m: me.materials.append(m)
    for i,p in enumerate(src.data.polygons):
        me.polygons[i].material_index=p.material_index
        me.polygons[i].use_smooth=p.use_smooth
    shoe_meshes.append((label,me))

# Isolate a local mechanical assembly, leaving all validated source scenes untouched.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
col=bpy.data.collections.new("Contact_Shoe_Kinematic_Module_V1")
scene.collection.children.link(col)

def material(name,color,metal=0.4,rough=0.38):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value=(*color,1)
        bs.inputs["Metallic"].default_value=metal
        bs.inputs["Roughness"].default_value=rough
    return m
FRAME=material("Module | structural steel",(0.17,0.25,0.33),0.72)
RAIL=material("Module | hardened guide steel",(0.58,0.64,0.69),0.82)
CARR=material("Module | carriage alloy",(0.25,0.42,0.55),0.62)
LOCK=material("Module | locking hardware",(0.95,0.48,0.07),0.55)
ROD=material("Module | telescopic rods",(0.75,0.78,0.81),0.68)

def add_mesh(name,verts,faces,mat,parent=None,loc=(0,0,0)):
    me=bpy.data.meshes.new(name+"_Mesh")
    me.from_pydata(verts,[],faces); me.validate(); me.update()
    ob=bpy.data.objects.new(name,me); col.objects.link(ob)
    if mat: me.materials.append(mat)
    if parent:
        ob.parent=parent
    ob.location=loc
    return ob

def box(name,loc,size,mat,parent=None):
    x,y,z=[v/2 for v in size]
    v=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
       (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return add_mesh(name,v,f,mat,parent,loc)

def cyl(name,loc,radius,depth,axis,mat,parent=None,n=32):
    a=Vector(axis).normalized()
    refv=Vector((0,0,1)) if abs(a.z)<0.9 else Vector((0,1,0))
    u=a.cross(refv).normalized(); v=a.cross(u).normalized()
    verts=[]
    for s in (-1,1):
        for i in range(n):
            t=2*math.pi*i/n
            p=a*(s*depth/2)+radius*(u*math.cos(t)+v*math.sin(t))
            verts.append(tuple(p))
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    return add_mesh(name,verts,faces,mat,parent,loc)

def empty(name,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new(name,None); col.objects.link(o)
    if parent: o.parent=parent
    o.location=loc; o.empty_display_type="PLAIN_AXES"; o.empty_display_size=0.012
    return o

# Fixed rail cassette: two parallel 8 mm guide rods and a 150 mm guide length.
box("Fixed_Mount_Bracket",(0,0,-0.035),(0.160,0.078,0.006),FRAME)
box("Slide_Stop_Left",(-0.071,0,-0.020),(0.008,0.070,0.018),FRAME)
box("Slide_Stop_Right",(0.071,0,-0.020),(0.008,0.070,0.018),FRAME)
for y,lab in [(-0.025,"A"),(0.025,"B")]:
    cyl("Linear_Guide_Rail_"+lab,(0,y,-0.020),0.004,0.150,(1,0,0),RAIL)

# Carriage travel is 60 mm along X.
slider=empty("Slide_Carriage")
box("Moving_Carriage_Plate",(0,0,-0.014),(0.102,0.068,0.004),CARR,slider)
for x,lr in [(-0.042,"L"),(0.042,"R")]:
    for y,ns in [(-0.025,"N"),(0.025,"P")]:
        box("Bearing_Block_"+lr+ns,(x,y,-0.020),(0.020,0.014,0.012),FRAME,slider)

# Quarter-turn clevis and 8 mm X-axis hinge.
for x,lr in [(-0.043,"L"),(0.043,"R")]:
    box("Hinge_Clevis_"+lr,(x,0,0.004),(0.010,0.026,0.022),FRAME,slider)
hinge=empty("Quarter_Turn_Hinge",slider,(0,0,0.004))
cyl("Hinge_Axle_8mm",(0,0,0),0.004,0.092,(1,0,0),RAIL,hinge)
box("Rotating_Pad_Carrier",(0,0,-0.016),(0.082,0.062,0.003),CARR,hinge)

# Two telescopic posts create 9 mm of support travel between carriage and shoe.
extension=empty("Nine_mm_Telescopic_Support",hinge,(0,0,-0.004))
for x,lr in [(-0.022,"L"),(0.022,"R")]:
    cyl("Support_Sleeve_"+lr,(x,0,-0.010),0.004,0.012,(0,0,1),FRAME,hinge)
    cyl("Support_Rod_"+lr,(x,0,-0.006),0.0025,0.012,(0,0,1),ROD,extension)
    cyl("Support_Rod_Collar_"+lr,(x,0,-0.001),0.0042,0.002,(0,0,1),LOCK,extension)

# Preserve the original conformal shoe meshes as rigid children of the extension stage.
for label,me in shoe_meshes:
    ob=bpy.data.objects.new("V3_Contact_"+label,me); col.objects.link(ob)
    ob.parent=extension; ob.location=(0,0,0)

# Three separate locking elements; the pins are illustrative and not sized for load.
slide_pin=cyl("Slide_Lock_Pin_6mm",(0.060,0.037,-0.020),0.003,0.018,(0,1,0),LOCK)
hinge_pin=cyl("Hinge_Detent_Pin_6mm",(0,0.038,-0.002),0.003,0.018,(0,1,0),LOCK,slider)
extension_pin=cyl("Extension_Lock_Pin_5mm",(0.034,0,-0.010),0.0025,0.016,(1,0,0),LOCK,hinge)
# Stop tabs represent the mating holes/shoulders.
box("Slide_Lock_Stop_Tab",(0.060,0.030,-0.020),(0.014,0.008,0.014),FRAME)
box("Hinge_Detent_Tab",(0,0.022,-0.012),(0.018,0.008,0.014),FRAME,hinge)
box("Extension_Stop_Tab",(0.024,0,-0.010),(0.008,0.014,0.012),FRAME,hinge)

# Keyframe sequence: slide -> lock, rotate -> lock, extend -> lock.
for f in (1,F_SLIDE-1): slider.location=(0,0,0); slider.keyframe_insert(data_path="location",frame=f)
slider.location=(SLIDE,0,0); slider.keyframe_insert(data_path="location",frame=F_SLIDE)
slider.keyframe_insert(data_path="location",frame=70)
for f in (1,F_SLIDE,F_ROTATE-1): hinge.rotation_euler=(0,0,0); hinge.keyframe_insert(data_path="rotation_euler",frame=f)
hinge.rotation_euler=(ROTATION,0,0); hinge.keyframe_insert(data_path="rotation_euler",frame=F_ROTATE)
hinge.keyframe_insert(data_path="rotation_euler",frame=70)
for f in (1,F_SLIDE,F_ROTATE): extension.location=(0,0,-0.004); extension.keyframe_insert(data_path="location",frame=f)
extension.location=(0,0,-0.004+LIFT); extension.keyframe_insert(data_path="location",frame=F_EXTEND)
extension.keyframe_insert(data_path="location",frame=70)
# Pins retract immediately before each stage and engage at that stage's endpoint.
for f in (1,F_SLIDE-1): slide_pin.location=(0.060,0.037,-0.020); slide_pin.keyframe_insert(data_path="location",frame=f)
slide_pin.location=(0.060,0.026,-0.020); slide_pin.keyframe_insert(data_path="location",frame=F_SLIDE); slide_pin.keyframe_insert(data_path="location",frame=70)
for f in (F_SLIDE,F_ROTATE-1): hinge_pin.location=(0,0.038,-0.002); hinge_pin.keyframe_insert(data_path="location",frame=f)
hinge_pin.location=(0,0.026,-0.002); hinge_pin.keyframe_insert(data_path="location",frame=F_ROTATE); hinge_pin.keyframe_insert(data_path="location",frame=70)
for f in (F_ROTATE,F_EXTEND-1): extension_pin.location=(0.034,0,0.006); extension_pin.keyframe_insert(data_path="location",frame=f)
extension_pin.location=(0.024,0,0.006); extension_pin.keyframe_insert(data_path="location",frame=F_EXTEND); extension_pin.keyframe_insert(data_path="location",frame=70)

scene.name="Contact shoe kinematic end-effector V1"
scene.frame_start=1; scene.frame_end=70; scene.render.fps=24
scene.render.engine="BLENDER_WORKBENCH"
scene.display.shading.light="STUDIO"
scene.display.shading.studio_light="paint.sl"
scene.display.shading.color_type="MATERIAL"
scene.display.shading.background_type="WORLD"
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
scene.display.shading.cavity_type="BOTH"
scene.display.shading.curvature_ridge_factor=1.4
scene.display.shading.curvature_valley_factor=1.0
scene.render.resolution_x=1500; scene.render.resolution_y=1050; scene.render.resolution_percentage=80
scene.render.image_settings.file_format="PNG"
scene.world.color=(0.06,0.07,0.09)
scene.view_settings.view_transform="Standard"
scene.view_settings.exposure=0.0
scene.view_settings.gamma=1.0
camd=bpy.data.cameras.new("Module_Camera_Data")
cam=bpy.data.objects.new("Module_Camera",camd); col.objects.link(cam)
cam.location=(0.205,-0.235,0.185)
target=Vector((0.025,-0.005,-0.010))
cam.rotation_euler=(target-Vector(cam.location)).to_track_quat("-Z","Y").to_euler()
camd.type="ORTHO"; camd.ortho_scale=0.255; scene.camera=cam
for loc,energy,size in [((0.15,-0.10,0.22),32,0.18),((-0.16,0.12,0.13),18,0.14)]:
    ld=bpy.data.lights.new("Module_Area_Light","AREA"); lo=bpy.data.objects.new(ld.name,ld); col.objects.link(lo)
    lo.location=loc; ld.energy=energy; ld.shape="DISK"; ld.size=size
    lo.rotation_euler=(Vector((0,0,-0.005))-Vector(loc)).to_track_quat("-Z","Y").to_euler()

# Render both endpoint states and save the animated scene.
scene.frame_set(1); scene.render.filepath=str(RENDER/"kinematic_module_stowed.png")
bpy.ops.render.render(write_still=True)
scene.frame_set(70); scene.render.filepath=str(RENDER/"kinematic_module_deployed.png")
bpy.ops.render.render(write_still=True)
scene.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

sequence=[
 {"frame":1,"state":"stowed","slide_mm":0,"rotation_deg":0,"support_extension_mm":0},
 {"frame":21,"state":"slide_out_locked","slide_mm":60,"rotation_deg":0,"support_extension_mm":0},
 {"frame":41,"state":"rotate_locked","slide_mm":60,"rotation_deg":90,"support_extension_mm":0},
 {"frame":61,"state":"support_extended_locked","slide_mm":60,"rotation_deg":90,"support_extension_mm":9}
]
report={
 "schema_version":"1.0","status":"kinematic_end_effector_concept_created",
 "source_scene":str(SOURCE),"output_scene":str(OUTPUT),
 "representative_pad":{"axle":"front","wheel_side":"left","longitudinal_side":"sx+1","rubber_mesh":RUBBER,"backing_mesh":BACKING},
 "mechanism":{"linear_slide_stroke_mm":60,"guide_rods":2,"guide_rod_diameter_mm":8,"guide_length_mm":150,
              "hinge_axis":"X","hinge_shaft_diameter_mm":8,"hinge_rotation_deg":90,"hinge_axis_offset_above_shoe_centroid_mm":4,
              "telescopic_support_guides":2,"support_rod_diameter_mm":5,"support_extension_mm":9,
              "locks":{"slide_pin_mm":6,"hinge_pin_mm":6,"extension_pin_mm":5}},
 "sequence":sequence,
 "scope":"One local front-left end-effector module. Existing robot lateral arm/telescope provides the remaining approx. 572 mm movement to the tyre after the module’s net 5 mm normal-direction offset; full robot motion path not integrated.",
 "validation":{"actual_V3_shoe_meshes_reused":True,"animation_keyframes_created":True,
               "exact_internal_collision_test":"not performed; guide/shaft/pin interfaces are conceptual",
               "full_robot_integration":"not performed","underbody_clearance":"not performed",
               "strength_load_fatigue_and_vehicle_lift_safety":"not validated"},
 "renders":[str(RENDER/"kinematic_module_stowed.png"),str(RENDER/"kinematic_module_deployed.png")]
}
REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
DOC.write_text("""# Contact-shoe kinematic end-effector — concept V1

## Objective
Convert the actual V3 stowed contact shoe into the V6 sidewall-contact orientation using a separate guided and lockable end-effector.

## Proposed architecture
- Two parallel 8 mm guide rods in a 150 mm cassette; carriage travel is 60 mm longitudinally.
- Clevis hinge with an 8 mm shaft rotating 90 degrees about X.
- Two guided telescopic support rods creating 9 mm additional stand-off/travel. The hinge axis is offset 4 mm above the shoe centroid; the telescopic stage starts 4 mm behind the pivot, preserving the stowed shoe centre while lifting the final contact patch by approximately 4 mm.
- Three distinct retention interfaces: 6 mm slide pin, 6 mm hinge detent and 5 mm extension pin.

## Motion sequence
| Frame | State | Slide | Rotation | Support extension |
|---:|---|---:|---:|---:|
| 1 | Stowed | 0 mm | 0° | 0 mm |
| 21 | Slide and lock | 60 mm | 0° | 0 mm |
| 41 | Rotate and lock | 60 mm | 90° | 0 mm |
| 61 | Extend and lock | 60 mm | 90° | 9 mm |

## Scope and limitations
This is one representative front-left module and reuses the actual V3 rubber/backing meshes. A 4 mm upward hinge offset is compensated in the stowed state by the support-stage datum, so the shoe centre is maintained in storage and rises about 4 mm after rotation. The existing robot arm provides the remaining approximately 572 mm lateral travel to the tyre after the module’s net 5 mm normal-direction offset. This module is not yet integrated into all eight positions. Exact mesh collision checking, bearing tolerances, pin-hole geometry, actuator design, full kinematic path, underbody clearance, strength, load, fatigue and vehicle-lifting safety have not been validated. The 9 mm extension is a support-stage stroke; it does not reshape the backing mesh itself from 3 mm to 12 mm.

## Files
- Scene: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoe_kinematic_module_v1.blend
- Builder: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/build_contact_shoe_kinematic_module_v1.py
- Report: cad/reports/robot/contact_shoe_kinematic_module_v1.json
- Renders: cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/renders/contact_shoe_kinematic_module_v1/
""",encoding="utf-8")
print(json.dumps({"scene":str(OUTPUT),"report":str(REPORT),"documentation":str(DOC),"renders":report["renders"],"sequence":sequence},indent=2))
