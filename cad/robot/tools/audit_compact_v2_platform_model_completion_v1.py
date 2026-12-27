#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Inventory the compact V2 parking-platform master scenes and engineering gates.

The audit intentionally separates presentation/geometry inventory from
mechanical approval. It opens native Blender scenes read-only, hashes the
source files, inventories mesh/object/collection counts, and imports explicit
readiness reports. A passing inventory never authorizes loading, FEA, or
fabrication.

Run from repository root:
    blender -b -t 2 --python cad/robot/tools/audit_compact_v2_platform_model_completion_v1.py
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
COMPACT_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
V5_SCENE = COMPACT_DIR / "elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend"
V8_SCENE = COMPACT_DIR / "front_arm_v8_joint_assembly_v1.blend"
SCENES = {
    "retracted_master": COMPACT_DIR / "elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend",
    "deployed_master": COMPACT_DIR / "elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend",
    "platforms_only_presentation": COMPACT_DIR / "elantra_se_2025_robot_presentation_platforms_only_v1.blend",
}
REPORTS = {
    "compact_v2_validation": ROOT / "cad/reports/robot/robot_compact_v2_validation.json",
    "v5_mechanical_readiness": ROOT / "cad/reports/robot/front_arm_v5_mechanical_readiness_gate_v1.json",
    "v5_load_path": ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json",
    "v5_v8_interface_registration": ROOT / "cad/reports/robot/front_arm_v5_v8_interface_registration_v1.json",
    "v8_global_integration": ROOT / "cad/reports/robot/front_arm_v8_z25_global_integration_v1.json",
    "v8_joint_assembly": ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_v1.json",
    "v8_joint_interface_validation": ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_interface_validation_v1.json",
    "v5_v8_interface_disposition": ROOT / "simulation/results/compact_v2_v5_v8_interface_disposition_v1.json",
    "separate_four_wheel_simulation": ROOT / "simulation/results/four_wheel_vehicle_lift_summary_v1.json",
}
ARCHITECTURE_DECISION = ROOT / "cad/reports/robot/compact_v2_lifting_architecture_baseline_v1.json"
OUTPUT_DIR = ROOT / "simulation/results/compact_v2_platform_model_completion_audit_v1"
OUTPUT_JSON = OUTPUT_DIR / "compact_v2_platform_model_completion_audit_v1.json"
OUTPUT_CSV = OUTPUT_DIR / "compact_v2_platform_model_object_inventory_v1.csv"

EXPECTED = {
    "retracted_master": {"objects": 198, "meshes": 176, "wheels": 4, "robot_prefixes": ("Front_Compact_v2_retracted_", "Rear_Compact_v2_retracted_")},
    "deployed_master": {"objects": 208, "meshes": 184, "wheels": 4, "robot_prefixes": ("Front_Compact_v2_deployed_", "Rear_Compact_v2_deployed_")},
    "platforms_only_presentation": {"objects": 233, "meshes": 187, "wheels": 4, "robot_prefixes": ()},
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def collection_inventory(collection: bpy.types.Collection) -> dict[str, Any]:
    children = [collection_inventory(child) for child in collection.children]
    objects = list(collection.objects)
    return {
        "name": collection.name,
        "direct_object_count": len(objects),
        "direct_mesh_count": sum(obj.type == "MESH" for obj in objects),
        "children": children,
    }


def scalar_scene_properties(scene: bpy.types.Scene) -> dict[str, Any]:
    wanted = (
        "target_vehicle", "vehicle_reference", "integration_configuration",
        "robot_reference", "robot_quantity_per_vehicle", "scene_purpose",
        "body_geometry_status", "visual_status", "clearance_status",
        "robot_platforms_note", "technical_source_scene", "geometry_status",
    )
    result: dict[str, Any] = {}
    for key in wanted:
        value = scene.get(key)
        if value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            result[key] = value
    return result


def mesh_bounds_world(obj: bpy.types.Object) -> tuple[list[float], list[float]] | None:
    if obj.type != "MESH":
        return None
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    if not points:
        return None
    lower = [round(float(min(point[i] for point in points)), 6) for i in range(3)]
    upper = [round(float(max(point[i] for point in points)), 6) for i in range(3)]
    return lower, upper


def scene_inventory(key: str, path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    objects = list(scene.objects)
    meshes = [obj for obj in objects if obj.type == "MESH"]
    type_counts = {
        kind: sum(obj.type == kind for obj in objects)
        for kind in sorted({obj.type for obj in objects})
    }
    names = [obj.name for obj in objects]
    wheel_names = sorted(name for name in names if name.endswith("_Tyre_195_65_R15"))
    body_names = sorted(name for name in names if name == "SE2025_Lower_Body_With_Wheel_Arches")
    collection_tree = [collection_inventory(child) for child in scene.collection.children]
    collection_lookup = {item["name"]: item for item in collection_tree}

    prefix_counts: dict[str, int] = {}
    for prefix in EXPECTED[key]["robot_prefixes"]:
        prefix_counts[prefix] = sum(
            obj.type == "MESH" and obj.name.startswith(prefix)
            for obj in objects
        )

    detailed_collection_counts = {
        name: {
            "objects": collection_lookup[name]["direct_object_count"],
            "meshes": collection_lookup[name]["direct_mesh_count"],
        }
        for name in (
            "Compact_v2_Actual_Base_CAD",
            "Compact_v2_Animated_Arm_Proxies",
            "Front_Lower_Control_Arms_One_Piece_Visual_Proxies",
            "Front_Suspension_OEM_Topology_Visual_Proxies",
            "Underbody_AABB_Keepout_Proxies",
            "Front_Left_Four_Stage_Telescopic_Boom_V5",
            "Front_Left_V5_Vertical_Lift_Carriage_V1",
            "Front_Left_Tip_Vertical_Drop_Stage_V3",
        ) if name in collection_lookup
    }

    checks = {
        "native_scene_object_count_matches_reference_inventory": len(objects) == EXPECTED[key]["objects"],
        "native_scene_mesh_count_matches_reference_inventory": len(meshes) == EXPECTED[key]["meshes"],
        "four_vehicle_tyre_meshes_present": len(wheel_names) == EXPECTED[key]["wheels"],
        "vehicle_lower_body_visual_present": bool(body_names),
    }
    if key in ("retracted_master", "deployed_master"):
        checks["front_robot_mesh_group_present"] = prefix_counts.get(EXPECTED[key]["robot_prefixes"][0], 0) > 0
        checks["rear_robot_mesh_group_present"] = prefix_counts.get(EXPECTED[key]["robot_prefixes"][1], 0) > 0
    if key == "platforms_only_presentation":
        checks["two_robot_base_cad_collection_present"] = "Compact_v2_Actual_Base_CAD" in collection_lookup
        checks["animated_arm_collection_explicitly_proxy"] = "Compact_v2_Animated_Arm_Proxies" in collection_lookup

    rows: list[dict[str, Any]] = []
    for obj in objects:
        bounds = mesh_bounds_world(obj)
        rows.append({
            "scene_key": key,
            "object_name": obj.name,
            "object_type": obj.type,
            "parent_name": obj.parent.name if obj.parent else None,
            "collection_names": ";".join(sorted(c.name for c in obj.users_collection)),
            "vertices": len(obj.data.vertices) if obj.type == "MESH" else 0,
            "edges": len(obj.data.edges) if obj.type == "MESH" else 0,
            "polygons": len(obj.data.polygons) if obj.type == "MESH" else 0,
            "bounds_min_xyz_scene_units": json.dumps(bounds[0]) if bounds else "",
            "bounds_max_xyz_scene_units": json.dumps(bounds[1]) if bounds else "",
        })

    summary = {
        "scene_key": key,
        "source_path": str(path.relative_to(ROOT)),
        "sha256": sha256_file(path),
        "scene_name": scene.name,
        "frame_current": scene.frame_current,
        "frame_range": [scene.frame_start, scene.frame_end],
        "object_count": len(objects),
        "mesh_count": len(meshes),
        "object_type_counts": type_counts,
        "vehicle_tyre_mesh_names": wheel_names,
        "vehicle_lower_body_mesh_names": body_names,
        "robot_mesh_prefix_counts": prefix_counts,
        "collection_tree": collection_tree,
        "selected_scene_properties": scalar_scene_properties(scene),
        "focused_collection_counts": detailed_collection_counts,
        "checks": checks,
        "inventory_checks_passed": all(checks.values()),
    }
    return summary, rows


def external_engineering_gates() -> dict[str, Any]:
    compact = load_json(REPORTS["compact_v2_validation"])
    readiness = load_json(REPORTS["v5_mechanical_readiness"])
    load_path = load_json(REPORTS["v5_load_path"])
    interface = load_json(REPORTS["v5_v8_interface_registration"])
    global_v8 = load_json(REPORTS["v8_global_integration"])
    joint = load_json(REPORTS["v8_joint_assembly"])
    joint_validation = load_json(REPORTS["v8_joint_interface_validation"])
    v5_v8_disposition = load_json(REPORTS["v5_v8_interface_disposition"])
    four_wheel = load_json(REPORTS["separate_four_wheel_simulation"])

    return {
        "compact_v2_basis": {
            "configuration": compact.get("configuration"),
            "robot_quantity_per_vehicle": compact.get("robot_quantity_per_vehicle"),
            "validation_status": compact.get("robot_parameters", {}).get("validation_status"),
            "declared_arm_count_per_robot": compact.get("robot_parameters", {}).get("arms", {}).get("count"),
            "body_geometry_status": compact.get("vehicle_reference"),
            "limitations": compact.get("limitations", []),
        },
        "v5_mechanical_readiness": {
            "status": readiness.get("status"),
            "gate_count": readiness.get("gate_count"),
            "gates_with_inputs_present": readiness.get("gates_with_inputs_present"),
            "gates_blocked": readiness.get("gates_blocked"),
            "blocked_gate_ids": readiness.get("blocked_gate_ids", []),
            "preliminary_mechanical_design_inputs_complete": readiness.get("preliminary_mechanical_design_inputs_complete"),
            "manufacturing_release_authorized": readiness.get("manufacturing_release_authorized"),
            "fea_authorized": readiness.get("fea_authorized"),
            "loaded_motion_authorized": readiness.get("loaded_motion_authorized"),
            "vehicle_lifting_authorized": readiness.get("vehicle_lifting_authorized"),
            "decision": readiness.get("decision"),
        },
        "v5_load_path": {
            "status": load_path.get("status"),
            "service_load_path_accepted": load_path.get("decision", {}).get("current_v5_carriage_accepted_as_load_bearing"),
            "guide_pair_accepted": load_path.get("decision", {}).get("D8_rod_pair_accepted_for_service_moment"),
            "independent_load_locks_defined": load_path.get("decision", {}).get("anti_backdrive_hardware_defined"),
            "vehicle_lifting_authorized": load_path.get("decision", {}).get("vehicle_lifting_authorized"),
            "required_architecture": load_path.get("vertical_load_screen", {}).get("required_architecture"),
        },
        "v5_v8_interface_registration": {
            "status": interface.get("status"),
            "direct_part_correspondence": interface.get("registration_interpretation", {}).get("direct_part_correspondence"),
            "direct_v8_to_v5_compatibility": interface.get("engineering_assessment", {}).get("v8_saddle_or_ear_directly_compatible_with_v5"),
            "existing_boss_channel_overlap_mm3": interface.get("existing_v5_geometry_overlap_diagnostic", {}).get("exact_boolean_intersection_volume_mm3"),
            "authorization": interface.get("authorization", {}),
        },
        "v8_global_integration": {
            "status": global_v8.get("status"),
            "direct_host_correspondence": global_v8.get("interface_geometry_comparison", {}).get("direct_host_correspondence_found"),
            "external_ears_compatible_without_rework": global_v8.get("engineering_assessment", {}).get("external_ears_z25_compatible_without_rework"),
            "root_shift_mm": global_v8.get("scenario", {}).get("assumed_root_z_offset_mm"),
            "authorization": global_v8.get("authorization", {}),
        },
        "v8_joint_assembly": {
            "status": joint.get("status"),
            "weld_to_saddle_interference_finding": joint.get("assembly_findings", {}).get("weld_to_saddle"),
            "decision": joint.get("decision"),
            "authorization": joint.get("authorization", {}),
            "interface_validation_status": joint_validation.get("status"),
        },
        "v5_v8_interface_disposition": {
            "status": v5_v8_disposition.get("status"),
            "all_checks_passed": v5_v8_disposition.get("all_checks_passed"),
            "host_section_comparison": v5_v8_disposition.get("host_section_comparison"),
            "static_saddle_weld_relief": v5_v8_disposition.get("static_saddle_weld_relief"),
            "assembly_and_access": v5_v8_disposition.get("assembly_and_access"),
            "disposition": v5_v8_disposition.get("disposition"),
            "authorizations": v5_v8_disposition.get("authorizations", {}),
        },
        "separate_four_wheel_tr24x5_simulation": {
            "model": four_wheel.get("model"),
            "source": four_wheel.get("source"),
            "all_checks_passed": four_wheel.get("all_checks_passed"),
            "checks": four_wheel.get("checks", {}),
            "limitations": four_wheel.get("limitations", []),
            "classification": "SEPARATE_TR24X5_WHEEL_LIFT_SIMULATION_NOT_THE_COMPACT_V2_ARM_PLATFORM_MASTER_ASSEMBLY",
        },
    }


def main() -> None:
    scene_summaries: list[dict[str, Any]] = []
    inventory_rows: list[dict[str, Any]] = []
    for key, path in SCENES.items():
        summary, rows = scene_inventory(key, path)
        scene_summaries.append(summary)
        inventory_rows.extend(rows)

    bpy.ops.wm.open_mainfile(filepath=str(V5_SCENE))
    v5_scene = bpy.context.scene
    v5_objects = list(v5_scene.objects)
    v5_collections = {collection.name: len(collection.objects) for collection in bpy.data.collections}
    v5_summary = {
        "source_path": str(V5_SCENE.relative_to(ROOT)),
        "sha256": sha256_file(V5_SCENE),
        "object_count": len(v5_objects),
        "mesh_count": sum(obj.type == "MESH" for obj in v5_objects),
        "collection_object_counts": v5_collections,
        "front_left_arm_controls_present": all(
            bpy.data.objects.get(name) is not None
            for name in ("Front_Left_Lift_Control_V5", "Front_Left_Yaw_Control_V5", "Front_Left_Telescopic_Base_Control_V5")
        ),
        "vehicle_tyre_count": sum(obj.name.endswith("_Tyre_195_65_R15") for obj in v5_objects),
        "scope": "One front-left detailed arm and the vehicle scene; not four completed arms or two completed robots.",
    }

    bpy.ops.wm.open_mainfile(filepath=str(V8_SCENE))
    v8_scene_objects = list(bpy.context.scene.objects)
    v8_summary = {
        "source_path": str(V8_SCENE.relative_to(ROOT)),
        "sha256": sha256_file(V8_SCENE),
        "object_count": len(v8_scene_objects),
        "mesh_count": sum(obj.type == "MESH" for obj in v8_scene_objects),
        "mesh_object_names": sorted(obj.name for obj in v8_scene_objects if obj.type == "MESH"),
        "scope": "Isolated RHS/saddle/weld scenario; not a full arm or an accepted V5 attachment.",
    }

    gates = external_engineering_gates()
    architecture_decision = json.loads(ARCHITECTURE_DECISION.read_text(encoding="utf-8"))
    if architecture_decision.get("status") != "PROVISIONAL_WORKING_BASELINE_FROZEN_GEOMETRY_ONLY":
        raise RuntimeError("Compact V2 lifting architecture baseline decision is missing or not in the expected state")
    decision_document = ROOT / architecture_decision["decision_document"]
    if not decision_document.is_file():
        raise FileNotFoundError(decision_document)
    inventory_passed = all(scene["inventory_checks_passed"] for scene in scene_summaries)
    inventory_passed = inventory_passed and v5_summary["front_left_arm_controls_present"] and v8_summary["mesh_count"] == 4
    v5_gate_blocked = gates["v5_mechanical_readiness"]["gates_blocked"] > 0
    interface_blocked = gates["v5_v8_interface_registration"]["direct_v8_to_v5_compatibility"] is not True
    v8_joint_blocked = "interference" in str(gates["v8_joint_assembly"]["status"]).lower()

    report = {
        "case": "compact_v2_platform_model_completion_audit_v1",
        "status": "INVENTORY_PASS_ENGINEERING_INTEGRATION_BLOCKED" if inventory_passed and (v5_gate_blocked or interface_blocked or v8_joint_blocked) else (
            "INVENTORY_PASS_ENGINEERING_REVIEW_REQUIRED" if inventory_passed else "INVENTORY_FAILED_OR_INCOMPLETE"
        ),
        "scope": "Compact V2 mobile parking-platform master scenes and their latest front-arm V5/V8 engineering gates.",
        "units": "Blender scene units; compact master files are in metres, source part naming and report values may use millimetres.",
        "interpretation": (
            "This audit verifies native scene presence and inventories objects. It does not convert presentation proxies into physical components, "
            "does not certify the vehicle reference, and does not authorize load-bearing motion, FEA, manufacturing or vehicle lifting. "
            "The four-wheel TR24x5 simulation is reported separately because it is not the compact V2 arm-platform master assembly."
        ),
        "authoritative_released_full_platform_assembly_present": False,
        "compact_v2_master_scenes": scene_summaries,
        "latest_detailed_front_left_arm_scene": v5_summary,
        "isolated_v8_joint_scene": v8_summary,
        "engineering_gates": gates,
        "completion_findings": [
            "Retracted and deployed compact V2 vehicle/robot integration scenes exist and include both front and rear robot mesh groups.",
            "The presentation-only platforms scene contains two compact base CAD assemblies, but its 32 arm objects are animated arm proxies, not the detailed V5 mechanisms.",
            "The detailed V5 vertical-lift/telescopic/tip-drop scene is one front-left arm integration, not four completed load-bearing arms.",
            "The V5 readiness gate has all six prerequisites blocked; the current V5 carriage/load path is not accepted for service load.",
            "The original V8 RHS/saddle scene still records weld-to-saddle interference; a separate relief variant passes a static geometry-only intersection screen, but its installation/access paths remain blocked and it has no direct physical correspondence with the V5 host.",
            "The V5/V8 disposition confirms a 54 x 16 mm nominal open U host versus an assumed 76 x 88 mm closed RHS; the V8 geometry remains isolated and no adapter transfer is authorized.",
            "A separate four-wheel TR24x5 MuJoCo simulation passes its own numerical checks, but it is not the compact V2 platform master assembly and retains rigid-chassis/ideal-transmission limitations.",
            "The compact V2 raised-pivot/telescopic sidewall-arm family is now recorded as the provisional geometry baseline; the TR24x5 tread-roller lift remains a separate alternative/test-bench lineage.",
            "Therefore the full mobile parking-platform CAD model is not complete or released."
        ],
        "lifting_architecture_decision": architecture_decision,
        "next_work": [
            {"priority": "P1", "task": "Resolve the remaining mechanical readiness gates for the selected geometry family using physical chassis metrology, verified loads, rated guidance, bearing retention, attachment and independent positive load locks."},
            {"priority": "P2", "task": "Disposition recorded: the isolated V8 relief variant passes a static overlap screen, but host mismatch and access/installation remain unresolved. Do not integrate an adapter; after P1 host metrology, start a new interface study from the measured V5 member."},
            {"priority": "P3", "task": "After one corner assembly is reviewed, instantiate and mirror the validated mechanism to all four wheel positions, then re-run full-cycle exact collision and load-path checks."},
            {"priority": "P4", "task": "Complete two-platform mobility, controls, fault handling, sensing, mission simulation and physical proof testing as separate release gates."}
        ],
        "inventory_checks_passed": inventory_passed,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(inventory_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(inventory_rows)
    print(json.dumps({
        "status": report["status"],
        "inventory_checks_passed": inventory_passed,
        "master_scenes": [{"scene": item["scene_key"], "objects": item["object_count"], "meshes": item["mesh_count"], "checks": item["checks"]} for item in scene_summaries],
        "v5_detailed_scene": v5_summary,
        "v8_joint_scene": v8_summary,
        "v5_gate_blocked": gates["v5_mechanical_readiness"]["gates_blocked"],
        "v5_v8_compatible": gates["v5_v8_interface_registration"]["direct_v8_to_v5_compatibility"],
        "v8_joint_status": gates["v8_joint_assembly"]["status"],
        "object_rows": len(inventory_rows),
        "json": str(OUTPUT_JSON),
        "csv": str(OUTPUT_CSV),
    }, indent=2))


if __name__ == "__main__":
    main()
