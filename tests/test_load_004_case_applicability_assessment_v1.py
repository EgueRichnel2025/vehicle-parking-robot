import importlib.util
from copy import deepcopy
from pathlib import Path

PATH = (
    Path(__file__).resolve().parents[1]
    / "simulation/experiments/mechanical-design/"
    / "validate_load_004_case_applicability_assessment_v1.py"
)
SPEC = importlib.util.spec_from_file_location("load004_applicability", PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def empty_record():
    return {
        "schema_id": MODULE.SCHEMA_ID,
        "record_status": "NOT_ASSESSED",
        "configuration_basis": {key: None for key in MODULE.BASIS_FIELDS},
        "cases": [
            {
                "case_id": case_id,
                "category": category,
                "applicability": "undetermined",
                "rationale": None,
                "evidence_refs": [],
                "open_questions_or_missing_evidence": None,
                "review": {"state": "pending"},
            }
            for case_id, category in MODULE.EXPECTED.items()
        ],
    }


def complete_record():
    data = empty_record()
    for key in MODULE.BASIS_FIELDS:
        data["configuration_basis"][key] = f"evidence/{key}.pdf"
    for case in data["cases"]:
        case["applicability"] = "applicable"
        case["rationale"] = "Rationale documented against the controlled scope."
        case["evidence_refs"] = [f"evidence/{case['case_id']}.pdf"]
        case["review"] = {
            "state": "accepted",
            "reviewer_name": "Qualified reviewer",
            "reviewer_qualification": "Mechanical/safety design qualification",
            "organization": "Review organization",
            "review_date": "2027-01-01",
            "review_record_ref": f"reviews/{case['case_id']}.pdf",
        }
    return data


def test_empty_template_keeps_all_seven_cases_undetermined():
    result = MODULE.validate(empty_record())
    assert result["status"] == "TEMPLATE_EMPTY"
    assert result["undetermined_case_count"] == 7
    assert result["load_004_evidence_status"] == "MISSING"
    assert not result["applicability_review_complete"]
    assert not result["load_case_approval"] and not result["design_authorized"]


def test_final_decision_requires_rationale_evidence_and_authority_review():
    data = empty_record()
    data["cases"][0]["applicability"] = "not_applicable"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("rationale" in issue for issue in result["issues"])
    assert any("evidence_refs" in issue for issue in result["issues"])
    assert any("authority review" in issue for issue in result["issues"])


def test_final_decision_requires_configuration_basis():
    data = empty_record()
    data["cases"][0]["applicability"] = "applicable"
    data["cases"][0]["rationale"] = "Supported by scope evidence."
    data["cases"][0]["evidence_refs"] = ["evidence/scope.pdf"]
    result = MODULE.validate(data)
    assert any("configuration_basis" in issue for issue in result["issues"])


def test_complete_applicability_review_never_approves_loads_or_design():
    data = complete_record()
    data["cases"][0]["applicability"] = "not_applicable"
    data["cases"][0]["rationale"] = (
        "Evidence confirms this condition is outside the approved operating envelope."
    )
    result = MODULE.validate(data)
    assert result["status"] == "APPLICABILITY_REVIEWED_NOT_LOAD_APPROVED"
    assert result["not_applicable_case_count"] == 1
    assert result["applicability_review_complete"]
    assert result["authority_accepted_case_count"] == 7
    assert result["load_004_evidence_status"] == "MISSING"
    assert not result["load_case_approval"]
    assert not result["component_sizing_authorized"]
    assert not result["structural_fea_authorized"]
    assert not result["fabrication_authorized"]
    assert not result["physical_operation_authorized"]
    assert not result["design_authorized"]


def test_not_applicable_decision_also_requires_accepted_review():
    data = complete_record()
    case = data["cases"][0]
    case["applicability"] = "not_applicable"
    case["rationale"] = "The approved operating envelope excludes this condition."
    case["evidence_refs"] = ["evidence/approved-envelope.pdf"]
    case["review"]["state"] = "pending"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("authority review" in issue for issue in result["issues"])


def test_duplicate_and_unknown_case_ids_are_rejected():
    data = empty_record()
    data["cases"].append(deepcopy(data["cases"][0]))
    unknown = deepcopy(data["cases"][0])
    unknown["case_id"] = "LC-999"
    data["cases"].append(unknown)
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("duplicate IDs" in issue for issue in result["issues"])
    assert any("unexpected IDs" in issue for issue in result["issues"])


def test_review_date_must_be_iso_date():
    data = complete_record()
    data["cases"][0]["review"]["review_date"] = "01/01/2027"
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("review_date" in issue for issue in result["issues"])


def test_undetermined_case_cannot_be_marked_reviewed():
    data = empty_record()
    data["cases"][0]["review"] = {
        "state": "rejected",
        "reviewer_name": "Qualified reviewer",
        "reviewer_qualification": "Mechanical/safety design qualification",
        "organization": "Review organization",
        "review_date": "2027-01-01",
        "review_record_ref": "reviews/LC-001.pdf",
    }
    result = MODULE.validate(data)
    assert result["status"] == "INCOMPLETE"
    assert any("undetermined case cannot" in issue for issue in result["issues"])
