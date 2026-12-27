"""Regression tests for the provisional M3 captive-nut tolerance envelope."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_threaded_captive_nut_tolerance_envelope_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_tolerance_screen_uses_geometry_validated_v3_and_v4_reports():
    data = report()
    assert data["status"] == "PROVISIONAL_THREAD_AND_CAPTURE_TOLERANCE_ENVELOPE_SCREEN_GEOMETRY_ONLY"
    candidates = {row["candidate"] for row in data["hex_fit_comparison"]}
    assert candidates == {"V3_AF5P5", "V4_AF5P4"}


def test_v4_af_fit_remains_positive_under_provisional_plus_minus_0p02_mm_variations():
    rows = {row["candidate"]: row for row in report()["hex_fit_comparison"]}
    v4 = rows["V4_AF5P4"]
    assert v4["guaranteed_noninterfering_across_flats_fit"] is True
    assert v4["worst_case_total_af_clearance_range_mm"] == [0.06, 0.14]
    assert v4["worst_case_clearance_per_flat_range_mm"] == [0.03, 0.07]
    assert v4["rigid_hex_total_backlash_range_deg"] == [2.277839, 5.492757]


def test_v4_reduces_nominal_hex_backlash_by_about_52_percent_vs_v3():
    comparison = report()["comparison"]
    assert abs(comparison["v4_nominal_total_hex_backlash_reduction_percent_vs_v3"] - 51.634) < 1e-3


def test_axial_stack_keeps_positive_clearance_and_engagement_group_n():
    axial = report()["axial_and_thread_stack"]
    assert axial["worst_case_axial_free_clearance_range_mm"] == [0.06, 0.14]
    assert axial["guaranteed_positive_axial_clearance"] is True
    assert axial["engagement_range_mm"] == [2.38, 2.42]
    assert axial["pitch_range"] == [4.76, 4.84]
    assert axial["all_engagement_cases_in_normal_group_N"] is True


def test_tolerance_values_are_not_claimed_as_manufacturing_capability():
    data = report()
    inputs = data["inputs"]
    assert inputs["tolerances_are_design_targets_not_selected_manufacturing_limits"] is True
    assert inputs["proposed_process_capability_confirmed"] is False
    auth = data["authorizations"]
    assert auth["thread_gauge_acceptance_validated"] is False
    assert auth["thread_strength_validated"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
