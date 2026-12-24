import json
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = runpy.run_path(str(ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_v3_drive_load_basis_reconciliation_v1.py"))
RESULT = json.loads((ROOT / "simulation/results/tr24x5_v3_drive_load_basis_reconciliation_v1/tr24x5_v3_drive_load_basis_reconciliation_v1.json").read_text())


def by_case(case_id):
    return next(row for row in RESULT["separate_candidate_torque_cases"] if row["case_id"] == case_id)


def test_v3_torque_translation_uses_the_current_2_35_ratio_and_two_mesh_efficiency():
    drive = RESULT["current_v3_drive"]
    assert drive["overall_motor_to_screw_ratio"] == 2.35
    assert drive["lateral_reduction_ratio"] == 2.35
    assert drive["central_input_bevel_ratio"] == 1.0
    assert abs(drive["per_mesh_efficiency_assumption"] ** 2 - drive["two_mesh_path_efficiency_assumption"]) < 1e-9
    for row in RESULT["separate_candidate_torque_cases"]:
        expected_branch = row["per_screw_output_torque_Nm"] / (2.35 * drive["per_mesh_efficiency_assumption"])
        assert abs(row["cross_shaft_branch_torque_each_side_Nm"] - expected_branch) < 1e-8
        assert abs(row["cross_shaft_central_input_torque_Nm"] - 2 * expected_branch) < 1e-8
        assert abs(row["motor_input_torque_at_peak_Nm"] - 2 * expected_branch / drive["per_mesh_efficiency_assumption"]) < 1e-8


def test_720kg_mujoco_case_reconciles_thread_torque_inertia_and_service_factor():
    motor = json.loads((ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.json").read_text())
    summary = json.loads((ROOT / "simulation/results/tr24x5_front_design_load_720kg_v1/tr24x5_wedge_lift_physics_summary_v3.json").read_text())
    assert summary["simulation"]["rigid_supported_corner_mass_kg"] == 720.0
    assert abs(summary["simulation"]["corner_load_N"] - 7063.2) < 1e-6
    expected_combined_each = summary["results"]["peak_thread_friction_corrected_load_torque_each_Nm"] + motor["kinematics"]["screw_inertia_torque_each_Nm"]
    assert abs(expected_combined_each - motor["load_only_design_case"]["combined_peak_torque_each_Nm"]) < 1e-8
    assert abs(2 * expected_combined_each * motor["load_only_design_case"]["service_factor"] - by_case("mujoco_720kg_sf2")["pair_screw_output_torque_Nm"]) < 0.0002
    assert "SERVICE_FACTOR_2_ALREADY_INCLUDED" in by_case("mujoco_720kg_sf2")["classification"]


def test_analytical_worst_arm_matches_mechanism_sizing_but_has_a_different_allowance_policy():
    mechanism = json.loads((ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json").read_text())
    analytic = by_case("analytical_worst_arm")
    assert abs(analytic["pair_screw_output_torque_Nm"] - mechanism["wedge_actuator"]["two_wedge_screw_torque_Nm"]) < 1e-9
    assert abs(analytic["per_screw_output_torque_Nm"] * 2 - analytic["pair_screw_output_torque_Nm"]) < 1e-9
    assert "NO_EXTRA_MOTOR_SERVICE_FACTOR" in analytic["classification"]


def test_uncalibrated_damping_case_is_never_promoted_to_design_case():
    row = by_case("mujoco_720kg_damping002_sf2")
    assert "UNCALIBRATED_DAMPING_SENSITIVITY_NOT_A_DESIGN_CASE" == row["classification"]
    assert row["selection_status"] == "NOT_SELECTED_AS_GOVERNING_CASE"
    assert any("uncalibrated" in item.lower() for item in row["limitations"])


def test_legacy_2_to_1_motor_sizing_is_not_copied_into_v3_2_35_architecture():
    data = RESULT["legacy_motor_sizing_comparison"]
    assert data["source_reduction_ratio"] == 2.0
    assert data["current_v3_reduction_ratio"] == 2.35
    assert data["source_motor_peak_speed_rpm"] == 1280.76
    assert abs(data["current_v3_720kg_motor_peak_speed_rpm"] - 1504.893) < 1e-6
    assert abs(data["current_v3_720kg_motor_input_torque_Nm"] - 2.811864831) < 1e-8
    assert data["same_mechanical_power_with_different_speed_torque_pair"] is True
    assert data["nominal_motor_reference"]["supplier_and_torque_speed_curve_verified"] is False


def test_signed_v4_load_screen_is_the_preferred_preliminary_force_source_not_a_foot_wrench():
    v4 = RESULT["force_model_provenance"]["signed_loadshare_v4"]
    assert v4["scenario_count"] == 384
    assert v4["input_bevel_architecture"].endswith("tr24x5_bevel_ratio_architectures_v2.json")
    assert v4["loadshare_case_count"] == 24
    assert "NOT_MEASURED" in v4["loadshare_source_status"]
    assert any("six-component" in gap for gap in v4["remaining_gaps"])


def test_the_two_dynamic_models_do_not_represent_the_current_v3_common_shaft():
    models = RESULT["dynamic_architecture_consistency"]
    assert models["720kg_mujoco_source"]["mechanically_coupled_by_common_shaft"] is False
    sync = models["separate_common_shaft_service_lock_simulation"]
    assert sync["shaft_length_mm"] == 290.0
    assert sync["v3_cross_shaft_length_mm"] == 516.5
    assert "ideal kinematic coupling" in sync["interpretation"]


def test_no_governing_case_or_fea_is_authorized_by_this_reconciliation():
    gate = RESULT["decision_gate"]
    assert gate["governing_torque_case_selected"] is False
    assert gate["common_shaft_drive_model_reconciled_to_v3"] is False
    assert gate["supplier_motor_torque_speed_and_braking_verified"] is False
    assert gate["six_component_bearing_foot_wrenches_available"] is False
    assert gate["local_plate_fea_authorized"] is False


def test_audit_rebuilds_the_same_case_set_and_decision():
    rebuilt = AUDIT["build"]()
    assert rebuilt["status"] == RESULT["status"]
    assert [x["case_id"] for x in rebuilt["separate_candidate_torque_cases"]] == [x["case_id"] for x in RESULT["separate_candidate_torque_cases"]]
    assert rebuilt["decision_gate"] == RESULT["decision_gate"]
