"""Regression checks for the combined Mecanum dimensional/rigid-pose screen."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json"
DIMENSION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_key_mortise_dimensional_stack_v1.json"
ANGULAR_REPORT = ROOT / "simulation/results/compact_v2_mecanum_key_fit_angular_combined_screen_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
REGISTER = ROOT / "docs/project/project-task-register-v1.csv"


def read_report(path=REPORT):
    return json.loads(path.read_text(encoding="utf-8"))


def all_cases(report):
    return [case for template in report["templates"] for case in template["cases"]]


def case_by_id(template, case_id):
    return next(case for case in template["cases"] if case["case_id"] == case_id)


def pair_by_dimension_pose(template, dimension_id, pose_id):
    return next(case for case in template["cases"] if case["dimension_state_id"] == dimension_id and case["pose_state_id"] == pose_id)


def test_screen_covers_all_interfaces_keys_templates_and_matrix_cases():
    report = read_report()
    counts = report["counts"]
    assert report["status"] == "ACTUAL_MALE_FEMALE_DIMENSIONAL_POSE_INTERACTION_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert counts["interfaces"] == 16
    assert counts["unique_mesh_pair_templates"] == 4
    assert counts["interfaces_covered_by_templates"] == 16
    assert counts["key_sites_per_interface"] == 9
    assert counts["actual_key_sites_covered"] == 144
    assert counts["dimension_states"] == 5
    assert counts["pose_states"] == 7
    assert counts["cases_per_template"] == 35
    assert counts["exact_boolean_cases_total"] == 140
    assert counts["nominal_nominal_cases_without_interference"] == 4
    assert all(template["repeat_count"] == 4 for template in report["templates"])
    assert all(len(template["cases"]) == 35 for template in report["templates"])
    for template in report["templates"]:
        pairs = {(case["dimension_state_id"], case["pose_state_id"]) for case in template["cases"]}
        assert len(pairs) == 35


def test_all_140_modified_female_plates_are_closed_and_dimensionally_verified():
    report = read_report()
    checks = [case["female_plate_geometry_verification"] for case in all_cases(report)]
    assert len(checks) == 140
    assert all(check["passed"] is True for check in checks)
    assert all(check["ray_count"] == 27 for check in checks)
    assert all(check["mesh_topology"]["connected_components"] == 1 for check in checks)
    assert all(check["mesh_topology"]["boundary_edges"] == 0 for check in checks)
    assert all(check["mesh_topology"]["nonmanifold_edges"] == 0 for check in checks)
    assert all(check["mesh_topology"]["signed_volume_mm3"] > 0 for check in checks)
    assert all(check["maximum_absolute_dimension_error_mm"] <= 0.005 for check in checks)
    assert report["counts"]["female_plate_variants_geometry_verified"] == 140
    assert report["counts"]["female_plate_dimension_rays_checked"] == 3780
    assert report["counts"]["maximum_female_dimension_ray_error_mm"] < 0.000004


def test_analytical_side_and_axial_clearances_match_the_five_dimension_states():
    report = read_report()
    expected = {
        "D0_NOMINAL": (0.15, 0.15, 0.20),
        "D1_SIDE_CLEARANCE_005_AXIAL_ZERO": (0.05, 0.05, 0.0),
        "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO": (0.0, 0.0, 0.0),
        "D3_NEGATIVE_SIDE_001_AXIAL_002": (-0.01, -0.01, -0.02),
        "D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002": (0.05, 0.05, -0.02),
    }
    for case in all_cases(report):
        clearances = case["analytical_clearances_mm"]
        radial, tangential, axial = expected[case["dimension_state_id"]]
        assert abs(clearances["radial_clearance_per_side"] - radial) < 1e-9
        assert abs(clearances["tangential_clearance_per_side"] - tangential) < 1e-9
        assert abs(clearances["axial_floor_clearance"] - axial) < 1e-9


def test_nominal_and_boundary_dimension_states_keep_their_distinct_classifications():
    report = read_report()
    for template in report["templates"]:
        nominal = pair_by_dimension_pose(template, "D0_NOMINAL", "P0_NOMINAL")
        positive_clearance = pair_by_dimension_pose(template, "D1_SIDE_CLEARANCE_005_AXIAL_ZERO", "P0_NOMINAL")
        zero_clearance = pair_by_dimension_pose(template, "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO", "P0_NOMINAL")
        negative_stack = pair_by_dimension_pose(template, "D3_NEGATIVE_SIDE_001_AXIAL_002", "P0_NOMINAL")
        axial_stack = pair_by_dimension_pose(template, "D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002", "P0_NOMINAL")
        assert nominal["classification"] == "EMPTY_NO_INTERSECTION"
        assert positive_clearance["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
        assert zero_clearance["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
        assert negative_stack["classification"] == "VOLUMETRIC_INTERFERENCE"
        assert axial_stack["classification"] == "VOLUMETRIC_INTERFERENCE"
        assert 4.2 < negative_stack["intersection"]["absolute_component_volume_sum_mm3"] < 4.5
        assert 2.7 < axial_stack["intersection"]["absolute_component_volume_sum_mm3"] < 3.0


def test_combined_pose_intersections_are_cross_checked_against_the_prior_angular_screen():
    report = read_report()
    angular = read_report(ANGULAR_REPORT)
    assert angular["status"] == "ACTUAL_MALE_FEMALE_ANGULAR_COMBINED_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert len(report["templates"]) == len(angular["templates"]) == 4
    for combined_template, angular_template in zip(report["templates"], angular["templates"]):
        assert combined_template["representative_interface"] == angular_template["representative_interface"]
        for pose_id, angular_case_id in (("P5_FULL_POSE_POS", "COMBINED_05"), ("P6_FULL_POSE_NEG", "COMBINED_06")):
            combined = pair_by_dimension_pose(combined_template, "D0_NOMINAL", pose_id)
            prior = case_by_id(angular_template, angular_case_id)
            assert combined["classification"] == prior["classification"]
            assert abs(combined["intersection"]["absolute_component_volume_sum_mm3"] - prior["intersection"]["absolute_component_volume_sum_mm3"]) < 1e-8


def test_dimensional_only_rows_match_the_preceding_dimensional_audit():
    report = read_report()
    dimensional = read_report(DIMENSION_REPORT)
    assert dimensional["status"] == "ACTUAL_MALE_FEMALE_DIMENSIONAL_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY"
    for combined_template, dimensional_template in zip(report["templates"], dimensional["templates"]):
        assert combined_template["representative_interface"] == dimensional_template["representative_interface"]
        pairs = (
            ("D0_NOMINAL", "NOMINAL"),
            ("D1_SIDE_CLEARANCE_005_AXIAL_ZERO", "FULL_STACK_SIZE010_AXIAL010"),
            ("D3_NEGATIVE_SIDE_001_AXIAL_002", "FULL_STACK_SIZE016_AXIAL012"),
        )
        for dimension_id, prior_case_id in pairs:
            combined = pair_by_dimension_pose(combined_template, dimension_id, "P0_NOMINAL")
            prior = case_by_id(dimensional_template, prior_case_id)
            assert combined["classification"] == prior["classification"]
            assert abs(combined["intersection"]["absolute_component_volume_sum_mm3"] - prior["intersection"]["absolute_component_volume_sum_mm3"]) < 1e-8


def test_boolean_results_separate_robust_interference_from_uncertain_positive_outputs():
    report = read_report()
    cases = all_cases(report)
    counts = report["counts"]
    assert counts["volumetric_interference_cases"] == 40
    assert counts["topology_uncertain_positive_volume_cases"] == 76
    assert counts["positive_volume_boolean_output_cases"] == 116
    assert counts["low_volume_near_tangency_cases"] == 4
    assert counts["unmapped_positive_intersection_components"] == 0
    for case in cases:
        intersection = case["intersection"]
        if case["classification"] == "VOLUMETRIC_INTERFERENCE":
            assert intersection["absolute_component_volume_sum_mm3"] > 0
            assert intersection["boundary_edges"] == 0
            assert intersection["nonmanifold_edges"] == 0
            assert case["interfering_site_indices"]
        elif case["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN":
            assert intersection["absolute_component_volume_sum_mm3"] > 0
            assert intersection["boundary_edges"] > 0 or intersection["nonmanifold_edges"] > 0
        elif case["classification"] == "EMPTY_NO_INTERSECTION":
            assert intersection["absolute_component_volume_sum_mm3"] == 0
            assert intersection["vertices"] == 0
        assert case["unmapped_intersection_components"] == 0


def test_pose_model_and_report_keep_the_release_blocked():
    report = read_report()
    assert report["candidate_scene_unchanged"] is True
    assert report["candidate_scene_sha256_before"] == report["candidate_scene_sha256_after"]
    assert SCENE.is_file()
    assert report["matrix_definition"]["template_repetition"].startswith("Four unique saved mesh-pair templates")
    assert report["matrix_definition"]["pose_rotation_order"] == "R = Ry(yaw) @ Rx(tilt_x) @ Rz(tilt_z); translation is applied in local XZ after rotation around the interface pivot."
    auth = report["authorizations"]
    assert auth["nominal_nominal_actual_male_female_no_volumetric_interference"] is True
    assert auth["dimensional_pose_interaction_screen_completed"] is True
    assert auth["continuous_tolerance_proof"] is False
    assert auth["drawing_tolerances_selected"] is False
    assert auth["tolerance_stack_qualified"] is False
    assert auth["manufacturing_fit_approved"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
    with REGISTER.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    rob02 = next(row for row in rows if row["id"] == "ROB-02")
    assert rob02["statut"] == "BLOCKED"
    assert "compact_v2_mecanum_dimensional_pose_interaction_v1.json" in rob02["preuves_et_limites"]
