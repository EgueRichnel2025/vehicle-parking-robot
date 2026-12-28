"""Regression tests for the Mecanum friction/key load-transfer comparison."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_joint_shear_transfer_strategy_comparison_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_comparison_is_traceable_to_existing_v4_and_torque_screens():
    data = report()
    assert data["status"] == "PARAMETRIC_LOAD_TRANSFER_ARCHITECTURE_COMPARISON_NOT_STRUCTURAL"
    assert data["sources"]["torque_demand"].endswith("compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json")
    assert data["sources"]["v4_contact_geometry"].endswith("compact_v2_mecanum_captive_nut_contact_load_path_geometry_v1.json")
    assert abs(data["baseline"]["nominal_mission_peak_wheel_output_torque_nm"] - 3.854965386612314) < 1e-12
    assert data["baseline"]["wheel_torque_limit_configured"] is False


def test_friction_and_key_sensitivities_obey_equilibrium_equations():
    data = report()
    base = data["baseline"]["nominal_mission_peak_wheel_output_torque_nm"]
    for scenario in data["scenarios"]:
        moment_nmm = base * scenario["torque_multiplier"] * 1000.0
        friction = scenario["friction_clamp_sensitivity"]
        keys = scenario["positive_key_sensitivity"]
        assert len(friction) == 16
        assert len(keys) == 12
        for row in friction:
            expected = moment_nmm / (row["assumed_friction_coefficient"] * row["assumed_effective_friction_radius_mm"])
            assert abs(row["required_total_clamp_normal_force_n"] - expected) < 1e-9
        for row in keys:
            expected = moment_nmm / (row["assumed_number_of_equally_loaded_keys"] * row["assumed_key_pitch_radius_mm"])
            assert abs(row["tangential_force_per_key_n"] - expected) < 1e-9


def test_existing_m3_clearance_is_not_misrepresented_as_positive_keying():
    data = report()["geometry_findings"]
    assert data["v4_has_positive_plate_to_monoblock_shear_key"] is False
    assert data["existing_m3_shanks_are_initial_positive_shear_keys"] is False
    assert data["m3_hole_bearing_requires_clearance_takeup"] is True
    assert abs(data["m3_nominal_radial_clearance_mm"] - 0.1) < 1e-9
    assert data["candidate_key_geometry_screened"] is False


def test_comparison_keeps_release_authorizations_false():
    data = report()
    assert data["decision"]["structural_release"] is False
    assert data["decision"]["manufacturing_release"] is False
    assert data["decision"]["loaded_operation_authorized"] is False
    assert data["decision"]["preferred_architecture_for_next_geometry_study"].startswith("integral_positive_shear_key")
