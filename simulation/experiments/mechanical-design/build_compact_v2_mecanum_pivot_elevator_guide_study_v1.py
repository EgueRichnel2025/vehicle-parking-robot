#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a guided 47mm pivot-elevator packaging study for all eight compact V2 arms.

The source raised-pivot path and static Mecanum rail study remain unchanged.
Each pivot gets a 112x34mm fixed anchor plate on the rail roof, an internal
anchor plate in the hollow rail bay, two Ø12 vertical guide rods at 68mm spacing,
a Ø12 lead-screw proxy offset away from the adjacent wheel, and a monolithic
moving yoke with bored guide bosses, a nut boss and a downstand web to the arm
pivot datum. Rail, baseplate and yoke apertures are cut from the same datums.

All values are geometry-study assumptions. The screw has no thread or drive,
the slides have no selected liners/bearings, the rails are not strength-approved,
and no positive deployed lock, motor, brake or load path is designed.

Run from repository root:
    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_pivot_elevator_guide_study_v1.py
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from build_compact_v2_mecanum_pivot_lift_arm_path_study_v1 import pose_at  # noqa: E402

SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_lift_arm_path_study_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_elevator_guide_study_v1.blend"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_elevator_guide_study_v1.json"
OUTPUT_RENDER = ROOT / "assets/renders/compact_v2_mecanum_pivot_elevator_guide_study_v1/guided_pivot_elevator_module.png"
MM = 0.001
AXLES = (("Front", -1360.0), ("Rear", 1360.0))
SIGNS = (-1, +1)
PIVOT_X_OFFSET_MM = 208.0
PIVOT_Y_OFFSET_MM = 120.0
RAIL_CENTRE_Y_ABS_MM = 124.0
RAIL_CENTRE_Z_MM = 38.5
GUIDE_SPACING_MM = 68.0
GUIDE_DIAMETER_MM = 12.0
SCREW_DIAMETER_MM = 12.0
GUIDE_RADIAL_CLEARANCE_MM = 0.3
SCREW_RADIAL_CLEARANCE_MM = 0.3
BASE_PLATE_DIMS_MM = (112.0, 34.0, 6.0)
INNER_ANCHOR_DIMS_MM = (112.0, 34.0, 4.0)
CARRIAGE_PLATE_DIMS_MM = (112.0, 34.0, 6.0)
GUIDE_BOSS_DIMS_MM = (24.0, 24.0, 14.0)
NUT_BOSS_DIMS_MM = (18.0, 18.0, 14.0)
RISER_WEB_DIMS_MM = (14.0, 22.0, 18.2)
WEB_SLOT_DIMS_MM = (16.0, 24.0, 6.0)
GUIDE_HOLE_FIXED_MM = 14.0
GUIDE_HOLE_MOVING_MM = 12.6
SCREW_HOLE_FIXED_MM = 14.0
SCREW_HOLE_MOVING_MM = 12.6
ROD_Z_MIN_MM = 58.0
ROD_Z_MAX_MM = 139.0
ROD_LENGTH_MM = ROD_Z_MAX_MM - ROD_Z_MIN_MM
ROD_CENTRE_Z_MM = (ROD_Z_MIN_MM + ROD_Z_MAX_MM) / 2.0
INNER_ANCHOR_CENTRE_Z_MM = 60.0
BASE_PLATE_CENTRE_Z_MM = 68.0
CARRIAGE_CENTRE_Z_STOWED_MM = 83.0
CARRIAGE_BOSS_HEIGHT_MM = 14.0
WEB_CENTRE_Y_OFFSET_MM = 2.0
SCREW_OFFSET_MM = 18.0
STOP_COLLAR_OD_MM = 18.0
STOP_COLLAR_ID_MM = 12.6
STOP_COLLAR_THICKNESS_MM = 2.0
LOWER_STOP_CENTRE_Z_MM = 75.0
UPPER_STOP_CENTRE_Z_MM = 138.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def material(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.5, roughness: float = 0.35) -> bpy.types.Material:
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    value = bpy.data.materials.new(name)
    value.diffuse_color = rgba
    value.use_nodes = True
    shader = value.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = rgba
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
    return value


def recalc_normals(mesh: bpy.types.Mesh) -> None:
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def tag(obj: bpy.types.Object, role: str, **metadata: Any) -> None:
    obj["study_status"] = "PIVOT_ELEVATOR_GUIDE_PACKAGING_STUDY_ONLY_NOT_RELEASED"
    obj["physical_component"] = False
    obj["dimensioned_for_fabrication"] = False
    obj["structural_release"] = False
    obj["bearing_or_liner_selected"] = False
    obj["manufacturing_release_authorized"] = False
    obj["topology_role"] = role
    for key, value in metadata.items():
        obj[key] = value


def box(name: str, centre_mm: tuple[float, float, float], dims_mm: tuple[float, float, float], collection: bpy.types.Collection, mat: bpy.types.Material, role: str, **metadata: Any) -> bpy.types.Object:
    x, y, z = [value * MM / 2.0 for value in dims_mm]
    vertices = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = tuple(value * MM for value in centre_mm)
    obj.data.materials.append(mat)
    tag(obj, role, nominal_dimensions_mm=list(dims_mm), **metadata)
    return obj


def cylinder(name: str, centre_mm: tuple[float, float, float], diameter_mm: float, length_mm: float, collection: bpy.types.Collection, mat: bpy.types.Material, role: str, **metadata: Any) -> bpy.types.Object:
    segments = 64
    radius = diameter_mm * MM / 2.0
    half = length_mm * MM / 2.0
    vertices = []
    for z in (-half, +half):
        for i in range(segments):
            angle = 2.0 * math.pi * i / segments
            vertices.append((radius * math.cos(angle), radius * math.sin(angle), z))
    faces = []
    for i in range(segments):
        nxt = (i + 1) % segments
        faces.append((i, nxt, segments + nxt, segments + i))
    faces.append(tuple(range(segments - 1, -1, -1)))
    faces.append(tuple(segments + i for i in range(segments)))
    mesh = bpy.data.meshes.new(name + "_MESH")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    recalc_normals(mesh)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = tuple(value * MM for value in centre_mm)
    obj.data.materials.append(mat)
    tag(obj, role, nominal_diameter_mm=diameter_mm, nominal_length_mm=length_mm, **metadata)
    return obj


def apply_boolean(target: bpy.types.Object, cutter: bpy.types.Object, operation: str, name: str) -> None:
    modifier = target.modifiers.new(name, "BOOLEAN")
    modifier.operation = operation
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    target.select_set(False)
    if "FINISHED" not in result:
        raise RuntimeError(f"Boolean {operation} failed: {target.name} / {cutter.name}")
    mesh = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    recalc_normals(target.data)


def cutter_box(name: str, centre_mm: tuple[float,float,float], dims_mm: tuple[float,float,float], collection: bpy.types.Collection) -> bpy.types.Object:
    mat = bpy.data.materials.get("TEMP_PIVOT_ELEVATOR_CUTTER") or bpy.data.materials.new("TEMP_PIVOT_ELEVATOR_CUTTER")
    return box(name, centre_mm, dims_mm, collection, mat, "TEMP_BOOLEAN_CUTTER")


def cutter_cylinder(name: str, centre_mm: tuple[float,float,float], diameter_mm: float, length_mm: float, collection: bpy.types.Collection) -> bpy.types.Object:
    mat = bpy.data.materials.get("TEMP_PIVOT_ELEVATOR_CUTTER") or bpy.data.materials.new("TEMP_PIVOT_ELEVATOR_CUTTER")
    return cylinder(name, centre_mm, diameter_mm, length_mm, collection, mat, "TEMP_BOOLEAN_CUTTER")


def cut_box(target: bpy.types.Object, centre_mm: tuple[float,float,float], dims_mm: tuple[float,float,float], collection: bpy.types.Collection, label: str) -> None:
    cutter = cutter_box("TEMP_" + label, centre_mm, dims_mm, collection)
    apply_boolean(target, cutter, "DIFFERENCE", label)


def cut_hole(target: bpy.types.Object, centre_mm: tuple[float,float,float], diameter_mm: float, depth_mm: float, collection: bpy.types.Collection, label: str) -> None:
    cutter = cutter_cylinder("TEMP_" + label, centre_mm, diameter_mm, depth_mm, collection)
    apply_boolean(target, cutter, "DIFFERENCE", label)


def union_box(target: bpy.types.Object, centre_mm: tuple[float,float,float], dims_mm: tuple[float,float,float], collection: bpy.types.Collection, mat: bpy.types.Material, label: str) -> None:
    addition = box("TEMP_UNION_" + label, centre_mm, dims_mm, collection, mat, "TEMP_BOOLEAN_UNION_BODY")
    apply_boolean(target, addition, "UNION", label)


def create_yoke(name: str, pivot_x: float, rail_y: float, side_sign: int, sx: int, collection: bpy.types.Collection, mat: bpy.types.Material) -> bpy.types.Object:
    base_centre = (pivot_x, rail_y, CARRIAGE_CENTRE_Z_STOWED_MM)
    yoke = box(name, base_centre, CARRIAGE_PLATE_DIMS_MM, collection, mat,
               "MONOLITHIC_MOVING_CARRIAGE_YOKE_PROXY",
               guide_spacing_mm=GUIDE_SPACING_MM,
               guide_hole_diameter_mm=GUIDE_HOLE_MOVING_MM,
               screw_bore_diameter_mm=SCREW_HOLE_MOVING_MM,
               guide_liner_selected=False,
               positive_lock_defined=False)
    # Integrate the guide bosses and nut boss into the carriage plate by exact union.
    for axis_sign in (-1, +1):
        union_box(yoke, (pivot_x + axis_sign * GUIDE_SPACING_MM / 2.0, rail_y, CARRIAGE_CENTRE_Z_STOWED_MM),
                  GUIDE_BOSS_DIMS_MM, collection, mat, f"GUIDE_BOSS_{axis_sign:+d}")
    screw_x = pivot_x - sx * SCREW_OFFSET_MM
    union_box(yoke, (screw_x, rail_y, CARRIAGE_CENTRE_Z_STOWED_MM), NUT_BOSS_DIMS_MM, collection, mat, "LEAD_SCREW_NUT_BOSS")
    web_y = rail_y - side_sign * WEB_CENTRE_Y_OFFSET_MM
    # 0.2mm overlap into the plate makes the web and yoke one closed Boolean solid.
    union_box(yoke, (pivot_x, web_y, 71.1), RISER_WEB_DIMS_MM, collection, mat, "PIVOT_RISER_WEB")
    for axis_sign in (-1, +1):
        cut_hole(yoke, (pivot_x + axis_sign * GUIDE_SPACING_MM / 2.0, rail_y, CARRIAGE_CENTRE_Z_STOWED_MM),
                 GUIDE_HOLE_MOVING_MM, 32.0, collection, f"YOKE_GUIDE_BORE_{axis_sign:+d}")
    cut_hole(yoke, (screw_x, rail_y, CARRIAGE_CENTRE_Z_STOWED_MM), SCREW_HOLE_MOVING_MM, 32.0, collection, "YOKE_NUT_BORE")
    return yoke


def keyframe_linear(obj: bpy.types.Object, frame: int) -> None:
    obj.keyframe_insert(data_path="location", frame=frame)
    anim = obj.animation_data
    action = anim.action if anim else None
    if action and hasattr(action, "fcurves"):
        for curve in action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"


def main() -> None:
    if not SOURCE_SCENE.is_file():
        raise FileNotFoundError(SOURCE_SCENE)
    source_hash = sha256(SOURCE_SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    scene = bpy.context.scene
    source_rail_collection = bpy.data.collections.get("05 | Hollow side-rail and axle-guide packaging study")
    if source_rail_collection is None:
        raise KeyError("Hollow Mecanum rail collection is missing")
    collection = bpy.data.collections.new("08 | Pivot elevator guided carriage packaging study")
    scene.collection.children.link(collection)

    mats = {
        "fixed": material("PIVOT ELEVATOR | Fixed mast steel", (0.23, 0.34, 0.45, 1.0), 0.78, 0.3),
        "moving": material("PIVOT ELEVATOR | Moving yoke alloy", (0.58, 0.68, 0.75, 1.0), 0.76, 0.26),
        "screw": material("PIVOT ELEVATOR | Screw proxy", (0.78, 0.80, 0.82, 1.0), 0.86, 0.22),
        "stop": material("PIVOT ELEVATOR | Stop collar proxy", (0.88, 0.43, 0.10, 1.0), 0.48, 0.36),
    }

    # Group the eight lift positions by the four existing hollow rails, and cut
    # matching web, guide-rod and screw passages in each roof.
    pivots = []
    for robot, axle_x in AXLES:
        for sx in SIGNS:
            for sy in SIGNS:
                pivot_x = axle_x - sx * PIVOT_X_OFFSET_MM
                pivot_y = sy * PIVOT_Y_OFFSET_MM
                rail_y = sy * RAIL_CENTRE_Y_ABS_MM
                rail_name = f"HOLLOW_SIDE_RAIL | {robot} | {'LEFT' if sy > 0 else 'RIGHT'}"
                rail = bpy.data.objects.get(rail_name)
                if rail is None:
                    raise KeyError(rail_name)
                web_y = rail_y - sy * WEB_CENTRE_Y_OFFSET_MM
                screw_x = pivot_x - sx * SCREW_OFFSET_MM
                cut_box(rail, (pivot_x, web_y, 63.5), (16.0, 24.0, 6.0), collection, f"RAIL_WEB_SLOT_{robot}_{sx}_{sy}")
                for axis_sign in (-1, +1):
                    cut_hole(rail, (pivot_x + axis_sign * GUIDE_SPACING_MM / 2.0, rail_y, 63.5), 14.0, 6.0, collection, f"RAIL_GUIDE_BORE_{robot}_{sx}_{sy}_{axis_sign}")
                cut_hole(rail, (screw_x, rail_y, 63.5), SCREW_HOLE_FIXED_MM, 6.0, collection, f"RAIL_SCREW_BORE_{robot}_{sx}_{sy}")
                pivots.append({"robot": robot, "sx": sx, "sy": sy, "pivot_x_mm": pivot_x, "pivot_y_mm": pivot_y,
                               "rail_y_mm": rail_y, "rail_name": rail_name, "web_y_mm": web_y, "screw_x_mm": screw_x})

    fixed_objects = []
    moving_yokes = []
    module_records = []
    for item in pivots:
        robot, sx, sy = item["robot"], item["sx"], item["sy"]
        px, py, rail_y, web_y, screw_x = (item[k] for k in ("pivot_x_mm", "pivot_y_mm", "rail_y_mm", "web_y_mm", "screw_x_mm"))
        prefix = f"{robot} | sx{sx:+d} sy{sy:+d}"

        base = box(f"PIVOT_LIFT_BASE_PLATE | {prefix}", (px, rail_y, BASE_PLATE_CENTRE_Z_MM), BASE_PLATE_DIMS_MM,
                   collection, mats["fixed"], "FIXED_GUIDE_MAST_BASE_PLATE_PROXY",
                   frame_mounting_pattern_selected=False, nominal_fastener_count=0)
        cut_box(base, (px, web_y, BASE_PLATE_CENTRE_Z_MM), (16.0, 24.0, 8.0), collection, f"BASE_WEB_SLOT_{prefix}")
        for axis_sign in (-1, +1):
            cut_hole(base, (px + axis_sign * GUIDE_SPACING_MM / 2.0, rail_y, BASE_PLATE_CENTRE_Z_MM), GUIDE_HOLE_FIXED_MM, 10.0, collection, f"BASE_GUIDE_BORE_{prefix}_{axis_sign}")
        cut_hole(base, (screw_x, rail_y, BASE_PLATE_CENTRE_Z_MM), SCREW_HOLE_FIXED_MM, 10.0, collection, f"BASE_SCREW_BORE_{prefix}")
        fixed_objects.append(base)

        inner = box(f"PIVOT_LIFT_INTERNAL_ANCHOR_PLATE | {prefix}", (px, rail_y, INNER_ANCHOR_CENTRE_Z_MM), INNER_ANCHOR_DIMS_MM,
                    collection, mats["fixed"], "INTERNAL_GUIDE_MAST_ANCHOR_PLATE_PROXY",
                    wall_attachment_method_selected=False)
        for axis_sign in (-1, +1):
            cut_hole(inner, (px + axis_sign * GUIDE_SPACING_MM / 2.0, rail_y, INNER_ANCHOR_CENTRE_Z_MM), GUIDE_HOLE_FIXED_MM, 10.0, collection, f"INNER_GUIDE_BORE_{prefix}_{axis_sign}")
        cut_hole(inner, (screw_x, rail_y, INNER_ANCHOR_CENTRE_Z_MM), SCREW_HOLE_FIXED_MM, 10.0, collection, f"INNER_SCREW_BORE_{prefix}")
        fixed_objects.append(inner)

        rods = []
        for label, axis_sign in (("A", -1), ("B", +1)):
            x = px + axis_sign * GUIDE_SPACING_MM / 2.0
            rod = cylinder(f"PIVOT_LIFT_GUIDE_ROD_{label} | {prefix}", (x, rail_y, ROD_CENTRE_Z_MM), GUIDE_DIAMETER_MM, ROD_LENGTH_MM,
                           collection, mats["fixed"], "FIXED_VERTICAL_GUIDE_ROD_PROXY",
                           guide_spacing_mm=GUIDE_SPACING_MM, radial_clearance_in_yoke_mm=GUIDE_RADIAL_CLEARANCE_MM)
            rods.append(rod)
            fixed_objects.append(rod)
            for stop_label, z in (("LOWER", LOWER_STOP_CENTRE_Z_MM), ("UPPER", UPPER_STOP_CENTRE_Z_MM)):
                collar = cylinder(f"PIVOT_LIFT_{stop_label}_STOP_COLLAR_{label} | {prefix}", (x, rail_y, z), STOP_COLLAR_OD_MM, STOP_COLLAR_THICKNESS_MM,
                                  collection, mats["stop"], "AXIAL_TRAVEL_STOP_COLLAR_PROXY",
                                  bore_diameter_mm=STOP_COLLAR_ID_MM, retention_to_rod_defined=False)
                cut_hole(collar, (x, rail_y, z), STOP_COLLAR_ID_MM, STOP_COLLAR_THICKNESS_MM + 2.0, collection, f"COLLAR_BORE_{prefix}_{label}_{stop_label}")
                fixed_objects.append(collar)

        screw = cylinder(f"PIVOT_LIFT_LEAD_SCREW_D12_PROXY | {prefix}", (screw_x, rail_y, ROD_CENTRE_Z_MM), SCREW_DIAMETER_MM, ROD_LENGTH_MM,
                         collection, mats["screw"], "VERTICAL_LEAD_SCREW_PROXY_NO_THREAD_OR_DRIVE",
                         thread_modelled=False, motor_or_reducer_selected=False, anti_backdrive_defined=False,
                         radial_clearance_in_nut_mm=SCREW_RADIAL_CLEARANCE_MM)
        fixed_objects.append(screw)

        yoke = create_yoke(f"PIVOT_LIFT_MONOLITHIC_CARRIAGE_YOKE | {prefix}", px, rail_y, sy, sx, collection, mats["moving"])
        moving_yokes.append((item, yoke))
        module_records.append({
            **item,
            "base_plate": base.name,
            "internal_anchor_plate": inner.name,
            "guide_rods": [obj.name for obj in rods],
            "lead_screw": screw.name,
            "moving_yoke": yoke.name,
            "stop_collars": [obj.name for obj in fixed_objects if obj.name.startswith("PIVOT_LIFT_") and prefix in obj.name and "STOP_COLLAR" in obj.name],
        })

    # Animate the eight yokes with exactly the same 47mm stroke law as the arms.
    for frame in range(1, 182):
        pose = pose_at(frame)
        lift = float(pose["pivot_lift_mm"])
        for item, yoke in moving_yokes:
            yoke.location = (item["pivot_x_mm"] * MM, item["rail_y_mm"] * MM, (CARRIAGE_CENTRE_Z_STOWED_MM + lift) * MM)
            yoke.keyframe_insert(data_path="location", frame=frame)
            action = yoke.animation_data.action if yoke.animation_data else None
            if action and hasattr(action, "fcurves"):
                for curve in action.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation = "LINEAR"

    scene["study"] = "compact_v2_mecanum_pivot_elevator_guide_study_v1"
    scene["status"] = "TWIN_GUIDE_AND_M12_SCREW_PACKAGING_CANDIDATE_NOT_RELEASED"
    scene["guide_spacing_mm"] = GUIDE_SPACING_MM
    scene["guide_diameter_mm"] = GUIDE_DIAMETER_MM
    scene["screw_diameter_mm"] = SCREW_DIAMETER_MM
    scene["pivot_lift_stroke_mm"] = float(pose_at(11)["pivot_lift_mm"])
    scene["bearing_or_liner_selected"] = False
    scene["positive_deployed_lock_defined"] = False
    scene["motor_or_gearbox_selected"] = False
    scene["loaded_motion_authorized"] = False
    scene["vehicle_lifting_authorized"] = False
    scene["manufacturing_release_authorized"] = False

    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_RENDER.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    # Render the front-left pivot module at the raised pose; keep only nearby wheel,
    # rail and the complete guide mast visible in the output image.
    scene.frame_set(11)
    bpy.context.view_layer.update()
    target_names = {
        "HOLLOW_SIDE_RAIL | Front | LEFT",
        "MECANUM_SIDE_PLATE | Front | front_left | LEFT",
        "MECANUM_SIDE_PLATE | Front | front_left | RIGHT",
        "MECANUM_HOLLOW_HUB_SLEEVE | Front | front_left",
        "CONTINUOUS_OUTPUT_SHAFT | Front | 8",
    }
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            obj.hide_render = True
    for name in target_names:
        obj = bpy.data.objects.get(name)
        if obj:
            obj.hide_render = False
    front_left_record = next(item for item in module_records if item["robot"] == "Front" and item["sx"] == -1 and item["sy"] == +1)
    for name in (front_left_record["base_plate"], front_left_record["internal_anchor_plate"], front_left_record["lead_screw"], front_left_record["moving_yoke"], *front_left_record["guide_rods"], *front_left_record["stop_collars"]):
        obj = bpy.data.objects[name]
        obj.hide_render = False
    # The yoke/web is attached to the arm support point; show the nearest beam root too.
    beam = bpy.data.objects.get("Front_Arm_-1_1_RAISED_PATH_beam")
    if beam:
        beam.hide_render = False
    target = Vector((-1152.0, 124.0, 90.0)) * MM
    bpy.ops.object.camera_add(location=target + Vector((0.16, 0.22, 0.16)))
    camera = bpy.context.object
    camera.name = "PIVOT_ELEVATOR_GUIDE_STUDY_CAMERA"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.25
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = False
    scene.display.shading.background_type = "WORLD"
    scene.world.color = (0.035, 0.045, 0.06)
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUTPUT_RENDER)
    bpy.ops.render.render(write_still=True)

    # Restore normal viewport/render visibility for the saved study scene.
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.get("study_status") == "PIVOT_ELEVATOR_GUIDE_PACKAGING_STUDY_ONLY_NOT_RELEASED":
            obj.hide_render = False
    for name in target_names:
        obj = bpy.data.objects.get(name)
        if obj:
            obj.hide_render = False
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "case": "compact_v2_mecanum_pivot_elevator_guide_study_v1",
        "status": "TWIN_GUIDE_CARRIAGE_GEOMETRY_BUILT_PENDING_INDEPENDENT_REOPEN_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "output_scene_sha256": sha256(OUTPUT_SCENE),
        "output_render": str(OUTPUT_RENDER.relative_to(ROOT)),
        "units": "mm",
        "design_scenario": {
            "pivot_lift_stroke_mm": 47.0,
            "internal_anchor_plate_centre_z_mm": INNER_ANCHOR_CENTRE_Z_MM,
            "fixed_base_plate_centre_z_mm": BASE_PLATE_CENTRE_Z_MM,
            "guide_rod_diameter_mm": GUIDE_DIAMETER_MM,
            "guide_rod_spacing_mm": GUIDE_SPACING_MM,
            "guide_rod_length_mm": ROD_LENGTH_MM,
            "guide_rod_z_range_mm": [ROD_Z_MIN_MM, ROD_Z_MAX_MM],
            "yoke_bore_diameter_mm": GUIDE_HOLE_MOVING_MM,
            "nominal_guide_radial_clearance_mm": GUIDE_RADIAL_CLEARANCE_MM,
            "lead_screw_diameter_mm": SCREW_DIAMETER_MM,
            "lead_screw_z_range_mm": [ROD_Z_MIN_MM, ROD_Z_MAX_MM],
            "nut_bore_diameter_mm": SCREW_HOLE_MOVING_MM,
            "nominal_nut_radial_clearance_mm": SCREW_RADIAL_CLEARANCE_MM,
            "base_plate_dimensions_mm": BASE_PLATE_DIMS_MM,
            "internal_anchor_plate_dimensions_mm": INNER_ANCHOR_DIMS_MM,
            "carriage_plate_dimensions_mm": CARRIAGE_PLATE_DIMS_MM,
            "guide_boss_dimensions_mm": GUIDE_BOSS_DIMS_MM,
            "nut_boss_dimensions_mm": NUT_BOSS_DIMS_MM,
            "riser_web_dimensions_mm": RISER_WEB_DIMS_MM,
            "riser_web_rail_slot_mm": [16.0, 24.0],
            "lead_screw_offset_from_pivot_mm": SCREW_OFFSET_MM,
            "upper_stop_collar_position_z_mm": UPPER_STOP_CENTRE_Z_MM,
            "lower_stop_collar_position_z_mm": LOWER_STOP_CENTRE_Z_MM,
        },
        "system": {
            "robots": 2,
            "pivot_modules": len(module_records),
            "fixed_base_plates": len([obj for obj in fixed_objects if obj.get("topology_role") == "FIXED_GUIDE_MAST_BASE_PLATE_PROXY"]),
            "internal_anchor_plates": len([obj for obj in fixed_objects if obj.get("topology_role") == "INTERNAL_GUIDE_MAST_ANCHOR_PLATE_PROXY"]),
            "guide_rods": len([obj for obj in fixed_objects if obj.get("topology_role") == "FIXED_VERTICAL_GUIDE_ROD_PROXY"]),
            "lead_screws": len([obj for obj in fixed_objects if obj.get("topology_role") == "VERTICAL_LEAD_SCREW_PROXY_NO_THREAD_OR_DRIVE"]),
            "travel_stop_collars": len([obj for obj in fixed_objects if obj.get("topology_role") == "AXIAL_TRAVEL_STOP_COLLAR_PROXY"]),
            "moving_yokes": len(moving_yokes),
            "modules": module_records,
        },
        "limitations": [
            "The 112x34mm plates, Ø12 guide rods at 68mm spacing, Ø12 lead-screw proxy and 0.3mm radial clearances are packaging assumptions, not load-selected dimensions.",
            "The carriage yoke is a monolithic Boolean proxy; no material, heat treatment, machining tolerance, surface finish, lubrication or wear pair is selected.",
            "The guide rods are supported by plates at z=60 and z=68 and project from z=58 to z=139; no rod strength, buckling, bending, anchor weld or fastener calculation is performed.",
            "The M12 lead-screw proxy has no thread, nut supplier, pitch, efficiency, motor, reducer, thrust bearings, end support, brake or anti-backdrive device.",
            "The stop collars are geometric travel stops but are not retained to the guide rods; they are not positive deployed-position load locks.",
            "The riser web passes through a 16x24mm slot in the rail roof and base plate. Slot reinforcement, stress concentration, water sealing and cable routing are unaddressed.",
            "The yaw bearing and its load path between the moving web and arm beam are not defined; the original pivot remains a kinematic datum.",
            "No measured arm or vehicle loads, sidewall contact forces, stability, FEA, fatigue, physical test, loaded motion, vehicle lifting or manufacturing release is established.",
        ],
        "authorizations": {
            "guide_rod_size_selected": False,
            "guide_liner_or_bearing_selected": False,
            "lead_screw_and_drive_selected": False,
            "yaw_bearing_selected": False,
            "rail_slot_reinforcement_approved": False,
            "guide_rod_anchor_joint_approved": False,
            "positive_deployed_lock_approved": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output_scene": str(OUTPUT_SCENE),
        "report": str(OUTPUT_REPORT),
        "render": str(OUTPUT_RENDER),
        "pivot_modules": len(module_records),
        "guide_rods": report["system"]["guide_rods"],
        "lead_screws": report["system"]["lead_screws"],
        "moving_yokes": report["system"]["moving_yokes"],
    }, indent=2))


if __name__ == "__main__":
    main()
