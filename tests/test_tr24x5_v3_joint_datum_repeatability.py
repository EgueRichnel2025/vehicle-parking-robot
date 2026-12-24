import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/tr24x5_v3_joint_datum_repeatability_v1.py"
SPEC = importlib.util.spec_from_file_location("joint_datum_repeatability", SCRIPT)
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)


def _input():
    conditions = {
        "survey_date": "2026-12-24", "measurement_session_id": "session-1",
        "measured_by": "operator-A", "instrument_id": "tracker-1",
        "measurement_method": "laser-tracker", "operating_conditions_reference": "field-log#stable",
        "coordinate_frame": "LOCAL",
    }
    rounds = []
    for i, dx in enumerate((0.0, 1.0, 2.0, 3.0)):
        rounds.append({"round_id": f"R{i+1}", "conditions": dict(conditions), "points": {
            "P1": [10.0 + dx, 20.0 + 2 * dx, 30.0 - dx],
            "P2": [40.0 + 2 * dx, 50.0 + 4 * dx, 60.0 - 2 * dx],
        }})
    return {
        "schema": MODEL.SCHEMA,
        "campaign_id": "TR24-REPEATABILITY-CAMPAIGN-001",
        "target_parameter_ids": ["P1", "P2"],
        "repeatability_component_ids": ["laser-tracker-short-term-repeatability", "setup-reacquisition-repeatability"],
        "component_scope_evidence_reference": "field-log#repeatability-component-scope",
        "candidate_use": "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION",
        "promoted_source_block_id": None,
        "round_independence_evidence_reference": "field-log#independent-rounds",
        "survey_rounds": rounds,
    }


def test_joint_covariance_captures_cross_datum_common_motion():
    result = MODEL.estimate_joint_datum_repeatability(_input())
    assert result["status"] == "CANDIDATE_COMPUTED"
    cov = np.asarray(result["candidate"]["joint_sample_covariance_mm2"])
    assert cov.shape == (6, 6)
    assert cov[0, 3] == pytest.approx(2 * cov[0, 0])
    assert result["candidate"]["sample_covariance_rank_upper_bound"] == 3
    assert result["candidate"]["promotion_status"] == "CANDIDATE_REQUIRES_METROLOGIST_REVIEW"


def test_missing_datum_in_one_round_blocks_entire_joint_covariance():
    data = _input()
    del data["survey_rounds"][1]["points"]["P2"]
    result = MODEL.estimate_joint_datum_repeatability(data)
    assert result["candidate"] is None
    assert "every_round_must_contain_the_same_complete_datum_set" in result["missing"]


def test_mixed_conditions_block_cross_round_pooling():
    data = _input()
    data["survey_rounds"][2]["conditions"]["instrument_id"] = "tracker-2"
    result = MODEL.estimate_joint_datum_repeatability(data)
    assert result["candidate"] is None
    assert any(x.startswith("MIXED_SURVEY_ROUND_CONDITIONS") for x in result["issues"])


def test_missing_independence_evidence_blocks_candidate():
    data = _input()
    data["round_independence_evidence_reference"] = None
    result = MODEL.estimate_joint_datum_repeatability(data)
    assert result["candidate"] is None
    assert "round_independence_evidence_reference" in result["missing"]


def test_zero_observed_variance_is_not_promoted_as_zero_uncertainty():
    data = _input()
    for item in data["survey_rounds"]:
        item["points"]["P1"][2] = 30.0
        item["points"]["P2"][2] = 60.0
    result = MODEL.estimate_joint_datum_repeatability(data)
    assert result["status"] == "CANDIDATE_COMPUTED"
    assert result["candidate"]["promotion_status"] == "BLOCKED_ZERO_OBSERVED_VARIANCE"
    assert result["candidate"]["zero_observed_variance_parameter_indices"]


def test_duplicate_target_ids_rejected():
    data = _input()
    data["target_parameter_ids"] = ["P1", "P1"]
    result = MODEL.estimate_joint_datum_repeatability(data)
    assert result["candidate"] is None
    assert "DUPLICATE_TARGET_PARAMETER_IDS" in result["issues"]


def _candidate():
    return MODEL.estimate_joint_datum_repeatability(_input())["candidate"]


def _source_model(blocks):
    return {"source_blocks": blocks}


def _component_block(source_id, parameter_components):
    return {
        "source_id": source_id,
        "source_parameter_ids": [f"p{i}" for i in range(len(parameter_components))],
        "source_parameter_random_component_ids": parameter_components,
    }


def test_repeatability_campaign_metadata_is_preserved_in_candidate():
    candidate = _candidate()
    assert candidate["campaign_id"] == "TR24-REPEATABILITY-CAMPAIGN-001"
    assert candidate["candidate_use"] == "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION"
    assert candidate["repeatability_component_ids"] == [
        "laser-tracker-short-term-repeatability", "setup-reacquisition-repeatability"
    ]


def test_validation_only_overlap_is_reported_but_not_added_to_propagation():
    candidate = _candidate()
    model = _source_model([
        _component_block("instrument-noise", [["laser-tracker-short-term-repeatability"]]),
        _component_block("setup-noise", [["setup-reacquisition-repeatability"]]),
    ])
    result = MODEL.audit_repeatability_component_overlap(candidate, model)
    assert result["status"] == "REPEATABILITY_VALIDATION_ONLY_OVERLAP_REVIEW_REQUIRED"
    assert result["overlap_component_count"] == 2
    assert result["duplicated_source_component_count"] == 0


def test_component_repeated_across_independent_source_blocks_is_rejected():
    candidate = _candidate()
    model = _source_model([
        _component_block("instrument-noise", [["laser-tracker-short-term-repeatability"]]),
        _component_block("correction-residual", [["laser-tracker-short-term-repeatability"]]),
    ])
    result = MODEL.audit_repeatability_component_overlap(candidate, model)
    assert result["status"] == "INVALID_REPEATABILITY_COMPONENT_ACCOUNTING"
    assert "RANDOM_COMPONENT_SPLIT_ACROSS_INDEPENDENT_SOURCE_BLOCKS:laser-tracker-short-term-repeatability" in result["issues"]


def test_promoted_candidate_must_be_owned_once_by_declared_source_block():
    candidate = _candidate()
    candidate["candidate_use"] = "PROPAGATED_AS_SOURCE_BLOCK"
    candidate["promoted_source_block_id"] = "joint-repeatability"
    model = _source_model([_component_block("joint-repeatability", [[
        "laser-tracker-short-term-repeatability", "setup-reacquisition-repeatability"
    ]])])
    result = MODEL.audit_repeatability_component_overlap(candidate, model)
    assert result["status"] == "REPEATABILITY_COMPONENTS_PROMOTED_ONCE_REVIEW_REQUIRED"
    assert result["overlap_component_count"] == 2


def test_promoted_candidate_component_present_in_another_block_is_rejected():
    candidate = _candidate()
    candidate["candidate_use"] = "PROPAGATED_AS_SOURCE_BLOCK"
    candidate["promoted_source_block_id"] = "joint-repeatability"
    model = _source_model([
        _component_block("joint-repeatability", [["laser-tracker-short-term-repeatability"]]),
        _component_block("correction-residual", [["setup-reacquisition-repeatability"]]),
    ])
    result = MODEL.audit_repeatability_component_overlap(candidate, model)
    assert "PROMOTED_REPEATABILITY_COMPONENT_NOT_OWNED_EXCLUSIVELY_BY_DECLARED_BLOCK:setup-reacquisition-repeatability:joint-repeatability" in result["issues"]


def test_missing_component_mapping_blocks_overlap_review():
    candidate = _candidate()
    model = _source_model([{"source_id": "instrument-noise", "source_parameter_ids": ["p0"]}])
    result = MODEL.audit_repeatability_component_overlap(candidate, model)
    assert result["status"] == "BLOCKED_INCOMPLETE_REPEATABILITY_COMPONENT_ACCOUNTING"
    assert "source_blocks[instrument-noise].source_parameter_random_component_ids" in result["missing"]


def test_zero_observed_variance_candidate_cannot_be_promoted():
    data = _input()
    for item in data["survey_rounds"]:
        item["points"]["P1"][2] = 30.0
        item["points"]["P2"][2] = 60.0
    candidate = MODEL.estimate_joint_datum_repeatability(data)["candidate"]
    candidate["candidate_use"] = "PROPAGATED_AS_SOURCE_BLOCK"
    candidate["promoted_source_block_id"] = "joint-repeatability"
    result = MODEL.audit_repeatability_component_overlap(candidate, _source_model([_component_block("joint-repeatability", [[
        "laser-tracker-short-term-repeatability", "setup-reacquisition-repeatability"
    ]])]))
    assert "ZERO_OBSERVED_VARIANCE_REPEATABILITY_CANDIDATE_CANNOT_BE_PROMOTED" in result["issues"]


def test_repeatability_campaign_requires_component_provenance_and_usage():
    data = _input()
    data["repeatability_component_ids"] = ["same", "same"]
    data["candidate_use"] = "UNKNOWN"
    result = MODEL.estimate_joint_datum_repeatability(data)
    assert result["candidate"] is None
    assert "DUPLICATE_REPEATABILITY_COMPONENT_IDS" in result["issues"]
    assert "INVALID_REPEATABILITY_CANDIDATE_USE" in result["issues"]


def test_component_shared_by_independent_parameters_in_same_block_requires_joint_covariance():
    candidate = _candidate()
    model = _source_model([
        {
            "source_id": "independent-block",
            "within_block_relationship": "INDEPENDENT_SOURCE_PARAMETERS",
            "source_parameter_ids": ["p0", "p1"],
            "source_parameter_random_component_ids": [["shared-component"], ["shared-component"]],
        }
    ])
    result = MODEL.audit_repeatability_component_overlap(candidate, model)
    assert "RANDOM_COMPONENT_SHARED_ACROSS_INDEPENDENT_PARAMETERS:independent-block:shared-component" in result["issues"]
