# SPDX-License-Identifier: Apache-2.0
"""Tests for the TR24x5 synchronized acquisition protocol package."""
from __future__ import annotations

import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_synchronized_acquisition_protocol_v1.json"
CHANNELS = ROOT / "simulation/inputs/mechanical-design/tr24x5_acquisition_channel_map_v1.csv"
CHECKLIST = ROOT / "simulation/inputs/mechanical-design/tr24x5_pretest_readiness_checklist_v1.csv"
MATRIX = ROOT / "simulation/inputs/mechanical-design/tr24x5_acquisition_test_matrix_v1.csv"
DRIVE_V1 = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v1.csv"
DRIVE_V2 = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v2.csv"
STATIC_TEMPLATE = ROOT / "simulation/results/tr24x5_dual_screw_loadshare_measurements_template_v1.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_synchronized_acquisition_protocol_v1.py"
OUT = ROOT / "simulation/results/tr24x5_synchronized_acquisition_protocol_v1/tr24x5_synchronized_acquisition_protocol_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-synchronized-acquisition-protocol-v1.md"


def load_module():
    spec = importlib.util.spec_from_file_location("tr24x5_acquisition_protocol_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def csv_rows(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def test_protocol_has_no_physical_test_authorization_or_measurement_claim():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "PREPARED_NO_PHYSICAL_TEST_AUTHORIZED"
    assert data["measurement_status"]["physical_test_performed"] is False
    assert data["measurement_status"]["test_authorized"] is False
    assert data["measurement_status"]["measurement_rows_available"] == 0
    assert all(value is False for value in data["decision_gates"].values())


def test_static_and_cycle_acquisition_modes_are_distinguished():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    static = data["acquisition_modes"]["static_load_share"]
    cycle = data["acquisition_modes"]["complete_drive_cycle"]
    assert static["minimum_simultaneous_analog_channels"] == 6
    assert cycle["minimum_synchronous_high_speed_analog_channels"] == 9
    assert set(static["required_channels"]) >= {"LC-L", "LC-R", "LC-ACT", "TC-L", "TC-R", "POS-Z"}
    assert set(cycle["required_channels"]) >= {"VBUS", "IBUS", "POS-E", "POS-Z"}


def test_old_5Nm_candidate_is_not_misrepresented_as_valid_for_full_cycle():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    screen = data["sensor_range_reconciliation"]
    assert screen["previous_static_screen_screw_transducer_candidate_Nm"] == [-5.0, 5.0]
    assert screen["unresolved_dynamic_branch_bound_Nm"] == 10.9816
    assert screen["provisional_full_cycle_transducer_discussion_range_Nm"] == [-20.0, 20.0]
    assert screen["range_decision_status"].startswith("NO_SENSOR_SELECTED")
    assert "UNKNOWN" in screen["required_action"].upper() or "approved" in screen["required_action"]


def test_branch_torque_is_not_assumed_to_be_half_of_pair_torque():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    for case in data["model_envelopes_not_test_limits"]["separate_drive_sizing_models"]:
        assert case["branch_torque_split"] == "UNKNOWN_NOT_ASSUMED_EQUAL"
        assert case["service_factor_already_included"] is True


def test_channel_map_covers_load_torque_speed_electrical_and_safety_states():
    rows = csv_rows(CHANNELS)
    ids = {row["channel_id"] for row in rows}
    expected = {
        "LC-L", "LC-R", "LC-ACT", "TC-L", "TC-R",
        "VBUS", "IBUS", "ENC-M", "ENC-L", "ENC-R",
        "POS-E", "POS-Z", "TEMP-MOTOR-CASE",
        "TEMP-DRIVE", "TEMP-GEARBOX", "TEMP-L-BEARING",
        "TEMP-R-BEARING", "BRAKE-COMMAND", "LOCK-FEEDBACK",
        "E-STOP", "CYCLE-MARKER",
    }
    assert len(rows) >= 30
    assert expected.issubset(ids)
    assert len(ids) == len(rows)


def test_temperature_and_digital_events_use_separate_acquisition_groups():
    rows = {row["channel_id"]: row for row in csv_rows(CHANNELS)}
    assert rows["TEMP-MOTOR-CASE"]["synchronous_group"] == "TEMPERATURE"
    assert rows["TEMP-MOTOR-CASE"]["acquisition_rate"] == "≥10 Hz timestamped"
    assert rows["E-STOP"]["synchronous_group"] == "DIGITAL_EVENT"
    assert rows["E-STOP"]["acquisition_rate"] == "hardware edge timestamp"


def test_pretest_checklist_has_25_unverified_blocking_items():
    rows = csv_rows(CHECKLIST)
    assert len(rows) == 25
    assert all(row["status"] == "NOT_VERIFIED" for row in rows)
    assert all(row["blocking"] == "TRUE" for row in rows)
    assert {row["check_id"] for row in rows} == {f"C{i:02d}" for i in range(1, 26)}


def test_test_matrix_contains_seven_unperformed_unauthorized_stages():
    rows = csv_rows(MATRIX)
    assert len(rows) == 7
    assert [row["stage_id"] for row in rows] == [f"M{i}" for i in range(7)]
    assert all(row["execution_status"] == "NOT_PERFORMED" for row in rows)
    assert all(row["authorization_status"] == "NOT_AUTHORIZED" for row in rows)


def test_cycle_template_v2_adds_monotonic_hardware_time_fields():
    rows = csv_rows(DRIVE_V2)
    assert rows == []
    with DRIVE_V2.open(encoding="utf-8", newline="") as handle:
        fields = next(csv.reader(handle))
    for field in ("sample_counter", "time_monotonic_s", "daq_clock_id", "timestamp_iso", "quality_flag"):
        assert field in fields
    assert "sample_counter" not in DRIVE_V1.read_text(encoding="utf-8").splitlines()[0]


def test_existing_measurement_templates_remain_empty_and_unmodified():
    assert csv_rows(DRIVE_V1) == []
    assert csv_rows(DRIVE_V2) == []
    assert csv_rows(STATIC_TEMPLATE) == []
    assert "test_id,timestamp_iso" in DRIVE_V1.read_text(encoding="utf-8").splitlines()[0]
    assert "test_id,date,rig_configuration_id" in STATIC_TEMPLATE.read_text(encoding="utf-8").splitlines()[0]


def test_data_acquisition_clock_and_rates_are_explicit():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    cycle = data["acquisition_modes"]["complete_drive_cycle"]
    assert cycle["high_speed_analog_sample_rate_Hz"] == 1000
    assert cycle["temperature_sample_rate_Hz_minimum"] == 10
    assert cycle["encoder_hardware_capture_Hz_minimum"] == 100000
    assert cycle["maximum_analog_channel_aperture_skew_us_target"] == 100
    assert cycle["digital_event_timestamp_error_ms_target"] == 1
    assert "hardware" in data["time_base_and_raw_data"]["master_clock"].lower()


def test_metrology_procedure_requires_installed_chain_calibration_and_uncertainty():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    metrology = data["metrology_and_calibration"]
    assert "installed" in metrology["force"]
    assert "both torque directions" in metrology["torque"]
    assert "uncertainty budget" in metrology["uncertainty"]
    assert "certificate" in metrology["calibration_traceability"]


def test_audit_reproduces_prepared_no_test_authorized_status():
    result = load_module().build()
    assert result["audit_pass"] is True
    assert result["status"] == "ACQUISITION_PROTOCOL_PREPARED_NO_TEST_AUTHORIZED"
    assert result["channel_count"] >= 30
    assert result["pretest_blocking_items"] == 25
    assert result["test_matrix_rows"] == 7
    assert result["legacy_drive_template_rows"] == 0
    assert result["v2_drive_template_rows"] == 0
    assert result["static_loadshare_template_rows"] == 0
    assert all(value is False for value in result["decision_gates"].values())


def test_document_preserves_sensor_range_warning_and_release_limitations():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in (
        "aucun essai physique autorisé",
        "±5 n·m n’est pas accepté",
        "±20 n·m",
        "10,9816",
        "25 points obligatoires",
        "aucun véhicule",
        "aucun étalonnage ni essai",
    ):
        assert phrase in text


def test_builder_reproduces_protocol_audit():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["audit_pass"] is True
