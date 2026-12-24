#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed evidence audit for V3 base-foot access-envelope reviews."""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_envelope_input_template_v1.json"
ACCESS_REVIEW = ROOT / "simulation/results/tr24x5_v3_base_foot_access_review_v1/tr24x5_v3_base_foot_access_review_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_v3_base_foot_access_envelope_audit_v1"
OUT = OUT_DIR / "tr24x5_v3_base_foot_access_envelope_audit_v1.json"
CSV_OUT = OUT_DIR / "tr24x5_v3_base_foot_access_envelope_audit_v1.csv"

CHECK_FIELDS = {
    "verification_method": "verification method",
    "source_geometry_reference": "source geometry/drawing reference",
    "tool_or_equipment_reference": "tool or equipment reference",
    "access_or_sequence_criterion": "access or sequence acceptance criterion",
    "reviewer": "reviewer identity",
    "review_date": "review date",
}
REVIEW_STATUSES = {"NOT_ASSESSED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE"}
CLEARANCE_STATES = {"NOT_DEFINED", "NOT_REQUIRED", "REQUIRED"}
COLLISION_STATES = {"NOT_CHECKED", "CLEAR", "OBSTRUCTION_FOUND", "NOT_APPLICABLE"}


def is_filled(value) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        return any(is_filled(k) and is_filled(v) for k, v in value.items())
    if isinstance(value, (list, tuple, set)):
        return any(is_filled(item) for item in value)
    return True


def audit_check(check: dict, architecture_code: str, index: int) -> dict:
    location = f"architecture[{architecture_code}].checks[{index}]"
    issues = []
    if not isinstance(check, dict):
        return {"location": location, "criterion_id": None, "review_status": "INVALID", "missing_fields": list(CHECK_FIELDS), "issues": ["CHECK_NOT_AN_OBJECT"], "evidence_complete": False}
    status = check.get("review_status")
    if status not in REVIEW_STATUSES:
        issues.append("UNKNOWN_REVIEW_STATUS")
    missing = [field for field in CHECK_FIELDS if not is_filled(check.get(field))]
    if not isinstance(check.get("evidence_references"), list) or not check.get("evidence_references"):
        missing.append("evidence_references")
    elif any(not is_filled(x) for x in check["evidence_references"]):
        issues.append("EMPTY_EVIDENCE_REFERENCE")
    clearance = check.get("clearance_assessment")
    if clearance not in CLEARANCE_STATES:
        issues.append("UNKNOWN_CLEARANCE_ASSESSMENT")
    required_clearance = check.get("required_clearance_mm")
    measured_clearance = check.get("measured_or_simulated_clearance_mm")
    if clearance == "REQUIRED":
        for key, value in (("required_clearance_mm", required_clearance), ("measured_or_simulated_clearance_mm", measured_clearance)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                issues.append(f"INVALID_{key.upper()}")
    elif required_clearance is not None or measured_clearance is not None:
        issues.append("CLEARANCE_VALUES_PRESENT_WHILE_ASSESSMENT_NOT_REQUIRED")
    if clearance == "NOT_REQUIRED" and not is_filled(check.get("not_applicable_reason")):
        issues.append("CLEARANCE_NOT_REQUIRED_REASON_MISSING")
    collision = check.get("collision_or_obstruction_result")
    if collision not in COLLISION_STATES:
        issues.append("UNKNOWN_COLLISION_OR_OBSTRUCTION_RESULT")
    if status == "NOT_APPLICABLE" and not is_filled(check.get("not_applicable_reason")):
        issues.append("NOT_APPLICABLE_REASON_MISSING")
    if status == "PASS":
        if missing:
            issues.append("PASS_WITH_INCOMPLETE_EVIDENCE_METADATA")
        if clearance == "NOT_DEFINED":
            issues.append("PASS_WITH_UNDEFINED_CLEARANCE_BASIS")
        if clearance == "REQUIRED" and isinstance(required_clearance, (int, float)) and isinstance(measured_clearance, (int, float)) and measured_clearance < required_clearance:
            issues.append("PASS_CONFLICTS_WITH_CLEARANCE_SHORTFALL")
        if collision not in {"CLEAR", "NOT_APPLICABLE"}:
            issues.append("PASS_WITHOUT_CLEAR_COLLISION_CHECK")
        if collision == "NOT_APPLICABLE" and not is_filled(check.get("not_applicable_reason")):
            issues.append("COLLISION_NOT_APPLICABLE_REASON_MISSING")
    evidence_complete = not missing and not issues
    return {
        "location": location,
        "criterion_id": check.get("criterion_id"),
        "review_status": status if status in REVIEW_STATUSES else "INVALID",
        "missing_fields": missing,
        "issues": issues,
        "evidence_complete": evidence_complete,
    }


def audit(data: dict, access_review: dict | None = None) -> dict:
    if not isinstance(data, dict):
        data = {}
    expected = {}
    if access_review:
        expected = {
            x["code"]: {"id": x["id"], "criteria": {c["id"] for c in x["checks"]}}
            for x in access_review.get("architectures", [])
        }
    architecture_results = []
    flat_results = []
    seen_codes = []
    identity_mismatches = []
    duplicate_architecture_codes = []
    for architecture in data.get("architectures", []) if isinstance(data.get("architectures"), list) else []:
        if not isinstance(architecture, dict):
            flat_results.append(audit_check(None, "UNKNOWN", len(flat_results)))
            continue
        code = architecture.get("code", "UNKNOWN")
        if code in seen_codes:
            duplicate_architecture_codes.append(code)
        seen_codes.append(code)
        if code in expected and architecture.get("id") != expected[code]["id"]:
            identity_mismatches.append({"code": code, "actual_id": architecture.get("id"), "expected_id": expected[code]["id"]})
        checks = architecture.get("checks", [])
        if not isinstance(checks, list):
            checks = []
        reviewed = [audit_check(check, code, i) for i, check in enumerate(checks)]
        flat_results.extend(reviewed)
        expected_ids = expected[code]["criteria"] if code in expected else None
        actual_list = [x.get("criterion_id") for x in checks if isinstance(x, dict)]
        actual_ids = set(actual_list)
        missing_criteria = sorted(expected_ids - actual_ids) if expected_ids is not None else []
        unexpected_criteria = sorted(actual_ids - expected_ids) if expected_ids is not None else sorted(actual_ids)
        duplicate_criteria = sorted({item for item in actual_list if actual_list.count(item) > 1})
        architecture_results.append({
            "code": code,
            "id": architecture.get("id"),
            "check_count": len(reviewed),
            "missing_criteria": missing_criteria,
            "unexpected_criteria": unexpected_criteria,
            "duplicate_criteria": duplicate_criteria,
            "checks": reviewed,
            "architecture_complete": bool(reviewed) and all(x["evidence_complete"] and x["review_status"] in {"PASS", "NOT_APPLICABLE"} for x in reviewed) and not missing_criteria and not unexpected_criteria and not duplicate_criteria and code in expected and architecture.get("id") == expected[code]["id"],
        })
    unique_codes = set(seen_codes)
    missing_architectures = sorted(set(expected) - unique_codes) if expected else []
    unexpected_architectures = sorted(unique_codes - set(expected)) if expected else sorted(unique_codes)
    counts = {status: sum(1 for x in flat_results if x["review_status"] == status) for status in sorted(REVIEW_STATUSES)}
    complete_evidence_count = sum(1 for x in flat_results if x["evidence_complete"])
    schema_drift = bool(missing_architectures or unexpected_architectures or duplicate_architecture_codes or identity_mismatches)
    schema_drift = schema_drift or any(x["missing_criteria"] or x["unexpected_criteria"] or x["duplicate_criteria"] for x in architecture_results)
    all_closed = bool(architecture_results) and not schema_drift and all(x["architecture_complete"] for x in architecture_results)
    issues = [x for x in flat_results if x["issues"] or x["missing_fields"]]
    status = "ACCESS_REVIEW_COMPLETE_NO_ENGINEERING_RELEASE" if all_closed and not issues else "BLOCKED_INCOMPLETE_ACCESS_EVIDENCE"
    return {
        "schema": "tr24x5_v3_base_foot_access_envelope_audit_v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "intake_status": data.get("status", "UNKNOWN"),
        "architecture_count": len(architecture_results),
        "check_count": len(flat_results),
        "complete_evidence_record_count": complete_evidence_count,
        "review_status_counts": counts,
        "missing_architectures": missing_architectures,
        "unexpected_architectures": unexpected_architectures,
        "duplicate_architecture_codes": sorted(set(duplicate_architecture_codes)),
        "architecture_identity_mismatches": identity_mismatches,
        "schema_drift_detected": schema_drift,
        "architecture_results": architecture_results,
        "invalid_or_incomplete_checks": issues,
        "access_review_status": status,
        "all_access_checks_closed": all_closed and not issues,
        "architecture_selection_authorized": False,
        "connection_dimensioning_authorized": False,
        "structural_fea_authorized": False,
        "fabrication_release": False,
        "loading_release": False,
        "limitations": [
            "This is a completeness and internal-consistency audit; it does not independently verify the referenced evidence.",
            "A PASS applies only to the stated access check and does not establish structural adequacy or safe operation.",
            "Schematic zero-thickness connectors and proxy sections cannot prove physical clearances or tool access.",
        ],
    }


def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(ACCESS_REVIEW.read_text(encoding="utf-8"))
    result = audit(data, review)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with CSV_OUT.open("w", encoding="utf-8", newline="") as handle:
        fields = ["architecture_code", "architecture_id", "criterion_id", "review_status", "evidence_complete", "missing_fields", "issues"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for architecture in result["architecture_results"]:
            for check in architecture["checks"]:
                writer.writerow({
                    "architecture_code": architecture["code"],
                    "architecture_id": architecture["id"],
                    "criterion_id": check["criterion_id"],
                    "review_status": check["review_status"],
                    "evidence_complete": str(check["evidence_complete"]).lower(),
                    "missing_fields": ";".join(check["missing_fields"]),
                    "issues": ";".join(check["issues"]),
                })
    print(f"{result['access_review_status']}: {result['complete_evidence_record_count']}/{result['check_count']} checks have complete evidence records")
    print(f"Wrote CSV summary: {CSV_OUT.relative_to(ROOT)}")
    return result


if __name__ == "__main__":
    build()
