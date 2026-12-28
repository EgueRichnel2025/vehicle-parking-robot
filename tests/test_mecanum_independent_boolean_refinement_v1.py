"""Regression checks for Exact/Manifold Boolean cross-verification of Mecanum fit cases."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_independent_boolean_refinement_v1.json"
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_dimensional_pose_interaction_v1.json"
REPEAT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_manifold_solver_repeatability_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
REGISTER = ROOT / "docs/project/project-task-register-v1.csv"


def read_report(path=REPORT):
    return json.loads(path.read_text(encoding="utf-8"))


def all_cases(report=None):
    report = report or read_report()
    return [case for template in report["templates"] for case in template["cases"]]


def case_at(report, interface, case_id):
    template = next(row for row in report["templates"] if row["representative_interface"] == interface)
    return next(case for case in template["cases"] if case["case_id"] == case_id)


def test_all_140_cases_are_recomputed_by_both_solvers_and_exact_is_reproduced():
    report = read_report()
    counts = report["counts"]
    assert report["status"] == "DUAL_BOOLEAN_SOLVER_CROSS_CHECK_COMPLETED_GEOMETRY_ONLY"
    assert counts["interfaces"] == 16
    assert counts["unique_mesh_pair_templates"] == 4
    assert counts["interfaces_covered_by_templates"] == 16
    assert counts["key_sites_per_interface"] == 9
    assert counts["actual_key_sites_covered"] == 144
    assert counts["cases_checked_by_both_solvers"] == 140
    assert counts["exact_solver_topology_uncertain_cases"] == 76
    assert counts["exact_reproduction_failures"] == 0
    assert all(len(template["cases"]) == 35 for template in report["templates"])


def test_all_boolean_inputs_are_closed_manifold_before_intersection():
    report = read_report()
    cases = all_cases(report)
    assert len(cases) == 140
    for case in cases:
        source = case["input_geometry"]
        assert source["male_key_components"] == 9
        assert source["male_boundary_edges"] == 0
        assert source["male_nonmanifold_edges"] == 0
        assert source["female_plate_verified_closed_manifold"] is True
        assert source["female_dimension_ray_count"] == 27
        assert source["female_maximum_dimension_error_mm"] <= 0.005
    assert report["counts"]["male_inputs_verified_closed_manifold"] == 140
    assert report["counts"]["female_inputs_verified_closed_manifold"] == 140


def test_manifold_solver_resolves_all_positive_topology_uncertainty():
    report = read_report()
    counts = report["counts"]
    assert counts["manifold_robust_interference_cases"] == 115
    assert counts["manifold_empty_cases"] == 25
    assert counts["manifold_contact_or_zero_volume_cases"] == 0
    assert counts["manifold_topology_uncertain_positive_cases"] == 0
    assert counts["manifold_positive_closed_manifold_cases"] == 115
    assert counts["manifold_positive_components_unmapped"] == 0
    assert counts["exact_uncertain_to_manifold_robust_cases"] == 75
    assert counts["exact_positive_to_manifold_empty_or_contact_cases"] == 1
    for case in all_cases(report):
        manifold = case["manifold_solver"]
        stats = manifold["intersection"]
        if manifold["classification"] == "VOLUMETRIC_INTERFERENCE":
            assert manifold["positive_volume_closed_manifold"] is True
            assert stats["absolute_component_volume_sum_mm3"] > 1e-8
            assert stats["boundary_edges"] == 0
            assert stats["nonmanifold_edges"] == 0
            assert all(component["mapped_to_key_site"] for component in stats["components"])
        elif manifold["classification"] == "EMPTY_NO_INTERSECTION":
            assert stats["absolute_component_volume_sum_mm3"] == 0
            assert stats["vertices"] == 0


def test_exact_robust_and_empty_cases_keep_their_classification_under_manifold():
    report = read_report()
    for case in all_cases(report):
        exact = case["exact_solver"]["classification"]
        manifold = case["manifold_solver"]["classification"]
        if exact == "VOLUMETRIC_INTERFERENCE":
            assert manifold == "VOLUMETRIC_INTERFERENCE"
        elif exact == "EMPTY_NO_INTERSECTION":
            assert manifold == "EMPTY_NO_INTERSECTION"
    resolution = report["solver_resolution"]
    assert resolution["all_40_exact_robust_cases_remain_manifold_robust"] is True
    assert resolution["all_24_exact_empty_cases_remain_manifold_empty"] is True


def test_75_uncertain_exact_outputs_become_robust_and_one_becomes_empty():
    report = read_report()
    resolution = report["solver_resolution"]
    assert resolution["exact_uncertain_to_manifold_robust_cases"] == 75
    assert len(resolution["exact_uncertain_to_manifold_empty_cases"]) == 1
    empty = resolution["exact_uncertain_to_manifold_empty_cases"][0]
    assert empty["case_id"] == "D1_SIDE_CLEARANCE_005_AXIAL_ZERO__P0_NOMINAL"
    assert empty["representative_interface"] == ["Front", "front_right", "LEFT"]
    assert empty["exact_volume_mm3"] > 0
    case = case_at(report, ["Front", "front_right", "LEFT"], empty["case_id"])
    assert case["exact_solver"]["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
    assert case["manifold_solver"]["classification"] == "EMPTY_NO_INTERSECTION"


def test_manifold_dimensional_family_counts_and_low_volume_flags_are_consistent():
    report = read_report()
    summary = report["manifold_solver_summary_by_dimension_state"]
    assert summary["D0_NOMINAL"]["manifold_robust_interferences"] == 4
    assert summary["D0_NOMINAL"]["manifold_empty"] == 24
    assert summary["D1_SIDE_CLEARANCE_005_AXIAL_ZERO"]["manifold_robust_interferences"] == 27
    assert summary["D1_SIDE_CLEARANCE_005_AXIAL_ZERO"]["manifold_empty"] == 1
    for dimension_id in (
        "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO",
        "D3_NEGATIVE_SIDE_001_AXIAL_002",
        "D4_SIDE_CLEARANCE_005_AXIAL_NEGATIVE_002",
    ):
        assert summary[dimension_id]["manifold_robust_interferences"] == 28
        assert summary[dimension_id]["manifold_empty"] == 0
    assert report["counts"]["manifold_low_volume_near_tangency_cases"] == 19
    assert report["counts"]["manifold_positive_cases_above_low_volume_flag"] == 96
    assert report["manifold_volume_statistics"]["low_volume_flag_mm3"] == 0.01
    assert len(report["manifold_volume_statistics"]["low_volume_cases"]) == 19
    assert all(row["volume_mm3"] <= 0.01 for row in report["manifold_volume_statistics"]["low_volume_cases"])


def test_exact_volume_inflation_is_retained_and_manifold_volume_is_separately_reported():
    report = read_report()
    # A representative Exact non-manifold output was hundreds of mm3; Manifold closes
    # the intersection with a much smaller, manifold volume and preserves both figures.
    case = case_at(report, ["Front", "front_left", "LEFT"], "D2_ZERO_SIDE_CLEARANCE_AXIAL_ZERO__P3_YAW_TILTX_POS_010")
    exact_volume = case["exact_solver"]["intersection"]["absolute_component_volume_sum_mm3"]
    manifold_volume = case["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"]
    assert case["exact_solver"]["intersection"]["nonmanifold_edges"] > 0
    assert case["manifold_solver"]["classification"] == "VOLUMETRIC_INTERFERENCE"
    assert case["manifold_solver"]["intersection"]["nonmanifold_edges"] == 0
    assert exact_volume > 250
    assert 5.3 < manifold_volume < 5.6
    assert exact_volume / manifold_volume > 50
    comparison = report["exact_vs_manifold_volume_comparison"]
    assert comparison["shared_robust_cases"] == 40
    assert comparison["median_absolute_volume_difference_mm3"] < 0.002
    assert comparison["maximum_absolute_volume_difference_mm3"] < 0.30


def test_candidate_scene_is_unchanged_and_rob02_remains_blocked():
    report = read_report()
    assert SCENE.is_file()
    assert report["candidate_scene_unchanged"] is True
    assert report["candidate_scene_sha256_before"] == report["candidate_scene_sha256_after"]
    auth = report["authorizations"]
    assert auth["all_140_cases_recomputed_with_second_solver"] is True
    assert auth["source_exact_results_reproduced"] is True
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
    assert "compact_v2_mecanum_independent_boolean_refinement_v1.json" in rob02["preuves_et_limites"]


def test_refinement_report_links_to_the_140_case_source_matrix():
    report = read_report()
    source = read_report(SOURCE_REPORT)
    assert report["source_combined_report"].endswith("compact_v2_mecanum_dimensional_pose_interaction_v1.json")
    assert source["status"] == "ACTUAL_MALE_FEMALE_DIMENSIONAL_POSE_INTERACTION_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert source["counts"]["exact_boolean_cases_total"] == 140


def test_repeatability_report_passes_all_12_replays_and_matches_refinement_results():
    refinement = read_report()
    repeat = read_report(REPEAT_REPORT)
    assert repeat["status"] == "MANIFOLD_BOOLEAN_REPEATABILITY_CHECK_COMPLETED_GEOMETRY_ONLY"
    assert repeat["probe_count"] == 4
    assert repeat["repeat_count_per_probe"] == 3
    assert repeat["boolean_replays_total"] == 12
    assert repeat["passed_probes"] == 4
    assert repeat["all_probes_passed"] is True
    assert repeat["candidate_scene_unchanged"] is True
    for probe in repeat["probes"]:
        assert probe["passed"] is True
        assert probe["classification_stable"] is True
        assert probe["volume_spread_mm3"] == 0
        assert probe["maximum_delta_from_full_matrix_report_mm3"] == 0
        case = case_at(refinement, probe["representative_interface"], probe["case_id"])
        assert case["manifold_solver"]["classification"] == probe["full_matrix_reference_classification"]
        assert case["manifold_solver"]["intersection"]["absolute_component_volume_sum_mm3"] == probe["repeats"][0]["volume_mm3"]
