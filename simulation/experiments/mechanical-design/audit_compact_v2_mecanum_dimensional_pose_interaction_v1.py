#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact-Boolean interaction screen coupling Mecanum size/depth stacks with rigid pose errors."""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import audit_compact_v2_mecanum_key_mortise_dimensional_stack_v1 as dim

SCENE = dim.SCENE
BUILD = dim.BUILD
VALIDATION = dim.VALIDATION
SOURCE = dim.SOURCE
DIMENSION_REPORT = dim.OUTPUT
ANGULAR_REPORT = dim.ANGULAR_SCREEN
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json"
VOLUME_EPSILON_MM3 = dim.VOLUME_EPSILON_MM3
LOW_VOLUME_FLAG_MM3 = dim.LOW_VOLUME_FLAG_MM3


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def dimension_states():
    """Five deterministic dimension states, including positive/zero/negative clearance boundaries."""
    zero = {
        "male_radial_delta_mm": 0.0, "male_tangential_delta_mm": 0.0,
        "female_radial_delta_mm": 0.0, "female_tangential_delta_mm": 0.0,
        "male_projection_delta_mm": 0.0, "female_depth_delta_mm": 0.0,
    }
    return [
        {"dimension_state_id": "D0_NOMINAL", "dimension_family": "NOMINAL", **zero},
        {
            "dimension_state_id": "D1_SIDE_CLEARANCE_005_AXIAL_ZERO", "dimension_family": "POSITIVE_SIDE_CLEARANCE_AXIAL_ZERO",
            "male_radial_delta_mm": 0.10, "male_tangential_delta_mm": 0.10,
            "female_radial_delta_mm": -0.10, "female_tangential_delta_mm": -0.10,
            "male_projection_delta_mm": 0.10, "female_depth_delta_mm": -0.10,
        },
        {
            "dimension_state_id": "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO", "dimension_family": "ZERO_SIDE_CLEARANCE_BOUNDARY",
            "male_radial_delta_mm": 0.15, "male_tangential_delta_mm": 0.15,
            "female_radial_delta_mm": -0.15, "female_tangential_delta_mm": -0.15,
            "male_projection_delta_mm": 0.10, "female_depth_delta_mm": -0.10,
        },
        {
            "dimension_state_id": "D3_NEGATIVE_SIDE_001_AXIAL_002", "dimension_family": "NEGATIVE_SIDE_AND_AXIAL_CLEARANCE",
            "male_radial_delta_mm": 0.16, "male_tangential_delta_mm": 0.16,
            "female_radial_delta_mm": -0.16, "female_tangential_delta_mm": -0.16,
            "male_projection_delta_mm": 0.12, "female_depth_delta_mm": -0.10,
        },
        {
            "dimension_state_id": "D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002", "dimension_family": "POSITIVE_SIDE_CLEARANCE_NEGATIVE_AXIAL_CLEARANCE",
            "male_radial_delta_mm": 0.10, "male_tangential_delta_mm": 0.10,
            "female_radial_delta_mm": -0.10, "female_tangential_delta_mm": -0.10,
            "male_projection_delta_mm": 0.12, "female_depth_delta_mm": -0.10,
        },
    ]


def pose_states():
    """Seven plate poses; signed pairs expose directionality and combined-axis coupling."""
    return [
        {"pose_state_id": "P0_NOMINAL", "pose_family": "NOMINAL_POSE", "dx_mm": 0.0, "dz_mm": 0.0, "yaw_deg": 0.0, "tilt_x_deg": 0.0, "tilt_z_deg": 0.0},
        {"pose_state_id": "P1_TRANSLATE_X_POS_005", "pose_family": "TRANSLATION_ONLY", "dx_mm": 0.05, "dz_mm": 0.0, "yaw_deg": 0.0, "tilt_x_deg": 0.0, "tilt_z_deg": 0.0},
        {"pose_state_id": "P2_TRANSLATE_X_NEG_005", "pose_family": "TRANSLATION_ONLY", "dx_mm": -0.05, "dz_mm": 0.0, "yaw_deg": 0.0, "tilt_x_deg": 0.0, "tilt_z_deg": 0.0},
        {"pose_state_id": "P3_YAW_TILTX_POS_010", "pose_family": "YAW_TILT_ONLY", "dx_mm": 0.0, "dz_mm": 0.0, "yaw_deg": 0.10, "tilt_x_deg": 0.10, "tilt_z_deg": 0.0},
        {"pose_state_id": "P4_YAW_TILTX_NEG_010", "pose_family": "YAW_TILT_ONLY", "dx_mm": 0.0, "dz_mm": 0.0, "yaw_deg": -0.10, "tilt_x_deg": -0.10, "tilt_z_deg": 0.0},
        {"pose_state_id": "P5_FULL_POSE_POS", "pose_family": "TRANSLATION_YAW_BOTH_TILTS", "dx_mm": 0.05, "dz_mm": 0.05, "yaw_deg": 0.10, "tilt_x_deg": 0.10, "tilt_z_deg": 0.10},
        {"pose_state_id": "P6_FULL_POSE_NEG", "pose_family": "TRANSLATION_YAW_BOTH_TILTS", "dx_mm": -0.05, "dz_mm": -0.05, "yaw_deg": -0.10, "tilt_x_deg": -0.10, "tilt_z_deg": -0.10},
    ]


def compose_cases():
    cases = []
    for d_state in dimension_states():
        for p_state in pose_states():
            case = {**d_state, **p_state}
            case["case_id"] = f"{d_state['dimension_state_id']}__{p_state['pose_state_id']}"
            cases.append(case)
    return cases


def pose_matrix(case, interface_y_mm):
    yaw = Matrix.Rotation(math.radians(float(case["yaw_deg"])), 4, "Y")
    tilt_x = Matrix.Rotation(math.radians(float(case["tilt_x_deg"])), 4, "X")
    tilt_z = Matrix.Rotation(math.radians(float(case["tilt_z_deg"])), 4, "Z")
    rotation = yaw @ tilt_x @ tilt_z
    pivot = Vector((0.0, interface_y_mm / 1000.0, 0.0))
    translate_to_origin = Matrix.Translation(-pivot)
    translate_back = Matrix.Translation(pivot)
    in_plane_shift = Matrix.Translation(Vector((float(case["dx_mm"]) / 1000.0, 0.0, float(case["dz_mm"]) / 1000.0)))
    return in_plane_shift @ translate_back @ rotation @ translate_to_origin


def classify_intersection(intersection):
    volume = intersection["absolute_component_volume_sum_mm3"]
    if volume > VOLUME_EPSILON_MM3:
        return "VOLUMETRIC_INTERFERENCE" if intersection["boundary_edges"] == 0 and intersection["nonmanifold_edges"] == 0 else "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    if intersection["vertices"] == 0:
        return "EMPTY_NO_INTERSECTION"
    return "CONTACT_OR_BOOLEAN_TOPOLOGY_ONLY"


def run_interaction_case(male_template, plate_source, case, site_rows, interface_y_mm, side):
    male = dim.duplicate_mesh(male_template, "_TEMP_COMBINED_DIM_POSE_MALE")
    plate = dim.duplicate_mesh(plate_source, "_TEMP_COMBINED_DIM_POSE_FEMALE")
    dim.transform_male_coupon(male, site_rows, interface_y_mm, side, case)
    dim.modify_female_plate(plate, site_rows, interface_y_mm, side, case)
    female_verification = dim.verify_female_geometry(plate, site_rows, interface_y_mm, side, case)

    # The female solid is transformed as a rigid body about the same mating-plane pivot
    # used by the independent angular screen. Male dimensions remain in the local frame.
    plate.matrix_local = pose_matrix(case, interface_y_mm) @ plate.matrix_local
    bpy.context.view_layer.update()
    dim.apply_boolean(male, plate, "INTERSECT", "EXACT_COMBINED_DIMENSION_POSE_INTERSECTION")
    intersection = dim.mesh_stats_and_components(male, site_rows)
    bpy.data.objects.remove(male, do_unlink=True)
    bpy.data.objects.remove(plate, do_unlink=True)

    classification = classify_intersection(intersection)
    volume = intersection["absolute_component_volume_sum_mm3"]
    mapped_sites = sorted({row["nearest_site_index"] for row in intersection["components"] if row["mapped_to_key_site"]})
    unmapped = sum(not row["mapped_to_key_site"] for row in intersection["components"])
    male_r = dim.KEY_RADIAL_LENGTH_MM + float(case["male_radial_delta_mm"])
    male_t = dim.KEY_TANGENTIAL_WIDTH_MM + float(case["male_tangential_delta_mm"])
    female_r = dim.MORTISE_RADIAL_LENGTH_MM + float(case["female_radial_delta_mm"])
    female_t = dim.MORTISE_TANGENTIAL_WIDTH_MM + float(case["female_tangential_delta_mm"])
    male_depth = dim.KEY_PROJECTION_MM + float(case["male_projection_delta_mm"])
    female_depth = dim.MORTISE_DEPTH_MM + float(case["female_depth_delta_mm"])
    return {
        **case,
        "actual_dimensions_mm": {
            "male_key_radial_length": male_r,
            "male_key_tangential_width": male_t,
            "female_main_mortise_radial_length": female_r,
            "female_main_mortise_tangential_width": female_t,
            "male_key_projection": male_depth,
            "female_mortise_depth": female_depth,
        },
        "analytical_clearances_mm": {
            "radial_clearance_per_side": (female_r - male_r) / 2,
            "tangential_clearance_per_side": (female_t - male_t) / 2,
            "axial_floor_clearance": female_depth - male_depth,
        },
        "pose_applied_to": "female_side_plate_rigid_body",
        "pose_pivot": {"x_mm": 0.0, "y_mm": interface_y_mm, "z_mm": 0.0},
        "pose_rotation_order": "Ry(yaw) @ Rx(tilt_x) @ Rz(tilt_z)",
        "female_plate_geometry_verification": female_verification,
        "intersection": intersection,
        "classification": classification,
        "positive_volume_boolean_output": volume > VOLUME_EPSILON_MM3,
        "volumetric_interference": classification == "VOLUMETRIC_INTERFERENCE",
        "topology_uncertain_positive_volume": classification == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN",
        "low_volume_near_tangency": classification == "VOLUMETRIC_INTERFERENCE" and volume <= LOW_VOLUME_FLAG_MM3,
        "interfering_site_indices": mapped_sites,
        "unmapped_intersection_components": unmapped,
    }


def summarize(rows, key_name):
    summary = {}
    for key in sorted({row[key_name] for row in rows}):
        group = [row for row in rows if row[key_name] == key]
        summary[key] = {
            "cases": len(group),
            "volumetric_interference_cases": sum(row["volumetric_interference"] for row in group),
            "topology_uncertain_positive_volume_cases": sum(row["topology_uncertain_positive_volume"] for row in group),
            "empty_no_intersection_cases": sum(row["classification"] == "EMPTY_NO_INTERSECTION" for row in group),
            "low_volume_near_tangency_cases": sum(row["low_volume_near_tangency"] for row in group),
            "maximum_intersection_volume_mm3": max((row["intersection"]["absolute_component_volume_sum_mm3"] for row in group), default=0.0),
            "interfering_case_ids": [row["case_id"] for row in group if row["volumetric_interference"]],
        }
    return summary


def main():
    scene_hash_before = sha256(SCENE)
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    dimension_report = json.loads(DIMENSION_REPORT.read_text(encoding="utf-8"))
    angular_report = json.loads(ANGULAR_REPORT.read_text(encoding="utf-8"))
    if build.get("status") != "MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_BUILT_NOT_STRUCTURAL":
        raise RuntimeError("R0.175 candidate build report is not valid")
    if validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY":
        raise RuntimeError("R0.175 independent reopen validation must pass")
    if dimension_report.get("status") != "ACTUAL_MALE_FEMALE_DIMENSIONAL_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY":
        raise RuntimeError("Preceding dimensional screen must pass")
    if angular_report.get("status") != "ACTUAL_MALE_FEMALE_ANGULAR_COMBINED_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY":
        raise RuntimeError("Preceding angular screen must pass")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    monoblocks, plates = dim.key_objects_by_identity()
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError("Expected 16 matched monoblock/side-plate interfaces")
    build_rows = {(r["robot_end"], r["wheel_position"], r["face_side"]): r for r in build["interfaces"]}
    source_rows = {(r["robot_end"], r["wheel_position"], r["face_side"]): r for r in source["interfaces"]}
    specs = compose_cases()
    templates, all_results = [], []

    for template_index, template in enumerate(validation["mesh_pair_templates"], start=1):
        keys = [tuple(item) for item in template["interfaces"]]
        if len(keys) != 4:
            raise RuntimeError("Each validated mesh-pair template must represent four repeated interfaces")
        key = keys[0]
        mono, plate = monoblocks[key], plates[key]
        if dim.mesh_hash(mono) != template["monoblock_mesh_sha256"] or dim.mesh_hash(plate) != template["side_plate_mesh_sha256"]:
            raise RuntimeError(f"Reopened source mesh hash mismatch for {key}")
        relative = mono.matrix_world.inverted() @ plate.matrix_world
        transform_error = max(abs(relative[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
        if transform_error > 1e-7:
            raise RuntimeError(f"Relative interface transform is not identity for {key}")
        build_row = build_rows[key]
        site_rows = source_rows[key]["sites"]
        interface_y = float(build_row["interface_plane_local_y_mm"])
        male_template = dim.extract_male_projection(mono, interface_y, key[2])
        coupon_stats = dim.mesh_stats_and_components(male_template, site_rows)
        if coupon_stats["connected_components"] != dim.KEY_COUNT or coupon_stats["absolute_component_volume_sum_mm3"] <= VOLUME_EPSILON_MM3:
            raise RuntimeError(f"Saved male coupon extraction failed for {key}")
        if any(not component["mapped_to_key_site"] for component in coupon_stats["components"]):
            raise RuntimeError(f"Saved male coupon contains an unmapped key for {key}")

        rows = []
        for case_index, case in enumerate(specs, start=1):
            result = run_interaction_case(male_template, plate, case, site_rows, interface_y, key[2])
            result["case_index"] = case_index
            rows.append(result)
            all_results.append(result)
            print(
                f"[{template_index}/4] {key} {case_index}/{len(specs)} {case['case_id']} "
                f"{result['classification']} V={result['intersection']['absolute_component_volume_sum_mm3']:.8g} mm3 "
                f"Cr={result['analytical_clearances_mm']['radial_clearance_per_side']:+.3f} "
                f"Ct={result['analytical_clearances_mm']['tangential_clearance_per_side']:+.3f} "
                f"Ca={result['analytical_clearances_mm']['axial_floor_clearance']:+.3f}",
                flush=True,
            )
        for d_state in dimension_states():
            nominal_pose = next(row for row in rows if row["dimension_state_id"] == d_state["dimension_state_id"] and row["pose_state_id"] == "P0_NOMINAL")
            if d_state["dimension_state_id"] == "D0_NOMINAL" and nominal_pose["classification"] != "EMPTY_NO_INTERSECTION":
                raise RuntimeError(f"Nominal dimension/pose intersection is not empty for {key}")
        if any(row["unmapped_intersection_components"] for row in rows if row["positive_volume_boolean_output"]):
            raise RuntimeError(f"Positive intersection component could not be mapped to a key site for {key}")
        templates.append({
            "representative_interface": list(key),
            "repeated_interfaces": [list(item) for item in keys],
            "repeat_count": len(keys),
            "relative_transform_max_identity_error": transform_error,
            "male_coupon": {"full_saved_key_projection_included": True, "near_interface_crop_mm": dim.CROP_NEAR_INTERFACE_MM, "far_tip_crop_mm": 0.0, "key_components": coupon_stats["connected_components"], "component_site_mapping_passed": True},
            "cases": rows,
        })
        bpy.data.objects.remove(male_template, do_unlink=True)

    scene_hash_after = sha256(SCENE)
    if scene_hash_before != scene_hash_after:
        raise RuntimeError("Saved candidate .blend scene changed during combined screening")
    female_checks = [row["female_plate_geometry_verification"] for row in all_results]
    interferences = [row for row in all_results if row["volumetric_interference"]]
    uncertain = [row for row in all_results if row["topology_uncertain_positive_volume"]]
    report = {
        "audit": "compact_v2_mecanum_dimensional_pose_interaction_v1",
        "status": "ACTUAL_MALE_FEMALE_DIMENSIONAL_POSE_INTERACTION_SCREEN_COMPLETED_GEOMETRY_ONLY",
        "candidate_scene": str(SCENE.relative_to(ROOT)),
        "candidate_scene_sha256_before": scene_hash_before,
        "candidate_scene_sha256_after": scene_hash_after,
        "candidate_scene_unchanged": scene_hash_before == scene_hash_after,
        "source_build_report": str(BUILD.relative_to(ROOT)),
        "source_validation_report": str(VALIDATION.relative_to(ROOT)),
        "source_dimensional_report": str(DIMENSION_REPORT.relative_to(ROOT)),
        "source_angular_report": str(ANGULAR_REPORT.relative_to(ROOT)),
        "counts": {
            "interfaces": len(monoblocks), "unique_mesh_pair_templates": len(templates),
            "interfaces_covered_by_templates": sum(row["repeat_count"] for row in templates),
            "key_sites_per_interface": dim.KEY_COUNT, "actual_key_sites_covered": 16 * dim.KEY_COUNT,
            "dimension_states": len(dimension_states()), "pose_states": len(pose_states()),
            "cases_per_template": len(specs), "exact_boolean_cases_total": len(all_results),
            "nominal_nominal_cases_without_interference": sum(row["dimension_state_id"] == "D0_NOMINAL" and row["pose_state_id"] == "P0_NOMINAL" and not row["volumetric_interference"] for row in all_results),
            "volumetric_interference_cases": len(interferences),
            "positive_volume_boolean_output_cases": sum(row["positive_volume_boolean_output"] for row in all_results),
            "topology_uncertain_positive_volume_cases": len(uncertain),
            "low_volume_near_tangency_cases": sum(row["low_volume_near_tangency"] for row in all_results),
            "unmapped_positive_intersection_components": sum(row["unmapped_intersection_components"] for row in all_results),
            "female_plate_variants_geometry_verified": sum(row["passed"] for row in female_checks),
            "female_plate_dimension_rays_checked": sum(row["ray_count"] for row in female_checks),
            "maximum_female_dimension_ray_error_mm": max(row["maximum_absolute_dimension_error_mm"] for row in female_checks),
        },
        "matrix_definition": {
            "dimension_states": dimension_states(), "pose_states": pose_states(),
            "total_cases_per_template": 35,
            "template_repetition": "Four unique saved mesh-pair templates repeat four times each across all 16 interfaces and 144 physical key sites.",
            "dimension_geometry": "Actual saved male coupon dimensions/projection are altered using the dimensional audit transforms; actual female mortises/depth are modified by exact Boolean operations and checked by mesh topology and 27 dimension rays per plate.",
            "pose_geometry": "The modified female side plate is rigidly transformed around the local mating-plane pivot, then intersected against the dimensionally modified male coupon.",
            "pose_rotation_order": "R = Ry(yaw) @ Rx(tilt_x) @ Rz(tilt_z); translation is applied in local XZ after rotation around the interface pivot.",
            "pose_values_are_not_selected_process_tolerances": True,
            "dimension_values_are_not_selected_process_tolerances": True,
        },
        "dimension_family_summary": summarize(all_results, "dimension_state_id"),
        "pose_family_summary": summarize(all_results, "pose_state_id"),
        "dimension_pose_cross_summary": {
            f"{dimension_id}__{pose_id}": {
                "cases": len(group),
                "volumetric_interference_cases": sum(row["volumetric_interference"] for row in group),
                "topology_uncertain_positive_volume_cases": sum(row["topology_uncertain_positive_volume"] for row in group),
                "maximum_intersection_volume_mm3": max((row["intersection"]["absolute_component_volume_sum_mm3"] for row in group), default=0.0),
                "classifications": sorted({row["classification"] for row in group}),
            }
            for dimension_id in sorted({row["dimension_state_id"] for row in all_results})
            for pose_id in sorted({row["pose_state_id"] for row in all_results})
            for group in [[row for row in all_results if row["dimension_state_id"] == dimension_id and row["pose_state_id"] == pose_id]]
        },
        "templates": templates,
        "authorizations": {
            "nominal_nominal_actual_male_female_no_volumetric_interference": all(row["dimension_state_id"] != "D0_NOMINAL" or row["pose_state_id"] != "P0_NOMINAL" or not row["volumetric_interference"] for row in all_results),
            "dimensional_pose_interaction_screen_completed": True,
            "continuous_tolerance_proof": False, "drawing_tolerances_selected": False,
            "tolerance_stack_qualified": False, "manufacturing_fit_approved": False,
            "structural_release": False, "manufacturing_release": False, "loaded_operation_authorized": False,
        },
        "limitations": [
            "The 35 points per template form a deterministic finite sensitivity matrix, not a continuous tolerance proof, statistical stack, worst-case proof or Monte Carlo study.",
            "Dimension increments and rigid pose values are analyst-selected sensitivity points, not drawing tolerances, datum specifications, process capabilities or acceptance limits.",
            "The model combines actual saved male and female geometry, but uses a rigid side-plate transform and does not represent real assembly fixturing, contact, elastic deformation or local compliance.",
            "Female plate dimensional verification is performed in its unposed local geometry before the rigid pose transform; the rigid transform does not alter those dimensions.",
            "The male root fillet scales with radial/tangential key dimensions and is not varied independently; the female entry-mouth relief is held fixed.",
            "Positive Boolean volume is a geometric collision indicator only. Topology-uncertain positive outputs and near-tangencies are not classified as approved fit or robust rejection without numerical refinement.",
            "No material, manufacturing process, surface finish, coating, burr, thermal change, assembly force, contact pressure, load transfer, stress, strength, fatigue, wear, physical fit test or service life is assessed.",
            "The source .blend was opened and queried read-only; all test geometry was created on temporary duplicates and the source scene SHA-256 was checked before and after.",
            "No fit, structural, manufacturing or loaded-operation release is granted; ROB-02 remains blocked.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("\nSUMMARY", json.dumps({"status": report["status"], "counts": report["counts"], "dimension_family_summary": report["dimension_family_summary"], "pose_family_summary": report["pose_family_summary"], "scene_unchanged": report["candidate_scene_unchanged"]}, indent=2), flush=True)


if __name__ == "__main__":
    main()
