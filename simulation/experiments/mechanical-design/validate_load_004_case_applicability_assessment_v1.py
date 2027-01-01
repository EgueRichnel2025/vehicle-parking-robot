#!/usr/bin/env python3
"""Validate LOAD-004 case applicability capture without approving design loads."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "cad/reports/robot/load_004_case_applicability_assessment_template_v1.json"
REPORT = ROOT / "cad/reports/robot/load_004_case_applicability_assessment_validation_v1.json"
SCHEMA_ID = "load_004_case_applicability_assessment_v1"
EXPECTED = {
    "LC-001": "static_vertical",
    "LC-002": "longitudinal_acceleration_braking",
    "LC-003": "lateral_cornering",
    "LC-004": "asymmetric_wheel_loading",
    "LC-005": "emergency_stop",
    "LC-006": "uneven_floor_single_wheel_elevation",
    "LC-007": "fault_transport_and_other_governing_states",
}
BASIS_FIELDS = (
    "vehicle_build_ref",
    "robot_configuration_ref",
    "mission_profile_ref",
    "payload_definition_ref",
    "operating_envelope_ref",
)
REVIEW_FIELDS = (
    "reviewer_name",
    "reviewer_qualification",
    "organization",
    "review_date",
    "review_record_ref",
)


def nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def valid_iso_date(value: object) -> bool:
    if not nonempty(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def validate(data: object) -> dict:
    if not isinstance(data, dict) or data.get("schema_id") != SCHEMA_ID:
        return {
            "status": "INVALID",
            "issues": ["schema_id mismatch"],
            "load_004_evidence_status": "MISSING",
            "applicability_review_complete": False,
            "load_case_approval": False,
            "design_authorized": False,
        }

    issues: list[str] = []
    cases = data.get("cases")
    if not isinstance(cases, list):
        cases = []
        issues.append("cases: array required")

    by_id: dict[str, dict] = {}
    duplicates: set[str] = set()
    unexpected: set[str] = set()
    for case in cases:
        if not isinstance(case, dict):
            issues.append("cases: each entry must be an object")
            continue
        case_id = case.get("case_id")
        if case_id in by_id:
            duplicates.add(str(case_id))
        elif isinstance(case_id, str):
            by_id[case_id] = case
        if case_id not in EXPECTED:
            unexpected.add(str(case_id))

    if duplicates:
        issues.append(f"cases: duplicate IDs {sorted(duplicates)}")
    if unexpected:
        issues.append(f"cases: unexpected IDs {sorted(unexpected)}")

    assessed_count = 0
    accepted_count = 0
    applicable_count = 0
    not_applicable_count = 0
    undetermined_count = 0
    any_final_decision = False

    for case_id, expected_category in EXPECTED.items():
        case = by_id.get(case_id)
        if case is None:
            issues.append(f"{case_id}: required case missing")
            continue
        if case.get("category") != expected_category:
            issues.append(f"{case_id}: category mismatch")

        decision = case.get("applicability")
        if decision not in ("applicable", "not_applicable", "undetermined"):
            issues.append(f"{case_id}.applicability: invalid decision")
            continue
        if decision == "undetermined":
            undetermined_count += 1
        else:
            any_final_decision = True
            assessed_count += 1
            if decision == "applicable":
                applicable_count += 1
            else:
                not_applicable_count += 1
            if not nonempty(case.get("rationale")):
                issues.append(f"{case_id}.rationale: required for a final decision")
            refs = case.get("evidence_refs")
            if not isinstance(refs, list) or not refs or not all(nonempty(ref) for ref in refs):
                issues.append(f"{case_id}.evidence_refs: traceable evidence required")

        review = case.get("review")
        if not isinstance(review, dict):
            review = {}
            issues.append(f"{case_id}.review: object required")
        review_state = review.get("state", "pending")
        if review_state not in ("pending", "accepted", "rejected"):
            issues.append(f"{case_id}.review.state: invalid review state")
            continue
        if decision == "undetermined" and review_state != "pending":
            issues.append(
                f"{case_id}: undetermined case cannot carry a final review disposition"
            )
        if decision != "undetermined" and review_state != "accepted":
            issues.append(
                f"{case_id}: final applicability decision requires accepted authority review"
            )
        if review_state in ("accepted", "rejected"):
            for field in REVIEW_FIELDS:
                value = review.get(field)
                valid = valid_iso_date(value) if field == "review_date" else nonempty(value)
                if not valid:
                    issues.append(f"{case_id}.review.{field}: valid reviewer record required")
        if review_state == "accepted" and decision != "undetermined":
            accepted_count += 1

    if len(by_id) != len(EXPECTED) or duplicates or unexpected:
        issues.append("cases: exactly seven unique expected case IDs are required")

    basis = data.get("configuration_basis")
    if not isinstance(basis, dict):
        basis = {}
        issues.append("configuration_basis: object required")
    if any_final_decision:
        for field in BASIS_FIELDS:
            if not nonempty(basis.get(field)):
                issues.append(
                    f"configuration_basis.{field}: required before applicability decisions"
                )

    complete = (
        assessed_count == len(EXPECTED)
        and accepted_count == len(EXPECTED)
        and not issues
    )
    empty_template = (
        data.get("record_status") == "NOT_ASSESSED"
        and len(cases) == len(EXPECTED)
        and len(by_id) == len(EXPECTED)
        and all(isinstance(case, dict) for case in cases)
        and not duplicates
        and not unexpected
        and all(
            by_id[case_id].get("category") == category
            and by_id[case_id].get("applicability") == "undetermined"
            and isinstance(by_id[case_id].get("review"), dict)
            and by_id[case_id]["review"].get("state") == "pending"
            for case_id, category in EXPECTED.items()
        )
    )
    status = (
        "APPLICABILITY_REVIEWED_NOT_LOAD_APPROVED"
        if complete
        else "TEMPLATE_EMPTY"
        if empty_template
        else "INCOMPLETE"
    )

    return {
        "status": status,
        "issues": [] if empty_template else issues,
        "required_case_count": len(EXPECTED),
        "assessed_case_count": assessed_count,
        "authority_accepted_case_count": accepted_count,
        "applicable_case_count": applicable_count,
        "not_applicable_case_count": not_applicable_count,
        "undetermined_case_count": undetermined_count,
        "applicability_review_complete": complete,
        "load_004_evidence_status": "MISSING",
        "load_case_approval": False,
        "component_sizing_authorized": False,
        "structural_fea_authorized": False,
        "fabrication_authorized": False,
        "physical_operation_authorized": False,
        "design_authorized": False,
        "warning": (
            "Applicability review is not a load definition or approval. LOAD-004 remains MISSING "
            "until sourced load magnitudes, combinations, factors, and governing cases "
            "are separately documented and accepted by the responsible engineering authority."
            "documented and accepted by the responsible engineering authority."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=TEMPLATE)
    parser.add_argument("--output", type=Path, default=REPORT)
    args = parser.parse_args()
    result = validate(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if result["status"] not in ("TEMPLATE_EMPTY", "APPLICABILITY_REVIEWED_NOT_LOAD_APPROVED"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
