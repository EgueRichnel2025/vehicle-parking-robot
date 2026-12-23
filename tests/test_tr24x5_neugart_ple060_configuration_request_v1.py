# SPDX-License-Identifier: Apache-2.0
"""Tests for the prepared Neugart PLE060 motor-adaptation request."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_neugart_ple060_configuration_request_v1.json"
LINES = ROOT / "simulation/inputs/mechanical-design/tr24x5_neugart_ple060_configuration_request_lines_v1.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_neugart_ple060_configuration_request_v1.py"
OUT = ROOT / "simulation/results/tr24x5_neugart_ple060_configuration_request_v1/tr24x5_neugart_ple060_configuration_request_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-neugart-ple060-configuration-request-v1.md"


def load_module():
    spec = importlib.util.spec_from_file_location("neugart_ple060_request_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def test_request_is_explicitly_prepared_but_not_sent():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "PREPARED_NOT_SENT"
    assert data["submission_control"]["request_sent"] is False
    assert data["submission_control"]["supplier_reply_received"] is False
    assert all(value is False for value in data["decision_gates"].values())


def test_candidate_is_ple060_one_stage_four_to_one_with_19mm_code_e():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    config = data["candidate_gearbox_configuration"]
    assert config["model_candidate"] == "PLE060"
    assert config["number_of_stages"] == 1
    assert config["nominal_ratio_motor_to_gearbox_output"] == 4.0
    assert config["input_clamping_system_diameter_mm"] == 19.0
    assert config["input_clamping_system_code"] == "E"
    assert config["configuration_status"] == "CATALOGUE_CANDIDATE_ONLY_TDF_PRODUCT_CODE_NOT_GENERATED"


def test_exact_motor_drawing_values_are_corrected_and_traceable():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    motor = data["candidate_motor"]
    assert motor["rated_current_Arms"] == 19.2
    assert motor["maximum_mechanical_speed_rpm"] == 3900
    assert motor["continuous_stall_current_Arms"] == 21.7
    assert motor["mounting_geometry_known"]["motor_shaft_diameter"] == "Ø19 h6"
    assert motor["mounting_geometry_known"]["motor_centering_diameter"] == "Ø70 h7"
    assert "DO_NOT_ENTER_UNVERIFIED_INTERPRETATION" in motor["mounting_geometry_known"]["shaft_length_field_status"]


def test_motor_brake_document_revision_conflict_is_not_hidden():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    brake = data["candidate_motor"]["brake"]
    assert brake["drawing_static_friction_torque_Nm"] == 4.0
    assert "RevA lists 3.2" in brake["document_conflict"]
    assert brake["limitation"].startswith("Holding brake is not a normal dynamic")


def test_drive_current_mismatch_is_flagged():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    drive = data["candidate_drive_context_not_selected"]
    assert drive["continuous_current_Arms"] == 20
    assert drive["current_matching"]["motor_rated_current_as_percent_drive_continuous"] == 96.0
    assert drive["current_matching"]["motor_continuous_stall_current_as_percent_drive_continuous"] == 108.5
    assert drive["current_matching"]["motor_peak_current_as_percent_drive_peak"] == 94.5


def test_all_four_historical_load_cases_remain_distinct_and_unapproved():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    cases = data["application_pre_screen_inputs"]["load_cases"]
    assert len(cases) == 4
    assert len({case["id"] for case in cases}) == 4
    assert all("UNVERIFIED" in case["status"] or "UNCALIBRATED" in case["status"] or "SEPARATE" in case["status"] for case in cases)
    assert "Do not assume 50/50" in data["application_pre_screen_inputs"]["load_model_boundary"]
    assert "NOT_APPROVED" in data["application_pre_screen_inputs"]["duty_cycle_status"]
    assert data["application_pre_screen_inputs"]["kinematic_reference_profile"]["status"] == "ANALYTICAL_KINEMATICS_ONLY_NOT_NCP_LOAD_TRACE"


def test_fifteen_manufacturer_questions_and_thirty_six_request_lines_exist():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert len(data["manufacturer_questions"]) == 15
    lines = LINES.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 37
    assert all("OPEN_PREPARED_NOT_SENT" in row for row in lines[1:])


def test_required_supplier_outputs_include_ncp_cad_and_quote():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    outputs = " ".join(data["required_supplier_deliverables"]).lower()
    for value in ("ncp", "step", "product code", "quotation", "shipping"):
        assert value in outputs


def test_request_document_has_copyable_draft_and_revision_warnings():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in (
        "préparée — non envoyée", "demande de configuration technique",
        "3 900 tr/min", "21,7", "80 n·m", "ncp 5.0",
        "clavette", "cotonou, bénin", "ne constitue pas une commande",
    ):
        assert phrase in text


def test_audit_reproduces_closed_gate_status():
    result = load_module().build()
    assert result["audit_pass"] is True
    assert result["status"] == "PREPARED_NOT_SENT_APPLICATION_DATA_INCOMPLETE"
    assert result["question_count"] == 15
    assert result["request_line_count"] == 36
    assert result["application_duty_cycle_missing"] is True
    assert result["all_decision_gates_closed"] is True
    assert result["submission_controls_confirm_no_send"] is True


def test_builder_reproduces_audit():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["audit_pass"] is True
