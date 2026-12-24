import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_envelope_input_template_v1.json"
ACCESS_REVIEW = ROOT / "simulation/results/tr24x5_v3_base_foot_access_review_v1/tr24x5_v3_base_foot_access_review_v1.json"


def test_template_is_not_surveyed_and_has_three_architectures():
    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    review = json.loads(ACCESS_REVIEW.read_text(encoding="utf-8"))
    assert data["status"] == "NOT_SURVEYED"
    assert {x["id"] for x in data["architectures"]} == {x["id"] for x in review["architectures"]}
    assert len(data["architectures"]) == 3


def test_template_covers_all_21_access_checks_without_invented_dimensions():
    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    assert sum(len(x["checks"]) for x in data["architectures"]) == 21
    for architecture in data["architectures"]:
        assert architecture["review_status"] == "NOT_ASSESSED"
        for check in architecture["checks"]:
            assert check["review_status"] == "NOT_ASSESSED"
            assert check["required_clearance_mm"] is None
            assert check["measured_or_simulated_clearance_mm"] is None
            assert check["evidence_references"] == []
            assert check["collision_or_obstruction_result"] == "NOT_CHECKED"


def test_template_instructions_require_real_evidence_and_separate_access_from_release():
    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    instructions = " ".join(data["instructions"]).lower()
    assert "measured" in instructions
    assert "zero-thickness" in instructions
    assert "does not authorize structural design" in instructions


def test_all_review_criteria_are_traceable_to_the_access_review():
    data = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    review = json.loads(ACCESS_REVIEW.read_text(encoding="utf-8"))
    expected = {x["id"] for x in review["criteria"]}
    for architecture in data["architectures"]:
        assert {x["criterion_id"] for x in architecture["checks"]} == expected
