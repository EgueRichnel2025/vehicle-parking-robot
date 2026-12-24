import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_envelope_v1.py"
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_envelope_input_template_v1.json"
ACCESS_REVIEW = ROOT / "simulation/results/tr24x5_v3_base_foot_access_review_v1/tr24x5_v3_base_foot_access_review_v1.json"
OUT = ROOT / "simulation/results/tr24x5_v3_base_foot_access_envelope_audit_v1/tr24x5_v3_base_foot_access_envelope_audit_v1.json"
CSV_OUT = ROOT / "simulation/results/tr24x5_v3_base_foot_access_envelope_audit_v1/tr24x5_v3_base_foot_access_envelope_audit_v1.csv"


def module():
    spec = importlib.util.spec_from_file_location("base_foot_access_audit", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(result)
    return result


def inputs():
    return json.loads(SOURCE.read_text(encoding="utf-8")), json.loads(ACCESS_REVIEW.read_text(encoding="utf-8"))


def complete_pass_check():
    return {
        "criterion_id": "assembly_sequence",
        "review_status": "PASS",
        "verification_method": "CAD swept-volume and workshop trial",
        "source_geometry_reference": "models/assembled_node.step",
        "tool_or_equipment_reference": "TOOLS-REGISTER-001",
        "access_or_sequence_criterion": "Tool and operator envelope clear throughout the documented sequence",
        "clearance_assessment": "NOT_REQUIRED",
        "required_clearance_mm": None,
        "measured_or_simulated_clearance_mm": None,
        "collision_or_obstruction_result": "CLEAR",
        "inspection_coverage_reference": "reports/access-check.pdf",
        "reviewer": "Independent reviewer",
        "review_date": "2026-12-24",
        "evidence_references": ["reports/access-check.pdf"],
        "not_applicable_reason": "No single numeric clearance governs this sequence check; the swept-volume criterion is documented above.",
    }


def test_blank_template_is_blocked_for_all_21_checks():
    audit = module()
    data, review = inputs()
    result = audit.audit(data, review)
    assert result["access_review_status"] == "BLOCKED_INCOMPLETE_ACCESS_EVIDENCE"
    assert result["architecture_count"] == 3
    assert result["check_count"] == 21
    assert result["complete_evidence_record_count"] == 0
    assert result["review_status_counts"]["NOT_ASSESSED"] == 21
    assert result["all_access_checks_closed"] is False


def test_blank_audit_grants_no_engineering_or_release_authority():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    for key in ("architecture_selection_authorized", "connection_dimensioning_authorized", "structural_fea_authorized", "fabrication_release", "loading_release"):
        assert result[key] is False


def test_pass_requires_complete_traceable_evidence_and_clear_result():
    audit = module()
    result = audit.audit_check(complete_pass_check(), "A", 0)
    assert result["review_status"] == "PASS"
    assert result["evidence_complete"] is True
    assert result["issues"] == []
    assert result["missing_fields"] == []


def test_pass_with_missing_evidence_fields_is_rejected():
    audit = module()
    check = complete_pass_check()
    check["source_geometry_reference"] = None
    check["evidence_references"] = []
    result = audit.audit_check(check, "A", 0)
    assert result["evidence_complete"] is False
    assert "source_geometry_reference" in result["missing_fields"]
    assert "evidence_references" in result["missing_fields"]
    assert "PASS_WITH_INCOMPLETE_EVIDENCE_METADATA" in result["issues"]


def test_pass_cannot_conflict_with_numeric_clearance_shortfall():
    audit = module()
    check = complete_pass_check()
    check.update({"clearance_assessment": "REQUIRED", "required_clearance_mm": 25.0, "measured_or_simulated_clearance_mm": 18.0})
    result = audit.audit_check(check, "A", 0)
    assert "PASS_CONFLICTS_WITH_CLEARANCE_SHORTFALL" in result["issues"]
    assert result["evidence_complete"] is False


def test_negative_and_incomplete_clearance_values_are_rejected():
    audit = module()
    for required, measured in ((-1.0, 4.0), (10.0, None), (None, 10.0), (True, 10.0)):
        check = complete_pass_check()
        check.update({"clearance_assessment": "REQUIRED", "required_clearance_mm": required, "measured_or_simulated_clearance_mm": measured})
        result = audit.audit_check(check, "A", 0)
        assert any(issue.startswith("INVALID_") for issue in result["issues"])


def test_not_applicable_requires_reason():
    audit = module()
    check = complete_pass_check()
    check.update({"review_status": "NOT_APPLICABLE", "not_applicable_reason": None})
    result = audit.audit_check(check, "A", 0)
    assert "NOT_APPLICABLE_REASON_MISSING" in result["issues"]


def test_collision_check_must_be_clear_or_justified_for_pass():
    audit = module()
    check = complete_pass_check()
    check["collision_or_obstruction_result"] = "NOT_CHECKED"
    result = audit.audit_check(check, "A", 0)
    assert "PASS_WITHOUT_CLEAR_COLLISION_CHECK" in result["issues"]


def test_audit_detects_missing_architecture_criteria():
    audit = module()
    data, review = inputs()
    data["architectures"][0]["checks"] = data["architectures"][0]["checks"][:-1]
    result = audit.audit(data, review)
    assert result["architecture_results"][0]["missing_criteria"]
    assert result["access_review_status"] == "BLOCKED_INCOMPLETE_ACCESS_EVIDENCE"


def test_audit_output_documents_limits_and_rebuilds_from_template():
    audit = module()
    result = audit.build()
    assert result["check_count"] == 21
    assert result["access_review_status"] == "BLOCKED_INCOMPLETE_ACCESS_EVIDENCE"
    stored = json.loads(OUT.read_text(encoding="utf-8"))
    assert stored["schema"] == "tr24x5_v3_base_foot_access_envelope_audit_v1"
    assert any("does not independently verify" in x for x in stored["limitations"])


def test_build_writes_flat_csv_register_for_spreadsheet_review():
    module().build()
    with CSV_OUT.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 21
    assert {row["architecture_code"] for row in rows} == {"A", "B", "C"}
    assert all(row["review_status"] == "NOT_ASSESSED" for row in rows)
    assert all(row["evidence_complete"] == "false" for row in rows)
    assert "source_geometry_reference" in rows[0]["missing_fields"]


def test_audit_blocks_unknown_architectures_and_unexpected_criteria():
    audit = module()
    data, review = inputs()
    data["architectures"].append({"code": "D", "id": "UNKNOWN", "checks": []})
    result = audit.audit(data, review)
    assert result["unexpected_architectures"] == ["D"]
    assert result["schema_drift_detected"] is True
    assert result["access_review_status"] == "BLOCKED_INCOMPLETE_ACCESS_EVIDENCE"

    data, review = inputs()
    data["architectures"][0]["checks"].append({"criterion_id": "invented_check", "review_status": "NOT_ASSESSED"})
    result = audit.audit(data, review)
    assert "invented_check" in result["architecture_results"][0]["unexpected_criteria"]
    assert result["schema_drift_detected"] is True


def test_audit_blocks_duplicate_architectures_criteria_and_identity_mismatches():
    audit = module()
    data, review = inputs()
    data["architectures"].append(json.loads(json.dumps(data["architectures"][0])))
    data["architectures"][0]["id"] = "WRONG_ARCHITECTURE_ID"
    data["architectures"][1]["checks"].append(json.loads(json.dumps(data["architectures"][1]["checks"][0])))
    result = audit.audit(data, review)
    assert result["duplicate_architecture_codes"] == ["A"]
    assert result["architecture_identity_mismatches"]
    assert result["architecture_results"][1]["duplicate_criteria"]
    assert result["schema_drift_detected"] is True
    assert result["access_review_status"] == "BLOCKED_INCOMPLETE_ACCESS_EVIDENCE"
