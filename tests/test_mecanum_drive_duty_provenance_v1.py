"""Regression tests for separating Mecanum duty simulation from lift motor sizing."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_drive_duty_provenance_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_drive_duty_provenance_v1_validation.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_duty_dataset_is_complete_six_by_eight_by_three_by_eight_grid() -> None:
    report = _load(REPORT)
    duty = report["mecanum_duty_dataset"]
    assert duty["record_count"] == 1152
    assert duty["case_count"] == 6
    assert duty["reduction_ratios"] == [6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0]
    assert duty["gearbox_efficiencies"] == [0.75, 0.85, 0.92]
    assert duty["wheel_count"] == 8
    assert duty["grid_complete"] is True


def test_nominal_mecanum_duty_is_short_software_simulation_not_motor_rating() -> None:
    report = _load(REPORT)
    nominal = next(row for row in report["mecanum_duty_dataset"]["case_summaries"] if row["case"] == "nominal_full_closed_loop_mission")
    assert nominal["records"] == 192
    assert nominal["sample_counts_across_all_parameter_variants"] == [126]
    assert nominal["duration_s_across_all_parameter_variants"] == [2.52]
    assert abs(nominal["maximum_peak_motor_torque_nm"] - 0.8566589748027365) < 1e-12
    assert nominal["torque_limiting_ratio"] == 6.0
    assert nominal["torque_limiting_efficiency"] == 0.75


def test_motor_speed_and_power_change_differently_with_ratio() -> None:
    report = _load(REPORT)
    rows = report["mecanum_duty_dataset"]["nominal_mission_ratio_efficiency_sweep"]
    six = next(r for r in rows if r["ratio"] == 6.0 and r["efficiency"] == 0.75)
    thirty = next(r for r in rows if r["ratio"] == 30.0 and r["efficiency"] == 0.75)
    assert abs(six["max_peak_motor_speed_rpm"] - 243.00016467935853) < 1e-9
    assert abs(thirty["max_peak_motor_speed_rpm"] - 1215.000823397925) < 1e-6
    assert six["max_peak_motor_torque_nm"] > thirty["max_peak_motor_torque_nm"]
    assert abs(six["max_peak_motor_mechanical_power_w"] - thirty["max_peak_motor_mechanical_power_w"]) < 1e-9


def test_runtime_success_does_not_claim_physical_motor_validation() -> None:
    runtime = _load(REPORT)["closed_loop_runtime"]
    assert "fake_hal" in runtime["model"]
    assert runtime["scenario_count"] == runtime["passed_scenarios"] == 6
    assert runtime["all_passed"] is True
    assert all(not row["drive_motor_limits_configured"] for row in runtime["scenario_results"])
    assert all(not row["wheel_output_torque_limit_configured"] for row in runtime["scenario_results"])
    assert all(not row["physical_hardware_validation"] for row in runtime["scenario_results"])


def test_mecanum_load_and_contact_assumptions_remain_explicit() -> None:
    runtime = _load(REPORT)["closed_loop_runtime"]
    assert runtime["mass_kg_assumption"] == 1268.5
    assert runtime["front_static_share_assumption"] == 0.6
    assert runtime["cg_height_m_assumption"] == 0.55
    assert runtime["wheel_radius_m_assumption"] == 0.0442
    assert runtime["effective_mu_longitudinal"] == 0.55
    assert runtime["effective_mu_lateral"] == 0.35
    assert runtime["yaw_moment_demand_nm"] == 0.0
    assert "2.8 mm" in runtime["wheel_output_torque_description"]


def test_tr24x5_500w_2to1_lift_motor_target_is_not_promoted_to_mecanum() -> None:
    report = _load(REPORT)
    lift = report["non_transferable_lift_motor_sizing"]
    assert "TR24" in lift["document_title"]
    assert "tr24x5" in lift["source_model"].lower()
    assert "500 W" in lift["candidate_motor_class"]
    assert lift["candidate_reduction_ratio"] == "2:1"
    assert "not a selected" in lift["provisional_status"]


def test_complete_tracked_path_inventory_finds_no_supplier_cad_or_datasheet() -> None:
    tree = _load(REPORT)["complete_tracked_path_inventory"]
    assert tree["tracked_blob_count"] > 3000
    assert tree["neutral_or_native_supplier_cad_count"] == 0
    assert tree["technical_pdf_count"] == 1
    assert tree["technical_pdf_paths"] == ["assets/references/underbody_photos/nhtsa_2021_elantra_sel_fuel_system_test_report.pdf"]
    assert tree["supplier_spreadsheet_count"] == 0
    assert tree["blender_scene_count"] == 150
    assert tree["derived_mesh_export_count"] == 34


def test_drive_sizing_gates_remain_missing_and_project_stays_blocked() -> None:
    gates = _load(REPORT)["release_gates"]
    assert gates["DRV-001"] == "MISSING"
    assert gates["DRV-002"] == "MISSING"
    assert gates["DRV-003"] == "MISSING"
    assert gates["ROB-02"] == "BLOCKED"
    assert gates["MOB-01"] == "BLOCKED"
    assert gates["motor_or_gearbox_selected_for_mecanum"] is False


def test_independent_validation_passes_every_check() -> None:
    validation = _load(VALIDATION)
    assert validation["status"] == "MECANUM_DRIVE_DUTY_PROVENANCE_VALIDATION_PASSED"
    assert validation["summary"]["checks"] == validation["summary"]["passed"] == 53
    assert validation["summary"]["failed"] == 0


def test_mechanical_input_register_keeps_drive_evidence_missing() -> None:
    import csv
    with (ROOT / "docs/mechanical/registers/mechanical-input-evidence-register-v1.csv").open(newline="", encoding="utf-8") as stream:
        rows = {row["id"]: row for row in csv.DictReader(stream)}
    for key in ("DRV-001", "DRV-002", "DRV-003"):
        assert rows[key]["status"] == "MISSING"
        assert "compact-v2-mecanum-drive-duty-provenance-v1.md" in rows[key]["notes"]


def test_project_register_keeps_rob02_and_mob01_blocked() -> None:
    import csv
    with (ROOT / "docs/project/project-task-register-v1.csv").open(newline="", encoding="utf-8") as stream:
        rows = {row["id"]: row for row in csv.DictReader(stream)}
    for key in ("ROB-02", "MOB-01"):
        assert rows[key]["statut"] == "BLOCKED"
        assert "compact-v2-mecanum-drive-duty-provenance-v1.md" in rows[key]["preuves_et_limites"]
