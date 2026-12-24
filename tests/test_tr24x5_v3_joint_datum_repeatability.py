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
    return {"schema": MODEL.SCHEMA, "target_parameter_ids": ["P1", "P2"],
            "round_independence_evidence_reference": "field-log#independent-rounds", "survey_rounds": rounds}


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
