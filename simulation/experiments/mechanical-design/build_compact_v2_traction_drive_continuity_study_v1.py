#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate packaging study for the compact V2 traction-drive interfaces.

The source compact V2 master remains unchanged. The study replaces eight solid
wheel/hub/short-axle proxy sets with annular wheel/hub proxies and a continuous
Ø22 shaft scenario. Controller envelopes are moved inward into the central
tunnel to clear the hypothetical shaft. This is a geometry-only layout study:
no bearing, coupling, key/spline, axial retention, motor internals, materials,
torque, strength or manufacturing tolerances are selected.

Run from repository root:
    blender -b -t 2 --python simulation/experiments/mechanical-design/build_compact_v2_traction_drive_continuity_study_v1.py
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
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_drive_continuity_study_v1.blend"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_traction_drive_continuity_study_v1.json"
OUTPUT_RENDER = ROOT / "assets/renders/compact_v2_traction_drive_continuity_study_v1/drive_corner_front_positive_y.png"
MM = 0.001
ROBOTS = ("Front", "Rear")
CORNER_BASE_INDICES = (8, 13, 18, 23)
PART_OFFSETS = {"wheel": 0, "hub": 1, "gearbox": 2, "controller": 3, "axle": 4}

# Geometry-only clearances for this isolated packaging study. These values are
# not selected manufacturing tolerances or a supplier-approved fit.
WHEEL_ID_MM = 38.2  # Ø38 hub envelope + 0.2 mm diametral scenario clearance
HUB_ID_MM = 22.2    # Ø22 shaft proxy + 0.2 mm diametral scenario clearance
CONTROLLER_INBOARD_SHIFT_MM = 24.0
GEARBOX_SHAFT_INSERTION_MM = 13.0


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def bounds_mm(obj: bpy.types.Object) -> dict[str, list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    lower = [round(min(float(point[i]) for point in points) * 1000.0, 6) for i in range(3)]
    upper = [round(max(float(point[i]) for point in points) * 1000.0, 6) for i in range(3)]
    return {
        "min_xyz_mm": lower,
        "max_xyz_mm": upper,
        "center_xyz_mm": [round((lower[i] + upper[i]) / 2.0, 6) for i in range(3)],
        "size_xyz_mm": [round(upper[i] - lower[i], 6) for i in range(3)],
    }


def create_material(name: str, rgba: tuple[float, float, float, float], metallic: float = 0.0, roughness: float = 0.42) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.diffuse_color = rgba
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return material


def move_to_collection(obj: bpy.types.Object, collection: bpy.types.Collection) -> None:
    for previous in list(obj.users_collection):
        previous.objects.unlink(obj)
    collection.objects.link(obj)


def tag_study_object(obj: bpy.types.Object, role: str, **properties: Any) -> None:
    obj["study_status"] = "PACKAGING_STUDY_ONLY_NOT_RELEASED"
    obj["physical_component"] = False
    obj["dimensioned_for_fabrication"] = False
    obj["structural_release"] = False
    obj["fit_accepted"] = False
    obj["manufacturing_release_authorized"] = False
    obj["topology_role"] = role
    for key, value in properties.items():
        obj[key] = value


def create_cylinder_y(name: str, center_mm: tuple[float, float, float], radius_mm: float, length_mm: float, material: bpy.types.Material, collection: bpy.types.Collection) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=64,
        radius=radius_mm * MM,
        depth=length_mm * MM,
        end_fill_type="NGON",
        location=tuple(value * MM for value in center_mm),
        rotation=(math.pi / 2.0, 0.0, 0.0),
    )
    obj = bpy.context.object
    obj.name = name
    move_to_collection(obj, collection)
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return obj


def apply_through_bore(obj: bpy.types.Object, center_mm: tuple[float, float, float], bore_diameter_mm: float, axial_length_mm: float) -> None:
    cutter = create_cylinder_y(
        obj.name + "__BORE_CUTTER_TEMP",
        center_mm,
        bore_diameter_mm / 2.0,
        axial_length_mm + 2.0,
        bpy.data.materials.new(obj.name + "__TEMP_MATERIAL"),
        bpy.context.scene.collection,
    )
    modifier = obj.modifiers.new("STUDY_THROUGH_BORE_EXACT_BOOLEAN", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    result = bpy.ops.object.modifier_apply(modifier=modifier.name)
    obj.select_set(False)
    if "FINISHED" not in result:
        raise RuntimeError(f"Failed through-bore Boolean on {obj.name}")
    cutter_mesh = cutter.data
    bpy.data.objects.remove(cutter, do_unlink=True)
    if cutter_mesh.users == 0:
        bpy.data.meshes.remove(cutter_mesh)
    temp_material = bpy.data.materials.get(obj.name + "__TEMP_MATERIAL")
    if temp_material and temp_material.users == 0:
        bpy.data.materials.remove(temp_material)


def duplicate_reference(source: bpy.types.Object, name: str, collection: bpy.types.Collection, shift_y_mm: float = 0.0) -> bpy.types.Object:
    duplicate = source.copy()
    duplicate.data = source.data.copy()
    duplicate.name = name
    collection.objects.link(duplicate)
    matrix = duplicate.matrix_world.copy()
    matrix.translation.y += shift_y_mm * MM
    duplicate.matrix_world = matrix
    return duplicate


def parent_preserve_world(obj: bpy.types.Object, root: bpy.types.Object) -> None:
    world = obj.matrix_world.copy()
    obj.parent = root
    obj.matrix_world = world


def render_one_corner(scene: bpy.types.Scene, visible_objects: set[bpy.types.Object], output_path: Path, target_mm: tuple[float, float, float]) -> None:
    saved_hide_render = {obj: obj.hide_render for obj in scene.objects}
    for obj in scene.objects:
        obj.hide_render = obj not in visible_objects
    camera_data = bpy.data.cameras.new("TRACTION_CORNER_STUDY_CAMERA")
    camera = bpy.data.objects.new("TRACTION_CORNER_STUDY_CAMERA", camera_data)
    scene.collection.objects.link(camera)
    target = Vector(tuple(value * MM for value in target_mm))
    camera.location = target + Vector((0.18, 0.25, 0.16))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 0.31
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
    scene.render.filepath = str(output_path)
    bpy.ops.render.render(write_still=True)

    scene.camera = None
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(camera_data)
    for obj, hidden in saved_hide_render.items():
        obj.hide_render = hidden


def main() -> None:
    if not SOURCE_SCENE.is_file():
        raise FileNotFoundError(SOURCE_SCENE)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_SCENE))
    bpy.context.view_layer.update()
    source_hash = sha256_file(SOURCE_SCENE)
    legacy_collection = bpy.data.collections.new("90 | Original solid wheel, hub and short axle proxies | hidden reference")
    bpy.context.scene.collection.children.link(legacy_collection)
    study_root_collection = bpy.data.collections.new("03 | Compact V2 traction-drive continuity study | eight corners")
    bpy.context.scene.collection.children.link(study_root_collection)

    wheel_material = create_material("STUDY | Drive wheel rubber proxy", (0.035, 0.045, 0.055, 1.0), 0.02, 0.84)
    hub_material = create_material("STUDY | Hub aluminium proxy", (0.58, 0.63, 0.68, 1.0), 0.72, 0.28)
    shaft_material = create_material("STUDY | Continuous axle proxy", (0.39, 0.46, 0.54, 1.0), 0.82, 0.3)

    output_records: list[dict[str, Any]] = []
    render_group: set[bpy.types.Object] = set()
    chosen_render_target = None
    for robot in ROBOTS:
        robot_collection = bpy.data.collections.new(f"{robot} | Four traction-drive corners")
        study_root_collection.children.link(robot_collection)
        for base_index in CORNER_BASE_INDICES:
            source = {
                category: bpy.data.objects.get(f"{robot}_Compact_v2_Base_{base_index + offset:02d}")
                for category, offset in PART_OFFSETS.items()
            }
            if any(obj is None for obj in source.values()):
                raise KeyError(f"Missing source objects for {robot} drive corner index {base_index}")
            src_bounds = {key: bounds_mm(value) for key, value in source.items()}
            wheel_bounds = src_bounds["wheel"]
            hub_bounds = src_bounds["hub"]
            gearbox_bounds = src_bounds["gearbox"]
            controller_bounds = src_bounds["controller"]
            axle_bounds = src_bounds["axle"]
            side_sign = 1 if hub_bounds["center_xyz_mm"][1] > 0 else -1
            wheel_center = wheel_bounds["center_xyz_mm"]
            hub_center = hub_bounds["center_xyz_mm"]
            gearbox_outboard_face = gearbox_bounds["max_xyz_mm"][1] if side_sign > 0 else gearbox_bounds["min_xyz_mm"][1]
            hub_outer_face = hub_bounds["max_xyz_mm"][1] if side_sign > 0 else hub_bounds["min_xyz_mm"][1]
            shaft_inner_end = gearbox_outboard_face - side_sign * GEARBOX_SHAFT_INSERTION_MM
            shaft_outer_end = hub_outer_face
            shaft_center_y = (shaft_inner_end + shaft_outer_end) / 2.0
            shaft_length = abs(shaft_outer_end - shaft_inner_end)
            controller_shift = -side_sign * CONTROLLER_INBOARD_SHIFT_MM

            # Preserve source proxies in a hidden reference collection.
            for key in ("wheel", "hub", "controller", "axle"):
                obj = source[key]
                move_to_collection(obj, legacy_collection)
                obj.hide_set(True)
                obj.hide_render = True
                obj["superseded_by_study_variant"] = True
            # Hide original gearbox envelope as well; the copy is grouped with
            # the new corner so selection and inspection remain local.
            move_to_collection(source["gearbox"], legacy_collection)
            source["gearbox"].hide_set(True)
            source["gearbox"].hide_render = True
            source["gearbox"]["superseded_by_study_variant"] = True

            corner_collection = bpy.data.collections.new(
                f"{robot} | Corner X{wheel_center[0]:+.0f} Y{side_sign:+d} | drive shaft continuity"
            )
            robot_collection.children.link(corner_collection)
            root = bpy.data.objects.new(f"DRIVE_CORNER_ROOT | {robot} | {base_index}", None)
            corner_collection.objects.link(root)
            root.location = tuple(value * MM for value in wheel_center)
            root.empty_display_type = "CIRCLE"
            root.empty_display_size = 0.018
            tag_study_object(
                root,
                "DRIVE_CORNER_SUBASSEMBLY_DATUM",
                corner_id=f"{robot.lower()}_{base_index}",
                source_proxy_index=base_index,
                axial_gap_repaired_in_scenario=True,
                bearing_and_retention_still_missing=True,
            )

            gearbox = duplicate_reference(source["gearbox"], f"GEARBOX_ENVELOPE | {robot} | {base_index}", corner_collection)
            tag_study_object(gearbox, "GENERIC_GEARBOX_ENVELOPE_REFERENCE", supplier_model=None, rated_torque_Nm=None, gear_ratio=None)
            controller = duplicate_reference(
                source["controller"],
                f"CONTROLLER_ENVELOPE | {robot} | {base_index} | shifted_inboard_24mm",
                corner_collection,
                controller_shift,
            )
            tag_study_object(
                controller,
                "GENERIC_CONTROLLER_ENVELOPE_REFERENCE",
                packaging_shift_toward_tunnel_mm=CONTROLLER_INBOARD_SHIFT_MM,
                connector_and_cable_routing_defined=False,
            )

            wheel_outer_radius = max(wheel_bounds["size_xyz_mm"][0], wheel_bounds["size_xyz_mm"][2]) / 2.0
            wheel_width = wheel_bounds["size_xyz_mm"][1]
            hub_outer_radius = max(hub_bounds["size_xyz_mm"][0], hub_bounds["size_xyz_mm"][2]) / 2.0
            hub_width = hub_bounds["size_xyz_mm"][1]
            axle_diameter = max(axle_bounds["size_xyz_mm"][0], axle_bounds["size_xyz_mm"][2])

            wheel = create_cylinder_y(
                f"DRIVE_WHEEL_RING | {robot} | {base_index}",
                tuple(wheel_center),
                wheel_outer_radius,
                wheel_width,
                wheel_material,
                corner_collection,
            )
            apply_through_bore(wheel, tuple(wheel_center), WHEEL_ID_MM, wheel_width)
            tag_study_object(
                wheel,
                "ANNULAR_DRIVE_WHEEL_PROXY",
                outer_diameter_mm=wheel_outer_radius * 2,
                bore_diameter_mm=WHEEL_ID_MM,
                bore_clearance_to_hub_diametral_mm=WHEEL_ID_MM - hub_outer_radius * 2,
                bore_clearance_is_scenario_only=True,
                axial_width_mm=wheel_width,
            )

            hub = create_cylinder_y(
                f"WHEEL_HUB_RING | {robot} | {base_index}",
                tuple(hub_center),
                hub_outer_radius,
                hub_width,
                hub_material,
                corner_collection,
            )
            apply_through_bore(hub, tuple(hub_center), HUB_ID_MM, hub_width)
            tag_study_object(
                hub,
                "ANNULAR_WHEEL_HUB_PROXY",
                outer_diameter_mm=hub_outer_radius * 2,
                bore_diameter_mm=HUB_ID_MM,
                bore_clearance_to_shaft_diametral_mm=HUB_ID_MM - axle_diameter,
                bore_clearance_is_scenario_only=True,
                axial_width_mm=hub_width,
                hub_to_wheel_retention_defined=False,
                hub_to_shaft_torque_transfer_defined=False,
            )

            shaft_center = (wheel_center[0], shaft_center_y, wheel_center[2])
            shaft = create_cylinder_y(
                f"CONTINUOUS_OUTPUT_SHAFT | {robot} | {base_index}",
                tuple(shaft_center),
                axle_diameter / 2.0,
                shaft_length,
                shaft_material,
                corner_collection,
            )
            tag_study_object(
                shaft,
                "CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY",
                nominal_diameter_mm=axle_diameter,
                total_length_mm=shaft_length,
                gearbox_envelope_insertion_mm=GEARBOX_SHAFT_INSERTION_MM,
                hub_engagement_mm=hub_width,
                shaft_shoulder_or_coupling_defined=False,
                output_bearing_defined=False,
                wheel_bearing_defined=False,
                axial_retention_defined=False,
            )

            for obj in (gearbox, controller, wheel, hub, shaft):
                parent_preserve_world(obj, root)

            corner_record = {
                "robot": robot,
                "corner_base_index": base_index,
                "corner_id": f"{robot.lower()}_{base_index}",
                "source_object_names": {key: value.name for key, value in source.items()},
                "source_bounds_mm": src_bounds,
                "study_object_names": {
                    "root": root.name,
                    "gearbox_envelope": gearbox.name,
                    "controller_envelope": controller.name,
                    "wheel": wheel.name,
                    "hub": hub.name,
                    "shaft": shaft.name,
                },
                "scenario": {
                    "wheel_outer_diameter_mm": round(wheel_outer_radius * 2.0, 6),
                    "wheel_bore_diameter_mm": WHEEL_ID_MM,
                    "hub_outer_diameter_mm": round(hub_outer_radius * 2.0, 6),
                    "hub_bore_diameter_mm": HUB_ID_MM,
                    "shaft_diameter_mm": axle_diameter,
                    "wheel_hub_diametral_clearance_mm": round(WHEEL_ID_MM - hub_outer_radius * 2.0, 6),
                    "hub_shaft_diametral_clearance_mm": round(HUB_ID_MM - axle_diameter, 6),
                    "shaft_length_mm": round(shaft_length, 6),
                    "gearbox_insertion_mm": GEARBOX_SHAFT_INSERTION_MM,
                    "hub_engagement_mm": hub_width,
                    "controller_inboard_shift_mm": CONTROLLER_INBOARD_SHIFT_MM,
                    "controller_to_shaft_y_gap_mm": round(
                        ((gearbox_outboard_face - GEARBOX_SHAFT_INSERTION_MM) - (controller_bounds["max_xyz_mm"][1] + controller_shift))
                        if side_sign > 0 else
                        ((controller_bounds["min_xyz_mm"][1] + controller_shift) - (gearbox_outboard_face + GEARBOX_SHAFT_INSERTION_MM)),
                        6,
                    ),
                },
                "scope": {
                    "physical_component": False,
                    "fit_selected": False,
                    "bearing_selected": False,
                    "coupling_selected": False,
                    "retention_selected": False,
                    "motor_selected": False,
                    "torque_rating_calculated": False,
                    "manufacturing_release": False,
                },
            }
            output_records.append(corner_record)
            if robot == "Front" and base_index == 8:
                chosen_render_target = tuple(wheel_center)
                render_group.update((root, gearbox, controller, wheel, hub, shaft))
                # Show the nearby chassis rail and power-module envelope for
                # local packaging context; source geometry is left unchanged.
                for index in (0, 2):
                    ref = bpy.data.objects.get(f"Front_Compact_v2_Base_{index:02d}")
                    if ref:
                        render_group.add(ref)

    scene = bpy.context.scene
    scene["study"] = "compact_v2_traction_drive_continuity_study_v1"
    scene["status"] = "PACKAGING_STUDY_ONLY_NOT_RELEASED"
    scene["source_scene"] = str(SOURCE_SCENE.relative_to(ROOT))
    scene["all_original_drive_proxy_meshes_preserved_hidden"] = True
    scene["physical_metrology"] = False
    scene["manufacturing_release_authorized"] = False
    scene["loaded_motion_authorized"] = False
    scene["vehicle_lifting_authorized"] = False

    OUTPUT_SCENE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_RENDER.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    render_one_corner(scene, render_group, OUTPUT_RENDER, chosen_render_target)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))

    report = {
        "case": "compact_v2_traction_drive_continuity_study_v1",
        "status": "GEOMETRY_VARIANT_BUILT_PENDING_INDEPENDENT_VALIDATION",
        "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "output_render": str(OUTPUT_RENDER.relative_to(ROOT)),
        "units": "mm",
        "scope": "Separate packaging-only Blender variant for eight traction-drive corners across the front and rear compact robots.",
        "scenario_parameters": {
            "wheel_bore_diameter_mm": WHEEL_ID_MM,
            "hub_outer_diameter_mm": 38.0,
            "hub_bore_diameter_mm": HUB_ID_MM,
            "shaft_diameter_mm": 22.0,
            "nominal_wheel_to_hub_diametral_clearance_mm": WHEEL_ID_MM - 38.0,
            "nominal_hub_to_shaft_diametral_clearance_mm": HUB_ID_MM - 22.0,
            "controller_inboard_shift_mm": CONTROLLER_INBOARD_SHIFT_MM,
            "gearbox_shaft_insertion_mm": GEARBOX_SHAFT_INSERTION_MM,
            "all_clearances_are_unselected_scenario_values": True,
        },
        "corner_count": len(output_records),
        "corners": output_records,
        "preservation": {
            "source_scene_modified": False,
            "original_wheel_hub_controller_axle_and_gearbox_objects_retained_hidden_in_variant": True,
            "legacy_collection": legacy_collection.name,
        },
        "limitations": [
            "This is a packaging geometry scenario, not a validated shaft/hub design. The 0.2 mm diametral clearances and 24 mm controller shift are scenario values, not tolerance or placement selections.",
            "The generic gearbox envelope is still a solid proxy. Its 13 mm shaft insertion is not a designed output bearing, seal, rotor support or coupling.",
            "No motor model, rated torque, speed, voltage, gear ratio, efficiency, controller current, battery or braking specification is selected.",
            "No bearing seat, wheel bearing, keyway, spline, press fit, bolt pattern, circlip, nut or axial-retention hardware is modeled.",
            "No materials, heat treatment, fatigue, shaft bending, wheel impact, torque transfer, structural analysis, FEA, loaded movement or manufacturing release are established.",
            "The vehicle underbody and arm geometry remain the original compact V2 reference/presentation proxies.",
        ],
        "authorizations": {
            "traction_motor_selected": False,
            "gearbox_selected": False,
            "wheel_hub_fit_accepted": False,
            "output_bearing_selected": False,
            "wheel_bearing_selected": False,
            "torque_transfer_approved": False,
            "axial_retention_approved": False,
            "drive_torque_calculated_from_verified_loads": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
        },
    }
    report["output_scene_sha256"] = sha256_file(OUTPUT_SCENE)
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output_scene": str(OUTPUT_SCENE),
        "output_report": str(OUTPUT_REPORT),
        "output_render": str(OUTPUT_RENDER),
        "corner_count": len(output_records),
        "shaft_lengths_mm": [item["scenario"]["shaft_length_mm"] for item in output_records],
        "controller_clearances_mm": [item["scenario"]["controller_to_shaft_y_gap_mm"] for item in output_records],
    }, indent=2))


if __name__ == "__main__":
    main()
