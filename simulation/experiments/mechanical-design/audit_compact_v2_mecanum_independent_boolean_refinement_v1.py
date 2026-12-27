#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cross-check the 140 Mecanum dimensional/pose cases with Blender's Manifold Boolean solver."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1 as dim
import audit_compact_v2_mecanum_dimensional_pose_interaction_v1 as combined

SCENE = dim.SCENE
BUILD = dim.BUILD
VALIDATION = dim.VALIDATION
SOURCE = dim.SOURCE
COMBINED_REPORT = ROOT / "simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json"
VOLUME_EPSILON_MM3 = dim.VOLUME_EPSILON_MM3
LOW_VOLUME_FLAG_MM3 = dim.LOW_VOLUME_FLAG_MM3


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def classify(stats):
    volume = stats["absolute_component_volume_sum_mm3"]
    if volume > VOLUME_EPSILON_MM3:
        if stats["boundary_edges"] == 0 and stats["nonmanifold_edges"] == 0:
            return "VOLUMETRIC_INTERFERENCE"
        return "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    if stats["vertices"] == 0:
        return "EMPTY_NO_INTERSECTION"
    return "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"


def apply_manifold_boolean(target, operand, name):
    modifier = target.modifiers.new(name, "BOOLEAN")
    modifier.operation = "INTERSECT"
    modifier.solver = "MANIFOLD"
    modifier.object = operand
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=modifier.name)


def run_case(male_template, plate_source, case, site_rows, interface_y_mm, side, expected_exact):
    male = dim.duplicate_mesh(male_template, "_TEMP_REFINEMENT_MALE")
    plate = dim.duplicate_mesh(plate_source, "_TEMP_REFINEMENT_FEMALE")
    dim.transform_male_coupon(male, site_rows, interface_y_mm, side, case)
    dim.modify_female_plate(plate, site_rows, interface_y_mm, side, case)
    female_verification = dim.verify_female_geometry(plate, site_rows, interface_y_mm, side, case)

    male_input_stats = dim.mesh_stats_and_components(male, site_rows)
    if (
        male_input_stats["connected_components"] != dim.KEY_COUNT
        or male_input_stats["boundary_edges"] != 0
        or male_input_stats["nonmanifold_edges"] != 0
        or male_input_stats["absolute_component_volume_sum_mm3"] <= VOLUME_EPSILON_MM3
    ):
        raise RuntimeError(f"Male solver input is not nine closed key solids: {case['case_id']} {male_input_stats}")

    plate.matrix_local = combined.pose_matrix(case, interface_y_mm) @ plate.matrix_local
    bpy.context.view_layer.update()

    # Both solvers receive geometrically identical, independently duplicated operands.
    exact_male = dim.duplicate_mesh(male, "_TEMP_EXACT_MALE")
    exact_plate = dim.duplicate_mesh(plate, "_TEMP_EXACT_FEMALE")
    manifold_male = dim.duplicate_mesh(male, "_TEMP_MANIFOLD_MALE")
    manifold_plate = dim.duplicate_mesh(plate, "_TEMP_MANIFOLD_FEMALE")

    dim.apply_boolean(exact_male, exact_plate, "INTERSECT", "REFINEMENT_EXACT_BOOLEAN")
    exact_stats = dim.mesh_stats_and_components(exact_male, site_rows)
    exact_classification = classify(exact_stats)

    apply_manifold_boolean(manifold_male, manifold_plate, "REFINEMENT_MANIFOLD_BOOLEAN")
    manifold_stats = dim.mesh_stats_and_components(manifold_male, site_rows)
    manifold_classification = classify(manifold_stats)

    exact_volume = float(exact_stats["absolute_component_volume_sum_mm3"])
    reference_volume = float(expected_exact["intersection"]["absolute_component_volume_sum_mm3"])
    exact_volume_delta = abs(exact_volume - reference_volume)
    if exact_classification != expected_exact["classification"] or exact_volume_delta > 1e-7:
        raise RuntimeError(
            f"Recomputed Exact result does not reproduce source report for {case['case_id']}: "
            f"{exact_classification}/{expected_exact['classification']} delta={exact_volume_delta}"
        )

    result = {
        "case_id": case["case_id"],
        "dimension_state_id": case["dimension_state_id"],
        "pose_state_id": case["pose_state_id"],
        "analytical_clearances_mm": expected_exact["analytical_clearances_mm"],
        "input_geometry": {
            "male_key_components": male_input_stats["connected_components"],
            "male_boundary_edges": male_input_stats["boundary_edges"],
            "male_nonmanifold_edges": male_input_stats["nonmanifold_edges"],
            "female_plate_verified_closed_manifold": female_verification["passed"],
            "female_dimension_ray_count": female_verification["ray_count"],
            "female_maximum_dimension_error_mm": female_verification["maximum_absolute_dimension_error_mm"],
        },
        "exact_solver": {
            "classification": exact_classification,
            "intersection": exact_stats,
            "reference_report_classification": expected_exact["classification"],
            "reference_report_volume_mm3": reference_volume,
            "recomputed_volume_delta_mm3": exact_volume_delta,
        },
        "manifold_solver": {
            "solver": "BLENDER_BOOLEAN_MANIFOLD",
            "classification": manifold_classification,
            "intersection": manifold_stats,
            "positive_volume_closed_manifold": (
                manifold_classification == "VOLUMETRIC_INTERFERENCE"
                and manifold_stats["boundary_edges"] == 0
                and manifold_stats["nonmanifold_edges"] == 0
            ),
            "low_volume_near_tangency": (
                manifold_classification == "VOLUMETRIC_INTERFERENCE"
                and manifold_stats["absolute_component_volume_sum_mm3"] <= LOW_VOLUME_FLAG_MM3
            ),
        },
        "classification_changed_by_solver": exact_classification != manifold_classification,
        "exact_positive_to_manifold_empty_or_contact": (
            exact_volume > VOLUME_EPSILON_MM3
            and manifold_classification in {"EMPTY_NO_INTERSECTION", "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"}
        ),
        "exact_uncertain_to_manifold_robust": (
            exact_classification == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
            and manifold_classification == "VOLUMETRIC_INTERFERENCE"
        ),
    }

    for obj in (male, plate, exact_male, exact_plate, manifold_male, manifold_plate):
        bpy.data.objects.remove(obj, do_unlink=True)
    return result


def group_summary(rows, key):
    summary = {}
    for value in sorted({row[key] for row in rows}):
        group = [row for row in rows if row[key] == value]
        summary[value] = {
            "cases": len(group),
            "manifold_robust_interferences": sum(row["manifold_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE" for row in group),
            "manifold_empty": sum(row["manifold_solver"]["classification"] == "EMPTY_NO_INTERSECTION" for row in group),
            "manifold_contact_or_zero_volume": sum(row["manifold_solver"]["classification"] == "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY" for row in group),
            "manifold_uncertain_positive": sum(row["manifold_solver"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN" for row in group),
            "manifold_low_volume_near_tangency": sum(row["manifold_solver"]["low_volume_near_tangency"] for row in group),
        }
    return summary


def enrich_report(report):
    """Add cross-tabulated solver resolution and volume diagnostics without rerunning geometry."""
    rows = [case for template in report["templates"] for case in template["cases"]]
    exact_uncertain = [row for row in rows if row["exact_solver"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"]
    manifold_robust = [row for row in rows if row["manifold_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE"]
    manifold_empty = [row for row in rows if row["manifold_solver"]["classification"] == "EMPTY_NO_INTERSECTION"]
    low_volume = [row for row in rows if row["manifold_solver"]["low_volume_near_tangency"]]
    volumes = [row["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"] for row in manifold_robust]
    shared_robust = [row for row in rows if row["exact_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE" and row["manifold_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE"]
    absolute_deltas = [abs(row["exact_solver"]["intersection"]["absolute_component_volume_sum_mm3"] - row["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"]) for row in shared_robust]
    matrix = {}
    dimension_ids = sorted({row["dimension_state_id"] for row in rows})
    pose_ids = sorted({row["pose_state_id"] for row in rows})
    for dimension_id in dimension_ids:
        matrix[dimension_id] = {}
        for pose_id in pose_ids:
            group = [row for row in rows if row["dimension_state_id"] == dimension_id and row["pose_state_id"] == pose_id]
            positive = [row["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"] for row in group if row["manifold_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE"]
            matrix[dimension_id][pose_id] = {
                "cases": len(group),
                "manifold_robust_interference_cases": len(positive),
                "manifold_empty_cases": sum(row["manifold_solver"]["classification"] == "EMPTY_NO_INTERSECTION" for row in group),
                "manifold_topology_uncertain_cases": sum(row["manifold_solver"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN" for row in group),
                "low_volume_near_tangency_cases": sum(row["manifold_solver"]["low_volume_near_tangency"] for row in group),
                "minimum_positive_volume_mm3": min(positive) if positive else None,
                "maximum_positive_volume_mm3": max(positive) if positive else None,
            }
    report["counts"]["manifold_low_volume_near_tangency_cases"] = len(low_volume)
    report["counts"]["manifold_positive_closed_manifold_cases"] = sum(row["manifold_solver"]["positive_volume_closed_manifold"] for row in rows)
    report["counts"]["manifold_positive_cases_above_low_volume_flag"] = len(manifold_robust) - len(low_volume)
    report["solver_resolution"] = {
        "exact_uncertain_to_manifold_robust_cases": sum(row["manifold_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE" for row in exact_uncertain),
        "exact_uncertain_to_manifold_empty_cases": [
            {"case_id": row["case_id"], "dimension_state_id": row["dimension_state_id"], "pose_state_id": row["pose_state_id"],
             "representative_interface": next(template["representative_interface"] for template in report["templates"] if row in template["cases"]),
             "exact_volume_mm3": row["exact_solver"]["intersection"]["absolute_component_volume_sum_mm3"]}
            for row in exact_uncertain if row["manifold_solver"]["classification"] == "EMPTY_NO_INTERSECTION"
        ],
        "all_40_exact_robust_cases_remain_manifold_robust": all(row["manifold_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE" for row in rows if row["exact_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE"),
        "all_24_exact_empty_cases_remain_manifold_empty": all(row["manifold_solver"]["classification"] == "EMPTY_NO_INTERSECTION" for row in rows if row["exact_solver"]["classification"] == "EMPTY_NO_INTERSECTION"),
    }
    report["manifold_volume_statistics"] = {
        "low_volume_flag_mm3": LOW_VOLUME_FLAG_MM3,
        "robust_interference_cases": len(volumes),
        "minimum_positive_volume_mm3": min(volumes) if volumes else None,
        "median_positive_volume_mm3": sorted(volumes)[len(volumes)//2] if volumes else None,
        "maximum_positive_volume_mm3": max(volumes) if volumes else None,
        "low_volume_near_tangency_cases": len(low_volume),
        "low_volume_cases": [
            {"case_id": row["case_id"], "dimension_state_id": row["dimension_state_id"], "pose_state_id": row["pose_state_id"],
             "representative_interface": next(template["representative_interface"] for template in report["templates"] if row in template["cases"]),
             "volume_mm3": row["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"]}
            for row in low_volume
        ],
    }
    report["exact_vs_manifold_volume_comparison"] = {
        "shared_robust_cases": len(shared_robust),
        "median_absolute_volume_difference_mm3": sorted(absolute_deltas)[len(absolute_deltas)//2] if absolute_deltas else None,
        "maximum_absolute_volume_difference_mm3": max(absolute_deltas) if absolute_deltas else None,
        "largest_absolute_difference_case_id": max(shared_robust, key=lambda row: abs(row["exact_solver"]["intersection"]["absolute_component_volume_sum_mm3"] - row["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"]))["case_id"] if shared_robust else None,
    }
    report["manifold_classification_matrix"] = matrix
    return report


def main():
    scene_hash_before = sha256(SCENE)
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    source_report = json.loads(COMBINED_REPORT.read_text(encoding="utf-8"))
    if source_report.get("status") != "ACTUAL_MALE_FEMALE_DIMENSIONAL_POSE_INTERACTION_SCREEN_COMPLETED_GEOMETRY_ONLY":
        raise RuntimeError("Combined dimensional/pose source report is invalid")
    if source_report["counts"]["exact_boolean_cases_total"] != 140:
        raise RuntimeError("Expected the preceding 140-case exact Boolean matrix")
    if build.get("status") != "MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("R0.175 candidate build report is invalid")
    if validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY":
        raise RuntimeError("R0.175 independent reopen validation is invalid")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    monoblocks, plates = dim.key_objects_by_identity()
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError("Expected 16 matched male/female interfaces")
    build_rows = {(r["robot_end"], r["wheel_position"], r["face_side"]): r for r in build["interfaces"]}
    source_rows = {(r["robot_end"], r["wheel_position"], r["face_side"]): r for r in source["interfaces"]}
    expected_by_template = {
        tuple(template["representative_interface"]): {case["case_id"]: case for case in template["cases"]}
        for template in source_report["templates"]
    }
    cases = combined.compose_cases()
    template_results = []
    all_results = []

    for template_index, template in enumerate(validation["mesh_pair_templates"], start=1):
        keys = [tuple(item) for item in template["interfaces"]]
        if len(keys) != 4:
            raise RuntimeError("Each geometry template must represent four repeated interfaces")
        key = keys[0]
        mono, plate = monoblocks[key], plates[key]
        if dim.mesh_hash(mono) != template["monoblock_mesh_sha256"] or dim.mesh_hash(plate) != template["side_plate_mesh_sha256"]:
            raise RuntimeError(f"Source mesh hash mismatch for {key}")
        relative = mono.matrix_world.inverted() @ plate.matrix_world
        identity_error = max(abs(relative[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
        if identity_error > 1e-7:
            raise RuntimeError(f"Male/female relative transform is not identity for {key}")

        interface_y = float(next(row for row in build["interfaces"] if (row["robot_end"], row["wheel_position"], row["face_side"]) == key)["interface_plane_local_y_mm"])
        site_rows = next(row for row in source["interfaces"] if (row["robot_end"], row["wheel_position"], row["face_side"]) == key)["sites"]
        male_template = dim.extract_male_projection(mono, interface_y, key[2])
        coupon_stats = dim.mesh_stats_and_components(male_template, site_rows)
        if coupon_stats["connected_components"] != dim.KEY_COUNT or coupon_stats["boundary_edges"] or coupon_stats["nonmanifold_edges"]:
            raise RuntimeError(f"Extracted male coupon is not nine closed components for {key}")
        if any(not component["mapped_to_key_site"] for component in coupon_stats["components"]):
            raise RuntimeError(f"Male coupon has unmapped components for {key}")

        expected_cases = expected_by_template[key]
        rows = []
        for index, case in enumerate(cases, start=1):
            expected = expected_cases[case["case_id"]]
            result = run_case(male_template, plate, case, site_rows, interface_y, key[2], expected)
            result["case_index"] = index
            rows.append(result)
            all_results.append(result)
            print(
                f"[{template_index}/4] {key} {index}/{len(cases)} {case['case_id']} "
                f"EXACT={result['exact_solver']['classification']} "
                f"MANIFOLD={result['manifold_solver']['classification']} "
                f"Vman={result['manifold_solver']['intersection']['absolute_component_volume_sum_mm3']:.8g} mm3",
                flush=True,
            )
        template_results.append({
            "representative_interface": list(key),
            "repeated_interfaces": [list(item) for item in keys],
            "repeat_count": len(keys),
            "relative_transform_max_identity_error": identity_error,
            "male_coupon_components": coupon_stats["connected_components"],
            "cases": rows,
        })
        bpy.data.objects.remove(male_template, do_unlink=True)

    scene_hash_after = sha256(SCENE)
    if scene_hash_before != scene_hash_after:
        raise RuntimeError("Source .blend changed during solver refinement")

    exact_uncertain = [row for row in all_results if row["exact_solver"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"]
    manifold_robust = [row for row in all_results if row["manifold_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE"]
    manifold_uncertain = [row for row in all_results if row["manifold_solver"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"]
    manifold_empty = [row for row in all_results if row["manifold_solver"]["classification"] == "EMPTY_NO_INTERSECTION"]
    manifold_contact = [row for row in all_results if row["manifold_solver"]["classification"] == "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"]
    solver_disagreements = [row for row in all_results if row["classification_changed_by_solver"]]
    exact_to_empty = [row for row in all_results if row["exact_positive_to_manifold_empty_or_contact"]]
    uncertain_to_robust = [row for row in all_results if row["exact_uncertain_to_manifold_robust"]]

    report = {
        "audit": "compact_v2_mecanum_independent_boolean_refinement_v1",
        "status": "DUAL_BOOLEAN_SOLVER_CROSS_CHECK_COMPLETED_GEOMETRY_ONLY",
        "candidate_scene": str(SCENE.relative_to(ROOT)),
        "candidate_scene_sha256_before": scene_hash_before,
        "candidate_scene_sha256_after": scene_hash_after,
        "candidate_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_combined_report": str(COMBINED_REPORT.relative_to(ROOT)),
        "source_combined_report_sha256": sha256(COMBINED_REPORT),
        "counts": {
            "interfaces": 16,
            "unique_mesh_pair_templates": len(template_results),
            "interfaces_covered_by_templates": sum(row["repeat_count"] for row in template_results),
            "key_sites_per_interface": dim.KEY_COUNT,
            "actual_key_sites_covered": 16 * dim.KEY_COUNT,
            "cases_checked_by_both_solvers": len(all_results),
            "exact_solver_topology_uncertain_cases": len(exact_uncertain),
            "manifold_robust_interference_cases": len(manifold_robust),
            "manifold_empty_cases": len(manifold_empty),
            "manifold_contact_or_zero_volume_cases": len(manifold_contact),
            "manifold_topology_uncertain_positive_cases": len(manifold_uncertain),
            "classification_disagreements": len(solver_disagreements),
            "exact_positive_to_manifold_empty_or_contact_cases": len(exact_to_empty),
            "exact_uncertain_to_manifold_robust_cases": len(uncertain_to_robust),
            "manifold_positive_components_unmapped": sum(
                sum(not component["mapped_to_key_site"] for component in row["manifold_solver"]["intersection"]["components"])
                for row in all_results
            ),
            "male_inputs_verified_closed_manifold": sum(
                row["input_geometry"]["male_key_components"] == dim.KEY_COUNT
                and row["input_geometry"]["male_boundary_edges"] == 0
                and row["input_geometry"]["male_nonmanifold_edges"] == 0
                for row in all_results
            ),
            "female_inputs_verified_closed_manifold": sum(row["input_geometry"]["female_plate_verified_closed_manifold"] for row in all_results),
            "exact_reproduction_failures": 0,
        },
        "solver_method": {
            "first_solver": "Blender Boolean Exact",
            "second_solver": "Blender Boolean Manifold (separate backend / algorithm)",
            "operation": "INTERSECT",
            "input_geometry": "Each solver receives separate duplicates of the same transformed and dimensionally perturbed male coupon and female side plate.",
            "input_validation": "Each male coupon is verified as nine closed manifold key components; each female plate is verified as one closed manifold solid and checked by 27 dimension rays.",
            "classification": "A positive intersection is robust only when the solver output has positive volume and is closed/manifold. Positive non-manifold outputs remain uncertain. Empty or zero-volume contact outputs are not counted as volumetric interference.",
            "comparison_scope": "Both solvers rerun for all 140 cases, not only the 76 Exact-uncertain cases; Exact outputs are checked against the saved source report.",
            "volume_epsilon_mm3": VOLUME_EPSILON_MM3,
        },
        "exact_solver_summary": {
            "nominal_source_results_reproduced": len(all_results) == 140,
            "source_uncertain_cases": len(exact_uncertain),
        },
        "manifold_solver_summary_by_dimension_state": group_summary(all_results, "dimension_state_id"),
        "manifold_solver_summary_by_pose_state": group_summary(all_results, "pose_state_id"),
        "classification_disagreements": [
            {
                "case_id": row["case_id"],
                "representative_interface": next(template["representative_interface"] for template in template_results if row in template["cases"]),
                "exact_classification": row["exact_solver"]["classification"],
                "exact_volume_mm3": row["exact_solver"]["intersection"]["absolute_component_volume_sum_mm3"],
                "exact_nonmanifold_edges": row["exact_solver"]["intersection"]["nonmanifold_edges"],
                "manifold_classification": row["manifold_solver"]["classification"],
                "manifold_volume_mm3": row["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"],
                "manifold_nonmanifold_edges": row["manifold_solver"]["intersection"]["nonmanifold_edges"],
            }
            for row in solver_disagreements
        ],
        "exact_uncertain_case_refinements": [
            {
                "case_id": row["case_id"],
                "dimension_state_id": row["dimension_state_id"],
                "pose_state_id": row["pose_state_id"],
                "exact_classification": row["exact_solver"]["classification"],
                "exact_volume_mm3": row["exact_solver"]["intersection"]["absolute_component_volume_sum_mm3"],
                "exact_nonmanifold_edges": row["exact_solver"]["intersection"]["nonmanifold_edges"],
                "manifold_classification": row["manifold_solver"]["classification"],
                "manifold_volume_mm3": row["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"],
                "manifold_nonmanifold_edges": row["manifold_solver"]["intersection"]["nonmanifold_edges"],
                "manifold_boundary_edges": row["manifold_solver"]["intersection"]["boundary_edges"],
            }
            for row in exact_uncertain
        ],
        "templates": template_results,
        "authorizations": {
            "all_140_cases_recomputed_with_second_solver": len(all_results) == 140,
            "source_exact_results_reproduced": True,
            "candidate_scene_unchanged": scene_hash_before == scene_hash_after,
            "continuous_tolerance_proof": False,
            "drawing_tolerances_selected": False,
            "tolerance_stack_qualified": False,
            "manufacturing_fit_approved": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "Blender Exact and Blender Manifold are two Boolean backends, but both run inside Blender and are not a physical measurement or an independent CAD-kernel certification.",
            "Agreement between solvers increases confidence in the finite geometric classification but does not prove continuous fit over unsampled translations, angles or dimensions.",
            "Solver disagreement is retained explicitly; it is not silently resolved by choosing the larger or smaller output volume.",
            "Positive Manifold output is treated as robust only when its output is closed/manifold with positive volume; any remaining non-manifold positive output stays uncertain.",
            "All dimensional and pose values remain analyst-selected sensitivity points, not drawing tolerances or process capability limits.",
            "Rigid plate transforms omit real datum variation, assembly fixture constraints, elastic compliance, contact pressure, surface finish, burrs, temperature, stress, strength, fatigue, wear and physical testing.",
            "The source scene is read-only; all operations are on temporary duplicates and the scene SHA-256 is checked before/after.",
            "ROB-02 remains blocked; no manufacturing, structural or loaded-operation release is granted.",
        ],
    }
    report = enrich_report(report)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nSUMMARY", json.dumps({"status": report["status"], "counts": report["counts"], "scene_unchanged": report["candidate_scene_unchanged"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
