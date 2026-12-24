#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed screening of shared systematic effects for TR24x5 V3 registration.

This audits traceability and source-block mapping. It does not estimate physical
uncertainties, infer sensitivities, establish distributions, or approve a budget.
"""
from __future__ import annotations

import hashlib
import json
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
    physical_source_to_block: dict[str, str] = {}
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
        if correction_status == "CORRECTION_NOT_APPLICABLE" and not _text(effect.get("correction_not_applicable_rationale")):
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
        if source_block is not None:
            block_effects = source_block.get("effects") if isinstance(source_block.get("effects"), list) else []
            block_targets = {
                item.get("target_parameter") for item in block_effects
                if isinstance(item, dict) and _text(item.get("target_parameter"))
            }
            target_set = set(target_parameter_order) if isinstance(target_parameter_order, list) else set()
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

    overlap = registered_blocks & excluded_blocks
    for block_id in sorted(overlap):
        issues.append(f"SOURCE_BLOCK_BOTH_REGISTERED_AND_EXCLUDED:{block_id}")
    unaccounted = set(block_by_id) - registered_blocks - excluded_blocks
    for block_id in sorted(unaccounted):
        missing.append(f"source_block_accounting[{block_id}]")

    summary["effect_count"] = len(effect_ids)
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
