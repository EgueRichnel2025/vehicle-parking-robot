#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Detailed Blender packaging concept for TR24x5 shafts and bearing supports.

Bearing and bevel-gear geometries are generic visualization envelopes, not
supplier-selected parts or production tooth/fit geometry.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_shaft_bearing_detail_v1"
OUT = ROOT / "cad/assemblies/vehicle-robot" / CASE
OUT.mkdir(parents=True, exist_ok=True)
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
META = OUT / f"{CASE}.json"
RENDER = OUT / "renders"
RENDER.mkdir(exist_ok=True)

# Geometry envelope dimensions in mm. Bearing envelope 20x47x14 is generic.
X_SCREWS = (-440.0, 0.0)
SCREW_AXIS_Y = -290.0
GEAR_Z = 12.0
CROSS_SHAFT_SPAN = 496.0
CROSS_SHAFT_MIN_X = -468.0
CROSS_SHAFT_MAX_X = 28.0
SCREW_THREAD_ROOT_D = 18.5
SCREW_THREAD_MAJOR_D = 24.0
SCREW_LEAD = 5.0
BEARING_ID = 20.0
BEARING_OD = 47.0
BEARING_WIDTH = 14.0
HOUSING_OD = 68.0
HOUSING_WIDTH = 22.0

def mat(name, color, metallic=0.0, rough=0.4):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1.0)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(*color,1.0)
    bs.inputs["Metallic"].default_value=metallic
    bs.inputs["Roughness"].default_value=rough
    return m

M={
 "steel":mat("Steel | shaft and journals",(0.58,0.64,0.70),0.55,0.30),
 "thread":mat("Steel | TR24x5 visual thread",(0.90,0.92,0.94),0.35,0.24),
 "bearing":mat("Bearing | generic hardened rings",(0.78,0.82,0.86),0.55,0.25),
 "balls":mat("Bearing | rolling elements",(0.96,0.97,0.98),0.45,0.18),
 "housing":mat("Housing | machined concept",(0.28,0.42,0.52),0.35,0.34),
 "cap":mat("Housing | caps and retainers",(0.40,0.54,0.64),0.3,0.32),
 "gear":mat("Bevel gear | blank envelope only",(0.95,0.58,0.16),0.4,0.27),
 "spacer":mat("Spacers and locknuts",(0.95,0.72,0.34),0.35,0.3),
 "base":mat("Mounting plates",(0.22,0.27,0.32),0.25,0.4),
 "floor":mat("Studio floor",(0.18,0.20,0.23),0.0,0.8),
}

def link_obj(obj, name, material=None):
    obj.name=name
    if material: obj.data.materials.append(material)
    return obj

def cylinder(name, radius, depth, loc, axis, material, vertices=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                        location=loc)
    o=bpy.context.object
    o.rotation_mode="QUATERNION"
    o.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector(axis).normalized())
    link_obj(o,name,material)
    if hasattr(o.data,"polygons"):
        for p in o.data.polygons:p.use_smooth=True
    return o

def box(name, dims, loc, material, bevel=1.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object;o.name=name;o.dimensions=dims
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Machined edge radii","BEVEL");mod.width=bevel;mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return o

def tube(name, outer_r, inner_r, width, loc, axis, material, seg=64):
    # Hollow cylindrical ring with closed annular end faces.
    verts=[];faces=[]
    for ax in (-width/2,width/2):
        for r in (outer_r,inner_r):
            for i in range(seg):
                a=2*math.pi*i/seg
                if axis=="Y": p=(loc[0]+r*math.cos(a),loc[1]+ax,loc[2]+r*math.sin(a))
                else: p=(loc[0]+ax,loc[1]+r*math.cos(a),loc[2]+r*math.sin(a))
                verts.append(p)
    def idx(side,ring,i):return side*2*seg+ring*seg+(i%seg)
    for i in range(seg):
        j=(i+1)%seg
        faces += [
            (idx(0,0,i),idx(0,0,j),idx(1,0,j),idx(1,0,i)),
            (idx(0,1,j),idx(0,1,i),idx(1,1,i),idx(1,1,j)),
            (idx(0,0,j),idx(0,0,i),idx(0,1,i),idx(0,1,j)),
            (idx(1,0,i),idx(1,0,j),idx(1,1,j),idx(1,1,i)),
        ]
    mesh=bpy.data.meshes.new(name+" mesh");mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    for p in obj.data.polygons:p.use_smooth=True
    return obj

def uv_sphere(name, radius, loc, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=radius, location=loc)
    o=bpy.context.object;link_obj(o,name,material)
    for p in o.data.polygons:p.use_smooth=True
    return o

def bearing(name, axis, loc, housing=True, kind="radial", designation="6204",
            family="deep_groove_ball", contact_angle_deg=0.0, arrangement=None):
    """Catalogue-envelope visual for a selected SKF candidate.

    Bearing raceway and rolling-element internals remain simplified visuals;
    principal dimensions and product designation follow manufacturer data.
    """
    if housing:
        tube(name+" | split housing envelope",HOUSING_OD/2,BEARING_OD/2,HOUSING_WIDTH,loc,axis,M["housing"])
        if axis=="Y":
            box(name+" | mounting foot",(78,26,14),(loc[0],loc[1],loc[2]-37),M["base"],1.5)
            for dx in (-28,28):
                cylinder(name+" | foot bolt",3.0,6,(loc[0]+dx,loc[1],loc[2]-31),(0,0,1),M["spacer"],24)
        else:
            box(name+" | mounting foot",(26,78,14),(loc[0],loc[1],loc[2]-37),M["base"],1.5)
            for dy in (-28,28):
                cylinder(name+" | foot bolt",3.0,6,(loc[0],loc[1]+dy,loc[2]-31),(0,0,1),M["spacer"],24)
    if family == "cylindrical_roller":
        # NU204: inner-ring raceway F=26.5 mm, cylindrical rollers, outer flanges.
        tube(name+" | outer ring/race",BEARING_OD/2,20.0,BEARING_WIDTH,loc,axis,M["bearing"])
        tube(name+" | inner ring/race F26.5",13.25,BEARING_ID/2,BEARING_WIDTH,loc,axis,M["bearing"])
        for i in range(12):
            a=2*math.pi*i/12
            if axis=="Y":
                pos=(loc[0]+16.6*math.cos(a),loc[1],loc[2]+16.6*math.sin(a))
            else:
                pos=(loc[0],loc[1]+16.6*math.cos(a),loc[2]+16.6*math.sin(a))
            cylinder(name+" | cylindrical roller",3.35,11,pos,(0,1,0) if axis=="Y" else (1,0,0),M["balls"],24)
    else:
        tube(name+" | outer race",BEARING_OD/2,17.4,BEARING_WIDTH,loc,axis,M["bearing"])
        tube(name+" | inner race",15.4,BEARING_ID/2,BEARING_WIDTH,loc,axis,M["bearing"])
        ball_count=12 if family=="angular_contact_ball" else 8
        for i in range(ball_count):
            a=2*math.pi*i/ball_count
            if axis=="Y": pos=(loc[0]+16.4*math.cos(a),loc[1],loc[2]+16.4*math.sin(a))
            else: pos=(loc[0],loc[1]+16.4*math.cos(a),loc[2]+16.4*math.sin(a))
            uv_sphere(name+" | rolling element",3.0,pos,M["balls"])
    return {
        "name":name,"designation":designation,"manufacturer":"SKF",
        "family":family,"arrangement":arrangement,"contact_angle_deg":contact_angle_deg,
        "axis":axis,"location_mm":list(loc),"bore_mm":BEARING_ID,
        "outer_diameter_mm":BEARING_OD,"width_mm":BEARING_WIDTH,
        "geometry_status":"manufacturer principal dimensions; internal visual is schematic"
    }


def paired_bearing_housing(name, axis, loc, width=36.0):
    """Single shared cartridge envelope for an adjacent DB/O angular-contact pair."""
    tube(name+" | common cartridge housing",HOUSING_OD/2,BEARING_OD/2,width,loc,axis,M["housing"])
    if axis=="Y":
        box(name+" | common mounting foot",(78,width+8,14),(loc[0],loc[1],loc[2]-37),M["base"],1.5)
        for dx in (-28,28):
            cylinder(name+" | common foot bolt",3.0,6,(loc[0]+dx,loc[1],loc[2]-31),(0,0,1),M["spacer"],24)
    else:
        box(name+" | common mounting foot",(width+8,78,14),(loc[0],loc[1],loc[2]-37),M["base"],1.5)
        for dy in (-28,28):
            cylinder(name+" | common foot bolt",3.0,6,(loc[0],loc[1]+dy,loc[2]-31),(0,0,1),M["spacer"],24)


def bevel_blank(name, axis, loc, outward_sign, material=M["gear"]):
    # Conical blank only: no true bevel tooth form, addendum, dedendum or contact.
    length=10.0; big=25.0; small=15.0; seg=64
    verts=[];faces=[]
    for side in (0,1):
        s=(-1 if side==0 else 1)*length/2
        rad=big if (s*outward_sign)>0 else small
        for i in range(seg):
            a=2*math.pi*i/seg
            if axis=="Y": p=(loc[0]+rad*math.cos(a),loc[1]+s,loc[2]+rad*math.sin(a))
            else: p=(loc[0]+s,loc[1]+rad*math.cos(a),loc[2]+rad*math.sin(a))
            verts.append(p)
    for i in range(seg):
        j=(i+1)%seg
        faces.append((i,j,seg+j,seg+i))
    faces.append(tuple(range(seg-1,-1,-1)))
    faces.append(tuple(range(seg,2*seg)))
    mesh=bpy.data.meshes.new(name+" mesh");mesh.from_pydata(verts,[],faces);mesh.update()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(material)
    bevel=o.modifiers.new("Blank edge chamfers","BEVEL");bevel.width=0.6;bevel.segments=2
    o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

def helical_thread(name,x,y0,y1,z):
    turns=(y1-y0)/SCREW_LEAD
    points=max(500,int(turns*28))
    curve=bpy.data.curves.new(name,"CURVE");curve.dimensions="3D";curve.resolution_u=2
    curve.bevel_depth=0.72;curve.bevel_resolution=2
    spline=curve.splines.new("POLY");spline.points.add(points-1)
    for i,p in enumerate(spline.points):
        t=i/(points-1); y=y0+(y1-y0)*t; a=2*math.pi*(y-y0)/SCREW_LEAD
        p.co=(x+11.7*math.cos(a),y,z+11.7*math.sin(a),1.0)
    o=bpy.data.objects.new(name,curve);bpy.context.collection.objects.link(o);o.data.materials.append(M["thread"])
    return o

def make_screw_shaft(x, index):
    name=f"Screw {index} | TR24x5 stepped shaft"
    # Core shaft and enlarged end journals.
    cylinder(name+" | root core Ø18.5",9.25,620,(x,-39,GEAR_Z),(0,1,0),M["steel"])
    helical_thread(name+" | Ø24 major visual helix, 5mm lead",x,-235,225,GEAR_Z)
    # Two adjacent 7204 angular-contact bearings form a DB/O locating pair.
    # The far NU bearing floats axially internally; the stepped shoulders follow SKF abutment envelopes.
    for yy in (-326,-312,240):
        cylinder(name+f" | journal Ø20 seat at Y{yy:+.0f}",10,14,(x,yy,GEAR_Z),(0,1,0),M["steel"])
    tube(name+" | fixed-pair shaft shoulder Ø28",14.0,10.0,4.0,(x,-338,GEAR_Z),"Y",M["spacer"])
    tube(name+" | fixed-pair clamp spacer Ø25",12.5,10.0,3.0,(x,-334.5,GEAR_Z),"Y",M["spacer"])
    tube(name+" | drive-end locknut",14.0,10.0,7.0,(x,-345.5,GEAR_Z),"Y",M["spacer"])
    tube(name+" | drive-end tab washer",12.5,10.0,2.0,(x,-341,GEAR_Z),"Y",M["bearing"])
    tube(name+" | NU204 shaft abutment Ø28",14.0,10.0,4.0,(x,229,GEAR_Z),"Y",M["spacer"])
    tube(name+" | NU204 spacer sleeve OD25",12.5,10.0,2.0,(x,232,GEAR_Z),"Y",M["spacer"])
    tube(name+" | NU204 spacer sleeve OD25 outboard",12.5,10.0,2.0,(x,248,GEAR_Z),"Y",M["spacer"])
    tube(name+" | far-end retaining ring",12.5,10.0,3.0,(x,251,GEAR_Z),"Y",M["spacer"])
    # Screw bevel gear blank at the mesh station.
    bevel_blank(name+" | bevel gear blank m2.5 z20 schematic", "Y",(x,SCREW_AXIS_Y,GEAR_Z),-1)
    supports=[
        bearing(name+" | SKF 7204 BEGAP locating bearing A","Y",(x,-326,GEAR_Z),False,
                "fixed angular-contact pair","7204 BEGAP","angular_contact_ball",40.0,"DB/O pair"),
        bearing(name+" | SKF 7204 BEGAP locating bearing B","Y",(x,-312,GEAR_Z),False,
                "fixed angular-contact pair","7204 BEGAP","angular_contact_ball",40.0,"DB/O pair"),
        bearing(name+" | SKF NU 204 ECP floating bearing","Y",(x,240,GEAR_Z),True,
                "floating radial support","NU 204 ECP","cylindrical_roller",0.0,"axially floating internally"),
    ]
    paired_bearing_housing(name+" | 7204 BEGAP DB/O cartridge", "Y",(x,-319,GEAR_Z),36.0)
    return supports

def make_cross_shaft():
    # Actual audit envelope: 496 mm, i.e. 248 mm each side of axle datum.
    cylinder("Cross shaft | main bar Ø18 x 496",9.0,CROSS_SHAFT_SPAN,
             ((CROSS_SHAFT_MIN_X+CROSS_SHAFT_MAX_X)/2,SCREW_AXIS_Y,GEAR_Z),(1,0,0),M["steel"])
    # Ø20 journals at two floating radial stations and one central DB locating pair.
    bearing_x=(-420,-250,-236,-20)
    for xx in bearing_x:
        cylinder(f"Cross shaft | journal Ø20 at X{xx:+.0f}",10,14,(xx,SCREW_AXIS_Y,GEAR_Z),(1,0,0),M["steel"])
    # Three bevel gear blanks: two outputs to screws and a central motor input.
    bevel_blank("Cross shaft | left output bevel blank m2.5 z20","X",(-440,SCREW_AXIS_Y,GEAR_Z),-1)
    bevel_blank("Cross shaft | central input bevel blank m2.5 z20","X",(-220,SCREW_AXIS_Y,GEAR_Z),1)
    bevel_blank("Cross shaft | right output bevel blank m2.5 z20","X",(0,SCREW_AXIS_Y,GEAR_Z),1)
    supports=[
        bearing("Cross shaft | left SKF NU 204 ECP floating bearing","X",(-420,SCREW_AXIS_Y,GEAR_Z),True,
                "floating radial support","NU 204 ECP","cylindrical_roller",0.0,"axially floating internally"),
        bearing("Cross shaft | central SKF 7204 BEGAP locating bearing A","X",(-250,SCREW_AXIS_Y,GEAR_Z),False,
                "fixed angular-contact pair","7204 BEGAP","angular_contact_ball",40.0,"DB/O pair"),
        bearing("Cross shaft | central SKF 7204 BEGAP locating bearing B","X",(-236,SCREW_AXIS_Y,GEAR_Z),False,
                "fixed angular-contact pair","7204 BEGAP","angular_contact_ball",40.0,"DB/O pair"),
        bearing("Cross shaft | right SKF NU 204 ECP floating bearing","X",(-20,SCREW_AXIS_Y,GEAR_Z),True,
                "floating radial support","NU 204 ECP","cylindrical_roller",0.0,"axially floating internally"),
    ]
    paired_bearing_housing("Cross shaft | 7204 BEGAP DB/O cartridge","X",(-243,SCREW_AXIS_Y,GEAR_Z),36.0)
    # Positive shaft shoulders / spacer sleeves at the NU204 inner rings.
    for xx in (-430,-10):
        tube(f"Cross shaft | NU204 shaft shoulder Ø28 X{xx:+.0f}",14.0,10.0,4.0,(xx,SCREW_AXIS_Y,GEAR_Z),"X",M["spacer"])
    for xx in (-410,0):
        tube(f"Cross shaft | NU204 spacer sleeve OD25 X{xx:+.0f}",12.5,10.0,3.0,(xx,SCREW_AXIS_Y,GEAR_Z),"X",M["spacer"])
    for xx in (CROSS_SHAFT_MIN_X+8,CROSS_SHAFT_MAX_X-8):
        tube(f"Cross shaft | end retainer X{xx:+.0f}",12.5,9.0,3.0,(xx,SCREW_AXIS_Y,GEAR_Z),"X",M["spacer"])
    return supports

def make_motor_input():
    x=-220.0
    cylinder("Motor input shaft | Ø20 stepped stub",10,100,(x,-340,GEAR_Z),(0,1,0),M["steel"])
    cylinder("Motor input shaft | coupling journal Ø16",8,36,(x,-395,GEAR_Z),(0,1,0),M["steel"])
    bevel_blank("Motor input | mating bevel gear blank m2.5 z20","Y",(x,SCREW_AXIS_Y,GEAR_Z),-1)
    input_supports=[
        bearing("Motor input | SKF NU 204 ECP floating bearing","Y",(x,-312,GEAR_Z),True,
                "floating radial support","NU 204 ECP","cylindrical_roller",0.0,"axially floating internally"),
        bearing("Motor input | SKF 6204 locating bearing","Y",(x,-366,GEAR_Z),True,
                "locating deep-groove support","6204","deep_groove_ball",0.0,"locating"),
    ]
    tube("Motor input | 6204 axial shaft shoulder Ø26",13.0,10.0,4.0,(x,-375,GEAR_Z),"Y",M["spacer"])
    tube("Motor input | 6204 tab washer",12.5,10.0,2.0,(x,-380.5,GEAR_Z),"Y",M["bearing"])
    tube("Motor input | 6204 locknut",14.0,10.0,7.0,(x,-385,GEAR_Z),"Y",M["spacer"])
    tube("Motor input | coupling spacer",12.5,8,8,(x,-389,GEAR_Z),"Y",M["spacer"])
    box("Motor input | reducer envelope",(84,96,72),(x,-445,0),M["housing"],2)
    return input_supports

def make_foundation():
    # Generic interface tray connects the bearing feet; it is a packaging plate,
    # not a sized structural chassis member.
    box("Common bearing foundation | 20 mm concept plate",(680,650,20),(-220,-30,-46),M["base"],2.0)
    for xx in (-520,80):
        for yy in (-315,255):
            box(f"Foundation standoff | X{xx:+.0f} Y{yy:+.0f}",(42,42,16),(xx,yy,-64),M["housing"],1.5)


def make_labels():
    # Compact labels in the scene; text faces the main isometric camera.
    labels=[
      ("TR24x5 SCREW SHAFTS  |  STEPPED JOURNALS",(-220,110,85),0.0,0.0),
      ("SKF 7204 BEGAP x2  |  DB / O  |  FIXED",(-440,-290,60),0.0,0.0),
      ("SKF NU 204 ECP  |  FLOATING",(-440,240,60),0.0,0.0),
      ("496 mm CROSS-SHAFT  |  SKF 7204 DB + 2 x NU204",(-220,-290,88),0.0,0.0),
      ("INPUT: SKF 6204 LOCATING + NU204 FLOATING",(-220,-410,65),0.0,0.0),
    ]
    for text,loc,_,_ in labels:
        cu=bpy.data.curves.new("Annotation | "+text,"FONT");cu.body=text;cu.size=9;cu.extrude=0.12
        obj=bpy.data.objects.new("Annotation | "+text,cu);bpy.context.collection.objects.link(obj)
        obj.location=loc;obj.rotation_euler=(math.radians(90),0,0);obj.data.materials.append(M["thread"])

def setup_scene():
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.shading.light="STUDIO"
    scene.display.shading.studio_light="paint.sl"
    scene.display.shading.color_type="MATERIAL"
    scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True
    scene.display.shading.cavity_type="BOTH"
    scene.display.shading.cavity_ridge_factor=1.4
    scene.display.shading.cavity_valley_factor=1.0
    scene.display.shading.background_type="WORLD"
    scene.eevee.taa_render_samples=32
    scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGBA"
    scene.render.film_transparent=False
    scene.render.image_settings.color_depth="8"
    scene.world.color=(0.28,0.30,0.34)
    if scene.world and scene.world.use_nodes:
        bg=scene.world.node_tree.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value=(0.28,0.30,0.34,1.0)
            bg.inputs["Strength"].default_value=0.65
    scene.view_settings.view_transform="AgX"
    # Floor
    box("Studio floor",(1500,1200,8),(-220,-35,-68),M["floor"],0)
    # Lighting
    bpy.ops.object.light_add(type="AREA",location=(250,-400,700))
    key=bpy.context.object;key.name="Studio key light";key.data.energy=110000;key.data.shape="DISK";key.data.size=500
    key.rotation_euler=(Vector((-220,-80,0))-key.location).to_track_quat("-Z","Y").to_euler()
    bpy.ops.object.light_add(type="AREA",location=(-700,100,350))
    fill=bpy.context.object;fill.name="Studio fill light";fill.data.energy=75000;fill.data.size=450
    fill.rotation_euler=(Vector((-220,-120,0))-fill.location).to_track_quat("-Z","Y").to_euler()
    bpy.ops.object.light_add(type="AREA",location=(0,420,280))
    rim=bpy.context.object;rim.name="Studio rim light";rim.data.energy=50000;rim.data.size=380
    rim.rotation_euler=(Vector((-220,-80,0))-rim.location).to_track_quat("-Z","Y").to_euler()
    bpy.ops.object.camera_add(location=(360,-720,500))
    cam=bpy.context.object;cam.name="Main isometric camera"
    target=Vector((-220,-60,0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO";cam.data.ortho_scale=1050;scene.camera=cam
    return scene

def render_view(scene,name,loc,target,ortho):
    cam=scene.camera;cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=ortho
    scene.render.filepath=str(RENDER/f"{name}.png")
    bpy.ops.render.render(write_still=True)

def main():
    scene=setup_scene()
    bearing_meta=[]
    screw_bearing_meta=[]
    for i,x in enumerate(X_SCREWS,start=1):
        screw_bearing_meta.extend(make_screw_shaft(x,i))
    cross_bearing_meta=make_cross_shaft()
    input_bearing_meta=make_motor_input()
    make_foundation()
    make_labels()
    # Save the Blender scene with the full detailed assembly and visible hierarchy.
    scene.camera.data.ortho_scale=1050
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=str(GLB),export_format="GLB",
                              export_animations=False,export_apply=True)
    render_view(scene,"isometric",(360,-720,500),(-220,-60,0),1050)
    render_view(scene,"top",(-220,-40,900),(-220,-40,0),1050)
    render_view(scene,"drive_end_detail",(-180,-540,260),(-440,-290,12),360)
    render_view(scene,"central_input_detail",(80,-520,250),(-220,-290,12),360)
    metadata={
      "study":CASE,"status":"DETAILED_PACKAGING_CONCEPT_NOT_MANUFACTURING_RELEASE",
      "coordinate_system":{"x":"across wheel pair","y":"TR24x5 screw axis","z":"vertical"},
      "screw_shafts":{"count":2,"axis":"Y","axis_x_mm":list(X_SCREWS),
        "thread_major_diameter_mm_assumed":SCREW_THREAD_MAJOR_D,
        "thread_root_diameter_mm_assumed":SCREW_THREAD_ROOT_D,
        "lead_mm":SCREW_LEAD,"threaded_section_y_mm":[-235,225],
        "journal_diameter_mm_assumed":20,"bearing_support_centres_y_mm":[-326,-312,240],
        "arrangement":"two adjacent SKF 7204 BEGAP angular-contact bearings in DB/O arrangement on the drive end; one SKF NU 204 ECP radial floating bearing at the far end",
        "fixed_pair":{"designation":"SKF 7204 BEGAP","quantity_per_screw":2,"contact_angle_deg":40,"arrangement":"DB/O back-to-back","preload":"light preload as published for the variant; supplier to confirm orderable pair and mounting condition"},
        "floating_bearing":{"designation":"SKF NU 204 ECP","quantity_per_screw":1,"axial_displacement_capability":"both directions internally","permissible_axial_displacement_mm":1.0},
        "retention":"Ø28 mm shaft abutment, OD25 mm spacer sleeve, tab washer and locknut for the fixed pair; Ø28 mm NU shaft abutment, OD25 mm spacer sleeve and retaining ring at floating end; all fit details preliminary"},
      "cross_shaft":{"axis":"X","physical_span_mm":CROSS_SHAFT_SPAN,
        "audit_limits_x_mm":[CROSS_SHAFT_MIN_X,CROSS_SHAFT_MAX_X],
        "torque_path_branch_length_each_mm":220,
        "total_torque_path_mm":440,
        "physical_end_overhang_each_mm":28,
        "bearing_stations_x_mm":[-420,-250,-236,-20],
        "bearing_roles":{"left_output_station":"SKF NU 204 ECP floating radial support","central_input_station":"two adjacent SKF 7204 BEGAP bearings in DB/O locating pair","right_output_station":"SKF NU 204 ECP floating radial support"},
        "gear_stations_x_mm":[-440,-220,0],
        "length_interpretation":"The 496 mm audited physical shaft includes 28 mm extensions beyond each output mesh station. The earlier 440 mm torsion span is the sum of the two 220 mm loaded branches between gear mesh stations, not the full physical shaft length."},
      "bearing_envelope":{"bore_mm":BEARING_ID,"outer_diameter_mm":BEARING_OD,"width_mm":BEARING_WIDTH,
        "housing_outer_diameter_mm":HOUSING_OD,"housing_width_mm":HOUSING_WIDTH,
        "status":"exact common principal envelope of selected SKF candidate references; housing geometry remains conceptual"},
      "bearing_selection":{"manufacturer":"SKF","status":"PRELIMINARY_CATALOGUE_CANDIDATES_NOT_PURCHASE_OR_MANUFACTURING_RELEASE",
        "provisional_axial_load_per_screw_kN":1.403865061864931,
        "provisional_axial_load_source":"wheel_lift_mechanism_sizing_v1.json horizontal_force_per_wedge_N; not a measured load or complete bearing-equivalent load",
        "items":[
          {"designation":"7204 BEGAP","manufacturer":"SKF","quantity":6,"function":"six individual bearings forming three DB/O pairs","notes":"40 degree contact; two adjacent universal-matchable bearings per DB/O pair; light preload condition to confirm at procurement","bore_mm":20,"outer_diameter_mm":47,"width_mm":14,"contact_angle_deg":40,"basic_dynamic_load_rating_kN":14.3,"basic_static_load_rating_kN":8.15,"universal_matching":True,"published_matched_condition":"light preload","pair_arrangement":"DB/O back-to-back"},
          {"designation":"NU 204 ECP","manufacturer":"SKF","quantity":5,"function":"floating radial supports","notes":"allows internal axial displacement both directions; published maximum 1 mm","bore_mm":20,"outer_diameter_mm":47,"width_mm":14,"basic_dynamic_load_rating_kN":28.5,"basic_static_load_rating_kN":22.0,"axial_displacement_both_directions":True,"permissible_internal_axial_displacement_mm":1.0},
          {"designation":"6204","manufacturer":"SKF","quantity":1,"function":"motor-input locating deep-groove support","notes":"open deep-groove variant; seal and grease choice pending","bore_mm":20,"outer_diameter_mm":47,"width_mm":14,"basic_dynamic_load_rating_kN":13.5,"basic_static_load_rating_kN":6.55,"axial_load_both_directions":True}
        ],
        "positions":{"screw_shafts":"2 x (2 x 7204 BEGAP DB/O + 1 x NU 204 ECP)","cross_shaft":"2 x 7204 BEGAP DB/O central + 2 x NU 204 ECP at ends","motor_input":"1 x 6204 locating + 1 x NU 204 ECP floating"},
        "installation_envelopes_mm":{"7204_BEGAP":{"shaft_abutment_diameter_min":25.6,"housing_abutment_Da_max":41.4,"housing_abutment_Db_max":42.8,"fillet_ra_max":1.0,"fillet_rb_max":0.6},
          "NU_204_ECP":{"spacer_sleeve_diameter_min":24.0,"spacer_sleeve_diameter_max":25.4,"shaft_abutment_diameter_min":28.0,"housing_abutment_Da_max":41.7,"fillet_ra_max":1.0,"fillet_rb_max":0.6},
          "6204":{"shaft_abutment_diameter_min":25.6,"housing_abutment_Da_max":41.4,"fillet_ra_max":1.0}},
        "manufacturer_sources":{"7204 BEGAP":"https://www.skf.com/group/products/rolling-bearings/ball-bearings/angular-contact-ball-bearings/single-row-angular-contact-ball-bearings/productid-7204%20BEGAP?failover=true","NU 204 ECP":"https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-NU%20204%20ECP","6204":"https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204"}},
      "foundation":{"plate_dimensions_mm":[680,650,20],"plate_centre_mm":[-220,-30,-46],
        "standoffs":4,"status":"mounting-interface envelope only; not structurally sized"},
      "bevel_gears":{"module_mm_visual_reference":2.5,"teeth_visual_reference":20,
        "status":"smooth conical blanks only; no production tooth geometry, contact pattern or backlash"},
      "components":{"screw_bearings":len(screw_bearing_meta),"cross_shaft_bearings":len(cross_bearing_meta),
        "motor_input_bearings":len(input_bearing_meta),"total_bearings":len(screw_bearing_meta)+len(cross_bearing_meta)+len(input_bearing_meta),
        "shaft_count":4,"common_foundation_plate_count":1,"foundation_standoffs":4},
      "files":{"blend":str(BLEND.relative_to(ROOT)),"glb":str(GLB.relative_to(ROOT)),
        "renders":str(RENDER.relative_to(ROOT))},
      "known_geometry_conflicts":[
        "The 496 mm physical shaft length and 440 mm total torque path are reconciled: the two loaded branches are 220 mm each between the centre and output mesh stations, with 28 mm physical overhang at each end.",
        "The previous dual-support module GLB still shows the earlier 440 mm overall shaft and has not been overwritten; its geometry should be refreshed during full-module integration.",
        "The old 480 mm screw bearing support span is replaced by an adjacent 7204 BEGAP DB/O pair at Y=-326/-312 and one NU 204 ECP at Y=240; this packaging proposal requires a final shaft/housing fit and clearance audit."
      ],
      "limitations":[
        "SKF 7204 BEGAP, NU 204 ECP and 6204 are preliminary catalogue references with verified principal dimensions; purchasing variants, fits, lubricant, seals and supplier availability still require confirmation.",
        "The 7204 BEGAP opposing pairs require correct DB/O orientation, adjacent pair mounting, clean shoulders, matched preload condition and proper housing retention; assembly preload must be confirmed with SKF or its distributor.",
        "NU 204 ECP permits only up to 1 mm internal axial displacement; thermal growth and shaft alignment must be checked against the full operating temperature range.",
        "The screw axial load input is approximately 1.404 kN per screw from the provisional wedge sizing; gear-induced radial/axial loads, load spectrum and duty cycle are not yet assembled into equivalent bearing loads, so no L10 life or static safety factor is claimed.",
        "The two screw locating pairs and the cross-shaft bearing stations require a real housing/cap/bolt design and an axial constraint review.",
        "The 20 mm journal seats and revised 25–28 mm abutment/spacer envelopes follow preliminary SKF installation limits; final fits, shoulder runout, corner radii and manufacturable TR24x5 end machining remain to be specified.",
        "Smooth bevel blanks are not gear teeth. ISO 10300/AGMA, contact, root bending, lubrication, backlash, efficiency and alignment remain open.",
        "No fatigue, stress concentration, shaft critical speed, combined shaft FEA, bearing L10, thermal expansion or test is included.",
        "No vehicle lifting authorization, component procurement or fabrication release follows from this model."
      ]
    }
    bom_path=OUT / "bearing_bom.csv"
    with bom_path.open("w",newline="",encoding="utf-8") as f:
        fields=["designation","manufacturer","quantity","bore_mm","outer_diameter_mm","width_mm","function","notes"]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in metadata["bearing_selection"]["items"]:
            w.writerow({k:row.get(k,"") for k in fields})
    metadata["files"]["bearing_bom_csv"]=str(bom_path.relative_to(ROOT))
    META.write_text(json.dumps(metadata,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"blend":str(BLEND),"glb":str(GLB),"renders":[str(x) for x in sorted(RENDER.glob("*.png"))],
      "object_count":len(bpy.data.objects),"shaft_span_mm":CROSS_SHAFT_SPAN,
      "screw_supports_each":3,"cross_shaft_bearings":len(cross_bearing_meta),
      "motor_input_bearings":len(input_bearing_meta),"total_bearings":len(screw_bearing_meta)+len(cross_bearing_meta)+len(input_bearing_meta),
      "bearing_selection":"SKF 7204 BEGAP / NU 204 ECP / 6204","status":metadata["status"]},indent=2))

if __name__=="__main__":main()
