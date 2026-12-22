#!/usr/bin/env python3
"""Blender kinematic assembly of one TR24x5 wedge-lift cassette and its catch.

The animation is prescribed kinematics for design communication. It is not a
multibody/contact simulation, strength check, safety qualification or release.
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import bpy
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_capture_lift_cassette_v1"
RESULTS = ROOT / "simulation/results/tr24x5_capture_integration_sequence_v1"
SUMMARY = RESULTS / "tr24x5_capture_integration_sequence_v1.json"
OUT = ROOT / "cad/assemblies/vehicle-robot" / CASE
STATES = OUT / "states"
BLEND = OUT / f"{CASE}.blend"
VIDEO = OUT / f"{CASE}.mp4"
META = OUT / f"{CASE}.json"

DATA = json.loads(SUMMARY.read_text(encoding="utf-8"))
PHASES = DATA["phases"]
WEDGE_TRAVEL = DATA["wedge"]["horizontal_travel_mm"]
CAPTURE_DROP = DATA["safety_catch"]["illustrative_max_capture_drop_mm"]
ABSORBER_STROKE = DATA["safety_catch"]["absorber_stroke_mm"]

COL = {}

def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    COL[name] = col
    return col

def mat(name, color, metallic=0.0, roughness=0.4, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, alpha)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, alpha)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Alpha"].default_value = alpha
    return m

M = {
    "frame": mat("Study | fixed arm and frame", (0.13,0.20,0.27), 0.72,0.3),
    "frame2": mat("Study | moving carriage", (0.26,0.36,0.45), 0.68,0.28),
    "steel": mat("Study | ground steel", (0.62,0.68,0.73), 0.82,0.24),
    "wedge": mat("Study | 8 degree lift wedge", (0.85,0.31,0.10), 0.55,0.28),
    "nut": mat("Study | TR24x5 nut envelopes", (0.90,0.69,0.15), 0.6,0.25),
    "rack": mat("Study | fixed safety rack", (0.11,0.35,0.56), 0.72,0.26),
    "pawl": mat("Study | spring-applied pawl", (0.94,0.42,0.10), 0.65,0.24),
    "contact": mat("Study | pawl contact shoe", (0.10,0.57,0.38), 0.55,0.25),
    "absorber": mat("Study | hydraulic absorber envelope", (0.10,0.43,0.66), 0.55,0.3),
    "stop": mat("Study | positive end stops", (0.79,0.16,0.12), 0.55,0.28),
    "roller": mat("Study | tread rollers", (0.52,0.57,0.61), 0.75,0.24),
    "rubber": mat("Study | tyre", (0.055,0.065,0.075), 0.0,0.78),
    "rim": mat("Study | wheel rim", (0.45,0.49,0.53), 0.8,0.3),
    "guide": mat("Study | guide rods and bushings", (0.87,0.69,0.19), 0.62,0.24),
    "ghost": mat("Study | state annotation", (0.08,0.13,0.18), 0.05,0.6),
}

def parent_to(obj, parent):
    if parent:
        obj.parent = parent
        obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj

def add_empty(name, loc=(0,0,0), parent=None):
    obj = bpy.data.objects.new(name, None)
    collection("00_Roots").objects.link(obj)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 8
    obj.location = loc
    return parent_to(obj,parent)

def add_box(name, dims, loc, material, group, parent=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = obj.modifiers.new("Visual edge radius only", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    obj.data.materials.append(material)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COL[group].objects.link(obj)
    return parent_to(obj,parent)

def add_cylinder(name, radius, depth, loc, material, group, axis="Z", parent=None, vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    if axis == "Y":
        obj.rotation_euler[0] = math.pi/2
    elif axis == "X":
        obj.rotation_euler[1] = math.pi/2
    obj.data.materials.append(material)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COL[group].objects.link(obj)
    return parent_to(obj,parent)

def add_helix_y(name, radius, length, pitch, loc, material, group, parent=None):
    turns=length/pitch
    steps=max(240,int(turns*18))
    curve=bpy.data.curves.new(name+"_curve","CURVE")
    curve.dimensions="3D"
    curve.resolution_u=1
    curve.bevel_depth=0.65
    curve.bevel_resolution=2
    spline=curve.splines.new("POLY")
    spline.points.add(steps)
    for i in range(steps+1):
        t=i/steps
        angle=turns*2*math.pi*t
        spline.points[i].co=(radius*math.cos(angle),-length/2+length*t,radius*math.sin(angle),1)
    obj=bpy.data.objects.new(name,curve)
    COL[group].objects.link(obj)
    obj.location=loc
    obj.data.materials.append(material)
    return parent_to(obj,parent)

def add_torus(name, major, minor, loc, material, group, axis="Y", parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=48, minor_segments=12, location=loc)
    obj=bpy.context.object
    obj.name=name
    if axis=="Y":
        obj.rotation_euler[0]=math.pi/2
    obj.data.materials.append(material)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COL[group].objects.link(obj)
    return parent_to(obj,parent)

def add_prism_yz(name, width_x, profile_yz, loc, material, group, parent=None):
    x0=-width_x/2
    x1=width_x/2
    verts=[(x0,y,z) for y,z in profile_yz]+[(x1,y,z) for y,z in profile_yz]
    n=len(profile_yz)
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    mesh=bpy.data.meshes.new(name+"_mesh")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    COL[group].objects.link(obj)
    obj.location=loc
    obj.data.materials.append(material)
    return parent_to(obj,parent)

def add_extruded_xz(name, depth_y, profile_xz, loc, material, group, parent=None):
    y0=-depth_y/2
    y1=depth_y/2
    verts=[(x,y0,z) for x,z in profile_xz]+[(x,y1,z) for x,z in profile_xz]
    n=len(profile_xz)
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    mesh=bpy.data.meshes.new(name+"_mesh")
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    COL[group].objects.link(obj)
    obj.location=loc
    obj.data.materials.append(material)
    return parent_to(obj,parent)

def add_text(name, body, loc, size, camera, material=None):
    curve=bpy.data.curves.new(name+"_font","FONT")
    curve.body=body
    curve.size=size
    curve.extrude=0.0
    obj=bpy.data.objects.new(name,curve)
    COL["06_Annotations"].objects.link(obj)
    obj.location=loc
    obj.rotation_euler=camera.rotation_euler
    if material:
        obj.data.materials.append(material)
    return obj

def key_location(obj, frames):
    for frame, xyz in frames:
        obj.location=xyz
        obj.keyframe_insert(data_path="location", frame=frame)

def key_rotation(obj, frames):
    for frame, angle in frames:
        obj.rotation_euler[1]=angle
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)

def clean_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes,bpy.data.curves,bpy.data.cameras,bpy.data.lights):
        for block in list(datablocks):
            if block.users==0:
                datablocks.remove(block)
    for c in list(bpy.data.collections):
        if c.name!="Collection":
            bpy.data.collections.remove(c)
    COL.clear()

def setup_scene():
    scene=bpy.context.scene
    scene.render.engine="BLENDER_WORKBENCH"
    scene.render.threads_mode="FIXED"
    scene.render.threads=4
    scene.render.resolution_x=1280
    scene.render.resolution_y=720
    scene.render.resolution_percentage=80
    scene.render.image_settings.file_format="PNG"
    scene.display.shading.light="STUDIO"
    scene.display.shading.studio_light="paint.sl"
    scene.display.shading.color_type="MATERIAL"
    scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True
    scene.display.shading.cavity_type="BOTH"
    scene.display.shading.curvature_ridge_factor=1.2
    scene.display.shading.curvature_valley_factor=0.9
    scene.display.shading.show_specular_highlight=True
    scene.view_settings.view_transform="AgX"
    scene.world.color=(0.07,0.08,0.10)
    scene.render.image_settings.color_mode="RGBA"
    scene.render.film_transparent=False
    scene.frame_start=1
    scene.frame_end=120
    scene.render.fps=24
    return scene

def build_geometry():
    for name in ("00_Roots","01_Fixed_Structure","02_TR24x5_Drive","03_Lift_Carriage",
                 "04_Safety_Rack_Pawl","05_Absorber_EndStops","06_Annotations","07_Studio"):
        collection(name)

    fixed=add_empty("ROOT | fixed arm and rack datum")
    lift=add_empty("ROOT | vertical lift carriage")
    wedge=add_empty("ROOT | translating 8 degree wedge")
    catch=add_empty("ROOT | floating pawl carrier")
    # Main support arm, tip clevis and the fixed guide frame.
    add_box("Support arm | primary beam",(70,300,32),(0,-518,18),M["frame"],"01_Fixed_Structure",fixed,1.2)
    add_box("Support arm | telescopic beam",(62,468,27),(0,-234,22),M["frame2"],"01_Fixed_Structure",fixed,1.0)
    add_box("Arm tip | fixed clevis",(140,64,38),(0,-16,22),M["frame2"],"01_Fixed_Structure",fixed,1.2)
    add_box("Arm tip | upper guide bridge",(122,38,16),(25,0,48),M["frame"],"01_Fixed_Structure",fixed,1.0)

    # Fixed vertical guide rods and their anchor blocks.
    for side,x in (("inner",-10.0),("outer",60.0)):
        add_box(f"Guide anchor | {side}",(34,36,40),(x,0,32),M["frame"],"01_Fixed_Structure",fixed,1.0)
        add_cylinder(f"Vertical guide rod | {side}",7,112,(x,0,61),M["steel"],"01_Fixed_Structure","Z",fixed)
    # Separate rack spine mounted to the fixed end-frame, beside the outer guide.
    add_box("Safety rack | backing spine",(16,28,120),(108,-30,58),M["rack"],"04_Safety_Rack_Pawl",fixed,0.8)
    tooth_zs=list(range(16,105,8))
    for i,z in enumerate(tooth_zs):
        add_box(f"Safety rack | retention tooth {i+1:02d}",(10,24,5.5),(95,-30,float(z)),
                M["rack"],"04_Safety_Rack_Pawl",fixed,0.45)
    add_box("Safety rack | fixed anchor saddle",(38,42,110),(108,6,58),M["frame"],"01_Fixed_Structure",fixed,1.0)
    # Guide bushings are part of the lift carriage, not the fixed frame.
    for side,x in (("inner",-10.0),("outer",60.0)):
        add_box(f"Carriage guide bushing | {side}",(22,26,18),(x,0,18),M["guide"],"03_Lift_Carriage",lift,1.0)

    # Carriage rails, follower shoes and an end tie. The wedge high point meets
    # the underside of both follower shoes at the fully advanced position.
    for side,x in (("left",-40.0),("right",40.0)):
        add_box(f"Lift carriage rail | {side}",(12,220,12),(x,0,10),M["frame2"],"03_Lift_Carriage",lift,0.8)
        add_box(f"Wedge follower pad | {side}",(12,20,10),(x,-10,9),M["guide"],"03_Lift_Carriage",lift,0.55)
    add_box("Lift carriage | cross tie",(104,18,12),(0,105,10),M["frame2"],"03_Lift_Carriage",lift,0.8)

    # Tread rollers: dimensions and centers follow the existing wheel-lift study.
    wheel_radius=317.25
    roller_radius=15.0
    # The reference tyre centre is x=-220 mm and this cassette arm is at x=0.
    # Convert the radial contact coordinate from the tyre-centred frame into
    # the cassette frame; omitting the -220 mm offset separates roller and tyre.
    roller_x=220.0*(wheel_radius+roller_radius)/wheel_radius-220.0
    radial_contact_x=roller_x+220.0
    roller_z=wheel_radius-math.sqrt((wheel_radius+roller_radius)**2-radial_contact_x**2)
    add_cylinder("Reference tyre | 195 mm width",wheel_radius,195,(-220,0,wheel_radius),M["rubber"],"01_Fixed_Structure","Y",fixed,96)
    add_cylinder("Reference rim | visual only",160,197,(-220,0,wheel_radius),M["rim"],"01_Fixed_Structure","Y",fixed,72)
    for i,yy in enumerate((-65.0,0.0,65.0)):
        add_cylinder(f"Tread support roller {i+1}",roller_radius,65,(roller_x,yy,roller_z),
                     M["roller"],"03_Lift_Carriage","Y",lift,48)
        for sx in (-40.0,40.0):
            add_box(f"Roller support post {i+1} | {sx:+.0f}",(12,14,max(8.0,roller_z-roller_radius-16.0)),
                    (sx,yy, (10+6+roller_z-roller_radius)/2.0),M["frame2"],"03_Lift_Carriage",lift,0.6)
    # The moving roller bank sits on the carriage; it rises by exactly 40 mm.
    # A wheel/tread contact surface is shown as a reference only.

    # Fixed TR24x5 screw and drive supports. A longer threaded envelope is shown
    # so the two travelling nut blocks can traverse the 284.6 mm wedge stroke.
    screw_root=add_empty("ROOT | rotating TR24x5 screw",(0,0,12),fixed)
    add_cylinder("TR24x5 screw | smooth axis envelope",12,520,(0,0,0),M["steel"],
                 "02_TR24x5_Drive","Y",screw_root,64)
    add_helix_y("TR24x5 screw | 5 mm lead visual helix",12.3,520,5.0,(0,0,0),M["nut"],
                "02_TR24x5_Drive",screw_root)
    add_cylinder("TR24x5 screw | bearing block inner",22,42,(0,-240,12),M["frame2"],
                 "02_TR24x5_Drive","Y",fixed,48)
    add_cylinder("TR24x5 screw | bearing block outer",22,42,(0,240,12),M["frame2"],
                 "02_TR24x5_Drive","Y",fixed,48)
    add_box("TR24x5 drive | gearbox envelope",(84,70,58),(0,-290,22),M["frame"],"02_TR24x5_Drive",fixed,1.2)
    # Two nuts move with the wedge and are spaced 76 mm along the screw axis.
    for i,off in enumerate((-38.0,38.0)):
        add_box(f"TR24x5 travelling nut block {i+1}",(42,34,24),(0,142.307394447684+off,18),
                M["nut"],"02_TR24x5_Drive",wedge,1.0)
    # The ramp is oriented so a fixed follower at y=0 sees z=4..44 mm as the
    # wedge translates from -284.6 to 0 mm; this gives the prescribed 8 degree rise.
    add_prism_yz("8 degree wedge | full-stroke prism",100.0,
                 [(0.0,4.0),(0.0,44.0),(WEDGE_TRAVEL,4.0)],
                 (0,0,0),M["wedge"],"02_TR24x5_Drive",wedge)

    # Floating pawl carrier and spring-applied pivoted pawl.
    add_box("Floating catch carrier | slider plate",(32,20,104),(68,-30,62),M["frame2"],
            "04_Safety_Rack_Pawl",catch,1.0)
    add_box("Catch carrier | pawl pivot boss",(42,32,28),(68,-30,72),M["frame"],
            "04_Safety_Rack_Pawl",catch,1.0)
    add_cylinder("Pawl pivot pin | generic",8,30,(68,-30,72),M["steel"],
                 "04_Safety_Rack_Pawl","Y",catch,48)
    pivot=add_empty("Pawl pivot | animated", (68,-30,72), catch)
    profile=[(0,-4),(17,-4),(24,-8),(24,-14),(18,-18),(7,-18),(-2,-10)]
    pawl=add_extruded_xz("Pawl lever | study profile",10,profile,(0,0,0),M["pawl"],
                          "04_Safety_Rack_Pawl",pivot)
    add_box("Pawl | replaceable contact shoe",(9,22,7),(23,-0,-16),M["contact"],
            "04_Safety_Rack_Pawl",pivot,0.6)
    add_torus("Pawl | schematic torsion spring",8,1.5,(68,-30,72),M["nut"],
              "04_Safety_Rack_Pawl","Y",catch)
    # The pawl and rack geometry are placeholders for engagement sequence,
    # not a validated conjugate tooth profile or contact pair.

    # Hydraulic absorber: body follows the latched carrier, rod follows the
    # lift carriage. Relative travel during the final phase is 20 mm.
    add_cylinder("Hydraulic absorber | body envelope",14,70,(35,-55,35),M["absorber"],
                 "05_Absorber_EndStops","Z",catch,48)
    add_cylinder("Hydraulic absorber | piston rod envelope",6,55,(35,-55,78),M["steel"],
                 "05_Absorber_EndStops","Z",lift,48)
    add_box("Hydraulic absorber | rod clevis",(28,25,12),(35,-55,108),M["frame2"],
            "05_Absorber_EndStops",lift,0.8)
    add_box("Hydraulic absorber | fixed mounting foot",(38,32,12),(35,-55,0),M["frame"],
            "05_Absorber_EndStops",catch,0.8)

    # Positive shoulders have a 20 mm initial separation. They meet only after
    # the absorber stroke bottoms; the damper itself is not the static lock.
    add_box("Positive stop | carrier shoulder",(28,30,12),(80,-55,40),M["stop"],
            "05_Absorber_EndStops",catch,0.7)
    add_box("Positive stop | carriage shoulder",(28,30,12),(80,-55,72),M["stop"],
            "05_Absorber_EndStops",lift,0.7)

    # Existing full-up cross-pin is shown parked as a manual service lock, not
    # as the continuous fall-arrest element in this sequence.
    add_box("Service lock | parked holder",(42,18,18),(-82,-20,60),M["frame"],
            "01_Fixed_Structure",fixed,0.8)
    add_cylinder("Service lock pin | parked, not engaged",6,52,(-82,-20,60),M["nut"],
                 "01_Fixed_Structure","X",fixed,36)

    # Visual 40 mm scale/reference and studio floor.
    add_box("Studio floor",(1500,1200,4),(-180,-200,-9),M["ghost"],"07_Studio",None,0)

    return fixed,lift,wedge,catch,roller_x,roller_z

def setup_camera(scene):
    bpy.ops.object.camera_add(location=(905,-990,790))
    cam=bpy.context.object
    cam.name="Cassette integration | isometric camera"
    target=Vector((-100,-60,200))
    direction=target-cam.location
    cam.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"
    cam.data.ortho_scale=1250
    cam.data.lens=55
    # The cassette extends beyond Blender's default 1,000 mm far clip.
    # Keep the complete mechanism in view; the HUD stays camera-facing.
    cam.data.clip_start=1.0
    cam.data.clip_end=12000.0
    scene.camera=cam
    for c in list(cam.users_collection):
        c.objects.unlink(cam)
    COL["07_Studio"].objects.link(cam)

    # Large soft area lights for the Blender Workbench render.
    for name,loc,power,size in (
        ("Key softbox",(250,-450,1000),1800,650),
        ("Fill softbox",(-650,-100,620),1100,500),
        ("Rim softbox",(250,500,850),1500,500),
    ):
        bpy.ops.object.light_add(type="AREA",location=loc)
        light=bpy.context.object
        light.name=name
        light.data.energy=power
        light.data.shape="DISK"
        light.data.size=size
        for c in list(light.users_collection):
            c.objects.unlink(light)
        COL["07_Studio"].objects.link(light)
    return cam

def make_hud(cam):
    rot=cam.rotation_euler.to_matrix()
    direction=rot @ Vector((0,0,-1))
    right=rot @ Vector((1,0,0))
    up=rot @ Vector((0,1,0))
    origin=cam.location+direction*800
    # One camera-facing phase label avoids overlapping per-stage overlays.
    phase=add_text(
        "Phase label",
        "TR24x5 WEDGE LIFT  |  KINEMATIC STUDY",
        origin+right*(-585)+up*275,16,cam,M["ghost"])
    add_text(
        "Caveat",
        "NOT A CONTACT SOLVER  |  NOT A STRENGTH OR SAFETY VALIDATION",
        origin+right*(-585)+up*(-300),11,cam,M["ghost"])
    return phase

def animate(fixed,lift,wedge,catch,pawl_pivot):
    phases=DATA["phases"]
    frames=[p["frame"] for p in phases]
    lift_values=[p["carriage_lift_mm"] for p in phases]
    catch_values=[p["catch_carrier_lift_mm"] for p in phases]
    wedge_advance=[p["wedge_advance_mm"] for p in phases]
    # Carriage roots use the existing 10 mm baseline as the local datum.
    key_location(lift,[(frames[i],(0,0,lift_values[i])) for i in range(len(frames))])
    key_location(catch,[(frames[i],(0,0,catch_values[i])) for i in range(len(frames))])
    key_location(wedge,[(frames[i],(0,wedge_advance[i]-WEDGE_TRAVEL,0)) for i in range(len(frames))])
    # The pawl is lightly lifted over the rack during powered travel, then
    # spring-returns to the illustrative retention position on power loss.
    key_rotation(pawl_pivot,[(1,0.0),(36,math.radians(3.0)),
                             (48,math.radians(3.0)),(60,0.0),(120,0.0)])
    screw=bpy.data.objects["ROOT | rotating TR24x5 screw"]
    turns=DATA["wedge"]["ideal_screw_turns_for_full_travel"]
    key_rotation(screw,[(1,0.0),(36,2*math.pi*turns),(48,2*math.pi*turns),
                         (60,2*math.pi*turns),(120,2*math.pi*turns)])
    scene=bpy.context.scene
    scene.frame_set(1)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    STATES.mkdir(parents=True,exist_ok=True)
    scene=setup_scene()
    fixed,lift,wedge,catch,roller_x,roller_z=build_geometry()
    cam=setup_camera(scene)
    phase_label=make_hud(cam)

    # Identify the pawl pivot by its name; all its children follow its rotation.
    pawl_pivot=bpy.data.objects["Pawl pivot | animated"]
    animate(fixed,lift,wedge,catch,pawl_pivot)

    # Keep a sensible viewport state when the .blend is opened.
    scene.frame_set(36)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.region_3d.view_perspective="CAMERA"

    # Save editable scene before rendering.
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))

    # Export animated GLB for portable inspection where supported.
    glb=OUT/f"{CASE}.glb"
    bpy.ops.object.select_all(action="SELECT")
    try:
        bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",
                                  export_animations=True,export_frame_range=True)
        glb_status="exported"
    except Exception as exc:
        glb_status=f"not_exported: {type(exc).__name__}: {exc}"

    # Render a numbered PNG sequence, then encode it with the system FFmpeg.
    scene.render.resolution_percentage=70
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    scene.render.image_settings.color_depth="8"
    scene.render.resolution_x=1280
    scene.render.resolution_y=720
    scene.render.filepath=str(STATES/"frame_")
    scene.frame_start=1
    scene.frame_end=120
    bpy.ops.render.render(animation=True)
    subprocess.run([
        "/usr/bin/ffmpeg","-y","-framerate","24","-i",str(STATES/"frame_%04d.png"),
        "-c:v","libx264","-pix_fmt","yuv420p","-crf","23",str(VIDEO)
    ],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    # The MP4 now preserves the full motion; retain only the five named states.
    for frame_path in STATES.glob("frame_*.png"):
        frame_path.unlink()

    # Render the five defined phase stills.
    scene.render.image_settings.file_format="PNG"
    phase_labels={
        "retracted":"01 | RETRACTED — BASE POSITION",
        "full_lift":"02 | POWERED LIFT — 40 mm VERTICAL RISE",
        "pawl_capture":"03 | WEDGE SUPPORT RELEASE — PAWL CAPTURE",
        "absorber_bottomed":"04 | ABSORBER — 20 mm RELATIVE STROKE",
        "static_hold":"05 | STATIC HOLD — POSITIVE STOPS",
    }
    for phase in PHASES:
        scene.frame_set(phase["frame"])
        phase_label.data.body=phase_labels[phase["name"]]
        scene.render.filepath=str(STATES/f"{phase['name']}.png")
        bpy.ops.render.render(write_still=True)

    phase_label.data.body="TR24x5 WEDGE LIFT  |  KINEMATIC STUDY"
    scene.frame_set(120)
    meta={
        "study":CASE,
        "status":"KINEMATIC_ASSEMBLY_CONCEPT_NOT_A_MANUFACTURING_OR_STRENGTH_DESIGN",
        "source_mechanism":"cad/robot/builders/build_tire_lift_mechanism_v1.py",
        "coordinate_system":"X transverse across carriage; Y along wedge/screw travel; Z vertical; units mm",
        "existing_lift_inputs":{
            "wedge_angle_deg":DATA["wedge"]["angle_deg"],
            "vertical_lift_mm":DATA["wedge"]["vertical_lift_mm"],
            "wedge_horizontal_travel_mm":DATA["wedge"]["horizontal_travel_mm"],
            "screw_lead_mm":DATA["wedge"]["screw_lead_mm"],
            "screw_turns_ideal":DATA["wedge"]["ideal_screw_turns_for_full_travel"],
            "wheel_radius_mm":317.25,
            "tyre_width_mm":195.0,
            "roller_diameter_mm":30.0,
            "roller_count_in_bank":3,
        },
        "safety_catch_inputs":DATA["safety_catch"],
        "energy_case":DATA["visual_force_envelope_case"],
        "phases":PHASES,
        "objects":[o.name for o in scene.objects if o.type=="MESH"],
        "glb_status":glb_status,
        "outputs":{
            "blend":str(BLEND.relative_to(ROOT)),
            "video":str(VIDEO.relative_to(ROOT)),
            "glb":str(glb.relative_to(ROOT)) if glb.exists() else None,
            "states":str(STATES.relative_to(ROOT)),
        },
        "limitations":[
            "This is one support-arm lift cassette from the conceptual wheel-lift mechanism, not the full two-arm or two-robot vehicle system.",
            "The 40 mm wedge rise and 8 degree angle reproduce the existing conceptual study; the screw length and nut-travel package shown here are illustrative and need detailed layout validation.",
            "The 8 mm rack pitch and 0.25 mm clearance are proposed visual assumptions only. The tooth geometry is not a verified contact profile.",
            "The animation is prescribed kinematics. It does not solve contact forces, pawl impact, hydraulic pressure dynamics, rebound or structural deformation.",
            "The emergency sequence injects a loss-of-wedge-support / drive-retention fault; it is not the claim that motor power loss alone necessarily back-drives a self-locking screw.",
            "The 20 mm absorber body/rod is a packaging envelope based on the preceding quasi-steady energy screen; no commercial damper is selected.",
            "Positive-stop contact is animated at the end of the nominal 20 mm absorber stroke; stop stresses, pin/ear stresses, anchors and frame are not calculated.",
            "The parked cross-pin represents an upper-position service lock and is not used as the continuous fall-arrest element.",
            "No materials, grades, allowable stresses, safety factors, manufacturing processes, FEA, physical tests or safety qualifications are selected.",
            "No lifting of a real vehicle is authorized by this scene."
        ]
    }
    META.write_text(json.dumps(meta,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({"blend":str(BLEND),"video":str(VIDEO),"glb":str(glb) if glb.exists() else None,
                      "rendered_states":[p["name"] for p in PHASES],"mesh_count":len(meta["objects"]),
                      "glb_status":glb_status},indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
