"""Regression tests for captive-nut fit and axial-stack sensitivity."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_tolerance_sensitivity_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_is_geometry_only_and_covers_all_fastening_sites():
    data = report()
    assert data["status"] == "CAPTIVE_NUT_FIT_TOLERANCE_SENSITIVITY_SCREEN_GEOMETRY_ONLY"
    assert data["site_count"] == 144
    assert data["authorizations"]["tolerance_class_selected"] is False
    assert data["authorizations"]["anti_rotation_capacity_validated"] is False


def test_nominal_hex_fit_has_about_four_degrees_one_way_free_rotation():
    geometry = report()["nominal_geometry"]
    assert geometry["pocket_across_flats_mm"] == 5.5
    assert geometry["nut_across_flats_mm"] == 5.3
    assert abs(geometry["across_flats_clearance_mm"] - 0.2) < 1e-9
    assert abs(geometry["one_sided_free_rotation_to_first_wall_contact_deg"] - 3.98844) < 1e-4
    assert abs(geometry["total_bidirectional_backlash_deg"] - 7.97689) < 1e-4


def test_plus_minus_0p05_mm_dimension_sensitivity_stays_noninterfering_but_opens_axial_stack():
    rows = {row["independent_dimension_tolerance_plus_minus_mm"]: row
            for row in report()["sensitivity_cases"]}
    case = rows[0.05]
    assert case["guaranteed_nonnegative_af_clearance"] is True
    assert abs(case["minimum_af_clearance_mm"] - 0.10) < 1e-9
    assert abs(case["maximum_af_clearance_mm"] - 0.30) < 1e-9
    assert abs(case["maximum_bidirectional_backlash_among_noninterfering_combinations_deg"] - 12.55725) < 1e-4
    assert case["axial_pocket_minus_nut_stack_range_mm"] == [-0.15, 0.15]


def test_plus_minus_0p20_mm_dimension_sensitivity_flags_possible_af_interference():
    rows = {row["independent_dimension_tolerance_plus_minus_mm"]: row
            for row in report()["sensitivity_cases"]}
    case = rows[0.20]
    assert case["guaranteed_nonnegative_af_clearance"] is False
    assert abs(case["minimum_af_clearance_mm"] - (-0.20)) < 1e-9
    assert case["one_sided_free_rotation_range_deg"] is None
    assert case["axial_pocket_minus_nut_stack_range_mm"] == [-0.60, 0.60]


def test_report_does_not_promote_sensitivity_axes_to_manufacturing_tolerances():
    data = report()
    assert data["method"]["tolerance_axes_are_sensitivity_values_not_selected_process_tolerances"] is True
    assert len(data["limitations"]) >= 5
    assert data["authorizations"]["manufacturing_fit_approved"] is False
