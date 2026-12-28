"""Regression tests for Mecanum key/mortise yaw, tilt and combined-fit screen."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_key_fit_angular_combined_screen_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
TRANSLATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.json"


def read_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def cases(template, family):
    return [row for row in template["cases"] if row["family"] == family]


def by_id(template, case_id):
    return next(row for row in template["cases"] if row["case_id"] == case_id)


def test_screen_covers_all_interfaces_and_four_repeated_mesh_templates():
    report = read_report()
    counts = report["counts"]
    assert report["status"] == "ACTUAL_MALE_FEMALE_ANGULAR_COMBINED_BOOLEAN_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert counts["interfaces"] == 16
    assert counts["unique_mesh_pair_templates"] == 4
    assert counts["interfaces_covered_by_templates"] == 16
    assert counts["actual_key_sites_covered"] == 144
    assert counts["cases_per_template"] == 39
    assert counts["exact_boolean_cases_total"] == 156
    assert counts["nominal_cases_without_interference"] == 4
    assert counts["topology_uncertain_positive_volume_cases"] == 0
    assert counts["unmapped_interference_components"] == 0
    assert all(template["repeat_count"] == 4 for template in report["templates"])


def test_saved_male_projection_is_extracted_as_nine_mapped_key_coupons():
    report = read_report()
    for template in report["templates"]:
        coupon = template["male_projection_coupon"]
        assert coupon["screened_insertion_depth_mm"] == 0.996
        assert coupon["connected_key_components"] == 9
        assert coupon["key_site_mapping_passed"] is True


def test_yaw_is_clear_through_020deg_and_interferes_from_first_sample_025deg():
    report = read_report()
    summary = report["family_summary"]["YAW_ONLY"]
    assert summary["cases"] == 40
    assert summary["volumetric_interference_cases"] == 24
    for template in report["templates"]:
        yaw = cases(template, "YAW_ONLY")
        assert len(yaw) == 10
        for sign in (-1, 1):
            assert by_id(template, f"YAW_{sign:+d}_0.10deg")["classification"] == "EMPTY_NO_INTERSECTION"
            assert by_id(template, f"YAW_{sign:+d}_0.20deg")["classification"] == "EMPTY_NO_INTERSECTION"
            assert by_id(template, f"YAW_{sign:+d}_0.25deg")["classification"] == "VOLUMETRIC_INTERFERENCE"
            assert by_id(template, f"YAW_{sign:+d}_0.30deg")["classification"] == "VOLUMETRIC_INTERFERENCE"


def test_tilt_x_is_clear_through_025deg_and_interferes_from_035deg():
    report = read_report()
    assert report["family_summary"]["TILT_X_ONLY"]["volumetric_interference_cases"] == 16
    for template in report["templates"]:
        for sign in (-1, 1):
            assert by_id(template, f"TILT_X_ONLY_{sign:+d}_0.25deg")["classification"] == "EMPTY_NO_INTERSECTION"
            assert by_id(template, f"TILT_X_ONLY_{sign:+d}_0.35deg")["classification"] == "VOLUMETRIC_INTERFERENCE"


def test_tilt_z_is_clear_through_025deg_and_interferes_from_035deg():
    report = read_report()
    assert report["family_summary"]["TILT_Z_ONLY"]["volumetric_interference_cases"] == 16
    for template in report["templates"]:
        for sign in (-1, 1):
            assert by_id(template, f"TILT_Z_ONLY_{sign:+d}_0.25deg")["classification"] == "EMPTY_NO_INTERSECTION"
            assert by_id(template, f"TILT_Z_ONLY_{sign:+d}_0.35deg")["classification"] == "VOLUMETRIC_INTERFERENCE"


def test_simple_combined_cases_01_to_04_remain_clear_in_all_templates():
    report = read_report()
    for template in report["templates"]:
        for case_id in ("COMBINED_01", "COMBINED_02", "COMBINED_03", "COMBINED_04"):
            assert by_id(template, case_id)["classification"] == "EMPTY_NO_INTERSECTION"


def test_combined_cases_05_and_06_are_small_positive_volume_near_tangencies():
    report = read_report()
    assert report["counts"]["low_volume_near_tangency_cases"] == 4
    assert report["counts"]["low_volume_near_tangency_threshold_mm3"] == 0.001
    near_tangent = []
    for template in report["templates"]:
        for case_id in ("COMBINED_05", "COMBINED_06"):
            row = by_id(template, case_id)
            if row["low_volume_near_tangency"]:
                near_tangent.append(row)
                assert 0 < row["intersection"]["absolute_component_volume_sum_mm3"] <= 0.001
                assert row["classification"] == "VOLUMETRIC_INTERFERENCE"
                assert len(row["interfering_site_indices"]) == 1
    assert len(near_tangent) == 4


def test_combined_cases_07_and_08_interfere_in_every_template():
    report = read_report()
    assert report["family_summary"]["COMBINED_TRANSLATION_YAW_TILT"]["volumetric_interference_cases"] == 12
    for template in report["templates"]:
        for case_id in ("COMBINED_07", "COMBINED_08"):
            row = by_id(template, case_id)
            assert row["classification"] == "VOLUMETRIC_INTERFERENCE"
            assert row["intersection"]["absolute_component_volume_sum_mm3"] > 0.1
            assert len(row["interfering_site_indices"]) >= 4


def test_all_positive_intersection_components_are_topologically_certain_and_site_mapped():
    report = read_report()
    for template in report["templates"]:
        for row in template["cases"]:
            if row["volumetric_interference"]:
                assert row["unmapped_intersection_components"] == 0
                assert row["interfering_site_indices"]
                assert all(1 <= site_index <= 9 for site_index in row["interfering_site_indices"])
                assert row["intersection"]["boundary_edges"] == 0
                assert row["intersection"]["nonmanifold_edges"] == 0


def test_saved_scene_is_unchanged_and_manufacturing_remains_unapproved():
    report = read_report()
    assert SCENE.is_file()
    assert report["candidate_scene_unchanged"] is True
    assert report["candidate_scene_sha256_before"] == report["candidate_scene_sha256_after"]
    auth = report["authorizations"]
    assert auth["nominal_actual_male_female_no_volumetric_interference"] is True
    assert auth["yaw_tilt_and_combined_sensitivity_screen_completed"] is True
    assert auth["tolerance_stack_selected"] is False
    assert auth["manufacturing_fit_approved"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
    translation = json.loads(TRANSLATION_REPORT.read_text(encoding="utf-8"))
    assert translation["status"] == "ACTUAL_MALE_FEMALE_BOOLEAN_FIT_SCREEN_COMPLETED_GEOMETRY_ONLY"
