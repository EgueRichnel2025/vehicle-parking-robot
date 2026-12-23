#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the prepared-but-unsent Neugart PLE060 configuration request."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_neugart_ple060_configuration_request_v1.json"
LINES = ROOT / "simulation/inputs/mechanical-design/tr24x5_neugart_ple060_configuration_request_lines_v1.csv"
DOC = ROOT / "docs/mechanical/tr24x5-neugart-ple060-configuration-request-v1.md"
OUT_DIR = ROOT / "simulation/results/tr24x5_neugart_ple060_configuration_request_v1"
OUT = OUT_DIR / "tr24x5_neugart_ple060_configuration_request_audit_v1.json"


def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    with LINES.open("r", encoding="utf-8", newline="") as handle:
        line_rows = list(csv.DictReader(handle))
    request_questions = data["manufacturer_questions"]
    motor = data["candidate_motor"]
    gearbox = data["candidate_gearbox_configuration"]
    gates = data["decision_gates"]
    controls = data["submission_control"]

    expected_questions = {f"Q{i:02d}" for i in range(1, 16)}
    actual_questions = {item["id"] for item in request_questions}
    csv_ids = {row["id"] for row in line_rows}
    missing_question_ids = sorted(expected_questions - actual_questions)
    duplicate_csv_ids = sorted(
        {row_id for row_id in csv_ids if sum(1 for row in line_rows if row["id"] == row_id) > 1}
    )
    missing_csv_values = [
        f"{row.get('id')}:{field}"
        for row in line_rows
        for field in ("topic", "priority", "requested_evidence", "request_to_supplier", "status")
        if not row.get(field)
    ]
    all_gates_closed = all(value is False for value in gates.values())
    no_submission_claimed = (
        controls["request_sent"] is False
        and controls["supplier_reply_received"] is False
        and controls["supplier_configuration_received"] is False
        and controls["supplier_quote_received"] is False
    )
    exact_motor_corrections = {
        "rated_current_Arms": motor["rated_current_Arms"] == 19.2,
        "maximum_mechanical_speed_rpm": motor["maximum_mechanical_speed_rpm"] == 3900,
        "continuous_stall_current_Arms": motor["continuous_stall_current_Arms"] == 21.7,
        "brake_document_conflict_preserved": "document_conflict" in motor["brake"],
    }
    candidate_configuration_complete = (
        gearbox["model_candidate"] == "PLE060"
        and gearbox["number_of_stages"] == 1
        and gearbox["nominal_ratio_motor_to_gearbox_output"] == 4.0
        and gearbox["input_clamping_system_diameter_mm"] == 19.0
        and gearbox["input_clamping_system_code"] == "E"
    )
    duty_status = data["application_pre_screen_inputs"]["duty_cycle_status"]
    duty_cycle_missing = (
        "NO_APPROVED_CYCLE" in duty_status
        or "NOT_APPROVED" in duty_status
    )
    kinematic_cycle_only = (
        data["application_pre_screen_inputs"].get("kinematic_reference_profile", {}).get("status")
        == "ANALYTICAL_KINEMATICS_ONLY_NOT_NCP_LOAD_TRACE"
    )
    doc_exists = DOC.exists()
    result = {
        "schema": "tr24x5_neugart_ple060_configuration_request_audit_v1",
        "status": "PREPARED_NOT_SENT_APPLICATION_DATA_INCOMPLETE",
        "question_count": len(request_questions),
        "expected_question_count": 15,
        "missing_question_ids": missing_question_ids,
        "request_line_count": len(line_rows),
        "duplicate_csv_ids": duplicate_csv_ids,
        "missing_csv_values": missing_csv_values,
        "all_csv_lines_prepared_not_sent": all(
            row["status"] == "OPEN_PREPARED_NOT_SENT" for row in line_rows
        ),
        "exact_motor_corrections": exact_motor_corrections,
        "candidate_configuration_complete": candidate_configuration_complete,
        "application_duty_cycle_missing": duty_cycle_missing,
        "kinematic_reference_cycle_exists_but_is_not_ncp_load_trace": kinematic_cycle_only,
        "request_document_exists": doc_exists,
        "all_decision_gates_closed": all_gates_closed,
        "submission_controls_confirm_no_send": no_submission_claimed,
        "submission_control": controls,
        "decision_gates": gates,
        "blockers": [
            "A kinematic-only reference trace exists, but there is no approved torque/speed/time load trace or cycle repetition requirement.",
            "No verified motor-specific Neugart adapter geometry or Tec Data Finder product code.",
            "Motor shaft axial length and usable engagement dimensions require interpretation from exact drawing and STEP.",
            "Motor key/clamp compatibility and clamping installation torque require manufacturer confirmation.",
            "SM0803 brake rating differs between MBDV manual revisions and requires written confirmation.",
            "MBDV 20 Arms continuous candidate is below the motor's stated 21.7 Arms continuous-stall current.",
            "No downstream two-screw distribution topology, branch load data or measured losses.",
            "No supplier response, quotation or shipping confirmation."
        ],
        "outputs": {
            "source": str(SOURCE.relative_to(ROOT)),
            "request_lines": str(LINES.relative_to(ROOT)),
            "request_document": str(DOC.relative_to(ROOT)),
            "audit": str(OUT.relative_to(ROOT))
        }
    }
    result["audit_pass"] = (
        not missing_question_ids
        and not duplicate_csv_ids
        and not missing_csv_values
        and result["all_csv_lines_prepared_not_sent"]
        and all(exact_motor_corrections.values())
        and candidate_configuration_complete
        and duty_cycle_missing
        and kinematic_cycle_only
        and doc_exists
        and all_gates_closed
        and no_submission_claimed
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['status']}: {result['question_count']} questions, "
        f"{result['request_line_count']} request lines, audit_pass={result['audit_pass']}"
    )
    return result


if __name__ == "__main__":
    build()
