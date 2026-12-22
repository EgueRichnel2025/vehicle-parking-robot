import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.json"
CSV = ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.csv"
AUDIT = ROOT / "docs/mechanical/lift-drive-reconciliation-audit-v1.md"


def test_drive_sizing_uses_720kg_load_and_is_not_a_motor_release():
    d = json.loads(REPORT.read_text(encoding="utf-8"))
    assert d["basis"]["design_front_wheel_mass_kg"] == 720.0
    assert d["basis"]["design_front_wheel_load_N"] == 7063.2
    assert d["basis"]["simulation_checks_passed"] is True
    assert d["status"] == "PRELIMINARY_SCREEN_ONLY_NO_COMMERCIAL_MOTOR_SELECTED"


def test_drive_sizing_math_includes_both_screws_and_screw_inertia():
    d = json.loads(REPORT.read_text(encoding="utf-8"))
    x = d["load_only_design_case"]
    expected = 2 * (x["thread_peak_torque_each_Nm"] + x["screw_inertia_torque_each_Nm"]) * x["service_factor"]
    assert math.isclose(x["design_output_torque_pair_Nm_after_service_factor"], expected, rel_tol=1e-5, abs_tol=2e-4)
    motor_torque = expected / (2 * x["transmission_efficiency_assumption"])
    assert math.isclose(x["motor_required_peak_torque_Nm_at_2_to_1"], motor_torque, rel_tol=1e-5, abs_tol=2e-4)


def test_damping_sensitivity_includes_inertia_in_every_case():
    d = json.loads(REPORT.read_text(encoding="utf-8"))
    rows = d["uncalibrated_damping_sensitivity"]["rows"]
    assert [x["assumed_screw_damping_Nm_s_rad"] for x in rows] == [0.0, 0.002, 0.005, 0.01, 0.02]
    for row in rows:
        expected_each = row["thread_peak_torque_each_Nm"] + row["screw_inertia_torque_each_Nm"] + row["viscous_peak_torque_each_Nm"]
        assert math.isclose(row["combined_peak_torque_each_Nm"], expected_each, rel_tol=1e-5, abs_tol=2e-4)
        expected_pair = 2 * expected_each * 2.0
        assert math.isclose(row["design_output_torque_pair_Nm_after_service_factor"], expected_pair, rel_tol=1e-5, abs_tol=2e-4)
    assert rows[-1]["conservative_peak_motor_power_W"] > 800


def test_legacy_architecture_and_open_issues_are_explicit():
    d = json.loads(REPORT.read_text(encoding="utf-8"))
    legacy = d["legacy_v1_analytical_architecture"]
    assert legacy["legacy_reduction_ratio"] == 20.0
    assert legacy["implied_motor_peak_speed_rpm"] > 12000
    assert any("common mechanical shaft" in item for item in d["model_discrepancies_to_close"])
    assert any("pin geometry" in item for item in d["model_discrepancies_to_close"])


def test_report_csv_and_audit_note_contain_the_reconciled_case():
    d = json.loads(REPORT.read_text(encoding="utf-8"))
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 5
    assert math.isclose(float(rows[-1]["design_output_torque_pair_Nm_after_service_factor"]), d["uncalibrated_damping_sensitivity"]["rows"][-1]["design_output_torque_pair_Nm_after_service_factor"], rel_tol=1e-9)
    note = AUDIT.read_text(encoding="utf-8")
    assert "720 kg" in note and "5,617 N·m" in note and "10,982 |" in note
    assert "Aucune validation FEA" in note
