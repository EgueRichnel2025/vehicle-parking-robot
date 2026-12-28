#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Isolate the D2/P0 exact-coplanarity divergence between OCCT and Blender Manifold."""
from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MATRIX = ROOT / "simulation/results/compact_v2_mecanum_opencascade_per_key_non_destructive_partial_v5.json"
MANIFOLD = ROOT / "simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json"
INPUTS = ROOT / "simulation/results/compact_v2_mecanum_opencascade_boolean_refinement_v1.json"
REPAIR = ROOT / "simulation/results/compact_v2_mecanum_opencascade_template2_D2_P0_topology_repair_diagnostic_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_opencascade_coplanar_sensitivity_diagnostic_v1.json"
DIMENSION = "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO"
NOMINAL_POSE = "P0_NOMINAL"
TARGET = ("Front", "front_left", "RIGHT")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    matrix = load_json(MATRIX)
    manifold_report = load_json(MANIFOLD)
    input_report = load_json(INPUTS)
    repair_report = load_json(REPAIR)
    if len(matrix["cases"]) != 140:
        raise RuntimeError("The coplanarity diagnostic requires the complete 140-case v5 matrix")

    representatives = sorted({tuple(row["representative_interface"]) for row in matrix["cases"]})
    p0_rows = []
    perturbed = defaultdict(list)
    for row in matrix["cases"]:
        if row["dimension_state_id"] != DIMENSION:
            continue
        representative = tuple(row["representative_interface"])
        occt = row["open_cascade"]
        manifold = row["manifold_solver"]
        exact = row["exact_solver"]
        delta = abs(float(occt["intersection_volume_mm3"]) - float(manifold["volume_mm3"]))
        comparison = {
            "pose_state_id": row["pose_state_id"],
            "occt_classification": occt["classification"],
            "occt_volume_mm3": float(occt["intersection_volume_mm3"]),
            "manifold_classification": manifold["classification"],
            "manifold_volume_mm3": float(manifold["volume_mm3"]),
            "exact_classification": exact["classification"],
            "exact_volume_mm3": float(exact["volume_mm3"]),
            "absolute_delta_occt_vs_manifold_mm3": delta,
            "relative_delta_vs_manifold": delta / max(float(manifold["volume_mm3"]), 1e-12),
        }
        if row["pose_state_id"] == NOMINAL_POSE:
            invalid_keys = [
                int(key["male_key_solid_index"])
                for key in occt.get("male_key_results", [])
                if not key.get("all_result_solids_valid", False)
            ]
            p0_rows.append({
                "representative_interface": list(representative),
                "case_id": row["case_id"],
                "analytical_clearances_mm": row["analytical_clearances_mm"],
                **comparison,
                "occt_result_valid": occt["result_valid"],
                "occt_all_result_solids_valid": occt["all_result_solids_valid"],
                "occt_invalid_key_indices_after_recorded_repairs": invalid_keys,
                "occt_vs_manifold_classification_agreement": row["occt_vs_manifold_classification_agreement"],
            })
        else:
            perturbed[representative].append(comparison)

    if len(p0_rows) != 4 or len(representatives) != 4:
        raise RuntimeError(f"Expected four D2/P0 templates; found {len(p0_rows)}")

    perturbation_summary = []
    for representative in representatives:
        rows = sorted(perturbed[representative], key=lambda item: item["pose_state_id"])
        if len(rows) != 6:
            raise RuntimeError(f"Expected six non-nominal D2 poses for {representative}; found {len(rows)}")
        relative = [item["relative_delta_vs_manifold"] for item in rows]
        perturbation_summary.append({
            "representative_interface": list(representative),
            "pose_cases": len(rows),
            "occt_robust_pose_count": sum(item["occt_classification"] == "VOLUMETRIC_INTERFERENCE" for item in rows),
            "occt_topology_uncertain_pose_ids": [item["pose_state_id"] for item in rows if item["occt_classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"],
            "all_manifold_classifications_robust": all(item["manifold_classification"] == "VOLUMETRIC_INTERFERENCE" for item in rows),
            "maximum_relative_volume_delta": max(relative),
            "median_relative_volume_delta": statistics.median(relative),
            "maximum_absolute_volume_delta_mm3": max(item["absolute_delta_occt_vs_manifold_mm3"] for item in rows),
            "poses": rows,
        })

    manifold_template = next(
        item for item in manifold_report["templates"]
        if tuple(item["representative_interface"]) == TARGET
    )
    manifold_case = next(item for item in manifold_template["cases"] if item["case_id"] == f"{DIMENSION}__{NOMINAL_POSE}")
    by_site = defaultdict(list)
    for component in manifold_case["manifold_solver"]["intersection"]["components"]:
        by_site[int(component["nearest_site_index"])].append(component)
    manifold_site_breakdown = [
        {
            "site_index": index,
            "component_count": len(by_site[index]),
            "absolute_volume_sum_mm3": sum(float(item["absolute_volume_mm3"]) for item in by_site[index]),
        }
        for index in range(1, 10)
    ]

    target_matrix_case = next(
        item for item in matrix["cases"]
        if tuple(item["representative_interface"]) == TARGET
        and item["dimension_state_id"] == DIMENSION and item["pose_state_id"] == NOMINAL_POSE
    )
    target_keys = target_matrix_case["open_cascade"]["male_key_results"]
    target_key_volumes = [
        {"key_index": int(item["male_key_solid_index"]),
         "classification": item["classification"],
         "volume_mm3": float(item["intersection_volume_mm3"]),
         "all_result_solids_valid": bool(item["all_result_solids_valid"])}
        for item in target_keys
    ]
    dominant_indices = {1, 2, 6, 8}
    dominant_sum = sum(item["volume_mm3"] for item in target_key_volumes if item["key_index"] in dominant_indices)

    input_row = next(
        item for item in input_report["input_reconstruction"]
        if tuple(item["representative_interface"]) == TARGET
        and item["dimension_state_id"] == DIMENSION
    )
    input_validation = {
        "male_closed_solids": len(input_row["male_rebuild"]["solid_volumes_mm3"]),
        "male_all_solids_valid": input_row["male_rebuild"]["solids_valid"],
        "male_total_brep_volume_mm3": input_row["male_rebuild"]["total_solid_volume_mm3"],
        "male_stl_to_brep_relative_volume_delta": input_row["male_brep_to_blender_mesh_relative_volume_delta"],
        "female_closed_solids": len(input_row["female_rebuild"]["solid_volumes_mm3"]),
        "female_all_solids_valid": input_row["female_rebuild"]["solids_valid"],
        "female_brep_volume_mm3": input_row["female_rebuild"]["total_solid_volume_mm3"],
        "female_stl_to_brep_relative_volume_delta": input_row["female_brep_to_blender_mesh_relative_volume_delta"],
    }

    report = {
        "schema_version": 1,
        "audit": "compact_v2_mecanum_opencascade_coplanar_sensitivity_v1",
        "status": "D2_P0_EXACT_COPLANAR_DIVERGENCE_ISOLATED_BY_SIX_PERTURBED_POSES_PER_TEMPLATE",
        "created_from": {
            "matrix_report": str(MATRIX.relative_to(ROOT)),
            "matrix_cases": len(matrix["cases"]),
            "manifold_report": str(MANIFOLD.relative_to(ROOT)),
            "input_reconstruction_report": str(INPUTS.relative_to(ROOT)),
            "topology_repair_report": str(REPAIR.relative_to(ROOT)),
            "source_scene_sha256": matrix["source_scene_sha256"],
            "source_scene_unchanged": matrix["source_scene_unchanged"],
        },
        "scope": {
            "dimension_state_id": DIMENSION,
            "nominal_pose_state_id": NOMINAL_POSE,
            "representative_templates": len(representatives),
            "nominal_coplanar_cases": len(p0_rows),
            "perturbed_pose_cases": sum(len(item["poses"]) for item in perturbation_summary),
            "interfaces_represented": 16,
            "key_sites_represented": 144,
        },
        "nominal_coplanar_cases": p0_rows,
        "perturbed_pose_agreement": perturbation_summary,
        "target_interface_detail": {
            "representative_interface": list(TARGET),
            "analytical_clearances_mm": target_matrix_case["analytical_clearances_mm"],
            "input_reconstruction": input_validation,
            "occt_per_key_results": target_key_volumes,
            "occt_keys_1_2_6_8_volume_sum_mm3": dominant_sum,
            "manifold_per_site_component_volume": manifold_site_breakdown,
            "manifold_per_site_volume_sum_mm3": sum(item["absolute_volume_sum_mm3"] for item in manifold_site_breakdown),
            "topology_repairs_accepted": repair_report["decision"]["accepted_repaired_keys"],
            "topology_key_still_uncertain": repair_report["decision"]["unresolved_key"],
            "topology_case_classification": repair_report["decision"]["case_classification"],
        },
        "interpretation": {
            "finding": "The large OCCT/Manifold volume divergence is isolated to D2/P0, where analytical radial, tangential and axial clearances are numerically zero and the relative pose is nominal. Across the 24 non-nominal D2 poses, all Manifold outputs are robust positive intersections; 23 OCCT outputs are robust and one remains topology-uncertain, while every OCCT/Manifold volume pair agrees within 0.181% relative difference.",
            "most_likely_numerical_issue": "Boolean instability around exactly coplanar/coincident contact faces at nominal zero clearance. This is a solver-specific singular case, not evidence of a general STL import or coordinate-frame error.",
            "not_proven": "Neither the small positive Manifold residual nor the larger OCCT output establishes a physically real penetration at exact nominal contact. The Blender Exact outputs are also topology-uncertain and substantially larger, so they are not an independent ground truth.",
            "decision": "Keep all four D2/P0 cases topology-uncertain for OCCT; do not promote them to robust volumetric interference or empty contact. Do not attempt further face repairs as a remedy for the volume disagreement. A contact/coplanarity-aware geometric adjudication is required.",
        },
        "authorizations": {
            "scene_geometry_modified": False,
            "source_scene_unchanged": matrix["source_scene_unchanged"],
            "continuous_tolerance_proof": False,
            "manufacturing_fit_approved": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    if not report["created_from"]["source_scene_unchanged"]:
        raise RuntimeError("Source scene was not unchanged in the source matrix")
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("COPLANAR_SENSITIVITY_REPORT_WRITTEN", OUTPUT.relative_to(ROOT))
    print("P0_CASES", len(p0_rows), "D2_PERTURBED_CASES", report["scope"]["perturbed_pose_cases"])
    print("MAX_D2_PERTURBED_RELATIVE_DELTA", max(item["maximum_relative_volume_delta"] for item in perturbation_summary))
    print("TARGET_DOMINANT_KEYS_1_2_6_8_MM3", dominant_sum)
    print("TARGET_MANIFOLD_MM3", report["target_interface_detail"]["manifold_per_site_volume_sum_mm3"])
    print("SCENE_UNCHANGED", report["created_from"]["source_scene_unchanged"])


if __name__ == "__main__":
    main()
