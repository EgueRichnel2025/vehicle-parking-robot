import copy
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
    assert any("acquisition-sequence prefixes" in item for item in template["instructions"])
    assert sum("leave-one-pair-out sensitivity analysis" in item for item in template["instructions"]) == 1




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



def test_leave_one_pair_out_recomputes_joint_and_cross_covariance_exactly():
    data = _input()
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    sensitivity = candidate["leave_one_pair_out_sensitivity"]
    assert sensitivity["status"] == "LEAVE_ONE_OUT_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert sensitivity["available"] is True
    assert sensitivity["omission_count"] == 4
    assert len(sensitivity["pair_diagnostics"]) == 4
    assert sensitivity["interpretation"] == "DESCRIPTIVE_ONLY_NO_OUTLIER_REJECTION"
    joint = np.asarray([
        [*data["local_campaign"]["survey_rounds"][i]["points"]["P1"],
         *next(item for item in data["portal_global_campaign"]["survey_rounds"] if item["pair_id"] == data["local_campaign"]["survey_rounds"][i]["pair_id"])["points"]["P1"]]
        for i in range(4)
    ])
    for entry in sensitivity["pair_diagnostics"]:
        omitted = entry["omitted_pair_id"]
        reduced = np.asarray([
            row for index, row in enumerate(joint)
            if data["local_campaign"]["survey_rounds"][index]["pair_id"] != omitted
        ])
        expected = np.cov(reduced, rowvar=False, ddof=1)
        actual_delta = expected - np.asarray(candidate["joint_sample_covariance_mm2"])
        assert entry["joint_covariance_frobenius_change_mm2"] == pytest.approx(np.linalg.norm(actual_delta, ord="fro"))
        expected_cross = expected[:3, 3:]
        actual_cross = np.asarray(candidate["cross_frame_sample_covariance_mm2"])
        assert entry["cross_frame_covariance_frobenius_change_mm2"] == pytest.approx(np.linalg.norm(expected_cross - actual_cross, ord="fro"))
        assert entry["remaining_pair_count"] == 3
        assert entry["joint_covariance_rank_upper_bound"] == 2


def test_leave_one_pair_out_reports_unavailable_with_only_two_pairs():
    data = _input()
    retained_pair_ids = {"P1", "P2"}
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        campaign["survey_rounds"] = [
            record for record in campaign["survey_rounds"] if record["pair_id"] in retained_pair_ids
        ]
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    sensitivity = candidate["leave_one_pair_out_sensitivity"]
    assert sensitivity["status"] == "NOT_COMPUTABLE_LEAVE_ONE_OUT_REQUIRES_THREE_PAIRS"
    assert sensitivity["available"] is False
    assert sensitivity["omission_count"] == 0
    assert sensitivity["pair_count_after_each_omission"] == 1
    assert sensitivity["pair_diagnostics"] == []


def test_leave_one_pair_out_identifies_influential_cycle_without_rejecting_it():
    rng = np.random.default_rng(7142026)
    pair_ids = tuple(f"PAIR-{index + 1}" for index in range(8))
    data = {
        "schema": MODEL.SCHEMA,
        "campaign_id": "TR24-CROSS-FRAME-INFLUENCE-TEST",
        "local_campaign": _campaign("LOCAL-INFLUENCE", MODEL.LOCAL_FRAME, "P1", (1, 2, 3), pair_ids),
        "portal_global_campaign": _campaign("PORTAL-INFLUENCE", MODEL.PORTAL_FRAME, "P1", (3, 2, 1), pair_ids),
        "pairing": {
            "pairing_method": "SYNCHRONIZED_REACQUISITION",
            "approved_protocol_reference": "test-protocol/influence#rev-1",
            "protocol_approval_evidence_reference": "test-evidence/influence/approval",
            "protocol_approved_by": "synthetic test authority",
            "protocol_approved_at": "2026-12-24T08:00:00Z",
            "first_paired_acquisition_started_at": "2026-12-24T08:30:00Z",
            "pairing_evidence_reference": "test-evidence/influence/pairing",
            "paired_round_independence_evidence_reference": "test-evidence/influence/independence",
        },
    }
    observations = rng.normal(scale=0.2, size=(8, 6))
    observations[-1] += 25.0
    for index in range(8):
        data["local_campaign"]["survey_rounds"][index]["points"]["P1"] = observations[index, :3].tolist()
        data["portal_global_campaign"]["survey_rounds"][index]["points"]["P1"] = observations[index, 3:].tolist()
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    sensitivity = candidate["leave_one_pair_out_sensitivity"]
    assert sensitivity["most_influential_pair_id_joint_covariance"] == "PAIR-8"
    assert sensitivity["most_influential_pair_id_cross_frame_covariance"] == "PAIR-8"
    assert sensitivity["maximum_joint_covariance_relative_frobenius_change"] > 0.0
    assert sensitivity["maximum_cross_frame_covariance_relative_frobenius_change"] > 0.0
    assert sensitivity["interpretation"] == "DESCRIPTIVE_ONLY_NO_OUTLIER_REJECTION"
    assert "PAIR-8" in candidate["pair_ids"]


def test_leave_one_pair_out_relative_change_is_undefined_for_zero_covariance():
    data = _input()
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            record["points"]["P1"] = [1.0, 2.0, 3.0]
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    sensitivity = candidate["leave_one_pair_out_sensitivity"]
    assert sensitivity["status"] == "LEAVE_ONE_OUT_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert sensitivity["maximum_joint_covariance_relative_frobenius_change"] is None
    assert sensitivity["maximum_cross_frame_covariance_relative_frobenius_change"] is None
    assert sensitivity["most_influential_pair_id_joint_covariance"] is None
    assert sensitivity["most_influential_pair_id_cross_frame_covariance"] is None
    assert all(entry["joint_covariance_relative_frobenius_change"] is None for entry in sensitivity["pair_diagnostics"])



def test_sample_count_prefix_sensitivity_reports_each_acquisition_prefix():
    data = _input()
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    sensitivity = candidate["sample_count_sensitivity"]
    assert sensitivity["status"] == "PREFIX_SAMPLE_COUNT_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert sensitivity["available"] is True
    assert sensitivity["full_pair_count"] == 4
    assert [item["paired_round_count"] for item in sensitivity["prefix_diagnostics"]] == [2, 3, 4]
    assert sensitivity["prefix_diagnostics"][0]["included_pair_ids"] == ["P1", "P2"]
    assert sensitivity["prefix_diagnostics"][-1]["joint_covariance_frobenius_change_vs_full_mm2"] == pytest.approx(0.0)
    assert sensitivity["prefix_diagnostics"][-1]["cross_frame_covariance_frobenius_change_vs_full_mm2"] == pytest.approx(0.0)
    assert sensitivity["interpretation"] == "DESCRIPTIVE_ONLY_NOT_A_CONVERGENCE_CERTIFICATE"


def test_sample_count_prefix_sensitivity_is_independent_of_json_array_order():
    data = _input()
    expected = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["sample_count_sensitivity"]
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        campaign["survey_rounds"].reverse()
    actual = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["sample_count_sensitivity"]
    assert actual == expected


def test_sample_count_prefix_sensitivity_unavailable_with_two_pairs():
    data = _input()
    retained_pair_ids = {"P1", "P2"}
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        campaign["survey_rounds"] = [
            record for record in campaign["survey_rounds"] if record["pair_id"] in retained_pair_ids
        ]
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    sensitivity = candidate["sample_count_sensitivity"]
    assert sensitivity["status"] == "NOT_COMPUTABLE_SAMPLE_COUNT_SENSITIVITY_REQUIRES_THREE_PAIRS"
    assert sensitivity["available"] is False
    assert sensitivity["prefix_diagnostics"] == []


def test_sample_count_prefix_sensitivity_relative_change_is_undefined_for_zero_covariance():
    data = _input()
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            record["points"]["P1"] = [1.0, 2.0, 3.0]
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    sensitivity = candidate["sample_count_sensitivity"]
    assert sensitivity["available"] is True
    assert all(item["joint_covariance_relative_frobenius_change_vs_full"] is None for item in sensitivity["prefix_diagnostics"])
    assert all(item["cross_frame_covariance_relative_frobenius_change_vs_full"] is None for item in sensitivity["prefix_diagnostics"])


def _bootstrap_config():
    return {
        "enabled": True,
        "replicate_count": 400,
        "random_seed": 20261224,
        "confidence_level": 0.95,
        "resampling_unit": "COMPLETE_PAIRED_ROUND",
        "exchangeability_review_approved": True,
        "exchangeability_approval_evidence_reference": "evidence/bootstrap/exchangeability-review",
    }


def _six_pair_bootstrap_input():
    data = _input()
    pair_ids = tuple(f"P{index}" for index in range(1, 7))
    data["local_campaign"] = _campaign("LOCAL-BOOTSTRAP", MODEL.LOCAL_FRAME, "P1", (1, 2, 3), pair_ids)
    data["portal_global_campaign"] = _campaign("PORTAL-BOOTSTRAP", MODEL.PORTAL_FRAME, "P1", (3, 2, 1), pair_ids)
    observations = np.random.default_rng(4122026).normal(loc=0.0, scale=2.0, size=(6, 6))
    for index, pair_id in enumerate(pair_ids):
        local_round = next(item for item in data["local_campaign"]["survey_rounds"] if item["pair_id"] == pair_id)
        portal_round = next(item for item in data["portal_global_campaign"]["survey_rounds"] if item["pair_id"] == pair_id)
        local_round["points"]["P1"] = observations[index, :3].tolist()
        portal_round["points"]["P1"] = observations[index, 3:].tolist()
    data["portal_global_campaign"]["survey_rounds"].reverse()
    data["bootstrap"] = _bootstrap_config()
    return data, observations


def test_bootstrap_cross_covariance_resamples_complete_paired_rows_reproducibly():
    data, observations = _six_pair_bootstrap_input()
    first = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["bootstrap_cross_frame_covariance_uncertainty"]
    second = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["bootstrap_cross_frame_covariance_uncertainty"]
    assert first == second
    assert first["status"] == "PAIRED_ROW_BOOTSTRAP_PERCENTILE_INTERVALS_AVAILABLE_REVIEW_REQUIRED"
    assert first["available"] is True
    assert first["resampling_unit"] == "COMPLETE_PAIRED_ROUND"
    assert first["replicate_count"] == 400
    assert first["confidence_level"] == pytest.approx(0.95)
    assert first["interval_scope"] == "ENTRYWISE_NOT_SIMULTANEOUS"
    assert first["exchangeability_approval_evidence_reference"] == "evidence/bootstrap/exchangeability-review"
    assert first["interpretation"].startswith("DESCRIPTIVE_VALIDATION_ONLY")

    expected_samples = []
    expected_distinct_counts = []
    expected_joint_ranks = []
    rng = np.random.default_rng(data["bootstrap"]["random_seed"])
    for _ in range(data["bootstrap"]["replicate_count"]):
        sampled_indices = rng.integers(0, len(observations), size=len(observations))
        sampled = observations[sampled_indices]
        centered = sampled - sampled.mean(axis=0)
        expected_samples.append(centered[:, :3].T @ centered[:, 3:] / (len(observations) - 1))
        expected_distinct_counts.append(len(np.unique(sampled_indices)))
        expected_joint_ranks.append(np.linalg.matrix_rank(centered))
    expected_samples = np.asarray(expected_samples)
    expected_distinct_counts = np.asarray(expected_distinct_counts)
    expected_joint_ranks = np.asarray(expected_joint_ranks)
    alpha = 1.0 - data["bootstrap"]["confidence_level"]
    assert np.asarray(first["lower_percentile_bound_mm2"]) == pytest.approx(
        np.quantile(expected_samples, alpha / 2.0, axis=0, method="linear")
    )
    assert np.asarray(first["upper_percentile_bound_mm2"]) == pytest.approx(
        np.quantile(expected_samples, 1.0 - alpha / 2.0, axis=0, method="linear")
    )
    expected_point = np.cov(observations, rowvar=False, ddof=1)[:3, 3:]
    assert np.asarray(first["point_estimate_mm2"]) == pytest.approx(expected_point)
    expected_lower = np.quantile(expected_samples, alpha / 2.0, axis=0, method="linear")
    expected_upper = np.quantile(expected_samples, 1.0 - alpha / 2.0, axis=0, method="linear")
    expected_width = expected_upper - expected_lower
    assert np.asarray(first["interval_width_mm2"]) == pytest.approx(expected_width)
    assert first["zero_width_interval_entry_count"] == int(np.count_nonzero(expected_width == 0.0))
    assert first["maximum_interval_width_mm2"] == pytest.approx(float(np.max(expected_width)))
    assert first["distinct_pair_count_in_resamples_minimum"] == int(np.min(expected_distinct_counts))
    assert first["distinct_pair_count_in_resamples_median"] == pytest.approx(float(np.median(expected_distinct_counts)))
    expected_degenerate_count = int(np.count_nonzero(expected_distinct_counts < 2))
    assert first["single_unique_pair_resample_count"] == expected_degenerate_count
    assert first["single_unique_pair_resample_fraction"] == pytest.approx(expected_degenerate_count / 400)
    assert first["bootstrap_resample_diversity_status"] == (
        "SINGLE_UNIQUE_PAIR_RESAMPLES_PRESENT_REVIEW_REQUIRED"
        if expected_degenerate_count
        else "NO_SINGLE_UNIQUE_PAIR_RESAMPLES_OBSERVED_REVIEW_REQUIRED"
    )
    original_rank = int(np.linalg.matrix_rank(observations - observations.mean(axis=0)))
    expected_rank_reduced_count = int(np.count_nonzero(expected_joint_ranks < original_rank))
    assert first["full_sample_centered_observation_matrix_rank"] == original_rank
    assert first["bootstrap_centered_observation_matrix_rank_minimum"] == int(np.min(expected_joint_ranks))
    assert first["bootstrap_centered_observation_matrix_rank_median"] == pytest.approx(float(np.median(expected_joint_ranks)))
    assert first["bootstrap_centered_observation_matrix_rank_maximum"] == int(np.max(expected_joint_ranks))
    assert first["bootstrap_replicate_count_with_rank_below_full_sample"] == expected_rank_reduced_count
    assert first["bootstrap_replicate_fraction_with_rank_below_full_sample"] == pytest.approx(expected_rank_reduced_count / 400)
    assert first["zero_rank_bootstrap_replicate_count"] == int(np.count_nonzero(expected_joint_ranks == 0))
    assert first["bootstrap_rank_stability_status"] == (
        "RANK_REDUCTION_IN_BOOTSTRAP_REPLICATES_REVIEW_REQUIRED"
        if expected_rank_reduced_count
        else "NO_RANK_REDUCTION_OBSERVED_IN_BOOTSTRAP_REPLICATES_REVIEW_REQUIRED"
    )


def test_bootstrap_is_not_requested_or_run_by_default():
    candidate = MODEL.estimate_paired_cross_frame_repeatability(_input())["candidate"]
    bootstrap = candidate["bootstrap_cross_frame_covariance_uncertainty"]
    assert bootstrap["status"] == "NOT_REQUESTED"
    assert bootstrap["available"] is False
    assert bootstrap["confidence_intervals"] is None

    data, _ = _six_pair_bootstrap_input()
    data["bootstrap"]["enabled"] = False
    disabled = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["bootstrap_cross_frame_covariance_uncertainty"]
    assert disabled["status"] == "DISABLED_BY_CONFIGURATION"
    assert disabled["available"] is False


def test_bootstrap_requires_explicit_exchangeability_review_and_evidence():
    data, _ = _six_pair_bootstrap_input()
    data["bootstrap"]["exchangeability_review_approved"] = False
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["status"] == "CANDIDATE_COMPUTED"
    bootstrap = result["candidate"]["bootstrap_cross_frame_covariance_uncertainty"]
    assert bootstrap["status"] == "BLOCKED_INVALID_BOOTSTRAP_CONFIGURATION"
    assert "BOOTSTRAP_EXCHANGEABILITY_REVIEW_NOT_APPROVED" in bootstrap["issues"]
    assert bootstrap["confidence_intervals"] is None

    data, _ = _six_pair_bootstrap_input()
    data["bootstrap"]["exchangeability_approval_evidence_reference"] = None
    bootstrap = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["bootstrap_cross_frame_covariance_uncertainty"]
    assert "BOOTSTRAP_EXCHANGEABILITY_APPROVAL_EVIDENCE_REFERENCE_REQUIRED" in bootstrap["issues"]


def test_bootstrap_requires_five_complete_pairs_as_analysis_guardrail():
    data = _input()
    data["bootstrap"] = _bootstrap_config()
    bootstrap = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["bootstrap_cross_frame_covariance_uncertainty"]
    assert bootstrap["status"] == "NOT_COMPUTABLE_REQUIRES_AT_LEAST_FIVE_COMPLETE_PAIRS"
    assert bootstrap["paired_round_count"] == 4
    assert bootstrap["minimum_pair_count_is_analysis_guardrail_not_acceptance_criterion"] is True


def test_bootstrap_rank_diagnostics_resource_guard_blocks_expensive_svd_work():
    observations = np.zeros((400, 400), dtype=float)
    result = MODEL._bootstrap_cross_frame_covariance(
        observations,
        200,
        {
            **_bootstrap_config(),
            "replicate_count": 200,
        },
        "test-evidence/independent-cycles",
        [f"local:{index}" for index in range(200)],
        [f"portal:{index}" for index in range(200)],
    )
    assert result["status"] == "BLOCKED_BOOTSTRAP_RANK_DIAGNOSTIC_RESOURCE_LIMIT"
    assert result["available"] is False
    assert result["rank_diagnostic_work_unit_estimate"] > result["maximum_rank_diagnostic_work_unit_estimate"]
    assert result["confidence_intervals"] is None


def _add_acquisition_context(data):
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        frame = campaign["survey_rounds"][0]["conditions"]["coordinate_frame"]
        for record in campaign["survey_rounds"]:
            sequence = record["acquisition_sequence"]
            context = {
                "ambient_temperature_c": 20.0 + 2.0 * (sequence - 1),
                "relative_humidity_percent": 40.0 + 5.0 * (sequence - 1),
                "ambient_pressure_kpa": 100.0 + 0.1 * (sequence - 1),
                "instrument_temperature_c": 23.0 + 0.5 * (sequence - 1),
                "environmental_sensor_reference": f"sensor-register/{frame}/ENV-01",
                "environmental_evidence_reference": f"environment-log/{frame}/pair-{sequence}",
                "environmental_recorded_at": f"2026-12-24T08:{30 + sequence:02d}:00Z",
                "setup_state_id": "SETUP-A" if sequence <= 2 else "SETUP-B",
                "mounting_state_id": "MOUNT-1" if sequence <= 3 else "MOUNT-2",
                "setup_state_evidence_reference": f"setup-log/{frame}/pair-{sequence}",
                "intervention_since_previous_pair": sequence == 3,
            }
            if sequence == 3:
                context["intervention_evidence_reference"] = f"evidence/{frame}/setup-change-pair-3"
            if frame == MODEL.PORTAL_FRAME:
                context["ambient_temperature_c"] += 1.0
                context["ambient_pressure_kpa"] += 0.2
                context["instrument_temperature_c"] += 0.25
            record["acquisition_context"] = context
    return data


def test_acquisition_context_reports_environment_associations_and_setup_transitions():
    data = _add_acquisition_context(_input())
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    diagnostics = candidate["acquisition_context_sensitivity"]
    assert diagnostics["status"] == "ACQUISITION_CONTEXT_DIAGNOSTICS_AVAILABLE_REVIEW_REQUIRED"
    assert diagnostics["available"] is True
    local = diagnostics["campaign_summaries"]["local"]
    temperature = local["environmental_parameter_coverage"]["ambient_temperature_c"]
    assert temperature["recorded_pair_count"] == 4
    assert temperature["coverage_fraction"] == 1.0
    assert temperature["minimum"] == pytest.approx(20.0)
    assert temperature["maximum"] == pytest.approx(26.0)

    association = next(
        item for item in diagnostics["coordinate_environment_associations"]
        if item["campaign"] == "local"
        and item["context_parameter"] == "ambient_temperature_c"
        and item["coordinate_parameter"] == "local:P1:X"
    )
    assert association["status"] == "DESCRIPTIVE_ASSOCIATION_REVIEW_REQUIRED"
    assert association["pearson_correlation"] == pytest.approx(1.0)
    assert association["linear_slope_mm_per_context_unit"] == pytest.approx(0.5)
    assert association["linear_fit_r_squared"] == pytest.approx(1.0)

    assert local["declared_intervention_count"] == 1
    assert local["declared_interventions"][0]["pair_id"] == "P3"
    setup_transition = local["setup_state_transitions"][0]
    assert setup_transition["pair_id"] == "P3"
    assert setup_transition["previous_state_id"] == "SETUP-A"
    assert setup_transition["new_state_id"] == "SETUP-B"
    assert setup_transition["intervention_declared"] is True
    mount_transition = local["mounting_state_transitions"][0]
    assert mount_transition["pair_id"] == "P4"
    assert mount_transition["intervention_declared"] is False
    assert local["mounting_state_transitions_without_declared_intervention_count"] == 1
    assert local["setup_state_transitions_without_declared_intervention_count"] == 0
    assert any(
        item["campaign"] == "local" and item["state_field"] == "setup_state_id" and item["state_id"] == "SETUP-B"
        for item in diagnostics["setup_state_group_summaries"]
    )
    paired_temperature = diagnostics["paired_environment_differences"]["ambient_temperature_c"]
    assert paired_temperature["paired_record_count"] == 4
    assert paired_temperature["local_minus_portal_mean"] == pytest.approx(-1.0)
    assert "NO_TEMPERATURE_CORRECTION" in diagnostics["interpretation"]



def test_environmental_context_residual_covariance_sensitivity_uses_same_complete_pairs():
    data = _add_acquisition_context(_eight_pair_change_point_input())
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            sequence = record["acquisition_sequence"]
            value = sequence - 1
            base = 0.25 * ((-1) ** sequence)
            if campaign["campaign_id"].startswith("LOCAL"):
                record["points"]["P1"][0] = 1.7 * value + base
            else:
                record["points"]["P1"][0] = 100.0 + 1.1 * value - base
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]
    local_temperature = next(
        item for item in diagnostics["environmental_covariance_sensitivity"]
        if item["campaign"] == "local" and item["context_parameter"] == "ambient_temperature_c"
    )
    assert local_temperature["status"] == "LINEAR_CONTEXT_COVARIANCE_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert local_temperature["paired_observation_count"] == 8
    assert local_temperature["context_distinct_value_count"] == 8
    assert local_temperature["residual_degrees_of_freedom"] == 6
    coordinate_fit = next(
        item for item in local_temperature["coordinate_linear_fit_r_squared"]
        if item["parameter"] == "local:P1:X"
    )
    assert coordinate_fit["r_squared"] > 0.95
    comparison = local_temperature["covariance_comparison"]
    assert comparison["joint_covariance_frobenius_change_mm2"] > 0.0
    assert comparison["cross_frame_covariance_frobenius_change_mm2"] > 0.0
    assert comparison["cross_frame_covariance_relative_frobenius_change"] > 0.25
    assert "NOT_A_PHYSICAL_CORRECTION" in local_temperature["interpretation"]


def test_configuration_state_covariance_sensitivity_compares_pooled_within_state_matrix():
    data = _add_acquisition_context(_eight_pair_change_point_input())
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        frame = campaign["survey_rounds"][0]["conditions"]["coordinate_frame"]
        for record in campaign["survey_rounds"]:
            sequence = record["acquisition_sequence"]
            context = record["acquisition_context"]
            context["setup_state_id"] = "SETUP-A" if sequence <= 4 else "SETUP-B"
            context["setup_state_evidence_reference"] = f"setup-log/{frame}/pair-{sequence}"
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]
    local_setup = next(
        item for item in diagnostics["configuration_state_covariance_sensitivity"]
        if item["campaign"] == "local" and item["state_field"] == "setup_state_id"
    )
    assert local_setup["status"] == "WITHIN_STATE_COVARIANCE_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert local_setup["paired_observation_count"] == 8
    assert local_setup["state_count"] == 2
    assert local_setup["state_group_sizes"] == {"SETUP-A": 4, "SETUP-B": 4}
    assert local_setup["residual_degrees_of_freedom"] == 6
    assert local_setup["covariance_comparison"]["joint_covariance_frobenius_change_mm2"] > 0.0
    assert local_setup["covariance_comparison"]["cross_frame_covariance_frobenius_change_mm2"] > 0.0
    assert "NOT_A_CORRECTION" in local_setup["interpretation"]


def test_context_covariance_sensitivity_requires_six_pairs_and_three_context_values():
    data = _add_acquisition_context(_input())
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]
    temperature = next(
        item for item in diagnostics["environmental_covariance_sensitivity"]
        if item["campaign"] == "local" and item["context_parameter"] == "ambient_temperature_c"
    )
    assert temperature["status"] == "NOT_COMPUTABLE_REQUIRES_SIX_PAIRS_AND_THREE_DISTINCT_CONTEXT_VALUES"
    assert temperature["paired_observation_count"] == 4
    assert temperature["covariance_comparison"] is None
    setup = next(
        item for item in diagnostics["configuration_state_covariance_sensitivity"]
        if item["campaign"] == "local" and item["state_field"] == "setup_state_id"
    )
    assert setup["status"] == "NOT_COMPUTABLE_REQUIRES_SIX_PAIRS_AND_TWO_STATES_WITH_TWO_PAIRS_EACH"


def test_constant_environmental_context_does_not_create_covariance_sensitivity():
    data = _add_acquisition_context(_eight_pair_change_point_input())
    for record in data["local_campaign"]["survey_rounds"]:
        record["acquisition_context"]["ambient_temperature_c"] = 24.0
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]
    temperature = next(
        item for item in diagnostics["environmental_covariance_sensitivity"]
        if item["campaign"] == "local" and item["context_parameter"] == "ambient_temperature_c"
    )
    assert temperature["context_distinct_value_count"] == 1
    assert temperature["status"] == "NOT_COMPUTABLE_REQUIRES_SIX_PAIRS_AND_THREE_DISTINCT_CONTEXT_VALUES"
    assert temperature["covariance_comparison"] is None



def _combined_context_input(pair_count=24):
    pair_ids = tuple(f"P{index + 1}" for index in range(pair_count))
    data = _input()
    data["local_campaign"] = _campaign("LOCAL-COMBINED", MODEL.LOCAL_FRAME, "P1", (0.0, 0.0, 0.0), pair_ids)
    data["portal_global_campaign"] = _campaign("PORTAL-COMBINED", MODEL.PORTAL_FRAME, "P1", (0.0, 0.0, 0.0), tuple(reversed(pair_ids)))
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            record["acquisition_sequence"] = int(record["pair_id"][1:])
    for index, pair_id in enumerate(pair_ids):
        t = float(index)
        env = {
            "local": {
                "ambient_temperature_c": 22.0 + np.sin(2.0 * np.pi * t / 7.0) + 0.15 * np.cos(2.0 * np.pi * t / 5.0),
                "relative_humidity_percent": 48.0 + 4.0 * np.sin(2.0 * np.pi * t / 5.0 + 0.3),
                "ambient_pressure_kpa": 100.0 + 0.25 * np.cos(2.0 * np.pi * t / 9.0 + 0.5),
                "instrument_temperature_c": 24.0 + 0.5 * np.sin(2.0 * np.pi * t / 6.0 + 0.7),
            },
            "portal_global": {
                "ambient_temperature_c": 23.0 + np.cos(2.0 * np.pi * t / 8.0 + 0.2),
                "relative_humidity_percent": 51.0 + 3.0 * np.cos(2.0 * np.pi * t / 7.0 + 0.6),
                "ambient_pressure_kpa": 100.4 + 0.2 * np.sin(2.0 * np.pi * t / 10.0 + 0.4),
                "instrument_temperature_c": 25.0 + 0.4 * np.cos(2.0 * np.pi * t / 5.5 + 0.8),
            },
        }
        state_local = "SETUP-A" if index < 12 else "SETUP-B"
        mount_local = "MOUNT-1" if index % 4 < 2 else "MOUNT-2"
        state_portal = f"PORTAL-SETUP-{index % 3}"
        mount_portal = "PORTAL-MOUNT-A" if index % 5 < 3 else "PORTAL-MOUNT-B"
        for frame_label, campaign, frame in (
            ("local", data["local_campaign"], MODEL.LOCAL_FRAME),
            ("portal_global", data["portal_global_campaign"], MODEL.PORTAL_FRAME),
        ):
            record = next(item for item in campaign["survey_rounds"] if item["pair_id"] == pair_id)
            sequence = index + 1
            context = {
                **env[frame_label],
                "environmental_sensor_reference": f"sensor-register/{frame}/ENV-01",
                "environmental_evidence_reference": f"environment-log/{frame}/pair-{sequence}",
                "environmental_recorded_at": f"2026-12-24T09:{sequence:02d}:00Z",
                "setup_state_id": state_local if frame_label == "local" else state_portal,
                "mounting_state_id": mount_local if frame_label == "local" else mount_portal,
                "setup_state_evidence_reference": f"setup-log/{frame}/pair-{sequence}",
                "intervention_since_previous_pair": (
                    sequence in {5, 13, 21} if frame_label == "local" else sequence in {8, 16, 24}
                ),
            }
            if context["intervention_since_previous_pair"]:
                context["intervention_evidence_reference"] = f"intervention-log/{frame}/pair-{sequence}"
            record["acquisition_context"] = context
            # Context and state effects enter the coordinates alongside
            # repeatability noise; no synthetic result is treated as field data.
            values = list(env[frame_label].values())
            setup_effect = 1.2 if context["setup_state_id"] != sorted({state_local, state_portal})[0] else 0.0
            noise = np.asarray([
                0.08 * np.sin(1.7 * t + 0.2),
                0.06 * np.cos(1.3 * t + 0.5),
                0.05 * np.sin(2.1 * t + 0.8),
            ])
            xyz = np.asarray([10.0, 20.0, 30.0]) + 0.12 * np.asarray(values[:3]) + setup_effect + noise
            if frame_label == "portal_global":
                xyz += np.asarray([80.0, 150.0, 170.0])
            record["points"]["P1"] = xyz.tolist()
    return data


def test_combined_condition_covariance_sensitivity_fits_joint_additive_context_model():
    data = _combined_context_input()
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    assert diagnostics["status"] == "COMBINED_CONDITION_COVARIANCE_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert diagnostics["available"] is True
    assert diagnostics["paired_round_count"] == 24
    assert diagnostics["design_rank"] == diagnostics["design_column_count_including_intercept"]
    assert diagnostics["residual_degrees_of_freedom"] >= 3
    assert "local:ambient_temperature_c" in diagnostics["predictor_names"]
    assert "portal_global:instrument_temperature_c" in diagnostics["predictor_names"]
    assert any(name.startswith("local:setup_state_id=") for name in diagnostics["predictor_names"])
    assert any(name.startswith("portal_global:mounting_state_id=") for name in diagnostics["predictor_names"])
    assert "local:declared_intervention_boundary" in diagnostics["predictor_names"]
    assert diagnostics["covariance_comparison"]["joint_covariance_frobenius_change_mm2"] > 0.0
    assert diagnostics["covariance_comparison"]["cross_frame_covariance_frobenius_change_mm2"] > 0.0
    residual_covariance = np.asarray(diagnostics["residual_covariance_mm2"])
    assert np.linalg.eigvalsh(residual_covariance).min() >= -1e-10
    assert diagnostics["interaction_terms_included"] is False
    assert "NO_CAUSAL_CLAIM" in diagnostics["interpretation"]



def test_combined_model_residual_diagnostics_expose_scale_nonlinearity_and_interaction_screens():
    data = _combined_context_input()
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    residuals = combined["residual_diagnostics"]
    assert residuals["status"] == "COMBINED_MODEL_RESIDUAL_DIAGNOSTICS_AVAILABLE_REVIEW_REQUIRED"
    hetero = residuals["heteroscedasticity_screen"]
    assert hetero["status"] == "RESIDUAL_SCALE_ASSOCIATION_SCREEN_AVAILABLE_REVIEW_REQUIRED"
    assert len(hetero["coordinate_abs_residual_vs_fitted"]) == 6
    assert len(hetero["predictor_abs_residual_associations"]) >= 8
    assert "NO_HETEROSCEDASTICITY_TEST" in hetero["interpretation"]
    nonlinear = residuals["nonlinearity_screen"]
    assert nonlinear["status"] == "QUADRATIC_NONLINEARITY_SCREEN_AVAILABLE_REVIEW_REQUIRED"
    assert nonlinear["available_candidate_count"] > 0
    assert any(item["predictor"] == "local:ambient_temperature_c" for item in nonlinear["candidates"])
    interaction = residuals["interaction_screen"]
    assert interaction["status"] == "INTERACTION_SCREEN_AVAILABLE_REVIEW_REQUIRED"
    assert interaction["available_candidate_count"] > 0
    assert any(
        item["interaction"] == "local:ambient_temperature_c×local:setup_state_id=SETUP-B"
        for item in interaction["candidates"]
    )
    assert "NO_PASS_FAIL_THRESHOLDS" in residuals["interpretation"]



def test_blocked_holdout_validation_uses_chronological_suffix_and_training_only_features():
    data = _combined_context_input(32)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    holdout = combined["blocked_holdout_validation"]
    assert holdout["status"] == "CHRONOLOGICAL_HOLDOUT_PREDICTION_AVAILABLE_REVIEW_REQUIRED"
    assert holdout["available"] is True
    assert holdout["training_pair_count"] == 24
    assert holdout["holdout_pair_count"] == 8
    assert holdout["training_pair_ids"] == [f"P{index}" for index in range(1, 25)]
    assert holdout["holdout_pair_ids"] == [f"P{index}" for index in range(25, 33)]
    assert holdout["training_design_rank"] == holdout["training_design_column_count"]
    assert holdout["training_residual_degrees_of_freedom"] >= 3
    assert len(holdout["coordinate_metrics"]) == 6
    assert len(holdout["pair_predictions"]) == 8
    assert len(holdout["holdout_cross_frame_residual_covariance_mm2"]) == 3
    assert holdout["holdout_cross_frame_residual_covariance_rank"] <= 3
    assert holdout["pooled_metrics"]["rmse_mm"] >= 0.0
    assert holdout["pooled_metrics"]["training_mean_baseline_rmse_mm"] >= 0.0
    temperature = next(
        item for item in holdout["predictor_coverage"]
        if item["candidate_predictor"] == "local:ambient_temperature_c"
    )
    train_temperatures = np.asarray([
        next(item for item in data["local_campaign"]["survey_rounds"] if item["pair_id"] == f"P{index}")["acquisition_context"]["ambient_temperature_c"]
        for index in range(1, 25)
    ])
    assert temperature["training_mean"] == pytest.approx(float(train_temperatures.mean()))
    assert temperature["training_scale"] == pytest.approx(float(train_temperatures.std()))
    assert temperature["training_minimum"] == pytest.approx(float(train_temperatures.min()))
    assert temperature["training_maximum"] == pytest.approx(float(train_temperatures.max()))
    assert temperature["holdout_values_outside_training_range_count"] >= 0


def test_blocked_holdout_predictions_do_not_leak_holdout_coordinates_into_fit():
    data = _combined_context_input(32)
    original = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["blocked_holdout_validation"]
    perturbed_data = copy.deepcopy(data)
    for campaign in (perturbed_data["local_campaign"], perturbed_data["portal_global_campaign"]):
        record = next(item for item in campaign["survey_rounds"] if item["pair_id"] == "P32")
        record["points"]["P1"] = [value + shift for value, shift in zip(record["points"]["P1"], (100.0, -80.0, 60.0))]
    perturbed = MODEL.estimate_paired_cross_frame_repeatability(perturbed_data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["blocked_holdout_validation"]
    original_predictions = {item["pair_id"]: item["predicted_mm"] for item in original["pair_predictions"]}
    perturbed_predictions = {item["pair_id"]: item["predicted_mm"] for item in perturbed["pair_predictions"]}
    for pair_id in original_predictions:
        assert np.allclose(original_predictions[pair_id], perturbed_predictions[pair_id], rtol=0.0, atol=1e-10)
    assert perturbed["pooled_metrics"]["rmse_mm"] > original["pooled_metrics"]["rmse_mm"]


def test_blocked_holdout_validation_refuses_unseen_holdout_state():
    data = _combined_context_input(32)
    record = next(item for item in data["local_campaign"]["survey_rounds"] if item["pair_id"] == "P32")
    record["acquisition_context"]["setup_state_id"] = "UNSEEN-SETUP"
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    holdout = combined["blocked_holdout_validation"]
    assert holdout["status"] == "NOT_COMPUTABLE_UNSEEN_HOLDOUT_CONFIGURATION_STATE"
    assert holdout["available"] is False
    assert holdout["unseen_holdout_states"]["local:setup_state_id"] == ["UNSEEN-SETUP"]


def test_blocked_holdout_validation_reports_training_degrees_of_freedom_limit():
    data = _combined_context_input(24)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    holdout = combined["blocked_holdout_validation"]
    assert holdout["status"] == "NOT_COMPUTABLE_INSUFFICIENT_TRAINING_RESIDUAL_DEGREES_OF_FREEDOM"
    assert holdout["training_pair_count"] == 18
    assert holdout["holdout_pair_count"] == 6
    assert holdout["training_residual_degrees_of_freedom"] == 1
    assert holdout["available"] is False




def test_combined_model_pair_influence_reports_complete_pair_omission_diagnostics():
    data = _combined_context_input(32)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    influence = combined["pair_influence_diagnostics"]
    assert influence["status"] == "COMBINED_MODEL_PAIR_INFLUENCE_AVAILABLE_REVIEW_REQUIRED"
    assert influence["available"] is True
    assert influence["paired_round_count"] == 32
    assert influence["available_pair_omission_count"] == 32
    assert influence["unavailable_pair_omission_count"] == 0
    assert influence["maximum_leverage"] is not None
    assert influence["maximum_generalized_cook_distance_pair_id"] in {f"P{index}" for index in range(1, 33)}
    assert influence["maximum_relative_coefficient_change_pair_id"] in {f"P{index}" for index in range(1, 33)}
    assert influence["maximum_cross_frame_residual_covariance_change_pair_id"] in {f"P{index}" for index in range(1, 33)}
    assert len(influence["pair_diagnostics"]) == 32
    row = next(item for item in influence["pair_diagnostics"] if item["pair_id"] == "P14")
    assert row["status"] == "PAIR_OMISSION_INFLUENCE_AVAILABLE_REVIEW_REQUIRED"
    assert 0.0 <= row["leverage"] < 1.0
    assert row["generalized_cook_distance"] >= 0.0
    assert row["relative_coefficient_frobenius_change"] >= 0.0
    assert row["residual_covariance_change"]["cross_frame_covariance_relative_frobenius_change"] >= 0.0
    assert "NO_AUTOMATIC_OUTLIER_LABEL" in influence["interpretation"]
    # Omission diagnostics do not replace the primary full-pair residual covariance.
    assert combined["available"] is True
    assert len(combined["residual_covariance_mm2"]) == 6


def test_combined_model_pair_influence_moves_to_a_synthetic_influential_pair():
    baseline_data = _combined_context_input(32)
    baseline = MODEL.estimate_paired_cross_frame_repeatability(baseline_data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["pair_influence_diagnostics"]
    assert baseline["maximum_cross_frame_residual_covariance_change_pair_id"] != "P14"

    perturbed_data = copy.deepcopy(baseline_data)
    for campaign, shifts in (
        (perturbed_data["local_campaign"], (5.0, -3.0, 2.0)),
        (perturbed_data["portal_global_campaign"], (-4.0, 2.0, -1.0)),
    ):
        record = next(item for item in campaign["survey_rounds"] if item["pair_id"] == "P14")
        record["points"]["P1"] = [value + shift for value, shift in zip(record["points"]["P1"], shifts)]
    perturbed = MODEL.estimate_paired_cross_frame_repeatability(perturbed_data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["pair_influence_diagnostics"]
    assert perturbed["maximum_cross_frame_residual_covariance_change_pair_id"] == "P14"
    p14 = next(item for item in perturbed["pair_diagnostics"] if item["pair_id"] == "P14")
    assert p14["residual_covariance_change"]["cross_frame_covariance_relative_frobenius_change"] > 0.5
    assert p14["maximum_retained_pair_fitted_value_shift_mm"] > 0.5



def test_robust_regression_sensitivity_reports_huber_and_ransac_availability_limits():
    data = _combined_context_input(32)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    robust = combined["robust_regression_sensitivity"]
    assert robust["status"] == "ROBUST_REGRESSION_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    assert robust["available"] is True
    assert robust["paired_round_count"] == 32
    assert robust["huber"]["status"] == "HUBER_FIT_AVAILABLE_REVIEW_REQUIRED"
    assert robust["huber"]["converged"] is True
    assert robust["huber"]["iteration_count"] <= 100
    assert len(robust["huber"]["pair_weights"]) == 32
    assert all(0.0 < item["weight"] <= 1.0 for item in robust["huber"]["pair_weights"])
    assert robust["huber"]["all_pair_pooled_rmse_mm"] >= 0.0
    assert robust["huber"]["unit_weight_pair_pooled_rmse_mm"] is not None
    assert robust["ransac"]["status"] == "NOT_COMPUTABLE_REQUIRES_AT_LEAST_TWO_MINIMUM_SIZE_SUBSETS"
    assert robust["ransac"]["minimum_total_pair_count"] == 40
    assert combined["available"] is True
    assert "NO_AUTOMATIC_OUTLIER_CLASSIFICATION" in robust["interpretation"]


def test_ransac_consensus_is_deterministic_and_preserves_all_pairs_when_clean():
    data = _combined_context_input(40)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    robust = combined["robust_regression_sensitivity"]
    ransac = robust["ransac"]
    assert ransac["status"] == "RANSAC_CONSENSUS_REFIT_AVAILABLE_REVIEW_REQUIRED"
    assert ransac["available"] is True
    assert ransac["consensus_pair_count"] == 40
    assert ransac["candidate_non_consensus_pair_ids"] == []
    assert ransac["refitted_model"]["consensus_pair_pooled_rmse_mm"] == pytest.approx(
        ransac["refitted_model"]["all_pair_pooled_rmse_mm"]
    )
    repeated = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["robust_regression_sensitivity"]
    assert repeated == robust


def test_huber_and_ransac_surface_a_synthetic_pair_perturbation_without_replacing_ols():
    clean_data = _combined_context_input(40)
    perturbed_data = copy.deepcopy(clean_data)
    for campaign, shifts in (
        (perturbed_data["local_campaign"], (5.0, -3.0, 2.0)),
        (perturbed_data["portal_global_campaign"], (-4.0, 2.0, -1.0)),
    ):
        record = next(item for item in campaign["survey_rounds"] if item["pair_id"] == "P14")
        record["points"]["P1"] = [value + shift for value, shift in zip(record["points"]["P1"], shifts)]
    clean = MODEL.estimate_paired_cross_frame_repeatability(clean_data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    perturbed = MODEL.estimate_paired_cross_frame_repeatability(perturbed_data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    robust = perturbed["robust_regression_sensitivity"]
    assert "P14" in robust["huber"]["downweighted_pair_ids"]
    p14_weight = next(item["weight"] for item in robust["huber"]["pair_weights"] if item["pair_id"] == "P14")
    assert p14_weight < 0.25
    assert robust["ransac"]["status"] == "RANSAC_CONSENSUS_REFIT_AVAILABLE_REVIEW_REQUIRED"
    assert robust["ransac"]["candidate_non_consensus_pair_ids"] == ["P14"]
    assert robust["ransac"]["consensus_pair_count"] == 39
    refit = robust["ransac"]["refitted_model"]
    assert refit["consensus_pair_pooled_rmse_mm"] < refit["candidate_non_consensus_pair_pooled_rmse_mm"]
    assert robust["ols_reference"]["pooled_rmse_mm"] > clean["robust_regression_sensitivity"]["ols_reference"]["pooled_rmse_mm"]
    assert perturbed["residual_covariance_mm2"] != clean["residual_covariance_mm2"]
    assert "P14" not in perturbed["robust_regression_sensitivity"]["ransac"]["consensus_pair_ids"]
    assert perturbed["available"] is True


def test_rolling_origin_validation_uses_three_expanding_chronological_folds():
    data = _combined_context_input(32)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    rolling = combined["rolling_origin_validation"]
    assert rolling["status"] == "ROLLING_ORIGIN_PREDICTION_AVAILABLE_REVIEW_REQUIRED"
    assert rolling["available"] is True
    assert rolling["fold_count"] == 3
    assert rolling["successful_fold_count"] == 3
    assert [item["training_pair_count"] for item in rolling["folds"]] == [20, 24, 28]
    assert [item["holdout_pair_count"] for item in rolling["folds"]] == [4, 4, 4]
    assert [item["holdout_first_pair_id"] for item in rolling["folds"]] == ["P21", "P25", "P29"]
    assert [item["holdout_last_pair_id"] for item in rolling["folds"]] == ["P24", "P28", "P32"]
    assert all(item["available"] for item in rolling["folds"])
    assert all(item["training_residual_degrees_of_freedom"] >= 3 for item in rolling["folds"])
    assert len(rolling["out_of_fold_pair_predictions"]) == 12
    assert len(rolling["coordinate_metrics"]) == 6
    assert rolling["pooled_metrics"]["rmse_mm"] >= 0.0
    assert rolling["fold_rmse_summary_mm"]["maximum"] >= rolling["fold_rmse_summary_mm"]["minimum"]
    assert len(rolling["out_of_fold_cross_frame_residual_covariance_mm2"]) == 3




def test_rolling_origin_huber_is_out_of_sample_and_ransac_reports_its_training_floor():
    data = _combined_context_input(32)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    rolling = combined["rolling_origin_validation"]
    robust = rolling["robust_prediction_sensitivity"]

    assert robust["huber"]["available"] is True
    assert robust["huber"]["successful_fold_count"] == 3
    assert robust["huber"]["out_of_fold_pair_count"] == 12
    assert robust["huber"]["pooled_metrics"]["rmse_mm"] >= 0.0
    assert robust["ransac"]["available"] is False
    assert robust["ransac"]["successful_fold_count"] == 0
    assert all(
        item["robust_prediction_sensitivity"]["ransac"]["minimum_training_pair_count"] == 40
        for item in rolling["folds"]
    )
    assert all(
        not item["robust_prediction_sensitivity"]["ransac"]["available"]
        for item in rolling["folds"]
    )


def test_rolling_origin_huber_and_ransac_use_only_past_pairs_for_fit_and_consensus():
    data = _combined_context_input(50)
    original = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["rolling_origin_validation"]
    assert original["initial_training_pair_count"] == 40
    assert [item["training_pair_count"] for item in original["folds"]] == [40, 44, 47]
    robust_original = original["robust_prediction_sensitivity"]
    for method_name in ("huber", "ransac"):
        method = robust_original[method_name]
        assert method["available"] is True
        assert method["successful_fold_count"] == 3
        assert method["out_of_fold_pair_count"] == 10
        assert method["pooled_metrics"]["rmse_mm"] >= 0.0
        assert all(
            fold["robust_prediction_sensitivity"][method_name]["available"]
            for fold in original["folds"]
        )

    altered = copy.deepcopy(data)
    for campaign in (altered["local_campaign"], altered["portal_global_campaign"]):
        record = next(item for item in campaign["survey_rounds"] if item["pair_id"] == "P50")
        record["points"]["P1"] = [value + shift for value, shift in zip(record["points"]["P1"], (120.0, -70.0, 55.0))]
    changed = MODEL.estimate_paired_cross_frame_repeatability(altered)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["rolling_origin_validation"]
    for method_name in ("huber", "ransac"):
        original_rows = {
            item["pair_id"]: item for item in robust_original[method_name]["out_of_fold_pair_predictions"]
        }
        changed_rows = {
            item["pair_id"]: item for item in changed["robust_prediction_sensitivity"][method_name]["out_of_fold_pair_predictions"]
        }
        assert np.allclose(original_rows["P50"]["predicted_mm"], changed_rows["P50"]["predicted_mm"], rtol=0.0, atol=1e-10)
        assert not np.allclose(original_rows["P50"]["observed_mm"], changed_rows["P50"]["observed_mm"])

def test_rolling_origin_regime_sensitivity_compares_errors_before_and_after_state_changes():
    data = _combined_context_input(32)
    for record in data["local_campaign"]["survey_rounds"]:
        sequence = int(record["pair_id"][1:])
        context = record["acquisition_context"]
        context["setup_state_id"] = "SETUP-A" if sequence <= 10 or sequence >= 24 else "SETUP-B"
        context["mounting_state_id"] = "MOUNT-FIXED"
    for record in data["portal_global_campaign"]["survey_rounds"]:
        context = record["acquisition_context"]
        context["setup_state_id"] = "PORTAL-FIXED"
        context["mounting_state_id"] = "PORTAL-MOUNT-FIXED"

    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    rolling = combined["rolling_origin_validation"]
    regime = rolling["regime_sensitivity"]
    assert regime["status"] == "ROLLING_ORIGIN_REGIME_ERROR_STRATIFICATION_AVAILABLE_REVIEW_REQUIRED"
    assert regime["predicted_pair_count"] == 12
    local_setup = regime["configuration_state_by_frame"]["local:setup_state_id"]["groups"]
    assert {item["group"]: item["pair_count"] for item in local_setup} == {"SETUP-A": 9, "SETUP-B": 3}
    transition_groups = {
        item["group"]: item for item in regime["configuration_transition_window"]["groups"]
    }
    assert transition_groups["AT_CONFIGURATION_TRANSITION"]["pair_count"] == 1
    assert transition_groups["AT_CONFIGURATION_TRANSITION"]["status"] == "INSUFFICIENT_REPLICATED_HOLDOUT_PAIRS"
    assert transition_groups["AT_CONFIGURATION_TRANSITION"]["rmse_mm"] is None
    assert transition_groups["ONE_TO_TWO_PAIRS_AFTER_CONFIGURATION_TRANSITION"]["pair_count"] == 2
    assert transition_groups["ONE_TO_TWO_PAIRS_AFTER_CONFIGURATION_TRANSITION"]["rmse_mm"] is not None
    assert transition_groups["THREE_OR_MORE_PAIRS_AFTER_CONFIGURATION_TRANSITION"]["pair_count"] == 6
    assert transition_groups["THREE_OR_MORE_PAIRS_AFTER_CONFIGURATION_TRANSITION"]["rmse_mm"] is not None
    assert transition_groups["ONE_TO_TWO_PAIRS_BEFORE_CONFIGURATION_TRANSITION"]["pair_count"] == 2
    assert transition_groups["ONE_TO_TWO_PAIRS_BEFORE_CONFIGURATION_TRANSITION"]["rmse_mm"] is not None
    assert transition_groups["THREE_PAIRS_BEFORE_CONFIGURATION_TRANSITION"]["pair_count"] == 1
    intervention_groups = {
        item["group"]: item for item in regime["declared_intervention"]["groups"]
    }
    assert intervention_groups["INTERVENTION_DECLARED"]["pair_count"] == 2
    assert intervention_groups["NO_INTERVENTION_DECLARED"]["pair_count"] == 10
    assert "NO_CAUSAL_ATTRIBUTION" in regime["interpretation"]
    predictions = {item["pair_id"]: item for item in rolling["out_of_fold_pair_predictions"]}
    assert predictions["P24"]["configuration_transition_at_pair"] is True
    assert predictions["P24"]["pairs_since_configuration_transition"] == 0
    assert predictions["P25"]["pairs_since_configuration_transition"] == 1
    assert predictions["P27"]["pairs_since_configuration_transition"] == 3


def test_rolling_origin_validation_does_not_leak_current_fold_targets():
    data = _combined_context_input(32)
    original = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["rolling_origin_validation"]
    altered = copy.deepcopy(data)
    for campaign in (altered["local_campaign"], altered["portal_global_campaign"]):
        record = next(item for item in campaign["survey_rounds"] if item["pair_id"] == "P32")
        record["points"]["P1"] = [value + shift for value, shift in zip(record["points"]["P1"], (120.0, -70.0, 55.0))]
    changed = MODEL.estimate_paired_cross_frame_repeatability(altered)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]["rolling_origin_validation"]
    original_rows = {item["pair_id"]: item["predicted_mm"] for item in original["out_of_fold_pair_predictions"]}
    changed_rows = {item["pair_id"]: item["predicted_mm"] for item in changed["out_of_fold_pair_predictions"]}
    assert np.allclose(original_rows["P32"], changed_rows["P32"], rtol=0.0, atol=1e-10)
    assert not np.allclose(original["out_of_fold_pair_predictions"][-1]["observed_mm"], changed["out_of_fold_pair_predictions"][-1]["observed_mm"])


def test_rolling_origin_validation_rejects_new_configuration_level_in_future_block():
    data = _combined_context_input(32)
    record = next(item for item in data["local_campaign"]["survey_rounds"] if item["pair_id"] == "P22")
    record["acquisition_context"]["setup_state_id"] = "UNSEEN-ROLLING-STATE"
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    rolling = combined["rolling_origin_validation"]
    assert rolling["status"] == "NOT_COMPUTABLE_ONE_OR_MORE_ROLLING_ORIGIN_FOLDS"
    assert rolling["available"] is False
    first_fold = rolling["folds"][0]
    assert first_fold["status"] == "NOT_COMPUTABLE_UNSEEN_HOLDOUT_CONFIGURATION_STATE"


def test_rolling_origin_validation_requires_three_future_blocks_after_training_prefix():
    data = _combined_context_input(24)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    rolling = combined["rolling_origin_validation"]
    assert rolling["status"] == "NOT_COMPUTABLE_INSUFFICIENT_PAIRS_FOR_THREE_ROLLING_ORIGIN_FOLDS"
    assert rolling["minimum_initial_training_pair_count"] == 20
    assert rolling["minimum_total_pair_count"] == 29
    assert rolling["available"] is False


def test_quadratic_residual_screen_detects_injected_context_curvature_descriptively():
    data = _combined_context_input()
    for record in data["local_campaign"]["survey_rounds"]:
        temperature = record["acquisition_context"]["ambient_temperature_c"]
        record["points"]["P1"][0] += 1.3 * (temperature - 22.0) ** 2
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    candidates = combined["residual_diagnostics"]["nonlinearity_screen"]["candidates"]
    temperature = next(item for item in candidates if item["predictor"] == "local:ambient_temperature_c")
    assert temperature["status"] == "QUADRATIC_EXTENSION_SCREEN_AVAILABLE_REVIEW_REQUIRED"
    assert temperature["median_coordinate_sse_reduction_fraction"] > 0.3


def test_interaction_residual_screen_detects_injected_environment_by_setup_effect():
    data = _combined_context_input()
    for record in data["local_campaign"]["survey_rounds"]:
        temperature = record["acquisition_context"]["ambient_temperature_c"]
        state = record["acquisition_context"]["setup_state_id"]
        if state == "SETUP-B":
            record["points"]["P1"][0] += 2.0 * (temperature - 22.0)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    candidates = combined["residual_diagnostics"]["interaction_screen"]["candidates"]
    interaction = next(
        item for item in candidates
        if item["interaction"] == "local:ambient_temperature_c×local:setup_state_id=SETUP-B"
    )
    assert interaction["status"] == "INTERACTION_EXTENSION_SCREEN_AVAILABLE_REVIEW_REQUIRED"
    assert interaction["median_coordinate_sse_reduction_fraction"] > 0.25


def test_residual_scale_screen_highlights_increasing_noise_amplitude():
    data = _combined_context_input()
    for record in data["local_campaign"]["survey_rounds"]:
        sequence = record["acquisition_sequence"]
        record["points"]["P1"][0] += (0.02 + 0.18 * (sequence - 1) / 23.0) * ((-1.0) ** sequence)
    combined = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    hetero = combined["residual_diagnostics"]["heteroscedasticity_screen"]
    local_temperature = next(
        item for item in hetero["predictor_abs_residual_associations"]
        if item["predictor"] == "local:ambient_temperature_c"
    )
    assert local_temperature["maximum_absolute_spearman"] > 0.25


def test_combined_condition_covariance_sensitivity_blocks_small_sample_overfit():
    data = _add_acquisition_context(_input())
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    assert diagnostics["status"] == "NOT_COMPUTABLE_INSUFFICIENT_PAIRS_OR_RESIDUAL_DEGREES_OF_FREEDOM"
    assert diagnostics["available"] is False
    assert diagnostics["paired_round_count"] == 4
    assert diagnostics["covariance_comparison"] is None
    assert diagnostics["residual_diagnostics"]["status"] == "NOT_COMPUTABLE_COMBINED_MODEL_UNAVAILABLE"


def test_combined_condition_covariance_sensitivity_reports_collinear_predictors():
    data = _combined_context_input(8)
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            sequence = record["acquisition_sequence"]
            context = record["acquisition_context"]
            for field in MODEL.ACQUISITION_CONTEXT_NUMERIC_FIELDS:
                context[field] = 20.0 + float(sequence)
            context["setup_state_id"] = "ONLY-STATE"
            context["mounting_state_id"] = "ONLY-MOUNT"
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    assert diagnostics["status"] == "NOT_COMPUTABLE_RANK_DEFICIENT_COMBINED_CONTEXT_DESIGN"
    assert diagnostics["available"] is False
    assert diagnostics["design_rank"] < diagnostics["design_column_count_including_intercept"]
    assert diagnostics["covariance_comparison"] is None


def test_combined_condition_covariance_sensitivity_omits_partial_predictors_without_imputation():
    data = _combined_context_input()
    next(item for item in data["local_campaign"]["survey_rounds"] if item["pair_id"] == "P3")["acquisition_context"].pop("ambient_pressure_kpa")
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    assert diagnostics["status"] == "COMBINED_CONDITION_COVARIANCE_SENSITIVITY_AVAILABLE_REVIEW_REQUIRED"
    omitted = next(item for item in diagnostics["predictor_coverage"] if item["candidate_predictor"] == "local:ambient_pressure_kpa")
    assert omitted["status"] == "OMITTED_INCOMPLETE_CONTEXT_COVERAGE"
    assert omitted["recorded_pair_count"] == 23
    assert "local:ambient_pressure_kpa" not in diagnostics["predictor_names"]


def test_combined_condition_covariance_sensitivity_is_independent_of_json_row_order():
    data = _combined_context_input()
    expected = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        campaign["survey_rounds"].reverse()
    actual = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]["combined_condition_covariance_sensitivity"]
    assert actual == expected


def test_acquisition_context_is_optional_and_reports_not_provided():
    candidate = MODEL.estimate_paired_cross_frame_repeatability(_input())["candidate"]
    diagnostics = candidate["acquisition_context_sensitivity"]
    assert diagnostics["status"] == "NOT_PROVIDED_ACQUISITION_CONTEXT"
    assert diagnostics["available"] is False
    assert diagnostics["campaign_summaries"]["local"]["pair_count_with_any_context"] == 0
    combined = diagnostics["combined_condition_covariance_sensitivity"]
    assert combined["status"] == "NOT_COMPUTABLE_NO_ELIGIBLE_CONTEXT_PREDICTORS"
    assert combined["available"] is False
    assert combined["covariance_comparison"] is None


def test_empty_acquisition_context_object_is_not_counted_as_recorded_context():
    data = _input()
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            record["acquisition_context"] = {}
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]
    assert diagnostics["status"] == "NOT_PROVIDED_ACQUISITION_CONTEXT"
    assert diagnostics["available"] is False
    assert diagnostics["campaign_summaries"]["local"]["pair_count_with_any_context"] == 0
    combined = diagnostics["combined_condition_covariance_sensitivity"]
    assert combined["status"] == "NOT_COMPUTABLE_NO_ELIGIBLE_CONTEXT_PREDICTORS"
    assert combined["available"] is False
    assert combined["covariance_comparison"] is None


def test_acquisition_context_partial_coverage_is_reported_without_imputation():
    data = _add_acquisition_context(_input())
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"][2:]:
            record["acquisition_context"].pop("ambient_temperature_c")
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]
    coverage = diagnostics["campaign_summaries"]["local"]["environmental_parameter_coverage"]["ambient_temperature_c"]
    assert coverage["recorded_pair_count"] == 2
    assert coverage["coverage_fraction"] == pytest.approx(0.5)
    assert coverage["minimum"] == pytest.approx(20.0)
    association = next(
        item for item in diagnostics["coordinate_environment_associations"]
        if item["campaign"] == "local"
        and item["context_parameter"] == "ambient_temperature_c"
        and item["coordinate_parameter"] == "local:P1:X"
    )
    assert association["status"] == "NOT_COMPUTABLE_REQUIRES_THREE_PAIRS_AND_CONTEXT_VARIATION"
    assert association["paired_observation_count"] == 2
    assert association["pearson_correlation"] is None


def test_invalid_acquisition_context_range_blocks_candidate():
    data = _add_acquisition_context(_input())
    data["local_campaign"]["survey_rounds"][0]["acquisition_context"]["relative_humidity_percent"] = 125.0
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "ACQUISITION_CONTEXT_OUT_OF_RANGE:local_campaign:P1:relative_humidity_percent" in result["issues"]


def test_intervention_flag_requires_evidence_reference():
    data = _add_acquisition_context(_input())
    data["local_campaign"]["survey_rounds"][2]["acquisition_context"]["intervention_evidence_reference"] = None
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "INTERVENTION_EVIDENCE_REFERENCE_REQUIRED:local_campaign:P3" in result["issues"]


def test_acquisition_context_diagnostics_follow_pair_sequence_not_json_array_order():
    data = _add_acquisition_context(_input())
    expected = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        campaign["survey_rounds"].reverse()
    actual = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["acquisition_context_sensitivity"]
    assert actual == expected


def test_environmental_context_requires_traceable_sensor_log_and_offset_timestamp():
    data = _add_acquisition_context(_input())
    context = data["local_campaign"]["survey_rounds"][0]["acquisition_context"]
    context["environmental_evidence_reference"] = None
    context["environmental_recorded_at"] = "2026-12-24T08:30:00"
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "ENVIRONMENTAL_CONTEXT_EVIDENCE_REQUIRED:local_campaign:P1:environmental_evidence_reference" in result["issues"]
    assert "ENVIRONMENTAL_CONTEXT_TIMESTAMP_REQUIRES_UTC_OFFSET:local_campaign:P1" in result["issues"]


def test_setup_state_requires_traceable_evidence():
    data = _add_acquisition_context(_input())
    next(record for record in data["portal_global_campaign"]["survey_rounds"] if record["pair_id"] == "P2")["acquisition_context"]["setup_state_evidence_reference"] = None
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "SETUP_STATE_EVIDENCE_REFERENCE_REQUIRED:portal_global_campaign:P2" in result["issues"]


def test_ambient_pressure_must_be_strictly_positive():
    data = _add_acquisition_context(_input())
    data["local_campaign"]["survey_rounds"][0]["acquisition_context"]["ambient_pressure_kpa"] = 0.0
    result = MODEL.estimate_paired_cross_frame_repeatability(data)
    assert result["candidate"] is None
    assert "ACQUISITION_CONTEXT_OUT_OF_RANGE:local_campaign:P1:ambient_pressure_kpa" in result["issues"]


def _eight_pair_change_point_input():
    pair_ids = tuple(f"P{index}" for index in range(1, 9))
    data = _input()
    data["local_campaign"] = _campaign("LOCAL-CHANGE-POINT", MODEL.LOCAL_FRAME, "P1", (1, 2, 3), pair_ids)
    data["portal_global_campaign"] = _campaign("PORTAL-CHANGE-POINT", MODEL.PORTAL_FRAME, "P1", (3, 2, 1), pair_ids)
    local_x = [0.0, 0.2, -0.1, 0.1, 5.0, 5.2, 4.9, 5.1]
    portal_x = [100.0, 100.1, 99.9, 100.2, 103.0, 103.1, 102.9, 103.2]
    for index, pair_id in enumerate(pair_ids):
        local = next(item for item in data["local_campaign"]["survey_rounds"] if item["pair_id"] == pair_id)
        portal = next(item for item in data["portal_global_campaign"]["survey_rounds"] if item["pair_id"] == pair_id)
        local["points"]["P1"] = [local_x[index], 2.0 * index + (0.1 if index % 2 else -0.1), float(index % 3)]
        portal["points"]["P1"] = [portal_x[index], 150.0 + 0.3 * index + (0.1 if index % 2 else -0.1), 200.0 + float((index * 2) % 5)]
    return data


def test_change_point_screen_finds_abrupt_level_shift_and_aligns_declared_event():
    data = _eight_pair_change_point_input()
    data = _add_acquisition_context(data)
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        frame = campaign["survey_rounds"][0]["conditions"]["coordinate_frame"]
        for record in campaign["survey_rounds"]:
            sequence = record["acquisition_sequence"]
            context = record["acquisition_context"]
            context["setup_state_id"] = "SETUP-A" if sequence <= 4 else "SETUP-B"
            context["setup_state_evidence_reference"] = f"setup-log/{frame}/pair-{sequence}"
            context["intervention_since_previous_pair"] = sequence == 5
            context["intervention_evidence_reference"] = (
                f"evidence/{frame}/level-shift-intervention-P5" if sequence == 5 else None
            )
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    diagnostics = candidate["change_point_sensitivity"]
    assert diagnostics["status"] == "CHANGE_POINT_SCREEN_AVAILABLE_REVIEW_REQUIRED"
    assert diagnostics["available"] is True
    assert diagnostics["paired_round_count"] == 8
    local_x = next(item for item in diagnostics["coordinate_diagnostics"] if item["parameter"] == "local:P1:X")
    assert local_x["status"] == "SINGLE_BREAKPOINT_SCREEN_AVAILABLE_REVIEW_REQUIRED"
    assert local_x["candidate_breakpoint"]["last_pair_before_break_id"] == "P4"
    assert local_x["candidate_breakpoint"]["first_pair_after_break_id"] == "P5"
    assert local_x["candidate_breakpoint"]["post_minus_pre_level_shift_mm"] == pytest.approx(5.0)
    assert local_x["step_model_sse_reduction_fraction_vs_constant"] > 0.95
    assert local_x["lower_residual_sse_model_description"] == "PIECEWISE_CONSTANT_STEP_MODEL"
    assert local_x["candidate_breakpoint"]["declared_event_at_boundary"] is True
    assert local_x["candidate_breakpoint"]["event_alignment_interpretation"] == (
        "DECLARED_EVENT_AT_CANDIDATE_BOUNDARY_REVIEW_REQUIRED"
    )
    assert diagnostics["coordinate_with_declared_event_at_candidate_boundary_count"] > 0
    assert "NO_AUTOMATIC_SEGMENTATION" in diagnostics["interpretation"]


def test_change_point_screen_distinguishes_linear_trend_from_step_model():
    data = _eight_pair_change_point_input()
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            sequence = record["acquisition_sequence"]
            if campaign["campaign_id"].startswith("LOCAL"):
                record["points"]["P1"][0] = 2.5 * sequence
            else:
                record["points"]["P1"][0] = 100.0 + 1.5 * sequence
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    diagnostics = candidate["change_point_sensitivity"]
    local_x = next(item for item in diagnostics["coordinate_diagnostics"] if item["parameter"] == "local:P1:X")
    assert local_x["lower_residual_sse_model_description"] == "LINEAR_TREND_MODEL"
    assert local_x["linear_trend_residual_sum_squares_mm2"] == pytest.approx(0.0, abs=1e-20)
    assert local_x["piecewise_constant_step_residual_sum_squares_mm2"] > local_x["linear_trend_residual_sum_squares_mm2"]


def test_change_point_screen_is_unavailable_below_six_pairs():
    candidate = MODEL.estimate_paired_cross_frame_repeatability(_input())["candidate"]
    diagnostics = candidate["change_point_sensitivity"]
    assert diagnostics["status"] == "NOT_COMPUTABLE_REQUIRES_SIX_COMPLETE_PAIRS"
    assert diagnostics["available"] is False
    assert diagnostics["minimum_total_pair_count"] == 6
    assert diagnostics["coordinate_diagnostics"] == []


def test_change_point_screen_reports_constant_coordinate_without_fake_breakpoint():
    data = _eight_pair_change_point_input()
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            record["points"]["P1"][2] = 1.25
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    diagnostics = candidate["change_point_sensitivity"]
    local_z = next(item for item in diagnostics["coordinate_diagnostics"] if item["parameter"] == "local:P1:Z")
    assert local_z["status"] == "NOT_COMPUTABLE_NO_OBSERVED_VARIATION"
    assert local_z["candidate_breakpoint"] is None


def test_change_point_screen_uses_acquisition_sequence_not_json_array_order():
    data = _eight_pair_change_point_input()
    expected = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["change_point_sensitivity"]
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        campaign["survey_rounds"].reverse()
    actual = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["change_point_sensitivity"]
    assert actual == expected


def test_sequential_dependence_reports_raw_and_linear_detrended_lag_one_correlations():
    data = _eight_pair_change_point_input()
    local_values = [index + (0.2 if index % 2 else -0.2) for index in range(8)]
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            sequence = record["acquisition_sequence"]
            if campaign["campaign_id"].startswith("LOCAL"):
                record["points"]["P1"][0] = local_values[sequence - 1]
            else:
                record["points"]["P1"][0] = 100.0 + 2.0 * sequence
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    diagnostics = candidate["sequential_dependence_sensitivity"]
    assert diagnostics["status"] == "SEQUENTIAL_DEPENDENCE_DIAGNOSTICS_AVAILABLE_REVIEW_REQUIRED"
    assert diagnostics["available"] is True
    assert diagnostics["adjacent_pair_link_count"] == 7
    assert diagnostics["nonadjacent_sequence_gap_link_count"] == 0
    assert diagnostics["independence_conclusion"] == "NOT_ASSESSED"
    local_x = next(item for item in diagnostics["coordinate_diagnostics"] if item["parameter"] == "local:P1:X")
    assert local_x["lag_1_raw_pearson_correlation"] > 0.9
    assert local_x["lag_1_after_linear_detrending_pearson_correlation"] == pytest.approx(-0.928571428571428, abs=1e-12)
    portal_x = next(item for item in diagnostics["coordinate_diagnostics"] if item["parameter"] == "portal_global:P1:X")
    assert portal_x["lag_1_raw_pearson_correlation"] == pytest.approx(1.0)
    assert portal_x["lag_1_after_linear_detrending_pearson_correlation"] is None
    assert portal_x["status"] == "RAW_CORRELATION_AVAILABLE_TREND_RESIDUAL_VARIATION_INSUFFICIENT"
    assert "NEAR_ZERO_CORRELATION_DOES_NOT_PROVE_INDEPENDENCE" in diagnostics["interpretation"]


def test_sequential_dependence_reports_bidirectional_cross_frame_lagged_correlation():
    data = _eight_pair_change_point_input()
    local_pattern = [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0]
    portal_pattern = [1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0]
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            sequence_index = record["acquisition_sequence"] - 1
            pattern = local_pattern if campaign["campaign_id"].startswith("LOCAL") else portal_pattern
            record["points"]["P1"][0] = pattern[sequence_index]
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["sequential_dependence_sensitivity"]
    assert diagnostics["cross_frame_lagged_pair_count"] == 3
    p1_x = next(
        item for item in diagnostics["cross_frame_coordinate_diagnostics"]
        if item["target_parameter_id"] == "P1" and item["axis"] == "X"
    )
    assert p1_x["local_previous_to_portal_next_raw_pearson_correlation"] == pytest.approx(1.0)
    assert p1_x["portal_previous_to_local_next_raw_pearson_correlation"] == pytest.approx(1.0)
    assert p1_x["local_previous_to_portal_next_detrended_pearson_correlation"] is not None
    assert p1_x["portal_previous_to_local_next_detrended_pearson_correlation"] is not None
    assert p1_x["interpretation"].startswith("DESCRIPTIVE_ONLY")
    assert diagnostics["independence_conclusion"] == "NOT_ASSESSED"


def test_sequential_dependence_does_not_bridge_missing_acquisition_sequences():
    data = _eight_pair_change_point_input()
    sequence_by_pair = {pair_id: sequence for pair_id, sequence in zip(
        (f"P{index}" for index in range(1, 9)), (1, 2, 4, 5, 7, 8, 10, 11)
    )}
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            record["acquisition_sequence"] = sequence_by_pair[record["pair_id"]]
    candidate = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]
    diagnostics = candidate["sequential_dependence_sensitivity"]
    assert diagnostics["status"] == "NOT_COMPUTABLE_REQUIRES_FIVE_ADJACENT_SEQUENCE_LINKS"
    assert diagnostics["available"] is False
    assert diagnostics["adjacent_pair_link_count"] == 4
    assert diagnostics["nonadjacent_sequence_gap_link_count"] == 3
    assert diagnostics["missing_intermediate_sequence_count"] == 3
    assert diagnostics["coordinate_diagnostics"] == []
    assert diagnostics["sequence_gaps"][0]["previous_pair_id"] == "P2"
    assert diagnostics["sequence_gaps"][0]["next_pair_id"] == "P3"


def test_sequential_dependence_requires_six_complete_pairs():
    candidate = MODEL.estimate_paired_cross_frame_repeatability(_input())["candidate"]
    diagnostics = candidate["sequential_dependence_sensitivity"]
    assert diagnostics["status"] == "NOT_COMPUTABLE_REQUIRES_SIX_COMPLETE_PAIRS"
    assert diagnostics["available"] is False
    assert diagnostics["paired_round_count"] == 4
    assert diagnostics["adjacent_pair_link_count"] == 3


def test_sequential_dependence_constant_coordinate_has_no_fake_correlation():
    data = _eight_pair_change_point_input()
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            record["points"]["P1"][2] = 1.25
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["sequential_dependence_sensitivity"]
    local_z = next(item for item in diagnostics["coordinate_diagnostics"] if item["parameter"] == "local:P1:Z")
    assert local_z["status"] == "NOT_COMPUTABLE_NO_RAW_ADJACENT_LINK_VARIATION"
    assert local_z["lag_1_raw_pearson_correlation"] is None
    assert local_z["lag_1_after_linear_detrending_pearson_correlation"] is None


def test_sequential_dependence_uses_acquisition_sequence_not_json_array_order():
    data = _eight_pair_change_point_input()
    expected = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["sequential_dependence_sensitivity"]
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        campaign["survey_rounds"].reverse()
    actual = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["sequential_dependence_sensitivity"]
    assert actual == expected


def test_sequential_dependence_uses_available_links_without_bridging_a_single_gap():
    data = _eight_pair_change_point_input()
    sequence_by_pair = {pair_id: sequence for pair_id, sequence in zip(
        (f"P{index}" for index in range(1, 9)), (1, 2, 3, 4, 5, 7, 8, 9)
    )}
    for campaign in (data["local_campaign"], data["portal_global_campaign"]):
        for record in campaign["survey_rounds"]:
            record["acquisition_sequence"] = sequence_by_pair[record["pair_id"]]
    diagnostics = MODEL.estimate_paired_cross_frame_repeatability(data)["candidate"]["sequential_dependence_sensitivity"]
    assert diagnostics["status"] == "SEQUENTIAL_DEPENDENCE_DIAGNOSTICS_AVAILABLE_REVIEW_REQUIRED"
    assert diagnostics["adjacent_pair_link_count"] == 6
    assert diagnostics["nonadjacent_sequence_gap_link_count"] == 1
    assert diagnostics["missing_intermediate_sequence_count"] == 1
    assert diagnostics["sequence_gaps"][0]["previous_pair_id"] == "P5"
    assert diagnostics["sequence_gaps"][0]["next_pair_id"] == "P6"
    assert len(diagnostics["adjacent_pair_links"]) == 6
