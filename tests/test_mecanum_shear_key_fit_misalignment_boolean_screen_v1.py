"""Regression checks for the actual Mecanum male/female fit Boolean screen."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_fit_misalignment_boolean_screen_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"


def read_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_screen_covers_all_interfaces_keys_and_repeated_templates():
    report = read_report()
    counts = report["counts"]
    assert report["status"] == "ACTUAL_MALE_FEMALE_BOOLEAN_FIT_SCREEN_COMPLETED_GEOMETRY_ONLY"
    assert counts["interfaces"] == 16
    assert counts["unique_mesh_pair_templates"] == 4
    assert counts["interfaces_covered_by_templates"] == 16
    assert counts["key_sites_per_interface"] == 9
    assert counts["actual_key_sites_covered"] == 144
    assert all(row["repeat_count"] == 4 for row in report["templates"])


def test_each_template_extracts_nine_actual_saved_key_components():
    report = read_report()
    for template in report["templates"]:
        coupon = template["male_projection_coupon"]
        assert coupon["insertion_depth_screened_mm"] == 0.996
        assert coupon["connected_key_components"] == 9
        assert coupon["key_site_mapping_passed"] is True


def test_exact_boolean_case_count_and_directional_sampling_are_complete():
    report = read_report()
    counts = report["counts"]
    assert counts["offset_directions_per_template"] == 8
    assert counts["offset_magnitudes_per_direction_mm"] == [0.10, 0.14, 0.15, 0.16, 0.175, 0.20]
    assert counts["boolean_cases_per_template"] == 49
    assert counts["exact_boolean_cases_total"] == 196
    assert all(len(template["cases"]) == 49 for template in report["templates"])
    assert all(len(template["direction_sensitivity"]) == 8 for template in report["templates"])


def test_nominal_actual_male_female_pairs_have_no_volumetric_interference():
    report = read_report()
    assert report["summary"]["all_nominal_templates_have_empty_volumetric_intersection"] is True
    for template in report["templates"]:
        nominal = [row for row in template["cases"] if row["offset_magnitude_mm"] == 0]
        assert len(nominal) == 1
        assert nominal[0]["classification"] == "EMPTY_NO_INTERSECTION"
        assert nominal[0]["intersection"]["absolute_component_volume_sum_mm3"] == 0


def test_sampled_offsets_are_clear_through_015mm_and_interfere_at_016mm():
    report = read_report()
    summary = report["summary"]
    assert summary["largest_tested_offset_without_interference_mm"] == 0.15
    assert summary["first_tested_interference_magnitude_mm_global"] == 0.16
    assert summary["all_templates_and_directions_empty_at_0_15mm"] is True
    assert summary["all_templates_and_directions_interfere_at_0_16mm"] is True
    for template in report["templates"]:
        for direction in template["direction_sensitivity"]:
            cases = {round(row["offset_magnitude_mm"], 3): row for row in direction["cases"]}
            for magnitude in (0.10, 0.14, 0.15):
                assert cases[magnitude]["classification"] == "EMPTY_NO_INTERSECTION"
            for magnitude in (0.16, 0.175, 0.20):
                assert cases[magnitude]["classification"] == "VOLUMETRIC_INTERFERENCE"
                assert cases[magnitude]["intersection_volume_mm3"] > 0


def test_every_positive_volume_intersection_is_attributed_to_key_sites():
    report = read_report()
    assert report["summary"]["all_positive_volume_intersections_map_to_key_sites"] is True
    for template in report["templates"]:
        for row in template["cases"]:
            if row["volumetric_interference"]:
                assert row["unmapped_intersection_components"] == 0
                assert row["interfering_site_indices"]
                assert all(1 <= index <= 9 for index in row["interfering_site_indices"])
                assert row["intersection"]["boundary_edges"] == 0
                assert row["intersection"]["nonmanifold_edges"] == 0


def test_source_candidate_is_unchanged_and_no_manufacturing_authorization_is_created():
    report = read_report()
    assert report["candidate_scene_unchanged"] is True
    assert report["candidate_scene_sha256_before"] == report["candidate_scene_sha256_after"]
    assert SCENE.is_file()
    authorizations = report["authorizations"]
    assert authorizations["nominal_actual_male_female_volumetric_interference_absent"] is True
    assert authorizations["translation_sensitivity_screen_completed"] is True
    assert authorizations["fit_or_tolerance_class_selected"] is False
    assert authorizations["manufacturing_fit_approved"] is False
    assert authorizations["structural_release"] is False
    assert authorizations["manufacturing_release"] is False
    assert authorizations["loaded_operation_authorized"] is False
