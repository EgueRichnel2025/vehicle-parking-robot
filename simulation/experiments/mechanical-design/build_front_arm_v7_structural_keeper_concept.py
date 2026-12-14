#!/usr/bin/env python3
"""Build an isolated rigid cassette keeper and floating-end service detail. Dimensions in mm."""
import bpy, json, math
from pathlib import Path
from mathutils import Vector

ROOT = Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
ASSEMBLY = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
OUT = ASSEMBLY / "elantra_se_2025_robot_compact_v2_front_arm_v7_structural_keeper_concept.blend"
REPORT = ROOT / "cad/reports/robot/front_arm_v7_structural_keeper_concept.json"
RENDER = ROOT / "assets/renders/front_arm_v7_structural_keeper_concept"
RENDER.mkdir(parents=True, exist_ok=True)
REPORT.parent.mkdir(parents=True, exist_ok=True)
ASSEMBLY.mkdir(parents=True, exist_ok=True)

# Representative I1 geometry from the unchanged V4/V2 studies.
HOST_W, HOST_H, HOST_T = 76.0, 88.0, 4.5
CHILD_W, CHILD_H, CHILD_T = 60.0, 72.0, 4.0
PAD_L, PAD_W, PAD_T = 50.0, 56.0, 2.0
BACKER_L, BACKER_W, BACKER_T = 62.0, 56.0, 1.0
NOMINAL_CLEARANCE = 0.50
CHEEK_T = 12.0
SHOULDER_D, THREAD_D, SLOT_L, SLOT_W = 6.5, 5.0, 7.2, 6.8
SHOULDER_LENGTH, THREAD_LENGTH = 10.0, 9.5
SHOULDER_HEAD_D, SHOULDER_HEAD_T = 10.0, 4.5
STRAP_THICKNESS = 9.8
STRAP_LENGTH_X, STRAP_HEIGHT_Z = 40.0, 16.0
WEB_THICKNESS_X, WEB_HEIGHT_Z = 12.0, 16.0
CONTACT_TOE_LENGTH_X, CONTACT_TOE_HEIGHT_Z = 6.5, 1.8
GUSSET_SPAN_Y = 26.0
FASTENER_PROPERTY_CLASS = "12.9"
SHOULDER_STANDARD = "ISO 7379, DS6.5 / M5 x 0.8 shoulder screw; shoulder length 10 mm"
FLOAT_OUTWARD_MAX = 0.25
THERMAL_GROWTH_PLUS40 = 0.156
THERMAL_MARGIN = FLOAT_OUTWARD_MAX - THERMAL_GROWTH_PLUS40
DESIGN_DRAG_I1 = 1228.831542077611

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "FrontArm_V7_StructuralKeeper_Concept_I1"
scene.unit_settings.system = "METRIC"
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.display.shading.show_cavity = True
scene.display.shading.cavity_type = "WORLD"
scene.display.shading.cavity_ridge_factor = 1.0
scene.display.shading.cavity_valley_factor = 0.8
scene.display.shading.background_type = "WORLD"
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = -1.0
scene.world = bpy.data.worlds.new("RigidKeeper_Study_World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.035, 0.05, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.22

def mm(value):
    return value / 1000.0

def collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

COL = {
    "host": collection("01_HOST_RHS_SECTION_CUTAWAY"),
    "cassette": collection("02_CASSETTE_BACKER_AND_LINER"),
    "child": collection("03_MOVING_STAGE_1_RHS"),
    "keeper": collection("04_REMOVABLE_RIGID_KEEPER"),
    "cheeks": collection("05_HOST_SIDE_CHEEKS_12MM"),
    "fasteners": collection("06_ISO7379_M5_SHOULDER_SCREWS"),
    "service": collection("07_SERVICE_ACCESS_DATUMS"),
    "presentation": collection("90_PRESENTATION"),
}

def material(name, color, metallic=0.55, roughness=0.32):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    if bs:
        bs.inputs["Base Color"].default_value = (*color, 1)
        bs.inputs["Metallic"].default_value = metallic
        bs.inputs["Roughness"].default_value = roughness
    return m

MAT = {
    "host": material("Host RHS | steel proxy", (0.12, 0.19, 0.27)),
    "child": material("Stage 1 RHS | steel proxy", (0.34, 0.43, 0.52)),
    "backer": material("Cassette backing | 1 mm concept", (0.54, 0.60, 0.66)),
    "pad": material("I1 liner | iglide G candidate NOT APPROVED", (0.08, 0.34, 0.24), 0.05, 0.42),
    "rail": material("Recessed capture rails | spring stainless concept", (0.68, 0.70, 0.73), 0.7, 0.25),
    "keeper": material("Rigid removable keeper | steel concept", (0.82, 0.36, 0.10), 0.55, 0.28),
    "cheek": material("Host-side cheeks | 12 mm external doubler concept", (0.67, 0.40, 0.15), 0.65, 0.3),
    "bolt": material("ISO7379 shoulder screws | M5 class 12.9 proxy", (0.72, 0.75, 0.79), 0.85, 0.22),
    "dark": material("Socket recess", (0.025, 0.03, 0.04), 0.25, 0.4),
    "ground": material("Presentation background", (0.045, 0.055, 0.07), 0, 0.8),
}

def add_box(name, center, size, mat, col, props=None, parent=None):
    c = [mm(v) for v in center]
    h = [mm(v) / 2 for v in size]
    signs = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
             (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    verts = [(c[0]+a*h[0], c[1]+b*h[1], c[2]+d*h[2]) for a,b,d in signs]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if props:
        for k,v in props.items():
            obj[k] = v
    if parent:
        world = obj.matrix_world.copy()
        obj.parent = parent
        obj.matrix_world = world
    return obj

def add_cylinder_y(name, center, radius, depth, mat, col, vertices=48, props=None):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=mm(radius), depth=mm(depth),
        location=tuple(mm(v) for v in center),
        rotation=(math.pi/2, 0, 0))
    obj = bpy.context.object
    obj.name = name
    # Move the operator-created object into the requested collection.
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    col.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    if props:
        for k,v in props.items():
            obj[k] = v
    return obj

def add_annulus_y(name, center, outer_d, inner_d, depth, mat, col, props=None):
    obj = add_cylinder_y(name, center, outer_d/2, depth, mat, col, vertices=64, props=props)
    cutter = add_cylinder_y(name + "_BORE_TOOL", center, inner_d/2, depth+0.4, None, COL["service"], vertices=64)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    mod = obj.modifiers.new("Precision_bore", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return obj


def add_rhs_x(name, length, width, height, wall, center_z, mat, col, props=None):
    outer = [(-width/2,-height/2),(width/2,-height/2),
             (width/2,height/2),(-width/2,height/2)]
    inner = [(-width/2+wall,-height/2+wall),(width/2-wall,-height/2+wall),
             (width/2-wall,height/2-wall),(-width/2+wall,height/2-wall)]
    verts = []
    for x, ring in [(-length/2,outer),(length/2,outer),
                    (-length/2,inner),(length/2,inner)]:
        for y,z in ring:
            verts.append((mm(x),mm(y),mm(center_z+z)))
    faces = []
    for i in range(4):
        j = (i+1)%4
        faces.extend([(i,j,4+j,4+i),(8+i,12+i,12+j,8+j),
                      (i,8+i,8+j,j),(4+j,12+j,12+i,4+i)])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if props:
        for k,v in props.items():
            obj[k] = v
    return obj

def apply_slot(strap, slot_center_x, slot_center_z, side_sign, strap_y):
    # Capsule slot: 7.20 mm overall X length x 6.80 mm Z width, through the 9.8 mm strap.
    cutters = []
    cutters.append(add_box(
        strap.name + "_CUT_SLOT_MIDDLE",
        (slot_center_x, strap_y, slot_center_z),
        (SLOT_L-SLOT_W, STRAP_THICKNESS+2.0, SLOT_W), None, COL["service"]))
    cutters.append(add_cylinder_y(
        strap.name + "_CUT_SLOT_END_A",
        (slot_center_x-(SLOT_L-SLOT_W)/2, strap_y, slot_center_z),
        SLOT_W/2, STRAP_THICKNESS+2.0, None, COL["service"]))
    cutters.append(add_cylinder_y(
        strap.name + "_CUT_SLOT_END_B",
        (slot_center_x+(SLOT_L-SLOT_W)/2, strap_y, slot_center_z),
        SLOT_W/2, STRAP_THICKNESS+2.0, None, COL["service"]))
    bpy.context.view_layer.objects.active = strap
    strap.select_set(True)
    for cutter in cutters:
        mod = strap.modifiers.new("Axial_float_slot_boolean", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    strap.select_set(False)
    strap["slot_type"] = "through_capsule_slot"
    strap["slot_length_X_mm"] = SLOT_L
    strap["slot_width_Z_mm"] = SLOT_W
    strap["available_cap_outward_travel_mm"] = FLOAT_OUTWARD_MAX
    return strap

# Host section cutaway: side walls and bottom remain; roof is omitted only to expose the internal guide.
# This is a display section, not a proposed production cut in the RHS.
host_len = 50.0
side_y = HOST_W/2 - HOST_T/2
inner_h = HOST_H - 2*HOST_T
add_box("Host_Left_SideWall_Cutaway", (0,-side_y,0),
        (host_len,HOST_T,inner_h), MAT["host"], COL["host"],
        {"component":"host_RHS_sidewall","wall_mm":HOST_T,"cutaway":True})
add_box("Host_Right_SideWall_Cutaway", (0,side_y,0),
        (host_len,HOST_T,inner_h), MAT["host"], COL["host"],
        {"component":"host_RHS_sidewall","wall_mm":HOST_T,"cutaway":True})
add_box("Host_BottomWall_Cutaway", (0,0,-HOST_H/2+HOST_T/2),
        (host_len,HOST_W-2*HOST_T,HOST_T), MAT["host"], COL["host"],
        {"component":"host_RHS_bottomwall","wall_mm":HOST_T,"cutaway":True})

# Moving child RHS: real hollow profile envelope, with 0.50 mm nominal vertical guide clearance.
child = add_rhs_x("Stage_1_RHS_60x72x4_CutawayDetail", 100.0, CHILD_W, CHILD_H,
                  CHILD_T, 0.0, MAT["child"], COL["child"],
                  {"role":"moving_stage_reference","stage":"Stage_1",
                   "material_status":"steel_grade_not_assigned"})
child["nominal_top_clearance_to_liner_mm"] = NOMINAL_CLEARANCE

# Representative I1 guide cassette: V4 pad, backing sheet and recessed edge capture rails.
backer = add_box("I1_Cassette_1mm_BackingSheet", (0,0,39.0),
                 (BACKER_L,BACKER_W,BACKER_T), MAT["backer"], COL["cassette"],
                 {"component":"1mm_backing_sheet","material":"stainless grade TBD",
                  "joint_to_host":"not modelled in cutaway; weld design remains open"})
pad = add_box("I1_Replaceable_Liner_Insert_50x56x2", (0,0,37.5),
              (PAD_L,PAD_W,PAD_T), MAT["pad"], COL["cassette"],
              {"component":"replaceable_wear_insert","interface":"I1",
               "material_candidate":"igus iglide G","material_status":"not_approved",
               "flat_pad_qualification":"not confirmed; catalogue data are bushing-based",
               "nominal_length_growth_at_plus40C_mm":THERMAL_GROWTH_PLUS40})
for sign,label in [(-1,"A"),(1,"B")]:
    add_box("I1_Recessed_EdgeRail_"+label,
            (0,sign*(PAD_W/2+0.15),37.5),
            (PAD_L,0.30,1.70), MAT["rail"], COL["cassette"],
            {"component":"recessed_edge_capture_rail","recess_below_running_face_mm":0.15})
add_box("I1_Fixed_Axial_Datum_Stop", (-25.15,0,37.5),
        (0.30,PAD_W,1.70), MAT["rail"], COL["cassette"],
        {"component":"fixed_axial_datum","role":"one_end_is_fixed",
         "contact_face_X_mm":-25.0})

# Thick external cheek/doubler concept. Its inner face is flush with the
# outside of the 4.5 mm RHS sidewall (Y=+/-38 mm); attachment/weld is not sized.
cheek_x, cheek_z = 18.0, 44.5
cheek_plate_center_x, cheek_plate_length_x = 14.0, 22.0
for sign,label in [(-1,"Left"),(1,"Right")]:
    add_box("HostSideCheek_12mm_"+label,
            (cheek_plate_center_x,sign*44.0,cheek_z),
            (cheek_plate_length_x,CHEEK_T,24.0), MAT["cheek"], COL["cheeks"],
            {"component":"external_host_side_doubler_cheek",
             "thickness_mm":CHEEK_T,
             "host_attachment":"conceptual perimeter weld; design and qualification open",
             "plate_X_extent_mm":[3.0,25.0],
             "M5_hole_right_edge_distance_mm":7.0,
             "thread":"M5x0.8 tapped blind; target engagement 9.5 mm; tap runout and bottom clearance to verify"})

# V7 stop is a compact L-section: a 6.5 mm contact toe reaches the liner end
# while a 12 x 16 mm deep web sits beyond the 62 mm cassette backer (X > 31 mm).
# The toe preserves the 0.20 mm top clearance; the deeper web is outside the backer.
cap_root = bpy.data.objects.new("V7_StructuralKeeper_Root", None)
COL["keeper"].objects.link(cap_root)
cap_root.empty_display_type = "PLAIN_AXES"
cap_root.empty_display_size = mm(18.0)
cap_root["role"] = "L-section positive keeper with deep cross-web, side gussets and shoulder-screw sliding mounts"
add_box("V7_Liner_Contact_Toe",
        (25.0+CONTACT_TOE_LENGTH_X/2,0,37.4),
        (CONTACT_TOE_LENGTH_X,88.0,CONTACT_TOE_HEIGHT_Z),
        MAT["keeper"],COL["keeper"],
        {"component":"short_axial_contact_toe",
         "liner_contact_face_X_mm":25.0,
         "contact_face_area_mm2":56.0*CONTACT_TOE_HEIGHT_Z,
         "toe_compression_load_path":"axial compression into deep web"}, parent=cap_root)
add_box("V7_Deep_Transverse_Stop_Web",
        (31.5+WEB_THICKNESS_X/2,0,36.5+WEB_HEIGHT_Z/2),
        (WEB_THICKNESS_X,88.0,WEB_HEIGHT_Z),
        MAT["keeper"],COL["keeper"],
        {"component":"deep_transverse_stop_web",
         "section_X_by_Z_mm":[WEB_THICKNESS_X,WEB_HEIGHT_Z],
         "backer_end_clearance_X_mm":0.5,
         "beam_span_for_screen_mm":68.0}, parent=cap_root)

for sign,label in [(-1,"Left"),(1,"Right")]:
    # Side gusset joins the deep web to the thick slotted strap; overlaps are
    # intentional bonded/one-piece concept geometry inside this keeper assembly.
    add_box("V7_Side_Gusset_"+label,
            (31.5+WEB_THICKNESS_X/2,sign*(44.0+GUSSET_SPAN_Y/2),44.5),
            (WEB_THICKNESS_X,GUSSET_SPAN_Y,WEB_HEIGHT_Z),
            MAT["keeper"],COL["keeper"],
            {"component":"side_gusset_block",
             "web_overlap_Y_mm":10.0,
             "strap_overlap_Y_mm":9.8}, parent=cap_root)
    strap_y = sign*(50.0+STRAP_THICKNESS/2)
    strap = add_box("V7_Slotted_SideStrap_"+label,
                    (24.0,strap_y,44.5),
                    (STRAP_LENGTH_X,STRAP_THICKNESS,STRAP_HEIGHT_Z),
                    MAT["keeper"],COL["keeper"],
                    {"component":"thick_slotted_side_strap",
                     "slot_axial_outward_travel_mm":FLOAT_OUTWARD_MAX},
                    parent=cap_root)
    apply_slot(strap, cheek_x, cheek_z, sign, strap_y)

# ISO 7379 shoulder-screw proxy: 6.5 mm smooth shoulder / M5 thread,
# 10 mm shoulder length, 9.5 mm thread length, 10 x 4.5 mm head.
# The shoulder spans the 9.8 mm strap and leaves 0.2 mm nominal axial float under the head;
# the M5 thread then engages the cheek without using the RHS wall as a thread.
for sign,label in [(-1,"Left"),(1,"Right")]:
    shoulder_center_y = sign*(50.0 + SHOULDER_LENGTH/2)
    add_cylinder_y("ISO7379_M5_DS6p5_Shoulder_"+label,
                   (cheek_x,shoulder_center_y,cheek_z),
                   SHOULDER_D/2, SHOULDER_LENGTH, MAT["bolt"], COL["fasteners"],
                   props={"standard":SHOULDER_STANDARD,
                          "property_class":FASTENER_PROPERTY_CLASS,
                          "shoulder_diameter_mm":SHOULDER_D,
                          "shoulder_length_mm":SHOULDER_LENGTH,
                          "cap_strap_clearance_nominal_mm":SHOULDER_LENGTH-STRAP_THICKNESS})
    thread_center_y = sign*(50.0 - THREAD_LENGTH/2)
    add_cylinder_y("ISO7379_M5_Thread_"+label,
                   (cheek_x,thread_center_y,cheek_z),
                   THREAD_D/2, THREAD_LENGTH, MAT["bolt"], COL["fasteners"],
                   props={"thread":"M5x0.8",
                          "property_class":FASTENER_PROPERTY_CLASS,
                          "nominal_thread_engagement_mm":THREAD_LENGTH,
                          "tap_runout_and_blind_hole_bottom_to_verify":True})
    head_center_y = sign*(60.0 + SHOULDER_HEAD_T/2)
    add_cylinder_y("ISO7379_M5_Head_"+label,
                   (cheek_x,head_center_y,cheek_z),
                   SHOULDER_HEAD_D/2, SHOULDER_HEAD_T,
                   MAT["bolt"],COL["fasteners"],
                   props={"component":"ISO7379_shoulder_screw_head",
                          "head_diameter_mm":SHOULDER_HEAD_D,
                          "head_height_mm":SHOULDER_HEAD_T,
                          "hex_socket_AF_mm":3.0,
                          "socket_depth_min_mm":2.4})
    # Socket recess is illustrative only; real hex broach geometry is not modelled.
    add_cylinder_y("ISO7379_M5_Socket_Detail_"+label,
                   (cheek_x,sign*64.52,cheek_z),1.72,0.08,
                   MAT["dark"],COL["fasteners"])

# Service envelopes are saved as wire-only, non-rendering helper geometry.
for sign,label in [(-1,"Left"),(1,"Right")]:
    access = add_cylinder_y("M5_HexKey_AccessEnvelope_"+label,
                            (cheek_x,sign*75.0,cheek_z), 5.0, 20.0,
                            None, COL["service"], vertices=32,
                            props={"role":"tool_access_envelope","diameter_mm":10.0,
                                   "approach_axis":"Y","collision_check_required":True,"drive_AF_mm":3.0})
    access.display_type = "WIRE"
    access.hide_render = True
    access.hide_viewport = False

extraction = add_box("Liner_Extraction_Corridor_After_CapAndStageRemoval",
                     (56.0,0,37.5),(60.0,PAD_W,2.0),None,COL["service"],
                     {"role":"maintenance_extraction_envelope","direction":"+X",
                      "requires_stage_withdrawn":True,"requires_cap_removed":True})
extraction.display_type = "WIRE"
extraction.hide_render = True
extraction.hide_viewport = False

# Animation: centre, +40 C thermal growth, and both mechanical float limits.
scene.frame_start = 1
scene.frame_end = 3
for frame,shift in [(1,0.0),(2,THERMAL_GROWTH_PLUS40),(3,FLOAT_OUTWARD_MAX)]:
    cap_root.location.x = mm(shift)
    cap_root.keyframe_insert(data_path="location", frame=frame, group="Axial_float")

# Presentation.
def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()

cam_data = bpy.data.cameras.new("RigidKeeper_Detail_Camera")
camera = bpy.data.objects.new("RigidKeeper_Detail_Camera", cam_data)
COL["presentation"].objects.link(camera)
camera.location = (0.115,-0.210,0.115)
aim(camera,(0.0,0.0,0.005))
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.175
scene.camera = camera
for name,loc,power,size in [
    ("Key",(-0.05,-0.10,0.15),16,0.12),
    ("Fill",(0.12,0.08,0.08),10,0.10),
    ("Rim",(-0.10,0.10,0.03),6,0.08)]:
    ld = bpy.data.lights.new(name,"AREA")
    lo = bpy.data.objects.new(name,ld)
    COL["presentation"].objects.link(lo)
    lo.location = loc
    ld.energy = power
    ld.shape = "DISK"
    ld.size = size
    aim(lo,(0,0,0))
scene.frame_set(1)
bpy.context.view_layer.update()

scene["study"] = "Independent I1 structural keeper concept with L-section contact toe, deep transverse web, side gussets and ISO7379 M5 shoulder screws"
scene["study_version"] = "V7 structural keeper concept; preliminary only"
scene["source_geometry"] = "V4 I1 Base 76x88x4.5 / Stage 1 60x72x4 / liner 50x56x2 / backer 62x56x1"
scene["cutaway_note"] = "Host roof omitted for visibility; this is not a production RHS cutout or fabrication detail."
scene["fastener_note"] = "Two ISO 7379 DS6.5/M5x0.8 class 12.9 shoulder-screw candidates (10 mm shoulder, 9.5 mm thread, 10 x 4.5 mm head). The 6.5 mm ground shoulder carries the slotted-strap bearing; the 9.8 mm strap leaves 0.2 mm nominal axial float under the head. Thread engagement is 9.5 mm in the 12 mm external cheek. Confirm the exact DS6.5 part (do not substitute a DS6.0/M5 variant), certificate, tap runout and supplier tightening limits. Locking and welds remain unqualified."
scene["floating_end_note"] = "6.8 x 7.2 mm capsule slots run around ISO 7379 DS6.5 smooth shoulders. Nominal radial clearance is 0.15 mm per side; nominal axial clearance is 0.20 mm from the 10.0 mm shoulder length versus the 9.8 mm cap strap. Geometric travel is +/-0.35 mm; operating travel remains 0 to +0.25 mm outward."
scene["thermal_basis"] = "V2 iglide G free differential growth 0.156 mm over 50 mm at +40 C; candidate only."
scene["qualification"] = "Packaging, sampled collision and maintenance-access concept only; not structurally qualified."

# Two useful views; no geometry from V4 is opened or modified.
bpy.data.objects["Host_Left_SideWall_Cutaway"].hide_render = True
bpy.data.objects["I1_Cassette_1mm_BackingSheet"].hide_render = True
scene.render.filepath = str(RENDER/"isometric_keeper_detail.png")
bpy.ops.render.render(write_still=True)
camera.location = (0.020,-0.220,0.070)
aim(camera,(0,0,0.015))
cam_data.ortho_scale = 0.155
scene.render.filepath = str(RENDER/"external_cheeks_and_fasteners.png")
bpy.ops.render.render(write_still=True)
bpy.data.objects["Host_Left_SideWall_Cutaway"].hide_render = False
bpy.data.objects["I1_Cassette_1mm_BackingSheet"].hide_render = False

bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
report = {
    "schema_version":"1.0",
    "study":"front_arm_v7_structural_keeper_concept",
    "status":"generated_concept_pending_independent_validation",
    "scene":str(OUT),
    "source_basis":{
        "interface":"I1","host_section_mm":[HOST_W,HOST_H,HOST_T],
        "child_section_mm":[CHILD_W,CHILD_H,CHILD_T],
        "liner_mm":[PAD_L,PAD_W,PAD_T],
        "backer_mm":[BACKER_L,BACKER_W,BACKER_T],
        "nominal_running_clearance_mm":NOMINAL_CLEARANCE,
        "load_case":"V2 unloaded-motion drag screen, mu=0.30, factor 2",
        "design_axial_load_N":DESIGN_DRAG_I1,
        "source_caveat":"V2 actuator reaction sensitivity was not recalibrated for V4 moving mass."
    },
    "keeper":{
        "type":"L_section_contact_toe_and_deep_transverse_web_with_two_gussets_and_shouldered_sliding_mounts",
        "contact_toe_X_length_mm":CONTACT_TOE_LENGTH_X,
        "contact_toe_Z_height_mm":CONTACT_TOE_HEIGHT_Z,
        "contact_toe_liner_bearing_area_mm2":56.0*CONTACT_TOE_HEIGHT_Z,
        "deep_web_X_thickness_mm":WEB_THICKNESS_X,
        "deep_web_Z_height_mm":WEB_HEIGHT_Z,
        "deep_web_clear_span_screen_mm":68.0,
        "cheek_thickness_mm":CHEEK_T,
        "cheek_count":2,
        "shoulder_fastener_standard":SHOULDER_STANDARD,
        "shoulder_fastener_property_class":FASTENER_PROPERTY_CLASS,
        "shoulder_diameter_mm":SHOULDER_D,
        "shoulder_length_mm":SHOULDER_LENGTH,
        "M5_thread_length_mm":THREAD_LENGTH,
        "cap_strap_thickness_mm":STRAP_THICKNESS,
        "slot_overall_length_mm":SLOT_L,
        "slot_width_mm":SLOT_W,
        "geometric_sleeve_travel_each_direction_mm":(SLOT_L-SHOULDER_D)/2,
        "declared_operating_outward_float_mm":FLOAT_OUTWARD_MAX,
        "slot_shoulder_radial_clearance_each_side_mm":(SLOT_W-SHOULDER_D)/2,
        "cap_axial_clearance_to_shoulder_head_mm":SHOULDER_LENGTH-STRAP_THICKNESS,
        "head_diameter_mm":SHOULDER_HEAD_D,
        "head_height_mm":SHOULDER_HEAD_T,
        "values_are_preliminary_comparators_not_design_approval":True
    },
    "thermal":{
        "temperature_rise_C":40.0,
        "differential_growth_over_50mm_mm":THERMAL_GROWTH_PLUS40,
        "available_outward_float_mm":FLOAT_OUTWARD_MAX,
        "remaining_geometric_margin_mm":THERMAL_MARGIN,
        "material_status":"iglide G candidate only; flat-pad performance not qualified"
    },
    "service":{
        "fastener_access":"side access along +/-Y with straight 10 mm diameter tool envelope",
        "liner_removal_direction":"+X after withdrawing Stage 1 and removing the rigid cap",
        "extraction_corridor_length_mm":60.0,
        "extraction_corridor_width_mm":PAD_W,
        "service_tool_access_envelopes":2,
        "requires_stage_withdrawn":True,
        "requires_cap_removed":True
    },
    "important_limits":[
        "Host roof is omitted in the cutaway scene for visibility; no roof cutout or production host modification is defined.",
        "Cheek-to-host weld geometry, size, code, distortion and fatigue are not designed.",
        "ISO7379 M5 shoulder-screw thread engagement, proof, prying, edge tear-out, fatigue and locking are not qualified.",
        "Specify the DS6.5/M5 shoulder pair explicitly; some supplier catalogs list a separate DS6.0/M5 product. Confirm the exact part number, shoulder diameter tolerance and class 12.9 certificate before procurement.",
        "Tightening torque cannot be taken from class 12.9 alone; the manufacturer's shoulder/head bearing limits and transition recesses govern the permitted torque.",
        "ISO7379 shoulder screws are represented using nominal DS6.5 / M5 geometry; supplier series, shoulder tolerance, class 12.9 certificate and exact 10 mm shoulder length must be confirmed.",
        "The 7.2 x 6.8 mm capsule slots and 6.5 mm shoulders provide nominal 0.15 mm radial clearance per side; slot-end bearing, wear and cap impact are not qualified.",
        "The cap/cheek CAD does not prove the V2 bolt/cheek calculations; those remain first-pass screens.",
        "Stage 1 must be withdrawn before extracting the flat liner insert; service corridor is a maintenance-state envelope.",
        "No structural FEA, WPS/PQR, prototype, vibration, contamination, wear or physical service-cycle test was performed.",
        "No vehicle lifting or loaded telescope movement is authorized."
    ],
    "outputs":{
        "builder":"simulation/experiments/mechanical-design/build_front_arm_v7_structural_keeper_concept.py",
        "scene":str(OUT),
        "report":str(REPORT),
        "renders":[str(RENDER/"isometric_keeper_detail.png"),str(RENDER/"external_cheeks_and_fasteners.png")]
    }
}
REPORT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("SCENE",OUT)
print("REPORT",REPORT)
print("RENDER_1",RENDER/"isometric_keeper_detail.png")
print("RENDER_2",RENDER/"external_cheeks_and_fasteners.png")
print("I1_GROWTH_MM",THERMAL_GROWTH_PLUS40,"FLOAT_MM",FLOAT_OUTWARD_MAX,"MARGIN_MM",THERMAL_MARGIN)
print("V7_SHOULDER_D_MM",SHOULDER_D,"FLOAT_MM",SHOULDER_LENGTH-STRAP_THICKNESS,
      "SLOT_RADIAL_MM",(SLOT_W-SHOULDER_D)/2)
