"""Regression checks for the exact-Boolean Mecanum dimensional stack screen."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_key_mortise_dimensional_stack_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
ANGULAR_REPORT = ROOT / "simulation/results/compact_v2_mecanum_key_fit_angular_combined_screen_v1.json"
TRANSLATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.json"


def read_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def all_cases(report):
    return [case for template in report["templates"] for case in template["cases"]]


def case_by_id(template, case_id):
    return next(case for case in template["cases"] if case["case_id"] == case_id)


def test_screen_covers_all_interfaces_keys_templates_and_boolean_cases():
    report = read_report()
    counts = report["counts"]
    assert report["status"] == "ACTUAL_MALE_FEMALE_DIMENSIONAL_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert counts["interfaces"] == 16
    assert counts["unique_mesh_pair_templates"] == 4
    assert counts["interfaces_covered_by_templates"] == 16
    assert counts["key_sites_per_interface"] == 9
    assert counts["actual_key_sites_covered"] == 144
    assert counts["cases_per_template"] == 43
    assert counts["exact_boolean_cases_total"] == 172
    assert counts["nominal_cases_without_interference"] == 4
    assert all(template["repeat_count"] == 4 for template in report["templates"])
    assert all(len(template["cases"]) == 43 for template in report["templates"])


def test_every_female_variant_is_closed_and_has_27_passing_dimension_rays():
    report = read_report()
    all_errors = []
    for case in all_cases(report):
        check = case["female_plate_geometry_verification"]
        topology = check["mesh_topology"]
        assert check["passed"] is True
        assert check["ray_count"] == 27
        assert topology["connected_components"] == 1
        assert topology["boundary_edges"] == 0
        assert topology["nonmanifold_edges"] == 0
        assert topology["signed_volume_mm3"] > 0
        assert check["maximum_absolute_dimension_error_mm"] <= 0.005
        assert len(check["sites"]) == 9
        all_errors.append(check["maximum_absolute_dimension_error_mm"])
    assert len(all_errors) == 172
    assert max(all_errors) < 0.0021


def test_nominal_and_individual_dimension_variations_remain_without_volumetric_interference():
    report = read_report()
    for template in report["templates"]:
        assert case_by_id(template, "NOMINAL")["classification"] == "EMPTY_NO_INTERSECTION"
        for family in (
            "MALE_SIZE_ONLY",
            "FEMALE_MORTISE_SIZE_ONLY",
            "MALE_PROJECTION_ONLY",
            "FEMALE_DEPTH_ONLY",
        ):
            for case in (row for row in template["cases"] if row["family"] == family):
                assert case["classification"] == "EMPTY_NO_INTERSECTION"
                assert case["intersection"]["absolute_component_volume_sum_mm3"] == 0


def test_opposing_size_stack_with_positive_005mm_side_clearance_is_clear():
    report = read_report()
    for template in report["templates"]:
        expected_axes = {
            "RADIAL_SIZE_STACK_MPLUS0.10_FMINUS0.10": ("radial_clearance_per_side",),
            "TANGENTIAL_SIZE_STACK_MPLUS0.10_FMINUS0.10": ("tangential_clearance_per_side",),
            "BOTH_AXES_STACK_0.10": ("radial_clearance_per_side", "tangential_clearance_per_side"),
        }
        for case_id, axes in expected_axes.items():
            case = case_by_id(template, case_id)
            clearances = case["analytical_clearances_mm"]
            assert all(abs(clearances[axis] - 0.05) < 1e-9 for axis in axes)
            assert case["classification"] == "EMPTY_NO_INTERSECTION"
            assert case["volumetric_interference"] is False


def test_zero_side_clearance_cases_are_not_misrepresented_as_qualified_fits():
    report = read_report()
    for template in report["templates"]:
        radial = case_by_id(template, "RADIAL_SIZE_STACK_MPLUS0.15_FMINUS0.15")
        tangential = case_by_id(template, "TANGENTIAL_SIZE_STACK_MPLUS0.15_FMINUS0.15")
        both = case_by_id(template, "BOTH_AXES_STACK_0.15")
        assert abs(radial["analytical_clearances_mm"]["radial_clearance_per_side"]) < 1e-9
        assert abs(tangential["analytical_clearances_mm"]["tangential_clearance_per_side"]) < 1e-9
        assert abs(both["analytical_clearances_mm"]["radial_clearance_per_side"]) < 1e-9
        assert abs(both["analytical_clearances_mm"]["tangential_clearance_per_side"]) < 1e-9
        for case in (radial, tangential, both):
            assert case["classification"] in {
                "VOLUMETRIC_INTERFERENCE",
                "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN",
            }
            assert case["volumetric_interference"] is (case["classification"] == "VOLUMETRIC_INTERFERENCE")
            assert case["classification"] != "EMPTY_NO_INTERSECTION"
    assert report["counts"]["low_volume_near_tangency_cases"] == 5
    assert report["counts"]["topology_uncertain_positive_volume_cases"] == 12
    assert report["counts"]["positive_volume_boolean_output_cases"] == 48


def test_negative_side_clearance_at_018mm_opposing_size_stack_interferes_in_all_templates():
    report = read_report()
    for case_id, axis in (
        ("RADIAL_SIZE_STACK_MPLUS0.18_FMINUS0.18", "radial_clearance_per_side"),
        ("TANGENTIAL_SIZE_STACK_MPLUS0.18_FMINUS0.18", "tangential_clearance_per_side"),
        ("BOTH_AXES_STACK_0.18", "radial_clearance_per_side"),
    ):
        for template in report["templates"]:
            case = case_by_id(template, case_id)
            assert abs(case["analytical_clearances_mm"][axis] - (-0.03)) < 1e-9
            assert case["classification"] == "VOLUMETRIC_INTERFERENCE"
            assert case["intersection"]["absolute_component_volume_sum_mm3"] > 0
            assert case["intersection"]["boundary_edges"] == 0
            assert case["intersection"]["nonmanifold_edges"] == 0


def test_axial_zero_clearance_is_clear_but_negative_002mm_produces_interference():
    report = read_report()
    for template in report["templates"]:
        zero = case_by_id(template, "AXIAL_STACK_MPLUS010_FMINUS010")
        negative = case_by_id(template, "AXIAL_STACK_MPLUS012_FMINUS010")
        assert abs(zero["analytical_clearances_mm"]["axial_floor_clearance"]) < 1e-9
        assert zero["classification"] == "EMPTY_NO_INTERSECTION"
        assert abs(negative["analytical_clearances_mm"]["axial_floor_clearance"] + 0.02) < 1e-9
        assert negative["classification"] == "VOLUMETRIC_INTERFERENCE"
        assert 2.6 < negative["intersection"]["absolute_component_volume_sum_mm3"] < 2.8
        assert negative["intersection"]["connected_components"] == 9


def test_full_dimension_stack_zero_axial_clearance_is_uncertain_and_negative_stack_interferes():
    report = read_report()
    for template in report["templates"]:
        zero = case_by_id(template, "FULL_STACK_SIZE010_AXIAL010")
        negative = case_by_id(template, "FULL_STACK_SIZE016_AXIAL012")
        assert abs(zero["analytical_clearances_mm"]["radial_clearance_per_side"] - 0.05) < 1e-9
        assert abs(zero["analytical_clearances_mm"]["tangential_clearance_per_side"] - 0.05) < 1e-9
        assert abs(zero["analytical_clearances_mm"]["axial_floor_clearance"]) < 1e-9
        assert zero["classification"] == "VOLUME_PRESENT_TOPOLOGY_UNCERTAIN"
        assert abs(negative["analytical_clearances_mm"]["radial_clearance_per_side"] + 0.01) < 1e-9
        assert abs(negative["analytical_clearances_mm"]["tangential_clearance_per_side"] + 0.01) < 1e-9
        assert abs(negative["analytical_clearances_mm"]["axial_floor_clearance"] + 0.02) < 1e-9
        assert negative["classification"] == "VOLUMETRIC_INTERFERENCE"


def test_positive_boolean_intersection_components_are_attributed_and_robust_cases_are_closed():
    report = read_report()
    for case in all_cases(report):
        intersection = case["intersection"]
        if case["positive_volume_boolean_output"]:
            assert case["unmapped_intersection_components"] == 0
            assert case["interfering_site_indices"]
            assert all(1 <= site_index <= 9 for site_index in case["interfering_site_indices"])
        if case["volumetric_interference"]:
            assert case["classification"] == "VOLUMETRIC_INTERFERENCE"
            assert intersection["boundary_edges"] == 0
            assert intersection["nonmanifold_edges"] == 0
            assert intersection["absolute_component_volume_sum_mm3"] > 0
    assert report["counts"]["unmapped_interference_components"] == 0


def test_candidate_scene_is_unchanged_and_no_fit_or_release_authorizations_are_granted():
    report = read_report()
    assert SCENE.is_file()
    assert report["candidate_scene_unchanged"] is True
    assert report["candidate_scene_sha256_before"] == report["candidate_scene_sha256_after"]
    authorizations = report["authorizations"]
    assert authorizations["nominal_actual_male_female_no_volumetric_interference"] is True
    assert authorizations["dimensional_sensitivity_screen_completed"] is True
    assert authorizations["drawing_tolerances_selected"] is False
    assert authorizations["tolerance_stack_qualified"] is False
    assert authorizations["manufacturing_fit_approved"] is False
    assert authorizations["structural_release"] is False
    assert authorizations["manufacturing_release"] is False
    assert authorizations["loaded_operation_authorized"] is False


def test_prior_translation_and_angular_screens_remain_linked_and_valid():
    report = read_report()
    translation = json.loads(TRANSLATION_REPORT.read_text(encoding="utf-8"))
    angular = json.loads(ANGULAR_REPORT.read_text(encoding="utf-8"))
    assert report["source_angular_fit_report"].endswith("compact_v2_mecanum_key_fit_angular_combined_screen_v1.json")
    assert translation["status"] == "ACTUAL_MALE_FEMALE_BOOLEAN_FIT_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert angular["status"] == "ACTUAL_MALE_FEMALE_ANGULAR_COMBINED_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert translation["candidate_scene_unchanged"] is True
    assert angular["candidate_scene_unchanged"] is True
