#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed screening of shared systematic effects for TR24x5 V3 registration.

This audits traceability and source-block mapping. It does not estimate physical
uncertainties, infer sensitivities, establish distributions, or approve a budget.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any

SCHEMA = "tr24x5_v3_systematic_source_register_v1"
SOURCE_MODEL_SCHEMA = "tr24x5_v3_registration_uncertainty_source_model_v1"
CATEGORIES = (
    "INSTRUMENT_CALIBRATION",
    "INSTRUMENT_SCALE",
    "DATUM_REALIZATION",
    "REPOSITIONING_AND_SETUP",
    "THERMAL_AND_ENVIRONMENT",
    "OTHER_SYSTEMATIC_EFFECTS",
)
ASSESSMENT_STATES = {"MODELLED", "ASSESSED_NO_MATERIAL_CONTRIBUTION", "NOT_ASSESSED"}
SCOPES = {"DATUM_SPECIFIC", "MULTI_DATUM", "CROSS_FRAME", "NETWORK_WIDE"}
FRAMES = {"LOCAL", "PORTAL_GLOBAL", "GLOBAL_TRANSFORM"}
CORRECTION_STATES = {
    "CORRECTION_APPLIED_RESIDUAL_UNCERTAINTY",
    "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL",
    "CORRECTION_NOT_APPLICABLE",
}
CATEGORY_FIELDS = {
    "INSTRUMENT_CALIBRATION": ("instrument_id", "calibration_certificate_reference", "measurand_or_parameter"),
    "INSTRUMENT_SCALE": ("instrument_id", "scale_basis_reference", "scale_definition"),
    "DATUM_REALIZATION": ("datum_id", "realization_method_reference"),
    "REPOSITIONING_AND_SETUP": ("station_or_setup_id", "repositioning_protocol_reference"),
    "THERMAL_AND_ENVIRONMENT": ("temperature_observation_reference", "thermal_model_reference", "material_or_component_reference"),
    "OTHER_SYSTEMATIC_EFFECTS": ("source_type_detail", "applicability_rationale_reference"),
}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _canonical_sha256(value: Any) -> str | None:
    try:
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        return None
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def audit_systematic_source_register(
    register: Any,
    source_model: Any,
    target_parameter_order: list[str],
) -> dict[str, Any]:
    """Validate source screening, shared-source grouping and evidence linkage."""
    missing: list[str] = []
    issues: list[str] = []
    summary: dict[str, Any] = {
        "schema": SCHEMA,
        "status": "BLOCKED_MISSING_SYSTEMATIC_SOURCE_REGISTER",
        "register_sha256": None,
        "source_model_sha256": _canonical_sha256(source_model),
        "category_count": len(CATEGORIES),
        "category_statuses": {},
        "effect_count": 0,
        "correction_event_count": 0,
        "correction_parameter_mapping_count": 0,
        "registered_source_block_ids": [],
        "excluded_source_block_ids": [],
        "physical_source_count": 0,
        "review_authority": None,
    }
    if not isinstance(register, dict):
        missing.append("systematic_source_register")
        summary["missing"] = missing
        summary["issues"] = issues
        return summary

    summary["register_sha256"] = _canonical_sha256(register)
    if summary["register_sha256"] is None:
        issues.append("SYSTEMATIC_SOURCE_REGISTER_NOT_CANONICAL_JSON")
    if register.get("schema") != SCHEMA:
        issues.append("UNSUPPORTED_SYSTEMATIC_SOURCE_REGISTER_SCHEMA")
    if (
        not isinstance(target_parameter_order, list)
        or not target_parameter_order
        or any(not _text(item) for item in target_parameter_order)
    ):
        issues.append("REGISTRATION_UNCERTAINTY_TARGET_PARAMETER_ORDER_INVALID")
        target_parameter_order = []
    elif len(set(target_parameter_order)) != len(target_parameter_order):
        issues.append("REGISTRATION_UNCERTAINTY_TARGET_PARAMETER_ORDER_HAS_DUPLICATES")
    if not _text(register.get("review_authority")):
        missing.append("systematic_source_register.review_authority")
    else:
        summary["review_authority"] = register["review_authority"].strip()
    if not isinstance(source_model, dict) or source_model.get("schema") != SOURCE_MODEL_SCHEMA:
        missing.append("registration_uncertainty_source_model")
        blocks: list[dict[str, Any]] = []
    else:
        blocks = source_model.get("source_blocks") if isinstance(source_model.get("source_blocks"), list) else []
    expected_hash = summary["source_model_sha256"]
    if not _text(register.get("source_model_sha256")):
        missing.append("systematic_source_register.source_model_sha256")
    elif expected_hash and register["source_model_sha256"].strip() != expected_hash:
        issues.append("SYSTEMATIC_REGISTER_SOURCE_MODEL_HASH_MISMATCH")

    block_by_id: dict[str, dict[str, Any]] = {}
    for index, block in enumerate(blocks):
        if not isinstance(block, dict) or not _text(block.get("source_id")):
            issues.append(f"SOURCE_MODEL_BLOCK_ID_INVALID:{index}")
            continue
        block_id = block["source_id"].strip()
        if block_id in block_by_id:
            issues.append(f"DUPLICATE_SOURCE_MODEL_BLOCK_ID:{block_id}")
        block_by_id[block_id] = block

    assessments = register.get("category_assessments")
    if not isinstance(assessments, list):
        missing.append("systematic_source_register.category_assessments")
        assessments = []
    assessment_by_category: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(assessments):
        if not isinstance(item, dict):
            issues.append(f"CATEGORY_ASSESSMENT_NOT_AN_OBJECT:{index}")
            continue
        category = item.get("category")
        if category not in CATEGORIES:
            issues.append(f"UNKNOWN_SYSTEMATIC_SOURCE_CATEGORY:{category}")
            continue
        if category in assessment_by_category:
            issues.append(f"DUPLICATE_SYSTEMATIC_SOURCE_CATEGORY_ASSESSMENT:{category}")
            continue
        assessment_by_category[category] = item
    for category in CATEGORIES:
        item = assessment_by_category.get(category)
        if item is None:
            missing.append(f"systematic_source_register.category_assessments[{category}]")
            summary["category_statuses"][category] = "MISSING"
            continue
        state = item.get("assessment_status")
        summary["category_statuses"][category] = state
        if not isinstance(state, str) or state not in ASSESSMENT_STATES:
            issues.append(f"INVALID_SYSTEMATIC_CATEGORY_ASSESSMENT_STATUS:{category}")
            continue
        if not _text(item.get("assessment_reference")):
            missing.append(f"category_assessments.{category}.assessment_reference")
        if not _text(item.get("review_authority")):
            missing.append(f"category_assessments.{category}.review_authority")
        if state == "NOT_ASSESSED":
            missing.append(f"category_assessments.{category}.complete_source_screening")
        elif state == "ASSESSED_NO_MATERIAL_CONTRIBUTION":
            for field in ("no_material_contribution_rationale", "no_material_contribution_evidence_reference"):
                if not _text(item.get(field)):
                    missing.append(f"category_assessments.{category}.{field}")

    effects = register.get("systematic_effects")
    if not isinstance(effects, list):
        missing.append("systematic_source_register.systematic_effects")
        effects = []
    effect_ids: set[str] = set()
    correction_event_ids: set[str] = set()
    physical_source_to_block: dict[str, str] = {}
    correction_parameter_effects: set[tuple[str, str, str]] = set()
    registered_blocks: set[str] = set()
    effects_by_category: dict[str, int] = {category: 0 for category in CATEGORIES}
    for index, effect in enumerate(effects):
        prefix = f"systematic_effects[{index}]"
        if not isinstance(effect, dict):
            issues.append(f"{prefix}_NOT_AN_OBJECT")
            continue
        effect_id = effect.get("effect_id")
        physical_id = effect.get("physical_source_id")
        block_id = effect.get("source_block_id")
        category = effect.get("category")
        if not _text(effect_id):
            missing.append(f"{prefix}.effect_id")
        elif effect_id.strip() in effect_ids:
            issues.append(f"DUPLICATE_SYSTEMATIC_EFFECT_ID:{effect_id}")
        else:
            effect_ids.add(effect_id.strip())
        if not _text(physical_id):
            missing.append(f"{prefix}.physical_source_id")
        if not _text(block_id):
            missing.append(f"{prefix}.source_block_id")
        elif block_id.strip() not in block_by_id:
            issues.append(f"SYSTEMATIC_EFFECT_REFERENCES_UNKNOWN_SOURCE_BLOCK:{block_id}")
        else:
            registered_blocks.add(block_id.strip())
        if not isinstance(category, str) or category not in CATEGORIES:
            issues.append(f"UNKNOWN_SYSTEMATIC_EFFECT_CATEGORY:{category}")
        else:
            effects_by_category[category] += 1
            for field in CATEGORY_FIELDS[category]:
                if not _text(effect.get(field)):
                    missing.append(f"{prefix}.{field}")
        if _text(physical_id) and _text(block_id):
            normalized_physical = physical_id.strip()
            normalized_block = block_id.strip()
            previous_block = physical_source_to_block.get(normalized_physical)
            if previous_block is not None and previous_block != normalized_block:
                issues.append(f"CORRELATED_PHYSICAL_SOURCE_SPLIT_ACROSS_BLOCKS:{normalized_physical}")
            else:
                physical_source_to_block[normalized_physical] = normalized_block

        for field in ("effect_reference", "influence_model_reference", "source_covariance_evidence_reference", "correction_status_evidence_reference"):
            if not _text(effect.get(field)):
                missing.append(f"{prefix}.{field}")
        correction_status = effect.get("correction_status")
        if not isinstance(correction_status, str) or correction_status not in CORRECTION_STATES:
            issues.append(f"INVALID_SYSTEMATIC_CORRECTION_STATUS:{effect_id}")
        correction_event_id = effect.get("correction_event_id")
        if correction_status in {"CORRECTION_APPLIED_RESIDUAL_UNCERTAINTY", "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL"}:
            if not _text(correction_event_id):
                missing.append(f"{prefix}.correction_event_id")
            elif correction_event_id.strip() in correction_event_ids:
                issues.append(f"DUPLICATE_CORRECTION_EVENT_ID_ACROSS_EFFECTS:{correction_event_id}")
            else:
                correction_event_ids.add(correction_event_id.strip())
        elif correction_status == "CORRECTION_NOT_APPLICABLE":
            if correction_event_id is not None:
                issues.append(f"NOT_APPLICABLE_CORRECTION_MUST_NOT_HAVE_EVENT_ID:{effect_id}")
            if not _text(effect.get("correction_not_applicable_rationale")):
                missing.append(f"{prefix}.correction_not_applicable_rationale")

        scope = effect.get("effect_scope")
        datum_ids = effect.get("affected_datum_ids")
        frames = effect.get("affected_coordinate_frames")
        if not isinstance(scope, str) or scope not in SCOPES:
            issues.append(f"INVALID_SYSTEMATIC_EFFECT_SCOPE:{effect_id}")
        if not isinstance(datum_ids, list) or not datum_ids or any(not _text(x) for x in datum_ids):
            missing.append(f"{prefix}.affected_datum_ids")
            datum_ids = []
        elif len(set(datum_ids)) != len(datum_ids):
            issues.append(f"DUPLICATE_AFFECTED_DATUM_IDS:{effect_id}")
        if (
            not isinstance(frames, list)
            or not frames
            or any(not isinstance(frame, str) or frame not in FRAMES for frame in frames)
        ):
            issues.append(f"INVALID_AFFECTED_COORDINATE_FRAMES:{effect_id}")
            frames = []
        elif len(set(frames)) != len(frames):
            issues.append(f"DUPLICATE_AFFECTED_COORDINATE_FRAMES:{effect_id}")
        if scope == "DATUM_SPECIFIC" and len(datum_ids) != 1:
            issues.append(f"DATUM_SPECIFIC_EFFECT_MUST_NAME_ONE_DATUM:{effect_id}")
        if scope in {"MULTI_DATUM", "NETWORK_WIDE"} and len(datum_ids) < 2:
            issues.append(f"SHARED_DATUM_EFFECT_MUST_NAME_MULTIPLE_DATUMS:{effect_id}")
        if scope == "CROSS_FRAME" and not {"LOCAL", "PORTAL_GLOBAL"}.issubset(set(frames)):
            issues.append(f"CROSS_FRAME_EFFECT_MUST_COVER_LOCAL_AND_PORTAL_GLOBAL:{effect_id}")

        source_block = block_by_id.get(block_id.strip()) if _text(block_id) else None
        correction_parameter_ids = effect.get("correction_source_parameter_ids")
        if not isinstance(correction_parameter_ids, list) or not correction_parameter_ids or any(not _text(item) for item in correction_parameter_ids):
            missing.append(f"{prefix}.correction_source_parameter_ids")
            correction_parameter_ids = []
        elif len(set(correction_parameter_ids)) != len(correction_parameter_ids):
            issues.append(f"DUPLICATE_CORRECTION_SOURCE_PARAMETER_IDS:{effect_id}")
        if source_block is not None:
            source_parameter_ids = source_block.get("source_parameter_ids")
            if not isinstance(source_parameter_ids, list) or any(not _text(item) for item in source_parameter_ids):
                missing.append(f"source_blocks[{block_id}].source_parameter_ids_for_correction_mapping")
                source_parameter_ids = []
            for parameter_id in correction_parameter_ids:
                if parameter_id not in source_parameter_ids:
                    issues.append(f"SYSTEMATIC_CORRECTION_REFERENCES_UNKNOWN_SOURCE_PARAMETER:{effect_id}:{parameter_id}")
                else:
                    summary["correction_parameter_mapping_count"] += 1
                    if _text(physical_id):
                        mapping_key = (physical_id.strip(), block_id.strip(), parameter_id.strip())
                        if mapping_key in correction_parameter_effects:
                            issues.append(
                                f"PHYSICAL_CORRECTION_PARAMETER_MAPPED_BY_MULTIPLE_EFFECTS:{physical_id}:{block_id}:{parameter_id}"
                            )
                        correction_parameter_effects.add(mapping_key)
            block_effects = source_block.get("effects") if isinstance(source_block.get("effects"), list) else []
            block_targets = {
                item.get("target_parameter") for item in block_effects
                if isinstance(item, dict) and _text(item.get("target_parameter"))
            }
            target_set = set(target_parameter_order) if isinstance(target_parameter_order, list) else set()
            for parameter_id in correction_parameter_ids:
                if parameter_id not in source_parameter_ids:
                    continue
                parameter_index = source_parameter_ids.index(parameter_id)
                relevant_nonzero_sensitivity = False
                for block_effect in block_effects:
                    if not isinstance(block_effect, dict) or not _text(block_effect.get("target_parameter")):
                        continue
                    target = block_effect["target_parameter"].strip()
                    if target not in target_set:
                        continue
                    target_frame_match = (
                        ("LOCAL" in frames and target.startswith("local:"))
                        or ("PORTAL_GLOBAL" in frames and target.startswith("portal_global:"))
                        or ("GLOBAL_TRANSFORM" in frames and target.startswith(("transform_rotation_global:", "transform_translation_global:")))
                    )
                    target_datum_match = (
                        target.startswith(("transform_rotation_global:", "transform_translation_global:"))
                        if "GLOBAL_TRANSFORM" in frames and target.startswith(("transform_rotation_global:", "transform_translation_global:"))
                        else any(f":{datum_id}:" in target for datum_id in datum_ids)
                    )
                    if not target_frame_match or not target_datum_match:
                        continue
                    coefficients = block_effect.get("sensitivity_coefficients")
                    if not isinstance(coefficients, list) or len(coefficients) != len(source_parameter_ids):
                        continue
                    coefficient = coefficients[parameter_index]
                    if (
                        not isinstance(coefficient, bool)
                        and isinstance(coefficient, (int, float))
                        and math.isfinite(float(coefficient))
                        and float(coefficient) != 0.0
                    ):
                        relevant_nonzero_sensitivity = True
                        break
                if not relevant_nonzero_sensitivity:
                    issues.append(
                        f"CORRECTION_PARAMETER_HAS_NO_NONZERO_SENSITIVITY_IN_EFFECT_SCOPE:{effect_id}:{parameter_id}"
                    )
            for frame in frames:
                if frame == "LOCAL" and not any(target.startswith("local:") for target in block_targets & target_set):
                    issues.append(f"SYSTEMATIC_BLOCK_HAS_NO_LOCAL_FRAME_EFFECT:{effect_id}")
                elif frame == "PORTAL_GLOBAL" and not any(target.startswith("portal_global:") for target in block_targets & target_set):
                    issues.append(f"SYSTEMATIC_BLOCK_HAS_NO_PORTAL_GLOBAL_EFFECT:{effect_id}")
                elif frame == "GLOBAL_TRANSFORM" and not any(target.startswith(("transform_rotation_global:", "transform_translation_global:")) for target in block_targets & target_set):
                    issues.append(f"SYSTEMATIC_BLOCK_HAS_NO_GLOBAL_TRANSFORM_EFFECT:{effect_id}")
            if "GLOBAL_TRANSFORM" not in frames:
                for datum_id in datum_ids:
                    if not any(
                        f":{datum_id}:" in target
                        for target in block_targets & target_set
                    ):
                        issues.append(f"SYSTEMATIC_BLOCK_DOES_NOT_AFFECT_DECLARED_DATUM:{effect_id}:{datum_id}")

    for category in CATEGORIES:
        item = assessment_by_category.get(category)
        if item is None:
            continue
        state = item.get("assessment_status")
        count = effects_by_category[category]
        if state == "MODELLED" and count == 0:
            missing.append(f"category_assessments.{category}.modelled_effect_record")
        elif state == "ASSESSED_NO_MATERIAL_CONTRIBUTION" and count > 0:
            issues.append(f"CATEGORY_MARKED_NO_CONTRIBUTION_BUT_HAS_EFFECTS:{category}")
        elif state == "NOT_ASSESSED" and count > 0:
            issues.append(f"CATEGORY_NOT_ASSESSED_BUT_HAS_EFFECTS:{category}")

    exclusions = register.get("source_blocks_outside_systematic_scope")
    if not isinstance(exclusions, list):
        missing.append("systematic_source_register.source_blocks_outside_systematic_scope")
        exclusions = []
    excluded_blocks: set[str] = set()
    for index, item in enumerate(exclusions):
        if not isinstance(item, dict):
            issues.append(f"SOURCE_BLOCK_EXCLUSION_NOT_AN_OBJECT:{index}")
            continue
        block_id = item.get("source_block_id")
        if not _text(block_id) or block_id.strip() not in block_by_id:
            issues.append(f"SOURCE_BLOCK_EXCLUSION_UNKNOWN_BLOCK:{block_id}")
            continue
        normalized_id = block_id.strip()
        if normalized_id in excluded_blocks:
            issues.append(f"DUPLICATE_SOURCE_BLOCK_EXCLUSION:{normalized_id}")
        excluded_blocks.add(normalized_id)
        for field in ("rationale", "evidence_reference", "review_authority"):
            if not _text(item.get(field)):
                missing.append(f"source_blocks_outside_systematic_scope[{normalized_id}].{field}")
        excluded_physical_ids = item.get("physical_source_ids")
        if (
            not isinstance(excluded_physical_ids, list)
            or not excluded_physical_ids
            or any(not _text(physical_source_id) for physical_source_id in excluded_physical_ids)
        ):
            missing.append(f"source_blocks_outside_systematic_scope[{normalized_id}].physical_source_ids")
            excluded_physical_ids = []
        elif len({physical_source_id.strip() for physical_source_id in excluded_physical_ids}) != len(excluded_physical_ids):
            issues.append(f"DUPLICATE_EXCLUDED_PHYSICAL_SOURCE_IDS:{normalized_id}")
        for physical_source_id in excluded_physical_ids:
            normalized_physical_id = physical_source_id.strip()
            previous_block = physical_source_to_block.get(normalized_physical_id)
            if previous_block is not None and previous_block != normalized_id:
                issues.append(f"CORRELATED_PHYSICAL_SOURCE_SPLIT_ACROSS_BLOCKS:{normalized_physical_id}")
            else:
                physical_source_to_block[normalized_physical_id] = normalized_id

    overlap = registered_blocks & excluded_blocks
    for block_id in sorted(overlap):
        issues.append(f"SOURCE_BLOCK_BOTH_REGISTERED_AND_EXCLUDED:{block_id}")
    unaccounted = set(block_by_id) - registered_blocks - excluded_blocks
    for block_id in sorted(unaccounted):
        missing.append(f"source_block_accounting[{block_id}]")

    summary["effect_count"] = len(effect_ids)
    summary["correction_event_count"] = len(correction_event_ids)
    summary["registered_source_block_ids"] = sorted(registered_blocks)
    summary["excluded_source_block_ids"] = sorted(excluded_blocks)
    summary["physical_source_count"] = len(physical_source_to_block)
    summary["missing"] = sorted(set(missing))
    summary["issues"] = sorted(set(issues))
    summary["status"] = (
        "INVALID_SYSTEMATIC_SOURCE_REGISTER" if issues
        else "BLOCKED_INCOMPLETE_SYSTEMATIC_SOURCE_REGISTER" if missing
        else "SYSTEMATIC_SOURCE_REGISTER_REVIEW_REQUIRED"
    )
    return summary


def audit_systematic_correction_mean_consistency(
    register: Any,
    source_model: Any,
    normalized_mean_evidence_records: Any,
) -> dict[str, Any]:
    """Cross-check systematic correction states against normalized source means.

    Effects explicitly map to source parameters through
    ``correction_source_parameter_ids``. The mean record is the independent
    evidence for the signed source mean and applied/unapplied correction state.
    """
    result: dict[str, Any] = {
        "status": "BLOCKED_MISSING_CORRECTION_MEAN_LINK_EVIDENCE",
        "link_count": 0,
        "correction_event_count": 0,
        "applied_correction_record_count": 0,
        "correction_record_reuse_count": 0,
        "unlinked_nonzero_mean_count": 0,
        "links": [],
        "missing": [],
        "issues": [],
    }
    missing: list[str] = []
    issues: list[str] = []
    if not isinstance(register, dict):
        missing.append("systematic_source_register")
        result["missing"] = missing
        return result
    blocks_value = source_model.get("source_blocks") if isinstance(source_model, dict) else None
    blocks = {
        block.get("source_id"): block for block in blocks_value or []
        if isinstance(block, dict) and _text(block.get("source_id"))
    } if isinstance(blocks_value, list) else {}
    if not isinstance(normalized_mean_evidence_records, list):
        missing.append("normalized_mean_correction_evidence_records")
        normalized_mean_evidence_records = []
    mean_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for index, record in enumerate(normalized_mean_evidence_records):
        if not isinstance(record, dict) or not _text(record.get("source_id")) or not _text(record.get("source_parameter_id")):
            issues.append(f"NORMALIZED_MEAN_EVIDENCE_RECORD_INVALID:{index}")
            continue
        key = (record["source_id"].strip(), record["source_parameter_id"].strip())
        if key in mean_by_key:
            issues.append(f"DUPLICATE_NORMALIZED_MEAN_EVIDENCE:{key[0]}:{key[1]}")
            continue
        mean_by_key[key] = record

    effects = register.get("systematic_effects")
    if not isinstance(effects, list):
        missing.append("systematic_source_register.systematic_effects")
        effects = []
    parameter_statuses: dict[tuple[str, str], set[str]] = {}
    parameter_event_ids: dict[tuple[str, str], set[str]] = {}
    correction_record_identity: dict[str, tuple[str, str, str]] = {}
    correction_event_ids_seen: set[str] = set()
    correction_event_effects: dict[str, tuple[str, str, str]] = {}
    correction_record_reuse_count = 0
    links: list[dict[str, Any]] = []
    for index, effect in enumerate(effects):
        if not isinstance(effect, dict):
            issues.append(f"SYSTEMATIC_EFFECT_NOT_AN_OBJECT_FOR_CORRECTION_LINK:{index}")
            continue
        effect_id = effect.get("effect_id")
        source_id = effect.get("source_block_id")
        state = effect.get("correction_status")
        correction_event_id = effect.get("correction_event_id")
        physical_source_id = effect.get("physical_source_id")
        parameter_ids = effect.get("correction_source_parameter_ids")
        if not _text(effect_id) or not _text(source_id):
            missing.append(f"systematic_effects[{index}].effect_id_or_source_block_id_for_correction_link")
            continue
        if state in {"CORRECTION_APPLIED_RESIDUAL_UNCERTAINTY", "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL"}:
            if not _text(correction_event_id):
                missing.append(f"systematic_effects[{index}].correction_event_id")
            else:
                normalized_event_id = correction_event_id.strip()
                correction_event_ids_seen.add(normalized_event_id)
                event_identity = (
                    effect_id.strip(),
                    source_id.strip(),
                    physical_source_id.strip() if _text(physical_source_id) else "<MISSING_PHYSICAL_SOURCE>",
                )
                previous_event_identity = correction_event_effects.get(normalized_event_id)
                if previous_event_identity is not None and previous_event_identity != event_identity:
                    issues.append(f"DUPLICATE_CORRECTION_EVENT_ID_ACROSS_EFFECTS:{normalized_event_id}")
                else:
                    correction_event_effects[normalized_event_id] = event_identity
        elif state == "CORRECTION_NOT_APPLICABLE" and correction_event_id is not None:
            issues.append(f"NOT_APPLICABLE_CORRECTION_HAS_EVENT_ID:{effect_id}")
        if not isinstance(parameter_ids, list) or not parameter_ids:
            missing.append(f"systematic_effects[{index}].correction_source_parameter_ids")
            continue
        block = blocks.get(source_id.strip())
        if block is None:
            issues.append(f"CORRECTION_MEAN_LINK_UNKNOWN_SOURCE_BLOCK:{effect_id}:{source_id}")
            continue
        block_parameter_ids = block.get("source_parameter_ids")
        if not isinstance(block_parameter_ids, list):
            missing.append(f"source_blocks[{source_id}].source_parameter_ids")
            continue
        means = block.get("source_mean_vector")
        if not isinstance(means, list) or len(means) != len(block_parameter_ids):
            missing.append(f"source_blocks[{source_id}].source_mean_vector")
            continue
        for parameter_id in parameter_ids:
            if not _text(parameter_id) or parameter_id not in block_parameter_ids:
                issues.append(f"CORRECTION_MEAN_LINK_UNKNOWN_SOURCE_PARAMETER:{effect_id}:{parameter_id}")
                continue
            key = (source_id.strip(), parameter_id.strip())
            parameter_statuses.setdefault(key, set()).add(state if isinstance(state, str) else "<INVALID>")
            if _text(correction_event_id):
                parameter_event_ids.setdefault(key, set()).add(correction_event_id.strip())
            record = mean_by_key.get(key)
            if record is None:
                missing.append(f"mean_evidence_for_systematic_effect_parameter[{effect_id}:{source_id}:{parameter_id}]")
                continue
            mean_index = block_parameter_ids.index(parameter_id)
            source_mean = means[mean_index]
            if isinstance(source_mean, bool) or not isinstance(source_mean, (int, float)):
                issues.append(f"SOURCE_MODEL_MEAN_INVALID_FOR_CORRECTION_LINK:{source_id}:{parameter_id}")
                continue
            is_zero = float(source_mean) == 0.0
            expected_applied = state == "CORRECTION_APPLIED_RESIDUAL_UNCERTAINTY"
            expected_semantics = (
                "ZERO_MEAN_SUPPORTED" if is_zero else
                "RESIDUAL_BIAS_AFTER_CORRECTION" if state == "CORRECTION_APPLIED_RESIDUAL_UNCERTAINTY" else
                "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL" if state == "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL" else
                "NO_APPLICABLE_CORRECTION_BIAS_MODELLED" if state == "CORRECTION_NOT_APPLICABLE" else
                "<INVALID>"
            )
            if record.get("correction_applied") is not expected_applied:
                issues.append(f"SYSTEMATIC_CORRECTION_APPLIED_STATE_MISMATCH:{effect_id}:{source_id}:{parameter_id}")
            if record.get("mean_semantics") != expected_semantics:
                issues.append(f"SYSTEMATIC_CORRECTION_MEAN_SEMANTICS_MISMATCH:{effect_id}:{source_id}:{parameter_id}")
            record_event_id = record.get("correction_event_id")
            expected_event_id = correction_event_id.strip() if _text(correction_event_id) else None
            if record_event_id != expected_event_id:
                issues.append(f"SYSTEMATIC_CORRECTION_EVENT_ID_MISMATCH:{effect_id}:{source_id}:{parameter_id}")
            if expected_applied and not _text(record.get("correction_record_reference")):
                missing.append(f"mean_evidence_for_systematic_effect_parameter[{effect_id}:{source_id}:{parameter_id}].correction_record_reference")
            correction_reference = record.get("correction_record_reference")
            if _text(correction_reference) and _text(record_event_id):
                identity = (record_event_id.strip(), source_id.strip(), physical_source_id.strip() if _text(physical_source_id) else "<MISSING>")
                previous_identity = correction_record_identity.get(correction_reference.strip())
                if previous_identity is not None and previous_identity != identity:
                    correction_record_reuse_count += 1
                    issues.append(f"CORRECTION_RECORD_REFERENCE_REUSED_ACROSS_EVENTS_OR_BLOCKS:{correction_reference}")
                else:
                    correction_record_identity[correction_reference.strip()] = identity
            links.append({
                "effect_id": effect_id.strip(),
                "source_id": source_id.strip(),
                "source_parameter_id": parameter_id.strip(),
                "correction_status": state,
                "reported_source_mean": float(record.get("reported_source_mean", source_mean)),
                "mean_semantics": record.get("mean_semantics"),
                "correction_applied": record.get("correction_applied"),
                "correction_event_id": record_event_id,
                "correction_record_reference": record.get("correction_record_reference"),
                "mean_model_reference": record.get("mean_model_reference"),
                "double_counting_assessment_reference": record.get("double_counting_assessment_reference"),
                "mean_evidence_record_id": record.get("mean_evidence_record_id"),
                "mean_evidence_reference": record.get("evidence_reference"),
                "mean_evidence_document_locator": record.get("document_locator"),
            })
    for (source_id, parameter_id), states in parameter_statuses.items():
        if len(states) > 1:
            issues.append(f"CONFLICTING_SYSTEMATIC_CORRECTION_STATUSES_FOR_SOURCE_PARAMETER:{source_id}:{parameter_id}")
    for (source_id, parameter_id), event_ids in parameter_event_ids.items():
        if len(event_ids) > 1:
            issues.append(f"SOURCE_PARAMETER_MAPPED_TO_MULTIPLE_CORRECTION_EVENTS:{source_id}:{parameter_id}")

    unlinked_nonzero_mean_count = 0
    mapped_parameter_keys = set(parameter_statuses)
    for block_index, block in enumerate(blocks_value or []):
        if not isinstance(block, dict) or not _text(block.get("source_id")):
            continue
        source_id = block["source_id"].strip()
        parameter_ids = block.get("source_parameter_ids")
        means = block.get("source_mean_vector")
        if not isinstance(parameter_ids, list) or not isinstance(means, list) or len(parameter_ids) != len(means):
            continue
        for parameter_id, mean_value in zip(parameter_ids, means):
            if not _text(parameter_id) or isinstance(mean_value, bool) or not isinstance(mean_value, (int, float)):
                continue
            if float(mean_value) != 0.0 and (source_id, parameter_id.strip()) not in mapped_parameter_keys:
                unlinked_nonzero_mean_count += 1
                issues.append(f"NONZERO_SOURCE_MEAN_NOT_LINKED_TO_SYSTEMATIC_EFFECT:{source_id}:{parameter_id}")

    result["links"] = links
    result["link_count"] = len(links)
    result["correction_event_count"] = len(correction_event_ids_seen)
    result["applied_correction_record_count"] = len(correction_record_identity)
    result["correction_record_reuse_count"] = correction_record_reuse_count
    result["unlinked_nonzero_mean_count"] = unlinked_nonzero_mean_count
    result["missing"] = sorted(set(missing))
    result["issues"] = sorted(set(issues))
    result["status"] = (
        "INVALID_SYSTEMATIC_CORRECTION_MEAN_LINK" if issues
        else "BLOCKED_INCOMPLETE_SYSTEMATIC_CORRECTION_MEAN_LINK" if missing
        else "SYSTEMATIC_CORRECTION_MEAN_LINK_REVIEW_REQUIRED"
    )
    return result
