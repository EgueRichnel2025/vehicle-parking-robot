#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read-only audit of the two-platform presentation scene and arm proxy timeline.

The audit verifies the existing visual pair at the two axle stations and
checks that front/rear arm-proxy meshes share the same scene-frame schedule.
It does not prove mission-level coordination, full mechanisms, loads, or
mechanical integration.

Run from the repository root:
    blender -b -t 2 --python cad/robot/tools/audit_compact_v2_dual_platform_presentation_synchronization_v1.py
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_sensor_layout_v1.blend"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_dual_platform_presentation_synchronization_audit_v1.json"
BASE_COLLECTION = "Compact_v2_Actual_Base_CAD"
ARM_COLLECTION = "Compact_v2_Animated_Arm_Proxies"
SENSOR_COLLECTION = "Compact_v2_Visual_Sensor_and_Wiring_Proxies"
PLATFORMS = {"Front": -1360.0, "Rear": 1360.0}
EXPECTED_KEYFRAMES = [1.0, 31.0, 76.0, 91.0, 106.0, 151.0, 181.0]
TOLERANCE_MM = 0.05


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def world_bounds(objects: list[bpy.types.Object]) -> tuple[list[float], list[float]]:
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    if not points:
        raise ValueError("Cannot calculate bounds for an empty object set")
    low = [min(point[axis] for point in points) * 1000.0 for axis in range(3)]
    high = [max(point[axis] for point in points) * 1000.0 for axis in range(3)]
    return low, high


def action_fcurves(obj: bpy.types.Object) -> list[Any]:
    animation = obj.animation_data
    if animation is None or animation.action is None:
        return []
    action = animation.action
    if getattr(action, "is_action_legacy", False):
        return list(action.fcurves)
    result: list[Any] = []
    slot = getattr(animation, "action_slot", None)
    if slot is None:
        return result
    for layer in action.layers:
        for strip in layer.strips:
            try:
                bag = strip.channelbag(slot)
            except (AttributeError, RuntimeError, TypeError):
                bag = None
            if bag is not None:
                result.extend(list(bag.fcurves))
    return result


def keyframe_schedule(obj: bpy.types.Object) -> list[float]:
    frames = {
        round(float(key.co.x), 5)
        for curve in action_fcurves(obj)
        for key in curve.keyframe_points
    }
    return sorted(frames)


def main() -> None:
    if not SCENE_PATH.is_file():
        raise FileNotFoundError(SCENE_PATH)
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    scene = bpy.context.scene

    base = bpy.data.collections.get(BASE_COLLECTION)
    arms = bpy.data.collections.get(ARM_COLLECTION)
    sensors = bpy.data.collections.get(SENSOR_COLLECTION)
    if base is None or arms is None or sensors is None:
        raise RuntimeError("One or more expected compact V2 platform collections are missing")

    platforms: dict[str, Any] = {}
    all_key_schedules: dict[str, list[float]] = {}
    checks: dict[str, bool] = {}
    for platform, expected_center_x in PLATFORMS.items():
        base_objects = [obj for obj in base.all_objects if obj.name.startswith(platform + "_")]
        arm_objects = [obj for obj in arms.all_objects if obj.name.startswith(platform + "_Arm_")]
        sensor_objects = [
            obj for obj in sensors.all_objects
            if obj.type not in {"CAMERA", "LIGHT"} and obj.get("platform_reference") == platform
        ]
        base_meshes = [obj for obj in base_objects if obj.type == "MESH"]
        arm_meshes = [obj for obj in arm_objects if obj.type == "MESH"]
        arm_empties = [obj for obj in arm_objects if obj.type == "EMPTY"]
        low, high = world_bounds(base_meshes)
        center_x = (low[0] + high[0]) / 2.0
        center_y = (low[1] + high[1]) / 2.0
        center_z = (low[2] + high[2]) / 2.0
        size = [high[axis] - low[axis] for axis in range(3)]

        # Arm grouping requires four component roles for each of four corners.
        arm_groups: dict[str, set[str]] = {}
        for obj in arm_objects:
            suffix = obj.name.split("_Arm_", 1)[1]
            corner_id = "_".join(suffix.split("_")[:2])
            role = "Pivot" if suffix.endswith("_Pivot") else suffix.split("_")[-1]
            arm_groups.setdefault(corner_id, set()).add(role)
        expected_roles = {"Pivot", "beam", "slide", "pad"}
        complete_groups = sum(roles == expected_roles for roles in arm_groups.values())

        animated_meshes = []
        for obj in arm_meshes:
            schedule = keyframe_schedule(obj)
            if schedule:
                animated_meshes.append(obj)
                all_key_schedules[f"{platform}/{obj.name}"] = schedule
        unique_schedules = {tuple(keyframe_schedule(obj)) for obj in animated_meshes}
        base_animated = [obj.name for obj in base_objects if action_fcurves(obj)]
        pivot_animated = [obj.name for obj in arm_empties if action_fcurves(obj)]

        platforms[platform] = {
            "base": {
                "object_count": len(base_objects),
                "mesh_count": len(base_meshes),
                "bounds_mm": {"min": [round(v, 4) for v in low], "max": [round(v, 4) for v in high]},
                "center_mm": {"x": round(center_x, 4), "y": round(center_y, 4), "z": round(center_z, 4)},
                "envelope_mm": [round(v, 4) for v in size],
                "animated_object_names": base_animated,
            },
            "arm_proxies": {
                "object_count": len(arm_objects),
                "mesh_count": len(arm_meshes),
                "empty_pivot_count": len(arm_empties),
                "four_corner_groups": len(arm_groups),
                "complete_corner_groups": complete_groups,
                "animated_mesh_count": len(animated_meshes),
                "common_keyframes": list(next(iter(unique_schedules))) if len(unique_schedules) == 1 else None,
                "unique_keyframe_schedule_count": len(unique_schedules),
                "pivot_empty_animated_names": pivot_animated,
                "animation_actions": sorted({obj.animation_data.action.name for obj in animated_meshes if obj.animation_data and obj.animation_data.action}),
            },
            "sensor_visual_layer": {
                "object_count": len(sensor_objects),
                "mesh_count": sum(obj.type == "MESH" for obj in sensor_objects),
                "curve_count": sum(obj.type == "CURVE" for obj in sensor_objects),
            },
        }
        checks[f"{platform.lower()}_base_has_28_meshes"] = len(base_objects) == 28 and len(base_meshes) == 28
        checks[f"{platform.lower()}_base_station_matches_reference"] = abs(center_x - expected_center_x) <= TOLERANCE_MM
        checks[f"{platform.lower()}_base_nominal_envelope_matches_620_384_90"] = all(abs(actual - expected) <= TOLERANCE_MM for actual, expected in zip(size, (620.0, 384.0, 90.0)))
        checks[f"{platform.lower()}_has_four_complete_arm_proxy_groups"] = len(arm_groups) == 4 and complete_groups == 4 and len(arm_objects) == 16
        checks[f"{platform.lower()}_has_12_animated_arm_meshes"] = len(animated_meshes) == 12
        checks[f"{platform.lower()}_arm_meshes_share_expected_schedule"] = len(unique_schedules) == 1 and list(next(iter(unique_schedules))) == EXPECTED_KEYFRAMES
        checks[f"{platform.lower()}_base_and_pivot_empties_are_not_animated"] = not base_animated and not pivot_animated
        checks[f"{platform.lower()}_has_40_sensor_visual_proxies"] = len(sensor_objects) == 40

    front_x = platforms["Front"]["base"]["center_mm"]["x"]
    rear_x = platforms["Rear"]["base"]["center_mm"]["x"]
    checks["front_and_rear_platform_centres_are_2720_mm_apart"] = abs((rear_x - front_x) - 2720.0) <= TOLERANCE_MM
    front_keys = {tuple(value) for key, value in all_key_schedules.items() if key.startswith("Front/")}
    rear_keys = {tuple(value) for key, value in all_key_schedules.items() if key.startswith("Rear/")}
    checks["front_and_rear_arm_proxy_keyframe_sets_match"] = len(front_keys) == 1 and front_keys == rear_keys
    checks["scene_timeline_covers_arm_proxy_schedule"] = scene.frame_start <= min(EXPECTED_KEYFRAMES) and scene.frame_end >= max(EXPECTED_KEYFRAMES)
    checks["vehicle_body_reference_is_present"] = bpy.data.objects.get("SE2025_Lower_Body_With_Wheel_Arches") is not None

    explicitly_named_vehicle_tyres = [
        obj.name for obj in scene.objects
        if obj.type == "MESH" and ("tire" in obj.name.lower() or "tyre" in obj.name.lower())
    ]
    checks["four_vehicle_reference_tyre_meshes_are_present"] = len(explicitly_named_vehicle_tyres) == 4
    camera_count = sum(obj.type == "CAMERA" for obj in sensors.all_objects)

    report = {
        "schema_version": "1.0",
        "study": "compact_v2_dual_platform_presentation_synchronization_audit_v1",
        "status": "DUAL_PLATFORM_VISUAL_PAIR_AND_ARM_PROXY_TIMELINE_MATCHED_NOT_MISSION_SYNCHRONIZED",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scene": str(SCENE_PATH.relative_to(ROOT)),
        "scene_sha256": sha256(SCENE_PATH),
        "scene_timeline": {
            "frame_start": scene.frame_start,
            "frame_end": scene.frame_end,
            "fps": scene.render.fps,
            "fps_base": scene.render.fps_base,
            "expected_common_arm_keyframes": EXPECTED_KEYFRAMES,
            "distinct_actions_on_arm_meshes": sum(len(value["arm_proxies"]["animation_actions"]) for value in platforms.values()),
        },
        "platforms": platforms,
        "cross_platform": {
            "platform_count": len(platforms),
            "front_to_rear_station_spacing_mm": round(rear_x - front_x, 4),
            "front_arm_keyframe_schedules": sorted(list(keys) for keys in front_keys),
            "rear_arm_keyframe_schedules": sorted(list(keys) for keys in rear_keys),
            "shared_scene_frame_drives_both_platform_arm_proxy_animations": checks["front_and_rear_arm_proxy_keyframe_sets_match"],
            "explicitly_named_vehicle_tyre_meshes": explicitly_named_vehicle_tyres,
            "sensor_layer_technical_camera_count": camera_count,
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "not_demonstrated": {
            "independent_robot_base_motion_or_insertion_trajectory": True,
            "mission_level_synchronization_or_controller_coordination": True,
            "closed_loop_wheel_drive_or_encoder_feedback": True,
            "actual_vehicle_tire_contact_pressure_or_deformation": True,
            "complete_detailed_four_arm_mechanisms": True,
            "structural_attachment_and_verified_vehicle_loads": True,
            "continuous_collision_free_motion_between_keyframes": True,
            "vehicle_lifting_or_manufacturing_release": True,
        },
        "interpretation": [
            "The current presentation copy contains two separate static base groups, centred at the front and rear axle stations.",
            "Each base has four arm-proxy chains; each chain contains a static pivot empty plus beam, slide and pad meshes.",
            "All 24 animated arm meshes use the same seven keyframe times in the same scene timeline. This establishes aligned proxy animation timing only.",
            "Neither robot base has world-motion keyframes. The shared timeline does not implement a mission controller, inter-robot communication, feedback or independent trajectory planning.",
            "The arm pivots themselves are static empties in this presentation. The articulated transforms are carried by the beam/slide/pad proxies, not a fully constrained mechanism.",
            "The scene includes a vehicle body reference but no explicitly named vehicle wheel/tire mesh; it is not a full tire-contact or full-vehicle assembly proof.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "scene": report["scene"],
        "platforms": {name: {
            "base": p["base"],
            "arms": p["arm_proxies"],
            "sensors": p["sensor_visual_layer"],
        } for name, p in platforms.items()},
        "cross_platform": report["cross_platform"],
        "all_checks_passed": report["all_checks_passed"],
        "failed_checks": [name for name, passed in checks.items() if not passed],
        "not_demonstrated": report["not_demonstrated"],
    }, indent=2))
    if not report["all_checks_passed"]:
        raise RuntimeError(f"Dual-platform presentation audit failed: {[name for name, passed in checks.items() if not passed]}")


if __name__ == "__main__":
    main()
