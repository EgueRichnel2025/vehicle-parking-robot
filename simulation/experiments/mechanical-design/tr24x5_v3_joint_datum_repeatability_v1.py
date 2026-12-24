#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Estimate cross-datum covariance from complete repeated survey rounds.

This produces a review candidate only. It never promotes the estimate into the
registration uncertainty source model or assumes a probability distribution.
"""
from __future__ import annotations

import hashlib
import json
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
    block with one parameter per primitive component; correlated components use
    distinct IDs and are connected by covariance terms. A validation-only campaign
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
    component_to_parameters: dict[str, set[tuple[str, str]]] = {}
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
        for parameter_index, parameter_components in enumerate(component_mapping):
            if not isinstance(parameter_components, list) or not parameter_components or any(not isinstance(x, str) or not x.strip() for x in parameter_components):
                missing.append(f"source_blocks[{source_id}].source_parameter_random_component_ids[{parameter_index}]")
                continue
            normalized = [x.strip() for x in parameter_components]
            if len(set(normalized)) != len(normalized):
                issues.append(f"DUPLICATE_SOURCE_PARAMETER_RANDOM_COMPONENT_IDS:{source_id}:{parameter_ids[parameter_index]}")
            if len(normalized) != 1:
                issues.append(f"SOURCE_PARAMETER_MUST_MAP_TO_EXACTLY_ONE_RANDOM_COMPONENT:{source_id}:{parameter_ids[parameter_index]}")
            for component_id in normalized:
                source_component_ids.add(component_id)
                component_to_blocks.setdefault(component_id, set()).add(source_id)
                component_to_parameters.setdefault(component_id, set()).add((source_id, str(parameter_ids[parameter_index])))

    duplicated_source_components = sorted(component_id for component_id, owners in component_to_parameters.items() if len(owners) > 1)
    if duplicated_source_components:
        issues.extend(f"RANDOM_COMPONENT_MAPPED_TO_MULTIPLE_SOURCE_PARAMETERS:{component_id}" for component_id in duplicated_source_components)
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


CROSS_FRAME_RELATIONSHIPS = {
    "SAME_RANDOM_COMPONENT_MODELLED_ONCE",
    "CORRELATED_DISTINCT_COMPONENTS_IN_JOINT_COVARIANCE",
    "INDEPENDENT_COMPONENTS_JUSTIFIED",
    "OVERLAP_UNKNOWN_BLOCKED",
}


def audit_cross_frame_repeatability_relationship(
    local_component_ids: Any,
    portal_global_component_ids: Any,
    shared_contexts: Any,
    assessments: Any,
    source_model: Any,
    normalized_covariance_records: Any = None,
) -> dict[str, Any]:
    """Require an evidence-backed local/portal repeatability relationship.

    The two coordinate frames are never assumed independent just because their
    observation batches are separate. Every component on both sides must be
    covered by an explicit relationship assessment and that assessment must
    agree with source-parameter ownership and the actual covariance structure.
    """
    result: dict[str, Any] = {
        "status": "NOT_APPLICABLE_NO_REPEATABILITY_IN_BOTH_FRAMES",
        "assessment_count": 0,
        "relationship_counts": {},
        "local_component_count": 0,
        "portal_global_component_count": 0,
        "shared_context_count": 0,
        "shared_contexts": [],
        "same_component_count": 0,
        "correlated_component_pair_count": 0,
        "independent_component_pair_count": 0,
        "unresolved_component_pair_count": 0,
        "assessment_summaries": [],
        "missing": [],
        "issues": [],
    }
    missing: list[str] = []
    issues: list[str] = []

    def _ids(value: Any, field: str) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
            missing.append(field)
            return []
        normalized = [item.strip() for item in value]
        if len(set(normalized)) != len(normalized):
            issues.append(f"DUPLICATE_COMPONENT_IDS:{field}")
        return normalized

    local_ids = _ids(local_component_ids, "local_repeatability_component_ids")
    portal_ids = _ids(portal_global_component_ids, "portal_global_repeatability_component_ids")
    if not local_ids or not portal_ids:
        result.update({
            "local_component_count": len(local_ids),
            "portal_global_component_count": len(portal_ids),
            "missing": sorted(set(missing)),
            "issues": sorted(set(issues)),
        })
        if missing or issues:
            result["status"] = "BLOCKED_INCOMPLETE_OR_INVALID_CROSS_FRAME_REPEATABILITY"
        return result

    if isinstance(shared_contexts, list):
        normalized_contexts = [item for item in shared_contexts if isinstance(item, dict)]
        if len(normalized_contexts) != len(shared_contexts):
            issues.append("SHARED_REPEATABILITY_CONTEXTS_MUST_BE_OBJECTS")
    else:
        missing.append("shared_repeatability_contexts")
        normalized_contexts = []

    if not isinstance(assessments, list) or not assessments:
        missing.append("cross_frame_repeatability_assessments")
        assessments = []

    blocks = source_model.get("source_blocks") if isinstance(source_model, dict) else None
    if not isinstance(blocks, list):
        missing.append("uncertainty_source_model.source_blocks")
        blocks = []
    block_by_id = {
        block.get("source_id"): block for block in blocks
        if isinstance(block, dict) and isinstance(block.get("source_id"), str)
    }
    component_to_parameter: dict[str, tuple[str, str, dict[str, Any], int]] = {}
    component_parameter_duplicates: set[str] = set()
    for block in blocks:
        if not isinstance(block, dict):
            continue
        source_id = block.get("source_id")
        parameter_ids = block.get("source_parameter_ids")
        component_mapping = block.get("source_parameter_random_component_ids")
        if not isinstance(parameter_ids, list) or not isinstance(component_mapping, list) or len(parameter_ids) != len(component_mapping):
            continue
        for index, (parameter_id, components) in enumerate(zip(parameter_ids, component_mapping)):
            if not isinstance(parameter_id, str) or not isinstance(components, list):
                continue
            for component_id in components:
                if not isinstance(component_id, str) or not component_id.strip():
                    continue
                key = component_id.strip()
                if key in component_to_parameter:
                    component_parameter_duplicates.add(key)
                else:
                    component_to_parameter[key] = (source_id, parameter_id, block, index)
    for component_id in sorted(component_parameter_duplicates):
        issues.append(f"RANDOM_COMPONENT_MAPPED_TO_MULTIPLE_SOURCE_PARAMETERS:{component_id}")

    try:
        if not isinstance(source_model, dict):
            raise TypeError("source model must be an object")
        canonical_source_model = json.dumps(source_model, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
        current_source_model_sha256 = hashlib.sha256(canonical_source_model.encode("utf-8")).hexdigest()
    except (TypeError, ValueError):
        current_source_model_sha256 = None
        issues.append("CROSS_FRAME_REPEATABILITY_SOURCE_MODEL_NOT_CANONICAL_JSON")

    covariance_evidence = normalized_covariance_records if isinstance(normalized_covariance_records, list) else []
    covariance_evidence_keys = {
        (item.get("source_id"), item.get("source_parameter_id_a"), item.get("source_parameter_id_b"))
        for item in covariance_evidence if isinstance(item, dict)
    }
    if isinstance(source_model, dict):
        between_relationship = source_model.get("between_block_relationship")
        between_evidence = source_model.get("between_block_independence_evidence_reference")
    else:
        between_relationship = None
        between_evidence = None

    covered_local: set[str] = set()
    covered_portal: set[str] = set()
    relationship_counts: dict[str, int] = {}
    summaries: list[dict[str, Any]] = []
    seen_assessment_ids: set[str] = set()
    same_count = correlated_count = independent_count = unresolved_count = 0

    for index, record in enumerate(assessments):
        prefix = f"cross_frame_repeatability_assessments[{index}]"
        if not isinstance(record, dict):
            issues.append(f"{prefix}_NOT_AN_OBJECT")
            continue
        assessment_id = record.get("assessment_id")
        if not isinstance(assessment_id, str) or not assessment_id.strip():
            missing.append(f"{prefix}.assessment_id")
        elif assessment_id.strip() in seen_assessment_ids:
            issues.append(f"DUPLICATE_CROSS_FRAME_REPEATABILITY_ASSESSMENT_ID:{assessment_id}")
        else:
            seen_assessment_ids.add(assessment_id.strip())
        local_group = _ids(record.get("local_component_ids"), f"{prefix}.local_component_ids")
        portal_group = _ids(record.get("portal_global_component_ids"), f"{prefix}.portal_global_component_ids")
        if not local_group or not portal_group:
            missing.append(f"{prefix}.nonempty_component_pair")
        for component_id in local_group:
            if component_id not in local_ids:
                issues.append(f"ASSESSMENT_REFERENCES_UNKNOWN_LOCAL_REPEATABILITY_COMPONENT:{assessment_id}:{component_id}")
            if component_id in covered_local:
                issues.append(f"LOCAL_REPEATABILITY_COMPONENT_ASSESSED_MORE_THAN_ONCE:{component_id}")
            covered_local.add(component_id)
        for component_id in portal_group:
            if component_id not in portal_ids:
                issues.append(f"ASSESSMENT_REFERENCES_UNKNOWN_PORTAL_REPEATABILITY_COMPONENT:{assessment_id}:{component_id}")
            if component_id in covered_portal:
                issues.append(f"PORTAL_REPEATABILITY_COMPONENT_ASSESSED_MORE_THAN_ONCE:{component_id}")
            covered_portal.add(component_id)

        relationship = record.get("relationship")
        if relationship not in CROSS_FRAME_RELATIONSHIPS:
            issues.append(f"INVALID_CROSS_FRAME_REPEATABILITY_RELATIONSHIP:{assessment_id}")
            continue
        relationship_counts[relationship] = relationship_counts.get(relationship, 0) + 1
        for field in ("evidence_reference", "review_authority", "assessed_on", "source_model_sha256"):
            value = record.get(field)
            if not isinstance(value, str) or not value.strip():
                missing.append(f"{prefix}.{field}")
        supplied_model_sha256 = record.get("source_model_sha256")
        if isinstance(supplied_model_sha256, str) and supplied_model_sha256.strip() and current_source_model_sha256 is not None:
            if supplied_model_sha256.strip() != current_source_model_sha256:
                issues.append(f"CROSS_FRAME_REPEATABILITY_ASSESSMENT_SOURCE_MODEL_HASH_MISMATCH:{assessment_id}")
        assessed_on = record.get("assessed_on")
        if isinstance(assessed_on, str) and assessed_on.strip():
            import datetime
            try:
                parsed = datetime.date.fromisoformat(assessed_on)
                if parsed.isoformat() != assessed_on:
                    raise ValueError
            except ValueError:
                issues.append(f"INVALID_CROSS_FRAME_REPEATABILITY_ASSESSMENT_DATE:{assessment_id}")

        source_locations: dict[str, tuple[str, str, dict[str, Any], int]] = {}
        for component_id in local_group + portal_group:
            location = component_to_parameter.get(component_id)
            if location is None:
                missing.append(f"source_model_component_mapping[{component_id}]")
            else:
                source_locations[component_id] = location

        if relationship == "OVERLAP_UNKNOWN_BLOCKED":
            unresolved_count += len(local_group) * len(portal_group)
            issues.append(f"CROSS_FRAME_REPEATABILITY_OVERLAP_UNKNOWN:{assessment_id}")
        elif relationship == "SAME_RANDOM_COMPONENT_MODELLED_ONCE":
            if set(local_group) != set(portal_group):
                issues.append(f"SAME_RANDOM_COMPONENT_ASSESSMENT_REQUIRES_IDENTICAL_COMPONENT_SETS:{assessment_id}")
            for component_id in sorted(set(local_group) & set(portal_group)):
                location = source_locations.get(component_id)
                if location is None:
                    continue
                source_id, parameter_id, block, parameter_index = location
                frame_targets: set[str] = set()
                effects = block.get("effects")
                if not isinstance(effects, list):
                    missing.append(f"source_blocks[{source_id}].effects")
                    continue
                for effect in effects:
                    if not isinstance(effect, dict):
                        continue
                    target = effect.get("target_parameter")
                    coefficients = effect.get("sensitivity_coefficients")
                    if (
                        isinstance(target, str) and isinstance(coefficients, list)
                        and parameter_index < len(coefficients)
                        and isinstance(coefficients[parameter_index], (int, float))
                        and not isinstance(coefficients[parameter_index], bool)
                        and math.isfinite(float(coefficients[parameter_index]))
                        and float(coefficients[parameter_index]) != 0.0
                    ):
                        if target.startswith("local:"):
                            frame_targets.add("LOCAL")
                        elif target.startswith("portal_global:"):
                            frame_targets.add("PORTAL_GLOBAL")
                if frame_targets != {"LOCAL", "PORTAL_GLOBAL"}:
                    issues.append(f"SHARED_RANDOM_COMPONENT_MUST_SENSITIZE_BOTH_FRAMES:{component_id}")
                else:
                    same_count += 1
        elif relationship == "CORRELATED_DISTINCT_COMPONENTS_IN_JOINT_COVARIANCE":
            if set(local_group) & set(portal_group):
                issues.append(f"CORRELATED_DISTINCT_COMPONENTS_MUST_HAVE_DISTINCT_IDS:{assessment_id}")
            source_ids = {item[0] for item in source_locations.values()}
            declared_block_id = record.get("source_block_id")
            if not isinstance(declared_block_id, str) or not declared_block_id.strip():
                missing.append(f"{prefix}.source_block_id")
            elif source_ids != {declared_block_id.strip()}:
                issues.append(f"CORRELATED_COMPONENTS_NOT_IN_DECLARED_JOINT_BLOCK:{assessment_id}")
            block = block_by_id.get(declared_block_id)
            if block is None:
                missing.append(f"source_blocks[{declared_block_id}]")
            elif block.get("within_block_relationship") != "FULL_COVARIANCE_MATRIX":
                issues.append(f"CORRELATED_COMPONENTS_REQUIRE_FULL_COVARIANCE_MATRIX:{assessment_id}")
            else:
                parameter_ids = block.get("source_parameter_ids", [])
                covariance_matrix = block.get("source_covariance_matrix")
                local_parameters = {source_locations[item][1] for item in local_group if item in source_locations}
                portal_parameters = {source_locations[item][1] for item in portal_group if item in source_locations}
                if not isinstance(covariance_matrix, list) or len(covariance_matrix) != len(parameter_ids):
                    missing.append(f"source_blocks[{declared_block_id}].source_covariance_matrix")
                else:
                    nonzero_cross_term = False
                    all_cross_terms_nonzero = True
                    for local_parameter in local_parameters:
                        for portal_parameter in portal_parameters:
                            try:
                                i_a = parameter_ids.index(local_parameter)
                                i_b = parameter_ids.index(portal_parameter)
                                value = covariance_matrix[i_a][i_b]
                            except (ValueError, IndexError, TypeError):
                                issues.append(f"CROSS_FRAME_COVARIANCE_PARAMETER_INDEX_INVALID:{declared_block_id}:{local_parameter}:{portal_parameter}")
                                continue
                            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                                issues.append(f"CROSS_FRAME_COVARIANCE_VALUE_INVALID:{declared_block_id}:{local_parameter}:{portal_parameter}")
                                continue
                            if float(value) != 0.0:
                                nonzero_cross_term = True
                            else:
                                all_cross_terms_nonzero = False
                            a, b = sorted((local_parameter, portal_parameter), key=lambda item: parameter_ids.index(item))
                            key = (declared_block_id, a, b)
                            if key not in covariance_evidence_keys:
                                missing.append(f"cross_frame_covariance_evidence[{declared_block_id}:{a}:{b}]")
                    if not nonzero_cross_term:
                        issues.append(f"CORRELATED_RELATIONSHIP_HAS_NO_NONZERO_CROSS_FRAME_COVARIANCE:{assessment_id}")
                    elif not all_cross_terms_nonzero:
                        issues.append(f"CORRELATED_RELATIONSHIP_GROUP_CONTAINS_ZERO_CROSS_TERMS_SPLIT_ASSESSMENTS:{assessment_id}")
                if isinstance(block.get("covariance_evidence_reference"), str) and block["covariance_evidence_reference"].strip():
                    correlated_count += len(local_group) * len(portal_group)
                else:
                    missing.append(f"source_blocks[{declared_block_id}].covariance_evidence_reference")
        elif relationship == "INDEPENDENT_COMPONENTS_JUSTIFIED":
            if set(local_group) & set(portal_group):
                issues.append(f"INDEPENDENT_COMPONENTS_MUST_HAVE_DISTINCT_IDS:{assessment_id}")
            for local_component in local_group:
                for portal_component in portal_group:
                    local_location = source_locations.get(local_component)
                    portal_location = source_locations.get(portal_component)
                    if local_location is None or portal_location is None:
                        continue
                    local_source, local_parameter, local_block, local_index = local_location
                    portal_source, portal_parameter, portal_block, portal_index = portal_location
                    if local_source == portal_source:
                        relationship_in_block = local_block.get("within_block_relationship")
                        if relationship_in_block == "INDEPENDENT_SOURCE_PARAMETERS":
                            if not isinstance(local_block.get("within_block_independence_evidence_reference"), str) or not local_block["within_block_independence_evidence_reference"].strip():
                                missing.append(f"source_blocks[{local_source}].within_block_independence_evidence_reference")
                        elif relationship_in_block == "FULL_COVARIANCE_MATRIX":
                            matrix = local_block.get("source_covariance_matrix")
                            parameter_ids = local_block.get("source_parameter_ids", [])
                            try:
                                covariance_value = matrix[parameter_ids.index(local_parameter)][parameter_ids.index(portal_parameter)]
                            except (TypeError, IndexError, ValueError):
                                issues.append(f"INDEPENDENCE_COVARIANCE_PARAMETER_INDEX_INVALID:{local_source}:{local_parameter}:{portal_parameter}")
                                continue
                            if isinstance(covariance_value, bool) or not isinstance(covariance_value, (int, float)) or float(covariance_value) != 0.0:
                                issues.append(f"INDEPENDENT_COMPONENTS_HAVE_NONZERO_COVARIANCE:{local_source}:{local_parameter}:{portal_parameter}")
                            a, b = sorted((local_parameter, portal_parameter), key=lambda item: parameter_ids.index(item))
                            if (local_source, a, b) not in covariance_evidence_keys:
                                missing.append(f"cross_frame_zero_covariance_evidence[{local_source}:{a}:{b}]")
                        else:
                            issues.append(f"UNSUPPORTED_WITHIN_BLOCK_INDEPENDENCE_DECLARATION:{local_source}")
                    else:
                        if between_relationship != "INDEPENDENT_SOURCE_BLOCKS" or not isinstance(between_evidence, str) or not between_evidence.strip():
                            issues.append(f"CROSS_FRAME_COMPONENTS_IN_DIFFERENT_BLOCKS_WITHOUT_INDEPENDENCE_BASIS:{local_source}:{portal_source}")
                        for source_id, source_block in ((local_source, local_block), (portal_source, portal_block)):
                            if not isinstance(source_block.get("independence_basis_reference"), str) or not source_block["independence_basis_reference"].strip():
                                missing.append(f"source_blocks[{source_id}].independence_basis_reference")
            independent_count += len(local_group) * len(portal_group)

        summaries.append({
            "assessment_id": assessment_id.strip() if isinstance(assessment_id, str) else None,
            "relationship": relationship,
            "local_component_ids": local_group,
            "portal_global_component_ids": portal_group,
            "source_block_id": record.get("source_block_id"),
            "evidence_reference": record.get("evidence_reference"),
            "source_model_sha256": record.get("source_model_sha256"),
        })

    for component_id in sorted(set(local_ids) - covered_local):
        missing.append(f"cross_frame_assessment_for_local_component[{component_id}]")
    for component_id in sorted(set(portal_ids) - covered_portal):
        missing.append(f"cross_frame_assessment_for_portal_global_component[{component_id}]")
    for component_id in sorted(covered_local - set(local_ids)):
        issues.append(f"CROSS_FRAME_ASSESSMENT_LOCAL_COMPONENT_SET_MISMATCH:{component_id}")
    for component_id in sorted(covered_portal - set(portal_ids)):
        issues.append(f"CROSS_FRAME_ASSESSMENT_PORTAL_COMPONENT_SET_MISMATCH:{component_id}")

    result.update({
        "status": "INVALID_CROSS_FRAME_REPEATABILITY_RELATIONSHIP" if issues else "BLOCKED_INCOMPLETE_CROSS_FRAME_REPEATABILITY_RELATIONSHIP" if missing else "CROSS_FRAME_REPEATABILITY_RELATIONSHIP_REVIEW_REQUIRED",
        "assessment_count": len(summaries),
        "relationship_counts": relationship_counts,
        "local_component_count": len(local_ids),
        "portal_global_component_count": len(portal_ids),
        "shared_context_count": len(normalized_contexts),
        "shared_contexts": normalized_contexts,
        "source_model_sha256": current_source_model_sha256,
        "same_component_count": same_count,
        "correlated_component_pair_count": correlated_count,
        "independent_component_pair_count": independent_count,
        "unresolved_component_pair_count": unresolved_count,
        "assessment_summaries": summaries,
        "missing": sorted(set(missing)),
        "issues": sorted(set(issues)),
    })
    return result
