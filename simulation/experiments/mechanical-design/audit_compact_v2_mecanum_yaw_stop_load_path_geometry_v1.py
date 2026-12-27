#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Inventory CAD assembly-tree and geometric envelopes along the yaw-stop load path.

This is a geometry/metadata audit, not a structural calculation. It records
which bodies are Boolean-integrated and which relationships are Blender
transform parenting only, so assembly-tree links are not mistaken for physical
joints or qualified load-transfer interfaces.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import bpy

ROOT = Path(__file__).resolve().parents[3]
ASSEMBLY = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
REPORTS = ROOT / "cad/reports/robot"
OUTPUT = REPORTS / "compact_v2_mecanum_yaw_stop_load_path_geometry_audit_v1.json"
VARIANTS = (
    {
        "tag": "4x2-baseline",
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json",
    },
    {
        "tag": "6x3",
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1_validation.json",
    },
    {
        "tag": "8x4",
        "scene": ASSEMBLY / "compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_8x4_study_v1.blend",
        "build": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1.json",
        "validation": REPORTS / "compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1_validation.json",
    },
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    try:
        return [json_safe(item) for item in value]
    except TypeError:
        return str(value)


def object_record(obj: bpy.types.Object) -> dict[str, Any]:
    return {
        "name": obj.name,
        "object_type": obj.type,
        "dimensions_mm": [round(float(value) * 1000.0, 6) for value in obj.dimensions],
        "parent_name": obj.parent.name if obj.parent else None,
        "parent_type": obj.parent_type if obj.parent else None,
        "parent_is_transform_tree_only_not_a_physical_joint_definition": bool(obj.parent is not None),
        "material_names": [material.name if material else None for material in getattr(obj.data, "materials", [])],
        "vertex_count": len(obj.data.vertices) if obj.type == "MESH" else 0,
        "polygon_count": len(obj.data.polygons) if obj.type == "MESH" else 0,
        "joint_definition_metadata_keys_present": sorted(
            key for key in obj.keys()
            if key.lower() in {"joint_type", "physical_joint_type", "joint_definition", "joint_geometry", "joint_dimensions", "fastener_spec", "bolt_spec", "weld_spec", "press_fit_spec", "spline_spec", "keyway_spec"}
        ),
        "metadata": {
            key: json_safe(obj[key])
            for key in obj.keys()
            if key in {
                "positive_yaw_stops_integrated", "fixed_stop_boss_count", "stop_boss_union_overlap_mm",
                "integral_yaw_stop_flag", "flag_width_mm", "flag_thickness_mm", "flag_radial_extent_mm",
                "stop_collar_od_bore_mm", "rotary_spindle_passage_diameter_mm",
            }
        },
    }


def main() -> None:
    variant_records = []
    checks: dict[str, bool] = {}
    for variant in VARIANTS:
        for path in (variant["scene"], variant["build"], variant["validation"]):
            if not path.is_file():
                raise FileNotFoundError(path)
        build = json.loads(variant["build"].read_text(encoding="utf-8"))
        validation = json.loads(variant["validation"].read_text(encoding="utf-8"))
        scene_hash = sha256(variant["scene"])
        if scene_hash != build.get("output_scene_sha256") or scene_hash != validation.get("scene_sha256"):
            raise RuntimeError(f"Scene provenance mismatch for {variant['tag']}")
        if validation.get("all_checks_passed") is not True:
            raise RuntimeError(f"Independent stop geometry validation is not green for {variant['tag']}")

        bpy.ops.wm.open_mainfile(filepath=str(variant["scene"]))
        modules = build["stop_architecture"]["module_positions"]
        if len(modules) != 8:
            raise RuntimeError(f"Expected eight module records for {variant['tag']}")
        records = []
        for module in modules:
            yoke = bpy.data.objects.get(module["yoke"])
            bridge = bpy.data.objects.get(module["bridge"])
            rotor = bpy.data.objects.get(module["rotor"])
            spindle = bpy.data.objects.get(module["spindle"])
            if any(obj is None for obj in (yoke, bridge, rotor, spindle)):
                raise RuntimeError(f"Missing load-path object in {variant['tag']}: {module}")
            records.append({
                "robot": module["robot"],
                "sx": module["sx"],
                "sy": module["sy"],
                "support_bridge": object_record(bridge),
                "lift_yoke": object_record(yoke),
                "lift_yoke_release_metadata": {
                    key: json_safe(yoke.get(key))
                    for key in ("physical_component", "dimensioned_for_fabrication", "structural_release", "bearing_or_liner_selected", "manufacturing_release_authorized", "rotary_joint_structurally_approved")
                },
                "rotating_spindle": object_record(spindle),
                "rotor_root": {
                    "name": rotor.name,
                    "object_type": rotor.type,
                    "parent_name": rotor.parent.name if rotor.parent else None,
                    "parent_type": rotor.parent_type if rotor.parent else None,
                },
                "stop_boss_centres_yoke_local_mm": module["stop_boss_centres_yoke_local_mm"],
                "stop_boss_dimensions_mm": module["stop_boss_dimensions_mm"],
                "stop_tangential_offset_mm": module["stop_tangential_offset_mm"],
            })

        bridge_parents_match = all(
            item["support_bridge"]["parent_name"] == item["lift_yoke"]["name"]
            for item in records
        )
        spindle_parents_match = all(
            item["rotating_spindle"]["parent_name"] == item["rotor_root"]["name"]
            for item in records
        )
        bridge_dims = {tuple(item["support_bridge"]["dimensions_mm"]) for item in records}
        yoke_dims = {tuple(item["lift_yoke"]["dimensions_mm"]) for item in records}
        all_bosses_integrated = all(
            item["support_bridge"]["metadata"].get("positive_yaw_stops_integrated") is True
            and item["support_bridge"]["metadata"].get("fixed_stop_boss_count") == 2
            and item["support_bridge"]["metadata"].get("stop_boss_union_overlap_mm") == 0.1
            for item in records
        )
        all_flags_integrated = all(
            item["rotating_spindle"]["metadata"].get("integral_yaw_stop_flag") is True
            for item in records
        )
        checks[variant["tag"] + "_eight_modules_present"] = len(records) == 8
        checks[variant["tag"] + "_bridge_transform_parent_is_yoke"] = bridge_parents_match
        checks[variant["tag"] + "_spindle_transform_parent_is_rotor"] = spindle_parents_match
        checks[variant["tag"] + "_two_stop_bosses_boolean_integrated"] = all_bosses_integrated
        checks[variant["tag"] + "_rotating_flag_boolean_integrated"] = all_flags_integrated
        checks[variant["tag"] + "_bridge_and_yoke_envelopes_are_consistent_across_modules"] = len(bridge_dims) == 1 and len(yoke_dims) == 1
        checks[variant["tag"] + "_no_explicit_bridge_to_yoke_joint_metadata"] = all(
            not item["support_bridge"]["joint_definition_metadata_keys_present"]
            and not item["lift_yoke"]["joint_definition_metadata_keys_present"]
            for item in records
        )
        checks[variant["tag"] + "_no_explicit_spindle_to_rotor_joint_metadata"] = all(
            not item["rotating_spindle"]["joint_definition_metadata_keys_present"]
            for item in records
        )
        checks[variant["tag"] + "_yoke_rotary_joint_and_structural_release_remain_false"] = all(
            item["lift_yoke_release_metadata"].get("physical_component") is False
            and item["lift_yoke_release_metadata"].get("dimensioned_for_fabrication") is False
            and item["lift_yoke_release_metadata"].get("structural_release") is False
            and item["lift_yoke_release_metadata"].get("rotary_joint_structurally_approved") is False
            and item["lift_yoke_release_metadata"].get("manufacturing_release_authorized") is False
            for item in records
        )

        variant_records.append({
            "variant": variant["tag"],
            "scene": str(variant["scene"].relative_to(ROOT)),
            "scene_sha256": scene_hash,
            "independent_geometry_validation_report": str(variant["validation"].relative_to(ROOT)),
            "independent_geometry_validation_passed": validation["all_checks_passed"],
            "module_count": len(records),
            "bridge_envelope_dimensions_mm_unique": [list(value) for value in sorted(bridge_dims)],
            "yoke_envelope_dimensions_mm_unique": [list(value) for value in sorted(yoke_dims)],
            "bridge_parent_relationship_is_transform_hierarchy_only": "all_bridges_parented_to_yokes" if bridge_parents_match else "MIXED",
            "spindle_parent_relationship_is_transform_hierarchy_only": "all_spindles_parented_to_rotor_roots" if spindle_parents_match else "MIXED",
            "all_fixed_bosses_boolean_integrated_into_bridge": all_bosses_integrated,
            "all_rotating_flags_boolean_integrated_into_spindle": all_flags_integrated,
            "modules": records,
        })

    checks["bridge_and_spindle_material_labels_are_explicit_proxies"] = all(
        all(any("proxy" in (name or "").lower() for name in item[part]["material_names"])
            for item in variant["modules"] for part in ("support_bridge", "rotating_spindle"))
        for variant in variant_records
    )
    limitations = [
        "Blender parent relationships are transform hierarchy, not evidence of bolts, welds, press fits, keys, splines, bearing contact or a physically qualified load path.",
        "The bridge and yoke dimensions are overall mesh bounding-box envelopes, not effective net sections, section moduli, fastener-group geometry or local fillet measurements.",
        "The spindle bounding box includes the stop dog/collar and is not the shaft cross-section; no torsional section modulus is inferred from the overall object dimensions.",
        "The yoke's rotary_joint_structurally_approved, physical_component, dimensioned_for_fabrication and structural_release flags are explicitly false; the bridge and spindle material labels explicitly say proxy, while the yoke's 'alloy' label does not identify a grade or allowable.",
        "No structural alloy grade, heat treatment, allowable, joint preload, fastener grade or manufacturing process is selected for the load path.",
        "The audit confirms geometry/assembly metadata only and does not calculate stress, capacity, deflection, fatigue or impact survival.",
    ]
    result = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_stop_load_path_geometry_audit_v1",
        "status": "LOAD_PATH_GEOMETRY_INVENTORY_PASS_PHYSICAL_JOINTS_UNQUALIFIED" if all(checks.values()) else "LOAD_PATH_GEOMETRY_AUDIT_REQUIRES_REVIEW",
        "variants": variant_records,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "load_path_interpretation": [
            {"segment": "rotating dog root into spindle", "geometry_evidence": "integral exact-Boolean union; dog width/thickness and root lever recorded", "demand_available_from_screen": "peak yaw torque and tangential force", "capacity_status": "NOT_RATED_NO_SPINDLE_MATERIAL_OR_NET_SECTION_ALLOWABLE"},
            {"segment": "dog to fixed stop face", "geometry_evidence": "one dog between two fixed boss faces; radial overlap and thickness recorded", "demand_available_from_screen": "nominal projected face pressure", "capacity_status": "NOT_RATED_NO_LOCAL_CONTACT_OR_MATERIAL_ALLOWABLE"},
            {"segment": "fixed boss root into support bridge", "geometry_evidence": "6 x 8 x 4.1 mm boss envelope Boolean-integrated with 0.1 mm nominal overlap", "demand_available_from_screen": "nominal gross-footprint shear and cantilever bending can be screened with explicit assumptions", "capacity_status": "NOT_RATED_NO_FILLET_NET_SECTION_OR_MATERIAL_ALLOWABLE"},
            {"segment": "support bridge to lift yoke", "geometry_evidence": "bridge is parented to yoke in Blender; no physical joint definition is encoded", "demand_available_from_screen": "transmitted force and yaw moment only", "capacity_status": "NOT_CALCULABLE_JOINT_AND_BOUNDARY_CONDITIONS_UNDEFINED"},
            {"segment": "spindle to rotor root", "geometry_evidence": "spindle is parented to rotor root in Blender; no physical torque-transfer joint is encoded", "demand_available_from_screen": "transmitted yaw torque only", "capacity_status": "NOT_CALCULABLE_SHAFT_SECTION_AND_TORQUE_JOINT_UNDEFINED"},
            {"segment": "lift yoke to carriage/chassis", "geometry_evidence": "not represented by a qualified structural joint in this study", "demand_available_from_screen": "transmitted force and yaw moment only", "capacity_status": "NOT_CALCULABLE_INTERFACE_AND_REACTION_BOUNDARIES_UNDEFINED"},
        ],
        "limitations": limitations,
        "authorizations": {
            "geometry_and_assembly_metadata_audited": all(checks.values()),
            "physical_joint_definitions_complete": False,
            "structural_materials_selected": False,
            "boss_bridge_capacity_verified": False,
            "bridge_yoke_joint_capacity_verified": False,
            "spindle_rotor_torque_capacity_verified": False,
            "yoke_carriage_load_transfer_verified": False,
            "impact_capacity_verified": False,
            "structural_release_authorized": False,
            "loaded_yaw_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "checks": checks,
        "variant_summaries": [
            {key: item[key] for key in ("variant", "module_count", "bridge_envelope_dimensions_mm_unique", "yoke_envelope_dimensions_mm_unique", "bridge_parent_relationship_is_transform_hierarchy_only", "spindle_parent_relationship_is_transform_hierarchy_only")}
            for item in variant_records
        ],
        "report": str(OUTPUT),
    }, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f"Yaw-stop load path geometry audit failed: {checks}")


if __name__ == "__main__":
    main()
