import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.json"
CSV_REPORT = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.csv"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def load_rows():
    with CSV_REPORT.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def test_audit_covers_all_144_support_ends_and_six_geometry_scenarios():
    report = load_report()
    rows = load_rows()
    assert report["inventory"] == {
        "wheel_assemblies": 8,
        "rollers": 72,
        "stationary_pins": 72,
        "support_end_sites": 144,
        "scenario_rows": 864,
    }
    site_keys = {
        (row["robot_end"], row["wheel_position"], row["roller_index"], row["support_side"])
        for row in rows
    }
    assert len(site_keys) == 144
    assert len(rows) == 144 * 3 * 2


def test_only_12_05_mm_od_has_enough_ideal_face_overlap():
    rows = load_rows()
    passing = [row for row in rows if row["geometry_only_envelope_screen_pass"] == "True"]
    assert len(passing) == 288
    assert {float(row["washer_od_scenario_mm"]) for row in passing} == {12.05}
    assert {float(row["washer_thickness_scenario_mm"]) for row in passing} == {0.10, 0.125}
    assert min(float(row["washer_supported_area_fraction"]) for row in passing) >= 0.98
    assert min(float(row["bushing_end_face_coverage_fraction"]) for row in passing) >= 0.98


def test_axis_centerline_and_gap_reconstruction_match_proxy_evidence():
    report = load_report()
    geometry = report["measured_proxy_geometry"]
    assert geometry["pin_axis_minimum_abs_dot_to_roller"] > 0.999999
    assert geometry["support_face_normal_minimum_abs_dot_to_roller"] > 0.999999
    assert geometry["maximum_pin_centerline_offset_mm"] < 0.001
    assert geometry["maximum_support_centerline_offset_mm"] < 0.001
    assert geometry["maximum_gap_deviation_vs_source_mm"] < 0.001
    assert 0.249 < geometry["gap_min_mm"] <= geometry["gap_max_mm"] < 0.251


def test_two_thin_scenarios_preserve_positive_worst_case_per_end_gap():
    rows = [row for row in load_rows() if row["geometry_only_envelope_screen_pass"] == "True"]
    assert min(float(row["worst_case_residual_gap_per_end_mm"]) for row in rows) > 0.0
    assert min(float(row["nominal_residual_gap_per_end_mm"]) for row in rows) > 0.0
    assert min(float(row["pin_radial_clearance_mm"]) for row in rows) > 0.0


def test_neighboring_washer_envelopes_have_positive_conservative_sphere_margin():
    report = load_report()
    summary = report["screen_summary"]
    assert len(summary["minimum_neighbor_sphere_clearance_mm_by_wheel_root"]) == 8
    assert summary["neighbor_check_is_conservative_circumscribed_sphere_bound"] is True
    assert summary["minimum_neighbor_sphere_clearance_mm"] > 0.0


def test_audit_does_not_select_hardware_or_close_retention():
    report = load_report()
    decision = report["decision"]
    assert decision["selected_washer"] is None
    assert decision["selected_carrier"] is None
    assert decision["anti_rotation_feature_defined"] is False
    assert decision["bushing_retention_defined"] is False
    assert report["status"] == "WASHER_ENVELOPE_ONLY_ANTI_ROTATION_AND_RETENTION_OPEN"
    assert report["source_files"]["scene_unchanged"] is True
