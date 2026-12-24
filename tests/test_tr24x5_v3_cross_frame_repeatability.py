import importlib.util
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/tr24x5_v3_cross_frame_repeatability_v1.py"
SPEC = importlib.util.spec_from_file_location("cross_frame_repeatability", SCRIPT)
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)


def _campaign(campaign_id, frame, target_id, scale, pair_ids=("P1", "P2", "P3", "P4")):
    conditions = {
        "survey_date": "2026-12-24",
        "measurement_session_id": f"session-{frame}",
        "measured_by": "synthetic operator",
        "instrument_id": f"tracker-{frame}",
        "measurement_method": "synthetic paired coordinate observation",
        "operating_conditions_reference": f"evidence/{frame}/conditions",
        "coordinate_frame": frame,
    }
    offsets = (0.0, 1.0, 2.0, 3.0)
    pair_offsets = {f"P{index + 1}": value for index, value in enumerate(offsets)}
    rounds = []
    for index, pair_id in enumerate(pair_ids):
        delta = pair_offsets.get(pair_id, float(index))
        acquisition_sequence = int(delta) + 1
        if frame == MODEL.LOCAL_FRAME:
            xyz = [10.0 + scale[0] * delta, 20.0 + scale[1] * delta, 30.0 + scale[2] * delta]
        else:
            xyz = [100.0 + scale[0] * delta, 200.0 + scale[1] * delta, 300.0 + scale[2] * delta]
        rounds.append({
            "round_id": f"{campaign_id}-round-{index + 1}",
            "pair_id": pair_id,
            "acquisition_sequence": acquisition_sequence,
            "conditions": dict(conditions),
            "points": {target_id: xyz},
        })
    return {
        "campaign_id": campaign_id,
        "unit": "mm",
        "coordinate_frame_definition_reference": f"evidence/{frame}/frame-definition",
        "target_parameter_ids": [target_id],
        "repeatability_component_ids": [f"{frame}-measurement-repeatability"],
        "component_scope_evidence_reference": f"evidence/{frame}/component-scope",
        "survey_rounds": rounds,
    }


def _input():
    return {
        "schema": MODEL.SCHEMA,
        "campaign_id": "TR24-CROSS-FRAME-PAIRED-001",
        "local_campaign": _campaign("LOCAL-001", MODEL.LOCAL_FRAME, "P1", (1.0, 2.0, -1.0)),
        "portal_global_campaign": _campaign("PORTAL-001", MODEL.PORTAL_FRAME, "P1", (2.0, -1.0, 3.0), pair_ids=("P3", "P1", "P4", "P2")),
        "pairing": {
            "pairing_method": "SYNCHRONIZED_REACQUISITION",
            "approved_protocol_reference": "docs/mechanical/tr24x5-v3-paired-cross-frame-field-protocol-v1.md#rev-1",
            "protocol_approval_evidence_reference": "evidence/paired-campaign/protocol-approval",
            "protocol_approved_by": "synthetic metrology authority",
            "protocol_approved_at": "2026-12-24T08:00:00Z",
            "first_paired_acquisition_started_at": "2026-12-24T08:30:00Z",
            "pairing_evidence_reference": "evidence/paired-campaign/acquisition-map",
            "paired_round_independence_evidence_reference": "evidence/paired-campaign/independent-cycles",
        },
    }


def test_paired_campaign_estimates_cross_frame_covariance_by_pair_id_not_list_order():
    result = MODEL.estimate_paired_cross_frame_repeatability(_input())
    assert result["status"] == "CANDIDATE_COMPUTED"
    candidate = result["candidate"]
    cross = np.asarray(candidate["cross_frame_sample_covariance_mm2"])
    assert cross.shape == (3, 3)
    assert cross[0, 0] == pytest.approx(2.0 * np.var([0.0, 1.0, 2.0, 3.0], ddof=1))
    assert candidate["pair_ids"] == ["P1", "P2", "P3", "P4"]
    assert candidate["paired_rounds"][0] == {
        "pair_id": "P1",
        "acquisition_sequence": 1,
        "local_round_id": "LOCAL-001-round-1",
        "portal_global_round_id": "PORTAL-001-round-2",
    }
    assert candidate["target_parameter_order"] == [
        "local:P1:X", "local:P1:Y", "local:P1:Z",
        "portal_global:P1:X", "portal_global:P1:Y", "portal_global:P1:Z",
    ]
    assert candidate["sample_covariance_rank_upper_bound"] == 3
    assert candidate["sample_covariance_rank"] == 1
    assert candidate["sample_covariance_rank_deficiency"] == 5
    assert candidate["sample_covariance_rank_review_status"] == "RANK_DEFICIENT_REQUIRES_METROLOGIST_REVIEW"
    assert candidate["minimum_paired_round_count_for_possible_full_rank"] == 7
    assert candidate["sample_covariance_condition_number"] is None
    joint = np.asarray(candidate["joint_sample_covariance_mm2"])
    assert np.allclose(joint, joint.T)
    assert np.linalg.eigvalsh(joint).min() >= -1e-10
    assert np.allclose(joint[:3, 3:], cross)
    assert np.allclose(joint[3:, :3], cross.T)
    assert candidate["propagation_status"] == "NOT_ADDED_TO_REGISTRATION_UNCERTAINTY_SOURCE_MODEL"
    assert candidate["distribution_status"] == "NOT_ASSESSED"
    assert candidate["stationarity_diagnostic_status"] == "TREND_DIAGNOSTICS_REVIEW_REQUIRED_NO_AUTOMATIC_DECISION"
    assert len(candidate["stationarity_trend_diagnostics"]) == 6
    assert candidate["stationarity_trend_diagnostics"][0]["fitted_total_drift_mm"] == pytest.approx(3.0)


def test_paired_candidate_preserves_shared_component_identity_across_frames():
    data = _input()
    shared_id = "common-tracker-reacquisition"
    data["local_campaign"]["repeatability_component_ids"] = [shared_id]
    data["portal_global_campaign"]["repeatability_component_ids"] = [shared_id]
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    assert candidate["shared_component_ids"] == [shared_id]


def test_pair_id_set_must_match_across_campaigns():
    data = _input()
    data["portal_global_campaign"]["survey_rounds"][0]["pair_id"] = "UNPAIRED"
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "matching_complete_pair_id_set_between_local_and_portal_campaigns" in result["missing"]


def test_duplicate_pair_ids_are_rejected_within_each_campaign():
    data = _input()
    data["local_campaign"]["survey_rounds"][1]["pair_id"] = "P1"
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "DUPLICATE_PAIR_ID:local_campaign:P1" in result["issues"]


def test_each_pair_requires_complete_target_set():
    data = _input()
    data["portal_global_campaign"]["survey_rounds"][2]["points"] = {}
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert any(item.endswith("complete_target_set") for item in result["missing"])


def test_each_campaign_must_keep_one_coordinate_frame_and_fixed_conditions():
    data = _input()
    data["local_campaign"]["survey_rounds"][2]["conditions"]["instrument_id"] = "changed-tracker"
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "MIXED_CAMPAIGN_CONDITIONS:local_campaign:P3" in result["issues"]


def test_missing_paired_round_independence_evidence_blocks_estimate():
    data = _input()
    data["pairing"]["paired_round_independence_evidence_reference"] = None
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "pairing.paired_round_independence_evidence_reference" in result["missing"]


def test_missing_pairing_evidence_blocks_estimate():
    data = _input()
    data["pairing"]["pairing_evidence_reference"] = " "
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "pairing.pairing_evidence_reference" in result["missing"]


def test_zero_observed_variance_blocks_promotion_candidate():
    data = _input()
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for round_record in campaign["survey_rounds"]:
            round_record["points"]["P1"][2] = 30.0 if campaign is data["local_campaign"] else 300.0
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    assert candidate["promotion_status"] == "BLOCKED_ZERO_OBSERVED_VARIANCE"
    assert candidate["zero_observed_variance_parameter_indices"]


def test_nonfinite_coordinate_rejects_paired_candidate():
    data = _input()
    data["portal_global_campaign"]["survey_rounds"][1]["points"]["P1"][0] = float("nan")
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert any(item.startswith("NONFINITE_OR_INVALID_COORDINATE") for item in result["issues"])


def test_wrong_frame_and_wrong_unit_are_rejected():
    data = _input()
    data["local_campaign"]["survey_rounds"][0]["conditions"]["coordinate_frame"] = "V3_PORTAL_GLOBAL"
    data["portal_global_campaign"]["unit"] = "inch"
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert any(item.startswith("UNEXPECTED_COORDINATE_FRAME") for item in result["issues"])
    assert "UNSUPPORTED_OR_INCONSISTENT_UNIT:portal_global_campaign:expected_mm" in result["issues"]


def test_only_supported_pairing_methods_are_accepted():
    data = _input()
    data["pairing"]["pairing_method"] = "PAIR_BY_LIST_POSITION"
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "INVALID_PAIRING_METHOD" in result["issues"]


def test_local_and_portal_campaign_ids_must_be_distinct():
    data = _input()
    data["portal_global_campaign"]["campaign_id"] = data["local_campaign"]["campaign_id"]
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "LOCAL_AND_PORTAL_CAMPAIGN_IDS_MUST_BE_DISTINCT" in result["issues"]


def test_duplicate_round_ids_are_rejected_even_when_pair_ids_differ():
    data = _input()
    data["local_campaign"]["survey_rounds"][1]["round_id"] = data["local_campaign"]["survey_rounds"][0]["round_id"]
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert any(item.startswith("DUPLICATE_ROUND_ID:local_campaign") for item in result["issues"])






def test_malformed_non_string_pairing_method_is_rejected_not_raised():
    data = _input()
    data["pairing"]["pairing_method"] = []
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "INVALID_PAIRING_METHOD" in result["issues"]


def test_missing_optional_campaign_does_not_block_existing_registration_audit():
    audit_script = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_v3_base_foot_access_geometry_v1.py"
    spec = importlib.util.spec_from_file_location("access_geometry_audit_without_paired_campaign", audit_script)
    audit = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(audit)
    metrics, missing, issues = audit._evaluate_optional_paired_cross_frame_repeatability_campaign({})
    assert metrics["registration_paired_cross_frame_repeatability_status"] == "NOT_PROVIDED_NO_PAIRED_CROSS_FRAME_CAMPAIGN"
    assert metrics["registration_paired_cross_frame_repeatability_candidate"] is None
    assert missing == []
    assert issues == []



def test_blank_campaign_template_blocks_without_fabricating_measurements():
    template_path = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_cross_frame_repeatability_input_template_v1.json"
    import json
    template = json.loads(template_path.read_text(encoding="utf-8"))
    result = MODEL.estimate_paired_cross_frame_repeatability(template)
    assert result["status"] == "BLOCKED_INCOMPLETE_OR_INVALID_INPUT"
    assert result["candidate"] is None
    assert "at_least_two_complete_paired_reacquisitions" in result["missing"]




def test_missing_round_id_blocks_without_raising():
    data = _input()
    data["local_campaign"]["survey_rounds"][1]["round_id"] = None
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "local_campaign.survey_rounds[1].round_id" in result["missing"]



def test_acquisition_sequence_must_be_present_and_positive_integer():
    for invalid in (None, 0, -1, 1.5, True, "2"):
        data = _input()
        data["local_campaign"]["survey_rounds"][1]["acquisition_sequence"] = invalid
        result = MODEL.estimate_paired_cross_frame_repeatability(data)
        assert result["candidate"] is None
        assert "local_campaign.survey_rounds[1].acquisition_sequence_positive_integer" in result["missing"]


def test_duplicate_acquisition_sequence_is_rejected_within_campaign():
    data = _input()
    data["local_campaign"]["survey_rounds"][1]["acquisition_sequence"] = 1
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "DUPLICATE_ACQUISITION_SEQUENCE:local_campaign:1" in result["issues"]


def test_pair_sequence_must_match_between_frames():
    data = _input()
    data["portal_global_campaign"]["survey_rounds"][1]["acquisition_sequence"] = 4
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert any(item.startswith("PAIRED_ACQUISITION_SEQUENCE_MISMATCH:") for item in result["issues"])


def test_pair_order_comes_from_acquisition_sequence_not_array_position():
    data = _input()
    # Reverse only the local array. Explicit cycle sequence must retain the same
    # paired order and covariance as the original input.
    expected = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    data["local_campaign"]["survey_rounds"].reverse()
    actual = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    assert actual["pair_ids"] == expected["pair_ids"]
    assert actual["paired_rounds"] == expected["paired_rounds"]
    assert np.allclose(actual["joint_sample_covariance_mm2"], expected["joint_sample_covariance_mm2"])


def test_trend_diagnostics_report_drift_without_automatically_rejecting_campaign():
    data = _input()
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    first = candidate["stationarity_trend_diagnostics"][0]
    assert first["linear_slope_mm_per_sequence_step"] == pytest.approx(1.0)
    assert first["fitted_total_drift_mm"] == pytest.approx(3.0)
    assert first["linear_fit_r_squared"] == pytest.approx(1.0)
    assert candidate["stationarity_diagnostic_status"] == "TREND_DIAGNOSTICS_REVIEW_REQUIRED_NO_AUTOMATIC_DECISION"
    assert candidate["promotion_status"] == "CANDIDATE_REQUIRES_METROLOGIST_REVIEW"



def test_acquisition_sequence_beyond_exact_float_integer_range_is_rejected():
    data = _input()
    data["local_campaign"]["survey_rounds"][1]["acquisition_sequence"] = 2**53 + 1
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert any(item.startswith("ACQUISITION_SEQUENCE_EXCEEDS_EXACT_FLOAT_INTEGER_RANGE:") for item in result["issues"])



def test_full_rank_pair_set_reports_covariance_condition_number():
    rng = np.random.default_rng(20261224)
    pair_ids = tuple(f"PAIR-{index + 1}" for index in range(8))
    data = {
        "schema": MODEL.SCHEMA,
        "campaign_id": "TR24-CROSS-FRAME-FULL-RANK-TEST",
        "local_campaign": _campaign("LOCAL-FULL-RANK", MODEL.LOCAL_FRAME, "P1", (1, 2, 3), pair_ids),
        "portal_global_campaign": _campaign("PORTAL-FULL-RANK", MODEL.PORTAL_FRAME, "P1", (3, 2, 1), pair_ids),
        "pairing": {
            "pairing_method": "SYNCHRONIZED_REACQUISITION",
            "approved_protocol_reference": "test-protocol/full-rank#rev-1",
            "protocol_approval_evidence_reference": "test-evidence/full-rank/approval",
            "protocol_approved_by": "synthetic test authority",
            "protocol_approved_at": "2026-12-24T08:00:00Z",
            "first_paired_acquisition_started_at": "2026-12-24T08:30:00Z",
            "pairing_evidence_reference": "test-evidence/full-rank/pairing",
            "paired_round_independence_evidence_reference": "test-evidence/full-rank/independence",
        },
    }
    observations = rng.normal(size=(len(pair_ids), 6))
    for index, pair_id in enumerate(pair_ids):
        local_round = data["local_campaign"]["survey_rounds"][index]
        portal_round = data["portal_global_campaign"]["survey_rounds"][index]
        local_round["points"]["P1"] = observations[index, :3].tolist()
        portal_round["points"]["P1"] = observations[index, 3:].tolist()
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    assert candidate["sample_covariance_rank"] == 6
    assert candidate["sample_covariance_rank_deficiency"] == 0
    assert candidate["sample_covariance_rank_review_status"] == "FULL_RANK_REQUIRES_METROLOGIST_REVIEW"
    assert candidate["minimum_paired_round_count_for_possible_full_rank"] == 7
    assert candidate["sample_covariance_condition_number"] is not None
    assert candidate["sample_covariance_condition_number"] >= 1.0
    assert candidate["promotion_status"] == "CANDIDATE_REQUIRES_METROLOGIST_REVIEW"



def test_local_and_portal_campaigns_must_measure_same_physical_target_ids():
    data = _input()
    data["portal_global_campaign"]["target_parameter_ids"] = ["P2"]
    for record in data["portal_global_campaign"]["survey_rounds"]:
        record["points"] = {"P2": [value + 10.0 for value in record["points"]["P1"]]}
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "LOCAL_PORTAL_TARGET_ID_SET_MISMATCH" in result["issues"]


@pytest.mark.parametrize("field", [
    "approved_protocol_reference",
    "protocol_approval_evidence_reference",
    "protocol_approved_by",
    "protocol_approved_at",
    "first_paired_acquisition_started_at",
])
def test_missing_protocol_approval_metadata_blocks_candidate(field):
    data = _input()
    data["pairing"][field] = None
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert f"pairing.{field}" in result["missing"]


@pytest.mark.parametrize("field", ["protocol_approved_at", "first_paired_acquisition_started_at"])
def test_protocol_timestamps_require_iso_8601_offset(field):
    data = _input()
    data["pairing"][field] = "2026-12-24T08:00:00"
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert f"INVALID_OFFSET_AWARE_TIMESTAMP:pairing.{field}" in result["issues"]


def test_protocol_approval_must_precede_first_acquisition():
    data = _input()
    data["pairing"]["protocol_approved_at"] = "2026-12-24T08:30:00+01:00"
    data["pairing"]["first_paired_acquisition_started_at"] = "2026-12-24T07:00:00Z"
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "PROTOCOL_APPROVAL_MUST_PRECEDE_FIRST_ACQUISITION" in result["issues"]
