#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the compact V2 sensor visual-layer scene.

This is a scene-integrity check, not a mechanical, electrical or collision
qualification. It verifies object inventory and presentation-only metadata.

Run from the repository root:
    blender -b -t 2 --python cad/robot/tools/validate_compact_v2_sensor_wiring_visual_layer_v1.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_sensor_layout_v1.blend"
REPORT = ROOT / "cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1.json"
OUTPUT = ROOT / "cad/reports/robot/compact_v2_sensor_wiring_visual_layer_v1_validation.json"
COLLECTION = "Compact_v2_Visual_Sensor_and_Wiring_Proxies"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if not SCENE.is_file() or not REPORT.is_file():
        raise FileNotFoundError("Generated scene or source report is missing")
    build_report: dict[str, Any] = json.loads(REPORT.read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))

    scene = bpy.context.scene
    collection = bpy.data.collections.get(COLLECTION)
    base = bpy.data.collections.get("Compact_v2_Actual_Base_CAD")
    arms = bpy.data.collections.get("Compact_v2_Animated_Arm_Proxies")
    if collection is None or base is None or arms is None:
        raise RuntimeError("One or more expected collections are missing after independent reopen")

    objects = list(collection.all_objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    curves = [obj for obj in objects if obj.type == "CURVE"]
    cameras = [obj for obj in objects if obj.type == "CAMERA"]
    visual_proxies = [obj for obj in objects if obj.type not in {"CAMERA", "LIGHT"}]

    roles: dict[str, int] = {}
    for obj in visual_proxies:
        role = str(obj.get("component_role", "UNCLASSIFIED"))
        roles[role] = roles.get(role, 0) + 1

    checks = {
        "source_output_scene_hash_matches_build_report": sha256(SCENE) == build_report["output_scene_sha256"],
        "sensor_visual_collection_present": collection.name == COLLECTION,
        "visual_proxy_objects_have_status_marker": len(visual_proxies) == 80 and all(obj.get("status") == "VISUAL_PROXY_ONLY" for obj in visual_proxies),
        "mesh_curve_camera_counts_match": len(meshes) == 72 and len(curves) == 8 and len(cameras) == 2,
        "base_cad_collection_unchanged": len(base.all_objects) == 56,
        "animated_arm_collection_unchanged": len(arms.all_objects) == 32,
        "vehicle_body_object_still_present": bpy.data.objects.get("SE2025_Lower_Body_With_Wheel_Arches") is not None,
        "all_sensor_hardware_remains_unselected": all(obj.get("selected_hardware") in (False, None) for obj in visual_proxies),
        "all_visual_components_remain_unreleased": all(obj.get("mechanical_release_authorized") in (False, None) for obj in visual_proxies),
        "both_technical_cameras_are_hidden_in_viewport": len(cameras) == 2 and all(obj.hide_get() for obj in cameras),
        "scene_level_presentation_only_marker_present": scene.get("sensor_layout_status") == "VISUAL_SENSOR_AND_WIRING_LAYER_BUILT_PRESENTATION_ONLY",
        "scene_level_mechanical_release_false": scene.get("mechanical_release_authorized") is False,
    }

    report = {
        "schema_version": "1.0",
        "validation": "compact_v2_sensor_wiring_visual_layer_v1_independent_reopen",
        "status": "INDEPENDENT_REOPEN_SCENE_INVENTORY_PASSED_PRESENTATION_ONLY",
        "scene": str(SCENE.relative_to(ROOT)),
        "scene_sha256": sha256(SCENE),
        "build_report": str(REPORT.relative_to(ROOT)),
        "collection": COLLECTION,
        "counts": {
            "collection_objects": len(objects),
            "visual_proxy_objects": len(visual_proxies),
            "mesh_objects": len(meshes),
            "cable_curve_objects": len(curves),
            "technical_cameras": len(cameras),
            "base_cad_objects": len(base.all_objects),
            "animated_arm_proxy_objects": len(arms.all_objects),
        },
        "component_role_counts": roles,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "scope": {
            "independent_scene_reopen_and_inventory": True,
            "mechanical_fit_validated": False,
            "cable_routing_or_collision_validated": False,
            "sensor_performance_validated": False,
            "electrical_design_validated": False,
            "manufacturing_release_authorized": False,
            "vehicle_lifting_authorized": False,
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["all_checks_passed"]:
        raise RuntimeError(f"Independent sensor visual-layer scene validation failed: {[k for k,v in checks.items() if not v]}")


if __name__ == "__main__":
    main()
