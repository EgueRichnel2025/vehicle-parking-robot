# SPDX-License-Identifier: Apache-2.0
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.json"
CSV_REPORT = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.csv"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def load_rows():
    with CSV_REPORT.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def test_screen_covers_every_support_end_and_all_parameter_combinations():
    report = load_report()
    rows = load_rows()
    assert report["inventory"] == {
        "wheel_assemblies": 8,
        "rollers": 72,
        "stationary_pins": 72,
        "support_end_sites": 144,
        "support_shoulder_od_scenarios": 3,
        "post_hole_layouts": 7,
        "washer_thickness_scenarios": 2,
        "scenario_rows": 6048,
    }
    site_keys = {
        (row["robot_end"], row["wheel_position"], row["roller_index"], row["support_side"])
        for row in rows
    }
    assert len(site_keys) == 144
    assert len(rows) == 144 * 3 * 7 * 2


def test_12_10_mm_shoulder_has_positive_radial_margin_and_five_layouts_pass():
    report = load_report()
    summary = report["screen_summary"]
    by_od = summary["support_scenario_summary"]
    assert math.isclose(by_od["12.00"]["radial_shoulder_margin_to_washer_mm"], -0.025, abs_tol=1e-9)
    assert math.isclose(by_od["12.05"]["radial_shoulder_margin_to_washer_mm"], 0.0, abs_tol=1e-9)
    assert math.isclose(by_od["12.10"]["radial_shoulder_margin_to_washer_mm"], 0.025, abs_tol=1e-9)

    expected = {
        "SINGLE_DOWEL_0.40_0.50",
        "SINGLE_DOWEL_0.50_0.60",
        "DUAL_DOWEL_0.35_0.45",
        "TRIPLE_DOWEL_0.20_0.30",
        "TRIPLE_DOWEL_0.25_0.35",
    }
    passing = {
        name for name, item in by_od["12.10"]["layout_results"].items()
        if item["passing_site_thickness_rows"] == 144 * 2
    }
    assert passing == expected
    assert by_od["12.00"]["layout_results"]["SINGLE_DOWEL_0.40_0.50"]["passing_site_thickness_rows"] == 0


def test_hole_area_deduction_preserves_or_rejects_bushing_face_thresholds():
    rows = load_rows()
    od1210 = [row for row in rows if float(row["support_shoulder_od_scenario_mm"]) == 12.10]
    min_coverage_by_layout = {
        layout: min(
            float(row["bushing_end_face_coverage_fraction_after_holes"])
            for row in od1210 if row["layout"] == layout
        )
        for layout in {row["layout"] for row in od1210}
    }
    assert min_coverage_by_layout["SINGLE_DOWEL_0.40_0.50"] >= 0.98
    assert min_coverage_by_layout["SINGLE_DOWEL_0.50_0.60"] >= 0.98
    assert min_coverage_by_layout["DUAL_DOWEL_0.35_0.45"] >= 0.98
    assert min_coverage_by_layout["TRIPLE_DOWEL_0.20_0.30"] >= 0.98
    assert min_coverage_by_layout["TRIPLE_DOWEL_0.25_0.35"] >= 0.98
    assert min_coverage_by_layout["DUAL_DOWEL_0.40_0.50"] < 0.98
    assert min_coverage_by_layout["TRIPLE_DOWEL_0.30_0.40"] < 0.98


def test_post_hole_clearance_edge_margin_play_and_axial_headroom_are_positive():
    report = load_report()
    layouts = report["scenario_assumptions"]["post_layouts"]
    summary = report["screen_summary"]["support_scenario_summary"]["12.10"]["layout_results"]
    for layout in layouts:
        metrics = summary[layout["layout"]]
        assert math.isclose(metrics["diametral_pin_hole_clearance_mm"], 0.10, abs_tol=1e-12)
        assert math.isclose(metrics["radial_pin_hole_clearance_mm"], 0.05, abs_tol=1e-12)
        assert metrics["minimum_hole_edge_margin_to_washer_annulus_mm"] > 0.0
        assert 0.55 < metrics["one_way_angular_free_play_deg"] < 0.57
        assert metrics["peak_to_peak_angular_free_play_deg"] == 2 * metrics["one_way_angular_free_play_deg"]

    rows = [row for row in load_rows() if row["geometry_only_concept_screen_pass"] == "True"]
    assert len(rows) == 144 * 2 * 5 * 2  # OD 12.05 and 12.10 both have zero-or-positive shoulder margin
    assert min(float(row["post_tip_clearance_to_minimum_washer_top_mm"]) for row in rows) >= 0.02 - 1e-12
    assert min(float(row["worst_case_residual_gap_per_end_mm"]) for row in rows) > 0.0


def test_torque_sensitivity_is_linear_and_does_not_claim_strength():
    report = load_report()
    layouts = report["screen_summary"]["support_scenario_summary"]["12.10"]["layout_results"]
    single = layouts["SINGLE_DOWEL_0.40_0.50"]
    dual = layouts["DUAL_DOWEL_0.40_0.50"]
    triple = layouts["TRIPLE_DOWEL_0.25_0.35"]
    assert math.isclose(single["one_post_takes_all_shear_mpa_at_0p10_nm"], 156.0, rel_tol=0.002)
    assert math.isclose(dual["equal_share_shear_mpa_at_0p10_nm"], 78.0, rel_tol=0.002)
    assert math.isclose(dual["one_post_takes_all_shear_mpa_at_0p10_nm"], 156.0, rel_tol=0.002)
    assert math.isclose(triple["equal_share_shear_mpa_at_0p10_nm"], 133.1, rel_tol=0.002)

    row = next(row for row in load_rows() if row["layout"] == "SINGLE_DOWEL_0.40_0.50")
    assert math.isclose(
        float(row["post_shear_equal_share_at_0p10_nm_mpa"]),
        10 * float(row["post_shear_equal_share_at_0p01_nm_mpa"]),
        rel_tol=1e-12,
    )
    assert report["scenario_assumptions"]["torque_values_are_unmeasured_sensitivity_inputs_not_service_loads"] is True


def test_scene_is_not_modified_and_no_hardware_or_manufacturing_selection_is_made():
    report = load_report()
    assert report["source_files"]["scene_modified_by_this_screen"] is False
    assert report["decision"]["selected_washer"] is None
    assert report["decision"]["selected_support_carrier"] is None
    assert report["decision"]["selected_support_shoulder_geometry"] is None
    assert report["decision"]["selected_post_hole_layout"] is None
    assert report["decision"]["manufacturing_geometry_defined"] is False
    assert report["decision"]["anti_rotation_hardware_selected"] is False
    assert report["decision"]["bushing_retention_defined"] is False
    assert report["status"] == "GEOMETRY_ONLY_ANTI_ROTATION_CONCEPT_SCREEN_NOT_SELECTED"
    assert any("ROB-02 and MOB-01 remain BLOCKED" in item for item in report["limitations"])
