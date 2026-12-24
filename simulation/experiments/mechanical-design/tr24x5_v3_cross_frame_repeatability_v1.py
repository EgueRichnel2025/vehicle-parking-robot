#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Estimate empirical cross-frame covariance from explicitly paired campaigns.

The result is a validation candidate only. It is never inserted automatically
into the registration uncertainty source model and does not choose a distribution.
"""
from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Any

import numpy as np

SCHEMA = "tr24x5_v3_cross_frame_repeatability_v1"
LOCAL_FRAME = "TOOL_CAD_LOCAL"
PORTAL_FRAME = "V3_PORTAL_GLOBAL"
PAIRING_METHODS = {
    "SYNCHRONIZED_REACQUISITION",
    "SAME_CONTROLLED_ENVIRONMENTAL_CYCLE",
    "COMMON_REFERENCE_REACQUISITION",
}
CONDITION_FIELDS = (
    "survey_date",
    "measurement_session_id",
    "measured_by",
    "instrument_id",
    "measurement_method",
    "operating_conditions_reference",
    "coordinate_frame",
)


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _unique_ids(value: Any, field: str, missing: list[str], issues: list[str], minimum: int = 1) -> list[str]:
    if not isinstance(value, list) or len(value) < minimum or any(not _nonempty_string(item) for item in value):
        missing.append(field)
        return []
    normalized = [item.strip() for item in value]
    if len(set(normalized)) != len(normalized):
        issues.append(f"DUPLICATE_IDS:{field}")
    return normalized


def _read_campaign(
    campaign: Any,
    label: str,
    expected_frame: str,
    missing: list[str],
    issues: list[str],
) -> dict[str, Any] | None:
    if not isinstance(campaign, dict):
        missing.append(label)
        return None

    campaign_id = campaign.get("campaign_id")
    if not _nonempty_string(campaign_id):
        missing.append(f"{label}.campaign_id")
        campaign_id = None
    target_ids = _unique_ids(campaign.get("target_parameter_ids"), f"{label}.target_parameter_ids", missing, issues)
    component_ids = _unique_ids(campaign.get("repeatability_component_ids"), f"{label}.repeatability_component_ids", missing, issues)
    if not _nonempty_string(campaign.get("component_scope_evidence_reference")):
        missing.append(f"{label}.component_scope_evidence_reference")
    if campaign.get("unit") != "mm":
        issues.append(f"UNSUPPORTED_OR_INCONSISTENT_UNIT:{label}:expected_mm")
    if not _nonempty_string(campaign.get("coordinate_frame_definition_reference")):
        missing.append(f"{label}.coordinate_frame_definition_reference")

    rounds = campaign.get("survey_rounds")
    if not isinstance(rounds, list) or len(rounds) < 2:
        missing.append(f"{label}.at_least_two_rounds")
        rounds = []

    pair_rows: dict[str, list[float]] = {}
    pair_round_ids: dict[str, str] = {}
    pair_sequences: dict[str, int] = {}
    round_ids: list[str] = []
    sequence_ids: list[int] = []
    common_conditions: dict[str, str] | None = None
    for index, record in enumerate(rounds):
        prefix = f"{label}.survey_rounds[{index}]"
        if not isinstance(record, dict):
            issues.append(f"ROUND_NOT_AN_OBJECT:{prefix}")
            continue
        round_id = record.get("round_id")
        pair_id = record.get("pair_id")
        sequence = record.get("acquisition_sequence")
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1:
            missing.append(f"{prefix}.acquisition_sequence_positive_integer")
            sequence = None
        elif sequence > 2**53:
            issues.append(f"ACQUISITION_SEQUENCE_EXCEEDS_EXACT_FLOAT_INTEGER_RANGE:{label}:{sequence}")
            sequence = None
        elif sequence in sequence_ids:
            issues.append(f"DUPLICATE_ACQUISITION_SEQUENCE:{label}:{sequence}")
        else:
            sequence_ids.append(sequence)
        if not _nonempty_string(round_id):
            missing.append(f"{prefix}.round_id")
            round_id = None
        elif round_id.strip() in round_ids:
            issues.append(f"DUPLICATE_ROUND_ID:{label}:{round_id}")
        else:
            round_id = round_id.strip()
            round_ids.append(round_id)
        if not _nonempty_string(pair_id):
            missing.append(f"{prefix}.pair_id")
            continue
        pair_id = pair_id.strip()
        if pair_id in pair_rows:
            issues.append(f"DUPLICATE_PAIR_ID:{label}:{pair_id}")
            continue

        conditions = record.get("conditions")
        if not isinstance(conditions, dict):
            missing.append(f"{prefix}.conditions")
            continue
        normalized_conditions: dict[str, str] = {}
        for field in CONDITION_FIELDS:
            value = conditions.get(field)
            if not _nonempty_string(value):
                missing.append(f"{prefix}.conditions.{field}")
            else:
                normalized_conditions[field] = value.strip()
        if len(normalized_conditions) == len(CONDITION_FIELDS):
            if normalized_conditions["coordinate_frame"] != expected_frame:
                issues.append(f"UNEXPECTED_COORDINATE_FRAME:{label}:{pair_id}:{normalized_conditions['coordinate_frame']}")
            if common_conditions is None:
                common_conditions = normalized_conditions
            elif normalized_conditions != common_conditions:
                issues.append(f"MIXED_CAMPAIGN_CONDITIONS:{label}:{pair_id}")

        points = record.get("points")
        if not isinstance(points, dict):
            missing.append(f"{prefix}.points")
            continue
        if set(points) != set(target_ids):
            missing.append(f"{prefix}.complete_target_set")
            continue
        vector: list[float] = []
        valid = True
        for target_id in target_ids:
            xyz = points.get(target_id)
            if not isinstance(xyz, list) or len(xyz) != 3:
                missing.append(f"{prefix}.points.{target_id}.xyz_mm")
                valid = False
                continue
            for axis, value in zip("XYZ", xyz):
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                    issues.append(f"NONFINITE_OR_INVALID_COORDINATE:{label}:{pair_id}:{target_id}:{axis}")
                    valid = False
                else:
                    vector.append(float(value))
        if valid and len(vector) == 3 * len(target_ids) and isinstance(round_id, str) and isinstance(sequence, int):
            pair_rows[pair_id] = vector
            pair_round_ids[pair_id] = round_id
            pair_sequences[pair_id] = sequence

    return {
        "campaign_id": campaign_id.strip() if isinstance(campaign_id, str) and campaign_id.strip() else None,
        "target_ids": target_ids,
        "component_ids": component_ids,
        "pair_rows": pair_rows,
        "pair_round_ids": pair_round_ids,
        "pair_sequences": pair_sequences,
        "round_ids": round_ids,
        "sequence_ids": sequence_ids,
        "conditions": common_conditions,
        "coordinate_frame_definition_reference": campaign.get("coordinate_frame_definition_reference"),
        "component_scope_evidence_reference": campaign.get("component_scope_evidence_reference"),
    }


def estimate_paired_cross_frame_repeatability(data: dict[str, Any]) -> dict[str, Any]:
    """Estimate a joint sample covariance from matching local/global pair IDs.

    Every pair contributes one complete XYZ vector from each frame. Matching is
    performed only by explicit ``pair_id``; list order and timestamps are never
    used to infer a pairing. All covariance terms use the same paired sample set
    and Bessel correction (n - 1).
    """
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return {"status": "INVALID_INPUT", "issues": ["UNSUPPORTED_SCHEMA"], "missing": [], "candidate": None}

    missing: list[str] = []
    issues: list[str] = []
    campaign_id = data.get("campaign_id")
    if not _nonempty_string(campaign_id):
        missing.append("campaign_id")
    pairing = data.get("pairing")
    if not isinstance(pairing, dict):
        missing.append("pairing")
        pairing = {}
    pairing_method = pairing.get("pairing_method")
    if not isinstance(pairing_method, str) or pairing_method not in PAIRING_METHODS:
        issues.append("INVALID_PAIRING_METHOD")
    for field in (
        "approved_protocol_reference",
        "protocol_approval_evidence_reference",
        "protocol_approved_by",
    ):
        if not _nonempty_string(pairing.get(field)):
            missing.append(f"pairing.{field}")
    timestamp_fields = (
        "protocol_approved_at",
        "first_paired_acquisition_started_at",
    )
    parsed_timestamps: dict[str, datetime] = {}
    timestamp_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")
    for field in timestamp_fields:
        value = pairing.get(field)
        if not _nonempty_string(value):
            missing.append(f"pairing.{field}")
            continue
        normalized = value.strip()
        if not timestamp_pattern.fullmatch(normalized):
            issues.append(f"INVALID_OFFSET_AWARE_TIMESTAMP:pairing.{field}")
            continue
        try:
            parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
        except ValueError:
            issues.append(f"INVALID_OFFSET_AWARE_TIMESTAMP:pairing.{field}")
            continue
        if parsed.utcoffset() is None:
            issues.append(f"INVALID_OFFSET_AWARE_TIMESTAMP:pairing.{field}")
            continue
        parsed_timestamps[field] = parsed
    if all(field in parsed_timestamps for field in timestamp_fields):
        if parsed_timestamps["first_paired_acquisition_started_at"] <= parsed_timestamps["protocol_approved_at"]:
            issues.append("PROTOCOL_APPROVAL_MUST_PRECEDE_FIRST_ACQUISITION")
    if not _nonempty_string(pairing.get("pairing_evidence_reference")):
        missing.append("pairing.pairing_evidence_reference")
    if not _nonempty_string(pairing.get("paired_round_independence_evidence_reference")):
        missing.append("pairing.paired_round_independence_evidence_reference")

    local = _read_campaign(data.get("local_campaign"), "local_campaign", LOCAL_FRAME, missing, issues)
    portal = _read_campaign(data.get("portal_global_campaign"), "portal_global_campaign", PORTAL_FRAME, missing, issues)
    if local and portal and local["campaign_id"] and portal["campaign_id"] and local["campaign_id"] == portal["campaign_id"]:
        issues.append("LOCAL_AND_PORTAL_CAMPAIGN_IDS_MUST_BE_DISTINCT")
    if local and portal and set(local["target_ids"]) != set(portal["target_ids"]):
        issues.append("LOCAL_PORTAL_TARGET_ID_SET_MISMATCH")
    if local is None or portal is None:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": sorted(set(issues)), "missing": sorted(set(missing)), "candidate": None}

    local_pair_ids = set(local["pair_rows"])
    portal_pair_ids = set(portal["pair_rows"])
    if local_pair_ids != portal_pair_ids:
        missing.append("matching_complete_pair_id_set_between_local_and_portal_campaigns")
    if len(local_pair_ids) < 2 or len(portal_pair_ids) < 2:
        missing.append("at_least_two_complete_paired_reacquisitions")
    for pair_id in sorted(local_pair_ids & portal_pair_ids):
        if local["pair_sequences"].get(pair_id) != portal["pair_sequences"].get(pair_id):
            issues.append(f"PAIRED_ACQUISITION_SEQUENCE_MISMATCH:{pair_id}")
    if missing or issues:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": sorted(set(issues)), "missing": sorted(set(missing)), "candidate": None}

    # Acquisition sequence is explicit and must agree for each matched pair in
    # both frames. Never infer temporal order from JSON list position.
    pair_order = sorted(local_pair_ids, key=lambda pair_id: local["pair_sequences"][pair_id])
    local_matrix = np.asarray([local["pair_rows"][pair_id] for pair_id in pair_order], dtype=float)
    portal_matrix = np.asarray([portal["pair_rows"][pair_id] for pair_id in pair_order], dtype=float)
    joint_observations = np.concatenate((local_matrix, portal_matrix), axis=1)
    if not np.isfinite(joint_observations).all():
        return {"status": "INVALID_NUMERICAL_RESULT", "issues": ["NONFINITE_PAIRED_OBSERVATION_MATRIX"], "missing": [], "candidate": None}

    sample_count, dimension = joint_observations.shape
    local_dimension = local_matrix.shape[1]
    mean = joint_observations.mean(axis=0)
    covariance = np.atleast_2d(np.cov(joint_observations, rowvar=False, ddof=1))
    if covariance.shape != (dimension, dimension) or not np.isfinite(covariance).all():
        return {"status": "INVALID_NUMERICAL_RESULT", "issues": ["NONFINITE_OR_MISSHAPED_JOINT_COVARIANCE"], "missing": [], "candidate": None}
    covariance = (covariance + covariance.T) / 2.0
    eigenvalues = np.linalg.eigvalsh(covariance)
    eigenvalue_tolerance = 1e-10 * max(1.0, float(np.max(np.abs(eigenvalues))))
    if float(eigenvalues.min()) < -eigenvalue_tolerance:
        return {"status": "INVALID_NUMERICAL_RESULT", "issues": ["JOINT_COVARIANCE_NOT_POSITIVE_SEMIDEFINITE"], "missing": [], "candidate": None}

    variances = np.diag(covariance)
    zero_variance_indices = np.flatnonzero(variances <= 0.0).tolist()
    standard_deviations = np.sqrt(np.maximum(variances, 0.0))
    denominator = np.outer(standard_deviations, standard_deviations)
    correlation = np.divide(covariance, denominator, out=np.full_like(covariance, np.nan), where=denominator > 0)
    cross_covariance = covariance[:local_dimension, local_dimension:]
    cross_correlation = correlation[:local_dimension, local_dimension:]
    rank = int(np.linalg.matrix_rank(covariance))
    maximum_eigenvalue = float(np.max(eigenvalues))
    minimum_eigenvalue = float(np.min(eigenvalues))
    covariance_condition_number = (
        maximum_eigenvalue / minimum_eigenvalue
        if rank == dimension and minimum_eigenvalue > 0.0
        else None
    )
    rank_review_status = (
        "RANK_DEFICIENT_REQUIRES_METROLOGIST_REVIEW"
        if rank < dimension
        else "FULL_RANK_REQUIRES_METROLOGIST_REVIEW"
    )

    # Descriptive trend diagnostics help a reviewer assess stationarity. They do
    # not remove observations or apply an arbitrary pass/fail threshold.
    sequence_values = np.asarray([local["pair_sequences"][pair_id] for pair_id in pair_order], dtype=float)
    trend_diagnostics: list[dict[str, Any]] = []
    sequence_span = float(sequence_values[-1] - sequence_values[0])
    for parameter_index in range(dimension):
        observations = joint_observations[:, parameter_index]
        centered_sequence = sequence_values - sequence_values.mean()
        centered_observations = observations - observations.mean()
        sequence_sum_squares = float(np.dot(centered_sequence, centered_sequence))
        slope = float(np.dot(centered_sequence, centered_observations) / sequence_sum_squares)
        intercept = float(observations.mean() - slope * sequence_values.mean())
        fitted = intercept + slope * sequence_values
        total_sum_squares = float(np.sum((observations - observations.mean()) ** 2))
        residual_sum_squares = float(np.sum((observations - fitted) ** 2))
        r_squared = None if total_sum_squares <= 0.0 else 1.0 - residual_sum_squares / total_sum_squares
        trend_diagnostics.append({
            "parameter": (
                [f"local:{target}:{axis}" for target in local["target_ids"] for axis in "XYZ"]
                + [f"portal_global:{target}:{axis}" for target in portal["target_ids"] for axis in "XYZ"]
            )[parameter_index],
            "observation_count": sample_count,
            "acquisition_sequence_start": int(sequence_values[0]),
            "acquisition_sequence_end": int(sequence_values[-1]),
            "observed_range_mm": float(np.max(observations) - np.min(observations)),
            "first_to_last_delta_mm": float(observations[-1] - observations[0]),
            "linear_slope_mm_per_sequence_step": float(slope),
            "fitted_total_drift_mm": float(slope * sequence_span),
            "linear_fit_r_squared": None if r_squared is None else float(r_squared),
            "fit_residual_standard_deviation_mm": float(np.sqrt(residual_sum_squares / max(sample_count - 2, 1))),
        })

    local_order = [f"local:{target}:{axis}" for target in local["target_ids"] for axis in "XYZ"]
    portal_order = [f"portal_global:{target}:{axis}" for target in portal["target_ids"] for axis in "XYZ"]
    candidate = {
        "campaign_id": campaign_id.strip(),
        "candidate_use": "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION",
        "propagation_status": "NOT_ADDED_TO_REGISTRATION_UNCERTAINTY_SOURCE_MODEL",
        "pairing_method": pairing_method,
        "approved_protocol_reference": pairing["approved_protocol_reference"].strip(),
        "protocol_approval_evidence_reference": pairing["protocol_approval_evidence_reference"].strip(),
        "protocol_approved_by": pairing["protocol_approved_by"].strip(),
        "protocol_approved_at": pairing["protocol_approved_at"].strip(),
        "first_paired_acquisition_started_at": pairing["first_paired_acquisition_started_at"].strip(),
        "pairing_evidence_reference": pairing["pairing_evidence_reference"].strip(),
        "paired_round_independence_evidence_reference": pairing["paired_round_independence_evidence_reference"].strip(),
        "local_campaign_id": local["campaign_id"],
        "portal_global_campaign_id": portal["campaign_id"],
        "local_component_ids": local["component_ids"],
        "portal_global_component_ids": portal["component_ids"],
        "shared_component_ids": sorted(set(local["component_ids"]) & set(portal["component_ids"])),
        "local_component_scope_evidence_reference": local["component_scope_evidence_reference"],
        "portal_global_component_scope_evidence_reference": portal["component_scope_evidence_reference"],
        "local_coordinate_frame_definition_reference": local["coordinate_frame_definition_reference"],
        "portal_global_coordinate_frame_definition_reference": portal["coordinate_frame_definition_reference"],
        "pair_ids": pair_order,
        "paired_rounds": [
            {
                "pair_id": pair_id,
                "acquisition_sequence": local["pair_sequences"][pair_id],
                "local_round_id": local["pair_round_ids"][pair_id],
                "portal_global_round_id": portal["pair_round_ids"][pair_id],
            }
            for pair_id in pair_order
        ],
        "paired_round_count": sample_count,
        "stationarity_diagnostic_status": "TREND_DIAGNOSTICS_REVIEW_REQUIRED_NO_AUTOMATIC_DECISION",
        "stationarity_diagnostics_method": "ORDINARY_LEAST_SQUARES_VS_EXPLICIT_ACQUISITION_SEQUENCE",
        "stationarity_trend_diagnostics": trend_diagnostics,
        "sample_covariance_degrees_of_freedom": sample_count - 1,
        "target_parameter_order": local_order + portal_order,
        "local_mean_vector_mm": mean[:local_dimension].tolist(),
        "portal_global_mean_vector_mm": mean[local_dimension:].tolist(),
        "joint_mean_vector_mm": mean.tolist(),
        "local_sample_covariance_mm2": covariance[:local_dimension, :local_dimension].tolist(),
        "portal_global_sample_covariance_mm2": covariance[local_dimension:, local_dimension:].tolist(),
        "cross_frame_sample_covariance_mm2": cross_covariance.tolist(),
        "joint_sample_covariance_mm2": covariance.tolist(),
        "cross_frame_sample_correlation": [[None if not math.isfinite(float(value)) else float(value) for value in row] for row in cross_correlation],
        "joint_coordinate_correlation_matrix": [[None if not math.isfinite(float(value)) else float(value) for value in row] for row in correlation],
        "sample_covariance_rank": rank,
        "sample_covariance_rank_upper_bound": min(sample_count - 1, dimension),
        "sample_covariance_rank_deficiency": dimension - rank,
        "sample_covariance_rank_review_status": rank_review_status,
        "minimum_paired_round_count_for_possible_full_rank": dimension + 1,
        "sample_covariance_minimum_eigenvalue_mm2": minimum_eigenvalue,
        "sample_covariance_maximum_eigenvalue_mm2": maximum_eigenvalue,
        "sample_covariance_condition_number": covariance_condition_number,
        "zero_observed_variance_parameter_indices": zero_variance_indices,
        "promotion_status": "BLOCKED_ZERO_OBSERVED_VARIANCE" if zero_variance_indices else "CANDIDATE_REQUIRES_METROLOGIST_REVIEW",
        "distribution_status": "NOT_ASSESSED",
        "conditions": {
            "local": local["conditions"],
            "portal_global": portal["conditions"],
        },
        "estimator": "PAIRED_JOINT_SAMPLE_COVARIANCE_DDOF_1",
    }
    return {"status": "CANDIDATE_COMPUTED", "issues": [], "missing": [], "candidate": candidate}
