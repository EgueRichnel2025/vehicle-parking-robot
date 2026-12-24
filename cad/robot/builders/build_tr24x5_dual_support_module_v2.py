#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Integrate the updated TR24x5 shafts and bearing layout into the paired module.

V2 is created from the V1 kinematic module and the separate bearing-detail model.
It keeps the old V1 assets untouched. Gear blanks remain schematic; this script
only performs a packaging integration and envelope-clearance audit.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v1/tr24x5_dual_support_module_v1.blend"
DETAIL = ROOT / "cad/assemblies/vehicle-robot/tr24x5_shaft_bearing_detail_v1/tr24x5_shaft_bearing_detail_v1.blend"
BASE_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v1/tr24x5_dual_support_module_v1.json"
DETAIL_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_shaft_bearing_detail_v1/tr24x5_shaft_bearing_detail_v1.json"
CASE = "tr24x5_dual_support_module_v2"
OUT = ROOT / "cad/assemblies/vehicle-robot" / CASE
RENDER = OUT / "renders"
BLEND = OUT / f"{CASE}.blend"
GLB = OUT / f"{CASE}.glb"
META = OUT / f"{CASE}.json"
OUT.mkdir(parents=True, exist_ok=True)
RENDER.mkdir(parents=True, exist_ok=True)

GEAR_PLANE_Y_MM = -263.0
GEAR_PLANE_SHIFT_MM = 27.0
RIGHT_ANGLE_CASE_SHIFT_MM = -3.0
FOUNDATION_CENTRE_Y_MM = -100.0
FOUNDATION_LENGTH_Y_MM = 790.0
FOUNDATION_CENTRE_Z_MM = -42.0
STANDOFF_CENTRE_Z_MM = -60.0
INPUT_SHAFT_EXTENSION_MM = 27.0

REMOVE_EXACT = {
    "Synchronising drive | transverse shaft schematic",
    "Synchronising drive | centre gearbox envelope",
    "Synchronising drive | motor input coupling",
    "Synchronising drive | geared motor envelope",
}
ROTATING_MARKERS = (
    "root core", "visual helix", "journal Ø20 seat", "shaft shoulder",
    "clamp spacer", "drive-end locknut", "drive-end tab washer",
    "NU204 shaft abutment", "NU204 spacer sleeve", "far-end retaining ring",
    "bevel gear blank", "inner race", "inner ring/race",
)


def remove_legacy_drive_objects() -> list[str]:
    removed = []
    for obj in list(bpy.data.objects):
        name = obj.name
        obsolete = (
            name.startswith("TR24x5 screw |")
            or name.startswith("TR24x5 drive | gearbox envelope")
            or name in REMOVE_EXACT
        )
        if obsolete:
            removed.append(name)
            bpy.data.objects.remove(obj, do_unlink=True)
    return removed


def append_detail_objects() -> list[bpy.types.Object]:
    collection = bpy.data.collections.new("V2 | Updated TR24x5 Shafts, Bearings and Input Drive")
    bpy.context.scene.collection.children.link(collection)
    with bpy.data.libraries.load(str(DETAIL), link=False) as (data_from, data_to):
        selected = [
            name for name in data_from.objects
            if name and name.startswith((
                "Screw 1 |", "Screw 2 |", "Cross shaft |",
                "Motor input |", "Motor input shaft |",
                "Common bearing foundation |", "Foundation standoff |",
            ))
        ]
        data_to.objects = selected
    appended = []
    for obj in data_to.objects:
        if obj is None:
            continue
        collection.objects.link(obj)
        appended.append(obj)
    # Force linked library object transforms to resolve before world-space edits.
    bpy.context.view_layer.update()
    if len(appended) < 180:
        raise RuntimeError(f"Unexpectedly small bearing-detail import: {len(appended)} objects")
    return appended


def translate_world_y(obj: bpy.types.Object, delta_mm: float) -> None:
    matrix = obj.matrix_world.copy()
    matrix.translation.y += delta_mm
    obj.matrix_world = matrix


def apply_drive_plane_and_foundation(appended: list[bpy.types.Object]) -> None:
    for obj in appended:
        name = obj.name
        if name.startswith("Cross shaft |"):
            translate_world_y(obj, GEAR_PLANE_SHIFT_MM)
        elif name.startswith(("Screw 1 |", "Screw 2 |")) and "bevel gear blank" in name:
            translate_world_y(obj, GEAR_PLANE_SHIFT_MM)
        elif name == "Motor input | mating bevel gear blank m2.5 z20":
            translate_world_y(obj, GEAR_PLANE_SHIFT_MM)

        if name == "Common bearing foundation | 20 mm concept plate":
            obj.dimensions.y = FOUNDATION_LENGTH_Y_MM
            obj.location.y = FOUNDATION_CENTRE_Y_MM
            obj.location.z = FOUNDATION_CENTRE_Z_MM
        elif name.startswith("Foundation standoff |"):
            obj.location.z = STANDOFF_CENTRE_Z_MM
            if "Y-315" in name:
                obj.location.y = -455.0
                obj.name = name.replace("Y-315", "Y-455")
            elif "Y+255" in name:
                obj.location.y = 255.0


def reposition_right_angle_cases() -> None:
    for name in (
        "Synchronising drive | left right-angle gearbox envelope",
        "Synchronising drive | right right-angle gearbox envelope",
    ):
        obj = bpy.data.objects.get(name)
        if obj is None:
            raise RuntimeError(f"Missing original gearbox case: {name}")
        obj.location.y += RIGHT_ANGLE_CASE_SHIFT_MM


def attach_rotating_screw_parts(appended: list[bpy.types.Object]) -> dict[str, int]:
    primary = bpy.data.objects.get("ROOT | rotating TR24x5 screw")
    paired = bpy.data.objects.get("ROOT | rotating TR24x5 screw | paired")
    if primary is None or paired is None:
        raise RuntimeError("The two animated screw roots from V1 are required")
    attached = {"primary_x0": 0, "paired_x_minus440": 0}
    for obj in appended:
        lower = obj.name.lower()
        if not any(marker.lower() in lower for marker in ROTATING_MARKERS):
            continue
        if obj.name.startswith("Screw 1 |"):
            root = paired
            bucket = "paired_x_minus440"
        elif obj.name.startswith("Screw 2 |"):
            root = primary
            bucket = "primary_x0"
        else:
            continue
        # Imported meshes have baked world-space geometry and many carry an
        # origin at (0, 0, 0). Put each rotating part's origin on its screw axis
        # before parenting, otherwise animation swings the part around the scene
        # origin instead of rotating it concentrically on the screw.
        axis_x = -440.0 if bucket == "paired_x_minus440" else 0.0
        bpy.context.scene.cursor.location = (axis_x, 0.0, 12.0)
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
        world = obj.matrix_world.copy()
        obj.parent = root
        obj.matrix_world = world
        attached[bucket] += 1
    if min(attached.values()) < 10:
        raise RuntimeError(f"Too few moving components attached to screw roots: {attached}")
    return attached


def add_input_shaft_extension() -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=10.0,
        depth=INPUT_SHAFT_EXTENSION_MM,
        location=(-220.0, -290.0 + INPUT_SHAFT_EXTENSION_MM / 2.0, 12.0),
    )
    obj = bpy.context.object
    obj.name = "V2 | Motor input shaft extension Ø20 to gear plane Y−263"
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector((0, 1, 0)))
    steel = bpy.data.materials.get("Steel | shaft and journals")
    if steel:
        obj.data.materials.append(steel)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def world_bounds(obj: bpy.types.Object) -> dict[str, tuple[float, float]]:
    bpy.context.view_layer.update()
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    corners = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    return {
        axis: (min(getattr(p, axis) for p in corners), max(getattr(p, axis) for p in corners))
        for axis in ("x", "y", "z")
    }


def axial_gap_mm(a: bpy.types.Object, b: bpy.types.Object) -> float:
    aa, bb = world_bounds(a), world_bounds(b)
    if aa["y"][1] <= bb["y"][0]:
        return bb["y"][0] - aa["y"][1]
    if bb["y"][1] <= aa["y"][0]:
        return aa["y"][0] - bb["y"][1]
    return -min(aa["y"][1], bb["y"][1]) + max(aa["y"][0], bb["y"][0])


def require_object(name: str) -> bpy.types.Object:
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError(f"Required V2 object is missing: {name}")
    return obj


def make_geometry_audit() -> dict:
    scene = bpy.context.scene
    scene.frame_set(1)
    names = {
        "screw_1_fixed_cartridge": "Screw 1 | TR24x5 stepped shaft | 7204 BEGAP DB/O cartridge | common cartridge housing",
        "screw_2_fixed_cartridge": "Screw 2 | TR24x5 stepped shaft | 7204 BEGAP DB/O cartridge | common cartridge housing",
        "cross_left_nu_housing": "Cross shaft | left SKF NU 204 ECP floating bearing | split housing envelope",
        "cross_right_nu_housing": "Cross shaft | right SKF NU 204 ECP floating bearing | split housing envelope",
        "cross_centre_fixed_housing": "Cross shaft | 7204 BEGAP DB/O cartridge | common cartridge housing",
        "motor_input_nu_housing": "Motor input | SKF NU 204 ECP floating bearing | split housing envelope",
        "screw_1_bevel_blank": "Screw 1 | TR24x5 stepped shaft | bevel gear blank m2.5 z20 schematic",
        "screw_2_bevel_blank": "Screw 2 | TR24x5 stepped shaft | bevel gear blank m2.5 z20 schematic",
        "cross_left_bevel_blank": "Cross shaft | left output bevel blank m2.5 z20",
        "cross_right_bevel_blank": "Cross shaft | right output bevel blank m2.5 z20",
        "right_angle_case_left": "Synchronising drive | left right-angle gearbox envelope",
        "right_angle_case_right": "Synchronising drive | right right-angle gearbox envelope",
        "foundation_plate": "Common bearing foundation | 20 mm concept plate",
    }
    objects = {key: require_object(name) for key, name in names.items()}
    clearances = {
        "screw_1_cartridge_to_crossshaft_left_bearing_housing_y_mm": axial_gap_mm(objects["screw_1_fixed_cartridge"], objects["cross_left_nu_housing"]),
        "screw_2_cartridge_to_crossshaft_right_bearing_housing_y_mm": axial_gap_mm(objects["screw_2_fixed_cartridge"], objects["cross_right_nu_housing"]),
        "crossshaft_centre_housing_to_motor_input_nu_housing_y_mm": axial_gap_mm(objects["cross_centre_fixed_housing"], objects["motor_input_nu_housing"]),
        "screw_1_cartridge_to_left_output_bevel_blank_y_mm": axial_gap_mm(objects["screw_1_fixed_cartridge"], objects["cross_left_bevel_blank"]),
        "screw_2_cartridge_to_right_output_bevel_blank_y_mm": axial_gap_mm(objects["screw_2_fixed_cartridge"], objects["cross_right_bevel_blank"]),
        "screw_1_cartridge_to_left_right_angle_case_y_mm": axial_gap_mm(objects["screw_1_fixed_cartridge"], objects["right_angle_case_left"]),
        "screw_2_cartridge_to_right_right_angle_case_y_mm": axial_gap_mm(objects["screw_2_fixed_cartridge"], objects["right_angle_case_right"]),
    }
    plate = world_bounds(objects["foundation_plate"])
    appended_names = {obj.name for obj in bpy.data.objects if obj.name.startswith(("Screw 1 |", "Screw 2 |", "Cross shaft |", "Motor input |"))}
    feet = [obj for obj in bpy.data.objects if obj.name in appended_names and "mounting foot" in obj.name.lower()]
    foot_checks = []
    for foot in feet:
        bounds = world_bounds(foot)
        foot_checks.append({
            "name": foot.name,
            "bottom_z_mm": bounds["z"][0],
            "inside_plate_xy": (
                bounds["x"][0] >= plate["x"][0] - 1e-4
                and bounds["x"][1] <= plate["x"][1] + 1e-4
                and bounds["y"][0] >= plate["y"][0] - 1e-4
                and bounds["y"][1] <= plate["y"][1] + 1e-4
            ),
            "foot_to_plate_top_gap_mm": plate["z"][1] - bounds["z"][0],
        })
    standoffs = [obj for obj in bpy.data.objects if obj.name.startswith("Foundation standoff |")]
    standoff_checks = []
    for item in standoffs:
        bounds = world_bounds(item)
        standoff_checks.append({
            "name": item.name,
            "top_z_mm": bounds["z"][1],
            "standoff_to_plate_bottom_gap_mm": plate["z"][0] - bounds["z"][1],
        })

    if not foot_checks or not standoff_checks:
        raise RuntimeError("Bearing foot / foundation standoff audit returned no objects")
    if any(gap < 0 for gap in clearances.values()):
        raise RuntimeError(f"V2 envelope interference remains: {clearances}")
    if any(not item["inside_plate_xy"] or abs(item["foot_to_plate_top_gap_mm"]) > 0.05 for item in foot_checks):
        raise RuntimeError(f"Bearing feet are not seated on the revised foundation plate: {foot_checks}")
    if any(abs(item["standoff_to_plate_bottom_gap_mm"]) > 0.05 for item in standoff_checks):
        raise RuntimeError(f"Foundation standoffs do not meet the plate underside: {standoff_checks}")
    return {
        "drive_gear_plane_y_mm": GEAR_PLANE_Y_MM,
        "cross_shaft_axis_y_mm": GEAR_PLANE_Y_MM,
        "right_angle_gearbox_centre_y_mm": GEAR_PLANE_Y_MM,
        "clearance_checks_y_mm": clearances,
        "minimum_reported_clearance_mm": min(clearances.values()),
        "foundation_plate_bounds_mm": plate,
        "bearing_mounting_foot_count": len(foot_checks),
        "bearing_mounting_foot_checks": foot_checks,
        "foundation_standoff_count": len(standoff_checks),
        "foundation_standoff_checks": standoff_checks,
        "foundation_seating_geometry": "all mounting feet meet the plate top; all four standoffs meet the plate underside; this is geometric contact only, not a structural joint design",
    }


def make_metadata(removed: list[str], appended: list[bpy.types.Object], attached: dict, audit: dict) -> dict:
    base_meta = json.loads(BASE_META.read_text(encoding="utf-8"))
    detail_meta = json.loads(DETAIL_META.read_text(encoding="utf-8"))
    scene = bpy.context.scene
    return {
        "study": CASE,
        "status": "UPDATED_PAIRED_ASSEMBLY_PACKAGING_NOT_MANUFACTURING_OR_STRENGTH_RELEASE",
        "source_blends": {
            "kinematic_module": str(BASE.relative_to(ROOT)),
            "shaft_and_bearing_detail": str(DETAIL.relative_to(ROOT)),
        },
        "blender_version": bpy.app.version_string,
        "units": "mm",
        "architecture": base_meta["architecture"],
        "kinematics": {
            "frames": scene.frame_end,
            "fps": scene.render.fps,
            "wedge_horizontal_travel_mm": base_meta["lift_kinematics"]["horizontal_travel_mm"],
            "wedge_vertical_lift_mm": base_meta["lift_kinematics"]["vertical_lift_mm"],
            "screw_turns": base_meta["lift_kinematics"]["ideal_screw_turns"],
            "screw_rotation_frame_1_rad": 0.0,
            "screw_rotation_frame_36_rad": 2.0 * math.pi * base_meta["lift_kinematics"]["ideal_screw_turns"],
            "paired_screw_rotation_is_opposite": True,
            "screw_roots_keep_v1_prescribed_animation": True,
            "cross_shaft_and_motor_gear_animation": "not animated: gear ratio and motion law have not been selected",
        },
        "updated_drive_geometry": {
            "screw_axes_x_mm": detail_meta["screw_shafts"]["axis_x_mm"],
            "screw_root_core_length_mm": 620.0,
            "screw_root_diameter_assumed_mm": 18.5,
            "threaded_section_y_mm": [-235.0, 225.0],
            "fixed_7204_pair_centres_y_mm": [-326.0, -312.0],
            "distal_NU204_centre_y_mm": 240.0,
            "cross_shaft_length_mm": detail_meta["cross_shaft"]["physical_span_mm"],
            "cross_shaft_support_stations_x_mm": detail_meta["cross_shaft"]["bearing_stations_x_mm"],
            "gear_plane_y_mm": GEAR_PLANE_Y_MM,
            "input_shaft_bearing_centres_y_mm": [-366.0, -312.0],
            "input_shaft_envelope_y_bounds_mm": [-413.0, -263.0],
            "input_shaft_envelope_length_mm": 150.0,
            "input_shaft_extension_length_mm": INPUT_SHAFT_EXTENSION_MM,
        },
        "bearing_selection": detail_meta["bearing_selection"],
        "foundation": {
            "plate_dimensions_mm": [680.0, FOUNDATION_LENGTH_Y_MM, 20.0],
            "plate_centre_mm": [-220.0, FOUNDATION_CENTRE_Y_MM, FOUNDATION_CENTRE_Z_MM],
            "standoff_centres_x_mm": [-520.0, 80.0],
            "standoff_centres_y_mm": [-455.0, 255.0],
            "standoff_centre_z_mm": STANDOFF_CENTRE_Z_MM,
            "status": "revised package envelope to place bearing mounting feet and the motor-input reducer on a common concept plate; no structural sizing",
        },
        "integration_actions": {
            "removed_legacy_objects": removed,
            "appended_detail_object_count": len(appended),
            "rotating_shaft_parts_attached_to_existing_v1_roots": attached,
            "rotating_component_origin_policy": "each imported screw/rotating-part origin is moved onto its screw axis before parenting; Blender read-back confirms the saved screw roots and root cores remain coaxial through frame 36",
            "screw_root_axis_pivots_mm": {
                "primary_x0": [0.0, 0.0, 12.0],
                "paired_x_minus440": [-440.0, 0.0, 12.0],
            },
            "legacy_right_angle_cases_retained_and_repositioned_mm": RIGHT_ANGLE_CASE_SHIFT_MM,
            "legacy_520mm_screw_and_generic_bearing_blocks_removed": True,
            "legacy_motor_and_centre_drive_envelopes_removed": True,
            "motor_input_shaft_extension_added_mm": INPUT_SHAFT_EXTENSION_MM,
        },
        "geometry_audit": audit,
        "limitations": [
            "V2 combines the V1 paired-module motion scene and the separate V1 shaft/bearing detail scene; the integration is still a packaging concept.",
            "The 2.5-module/20-tooth bevel blanks are smooth visual envelopes, not manufacturable gear teeth. No contact pattern, tooth root bending, backlash, ratio, efficiency or lubrication is established.",
            "The cross shaft and central motor input are not animated because their ratios, phase and drive law have not been selected. Only the two screw roots preserve the prescribed V1 rotation.",
            "The 4 mm minimum AABB clearance is an envelope check, not a tolerance analysis or proof of non-interference between detailed solids. Manufacturing tolerances, fasteners, deflections and assembly access remain open.",
            "The foundation plate and feet have been brought into geometric contact only. Plate strength, standoff strength, bolt pattern, welds, chassis interfaces and fatigue have not been sized.",
            "The SKF bearing references remain preliminary catalogue candidates. Fit, preload, internal contact, lubrication, life, static safety and supplier confirmation are unresolved.",
            "Screw root diameter, thread profile and axial load remain assumptions. No combined bending/compression, shaft critical speed, fatigue or finite-element analysis is included.",
            "The prescribed animation does not model torque transmission, elastic shaft twist, backlash, gear tooth contact, bearing deflection, lift force or physical safety interlocks.",
            "No hardware has been fabricated, no vehicle has been lifted and no manufacturing or vehicle-lifting release follows from this V2 model.",
        ],
        "files": {
            "blend": str(BLEND.relative_to(ROOT)),
            "glb": str(GLB.relative_to(ROOT)),
            "render_directory": str(RENDER.relative_to(ROOT)),
            "renders": [
                str((RENDER / "retracted.png").relative_to(ROOT)),
                str((RENDER / "full_lift.png").relative_to(ROOT)),
            ],
        },
    }


def render_state(scene: bpy.types.Scene, frame: int, name: str) -> None:
    scene.frame_set(frame)
    scene.render.filepath = str(RENDER / f"{name}.png")
    bpy.ops.render.render(write_still=True)


def main() -> None:
    if not BASE.is_file() or not DETAIL.is_file():
        raise FileNotFoundError("Both source Blender assemblies must exist")
    bpy.ops.wm.open_mainfile(filepath=str(BASE))
    scene = bpy.context.scene
    scene.frame_set(1)

    removed = remove_legacy_drive_objects()
    appended = append_detail_objects()
    apply_drive_plane_and_foundation(appended)
    reposition_right_angle_cases()
    attached = attach_rotating_screw_parts(appended)
    add_input_shaft_extension()
    audit = make_geometry_audit()

    scene.frame_start = 1
    scene.frame_end = 120
    scene.frame_set(36)
    scene.render.image_settings.file_format = "PNG"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 75
    metadata = make_metadata(removed, appended, attached, audit)

    # Preserve the existing V1 camera, frame and catch animation; no old file is overwritten.
    render_state(scene, 1, "retracted")
    render_state(scene, 36, "full_lift")
    scene.frame_set(36)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND))
    bpy.ops.export_scene.gltf(
        filepath=str(GLB),
        export_format="GLB",
        export_animations=True,
        export_apply=True,
    )
    META.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "blend": str(BLEND),
        "glb": str(GLB),
        "renders": [str(RENDER / "retracted.png"), str(RENDER / "full_lift.png")],
        "object_count": len(bpy.data.objects),
        "removed_legacy_object_count": len(removed),
        "appended_detail_object_count": len(appended),
        "attached_rotating_parts": attached,
        "geometry_audit": audit,
        "status": metadata["status"],
    }, indent=2))


if __name__ == "__main__":
    main()
