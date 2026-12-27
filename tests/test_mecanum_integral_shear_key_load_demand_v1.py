"""Regression tests for per-key torque demand sensitivities."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_shear_key_load_demand_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_key_load_screen_is_tied_to_independently_validated_candidate():
    data = report()
    assert data["status"] == "PARAMETRIC_POSITIVE_KEY_LOAD_DEMAND_ONLY_NOT_STRENGTH"
    assert data["sources"]["key_candidate_geometry"].endswith("compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json")
    assert data["sources"]["independent_key_candidate_validation"].endswith("compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json")
    assert data["baseline"]["wheel_output_torque_limit_configured"] is False
    assert abs(data["baseline"]["nominal_mission_peak_wheel_output_torque_nm"] - 3.854965386612314) < 1e-12


def test_all_engagement_sensitivity_cases_satisfy_torque_equilibrium():
    data = report()
    torque = data["baseline"]["nominal_mission_peak_wheel_output_torque_nm"]
    radius = data["baseline"]["key_pitch_radius_mm"]
    for scenario in data["scenarios"]:
        torque_nmm = torque * scenario["torque_multiplier"] * 1000
        assert [row["keys_assumed_engaged"] for row in scenario["assumed_key_engagement_cases"]] == [1, 2, 4, 9]
        for row in scenario["assumed_key_engagement_cases"]:
            reconstructed = row["tangential_force_per_key_n"] * row["keys_assumed_engaged"] * radius
            assert abs(reconstructed - torque_nmm) < 1e-8


def test_average_pressure_shear_and_bending_proxies_follow_declared_sections():
    data = report()
    section = data["geometry_and_idealized_sections"]
    assert section["nominal_flank_bearing_area_mm2"] == 5.0
    assert section["nominal_root_shear_area_mm2"] == 15.0
    assert section["rectangular_root_section_modulus_mm3"] == 7.5
    assert section["load_resultant_offset_from_root_mm"] == 0.5
    for scenario in data["scenarios"]:
        for row in scenario["assumed_key_engagement_cases"]:
            force = row["tangential_force_per_key_n"]
            assert abs(row["average_projected_flank_pressure_mpa"] - force / 5.0) < 1e-10
            assert abs(row["average_root_direct_shear_mpa"] - force / 15.0) < 1e-10
            assert abs(row["simple_root_bending_proxy_mpa"] - force / 15.0) < 1e-10


def test_one_key_worst_case_and_nine_key_equal_share_are_only_demands():
    data = report()
    scenario = data["scenarios"][-1]
    one = scenario["assumed_key_engagement_cases"][0]
    nine = scenario["assumed_key_engagement_cases"][-1]
    assert abs(one["tangential_force_per_key_n"] - 220.2832) < 0.01
    assert abs(one["average_projected_flank_pressure_mpa"] - 44.05664) < 0.01
    assert abs(nine["tangential_force_per_key_n"] - 24.4759) < 0.01
    assert "not a capacity" in one["interpretation"]


def test_load_screen_does_not_authorize_strength_or_operation():
    auth = report()["authorizations"]
    assert auth["key_load_demand_sensitivity_completed"] is True
    assert auth["key_bearing_capacity_validated"] is False
    assert auth["key_root_strength_validated"] is False
    assert auth["fatigue_validated"] is False
    assert auth["joint_strength_validated"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
