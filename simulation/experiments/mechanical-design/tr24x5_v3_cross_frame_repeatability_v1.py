#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Estimate empirical cross-frame covariance from explicitly paired campaigns.

The result is a validation candidate only. It is never inserted automatically
into the registration uncertainty source model and does not choose a distribution.
"""
from __future__ import annotations

import math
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
    round_ids: list[str] = []
    common_conditions: dict[str, str] | None = None
    for index, record in enumerate(rounds):
        prefix = f"{label}.survey_rounds[{index}]"
        if not isinstance(record, dict):
            issues.append(f"ROUND_NOT_AN_OBJECT:{prefix}")
            continue
        round_id = record.get("round_id")
        pair_id = record.get("pair_id")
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
        if valid and len(vector) == 3 * len(target_ids) and isinstance(round_id, str):
            pair_rows[pair_id] = vector
            pair_round_ids[pair_id] = round_id

    return {
        "campaign_id": campaign_id.strip() if isinstance(campaign_id, str) and campaign_id.strip() else None,
        "target_ids": target_ids,
        "component_ids": component_ids,
        "pair_rows": pair_rows,
        "pair_round_ids": pair_round_ids,
        "round_ids": round_ids,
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
    if not _nonempty_string(pairing.get("pairing_evidence_reference")):
        missing.append("pairing.pairing_evidence_reference")
    if not _nonempty_string(pairing.get("paired_round_independence_evidence_reference")):
        missing.append("pairing.paired_round_independence_evidence_reference")

    local = _read_campaign(data.get("local_campaign"), "local_campaign", LOCAL_FRAME, missing, issues)
    portal = _read_campaign(data.get("portal_global_campaign"), "portal_global_campaign", PORTAL_FRAME, missing, issues)
    if local and portal and local["campaign_id"] and portal["campaign_id"] and local["campaign_id"] == portal["campaign_id"]:
        issues.append("LOCAL_AND_PORTAL_CAMPAIGN_IDS_MUST_BE_DISTINCT")
    if local is None or portal is None:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": sorted(set(issues)), "missing": sorted(set(missing)), "candidate": None}

    local_pair_ids = set(local["pair_rows"])
    portal_pair_ids = set(portal["pair_rows"])
    if local_pair_ids != portal_pair_ids:
        missing.append("matching_complete_pair_id_set_between_local_and_portal_campaigns")
    if len(local_pair_ids) < 2 or len(portal_pair_ids) < 2:
        missing.append("at_least_two_complete_paired_reacquisitions")
    if missing or issues:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": sorted(set(issues)), "missing": sorted(set(missing)), "candidate": None}

    # Preserve local campaign acquisition order as the canonical paired order;
    # require pair identifiers to be complete in both campaigns.
    pair_order = [record["pair_id"].strip() for record in data["local_campaign"]["survey_rounds"]]
    if len(pair_order) != len(local_pair_ids) or set(pair_order) != local_pair_ids:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": ["LOCAL_PAIR_ORDER_INCOMPLETE_OR_DUPLICATED"], "missing": [], "candidate": None}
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

    local_order = [f"local:{target}:{axis}" for target in local["target_ids"] for axis in "XYZ"]
    portal_order = [f"portal_global:{target}:{axis}" for target in portal["target_ids"] for axis in "XYZ"]
    candidate = {
        "campaign_id": campaign_id.strip(),
        "candidate_use": "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION",
        "propagation_status": "NOT_ADDED_TO_REGISTRATION_UNCERTAINTY_SOURCE_MODEL",
        "pairing_method": pairing_method,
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
                "local_round_id": local["pair_round_ids"][pair_id],
                "portal_global_round_id": portal["pair_round_ids"][pair_id],
            }
            for pair_id in pair_order
        ],
        "paired_round_count": sample_count,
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
