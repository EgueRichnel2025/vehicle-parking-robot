#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconcile the V5/V8 host mismatch, isolated weld relief and access evidence.

This is a read-only evidence audit. It does not change Blender scenes, fit,
loads, materials, weld definitions, or mechanical release states.

Run from the repository root:
    python3 simulation/experiments/mechanical-design/audit_compact_v2_v5_v8_interface_disposition_v1.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
INPUTS = {
    "interface_registration": ROOT / "cad/reports/robot/front_arm_v5_v8_interface_registration_v1.json",
    "v8_joint_assembly": ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_v1.json",
    "v8_fusion_relief": ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1.json",
    "v8_fusion_relief_validation": ROOT / "cad/reports/robot/front_arm_v8_joint_assembly_fusion_relief_v1_validation.json",
    "v8_relief_access": ROOT / "cad/reports/robot/front_arm_v8_relief_access_sequence_v1.json",
    "v8_global_integration": ROOT / "cad/reports/robot/front_arm_v8_z25_global_integration_v1.json",
    "architecture_baseline": ROOT / "cad/reports/robot/compact_v2_lifting_architecture_baseline_v1.json",
    "p1_input_readiness": ROOT / "simulation/results/compact_v2_lift_p1_input_readiness_v1.json",
}
OUTPUT = ROOT / "simulation/results/compact_v2_v5_v8_interface_disposition_v1.json"
INTERSECTION_TOLERANCE_MM3 = 1e-6


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(key: str, path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Required source report is missing ({key}): {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"Expected a JSON object in {path}")
    return value


def main() -> None:
    source = {key: load_json(key, path) for key, path in INPUTS.items()}

    interface = source["interface_registration"]
    joint = source["v8_joint_assembly"]
    relief = source["v8_fusion_relief"]
    relief_validation = source["v8_fusion_relief_validation"]
    access = source["v8_relief_access"]
    global_integration = source["v8_global_integration"]
    baseline = source["architecture_baseline"]
    p1 = source["p1_input_readiness"]

    v5 = interface["v5_arm_root"]
    v8 = interface["v8_reference_frame"]
    comparison = interface["section_comparison"]
    relief_pairs = relief_validation["pair_intersection_results"]
    access_paths = access["preweld_then_install_screen"]["paths"]
    side_access = access["side_access_screen"]

    v5_envelope = [float(x) for x in v5["outer_envelope_width_height_mm"]]
    v8_envelope = [float(x) for x in comparison["v8_rhs_envelope_mm"]]
    v5_wall = float(v5["wall_thickness_mm"])
    v8_wall = float(v8["wall_mm_scenario"])
    residuals = {
        "rhs_to_saddle_mm3": float(relief_pairs["rhs_to_saddle"]["intersection_volume_mm3"]),
        "saddle_to_left_weld_mm3": float(relief_pairs["saddle_to_left_weld"]["intersection_volume_mm3"]),
        "saddle_to_right_weld_mm3": float(relief_pairs["saddle_to_right_weld"]["intersection_volume_mm3"]),
        "left_weld_to_right_weld_mm3": float(relief_pairs["left_weld_to_right_weld"]["intersection_volume_mm3"]),
    }
    path_summary = {
        name: {
            "sample_count": int(result["sample_count"]),
            "first_sampled_collision_translation_mm": result["first_sampled_collision_translation_mm"],
            "collision_free_to_final_pose": bool(result["collision_free_to_final_pose"]),
            "final_pose_below_intersection_tolerance": bool(result["final_pose_below_intersection_tolerance"]),
        }
        for name, result in access_paths.items()
    }

    checks = {
        "architecture_baseline_is_the_selected_raised_pivot_sidewall_arm": baseline["selected_working_baseline"]["architecture_id"] == "RAISED_PIVOT_TELESCOPIC_SIDEWALL_ARM",
        "v5_host_is_open_u_channel": "open U-channel" in str(v5["section"]),
        "v8_host_is_an_assumed_closed_rhs": bool(comparison["v8_rhs_is_closed"]) and not bool(v8["measured"]),
        "v5_v8_section_substitution_is_rejected": comparison["direct_section_substitution_possible"] is False,
        "static_relief_variant_residuals_below_numeric_tolerance": all(value < INTERSECTION_TOLERANCE_MM3 for value in residuals.values()),
        "static_relief_variant_independently_reopened_and_validated": relief_validation["status"] == "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_ENGINEERING_RELEASE" and relief_validation["all_checks_passed"] is True,
        "all_sampled_direct_side_access_rays_are_blocked_by_saddle_wall": side_access["sample_count"] == 50 and side_access["all_probes_cross_saddle_wall"] is True,
        "all_three_sampled_install_paths_collide_before_final_pose": len(path_summary) == 3 and all(not item["collision_free_to_final_pose"] and item["final_pose_below_intersection_tolerance"] for item in path_summary.values()),
        "p1_still_blocks_physical_host_metrology_and_load_basis": p1["status"] == "P1_BLOCKED_PHYSICAL_CHASSIS_METROLOGY_AND_VERIFIED_LOAD_BASIS_MISSING",
        "v8_global_integration_remains_blocked": "blocked" in str(global_integration["status"]).lower(),
    }

    report = {
        "schema_version": "1.0",
        "audit": "compact_v2_v5_v8_interface_disposition_v1",
        "status": "P2_GEOMETRIC_RELIEF_VERIFIED_IN_ISOLATED_V8_SCENARIO_HOST_MISMATCH_AND_ACCESS_UNRESOLVED",
        "date": "2026-12-27",
        "scope": "Evidence reconciliation for the isolated V8 RHS/saddle concept against the V5 compact-arm host; geometry-only and read-only.",
        "selected_compact_v2_architecture": {
            "architecture_id": baseline["selected_working_baseline"]["architecture_id"],
            "status": baseline["status"],
            "interpretation": "The V8 RHS/saddle concept is not part of the selected raised-pivot telescopic sidewall-arm baseline.",
        },
        "host_section_comparison": {
            "v5_section_description": v5["section"],
            "v5_outer_envelope_width_height_mm": v5_envelope,
            "v5_nominal_wall_mm_in_builder": v5_wall,
            "v5_physical_measurement": bool(v5["physical_measurement"]),
            "v8_host_description": v8["host"],
            "v8_outer_envelope_width_height_mm": v8_envelope,
            "v8_wall_mm_scenario": v8_wall,
            "v8_physical_measurement": bool(v8["measured"]),
            "width_difference_v5_minus_v8_mm": round(v5_envelope[0] - v8_envelope[0], 6),
            "height_difference_v5_minus_v8_mm": round(v5_envelope[1] - v8_envelope[1], 6),
            "v5_is_open_section": bool(comparison["v5_channel_is_open"]),
            "v8_is_closed_section": bool(comparison["v8_rhs_is_closed"]),
            "direct_section_substitution_possible": bool(comparison["direct_section_substitution_possible"]),
            "registration_is_only_a_coordinate_mapping": bool(interface["registration_interpretation"]["transform_is_frame_registration_only"]),
            "direct_part_correspondence": bool(interface["registration_interpretation"]["direct_part_correspondence"]),
        },
        "static_saddle_weld_relief": {
            "original_v8_assembly_status": joint["status"],
            "original_overlap_finding": joint["assembly_findings"]["weld_to_saddle"],
            "relief_variant_status": relief["status"],
            "relief_removed_volume_total_mm3": float(relief["relief_operation"]["removed_saddle_volume_mm3"]),
            "relief_removed_volume_per_side_mm3": float(relief["relief_operation"]["removed_volume_per_side_mm3"]),
            "independent_reopen_validation_status": relief_validation["status"],
            "pair_intersection_residuals_mm3": residuals,
            "numeric_tolerance_mm3": INTERSECTION_TOLERANCE_MM3,
            "static_intersection_screen_passed_for_isolated_variant": all(value < INTERSECTION_TOLERANCE_MM3 for value in residuals.values()),
            "interpretation": "The initial saddle/weld intrusion is removed in one isolated Boolean relief scenario. This is not a weld preparation, conformal fusion definition, accepted fit, or V5-compatible adapter.",
            "scenario_assumptions": relief.get("scenario", {}),
        },
        "assembly_and_access": {
            "source_status": access["status"],
            "side_access_probe_count": int(side_access["sample_count"]),
            "side_access_probe_hits": int(side_access["ray_hits_on_saddle"]),
            "side_access_chord_range_mm": [float(side_access["measured_chord_min_mm"]), float(side_access["measured_chord_max_mm"])],
            "all_probes_cross_saddle_wall": bool(side_access["all_probes_cross_saddle_wall"]),
            "installation_paths": path_summary,
            "scope_limit": "Only the three sampled straight translation paths and 50 normal-to-side rays were tested; no complete six-degree-of-freedom swept-volume search or tool envelope exists.",
            "decision_from_source": access["decision"],
        },
        "p1_dependency": {
            "status": p1["status"],
            "blockers": [item["gate_id"] for item in p1["blockers"]],
            "physical_host_metrology_complete": p1["robot_host_member_metrology"].get("measurement_definitions_complete") == p1["robot_host_member_metrology"].get("measurement_definitions_expected"),
            "verified_load_basis_available": p1["vehicle_identity_and_mass"].get("exact_vehicle_mass_verified") is True,
            "interpretation": "No host-specific V5 adapter or load-bearing interface can be created from the current proxy geometry; the selected architecture still depends on the P1 evidence gate.",
        },
        "disposition": {
            "v8_static_saddle_weld_overlap": "RELIEVED_IN_ONE_ISOLATED_SCENARIO_ONLY",
            "v5_v8_host_mismatch": "UNRESOLVED_NO_DIRECT_SECTION_SUBSTITUTION",
            "v8_installation_and_weld_access": "UNRESOLVED_TESTED_STRAIGHT_PATHS_BLOCKED",
            "v8_to_v5_adapter": "NOT_STARTED_NOT_AUTHORIZED",
            "compact_v2_architecture_transfer": "DO_NOT_TRANSFER_V8_RHS_OR_WELD_GEOMETRY",
            "next_permitted_step": "After P1 host metrology and interface datum review, create a new V5-host-specific interface study from the measured V5 member; do not inherit the V8 RHS dimensions.",
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "authorizations": {
            "physical_metrology_accepted": False,
            "interface_fit_accepted": False,
            "adapter_selected": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
        },
        "source_reports": {
            key: {"path": str(path.relative_to(ROOT)), "sha256": sha256_file(path)}
            for key, path in INPUTS.items()
        },
        "limitations": [
            "All V5 dimensions are nominal CAD builder/scene data, not measurements of a physical load-bearing host member.",
            "The V8 RHS section, saddle, wall, weld and relief dimensions are assumed geometry scenarios, not measured or selected hardware.",
            "A low Boolean intersection residual establishes only a static tessellated geometry screen in the isolated relief scene.",
            "The three tested installation paths are discrete straight translations; other paths were not searched and cannot be declared impossible.",
            "The side-access test uses geometric rays, not a torch/nozzle/hand/robot/fixture envelope or a welding procedure.",
            "No load path, weld quality, fatigue, local shell strength, FEA, fabrication, loaded motion or vehicle lifting is validated.",
        ],
    }
    if not report["all_checks_passed"]:
        failed = [key for key, value in checks.items() if not value]
        raise RuntimeError(f"Interface disposition audit failed checks: {failed}")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "all_checks_passed": report["all_checks_passed"],
        "host_mismatch": report["host_section_comparison"],
        "relief_residuals_mm3": residuals,
        "side_access_probes": side_access["sample_count"],
        "installation_paths": path_summary,
        "authorizations": report["authorizations"],
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
