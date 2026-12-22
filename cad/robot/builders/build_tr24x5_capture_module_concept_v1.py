#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Visual architecture study: independent TR24x5 rack and pivoted pawl catch.

Geometry is a packaging/load-path concept in millimetres. It is not a
manufacturing model, selected component, stress-qualified design or safety
certification. The tooth pitch/rail dimensions are visual study inputs only.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_capture_module_concept_v1"
EXPORT_ROOT = ROOT / "cad/exports/robot" / CASE
RENDER_ROOT = ROOT / "assets/renders"
DOC_ROOT = ROOT / "docs/mechanical"
BLEND_PATH = EXPORT_ROOT / f"{CASE}.blend"
OBJ_PATH = EXPORT_ROOT / f"{CASE}_assembly.obj"
STL_PATH = EXPORT_ROOT / f"{CASE}_assembly.stl"
RENDER_PATH = RENDER_ROOT / f"{CASE}.png"
META_PATH = EXPORT_ROOT / f"{CASE}.json"
DOC_PATH = DOC_ROOT / f"{CASE}.md"

# All scene coordinates are millimetres. They are architecture-study inputs,
# not released dimensions.
RAIL_SPINE = (70.0, 38.0, 150.0)
TOOTH_WIDTH = 60.0
TOOTH_PITCH = 24.0
TOOTH_HEIGHT = 20.0
TOOTH_PROJECTION = 3.0
TOOTH_COUNT = 6
CONTACT_TOOTH_INDEX = 2
PAWL_SHOE = (60.0, 25.0, 12.0)
PIVOT_PIN_DIA = 24.0
PIVOT_PIN_SPAN = 84.0
BACKING_FLANGE = (100.0, 16.0, 160.0)
FRAME_CROSSMEMBER = (150.0, 20.0, 180.0)
ANCHOR_COUNT = 4
DRIVE_AXIS_OFFSET_X = 145.0
DRIVE_SHAFT_DIA = 24.0

COLLECTIONS = {}


def collection(name: str):
    if name in COLLECTIONS:
        return COLLECTIONS[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    COLLECTIONS[name] = col
    return col


def move_to_collection(obj, col_name: str):
    for col in list(obj.users_collection):
        col.objects.unlink(obj)
    collection(col_name).objects.link(obj)


def material(name: str, rgba, metallic=0.0, roughness=0.4):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*rgba, 1.0)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgba, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


MAT = {
    "rail": material("Study | machined rack backbone", (0.20, 0.28, 0.37), 0.78, 0.28),
    "tooth": material("Study | integral rack teeth", (0.63, 0.68, 0.73), 0.82, 0.25),
    "flange": material("Study | backing flange", (0.30, 0.38, 0.47), 0.72, 0.32),
    "frame": material("Study | independent safety crossmember", (0.15, 0.19, 0.24), 0.68, 0.34),
    "pawl": material("Study | pawl lever", (0.76, 0.43, 0.16), 0.72, 0.28),
    "shoe": material("Study | broad replaceable contact shoe", (0.19, 0.52, 0.39), 0.68, 0.24),
    "pin": material("Study | pivot and anchor hardware", (0.56, 0.59, 0.63), 0.86, 0.22),
    "spring": material("Study | return spring", (0.84, 0.68, 0.23), 0.74, 0.25),
    "drive": material("Study | TR24x5 drive reference", (0.38, 0.42, 0.47), 0.65, 0.38),
    "load": material("Study | load direction", (0.72, 0.12, 0.10), 0.1, 0.45),
    "reaction": material("Study | independent catch reaction", (0.10, 0.36, 0.72), 0.2, 0.38),
    "ground": material("Study | neutral studio floor", (0.075, 0.09, 0.12), 0.0, 0.6),
}


def set_material(obj, mat):
    obj.data.materials.append(mat)
    return obj


def add_box(name, dims, loc, mat, col_name, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new("Edge radius | visual only", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    set_material(obj, mat)
    move_to_collection(obj, col_name)
    return obj


def add_cylinder(name, radius, depth, loc, mat, col_name, axis="Z", vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = bpy.context.object
    obj.name = name
    if axis == "X":
        obj.rotation_euler[1] = math.pi / 2
    elif axis == "Y":
        obj.rotation_euler[0] = math.pi / 2
    set_material(obj, mat)
    move_to_collection(obj, col_name)
    return obj


def add_prism_yz(name, x_center, width_x, profile_yz, mat, col_name):
    """Extrude a polygon in Y-Z along X."""
    x0 = x_center - width_x / 2
    x1 = x_center + width_x / 2
    verts = [(x0, y, z) for y, z in profile_yz] + [(x1, y, z) for y, z in profile_yz]
    n = len(profile_yz)
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection(col_name).objects.link(obj)
    set_material(obj, mat)
    return obj


def add_prism_xz(name, y_center, depth_y, profile_xz, mat, col_name):
    """Extrude a polygon in X-Z along Y."""
    y0 = y_center - depth_y / 2
    y1 = y_center + depth_y / 2
    verts = [(x, y0, z) for x, z in profile_xz] + [(x, y1, z) for x, z in profile_xz]
    n = len(profile_xz)
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection(col_name).objects.link(obj)
    set_material(obj, mat)
    return obj


def add_beam_between(name, p0, p1, cross_x, cross_z, mat, col_name, bevel=0.0):
    a = Vector(p0)
    b = Vector(p1)
    delta = b - a
    obj = add_box(
        name,
        (cross_x, delta.length, cross_z),
        (a + b) / 2,
        mat,
        col_name,
        bevel=bevel,
    )
    obj.rotation_euler = delta.to_track_quat("Y", "Z").to_euler()
    return obj


def add_curve_poly(name, points, bevel_depth, mat, col_name, cyclic=False):
    curve = bpy.data.curves.new(name + "_curve", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 2
    curve.bevel_depth = bevel_depth
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for i, p in enumerate(points):
        spline.points[i].co = (p[0], p[1], p[2], 1.0)
    spline.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, curve)
    collection(col_name).objects.link(obj)
    set_material(obj, mat)
    return obj


def add_arrow(name, start, end, radius, mat, col_name):
    start = Vector(start)
    end = Vector(end)
    vec = end - start
    length = vec.length
    direction = vec.normalized()
    shaft_len = length * 0.72
    center = start + direction * shaft_len / 2
    shaft = add_cylinder(name + "_shaft", radius, shaft_len, center, mat, col_name)
    shaft.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    cone_len = length - shaft_len
    cone_center = start + direction * (shaft_len + cone_len / 2)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=radius*2.8, radius2=0, depth=cone_len, location=cone_center)
    cone = bpy.context.object
    cone.name = name + "_head"
    cone.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    set_material(cone, mat)
    move_to_collection(cone, col_name)


def add_text(name, body, loc, size, mat, camera):
    curve = bpy.data.curves.new(name + "_font", "FONT")
    curve.body = body
    curve.size = size
    curve.extrude = 0.08
    obj = bpy.data.objects.new(name, curve)
    collection("05_Annotations").objects.link(obj)
    obj.location = loc
    obj.rotation_euler = camera.rotation_euler
    set_material(obj, mat)
    return obj


def add_torsion_spring(center, axis_x, radius, turns, width, mat, col_name):
    cx, cy, cz = center
    points = []
    count = 160
    for i in range(count):
        t = i / (count - 1)
        angle = turns * 2 * math.pi * t
        x = cx + (t - 0.5) * width * axis_x
        y = cy + radius * math.cos(angle)
        z = cz + radius * math.sin(angle)
        points.append((x, y, z))
    return add_curve_poly("Torsion spring | schematic", points, 0.75, mat, col_name)


def clean_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)
    COLLECTIONS.clear()


def aim_camera(camera, target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def make_studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1050
    scene.render.resolution_percentage = 85
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.world.color = (0.075, 0.085, 0.10)
    shading = scene.display.shading
    shading.light = "STUDIO"
    shading.color_type = "MATERIAL"
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.curvature_ridge_factor = 1.25
    shading.curvature_valley_factor = 1.0

    add_box("Studio floor", (500, 500, 2), (10, 0, -12), MAT["ground"], "06_Studio", bevel=0)
    bpy.ops.object.light_add(type="AREA", location=(60, -100, 150))
    key = bpy.context.object
    key.name = "Key softbox"
    key.data.energy = 22000
    key.data.shape = "DISK"
    key.data.size = 120
    move_to_collection(key, "06_Studio")
    bpy.ops.object.light_add(type="AREA", location=(-110, -20, 65))
    fill = bpy.context.object
    fill.name = "Fill softbox"
    fill.data.energy = 11000
    fill.data.size = 100
    move_to_collection(fill, "06_Studio")
    bpy.ops.object.light_add(type="AREA", location=(35, 95, 120))
    rim = bpy.context.object
    rim.name = "Rim softbox"
    rim.data.energy = 16000
    rim.data.size = 90
    move_to_collection(rim, "06_Studio")

    bpy.ops.object.camera_add(location=(320, -130, 210))
    camera = bpy.context.object
    camera.name = "Architecture side-isometric camera"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 310
    aim_camera(camera, (30, 0, 78))
    move_to_collection(camera, "06_Studio")
    scene.camera = camera
    scene.view_settings.view_transform = "AgX"
    scene.render.filepath = str(RENDER_PATH)
    return camera


def build_assembly():
    # Fixed safety rack: teeth are integrated into one continuous backbone.
    add_box(
        "Rack | continuous machined backbone",
        RAIL_SPINE, (0, 15, 75), MAT["rail"], "01_Fixed_Safety_Rack", bevel=1.2,
    )
    # Individual tooth prisms overlap the backbone face: visual representation
    # of integral machined teeth, not separate welded tooth tabs.
    for i in range(TOOTH_COUNT):
        z0 = 10.0 + i * TOOTH_PITCH
        profile = [
            (0.0, z0),
            (-TOOTH_PROJECTION, z0 + 1.25),
            (-TOOTH_PROJECTION, z0 + TOOTH_HEIGHT),
            (0.0, z0 + TOOTH_HEIGHT),
        ]
        add_prism_yz(
            f"Rack tooth {i+1:02d} | integral profile",
            0.0, TOOTH_WIDTH, profile, MAT["tooth"], "01_Fixed_Safety_Rack",
        )

    # Backing flange and a triangulated connection to the dedicated frame.
    add_box(
        "Rack | structural backing flange",
        BACKING_FLANGE, (0, 43, 75), MAT["flange"], "01_Fixed_Safety_Rack", bevel=1.0,
    )
    for side, x_center in (("left", -35.0), ("right", 35.0)):
        profile_xz = [
            (x_center - 10.0, 8.0),
            (x_center + 10.0, 8.0),
            (x_center + 10.0, 142.0),
        ]
        add_prism_xz(
            f"Rack | {side} rear triangular buttress",
            49.0, 12.0, profile_xz, MAT["flange"], "01_Fixed_Safety_Rack",
        )

    add_box(
        "Fixed frame | independent safety crossmember",
        FRAME_CROSSMEMBER, (0, 68, 75), MAT["frame"], "02_Independent_Frame", bevel=1.2,
    )
    # Generic fastener placeholders: no bolt grade, size or preload is selected.
    for x in (-45.0, 45.0):
        for z in (12.0, 138.0):
            add_cylinder(
                f"Anchor placeholder | shank {x:+.0f}_{z:.0f}",
                3.5, 34.0, (x, 58.0, z), MAT["pin"], "02_Independent_Frame", axis="Y",
            )
            add_cylinder(
                f"Anchor placeholder | head {x:+.0f}_{z:.0f}",
                6.0, 3.5, (x, 58.4, z), MAT["pin"], "02_Independent_Frame", axis="Y", vertices=6,
            )

    # Moving carriage interface and double-shear pivot clevis.
    add_box(
        "Moving load carriage | pawl mounting plate",
        (125.0, 16.0, 150.0), (0, -72.0, 75.0), MAT["frame"], "03_Moving_Carriage_Pawl",
        bevel=1.0,
    )
    for side, x in (("left", -35.0), ("right", 35.0)):
        add_box(
            f"Pawl clevis | {side} ear",
            (12.0, 22.0, 46.0), (x, -42.0, 112.0), MAT["flange"],
            "03_Moving_Carriage_Pawl", bevel=1.0,
        )

    pivot_y, pivot_z = -31.0, 122.0
    add_cylinder(
        "Pawl pivot | generic double-shear pin",
        PIVOT_PIN_DIA/2, PIVOT_PIN_SPAN, (0, pivot_y, pivot_z),
        MAT["pin"], "03_Moving_Carriage_Pawl", axis="X",
    )
    for x in (-42.0, 42.0):
        add_cylinder(
            f"Pawl pivot | retainer cap {x:+.1f}",
            10.0, 4.0, (x, pivot_y, pivot_z), MAT["pin"],
            "03_Moving_Carriage_Pawl", axis="X",
        )

    shoe_center = (0.0, -2.0, 70.0)
    pivot_center = (0.0, pivot_y, pivot_z)
    add_beam_between(
        "Pawl | pivoted lever arm",
        pivot_center, (0.0, shoe_center[1] + 3.0, shoe_center[2] + 1.0),
        12.0, 14.0, MAT["pawl"], "03_Moving_Carriage_Pawl", bevel=1.0,
    )
    add_box(
        "Pawl | broad replaceable flat contact shoe",
        PAWL_SHOE, shoe_center, MAT["shoe"], "03_Moving_Carriage_Pawl", bevel=0.8,
    )
    # Schematic torsion spring around the pivot, independent of electric power.
    add_torsion_spring(
        (0.0, pivot_y, pivot_z), 1.0, 7.5, 2.4, 18.0, MAT["spring"],
        "03_Moving_Carriage_Pawl",
    )
    add_beam_between(
        "Pawl spring | reaction leg",
        (10.0, pivot_y + 4.0, pivot_z + 7.0),
        (10.0, pivot_y - 2.0, pivot_z + 10.0),
        1.8, 1.8, MAT["spring"], "03_Moving_Carriage_Pawl",
    )

    # Floating pawl carrier guided relative to the moving carriage. The 20 mm
    # travel is only a visual envelope carried over from the energy screen.
    add_box(
        "Floating catch carrier | guided slider block",
        (112.0, 20.0, 62.0), (0.0, -43.0, 112.0), MAT["frame"],
        "03_Moving_Carriage_Pawl", bevel=1.2,
    )
    for side, x in (("left", -52.0), ("right", 52.0)):
        add_cylinder(
            f"Carrier guide post | {side}", 7.0, 120.0, (x, -54.0, 75.0),
            MAT["pin"], "02_Independent_Frame", axis="Z",
        )
        add_box(
            f"Carrier guide bushing | {side}", (22.0, 28.0, 24.0),
            (x, -43.0, 112.0), MAT["shoe"], "03_Moving_Carriage_Pawl", bevel=1.0,
        )
        add_box(
            f"Positive end-stop shoulder | {side}", (24.0, 28.0, 14.0),
            (x, -52.0, 55.0), MAT["reaction"], "02_Independent_Frame", bevel=1.0,
        )

    # Single illustrative hydraulic cartridge between the guided catch carrier
    # and carriage. It is dissipative only; end-stop shoulders provide the
    # separate positive static path in this visual architecture.
    add_cylinder(
        "Energy absorber | hydraulic body visual envelope", 18.0, 60.0,
        (0.0, -54.0, 43.0), MAT["drive"], "02_Independent_Frame", axis="Z",
    )
    add_cylinder(
        "Energy absorber | piston rod visual envelope", 7.0, 48.0,
        (0.0, -54.0, 91.0), MAT["pin"], "03_Moving_Carriage_Pawl", axis="Z",
    )
    add_box(
        "Energy absorber | upper rod clevis placeholder", (28.0, 24.0, 10.0),
        (0.0, -54.0, 116.0), MAT["flange"], "03_Moving_Carriage_Pawl", bevel=1.0,
    )
    add_box(
        "Energy absorber | lower mounting foot placeholder", (34.0, 30.0, 12.0),
        (0.0, -54.0, 12.0), MAT["flange"], "02_Independent_Frame", bevel=1.0,
    )

    # The TR24x5 is shown only as an adjacent actuator reference. It does not
    # form part of the rack flange / safety crossmember / pawl reaction path.
    add_cylinder(
        "TR24x5 drive reference | not the safety catch",
        DRIVE_SHAFT_DIA/2, 156.0, (DRIVE_AXIS_OFFSET_X, 15.0, 75.0),
        MAT["drive"], "04_Separate_TR24_Drive", axis="Z",
    )
    add_box(
        "TR24x5 nut reference | actuation only",
        (36.0, 34.0, 22.0), (DRIVE_AXIS_OFFSET_X, 15.0, 75.0),
        MAT["drive"], "04_Separate_TR24_Drive", bevel=1.5,
    )
    add_box(
        "TR24x5 drive support reference",
        (48.0, 42.0, 14.0), (DRIVE_AXIS_OFFSET_X, 15.0, 50.0),
        MAT["drive"], "04_Separate_TR24_Drive", bevel=1.0,
    )

    # Force-direction symbols. They illustrate the intended independent path.
    add_arrow(
        "External load direction",
        (0, -105, 150), (0, -105, 125), 1.6, MAT["load"], "05_Annotations",
    )
    add_arrow(
        "Rack reaction direction",
        (-40, -105, 55), (-40, -105, 80), 1.5, MAT["reaction"], "05_Annotations",
    )


def export_selected(filepath: Path, operator, **kwargs):
    bpy.ops.object.select_all(action="DESELECT")
    selected = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    for obj in selected:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = selected[0] if selected else None
    operator(filepath=str(filepath), export_selected_objects=True, **kwargs)
    bpy.ops.object.select_all(action="DESELECT")


def main():
    EXPORT_ROOT.mkdir(parents=True, exist_ok=True)
    RENDER_ROOT.mkdir(parents=True, exist_ok=True)
    DOC_ROOT.mkdir(parents=True, exist_ok=True)
    clean_scene()
    camera = make_studio()
    build_assembly()

    # Minimal title placed in the camera-facing plane for the rendered board.
    camera_rot = camera.rotation_euler.to_matrix()
    title_loc = camera.location + camera_rot @ Vector((-123.0, 100.0, -500.0))
    subtitle_loc = camera.location + camera_rot @ Vector((-123.0, 91.0, -500.0))
    add_text(
        "Title", "SINGLE-CATCH MODULE | CAPTURE + HOLD",
        title_loc, 4.5, MAT["tooth"], camera,
    )
    add_text(
        "Subtitle", "WIDE ROOT STUDY  |  GUIDED CARRIER  |  ENERGY ABSORBER",
        subtitle_loc, 2.0, MAT["pin"], camera,
    )

    scene = bpy.context.scene
    scene.render.filepath = str(RENDER_PATH)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_PATH))

    # Export mesh-only assembly files. Units are documented as millimetres.
    export_selected(
        OBJ_PATH, bpy.ops.wm.obj_export,
        export_materials=True, forward_axis="Y", up_axis="Z",
    )
    export_selected(
        STL_PATH, bpy.ops.wm.stl_export,
        global_scale=1.0, apply_modifiers=True, forward_axis="Y", up_axis="Z",
    )

    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)

    objects = [
        obj.name for obj in bpy.context.scene.objects
        if obj.type == "MESH"
    ]
    meta = {
        "study": CASE,
        "status": "VISUAL_ARCHITECTURE_STUDY_NOT_A_MANUFACTURING_OR_STRENGTH_DESIGN",
        "blender_version": bpy.app.version_string,
        "units": "millimetres (1 Blender unit = 1 mm; STL units are not encoded)",
        "architecture": {
            "fixed_side": "continuous rack backbone with an integral-tooth architecture concept, rear triangular buttresses, backing flange and dedicated safety crossmember; visual teeth are separate overlapping mesh objects",
            "moving_side": "pivoted pawl on a guided floating carrier with schematic return spring, broad engagement shoe, hydraulic absorber envelope and separate positive end-stop shoulders",
            "drive_separation": "TR24x5 shaft/nut shown as a separate actuator reference; not part of the safety catch reaction path",
            "load_path": "shoe -> pawl lever -> pivot pin/clevis -> moving carriage interface; rack tooth concept -> backbone -> buttress/flange -> dedicated safety crossmember",
        },
        "study_parameters_mm": {
            "rack_backbone_section": list(RAIL_SPINE[:2]),
            "rack_backbone_height": RAIL_SPINE[2],
            "tooth_visual_pitch": TOOTH_PITCH,
            "tooth_visual_height": TOOTH_HEIGHT,
            "tooth_visual_projection": TOOTH_PROJECTION,
            "tooth_visual_width": TOOTH_WIDTH,
            "tooth_count": TOOTH_COUNT,
            "pawl_shoe_size": list(PAWL_SHOE),
            "pivot_pin_diameter": PIVOT_PIN_DIA,
            "pivot_pin_span": PIVOT_PIN_SPAN,
            "backing_flange_section": list(BACKING_FLANGE[:2]),
            "frame_crossmember_section": list(FRAME_CROSSMEMBER[:2]),
            "anchor_placeholders": ANCHOR_COUNT,
            "drive_axis_reference_offset_x": DRIVE_AXIS_OFFSET_X,
            "visual_absorber_stroke_reference_mm": 20.0,
            "visual_absorber_body_diameter_mm": 36.0,
            "visual_end_stop_gap_mm": 20.0,
        },
        "object_count_mesh": len(objects),
        "objects": objects,
        "limitations": [
            "All dimensions are visual architecture-study inputs; no part size is selected or released.",
            "Tooth geometry is simplified; individual tooth meshes overlap the backbone visually but are not boolean-fused into a single manufacturable solid. No nonlinear contact or structural FEA model is linked.",
            "Pawl spring, pivot pin, clevis ears, shoe and fasteners are schematic and not rated components.",
            "No material, heat treatment, weld class, bolt grade, preload or allowable stress is assigned.",
            "No stiffness, strength, fatigue, wear, impact, buckling, contact pressure or anchor calculation is contained in this Blender scene.",
            "Frame and carriage are generic interfaces, not measured robot structure.",
            "TR24x5 is shown only as a visual reference and is not part of the safety catch force path.",
            "The absorber cartridge is a visual envelope only; no damping coefficient, force curve, pressure rating, seal, mount or real stroke is selected.",
            "The hard-stop shoulders are visual placeholders; no impact stress, local bearing, buckling or attachment strength is checked.",
            "The 20 mm travel is carried over as an illustration from an idealized screening scenario, not a selected component stroke.",
            "No manufacturing, vehicle lifting or operational authorization is implied.",
        ],
        "outputs": {
            "blend": str(BLEND_PATH.relative_to(ROOT)),
            "obj": str(OBJ_PATH.relative_to(ROOT)),
            "stl": str(STL_PATH.relative_to(ROOT)),
            "render": str(RENDER_PATH.relative_to(ROOT)),
        },
    }
    META_PATH.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "study": CASE,
        "mesh_objects": len(objects),
        "blend": str(BLEND_PATH),
        "obj": str(OBJ_PATH),
        "stl": str(STL_PATH),
        "render": str(RENDER_PATH),
        "metadata": str(META_PATH),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
