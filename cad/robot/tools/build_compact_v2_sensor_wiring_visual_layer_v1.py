#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Add a presentation-only sensor, enclosure and cable-harness layer.

The source presentation scene and all existing robot geometry are preserved.
New objects are generic visual envelopes, not selected or validated hardware.

Run from the repository root:
    blender -b -t 2 --python cad/robot/tools/build_compact_v2_sensor_wiring_visual_layer_v1.py
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
COMPACT_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
SOURCE = COMPACT_DIR / "elantra_se_2025_robot_presentation_platforms_only_v1.blend"
OUTPUT = COMPACT_DIR / "elantra_se_2025_robot_presentation_sensor_layout_v1.blend"
REPORT = ROOT / "cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1.json"
RENDER_DIR = ROOT / "assets/renders/compact_v2_sensor_wiring_visual_layer_v1"
RENDER = RENDER_DIR / "compact_v2_sensor_wiring_visual_layer_v1.png"
DETAIL_RENDER = RENDER_DIR / "compact_v2_sensor_wiring_module_detail_v1.png"
COLLECTION_NAME = "Compact_v2_Visual_Sensor_and_Wiring_Proxies"
PLATFORMS = {"Front": -1.36, "Rear": 1.36}
SENSOR_END_OFFSETS = (-0.278, 0.278)
SENSOR_SIDE_SIGNS = (-1, 1)
AABB_EPS_M = 1e-5
TEST_FRAMES = (1, 46, 91, 136, 181)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def material(name: str, color: tuple[float, float, float, float], metallic: float = 0.1, roughness: float = 0.38):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def link_to_collection(obj: bpy.types.Object, collection: bpy.types.Collection) -> None:
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)


def mark_visual_proxy(obj: bpy.types.Object, platform: str, role: str, hardware_family: str) -> None:
    obj["platform_reference"] = platform
    obj["component_role"] = role
    obj["hardware_family_envelope"] = hardware_family
    obj["status"] = "VISUAL_PROXY_ONLY"
    obj["selected_hardware"] = False
    obj["physical_measurement"] = False
    obj["mounting_verified"] = False
    obj["electrical_definition_complete"] = False
    obj["functional_validation_complete"] = False
    obj["mechanical_release_authorized"] = False


def make_box(
    name: str,
    center: tuple[float, float, float],
    dimensions: tuple[float, float, float],
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    platform: str,
    role: str,
    hardware_family: str,
    bevel: float = 0.0015,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    link_to_collection(obj, collection)
    obj.data.materials.append(mat)
    if bevel > 0:
        mod = obj.modifiers.new("Soft enclosure edges | visual only", "BEVEL")
        mod.width = min(bevel, min(dimensions) * 0.18)
        mod.segments = 3
        mod.limit_method = "ANGLE"
        normal = obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    mark_visual_proxy(obj, platform, role, hardware_family)
    return obj


def make_poly_cable(
    name: str,
    points: Iterable[tuple[float, float, float]],
    mat: bpy.types.Material,
    collection: bpy.types.Collection,
    platform: str,
    side_sign: int,
) -> bpy.types.Object:
    data = bpy.data.curves.new(name + "_PATH", type="CURVE")
    data.dimensions = "3D"
    data.resolution_u = 16
    data.bevel_depth = 0.0022
    data.bevel_resolution = 3
    spline = data.splines.new("POLY")
    path = list(points)
    spline.points.add(len(path) - 1)
    for control, point in zip(spline.points, path):
        control.co = (*point, 1.0)
    obj = bpy.data.objects.new(name, data)
    collection.objects.link(obj)
    data.materials.append(mat)
    obj["platform_reference"] = platform
    obj["component_role"] = "visual cable harness route"
    obj["side_sign"] = side_sign
    obj["status"] = "VISUAL_PROXY_ONLY"
    obj["wire_gauge"] = "NOT_DEFINED"
    obj["connector_family"] = "NOT_SELECTED"
    obj["electrical_definition_complete"] = False
    obj["routing_clearance_validated"] = False
    obj["mechanical_release_authorized"] = False
    return obj


def world_aabb(obj: bpy.types.Object) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    low = [min(point[i] for point in points) for i in range(3)]
    high = [max(point[i] for point in points) for i in range(3)]
    return low, high


def positive_aabb_overlap(a: tuple[list[float], list[float]], b: tuple[list[float], list[float]]) -> bool:
    return all(min(a[1][axis], b[1][axis]) - max(a[0][axis], b[0][axis]) > AABB_EPS_M for axis in range(3))


def camera_aim(camera: bpy.types.Object, target: Vector) -> None:
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()


def main() -> None:
    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    if not bpy.data.filepath or Path(bpy.data.filepath).resolve() != SOURCE.resolve():
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE))

    scene = bpy.context.scene
    source_hash = sha256(SOURCE)
    if bpy.data.collections.get(COLLECTION_NAME):
        raise RuntimeError(f"The source scene already contains {COLLECTION_NAME}; refusing to duplicate the layer")

    base_collection = bpy.data.collections.get("Compact_v2_Actual_Base_CAD")
    arm_collection = bpy.data.collections.get("Compact_v2_Animated_Arm_Proxies")
    if base_collection is None or arm_collection is None:
        raise RuntimeError("Required compact V2 presentation collections are missing")

    source_base_count = len(base_collection.all_objects)
    source_arm_count = len(arm_collection.all_objects)
    source_vehicle_body = bpy.data.objects.get("SE2025_Lower_Body_With_Wheel_Arches")
    if source_vehicle_body is None:
        raise RuntimeError("The presentation scene does not contain the expected vehicle-body reference object")

    sensor_collection = bpy.data.collections.new(COLLECTION_NAME)
    scene.collection.children.link(sensor_collection)

    enclosure_mat = material("Sensor enclosure | graphite proxy", (0.105, 0.145, 0.18, 1.0), 0.35, 0.34)
    sensor_mat = material("Sensor housing | teal proxy", (0.035, 0.43, 0.50, 1.0), 0.3, 0.3)
    lens_mat = material("Optical window | dark glass proxy", (0.012, 0.027, 0.035, 1.0), 0.05, 0.18)
    guard_mat = material("Sensor guard | satin metal proxy", (0.52, 0.59, 0.63, 1.0), 0.72, 0.32)
    cable_mat = material("Cable harness | teal visual proxy", (0.025, 0.30, 0.36, 1.0), 0.08, 0.46)
    clip_mat = material("Cable clips | polymer proxy", (0.16, 0.20, 0.23, 1.0), 0.15, 0.42)
    indicator_mat = material("Status indicator | green proxy", (0.08, 0.62, 0.28, 1.0), 0.1, 0.22)

    created: list[bpy.types.Object] = []
    role_counts = {
        "mission_controller_enclosure": 0,
        "front_rear_range_sensor_envelope": 0,
        "corner_proximity_sensor_envelope": 0,
        "sensor_mount_and_guard": 0,
        "cable_harness_route": 0,
        "cable_clip": 0,
        "status_indicator": 0,
    }

    for platform, center_x in PLATFORMS.items():
        # One low-profile controller/IMU enclosure on the top face of the
        # positive-Y rail. It sits in the central gap between folded arm roots.
        control_plate = make_box(
            f"{platform}_Sensor_Control_Baseplate_VISUAL",
            (center_x, 0.128, 0.062), (0.086, 0.038, 0.004), guard_mat,
            sensor_collection, platform, "controller enclosure mounting plate", "generic low-profile mounting envelope",
        )
        controller = make_box(
            f"{platform}_Mission_Controller_IMU_Enclosure_VISUAL",
            (center_x, 0.128, 0.075), (0.072, 0.034, 0.022), enclosure_mat,
            sensor_collection, platform, "mission controller and IMU enclosure", "generic sealed electronics enclosure envelope",
        )
        connector = make_box(
            f"{platform}_Controller_Cable_Gland_VISUAL",
            (center_x + 0.040, 0.128, 0.072), (0.010, 0.014, 0.010), sensor_mat,
            sensor_collection, platform, "cable gland envelope", "generic cable-entry envelope",
        )
        led = make_box(
            f"{platform}_Controller_Status_LED_VISUAL",
            (center_x - 0.020, 0.128, 0.087), (0.006, 0.006, 0.003), indicator_mat,
            sensor_collection, platform, "status indicator envelope", "generic indicator envelope", 0.0008,
        )
        created.extend((control_plate, controller, connector, led))
        role_counts["mission_controller_enclosure"] += 1
        role_counts["sensor_mount_and_guard"] += 1
        role_counts["status_indicator"] += 1

        # A forward/rear ranging head on each end crossmember, mounted on a
        # thin visual base plate. Scanner face points outward along +/-X.
        for end_sign in (-1, 1):
            end_x = center_x + end_sign * 0.278
            plate = make_box(
                f"{platform}_Range_Sensor_{'Rear' if end_sign < 0 else 'Front'}_Baseplate_VISUAL",
                (end_x, 0.0, 0.050), (0.060, 0.080, 0.004), guard_mat,
                sensor_collection, platform, "range-sensor baseplate envelope", "generic sensor mounting plate",
            )
            head = make_box(
                f"{platform}_Range_Sensor_{'Rear' if end_sign < 0 else 'Front'}_2D_LiDAR_VISUAL",
                (end_x, 0.0, 0.064), (0.038, 0.058, 0.024), sensor_mat,
                sensor_collection, platform, "2D ranging sensor envelope", "generic 2D lidar or depth-ranging module envelope",
            )
            lens = make_box(
                f"{platform}_Range_Sensor_{'Rear' if end_sign < 0 else 'Front'}_Optical_Window_VISUAL",
                (end_x + end_sign * 0.0195, 0.0, 0.064), (0.003, 0.026, 0.010), lens_mat,
                sensor_collection, platform, "outward-facing sensor window", "generic optical window",
                0.0005,
            )
            # A compact U-shaped guard protects the optical head in the render.
            side_a = make_box(
                f"{platform}_Range_Guard_{end_sign}_A_VISUAL",
                (end_x, -0.036, 0.066), (0.050, 0.004, 0.024), guard_mat,
                sensor_collection, platform, "range sensor side guard", "generic protective guard envelope",
            )
            side_b = make_box(
                f"{platform}_Range_Guard_{end_sign}_B_VISUAL",
                (end_x, 0.036, 0.066), (0.050, 0.004, 0.024), guard_mat,
                sensor_collection, platform, "range sensor side guard", "generic protective guard envelope",
            )
            top_guard = make_box(
                f"{platform}_Range_Guard_{end_sign}_Top_VISUAL",
                (end_x, 0.0, 0.078), (0.050, 0.076, 0.004), guard_mat,
                sensor_collection, platform, "range sensor top guard", "generic protective guard envelope",
            )
            created.extend((plate, head, lens, side_a, side_b, top_guard))
            role_counts["front_rear_range_sensor_envelope"] += 1
            role_counts["sensor_mount_and_guard"] += 4

            # Paired side-facing proximity sensors at the two outboard ends.
            for side_sign in SENSOR_SIDE_SIGNS:
                prox_y = side_sign * 0.137
                prox_plate = make_box(
                    f"{platform}_Proximity_{end_sign}_{side_sign}_Baseplate_VISUAL",
                    (end_x, prox_y, 0.050), (0.026, 0.026, 0.004), guard_mat,
                    sensor_collection, platform, "proximity sensor baseplate envelope", "generic mounting plate",
                )
                prox = make_box(
                    f"{platform}_Proximity_{end_sign}_{side_sign}_Sensor_VISUAL",
                    (end_x, prox_y, 0.061), (0.018, 0.018, 0.018), sensor_mat,
                    sensor_collection, platform, "short-range proximity sensor envelope", "generic proximity module envelope",
                    0.002,
                )
                prox_lens = make_box(
                    f"{platform}_Proximity_{end_sign}_{side_sign}_Optical_Window_VISUAL",
                    (end_x, prox_y + side_sign * 0.0105, 0.061), (0.010, 0.003, 0.008), lens_mat,
                    sensor_collection, platform, "outward-facing proximity window", "generic optical or acoustic window",
                    0.0005,
                )
                created.extend((prox_plate, prox, prox_lens))
                role_counts["corner_proximity_sensor_envelope"] += 1
                role_counts["sensor_mount_and_guard"] += 1

        # Two side harnesses per platform, each serving its end sensor nodes.
        # The trunk is routed along the inner side rail below the folded-arm
        # envelope; no conductor gauge, connector or electrical pinout is set.
        for side_sign in SENSOR_SIDE_SIGNS:
            rail_y = side_sign * 0.103
            for end_sign in (-1, 1):
                end_x = center_x + end_sign * 0.278
                cable = make_poly_cable(
                    f"{platform}_Sensor_Harness_{end_sign}_{side_sign}_VISUAL",
                    (
                        (center_x + end_sign * 0.030, side_sign * 0.115, 0.055),
                        (center_x + end_sign * 0.055, rail_y, 0.012),
                        (center_x + end_sign * 0.150, rail_y, 0.008),
                        (center_x + end_sign * 0.245, rail_y, 0.008),
                        (end_x - end_sign * 0.010, side_sign * 0.115, 0.012),
                        (end_x, side_sign * 0.127, 0.052),
                        (end_x, side_sign * 0.105, 0.052),
                        (end_x, 0.0, 0.052),
                    ),
                    cable_mat, sensor_collection, platform, side_sign,
                )
                created.append(cable)
                role_counts["cable_harness_route"] += 1

            for clip_x in (-0.17, -0.08, 0.08, 0.17):
                clip = make_box(
                    f"{platform}_Harness_Clip_{side_sign}_{clip_x:+.2f}_VISUAL",
                    (center_x + clip_x, side_sign * 0.103, 0.010), (0.012, 0.008, 0.006), clip_mat,
                    sensor_collection, platform, "cable strain-relief clip", "generic polymer cable-clip envelope",
                    0.001,
                )
                created.append(clip)
                role_counts["cable_clip"] += 1

    # Scene-level metadata makes the presentation scope explicit when opened.
    scene["sensor_layout_status"] = "VISUAL_SENSOR_AND_WIRING_LAYER_BUILT_PRESENTATION_ONLY"
    scene["sensor_layout_source_scene"] = SOURCE.name
    scene["sensor_hardware_selected"] = False
    scene["wiring_pinout_defined"] = False
    scene["electrical_validation_complete"] = False
    scene["sensor_mounting_verified"] = False
    scene["mechanical_release_authorized"] = False
    scene["note"] = "Generic visual envelopes only; not a BOM, electrical design, sensor specification or validated mounting layout."

    # Screen solid sensor/enclosure/guard envelopes against moving arm proxies
    # at representative animation frames. Cable harness curves are excluded
    # from this broad-phase screen and are not claimed collision-validated.
    solid_visuals = [obj for obj in created if obj.type == "MESH"]
    overlap_summary = []
    original_frame = scene.frame_current
    for frame in TEST_FRAMES:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        arm_meshes = [obj for obj in arm_collection.all_objects if obj.type == "MESH"]
        arm_bounds = [(obj.name, world_aabb(obj)) for obj in arm_meshes]
        overlaps = []
        for visual in solid_visuals:
            visual_bounds = world_aabb(visual)
            for arm_name, bounds in arm_bounds:
                if positive_aabb_overlap(visual_bounds, bounds):
                    overlaps.append({"visual_object": visual.name, "arm_object": arm_name})
        overlap_summary.append({"frame": frame, "solid_visual_arm_aabb_overlap_count": len(overlaps), "overlap_pairs": overlaps[:40]})

    scene.frame_set(original_frame)
    bpy.context.view_layer.update()

    # Use a neutral, slightly blue world rather than the original dark studio
    # environment so the small visual sensor modules remain legible.
    if scene.world is None:
        scene.world = bpy.data.worlds.new("Compact V2 sensor layout world")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background") if scene.world.node_tree else None
    if background:
        background.inputs["Color"].default_value = (0.075, 0.095, 0.115, 1.0)
        background.inputs["Strength"].default_value = 0.8
    scene.world.color = (0.075, 0.095, 0.115)

    # Create a dedicated overview camera plus a representative close-up view.
    old_camera = scene.camera
    old_render = {
        "filepath": scene.render.filepath,
        "resolution_x": scene.render.resolution_x,
        "resolution_y": scene.render.resolution_y,
        "resolution_percentage": scene.render.resolution_percentage,
        "image_format": scene.render.image_settings.file_format,
    }
    camera_data = bpy.data.cameras.new("Sensor layout technical overview")
    camera = bpy.data.objects.new("Camera_Sensor_Layout_Technical_Overview", camera_data)
    sensor_collection.objects.link(camera)
    camera.location = (0.0, -0.58, 3.3)
    camera_aim(camera, Vector((0.0, 0.0, 0.035)))
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 3.6
    camera_data.lens = 55
    camera_data.clip_start = 0.01
    camera_data.clip_end = 100.0

    detail_camera_data = bpy.data.cameras.new("Sensor layout module detail")
    detail_camera = bpy.data.objects.new("Camera_Sensor_Layout_Module_Detail", detail_camera_data)
    sensor_collection.objects.link(detail_camera)
    detail_camera.location = (PLATFORMS["Front"] + 0.68, -0.78, 0.68)
    camera_aim(detail_camera, Vector((PLATFORMS["Front"], 0.0, 0.035)))
    detail_camera_data.type = "ORTHO"
    detail_camera_data.ortho_scale = 0.86
    detail_camera_data.lens = 55
    detail_camera_data.clip_start = 0.01
    detail_camera_data.clip_end = 100.0

    # Temporarily isolate both platforms for the technical render. These
    # visibility overrides are restored before the native scene is saved.
    keep_collections = {base_collection.name, arm_collection.name, sensor_collection.name}
    hidden_for_render: list[tuple[bpy.types.Object, bool]] = []
    for obj in scene.objects:
        if obj.type in {"CAMERA", "LIGHT"}:
            continue
        if not any(collection.name in keep_collections for collection in obj.users_collection):
            hidden_for_render.append((obj, obj.hide_render))
            obj.hide_render = True

    old_frame = scene.frame_current
    scene.frame_set(1)
    scene.camera = camera
    scene.render.filepath = str(RENDER)
    scene.render.resolution_x = 2600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)

    # Render a larger representative module detail with the same sensor layer.
    scene.camera = detail_camera
    scene.render.filepath = str(DETAIL_RENDER)
    scene.render.resolution_x = 1500
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    bpy.ops.render.render(write_still=True)

    # Restore scene state; retain both new cameras as hidden alternate views.
    for obj, was_hidden in hidden_for_render:
        obj.hide_render = was_hidden
    scene.camera = old_camera
    camera.hide_set(True)
    detail_camera.hide_set(True)
    scene.frame_set(old_frame)
    scene.render.filepath = str(RENDER)
    scene.render.resolution_x = old_render["resolution_x"]
    scene.render.resolution_y = old_render["resolution_y"]
    scene.render.resolution_percentage = old_render["resolution_percentage"]
    scene.render.image_settings.file_format = old_render["image_format"]
    camera.hide_set(True)

    # The source base/arm collections must remain byte-for-byte in object count.
    if len(base_collection.all_objects) != source_base_count or len(arm_collection.all_objects) != source_arm_count:
        raise RuntimeError("The presentation layer unexpectedly changed the source platform or arm object counts")
    if any(item["solid_visual_arm_aabb_overlap_count"] for item in overlap_summary):
        failed = [item for item in overlap_summary if item["solid_visual_arm_aabb_overlap_count"]]
        raise RuntimeError(f"Sensor solid envelopes overlap animated arm proxies in sampled frames: {failed}")
    if not RENDER.is_file() or RENDER.stat().st_size < 10_000:
        raise RuntimeError("Technical overview render was not created or is unexpectedly small")
    if not DETAIL_RENDER.is_file() or DETAIL_RENDER.stat().st_size < 10_000:
        raise RuntimeError("Representative module detail render was not created or is unexpectedly small")

    scene.render.filepath = str(RENDER)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT))

    report = {
        "schema_version": "1.0",
        "study": "compact_v2_sensor_wiring_visual_layer_v1",
        "status": "VISUAL_SENSOR_AND_WIRING_LAYER_BUILT_PRESENTATION_ONLY",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_scene": str(SOURCE.relative_to(ROOT)),
        "source_scene_sha256": source_hash,
        "output_scene": str(OUTPUT.relative_to(ROOT)),
        "output_scene_sha256": sha256(OUTPUT),
        "render": str(RENDER.relative_to(ROOT)),
        "render_sha256": sha256(RENDER),
        "detail_render": str(DETAIL_RENDER.relative_to(ROOT)),
        "detail_render_sha256": sha256(DETAIL_RENDER),
        "source_object_counts_preserved": {
            "base_cad_objects_before": source_base_count,
            "base_cad_objects_after": len(base_collection.all_objects),
            "animated_arm_proxy_objects_before": source_arm_count,
            "animated_arm_proxy_objects_after": len(arm_collection.all_objects),
            "vehicle_body_object_present": source_vehicle_body.name in bpy.data.objects,
        },
        "visual_layer": {
            "collection": COLLECTION_NAME,
            "new_object_count": len(created) + 2,
            "mesh_object_count": sum(obj.type == "MESH" for obj in created),
            "cable_curve_count": sum(obj.type == "CURVE" for obj in created),
            "technical_camera_count": 2,
            "role_counts": role_counts,
            "platforms": list(PLATFORMS),
        },
        "arm_proxy_screen": {
            "method": "positive-volume AABB overlap screen between solid sensor/enclosure/guard visual proxies and animated arm proxy meshes",
            "tested_frames": list(TEST_FRAMES),
            "results": overlap_summary,
            "all_sampled_solid_visual_arm_aabb_checks_clear": all(not item["solid_visual_arm_aabb_overlap_count"] for item in overlap_summary),
            "cable_curves_included": False,
        },
        "presentation_only_scope": {
            "generic_sensor_envelopes_only": True,
            "selected_sensor_hardware": False,
            "sensor_field_of_view_or_range_validated": False,
            "imu_or_localization_performance_validated": False,
            "electrical_pinout_or_voltage_defined": False,
            "cable_gauge_or_connector_selected": False,
            "emc_or_ip_rating_validated": False,
            "cable_curve_collision_validated": False,
            "mounting_load_or_structural_validation": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_authorized": False,
        },
        "limitations": [
            "The 2D ranging and proximity modules are generic visual envelopes; no supplier, model, optical performance, acoustic range or field of view is selected.",
            "The controller/IMU box does not define a processor, PCB, battery, electrical architecture, thermal design or communication interface.",
            "Cable curves illustrate routing intent only; conductor gauge, connector, pinout, bend-radius requirements, EMC, protection and dynamic strain relief are not validated.",
            "The sampled AABB check covers solid visual proxies against arm proxies only at five animation frames; it is not a full continuous collision or installation study.",
            "No wheel encoder is added because the existing axle-to-hub drive continuity remains unresolved in the source platform.",
            "The layer is not a BOM, detailed CAD design, sensor calibration, manufacturing definition or safety system.",
        ],
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "output_scene": report["output_scene"],
        "render": report["render"],
        "role_counts": role_counts,
        "visual_object_count": report["visual_layer"]["new_object_count"],
        "arm_proxy_screen": report["arm_proxy_screen"],
        "scope": report["presentation_only_scope"],
    }, indent=2))


if __name__ == "__main__":
    main()
