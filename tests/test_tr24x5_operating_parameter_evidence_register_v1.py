# SPDX-License-Identifier: Apache-2.0
"""Tests for TR24x5 operating-parameter provenance audit."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_operating_parameter_evidence_register_v1.json"
CSV = ROOT / "simulation/inputs/mechanical-design/tr24x5_operating_parameter_evidence_lines_v1.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_operating_parameter_evidence_register_v1.py"
OUT = ROOT / "simulation/results/tr24x5_operating_parameter_evidence_register_v1/tr24x5_operating_parameter_evidence_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-operating-parameter-evidence-register-v1.md"

def load_module():
    spec = importlib.util.spec_from_file_location("operating_parameter_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module

def test_register_keeps_historical_values_separate_from_measured_data():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    entries = data["parameter_entries"]
    assert len(entries) >= 40
    assert all(item["actual_measurement_confirmed"] is False for item in entries)
    by_name = {item["name"]: item for item in entries}
    assert by_name["peak_screw_speed"]["reported_value"] == 640.38
    assert by_name["single_front_wheel_sensitivity_mass"]["reported_value"] == 720
    assert by_name["single_front_wheel_sensitivity_mass"]["classification"] == "MODEL_DERIVED_SCENARIO"

def test_unverified_motor_and_drive_parameters_remain_unknown_or_candidates():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    by_name = {item["name"]: item for item in data["parameter_entries"]}
    for name in ("actual_motor_torque_speed_curve", "battery_bus_voltage_range", "gearbox_belt_shaft_rotational_inertia", "emergency_stop_and_braking_profile"):
        assert by_name[name]["reported_value"] is None
        assert by_name[name]["classification"] == "UNKNOWN"
    assert by_name["candidate_reduction_ratio"]["classification"] == "UNSELECTED_ARCHITECTURE_CANDIDATE"
    assert by_name["motor_reference_power"]["classification"] == "GENERIC_REFERENCE_TARGET_ONLY"

def test_physical_measurement_rows_are_explicitly_zero():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    by_name = {item["name"]: item for item in data["parameter_entries"]}
    assert by_name["synchronized_dual_screw_measurements"]["reported_value"] == 0
    assert by_name["physical_loss_measurements"]["classification"] == "NO_PHYSICAL_MEASUREMENTS"

def test_audit_resolves_all_cited_source_files():
    result = load_module().build()
    assert result["provenance_integrity"] == "PASS"
    assert result["missing_or_invalid_entry_sources"] == []
    assert result["missing_evidence_files"] == []
    assert result["duplicate_parameter_ids"] == []
    assert result["invalid_classifications"] == []

def test_no_engineering_selection_or_release_gate_opens():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["unexpectedly_open_decision_gates"] == []
    for value in result["decision_gates"].values():
        assert value is False

def test_csv_intake_matches_parameter_count():
    rows = CSV.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 43
    assert rows[0].startswith("parameter_id,name,reported_value")

def test_document_preserves_critical_motor_and_duty_caveats():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("720 kg", "640,38 tr/min", "500 w", "3,304 n·m", "aucune mesure physique", "rapport candidat"):
        assert phrase in text

def test_builder_reproduces_audit():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["parameter_count"] >= 40
    assert result["engineering_readiness"] == "NOT_READY_REAL_WORLD_DRIVE_AND_DUTY_EVIDENCE_MISSING"
