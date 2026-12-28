"""Regression tests for Mecanum shear-key material-allowable requirements."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_material_allowable_requirements_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_material_screen_traces_to_independently_validated_key_candidate():
    data = report()
    assert data["status"] == "MATERIAL_ALLOWABLE_REQUIREMENT_SENSITIVITY_ONLY_NO_MATERIAL_SELECTION"
    assert data["sources"]["key_geometry"].endswith("compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json")
    assert data["sources"]["independent_geometry_validation"].endswith("compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json")
    assert data["load_basis"]["torque_limit_configured"] is False
    assert abs(data["load_basis"]["nominal_mission_peak_wheel_output_torque_nm"] - 3.854965386612314) < 1e-12


def test_scene_material_inventory_does_not_claim_a_real_alloy():
    data = report()["material_inventory"]
    assert data["monoblock_physical_component"] is False
    assert data["side_plate_physical_component"] is False
    assert data["material_specification_attached"] is False
    assert data["alloy_or_grade_identified"] is False
    assert data["temper_or_heat_treatment_identified"] is False
    assert data["certified_mechanical_properties_present"] is False
    assert "concept proxy" in data["monoblock_material_slot_label"]
    assert "alloy proxy" in data["side_plate_material_slot_label"]


def test_allowable_thresholds_follow_demand_and_comparison_factor():
    data = report()
    factors = data["comparison_factors"]["values"]
    assert factors == [1.5, 2.0, 3.0]
    assert len(data["cases"]) == 3
    for torque_case in data["cases"]:
        assert len(torque_case["engagement_cases"]) == 4
        for engagement in torque_case["engagement_cases"]:
            force = engagement["tangential_force_per_key_n"]
            assert abs(engagement["average_flank_pressure_mpa"] - force / 5.0) < 1e-10
            assert abs(engagement["average_root_direct_shear_mpa"] - force / 15.0) < 1e-10
            assert abs(engagement["simple_root_bending_proxy_mpa"] - force / 15.0) < 1e-10
            vm = (engagement["simple_root_bending_proxy_mpa"]**2 + 3 * engagement["average_root_direct_shear_mpa"]**2) ** 0.5
            assert abs(engagement["idealized_root_von_mises_mpa"] - vm) < 1e-10
            for req, factor in zip(engagement["allowable_requirement_sensitivity"], factors):
                assert req["comparison_factor"] == factor
                assert abs(req["minimum_yield_strength_for_idealized_root_von_mises_mpa"] - factor * vm) < 1e-9
                assert abs(req["minimum_mean_flank_bearing_allowable_mpa"] - factor * engagement["average_flank_pressure_mpa"]) < 1e-9
                assert abs(req["minimum_root_shear_allowable_mpa"] - factor * engagement["average_root_direct_shear_mpa"]) < 1e-9


def test_worst_case_threshold_is_the_two_times_torque_single_key_case():
    data = report()
    maxima = data["maximum_requirements_across_all_screening_cases"]
    for factor, expected_root, expected_bearing, expected_shear in (
        ("1.5", 44.05664, 66.08496, 22.02832),
        ("2.0", 58.74218, 88.11328, 29.37109),
        ("3.0", 88.11328, 132.16992, 44.05664),
    ):
        row = maxima[factor]
        assert abs(row["max_idealized_root_yield_strength_requirement_mpa"] - expected_root) < 0.03
        assert abs(row["max_mean_flank_bearing_allowable_requirement_mpa"] - expected_bearing) < 0.03
        assert abs(row["max_root_shear_allowable_requirement_mpa"] - expected_shear) < 0.03


def test_screen_does_not_select_material_or_authorize_strength():
    auth = report()["authorizations"]
    assert auth["material_inventory_status_verified"] is True
    assert auth["nominal_stress_demand_recalculated"] is True
    assert auth["allowable_requirement_sensitivity_completed"] is True
    assert auth["material_selected"] is False
    assert auth["material_capacity_validated"] is False
    assert auth["fatigue_validated"] is False
    assert auth["joint_strength_validated"] is False
    assert auth["structural_release"] is False
    assert auth["manufacturing_release"] is False
    assert auth["loaded_operation_authorized"] is False
