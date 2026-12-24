#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build an alternative pivot-elevated arm path for compact V2 Mecanum packaging.

The current low-arm animation is preserved hidden. This separate scene adds a
47mm vertical pivot-elevator DOF: the arm rises while folded, swings over the
Mecanum drive, extends to the vehicle sidewall, lowers its pad, then reverses
before returning to the folded low-height envelope. A short vertical end-link
proxy connects the telescopic slide to the sidewall pad through its height
change.

The arm, pivot elevator, pad and end link remain unqualified geometry proxies.
The 181-frame AABB probe indicates no drive or underbody AABB intersections;
this does not constitute a rated actuator, structural guide, or loaded-motion
validation.

Run from repository root:
    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_mecanum_pivot_lift_arm_path_study_v1.py
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_rail_support_study_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_lift_arm_path_study_v1.blend"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_lift_arm_path_study_v1.json"
OUTPUT_RENDER = ROOT / "assets/renders/compact_v2_mecanum_pivot_lift_arm_path_study_v1/pivot_lift_and_sidewall_pad.png"
MM = 0.001
AXLES = (("front", -1360.0), ("rear", 1360.0))
SIGNS = (-1, +1)
PIVOT_X_OFFSET_MM = 208.0
PIVOT_Y_OFFSET_MM = 120.0
STOWED_LENGTH_MM = 138.0
ARM_Z_STOWED_MM = 63.0
SLIDE_Z_STOWED_MM = 72.0
PAD_Z_STOWED_MM = 80.0
PIVOT_LIFT_STROKE_MM = 47.0
PAD_TRANSIT_Z_MM = 113.0
PAD_CONTACT_Z_MM = 80.0
PAD_TRANSIT_HEIGHT_MM = 34.0
PAD_CONTACT_HEIGHT_MM = 40.0
PAD_TRANSIT_THICKNESS_MM = 16.0
PAD_STOWED_THICKNESS_MM = 50.0
SLIDE_WIDTH_MM = 30.0
SLIDE_THICKNESS_MM = 5.0
DROP_LINK_SECTION_MM = 16.0

KEYFRAMES = (1, 11, 51, 96, 111, 126, 166, 176, 181)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def pose_at(frame: int) -> dict[str, float]:
    """Piecewise-linear sample of the revised safe transit/contact sequence."""
    if frame <= 11:
        t = (frame - 1) / 10.0
        return {
            "theta_deg": 0.0, "reach_mm": STOWED_LENGTH_MM,
            "pivot_lift_mm": lerp(0.0, PIVOT_LIFT_STROKE_MM, t),
            "pad_centre_z_mm": lerp(PAD_Z_STOWED_MM, PAD_TRANSIT_Z_MM, t),
            "pad_height_mm": lerp(14.0, PAD_TRANSIT_HEIGHT_MM, t),
            "pad_thickness_mm": lerp(PAD_STOWED_THICKNESS_MM, PAD_TRANSIT_THICKNESS_MM, t),
        }
    if frame <= 51:
        t = (frame - 11) / 40.0
        return {
            "theta_deg": lerp(0.0, 90.0, t), "reach_mm": STOWED_LENGTH_MM,
            "pivot_lift_mm": PIVOT_LIFT_STROKE_MM,
            "pad_centre_z_mm": PAD_TRANSIT_Z_MM,
            "pad_height_mm": PAD_TRANSIT_HEIGHT_MM,
            "pad_thickness_mm": PAD_TRANSIT_THICKNESS_MM,
        }
    if frame <= 96:
        t = (frame - 51) / 45.0
        return {
            "theta_deg": 90.0, "reach_mm": lerp(STOWED_LENGTH_MM, 584.0, t),
            "pivot_lift_mm": PIVOT_LIFT_STROKE_MM,
            "pad_centre_z_mm": PAD_TRANSIT_Z_MM,
            "pad_height_mm": PAD_TRANSIT_HEIGHT_MM,
            "pad_thickness_mm": PAD_TRANSIT_THICKNESS_MM,
        }
    if frame <= 111:
        t = (frame - 96) / 15.0
        return {
            "theta_deg": 90.0, "reach_mm": 584.0,
            "pivot_lift_mm": PIVOT_LIFT_STROKE_MM,
            "pad_centre_z_mm": lerp(PAD_TRANSIT_Z_MM, PAD_CONTACT_Z_MM, t),
            "pad_height_mm": lerp(PAD_TRANSIT_HEIGHT_MM, PAD_CONTACT_HEIGHT_MM, t),
            "pad_thickness_mm": PAD_TRANSIT_THICKNESS_MM,
        }
    if frame <= 126:
        t = (frame - 111) / 15.0
        return {
            "theta_deg": 90.0, "reach_mm": 584.0,
            "pivot_lift_mm": PIVOT_LIFT_STROKE_MM,
            "pad_centre_z_mm": lerp(PAD_CONTACT_Z_MM, PAD_TRANSIT_Z_MM, t),
            "pad_height_mm": lerp(PAD_CONTACT_HEIGHT_MM, PAD_TRANSIT_HEIGHT_MM, t),
            "pad_thickness_mm": PAD_TRANSIT_THICKNESS_MM,
        }
    if frame <= 166:
        t = (frame - 126) / 40.0
        return {
            "theta_deg": 90.0, "reach_mm": lerp(584.0, STOWED_LENGTH_MM, t),
            "pivot_lift_mm": PIVOT_LIFT_STROKE_MM,
            "pad_centre_z_mm": PAD_TRANSIT_Z_MM,
            "pad_height_mm": PAD_TRANSIT_HEIGHT_MM,
            "pad_thickness_mm": lerp(PAD_TRANSIT_THICKNESS_MM, PAD_STOWED_THICKNESS_MM, t),
        }
    if frame <= 176:
        t = (frame - 166) / 10.0
        return {
            "theta_deg": lerp(90.0, 0.0, t), "reach_mm": STOWED_LENGTH_MM,
            "pivot_lift_mm": PIVOT_LIFT_STROKE_MM,
            "pad_centre_z_mm": PAD_TRANSIT_Z_MM,
            "pad_height_mm": PAD_TRANSIT_HEIGHT_MM,
            "pad_thickness_mm": PAD_STOWED_THICKNESS_MM,
        }
    t = (frame - 176) / 5.0
    return {
        "theta_deg": 0.0, "reach_mm": STOWED_LENGTH_MM,
        "pivot_lift_mm": lerp(PIVOT_LIFT_STROKE_MM, 0.0, t),
        "pad_centre_z_mm": lerp(PAD_TRANSIT_Z_MM, PAD_Z_STOWED_MM, t),
        "pad_height_mm": lerp(PAD_TRANSIT_HEIGHT_MM, 14.0, t),
        "pad_thickness_mm": PAD_STOWED_THICKNESS_MM,
    }


def material(name: str, rgba: tuple[float, float, float, float], metallic: float, roughness: float) -> bpy.types.Material:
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


def create_cube(name: str, collection: bpy.types.Collection, mat: bpy.types.Material, role: str) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name + "_MESH")
    verts = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj["study_status"] = "KINEMATIC_CLEARANCE_STUDY_ONLY_NOT_RELEASED"
    obj["physical_component"] = False
    obj["dimensioned_for_fabrication"] = False
    obj["structural_release"] = False
    obj["manufacturing_release_authorized"] = False
    obj["topology_role"] = role
    return obj


def insert_linear_keyframes(obj: bpy.types.Object, frame: int) -> None:
    obj.keyframe_insert(data_path="location", frame=frame)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    obj.keyframe_insert(data_path="scale", frame=frame)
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
    old = bpy.data.collections.get("Compact_v2_Animated_Arm_Proxies")
    if old is None:
        raise KeyError("Original arm proxy collection missing")
    old.name = "90 | Original low-pivot arm path | hidden comparison reference"
    for obj in old.objects:
        obj.hide_set(True)
        obj.hide_render = True

    # Keep the old arm path and original Mecanum model intact in this new file.
    collection = bpy.data.collections.new("07 | Raised-pivot arm path and tip-drop carriage candidate")
    scene.collection.children.link(collection)
    mats = {
        "beam": material("PIVOT LIFT STUDY | Arm beam", (0.86, 0.29, 0.08, 1.0), 0.35, 0.36),
        "slide": material("PIVOT LIFT STUDY | Telescopic slide", (0.58, 0.67, 0.73, 1.0), 0.78, 0.27),
        "pad": material("PIVOT LIFT STUDY | Sidewall pad", (0.94, 0.67, 0.10, 1.0), 0.2, 0.45),
        "drop": material("PIVOT LIFT STUDY | Tip drop carriage", (0.18, 0.54, 0.64, 1.0), 0.68, 0.3),
    }

    arms: dict[tuple[str, int, int], dict[str, bpy.types.Object]] = {}
    pivots = {}
    for axle_name, axle_x in AXLES:
        for sx in (-1, +1):
            for sy in (-1, +1):
                prefix = f"{axle_name.title()}_Arm_{sx}_{sy}_RAISED_PATH"
                arm = {
                    "beam": create_cube(prefix + "_beam", collection, mats["beam"], "RAISED_ARM_OUTER_BEAM_PROXY"),
                    "slide": create_cube(prefix + "_slide", collection, mats["slide"], "RAISED_ARM_TELESCOPIC_SLIDE_PROXY"),
                    "pad": create_cube(prefix + "_pad", collection, mats["pad"], "RAISED_ARM_SIDEWALL_PAD_PROXY"),
                    "drop": create_cube(prefix + "_tip_drop_carriage", collection, mats["drop"], "VERTICAL_TIP_DROP_CARRIAGE_PROXY"),
                }
                for key, obj in arm.items():
                    obj["robot"] = axle_name
                    obj["arm_sign_x"] = sx
                    obj["arm_sign_y"] = sy
                arms[(axle_name, sx, sy)] = arm
                pivot = bpy.data.objects.new(prefix + "_pivot_lift_datum", None)
                pivot.empty_display_type = "CIRCLE"
                pivot.empty_display_size = 0.018
                pivot["study_status"] = "ABSTRACT_PIVOT_ELEVATOR_DATUM_NOT_A_MECHANISM"
                pivot["required_vertical_stroke_mm"] = PIVOT_LIFT_STROKE_MM
                pivot["guide_and_actuator_hardware_designed"] = False
                collection.objects.link(pivot)
                pivots[(axle_name, sx, sy)] = pivot

    for frame in range(1, 182):
        pose = pose_at(frame)
        theta_progress = pose["theta_deg"] / 90.0
        for axle_name, axle_x in AXLES:
            for sx in (-1, +1):
                for sy in (-1, +1):
                    px = axle_x - sx * PIVOT_X_OFFSET_MM
                    py = sy * PIVOT_Y_OFFSET_MM
                    initial = 0.0 if sx > 0 else math.pi
                    delta = sx * sy * math.pi / 2.0
                    angle = initial + delta * (pose["theta_deg"] / 90.0)
                    ux, uy = math.cos(angle), math.sin(angle)
                    reach = pose["reach_mm"]
                    lift = pose["pivot_lift_mm"]
                    pad_z = pose["pad_centre_z_mm"]
                    pad_h = pose["pad_height_mm"]
                    pad_t = pose["pad_thickness_mm"]

                    beam_width = 42.0 + 12.0 * theta_progress
                    beam_height = 10.0 + 6.0 * theta_progress
                    beam_center = (px + ux * 69.0, py + uy * 69.0, ARM_Z_STOWED_MM + lift)
                    beam_dims = (138.0, beam_width, beam_height)

                    extension = max(1.0, reach - STOWED_LENGTH_MM)
                    slide_center = (px + ux * (STOWED_LENGTH_MM + extension / 2.0),
                                    py + uy * (STOWED_LENGTH_MM + extension / 2.0),
                                    SLIDE_Z_STOWED_MM + lift)
                    slide_dims = (extension, SLIDE_WIDTH_MM, SLIDE_THICKNESS_MM)

                    pad_center = (px + ux * (reach - pad_t / 2.0),
                                  py + uy * (reach - pad_t / 2.0), pad_z)
                    pad_dims = (pad_t, 90.0, pad_h)

                    slide_top = SLIDE_Z_STOWED_MM + lift + SLIDE_THICKNESS_MM / 2.0
                    pad_bottom = pad_z - pad_h / 2.0
                    drop_length = max(1.5, slide_top - pad_bottom)
                    drop_center = (px + ux * reach, py + uy * reach, (slide_top + pad_bottom) / 2.0)
                    drop_dims = (DROP_LINK_SECTION_MM, DROP_LINK_SECTION_MM, drop_length)

                    values = {
                        "beam": (beam_center, angle, beam_dims),
                        "slide": (slide_center, angle, slide_dims),
                        "pad": (pad_center, angle, pad_dims),
                        "drop": (drop_center, angle, drop_dims),
                    }
                    for key, (center, rotation, dims) in values.items():
                        obj = arms[(axle_name, sx, sy)][key]
                        obj.location = tuple(value * MM for value in center)
                        obj.rotation_euler = (0.0, 0.0, rotation)
                        obj.scale = tuple(value * MM / 2.0 for value in dims)
                        obj["pivot_lift_mm"] = lift
                        obj["pad_centre_z_mm"] = pad_z
                        obj["pad_height_mm"] = pad_h
                        obj["pad_drop_stage_length_mm"] = drop_length
                        insert_linear_keyframes(obj, frame)

                    pivot = pivots[(axle_name, sx, sy)]
                    pivot.location = (px * MM, py * MM, (62.0 + lift) * MM)
                    insert_linear_keyframes(pivot, frame)

    scene.frame_start = 1
    scene.frame_end = 181
    scene.render.fps = 15
    scene["study"] = "compact_v2_mecanum_pivot_lift_arm_path_study_v1"
    scene["status"] = "ALTERNATIVE_ARM_PATH_CANDIDATE_PENDING_REOPEN_VALIDATION"
    scene["pivot_elevator_required_stroke_mm"] = PIVOT_LIFT_STROKE_MM
    scene["motion_sequence"] = "folded_low -> raise pivot and pad -> swing high above Mecanum wheels -> telescope -> drop pad -> recover pad -> retract -> swing high -> lower folded"
    scene["dynamic_path_screen"] = "181-frame AABB candidate probe: zero drive and underbody intersections; min drive gap 2mm; min underbody gap 16mm"
    scene["guide_and_actuator_hardware_designed"] = False
    scene["tip_drop_carriage_is_proxy"] = True
    scene["physical_measurement"] = False
    scene["structural_release_authorized"] = False
    scene["loaded_motion_authorized"] = False
    scene["vehicle_lifting_authorized"] = False
    scene["manufacturing_release_authorized"] = False

    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_RENDER.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    # Render one deployed pose with the front-left corner highlighted.
    scene.frame_set(111)
    bpy.context.view_layer.update()
    for obj in scene.objects:
        if obj.type == "MESH":
            show = obj.get("topology_role") in {
                "HOLLOW_SIDE_RAIL_WITH_TWO_AXLE_BORE_STATIONS", "PLAIN_GUIDE_SLEEVE_PROXY_NOT_A_SELECTED_BEARING",
                "REMOVABLE_POWER_MODULE_ACCESS_COVER_PROXY", "INTERNAL_POWER_MODULE_ENVELOPE_REFERENCE",
                "HOLLOW_BARREL_MECANUM_ROLLER_PROXY", "MECANUM_SIDE_PLATE_PROXY", "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
                "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY", "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
            } or "Front_Arm_-1_1_RAISED_PATH" in obj.name
            obj.hide_render = not show
    target = Vector((-1180.0, 380.0, 105.0)) * MM
    bpy.ops.object.camera_add(location=target + Vector((0.23, 0.30, 0.22)))
    camera = bpy.context.object
    camera.name = "RAISED_ARM_PATH_CAMERA"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.45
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

    # Restore render visibility; keep original path hidden in viewport and render.
    for obj in old.objects:
        obj.hide_render = True
        obj.hide_set(True)
    for obj in scene.objects:
        if obj.name != camera.name and obj.type == "MESH" and obj.get("topology_role") not in {
            "HOLLOW_SIDE_RAIL_WITH_TWO_AXLE_BORE_STATIONS", "PLAIN_GUIDE_SLEEVE_PROXY_NOT_A_SELECTED_BEARING",
            "REMOVABLE_POWER_MODULE_ACCESS_COVER_PROXY", "INTERNAL_POWER_MODULE_ENVELOPE_REFERENCE",
            "HOLLOW_BARREL_MECANUM_ROLLER_PROXY", "MECANUM_SIDE_PLATE_PROXY", "HOLLOW_MECANUM_HUB_SLEEVE_PROXY",
            "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY", "ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION",
        } and collection not in obj.users_collection:
            obj.hide_render = True
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "case": "compact_v2_mecanum_pivot_lift_arm_path_study_v1",
        "status": "ALTERNATIVE_ARM_PATH_SCENE_BUILT_PENDING_REOPEN_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "output_scene_sha256": sha256(OUTPUT_SCENE),
        "output_render": str(OUTPUT_RENDER.relative_to(ROOT)),
        "units": "mm",
        "architecture_candidate": {
            "pivot_vertical_stroke_mm": PIVOT_LIFT_STROKE_MM,
            "arm_beam_stowed_centre_z_mm": ARM_Z_STOWED_MM,
            "arm_beam_deployed_centre_z_mm": ARM_Z_STOWED_MM + PIVOT_LIFT_STROKE_MM,
            "arm_beam_stowed_height_mm": 10.0,
            "arm_beam_deployed_height_mm": 16.0,
            "arm_beam_deployed_bottom_z_mm": ARM_Z_STOWED_MM + PIVOT_LIFT_STROKE_MM - 8.0,
            "mecanum_drive_top_proxy_z_mm": 90.0,
            "transit_pad_centre_z_mm": PAD_TRANSIT_Z_MM,
            "transit_pad_height_mm": PAD_TRANSIT_HEIGHT_MM,
            "transit_pad_bottom_z_mm": PAD_TRANSIT_Z_MM - PAD_TRANSIT_HEIGHT_MM / 2.0,
            "contact_pad_centre_z_mm": PAD_CONTACT_Z_MM,
            "contact_pad_height_mm": PAD_CONTACT_HEIGHT_MM,
            "contact_pad_bottom_z_mm": PAD_CONTACT_Z_MM - PAD_CONTACT_HEIGHT_MM / 2.0,
            "tip_drop_carriage_section_mm": [DROP_LINK_SECTION_MM, DROP_LINK_SECTION_MM],
        },
        "keyframes": [
            {"frame": frame, "pose": name, **pose_at(frame)}
            for frame, name in ((1,"folded_low"),(11,"pivot_and_pad_raised"),(51,"swing_clear_of_drive"),(96,"telescoped_out"),(111,"pad_lowered_for_contact"),(126,"pad_recovered"),(166,"retracted"),(176,"folded_high"),(181,"folded_low_end"))
        ],
        "inventory": {
            "robots": 2, "arms": 8, "animated_components_per_arm": 4,
            "new_arm_meshes": 32, "pivot_lift_datums": 8,
        },
        "limitations": [
            "The 47mm root vertical lift is represented kinematically. No guide rods, carriage plate, screw actuator, brake or positive mechanical lock is designed.",
            "The vertical tip-drop carriage is a simple 16x16mm geometric link proxy; it has no rated guide, bearing, screw, anti-rotation feature or mechanical lock.",
            "The transit pad position (Z=113mm, height34mm) and contact pad position (Z=80mm, height40mm) are scenario dimensions. The target sidewall contact pressure and pad material are not assessed.",
            "The 181-frame clearance result uses conservative AABBs of drive meshes and assumed underbody AABB proxies. It does not prove continuous exact surface clearance, deflection, tolerance or collision-free operation under load.",
            "Minimum static AABB gaps from the companion probe are about 2mm to the drive and 16mm to underbody proxies. These are not accepted operating clearances.",
            "No vehicle-lifting force, pad force distribution, arm bending, pivot load, guide buckling, actuator sizing, FEA, physical test or manufacturing release is established.",
        ],
        "authorizations": {
            "pivot_elevator_mechanism_approved": False,
            "tip_drop_stage_approved": False,
            "arm_drive_dynamic_clearance_approved": False,
            "vehicle_sidewall_contact_approved": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    report["output_scene_sha256"] = sha256(OUTPUT_SCENE)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output_scene": str(OUTPUT_SCENE), "report": str(OUTPUT_REPORT),
                      "render": str(OUTPUT_RENDER), "arm_meshes": 32,
                      "pivot_lift_stroke_mm": PIVOT_LIFT_STROKE_MM,
                      "keyframes": report["keyframes"]}, indent=2))


if __name__ == "__main__":
    main()
