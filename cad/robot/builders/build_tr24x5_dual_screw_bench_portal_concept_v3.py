#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a non-structural Blender concept of the instrumented TR24x5 bench.

All frame members are visual envelopes only. No section, wall, weld, fastener,
anchor, material, strength, stiffness, proof-load or working-load design is
implied by this geometry.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_dual_screw_bench_portal_concept_v3"
OUT = ROOT / "cad/assemblies/test-benches" / CASE
RENDER = OUT / "renders"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
RENDER_MAIN = RENDER / f"{CASE}_isometric.png"
META = OUT / f"{CASE}.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDER.mkdir(parents=True, exist_ok=True)

STATUS = "CONCEPT_GEOMETRY_WITH_LOCAL_REDUCER_RELIEF_AND_WIDENED_BASE_STRUCTURAL_RECALCULATION_REQUIRED"
SUPPORT_CENTRES_MM = (-140.0, 140.0)
SCREW_SOURCE_X_MM = (-440.0, 0.0)
MODULE_SOURCE_SCREW_AXIS_Y_MM = -290.0
MODULE_SOURCE_GEAR_Z_MM = 12.0
MODULE_TO_PORTAL_TRANSLATION_MM = (-100.0, 220.0, 128.0)
ECCENTRICITY_RANGE_MM = (-120.0, 120.0)
FRAME_HEIGHT_MM = 1135.0
FRAME_WIDTH_MM = 1100.0
FRAME_DEPTH_MM = 680.0
# These are deliberately generic drawing envelopes, not steel section sizes.
FRAME_VISUAL_ENVELOPE_MM = {"upright": [60, 60], "crosshead": [80, 60], "base_member": [80, 50]}

# Canonical drawing envelopes shared by the scene builder and engineering registers.
# These remain visual proxies: they are not selected structural sections or joints.
BASE_FRAME_PROXY_MEMBERS = [
    {"member_id":"left_portal_upright_proxy", "builder_node":"FRAME_PROXY | left upright", "member_group":"upright", "centre_portal_xyz_mm":[-470.0,0.0,600.0], "envelope_dimensions_xyz_mm":[60.0,60.0,1080.0], "material_role":"frame", "bevel_mm":4.0, "properties":{"proxy_dimensions_mm":"60x60 envelope only; no section definition"}},
    {"member_id":"right_portal_upright_proxy", "builder_node":"FRAME_PROXY | right upright", "member_group":"upright", "centre_portal_xyz_mm":[470.0,0.0,600.0], "envelope_dimensions_xyz_mm":[60.0,60.0,1080.0], "material_role":"frame", "bevel_mm":4.0, "properties":{"proxy_dimensions_mm":"60x60 envelope only; no section definition"}},
    {"member_id":"upper_crosshead_proxy", "builder_node":"FRAME_PROXY | upper crosshead", "member_group":"upper_crosshead", "centre_portal_xyz_mm":[0.0,0.0,1100.0], "envelope_dimensions_xyz_mm":[1000.0,80.0,80.0], "material_role":"frame", "bevel_mm":4.0, "properties":{"proxy_dimensions_mm":"1000x80x80 bounding envelope only"}},
    {"member_id":"front_base_longitudinal_proxy", "builder_node":"BASE_PROXY | front longitudinal member", "member_group":"longitudinal_base", "centre_portal_xyz_mm":[0.0,-300.0,35.0], "envelope_dimensions_xyz_mm":[1000.0,80.0,50.0], "material_role":"base", "bevel_mm":3.0, "properties":{}},
    {"member_id":"rear_base_longitudinal_proxy", "builder_node":"BASE_PROXY | rear longitudinal member", "member_group":"longitudinal_base", "centre_portal_xyz_mm":[0.0,300.0,35.0], "envelope_dimensions_xyz_mm":[1000.0,80.0,50.0], "material_role":"base", "bevel_mm":3.0, "properties":{}},
    {"member_id":"left_base_transverse_proxy", "builder_node":"BASE_PROXY | transverse member x=-470", "member_group":"transverse_base", "centre_portal_xyz_mm":[-470.0,0.0,35.0], "envelope_dimensions_xyz_mm":[80.0,680.0,50.0], "material_role":"base", "bevel_mm":3.0, "properties":{}},
    {"member_id":"right_base_transverse_proxy", "builder_node":"BASE_PROXY | transverse member x=+470", "member_group":"transverse_base", "centre_portal_xyz_mm":[470.0,0.0,35.0], "envelope_dimensions_xyz_mm":[80.0,680.0,50.0], "material_role":"base", "bevel_mm":3.0, "properties":{}},
]
BASE_FOOT_ENVELOPE_PROXIES = [
    {"member_id":"left_base_foot_envelope_proxy", "builder_node":"BASE_PROXY | foot envelope x=-470", "centre_portal_xyz_mm":[-470.0,0.0,15.0], "envelope_dimensions_xyz_mm":[160.0,680.0,20.0], "material_role":"frame", "bevel_mm":2.0, "properties":{"anchor_interface":"schematic marker only; anchor design absent"}},
    {"member_id":"right_base_foot_envelope_proxy", "builder_node":"BASE_PROXY | foot envelope x=+470", "centre_portal_xyz_mm":[470.0,0.0,15.0], "envelope_dimensions_xyz_mm":[160.0,680.0,20.0], "material_role":"frame", "bevel_mm":2.0, "properties":{"anchor_interface":"schematic marker only; anchor design absent"}},
]
BASE_ANCHOR_MARKER_REFERENCES = [
    {"marker_id":"base_anchor_marker_x_-470_y_-275", "builder_node":"ANCHOR MARKER | x=-470 y=-275", "centre_portal_xyz_mm":[-470.0,-275.0,27.0], "radius_mm":10.0, "depth_mm":5.0, "meaning":"visual interface marker only; no bolt or anchor specification"},
    {"marker_id":"base_anchor_marker_x_-470_y_+275", "builder_node":"ANCHOR MARKER | x=-470 y=+275", "centre_portal_xyz_mm":[-470.0,275.0,27.0], "radius_mm":10.0, "depth_mm":5.0, "meaning":"visual interface marker only; no bolt or anchor specification"},
    {"marker_id":"base_anchor_marker_x_+470_y_-275", "builder_node":"ANCHOR MARKER | x=+470 y=-275", "centre_portal_xyz_mm":[470.0,-275.0,27.0], "radius_mm":10.0, "depth_mm":5.0, "meaning":"visual interface marker only; no bolt or anchor specification"},
    {"marker_id":"base_anchor_marker_x_+470_y_+275", "builder_node":"ANCHOR MARKER | x=+470 y=+275", "centre_portal_xyz_mm":[470.0,275.0,27.0], "radius_mm":10.0, "depth_mm":5.0, "meaning":"visual interface marker only; no bolt or anchor specification"},
]
STUDIO_FLOOR_REFERENCE = {"builder_node":"STUDIO FLOOR", "centre_portal_xyz_mm":[0.0,0.0,-16.0], "envelope_dimensions_xyz_mm":[5000.0,5000.0,20.0]}

def material(name: str, color, metallic=0.25, roughness=0.34):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat

MAT_FRAME = material("Concept frame | neutral graphite", (0.18, 0.23, 0.29), 0.55)
MAT_BASE = material("Concept base | dark steel proxy", (0.10, 0.14, 0.19), 0.45)
MAT_METAL = material("Machined envelopes | satin metal", (0.58, 0.65, 0.71), 0.72)
MAT_ACT = material("Actuator | amber", (0.92, 0.39, 0.10), 0.35)
MAT_SENSOR = material("Load sensors | cyan", (0.05, 0.64, 0.75), 0.3)
MAT_TORQUE = material("Torque transducers | orange", (0.95, 0.55, 0.10), 0.35)
MAT_ENCODER = material("Encoders | blue", (0.15, 0.35, 0.85), 0.3)
MAT_GUIDE = material("Linear guides | steel", (0.34, 0.43, 0.52), 0.65)
MAT_GHOST = material("Travel envelope | translucent", (0.12, 0.55, 0.72), 0.1)
MAT_DARK = material("Reference body | dark", (0.07, 0.09, 0.12), 0.4)
MAT_RED = material("Emergency stop marker | red", (0.85, 0.04, 0.035), 0.12)
MAT_FLOOR = material("Studio floor", (0.80, 0.84, 0.88), 0.05, 0.72)

def cube(name, location, dimensions, mat, bevel=2.0, props=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat:
        obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Visual edge softening (not a fabrication detail)", "BEVEL")
        mod.width = min(bevel, min(dimensions) * 0.18)
        mod.segments = 3
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    obj["geometry_status"] = STATUS
    if props:
        for key, value in props.items():
            obj[key] = value
    return obj

def cylinder(name, location, radius, depth, mat, axis="Z", vertices=48, props=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=location)
    obj = bpy.context.object
    obj.name = name
    if axis == "X":
        obj.rotation_euler[1] = math.pi / 2
    elif axis == "Y":
        obj.rotation_euler[0] = math.pi / 2
    if mat:
        obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj["geometry_status"] = STATUS
    if props:
        for key, value in props.items():
            obj[key] = value
    return obj

def rod_between(name, a, b, radius, mat):
    start, end = Vector(a), Vector(b)
    delta = end - start
    obj = cylinder(name, (start + end) / 2, radius, delta.length, mat)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(delta.normalized())
    return obj

def add_text(body, location, size=18, mat=None, rotation=None):
    curve = bpy.data.curves.new("Label | " + body, "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.15
    obj = bpy.data.objects.new("LABEL | " + body, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if rotation is not None:
        obj.rotation_euler = rotation
    if mat:
        obj.data.materials.append(mat)
    obj["annotation_only"] = True
    return obj

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        pass

def build_frame():
    # Generic solid envelopes to communicate the portal layout only.
    materials = {"frame": MAT_FRAME, "base": MAT_BASE}
    for member in BASE_FRAME_PROXY_MEMBERS:
        cube(member["builder_node"], member["centre_portal_xyz_mm"], member["envelope_dimensions_xyz_mm"],
             materials[member["material_role"]], member["bevel_mm"], member["properties"])
    for foot in BASE_FOOT_ENVELOPE_PROXIES:
        cube(foot["builder_node"], foot["centre_portal_xyz_mm"], foot["envelope_dimensions_xyz_mm"],
             materials[foot["material_role"]], foot["bevel_mm"], foot["properties"])
    # Anchor-interface markers: visual dots, not holes or selected fasteners.
    for marker in BASE_ANCHOR_MARKER_REFERENCES:
        cylinder(marker["builder_node"], marker["centre_portal_xyz_mm"], marker["radius_mm"], marker["depth_mm"], MAT_TORQUE,
                 props={"meaning": marker["meaning"]})
    return

def build_carriage_and_actuator():
    # Twin guide rails define the horizontal eccentricity adjustment axis.
    for y in (-85, 85):
        cube(f"X GUIDE | y={y:+.0f}", (0, y, 1015), (420, 22, 22), MAT_GUIDE, 4,
             {"axis": "X", "travel_range_mm": list(ECCENTRICITY_RANGE_MM)})
    # End blocks and ruler strip make the ±120 mm motion legible.
    for x in (-210, 210):
        for y in (-85, 85):
            cube(f"GUIDE END BLOCK | {x:+.0f},{y:+.0f}", (x, y, 1015), (36, 38, 48), MAT_DARK, 4)
    cube("POS-E | linear scale strip", (0, -112, 1040), (340, 8, 12), MAT_ENCODER, 1,
         {"sensor_id": "POS-E", "range_mm": list(ECCENTRICITY_RANGE_MM), "resolution_target_mm": 0.1})
    # Carriage is shown at e=0; ghost boxes indicate the two travel limits.
    cube("ECCENTRIC CARRIAGE | neutral position e=0", (0, 0, 965), (170, 190, 64), MAT_ACT, 6,
         {"sensor_id": "POS-E", "nominal_position_mm": 0, "travel_limits_mm": list(ECCENTRICITY_RANGE_MM)})
    for x in ECCENTRICITY_RANGE_MM:
        cube(f"TRAVEL ENVELOPE | e={x:+.0f} mm", (x, 0, 965), (170, 190, 64), MAT_GHOST, 1,
             {"envelope_only": True, "eccentricity_mm": x})
    # Vertical actuator stack: body, rod, independent force cell, spherical seat and platen.
    cylinder("ACTUATOR | body envelope", (0, 0, 865), 46, 150, MAT_ACT,
             props={"status": "actuator envelope only; capacity and mounting not selected"})
    cylinder("ACTUATOR | rod envelope", (0, 0, 735), 19, 120, MAT_METAL)
    cylinder("LC-ACT | independent actuator force-cell envelope", (0, 0, 655), 32, 34, MAT_SENSOR,
             props={"sensor_id": "LC-ACT", "candidate_range_kN": [0, 10], "not_a_load_rating": True})
    cylinder("SPHERICAL SEAT | upper cup", (0, 0, 626), 36, 18, MAT_METAL)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=23, location=(0, 0, 608))
    ball = bpy.context.object
    ball.name = "SPHERICAL SEAT | ball envelope"
    ball.scale.z = 0.5
    ball.data.materials.append(MAT_ACT)
    ball["geometry_status"] = STATUS
    cube("LOAD PLATEN | contact plate envelope", (0, 0, 570), (180, 150, 22), MAT_METAL, 3,
         {"purpose": "self-aligning test load interface; dimensions indicative only"})
    # Independent displacement channel running alongside the actuator.
    cube("POS-Z | displacement scale", (105, 0, 790), (10, 16, 210), MAT_ENCODER, 2,
         {"sensor_id": "POS-Z", "range_mm": [0, 50], "resolution_target_mm": 0.01,
          "mounting": "placeholder; actual stroke and reference datum to be verified"})

def build_test_article_and_load_cells():
    # The test article is a neutral rectangular envelope with a 280 mm support span.
    cube("TEST ARTICLE | beam envelope", (0, 0, 495), (420, 120, 46), MAT_DARK, 3,
         {"role": "test article proxy; no material or structural rating"})
    for side, x in (("L", -140.0), ("R", 140.0)):
        cube(f"LOAD INTERFACE | {side}", (x, 0, 460), (86, 86, 20), MAT_METAL, 2)
        cube(f"LC-{side} | compression load-cell envelope", (x, 0, 416), (72, 72, 58), MAT_SENSOR, 5,
             {"sensor_id": f"LC-{side}", "candidate_range_kN": [0, 10], "measurement_axis": "Z",
              "self_aligning_seat": "schematic interface only"})
        cylinder(f"SELF-ALIGNING SEAT | {side}", (x, 0, 378), 34, 14, MAT_METAL)
        cube(f"SUPPORT PEDESTAL | {side}", (x, 0, 340), (110, 110, 54), MAT_FRAME, 3)
    # The centre-to-centre support dimension is marked explicitly.
    rod_between("DIMENSION LINE | 280 mm support span", (-140, -95, 315), (140, -95, 315), 1.7, MAT_TORQUE)
    for x in SUPPORT_CENTRES_MM:
        rod_between(f"DIMENSION TICK | x={x:+.0f}", (x, -104, 305), (x, -86, 325), 1.7, MAT_TORQUE)

def build_dual_screw_and_instrumentation():
    # The module is rotated 90 deg in plan. The 280 mm measurement supports
    # remain on X; the two actual screw axes are parallel to X and separated
    # by 440 mm on Y. All hardware is still a packaging envelope.
    plate = cube("MODULE V3 | foundation plate envelope with reducer relief", (0, 0, 86), (790, 680, 20), MAT_BASE, 0,
         {"source_module": "tr24x5_dual_support_module_v3",
          "status": "candidate packaging envelope with 6.1 mm local edge relief; structural validation absent",
          "reducer_relief_dimensions_mm": [102.0, 90.0, 6.1],
          "reducer_relief_remaining_plate_thickness_mm": 13.9})
    # The source reducer envelope is 96 x 84 x 72 mm at (345, 0, 128).
    # The edge-open relief preserves the shaft axes and leaves 2.1 mm nominal vertical clearance.
    cutter = cube("TEMP | reducer relief boolean cutter", (345, 0, 93.0), (102.0, 90.0, 6.2), None, 0)
    bpy.context.view_layer.objects.active = plate
    plate.select_set(True)
    cutter.select_set(False)
    boolean = plate.modifiers.new("Reducer clearance relief | concept only", "BOOLEAN")
    boolean.operation = "DIFFERENCE"
    boolean.solver = "EXACT"
    boolean.object = cutter
    bpy.ops.object.modifier_apply(modifier=boolean.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bevel = plate.modifiers.new("Visual edge softening after relief", "BEVEL")
    bevel.width = 1.0
    bevel.segments = 3
    plate.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    for x in (-355.0, 355.0):
        for y in (-300.0, 300.0):
            cube(f"MODULE MOUNT STANDOFF | {x:+.0f},{y:+.0f}", (x, y, 68), (42, 42, 16), MAT_FRAME, 1,
                 {"source_interface": "four transformed 42x42x16 mm module standoffs", "contact_plane_z_mm": 60.0})

    # Transformed screw root-core envelopes: source Y axis maps to portal -X.
    screw_centre_x = -61.0
    screw_y_positions = (-220.0, 220.0)
    for side, y in zip(("L", "R"), screw_y_positions):
        cylinder(f"TR24x5 | {side} horizontal screw-axis envelope", (screw_centre_x, y, 140), 9.25, 620,
                 MAT_METAL, axis="X", props={"source_axis": "module +Y", "portal_axis": "-X",
                 "screw_axis_reference_point_xyz_mm": [190.0, y, 140.0],
                 "thread": "TR24x5 envelope only; thread form not modelled"})
        cube(f"SCREW FIXED BEARING HOUSING | {side}", (219, y, 103), (44, 78, 14), MAT_FRAME, 2,
             {"bearing": "2x SKF 7204 BEGAP DB/O concept envelope"})
        cube(f"SCREW FLOATING BEARING HOUSING | {side}", (-340, y, 103), (26, 78, 14), MAT_FRAME, 2,
             {"bearing": "SKF NU 204 ECP concept envelope"})
        # Torque transducer location is indicative; supplier length/interface is open.
        cylinder(f"TC-{side} | inline torque-transducer envelope", (125, y, 140), 30, 48,
                 MAT_TORQUE, axis="X", props={"sensor_id": f"TC-{side}", "candidate_range_Nm": [-5, 5],
                 "axis_alignment": "parallel to portal X and coaxial with transformed screw axis",
                 "position_status": "indicative only; final coupling and gear clearance to be detailed"})
        cylinder(f"ENC-{side} | encoder disk envelope", (-365, y, 140), 25, 12,
                 MAT_ENCODER, axis="X", props={"sensor_id": f"ENC-{side}", "minimum_ppr": 1024,
                 "position_status": "indicative end-of-shaft packaging marker"})
        cube(f"TEMP | {side} nut probe", (-30, y + 38, 176), (16, 16, 16), MAT_RED, 2,
             {"sensor_id": "TEMP", "location": f"{side}_nut"})
        cube(f"TEMP | {side} bearing probe", (219, y + 42, 124), (16, 16, 16), MAT_RED, 2,
             {"sensor_id": "TEMP", "location": f"{side}_outer_bearing"})

    # Common cross-shaft: source X maps to portal +Y after the plan rotation.
    cylinder("CROSS SHAFT | Ø18 x 516.5 V3 envelope", (163, 0, 140), 9, 516.5,
             MAT_METAL, axis="Y", props={"source_axis": "+X", "portal_axis": "+Y",
             "source_gear_stations_x_mm": [-440.0, -220.0, 0.0],
             "status": "V3 geometric envelope; gear teeth and support fits not modelled"})
    # Central motor input shaft and gearbox envelope, transformed from module V3.
    cylinder("MOTOR INPUT SHAFT | Ø20 x 150 envelope", (238, 0, 140), 10, 150,
             MAT_METAL, axis="X", props={"source_axis": "+Y", "portal_axis": "-X",
             "status": "screening envelope only; motor/reducer interface not selected"})
    cube("CENTRAL REDUCER | V3 packaging envelope", (345, 0, 128), (96, 84, 72), MAT_ACT, 2,
         {"status": "candidate envelope only; exact reducer/motor not selected"})


def build_safety_and_annotations():
    # E-stop is a visual reminder, not an electrical design.
    cube("CONTROL BOX | concept envelope", (420, -155, 450), (72, 48, 130), MAT_DARK, 4)
    cylinder("EMERGENCY STOP | visual marker", (420, -185, 492), 18, 18, MAT_RED, axis="Y",
             props={"safety_status": "visual reminder only; no circuit or safety integrity design"})
    # Guard envelopes at the front of rotating drive zones.
    for x in (-140, 140):
        cube(f"GUARD ENVELOPE | x={x:+.0f}", (x, 255, 255), (160, 10, 230), MAT_GHOST, 0,
             {"guard_status": "transparent envelope placeholder; guarding design required"})
    # Text labels embedded in the assembly; detailed labels remain in metadata/README.
    add_text("TR24x5 DUAL-SCREW TEST BENCH — CONCEPT ONLY", (-500, -360, 1260), 24, MAT_DARK)
    add_text("FRAME / SECTION / WELDS / ANCHORS: NOT DESIGNED", (-500, -360, 1225), 16, MAT_RED)
    add_text("SUPPORT SPAN 280 mm  |  ECCENTRICITY ±120 mm", (-500, -360, 1192), 16, MAT_DARK)

def setup_camera_and_render():
    bpy.ops.object.camera_add(location=(1570, -2050, 1510))
    camera = bpy.context.object
    camera.name = "CAMERA | isometric review"
    target = Vector((0, 0, 590))
    direction = target - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.clip_start = 1.0
    camera.data.clip_end = 10000.0
    camera.data.ortho_scale = 1720
    bpy.context.scene.camera = camera
    bpy.ops.object.light_add(type="AREA", location=(0, -1050, 1700))
    key = bpy.context.object
    key.name = "LIGHT | key"
    key.data.energy = 1850
    key.data.shape = "DISK"
    key.data.size = 1100
    bpy.ops.object.light_add(type="AREA", location=(1100, 700, 1150))
    fill = bpy.context.object
    fill.name = "LIGHT | fill"
    fill.data.energy = 1250
    fill.data.size = 900
    bpy.ops.object.light_add(type="AREA", location=(-1200, 100, 700))
    rim = bpy.context.object
    rim.name = "LIGHT | rim"
    rim.data.energy = 1450
    rim.data.size = 850
    cube(STUDIO_FLOOR_REFERENCE["builder_node"], STUDIO_FLOOR_REFERENCE["centre_portal_xyz_mm"],
         STUDIO_FLOOR_REFERENCE["envelope_dimensions_xyz_mm"], MAT_FLOOR, 0)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.background_type = "WORLD"
    scene.render.resolution_x = 1800
    scene.render.resolution_y = 1350
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.world.color = (0.8, 0.8, 0.8)
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = str(RENDER_MAIN)
    return camera

def build_manifest():
    return {
        "case": CASE,
        "status": STATUS,
        "structural_rating": None,
        "safe_working_load": None,
        "proof_load": None,
        "test_permission": False,
        "units": "mm",
        "scope": "parametric-style packaging visualization of an instrumented dual-screw bench",
        "not_included": [
            "structural member sizing, material grade, wall thickness, weld design",
            "fastener, anchor, base stability, buckling, fatigue or deflection calculations",
            "proof load, safe working load, rated capacity or permission to test",
            "actuator selection, hydraulic/electrical circuit, safety integrity or guarding certification",
            "thread form, gear teeth, bearing fits, tolerances or manufacturing drawings",
            "structural verification of the locally relieved foundation plate and widened 80x50 base-member candidate",
        ],
        "frame": {
            "type": "closed portal concept",
            "nominal_visual_envelope_mm": [FRAME_WIDTH_MM, FRAME_DEPTH_MM, FRAME_HEIGHT_MM],
            "member_envelopes_mm": FRAME_VISUAL_ENVELOPE_MM,
            "member_envelopes_are_structural_sections": False,
        },
        "geometry": {
            "support_centres_mm": list(SUPPORT_CENTRES_MM),
            "support_span_mm": SUPPORT_CENTRES_MM[1] - SUPPORT_CENTRES_MM[0],
            "eccentricity_range_mm": list(ECCENTRICITY_RANGE_MM),
            "crosshead_carriage_nominal_e_mm": 0.0,
            "module_source_screw_axes_x_mm": list(SCREW_SOURCE_X_MM),
            "screw_axis_reference_points_xyz_mm": [[190.0, -220.0, 140.0], [190.0, 220.0, 140.0]],
            "screw_axis_direction_portal": [-1.0, 0.0, 0.0],
            "screw_axis_spacing_mm": 440.0,
            "screw_axis_length_mm": 620.0,
            "support_span_axis": "X",
            "screw_spacing_axis": "Y",
            "screw_and_support_axes_orthogonal": True,
            "cross_shaft_axis_point_xyz_mm": [163.0, 0.0, 140.0],
            "cross_shaft_axis_direction_portal": [0.0, 1.0, 0.0],
            "cross_shaft_length_mm": 516.5,
            "module_to_portal_transform": {
                "rotation_about_portal_z_deg": 90.0,
                "rotation_matrix": [[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]],
                "translation_xyz_mm": list(MODULE_TO_PORTAL_TRANSLATION_MM),
                "equations": ["X_portal = -Y_module - 100", "Y_portal = X_module + 220", "Z_portal = Z_module + 128"],
            },
            "module_foundation_plate_bounds_portal_mm": {"x": [-395.0, 395.0], "y": [-340.0, 340.0], "z": [76.0, 96.0]},
            "module_standoff_centres_portal_mm": [[x, y, 68.0] for x in (-355.0, 355.0) for y in (-300.0, 300.0)],
            "base_rail_centres_y_mm": [-300.0, 300.0],
            "base_rail_width_y_mm": 80.0,
            "base_depth_mm": FRAME_DEPTH_MM,
            "base_frame_proxy_members": [
                {k: member[k] for k in ("member_id", "builder_node", "member_group", "centre_portal_xyz_mm", "envelope_dimensions_xyz_mm")}
                for member in BASE_FRAME_PROXY_MEMBERS
            ],
            "base_foot_envelope_proxies": [
                {k: foot[k] for k in ("member_id", "builder_node", "centre_portal_xyz_mm", "envelope_dimensions_xyz_mm")}
                for foot in BASE_FOOT_ENVELOPE_PROXIES
            ],
            "base_anchor_marker_references": [
                {k: marker[k] for k in ("marker_id", "builder_node", "centre_portal_xyz_mm", "radius_mm", "depth_mm", "meaning")}
                for marker in BASE_ANCHOR_MARKER_REFERENCES
            ],
            "studio_floor_reference": {
                k: STUDIO_FLOOR_REFERENCE[k] for k in ("builder_node", "centre_portal_xyz_mm", "envelope_dimensions_xyz_mm")
            },
            "module_plate_overhang_each_side_y_mm": 0.0,
            "module_plate_reducer_relief_portal_mm": {
                "bounds_xyz_mm": [[294.0, -45.0, 89.9], [396.0, 45.0, 96.1]],
                "open_edge": "X_positive",
                "depth_mm": 6.1,
                "remaining_plate_thickness_mm": 13.9,
                "nominal_reducer_clearance_xyz_mm": [3.0, 3.0, 2.1],
            },
            "load_cell_axes": {"LC-L": "Z", "LC-R": "Z", "LC-ACT": "Z"},
            "torque_transducer_axes": {"TC-L": "coaxial with screw L", "TC-R": "coaxial with screw R"},
        },
        "sensors": {
            "LC-L": {"type": "compression load cell envelope", "range_candidate_kN": [0, 10]},
            "LC-R": {"type": "compression load cell envelope", "range_candidate_kN": [0, 10]},
            "LC-ACT": {"type": "actuator reference load cell envelope", "range_candidate_kN": [0, 10]},
            "TC-L": {"type": "inline torque transducer envelope", "range_candidate_Nm": [-5, 5]},
            "TC-R": {"type": "inline torque transducer envelope", "range_candidate_Nm": [-5, 5]},
            "ENC-L": {"minimum_pulses_per_revolution": 1024},
            "ENC-R": {"minimum_pulses_per_revolution": 1024},
            "POS-E": {"range_mm": list(ECCENTRICITY_RANGE_MM), "resolution_target_mm": 0.1},
            "POS-Z": {"range_mm": [0, 50], "resolution_target_mm": 0.01, "stroke_to_verify": True},
            "TEMP": {"minimum_channels": 4, "range_C": [0, 100], "operating_limit": False},
        },
        "files": {
            "blend": str(BLEND.relative_to(ROOT)),
            "glb": str(GLB.relative_to(ROOT)),
            "render": str(RENDER_MAIN.relative_to(ROOT)),
        },
    }

def main():
    clear_scene()
    build_frame()
    build_carriage_and_actuator()
    build_test_article_and_load_cells()
    build_dual_screw_and_instrumentation()
    build_safety_and_annotations()
    setup_camera_and_render()
    manifest = build_manifest()
    bpy.context.scene["project_status"] = STATUS
    bpy.context.scene["units"] = "mm"
    bpy.context.scene["structural_rating"] = "NOT_ASSIGNED"
    META.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_apply=True)
    bpy.ops.render.render(write_still=True)
    for path in (BLEND, GLB, RENDER_MAIN, META):
        if not path.is_file() or path.stat().st_size < 1000:
            raise RuntimeError(f"Expected non-empty artifact missing: {path}")
    print(json.dumps({"status": STATUS, "blend": str(BLEND), "glb": str(GLB),
                      "render": str(RENDER_MAIN), "manifest": str(META),
                      "object_count": len(bpy.context.scene.objects)}, indent=2))

if __name__ == "__main__":
    main()
