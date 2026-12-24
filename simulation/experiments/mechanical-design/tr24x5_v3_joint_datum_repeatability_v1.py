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
CANDIDATE_USES = {"VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION", "PROPAGATED_AS_SOURCE_BLOCK"}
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
    campaign_id = data.get("campaign_id")
    component_ids = data.get("repeatability_component_ids")
    component_scope_evidence = data.get("component_scope_evidence_reference")
    candidate_use = data.get("candidate_use")
    promoted_source_block_id = data.get("promoted_source_block_id")
    if not isinstance(targets, list) or len(targets) < 2 or any(not isinstance(x, str) or not x.strip() for x in targets):
        issues.append("INVALID_TARGET_PARAMETER_IDS")
    elif len(set(targets)) != len(targets):
        issues.append("DUPLICATE_TARGET_PARAMETER_IDS")
    if not isinstance(rounds, list) or len(rounds) < 2:
        missing.append("at_least_two_complete_survey_rounds")
    if not isinstance(evidence, str) or not evidence.strip():
        missing.append("round_independence_evidence_reference")
    if not isinstance(campaign_id, str) or not campaign_id.strip():
        missing.append("campaign_id")
    if not isinstance(component_ids, list) or not component_ids or any(not isinstance(x, str) or not x.strip() for x in component_ids):
        missing.append("repeatability_component_ids")
        component_ids = []
    elif len({x.strip() for x in component_ids}) != len(component_ids):
        issues.append("DUPLICATE_REPEATABILITY_COMPONENT_IDS")
    if not isinstance(component_scope_evidence, str) or not component_scope_evidence.strip():
        missing.append("component_scope_evidence_reference")
    if candidate_use not in CANDIDATE_USES:
        issues.append("INVALID_REPEATABILITY_CANDIDATE_USE")
    if candidate_use == "PROPAGATED_AS_SOURCE_BLOCK" and (not isinstance(promoted_source_block_id, str) or not promoted_source_block_id.strip()):
        missing.append("promoted_source_block_id")
    if candidate_use == "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION" and promoted_source_block_id is not None:
        issues.append("VALIDATION_ONLY_CANDIDATE_MUST_NOT_DECLARE_PROMOTED_SOURCE_BLOCK")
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
        "campaign_id": campaign_id.strip(),
        "repeatability_component_ids": [x.strip() for x in component_ids],
        "component_scope_evidence_reference": component_scope_evidence.strip(),
        "candidate_use": candidate_use,
        "promoted_source_block_id": promoted_source_block_id.strip() if isinstance(promoted_source_block_id, str) and promoted_source_block_id.strip() else None,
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


def audit_repeatability_component_overlap(
    candidate: Any,
    source_model: Any,
) -> dict[str, Any]:
    """Detect repeatability components counted in multiple independent blocks.

    Source blocks declare ``source_parameter_random_component_ids`` as one list
    per source parameter. Components may be shared by parameters inside one joint
    block (their covariance belongs there), but must not be split between blocks
    which the registration model declares independent. A validation-only campaign
    is never added to the propagated covariance; a promoted campaign must be
    represented exactly once by its declared source block.
    """
    result: dict[str, Any] = {
        "status": "BLOCKED_MISSING_REPEATABILITY_COMPONENT_ACCOUNTING",
        "campaign_id": None,
        "candidate_use": None,
        "repeatability_component_count": 0,
        "repeatability_component_ids": [],
        "component_scope_evidence_reference": None,
        "source_model_component_count": 0,
        "overlap_component_count": 0,
        "overlap_component_ids": [],
        "duplicated_source_component_count": 0,
        "duplicated_source_component_ids": [],
        "promoted_source_block_id": None,
        "missing": [],
        "issues": [],
    }
    missing: list[str] = []
    issues: list[str] = []
    if not isinstance(candidate, dict):
        missing.append("joint_datum_repeatability_candidate")
        result["missing"] = missing
        return result
    campaign_id = candidate.get("campaign_id")
    component_ids = candidate.get("repeatability_component_ids")
    candidate_use = candidate.get("candidate_use")
    promoted_block_id = candidate.get("promoted_source_block_id")
    if not isinstance(campaign_id, str) or not campaign_id.strip():
        missing.append("joint_datum_repeatability_candidate.campaign_id")
    if not isinstance(component_ids, list) or not component_ids or any(not isinstance(x, str) or not x.strip() for x in component_ids):
        missing.append("joint_datum_repeatability_candidate.repeatability_component_ids")
        component_ids = []
    normalized_components = [x.strip() for x in component_ids] if isinstance(component_ids, list) else []
    if len(set(normalized_components)) != len(normalized_components):
        issues.append("DUPLICATE_REPEATABILITY_COMPONENT_IDS")
    if candidate_use not in CANDIDATE_USES:
        issues.append("INVALID_REPEATABILITY_CANDIDATE_USE")
    if not isinstance(candidate.get("component_scope_evidence_reference"), str) or not candidate["component_scope_evidence_reference"].strip():
        missing.append("joint_datum_repeatability_candidate.component_scope_evidence_reference")
    if candidate.get("promotion_status") == "BLOCKED_ZERO_OBSERVED_VARIANCE" and candidate_use == "PROPAGATED_AS_SOURCE_BLOCK":
        issues.append("ZERO_OBSERVED_VARIANCE_REPEATABILITY_CANDIDATE_CANNOT_BE_PROMOTED")
    if candidate_use == "PROPAGATED_AS_SOURCE_BLOCK":
        if not isinstance(promoted_block_id, str) or not promoted_block_id.strip():
            missing.append("joint_datum_repeatability_candidate.promoted_source_block_id")
    elif candidate_use == "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION" and promoted_block_id is not None:
        issues.append("VALIDATION_ONLY_CANDIDATE_MUST_NOT_DECLARE_PROMOTED_SOURCE_BLOCK")

    if not isinstance(source_model, dict) or not isinstance(source_model.get("source_blocks"), list):
        missing.append("uncertainty_source_model.source_blocks")
        blocks: list[Any] = []
    else:
        blocks = source_model["source_blocks"]
    component_to_blocks: dict[str, set[str]] = {}
    source_component_ids: set[str] = set()
    for block_index, block in enumerate(blocks):
        if not isinstance(block, dict) or not isinstance(block.get("source_id"), str) or not block["source_id"].strip():
            issues.append(f"SOURCE_COMPONENT_BLOCK_ID_INVALID:{block_index}")
            continue
        source_id = block["source_id"].strip()
        parameter_ids = block.get("source_parameter_ids")
        component_mapping = block.get("source_parameter_random_component_ids")
        if not isinstance(parameter_ids, list) or not parameter_ids:
            missing.append(f"source_blocks[{source_id}].source_parameter_ids")
            continue
        if not isinstance(component_mapping, list) or len(component_mapping) != len(parameter_ids):
            missing.append(f"source_blocks[{source_id}].source_parameter_random_component_ids")
            continue
        component_parameter_counts: dict[str, int] = {}
        for parameter_index, parameter_components in enumerate(component_mapping):
            if not isinstance(parameter_components, list) or not parameter_components or any(not isinstance(x, str) or not x.strip() for x in parameter_components):
                missing.append(f"source_blocks[{source_id}].source_parameter_random_component_ids[{parameter_index}]")
                continue
            normalized = [x.strip() for x in parameter_components]
            if len(set(normalized)) != len(normalized):
                issues.append(f"DUPLICATE_SOURCE_PARAMETER_RANDOM_COMPONENT_IDS:{source_id}:{parameter_ids[parameter_index]}")
            for component_id in normalized:
                source_component_ids.add(component_id)
                component_to_blocks.setdefault(component_id, set()).add(source_id)
                component_parameter_counts[component_id] = component_parameter_counts.get(component_id, 0) + 1
        if block.get("within_block_relationship") == "INDEPENDENT_SOURCE_PARAMETERS":
            for component_id, parameter_count in component_parameter_counts.items():
                if parameter_count > 1:
                    issues.append(f"RANDOM_COMPONENT_SHARED_ACROSS_INDEPENDENT_PARAMETERS:{source_id}:{component_id}")

    duplicated_source_components = sorted(component_id for component_id, owners in component_to_blocks.items() if len(owners) > 1)
    if duplicated_source_components:
        issues.extend(f"RANDOM_COMPONENT_SPLIT_ACROSS_INDEPENDENT_SOURCE_BLOCKS:{component_id}" for component_id in duplicated_source_components)
    overlaps = sorted(set(normalized_components) & source_component_ids)
    if candidate_use == "PROPAGATED_AS_SOURCE_BLOCK":
        normalized_promoted_block = promoted_block_id.strip() if isinstance(promoted_block_id, str) else None
        promoted_block = next((block for block in blocks if isinstance(block, dict) and block.get("source_id") == normalized_promoted_block), None)
        if promoted_block is None:
            missing.append(f"uncertainty_source_model.source_blocks[{normalized_promoted_block}]")
        for component_id in normalized_components:
            owners = component_to_blocks.get(component_id, set())
            if owners != {normalized_promoted_block}:
                issues.append(f"PROMOTED_REPEATABILITY_COMPONENT_NOT_OWNED_EXCLUSIVELY_BY_DECLARED_BLOCK:{component_id}:{normalized_promoted_block}")
    elif candidate_use == "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION":
        # Overlap is diagnostic only: the repeatability covariance remains a
        # validation candidate and contributes no additional variance to MC.
        pass

    result.update({
        "campaign_id": campaign_id.strip() if isinstance(campaign_id, str) and campaign_id.strip() else None,
        "candidate_use": candidate_use,
        "repeatability_component_count": len(normalized_components),
        "repeatability_component_ids": normalized_components,
        "component_scope_evidence_reference": candidate.get("component_scope_evidence_reference"),
        "source_model_component_count": len(source_component_ids),
        "overlap_component_count": len(overlaps),
        "overlap_component_ids": overlaps,
        "duplicated_source_component_count": len(duplicated_source_components),
        "duplicated_source_component_ids": duplicated_source_components,
        "promoted_source_block_id": promoted_block_id,
        "missing": sorted(set(missing)),
        "issues": sorted(set(issues)),
    })
    result["status"] = (
        "INVALID_REPEATABILITY_COMPONENT_ACCOUNTING" if issues
        else "BLOCKED_INCOMPLETE_REPEATABILITY_COMPONENT_ACCOUNTING" if missing
        else "REPEATABILITY_VALIDATION_ONLY_OVERLAP_REVIEW_REQUIRED" if candidate_use == "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION" and overlaps
        else "REPEATABILITY_COMPONENTS_PROMOTED_ONCE_REVIEW_REQUIRED" if candidate_use == "PROPAGATED_AS_SOURCE_BLOCK"
        else "REPEATABILITY_VALIDATION_ONLY_NO_COMPONENT_OVERLAP_REVIEW_REQUIRED"
    )
    return result
