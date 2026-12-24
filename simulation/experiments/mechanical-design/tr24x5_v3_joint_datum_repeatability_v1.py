#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Estimate cross-datum covariance from complete repeated survey rounds.

This produces a review candidate only. It never promotes the estimate into the
registration uncertainty source model or assumes a probability distribution.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

SCHEMA = "tr24x5_v3_joint_datum_repeatability_v1"
CONDITION_FIELDS = (
    "survey_date", "measurement_session_id", "measured_by", "instrument_id",
    "measurement_method", "operating_conditions_reference", "coordinate_frame",
)


def estimate_joint_datum_repeatability(data: dict[str, Any]) -> dict[str, Any]:
    issues: list[str] = []
    missing: list[str] = []
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return {"status": "INVALID_INPUT", "issues": ["UNSUPPORTED_SCHEMA"], "missing": [], "candidate": None}
    targets = data.get("target_parameter_ids")
    rounds = data.get("survey_rounds")
    evidence = data.get("round_independence_evidence_reference")
    if not isinstance(targets, list) or len(targets) < 2 or any(not isinstance(x, str) or not x.strip() for x in targets):
        issues.append("INVALID_TARGET_PARAMETER_IDS")
    elif len(set(targets)) != len(targets):
        issues.append("DUPLICATE_TARGET_PARAMETER_IDS")
    if not isinstance(rounds, list) or len(rounds) < 2:
        missing.append("at_least_two_complete_survey_rounds")
    if not isinstance(evidence, str) or not evidence.strip():
        missing.append("round_independence_evidence_reference")
    if issues or missing:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": issues, "missing": missing, "candidate": None}

    target_ids = [x.strip() for x in targets]
    vectors: list[list[float]] = []
    round_ids: list[str] = []
    common_conditions: dict[str, Any] | None = None
    for index, item in enumerate(rounds):
        prefix = f"survey_rounds[{index}]"
        if not isinstance(item, dict):
            issues.append(f"{prefix}_NOT_AN_OBJECT")
            continue
        round_id = item.get("round_id")
        if not isinstance(round_id, str) or not round_id.strip():
            missing.append(f"{prefix}.round_id")
        elif round_id.strip() in round_ids:
            issues.append(f"DUPLICATE_ROUND_ID:{round_id}")
        else:
            round_ids.append(round_id.strip())
        conditions = item.get("conditions")
        if not isinstance(conditions, dict):
            missing.append(f"{prefix}.conditions")
        else:
            for field in CONDITION_FIELDS:
                value = conditions.get(field)
                if not isinstance(value, str) or not value.strip():
                    missing.append(f"{prefix}.conditions.{field}")
            if all(isinstance(conditions.get(f), str) and conditions[f].strip() for f in CONDITION_FIELDS):
                normalized = {f: conditions[f].strip() for f in CONDITION_FIELDS}
                if common_conditions is None:
                    common_conditions = normalized
                elif normalized != common_conditions:
                    issues.append(f"MIXED_SURVEY_ROUND_CONDITIONS:{round_id or index}")
        points = item.get("points")
        if not isinstance(points, dict):
            missing.append(f"{prefix}.points")
            continue
        if set(points) != set(target_ids):
            missing.append(f"{prefix}.complete_target_set")
            continue
        vector: list[float] = []
        valid = True
        for target in target_ids:
            xyz = points.get(target)
            if not isinstance(xyz, list) or len(xyz) != 3:
                valid = False
                missing.append(f"{prefix}.points.{target}.xyz_mm")
                continue
            for axis, value in zip("XYZ", xyz):
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                    valid = False
                    issues.append(f"NONFINITE_OR_INVALID_COORDINATE:{round_id}:{target}:{axis}")
                else:
                    vector.append(float(value))
        if valid and len(vector) == 3 * len(target_ids):
            vectors.append(vector)
    if len(round_ids) != len(rounds):
        issues.append("ROUND_ID_SET_INCOMPLETE")
    if len(vectors) != len(rounds):
        missing.append("every_round_must_contain_the_same_complete_datum_set")
    if issues or missing:
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": sorted(set(issues)), "missing": sorted(set(missing)), "candidate": None}

    observations = np.asarray(vectors, dtype=float)
    sample_count, dimension = observations.shape
    if sample_count < 2 or dimension != 3 * len(target_ids):
        return {"status": "BLOCKED_INCOMPLETE_OR_INVALID_INPUT", "issues": ["INVALID_OBSERVATION_MATRIX"], "missing": [], "candidate": None}
    mean = observations.mean(axis=0)
    covariance = np.atleast_2d(np.cov(observations, rowvar=False, ddof=1))
    if not np.isfinite(covariance).all():
        return {"status": "INVALID_NUMERICAL_RESULT", "issues": ["NONFINITE_COVARIANCE"], "missing": [], "candidate": None}
    covariance = (covariance + covariance.T) / 2.0
    eigenvalues = np.linalg.eigvalsh(covariance)
    if float(eigenvalues.min()) < -1e-10:
        return {"status": "INVALID_NUMERICAL_RESULT", "issues": ["COVARIANCE_NOT_POSITIVE_SEMIDEFINITE"], "missing": [], "candidate": None}
    variances = np.diag(covariance)
    zero_variance_indices = np.flatnonzero(variances <= 0.0).tolist()
    standard_deviations = np.sqrt(np.maximum(variances, 0.0))
    denom = np.outer(standard_deviations, standard_deviations)
    correlation = np.divide(covariance, denom, out=np.full_like(covariance, np.nan), where=denom > 0)
    rank = int(np.linalg.matrix_rank(covariance))
    candidate = {
        "target_parameter_order": [f"{target}:{axis}" for target in target_ids for axis in "XYZ"],
        "mean_vector_mm": mean.tolist(),
        "joint_sample_covariance_mm2": covariance.tolist(),
        "joint_coordinate_correlation_matrix": [[None if not math.isfinite(float(x)) else float(x) for x in row] for row in correlation],
        "round_count": sample_count,
        "sample_covariance_degrees_of_freedom": sample_count - 1,
        "sample_covariance_rank": rank,
        "sample_covariance_rank_upper_bound": min(sample_count - 1, dimension),
        "zero_observed_variance_parameter_indices": zero_variance_indices,
        "round_ids": round_ids,
        "conditions": common_conditions,
        "independence_evidence_reference": evidence.strip(),
        "promotion_status": "BLOCKED_ZERO_OBSERVED_VARIANCE" if zero_variance_indices else "CANDIDATE_REQUIRES_METROLOGIST_REVIEW",
        "distribution_status": "NOT_ASSESSED",
    }
    return {"status": "CANDIDATE_COMPUTED", "issues": [], "missing": [], "candidate": candidate}
