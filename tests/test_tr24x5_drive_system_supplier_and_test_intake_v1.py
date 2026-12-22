# SPDX-License-Identifier: Apache-2.0
"""Tests for the fail-closed TR24x5 motor-drive supplier/test intake."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_system_supplier_and_test_intake_v1.json"
VENDOR_CSV = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_vendor_data_request_v1.csv"
MEASUREMENT_CSV = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v1.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_drive_system_supplier_and_test_intake_v1.py"
OUT = ROOT / "simulation/results/tr24x5_drive_system_supplier_and_test_intake_v1/tr24x5_drive_system_supplier_and_test_intake_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-drive-system-supplier-and-test-intake-v1.md"

def load_module():
    spec = importlib.util.spec_from_file_location("drive_system_intake_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module

def test_blank_intake_is_incomplete_and_does_not_select_hardware():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "UNSPECIFIED_NO_VENDOR_DATA_OR_PHYSICAL_DRIVE_TESTS"
    assert data["motor"]["exact_model_and_variant"] is None
    assert data["gearbox"]["nominal_ratio"] is None
    assert all(value is False for value in data["decision_gates"].values())

def test_motor_and_drive_require_continuous_peak_and_thermal_data():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["motor"]["rated_continuous_torque_Nm"] is None
    assert data["motor"]["peak_torque_duration_s"] is None
    assert data["motor"]["torque_speed_curve_reference"] is None
    assert data["drive_controller"]["peak_output_current_A_and_duration"] is None
    assert data["motor"]["thermal_class_and_temperature_limits"] is None

def test_gearbox_distribution_and_holding_are_separate_intake_sections():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    for section in ("gearbox", "distribution_transmission", "brake_and_load_holding"):
        assert section in data
    assert data["brake_and_load_holding"]["behavior_on_power_loss"] is None

def test_reference_standards_are_candidates_not_selected_design_basis():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    refs = {item["reference"]: item for item in data["reference_document_screen"]}
    assert "IEC 60034-1:2026" in refs
    assert "IEC 61800-1:2021" in refs
    assert "IEC 61800-2:2021" in refs
    assert all(item["applicability_decision"] == "NOT_ASSESSED" for item in refs.values())
    assert data["system_boundary"]["application_classification"] is None

def test_audit_reports_missing_data_and_empty_measurement_template():
    result = load_module().build()
    assert result["intake_completeness"] == "INCOMPLETE"
    assert result["completed_required_field_count"] == 0
    assert result["missing_required_fields"]
    assert result["vendor_request_line_count"] >= 35
    assert result["measurement_template_row_count"] == 0
    assert result["measurement_template_has_data"] is False

def test_reference_scope_is_explicitly_pending():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["reference_scope_status"] == "NOT_ASSESSED"
    assert result["reference_document_scope_pending_count"] == 4
    assert result["missing_reference_metadata"] == []
    assert result["unexpected_reference_decisions"] == []

def test_no_selection_dimensioning_or_release_gate_opens():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    for key in (
        "motor_selection_authorized", "drive_selection_authorized", "gearbox_selection_authorized",
        "duty_cycle_approval", "physical_test_completion_claimed", "load_combinations_authorized",
        "dimensioning_authorized", "local_fea_authorized", "fabrication_release", "loading_release",
    ):
        assert result[key] is False

def test_csv_templates_have_required_fields_and_no_measurements():
    vendor_lines = VENDOR_CSV.read_text(encoding="utf-8").splitlines()
    measure_lines = MEASUREMENT_CSV.read_text(encoding="utf-8").splitlines()
    assert len(vendor_lines) >= 35
    assert len(measure_lines) == 1
    for column in ("motor_speed_rpm", "dc_bus_voltage_V", "dc_bus_current_A", "motor_case_temperature_C", "brake_state", "raw_data_file"):
        assert column in measure_lines[0]

def test_document_explains_motor_curve_and_standard_scope_limits():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("couple continu", "couple de pointe", "iec 60034-1:2026", "exclut", "cycle temporel", "aucune sélection"):
        assert phrase in text

def test_builder_reproduces_audit():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["reference_document_count"] == 4
    assert result["measurement_template_row_count"] == 0
