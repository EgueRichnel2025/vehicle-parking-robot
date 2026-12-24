#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Normalize traceable uncertainty statements and reconcile them with source blocks.

No uncertainty distribution, correlation or physical sensitivity is inferred.
"""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any

SCHEMA = "tr24x5_v3_uncertainty_evidence_batch_v1"
SOURCE_MODEL_SCHEMA = "tr24x5_v3_registration_uncertainty_source_model_v1"
UNCERTAINTY_KINDS = {"STANDARD_UNCERTAINTY", "EXPANDED_UNCERTAINTY", "MAXIMUM_ERROR_BOUND"}
EVIDENCE_TYPES = {
    "CALIBRATION_CERTIFICATE", "MANUFACTURER_SPECIFICATION", "REPEATABILITY_STUDY",
    "ENVIRONMENTAL_LOG", "ENGINEERING_MODEL", "OTHER_TRACEABLE_EVIDENCE",
}
DISTRIBUTIONS = {"RECTANGULAR", "TRIANGULAR"}
COVARIANCE_RELATIONSHIPS = {"NONZERO_COVARIANCE_MODELLED", "ZERO_COVARIANCE_SUPPORTED"}
SENSITIVITY_RELATIONSHIPS = {"NONZERO_SENSITIVITY_MODELLED", "ZERO_SENSITIVITY_SUPPORTED"}
MEAN_SEMANTICS = {"RESIDUAL_BIAS_AFTER_CORRECTION", "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL", "NO_APPLICABLE_CORRECTION_BIAS_MODELLED", "ZERO_MEAN_SUPPORTED"}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _finite_positive(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        return False
    return math.isfinite(parsed) and parsed > 0.0


def canonical_sha256(value: Any) -> str | None:
    try:
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        return None
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def normalize_reported_uncertainty(record: dict[str, Any]) -> tuple[float | None, str | None]:
    """Return standard uncertainty and derivation code; do not guess missing models."""
    reported = record.get("reported_uncertainty")
    kind = record.get("reported_uncertainty_kind")
    if not _finite_positive(reported):
        return None, "REPORTED_UNCERTAINTY_MUST_BE_FINITE_AND_POSITIVE"
    value = float(reported)
    coverage_factor = record.get("coverage_factor")
    distribution = record.get("distribution_model")
    distribution_evidence = record.get("distribution_assumption_evidence_reference")

    if kind == "STANDARD_UNCERTAINTY":
        if coverage_factor is not None or distribution is not None or distribution_evidence is not None:
            return None, "STANDARD_UNCERTAINTY_MUST_NOT_DECLARE_EXPANSION_OR_BOUND_MODEL_FIELDS"
        normalized = value
        derivation = "IDENTITY_STANDARD_UNCERTAINTY"
    elif kind == "EXPANDED_UNCERTAINTY":
        if not _finite_positive(coverage_factor):
            return None, "EXPANDED_UNCERTAINTY_REQUIRES_FINITE_POSITIVE_COVERAGE_FACTOR"
        if distribution is not None or distribution_evidence is not None:
            return None, "EXPANDED_UNCERTAINTY_MUST_NOT_DECLARE_BOUND_DISTRIBUTION_FIELDS"
        normalized = value / float(coverage_factor)
        derivation = "DIVIDE_EXPANDED_UNCERTAINTY_BY_COVERAGE_FACTOR"
    elif kind == "MAXIMUM_ERROR_BOUND":
        if coverage_factor is not None:
            return None, "MAXIMUM_ERROR_BOUND_MUST_NOT_DECLARE_COVERAGE_FACTOR"
        if not isinstance(distribution, str) or distribution not in DISTRIBUTIONS:
            return None, "MAXIMUM_ERROR_BOUND_REQUIRES_RECTANGULAR_OR_TRIANGULAR_DISTRIBUTION"
        if not _text(distribution_evidence):
            return None, "MAXIMUM_ERROR_BOUND_REQUIRES_DISTRIBUTION_ASSUMPTION_EVIDENCE"
        divisor = math.sqrt(3.0) if distribution == "RECTANGULAR" else math.sqrt(6.0)
        normalized = value / divisor
        derivation = (
            "HALF_WIDTH_DIVIDED_BY_SQRT3_RECTANGULAR"
            if distribution == "RECTANGULAR"
            else "HALF_WIDTH_DIVIDED_BY_SQRT6_TRIANGULAR"
        )
    else:
        return None, "UNSUPPORTED_REPORTED_UNCERTAINTY_KIND"

    if not math.isfinite(normalized) or normalized <= 0.0:
        return None, "NORMALIZED_STANDARD_UNCERTAINTY_MUST_BE_FINITE_AND_POSITIVE"
    return normalized, derivation


def normalize_uncertainty_evidence_batch(
    batch: Any,
    source_model: Any,
) -> dict[str, Any]:
    """Normalize evidence records and verify exact parameter/diagonal mapping.

    One record is required for every source parameter mean and marginal random
    uncertainty. Mean records preserve correction semantics and anti-double-
    counting references. For a diagonal block the normalized uncertainty must
    equal its source standard uncertainty; for a full covariance block it must
    equal sqrt(C[j,j]). Every off-diagonal term, including an exact zero, and
    every sensitivity coefficient also requires explicit paired evidence.
    """
    result: dict[str, Any] = {
        "schema": SCHEMA,
        "status": "BLOCKED_MISSING_UNCERTAINTY_EVIDENCE_BATCH",
        "batch_sha256": None,
        "source_model_sha256": canonical_sha256(source_model),
        "source_model_reference": None,
        "review_authority": None,
        "evidence_record_count": 0,
        "normalized_record_count": 0,
        "expanded_uncertainty_conversion_count": 0,
        "maximum_error_bound_conversion_count": 0,
        "source_parameter_count": 0,
        "covariance_evidence_record_count": 0,
        "normalized_covariance_record_count": 0,
        "zero_covariance_evidence_count": 0,
        "nonzero_covariance_evidence_count": 0,
        "normalized_covariance_records": [],
        "sensitivity_evidence_record_count": 0,
        "normalized_sensitivity_evidence_record_count": 0,
        "zero_sensitivity_evidence_count": 0,
        "nonzero_sensitivity_evidence_count": 0,
        "normalized_sensitivity_evidence_records": [],
        "mean_evidence_record_count": 0,
        "normalized_mean_evidence_record_count": 0,
        "zero_mean_evidence_count": 0,
        "nonzero_mean_evidence_count": 0,
        "normalized_mean_evidence_records": [],
        "normalized_records": [],
        "missing": [],
        "issues": [],
    }
    missing: list[str] = []
    issues: list[str] = []
    if not isinstance(batch, dict):
        missing.append("uncertainty_evidence_batch")
        result["missing"] = missing
        result["issues"] = issues
        return result

    result["batch_sha256"] = canonical_sha256(batch)
    if result["batch_sha256"] is None:
        issues.append("UNCERTAINTY_EVIDENCE_BATCH_NOT_CANONICAL_JSON")
    if batch.get("schema") != SCHEMA:
        issues.append("UNSUPPORTED_UNCERTAINTY_EVIDENCE_BATCH_SCHEMA")
    for field, out_key in (("source_model_reference", "source_model_reference"), ("review_authority", "review_authority")):
        value = batch.get(field)
        if not _text(value):
            missing.append(f"uncertainty_evidence_batch.{field}")
        else:
            result[out_key] = value.strip()

    source_hash = result["source_model_sha256"]
    bound_hash = batch.get("source_model_sha256")
    if not _text(bound_hash):
        missing.append("uncertainty_evidence_batch.source_model_sha256")
    elif source_hash is None or bound_hash.strip() != source_hash:
        issues.append("UNCERTAINTY_EVIDENCE_SOURCE_MODEL_HASH_MISMATCH")

    if not isinstance(source_model, dict) or source_model.get("schema") != SOURCE_MODEL_SCHEMA:
        missing.append("registration_uncertainty_source_model")
        blocks: list[dict[str, Any]] = []
    else:
        blocks_value = source_model.get("source_blocks")
        blocks = blocks_value if isinstance(blocks_value, list) else []
        if not blocks:
            missing.append("registration_uncertainty_source_model.source_blocks")

    expected: dict[tuple[str, str], dict[str, Any]] = {}
    block_ids: set[str] = set()
    for block_index, block in enumerate(blocks):
        if not isinstance(block, dict) or not _text(block.get("source_id")):
            issues.append(f"SOURCE_BLOCK_ID_INVALID:{block_index}")
            continue
        source_id = block["source_id"].strip()
        if source_id in block_ids:
            issues.append(f"DUPLICATE_SOURCE_BLOCK_ID:{source_id}")
            continue
        block_ids.add(source_id)
        parameter_ids = block.get("source_parameter_ids")
        parameter_units = block.get("source_parameter_units")
        if not isinstance(parameter_ids, list) or not parameter_ids or any(not _text(x) for x in parameter_ids):
            missing.append(f"source_blocks[{source_id}].source_parameter_ids")
            continue
        if not isinstance(parameter_units, list) or len(parameter_units) != len(parameter_ids) or any(not _text(x) for x in parameter_units):
            missing.append(f"source_blocks[{source_id}].source_parameter_units")
            continue
        if len(set(parameter_ids)) != len(parameter_ids):
            issues.append(f"DUPLICATE_SOURCE_PARAMETER_IDS:{source_id}")
            continue
        result["source_parameter_count"] += len(parameter_ids)
        source_mean = block.get("source_mean_vector")
        if not isinstance(source_mean, list) or len(source_mean) != len(parameter_ids):
            missing.append(f"source_blocks[{source_id}].source_mean_vector")
            source_mean = []
        for parameter_index, (parameter_id, unit) in enumerate(zip(parameter_ids, parameter_units)):
            key = (source_id, parameter_id)
            if key in expected:
                issues.append(f"DUPLICATE_EXPECTED_SOURCE_PARAMETER:{source_id}:{parameter_id}")
            mean_value = source_mean[parameter_index] if len(source_mean) == len(parameter_ids) else None
            if mean_value is not None and (
                isinstance(mean_value, bool) or not isinstance(mean_value, (int, float)) or not math.isfinite(float(mean_value))
            ):
                issues.append(f"SOURCE_PARAMETER_MEAN_INVALID:{source_id}:{parameter_id}")
                mean_value = None
            expected[key] = {"unit": unit, "block": block, "index": len(expected), "mean": mean_value}

    expected_covariance: dict[tuple[str, str, str], dict[str, Any]] = {}
    for block in blocks:
        if not isinstance(block, dict) or not _text(block.get("source_id")):
            continue
        if block.get("within_block_relationship") != "FULL_COVARIANCE_MATRIX":
            continue
        source_id = block["source_id"].strip()
        parameter_ids = block.get("source_parameter_ids")
        parameter_units = block.get("source_parameter_units")
        matrix = block.get("source_covariance_matrix")
        if (
            not isinstance(parameter_ids, list)
            or not isinstance(parameter_units, list)
            or any(not _text(item) for item in parameter_ids)
            or any(not _text(item) for item in parameter_units)
        ):
            continue
        dimension = len(parameter_ids)
        if (
            len(parameter_units) != dimension
            or not isinstance(matrix, list)
            or len(matrix) != dimension
            or any(not isinstance(row, list) or len(row) != dimension for row in matrix)
        ):
            missing.append(f"source_blocks[{source_id}].valid_source_covariance_matrix")
            continue
        for i in range(dimension):
            for j in range(i + 1, dimension):
                key = (source_id, parameter_ids[i], parameter_ids[j])
                if key in expected_covariance:
                    issues.append(f"DUPLICATE_EXPECTED_SOURCE_COVARIANCE_TERM:{source_id}:{parameter_ids[i]}:{parameter_ids[j]}")
                expected_covariance[key] = {
                    "value": matrix[i][j],
                    "unit": f"{parameter_units[i]}*{parameter_units[j]}",
                    "block": block,
                    "row_index": i,
                    "column_index": j,
                }

    expected_sensitivities: dict[tuple[str, str, str], dict[str, Any]] = {}
    for block in blocks:
        if not isinstance(block, dict) or not _text(block.get("source_id")):
            continue
        source_id = block["source_id"].strip()
        parameter_ids = block.get("source_parameter_ids")
        effects = block.get("effects")
        if not isinstance(parameter_ids, list) or any(not _text(item) for item in parameter_ids):
            continue
        if not isinstance(effects, list):
            continue
        for effect_index, effect in enumerate(effects):
            if not isinstance(effect, dict) or not _text(effect.get("target_parameter")):
                continue
            target = effect["target_parameter"].strip()
            coefficients = effect.get("sensitivity_coefficients")
            units = effect.get("sensitivity_coefficient_units")
            if not isinstance(coefficients, list) or len(coefficients) != len(parameter_ids):
                missing.append(f"source_blocks[{source_id}].effects[{effect_index}].sensitivity_coefficients")
                continue
            if not isinstance(units, list) or len(units) != len(parameter_ids) or any(not _text(item) for item in units):
                missing.append(f"source_blocks[{source_id}].effects[{effect_index}].sensitivity_coefficient_units")
                continue
            for parameter_id, coefficient, unit in zip(parameter_ids, coefficients, units):
                key = (source_id, target, parameter_id)
                if key in expected_sensitivities:
                    issues.append(f"DUPLICATE_EXPECTED_SENSITIVITY_COEFFICIENT:{source_id}:{target}:{parameter_id}")
                expected_sensitivities[key] = {
                    "value": coefficient,
                    "unit": unit,
                    "effect": effect,
                }

    records = batch.get("evidence_records")
    if not isinstance(records, list):
        missing.append("uncertainty_evidence_batch.evidence_records")
        records = []
    result["evidence_record_count"] = len(records)
    seen_ids: set[str] = set()
    seen_parameters: set[tuple[str, str]] = set()
    normalized_by_key: dict[tuple[str, str], float] = {}
    normalized_records: list[dict[str, Any]] = []

    for index, record in enumerate(records):
        prefix = f"evidence_records[{index}]"
        if not isinstance(record, dict):
            issues.append(f"{prefix}_NOT_AN_OBJECT")
            continue
        evidence_id = record.get("evidence_record_id")
        source_id = record.get("source_id")
        parameter_id = record.get("source_parameter_id")
        if not _text(evidence_id):
            missing.append(f"{prefix}.evidence_record_id")
        elif evidence_id.strip() in seen_ids:
            issues.append(f"DUPLICATE_EVIDENCE_RECORD_ID:{evidence_id}")
        else:
            seen_ids.add(evidence_id.strip())
        if not _text(source_id) or not _text(parameter_id):
            missing.append(f"{prefix}.source_id_or_source_parameter_id")
            continue
        key = (source_id.strip(), parameter_id.strip())
        if key in seen_parameters:
            issues.append(f"DUPLICATE_UNCERTAINTY_EVIDENCE_FOR_SOURCE_PARAMETER:{key[0]}:{key[1]}")
            continue
        seen_parameters.add(key)
        expected_parameter = expected.get(key)
        if expected_parameter is None:
            issues.append(f"EVIDENCE_REFERENCES_UNKNOWN_SOURCE_PARAMETER:{key[0]}:{key[1]}")
            continue
        if not _text(record.get("unit")):
            missing.append(f"{prefix}.unit")
        elif record["unit"].strip() != expected_parameter["unit"].strip():
            issues.append(f"SOURCE_PARAMETER_UNIT_MISMATCH:{key[0]}:{key[1]}")
        evidence_type = record.get("evidence_type")
        if not isinstance(evidence_type, str) or evidence_type not in EVIDENCE_TYPES:
            issues.append(f"INVALID_UNCERTAINTY_EVIDENCE_TYPE:{evidence_id}")
        for field in ("evidence_reference", "document_locator", "assessed_by", "assessed_on"):
            if not _text(record.get(field)):
                missing.append(f"{prefix}.{field}")
        if _text(record.get("assessed_on")):
            import datetime
            try:
                parsed_date = datetime.date.fromisoformat(record["assessed_on"])
                if parsed_date.isoformat() != record["assessed_on"]:
                    raise ValueError
            except ValueError:
                issues.append(f"INVALID_EVIDENCE_ASSESSMENT_DATE:{evidence_id}")

        standard_value, derivation_or_error = normalize_reported_uncertainty(record)
        if standard_value is None:
            issues.append(f"{prefix}:{derivation_or_error}")
            continue
        if not _finite_positive(standard_value):
            issues.append(f"{prefix}:NORMALIZED_STANDARD_UNCERTAINTY_MUST_BE_FINITE_AND_POSITIVE")
            continue
        normalized_by_key[key] = standard_value
        kind = record.get("reported_uncertainty_kind")
        if kind == "EXPANDED_UNCERTAINTY":
            result["expanded_uncertainty_conversion_count"] += 1
        elif kind == "MAXIMUM_ERROR_BOUND":
            result["maximum_error_bound_conversion_count"] += 1
        normalized_records.append({
            "evidence_record_id": evidence_id.strip() if _text(evidence_id) else None,
            "source_id": key[0],
            "source_parameter_id": key[1],
            "unit": expected_parameter["unit"],
            "reported_uncertainty": float(record["reported_uncertainty"]),
            "reported_uncertainty_kind": kind,
            "coverage_factor": record.get("coverage_factor"),
            "distribution_model": record.get("distribution_model"),
            "standard_uncertainty": standard_value,
            "normalization_derivation": derivation_or_error,
            "evidence_type": evidence_type,
            "evidence_reference": record.get("evidence_reference"),
            "document_locator": record.get("document_locator"),
            "distribution_assumption_evidence_reference": record.get("distribution_assumption_evidence_reference"),
            "assessed_by": record.get("assessed_by"),
            "assessed_on": record.get("assessed_on"),
        })

    for key in sorted(set(expected) - seen_parameters):
        missing.append(f"evidence_for_source_parameter[{key[0]}:{key[1]}]")
    for key, normalized_value in normalized_by_key.items():
        block = expected[key]["block"]
        source_id, parameter_id = key
        parameter_index = block["source_parameter_ids"].index(parameter_id)
        relationship = block.get("within_block_relationship")
        if relationship == "INDEPENDENT_SOURCE_PARAMETERS":
            values = block.get("source_standard_uncertainties")
            if not isinstance(values, list) or len(values) != len(block["source_parameter_ids"]):
                missing.append(f"source_blocks[{source_id}].source_standard_uncertainties")
                continue
            target_value = values[parameter_index]
        elif relationship == "FULL_COVARIANCE_MATRIX":
            matrix = block.get("source_covariance_matrix")
            if (
                not isinstance(matrix, list)
                or len(matrix) != len(block["source_parameter_ids"])
                or any(not isinstance(row, list) or len(row) != len(block["source_parameter_ids"]) for row in matrix)
            ):
                missing.append(f"source_blocks[{source_id}].source_covariance_matrix")
                continue
            variance = matrix[parameter_index][parameter_index]
            if not _finite_positive(variance):
                issues.append(f"SOURCE_COVARIANCE_DIAGONAL_INVALID:{source_id}:{parameter_id}")
                continue
            target_value = math.sqrt(float(variance))
        else:
            issues.append(f"UNSUPPORTED_SOURCE_BLOCK_COVARIANCE_REPRESENTATION:{source_id}")
            continue
        if not _finite_positive(target_value) or not math.isclose(
            float(target_value), normalized_value, rel_tol=1e-9, abs_tol=1e-15,
        ):
            issues.append(f"NORMALIZED_EVIDENCE_DOES_NOT_MATCH_SOURCE_MODEL:{source_id}:{parameter_id}")

    mean_records = batch.get("mean_correction_evidence_records")
    if not isinstance(mean_records, list):
        missing.append("uncertainty_evidence_batch.mean_correction_evidence_records")
        mean_records = []
    result["mean_evidence_record_count"] = len(mean_records)
    seen_mean_ids: set[str] = set()
    seen_mean_parameters: set[tuple[str, str]] = set()
    normalized_mean_records: list[dict[str, Any]] = []
    for index, record in enumerate(mean_records):
        prefix = f"mean_correction_evidence_records[{index}]"
        if not isinstance(record, dict):
            issues.append(f"{prefix}_NOT_AN_OBJECT")
            continue
        record_id = record.get("mean_evidence_record_id")
        source_id = record.get("source_id")
        parameter_id = record.get("source_parameter_id")
        if not _text(record_id):
            missing.append(f"{prefix}.mean_evidence_record_id")
        elif record_id.strip() in seen_mean_ids:
            issues.append(f"DUPLICATE_MEAN_EVIDENCE_RECORD_ID:{record_id}")
        else:
            seen_mean_ids.add(record_id.strip())
        if not _text(source_id) or not _text(parameter_id):
            missing.append(f"{prefix}.source_id_or_source_parameter_id")
            continue
        key = (source_id.strip(), parameter_id.strip())
        if key in seen_mean_parameters:
            issues.append(f"DUPLICATE_MEAN_EVIDENCE_FOR_SOURCE_PARAMETER:{key[0]}:{key[1]}")
            continue
        seen_mean_parameters.add(key)
        expected_parameter = expected.get(key)
        if expected_parameter is None:
            issues.append(f"MEAN_EVIDENCE_REFERENCES_UNKNOWN_SOURCE_PARAMETER:{key[0]}:{key[1]}")
            continue
        value = record.get("reported_source_mean")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            issues.append(f"INVALID_REPORTED_SOURCE_MEAN:{record_id}")
            continue
        if expected_parameter["mean"] is None:
            issues.append(f"SOURCE_MODEL_MEAN_UNAVAILABLE_FOR_EVIDENCE:{key[0]}:{key[1]}")
            continue
        if not math.isclose(float(value), float(expected_parameter["mean"]), rel_tol=1e-9, abs_tol=1e-15):
            issues.append(f"REPORTED_SOURCE_MEAN_DOES_NOT_MATCH_SOURCE_MODEL:{key[0]}:{key[1]}")
        if not _text(record.get("unit")):
            missing.append(f"{prefix}.unit")
        elif record["unit"].strip() != expected_parameter["unit"].strip():
            issues.append(f"SOURCE_MEAN_UNIT_MISMATCH:{key[0]}:{key[1]}")
        semantics = record.get("mean_semantics")
        if not isinstance(semantics, str) or semantics not in MEAN_SEMANTICS:
            issues.append(f"INVALID_SOURCE_MEAN_SEMANTICS:{record_id}")
        correction_applied = record.get("correction_applied")
        correction_event_id = record.get("correction_event_id")
        if not isinstance(correction_applied, bool):
            missing.append(f"{prefix}.correction_applied")
        if correction_applied is True and not _text(correction_event_id):
            missing.append(f"{prefix}.correction_event_id")
        elif semantics == "CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL" and not _text(correction_event_id):
            missing.append(f"{prefix}.correction_event_id")
        elif semantics == "NO_APPLICABLE_CORRECTION_BIAS_MODELLED" and correction_event_id is not None:
            issues.append(f"NON_APPLICABLE_CORRECTION_MUST_NOT_HAVE_EVENT_ID:{key[0]}:{key[1]}")
        elif semantics == "RESIDUAL_BIAS_AFTER_CORRECTION" and not correction_applied:
            issues.append(f"RESIDUAL_BIAS_REQUIRES_APPLIED_CORRECTION:{key[0]}:{key[1]}")
        elif semantics in {"CORRECTION_NOT_APPLIED_INCLUDED_IN_MEAN_MODEL", "NO_APPLICABLE_CORRECTION_BIAS_MODELLED"} and correction_applied:
            issues.append(f"UNAPPLIED_CORRECTION_SEMANTICS_CONFLICT_WITH_CORRECTION_STATUS:{key[0]}:{key[1]}")
        if float(expected_parameter["mean"]) == 0.0:
            if semantics != "ZERO_MEAN_SUPPORTED":
                issues.append(f"ZERO_SOURCE_MEAN_REQUIRES_EXPLICIT_SUPPORT:{key[0]}:{key[1]}")
            result["zero_mean_evidence_count"] += 1
        else:
            if semantics == "ZERO_MEAN_SUPPORTED":
                issues.append(f"NONZERO_SOURCE_MEAN_CANNOT_USE_ZERO_MEAN_SEMANTICS:{key[0]}:{key[1]}")
            result["nonzero_mean_evidence_count"] += 1
        correction_reference = record.get("correction_record_reference")
        if correction_applied is True and not _text(correction_reference):
            missing.append(f"{prefix}.correction_record_reference")
        elif correction_applied is False and correction_reference is not None:
            issues.append(f"UNAPPLIED_CORRECTION_MUST_NOT_HAVE_APPLIED_RECORD_REFERENCE:{record_id}")
        elif correction_reference is not None and not _text(correction_reference):
            issues.append(f"INVALID_CORRECTION_RECORD_REFERENCE:{record_id}")
        for field in ("mean_model_reference", "double_counting_assessment_reference", "evidence_type", "evidence_reference", "document_locator", "assessed_by", "assessed_on"):
            if field == "evidence_type":
                evidence_type = record.get(field)
                if not isinstance(evidence_type, str) or evidence_type not in EVIDENCE_TYPES:
                    issues.append(f"INVALID_MEAN_EVIDENCE_TYPE:{record_id}")
            elif not _text(record.get(field)):
                missing.append(f"{prefix}.{field}")
        if _text(record.get("assessed_on")):
            import datetime
            try:
                parsed_date = datetime.date.fromisoformat(record["assessed_on"])
                if parsed_date.isoformat() != record["assessed_on"]:
                    raise ValueError
            except ValueError:
                issues.append(f"INVALID_MEAN_EVIDENCE_ASSESSMENT_DATE:{record_id}")
        normalized_mean_records.append({
            "mean_evidence_record_id": record_id.strip() if _text(record_id) else None,
            "source_id": key[0],
            "source_parameter_id": key[1],
            "reported_source_mean": float(value),
            "unit": expected_parameter["unit"],
            "mean_semantics": semantics,
            "correction_applied": correction_applied,
            "correction_event_id": correction_event_id.strip() if _text(correction_event_id) else None,
            "correction_record_reference": correction_reference,
            "mean_model_reference": record.get("mean_model_reference"),
            "double_counting_assessment_reference": record.get("double_counting_assessment_reference"),
            "evidence_type": record.get("evidence_type"),
            "evidence_reference": record.get("evidence_reference"),
            "document_locator": record.get("document_locator"),
            "assessed_by": record.get("assessed_by"),
            "assessed_on": record.get("assessed_on"),
        })
    for key in sorted(set(expected) - seen_mean_parameters):
        missing.append(f"mean_correction_evidence_for_source_parameter[{key[0]}:{key[1]}]")
    result["normalized_mean_evidence_records"] = normalized_mean_records
    result["normalized_mean_evidence_record_count"] = len(normalized_mean_records)

    covariance_records = batch.get("covariance_evidence_records")
    if not isinstance(covariance_records, list):
        missing.append("uncertainty_evidence_batch.covariance_evidence_records")
        covariance_records = []
    result["covariance_evidence_record_count"] = len(covariance_records)
    seen_covariance_ids: set[str] = set()
    seen_covariance_terms: set[tuple[str, str, str]] = set()
    normalized_covariance_records: list[dict[str, Any]] = []
    for index, record in enumerate(covariance_records):
        prefix = f"covariance_evidence_records[{index}]"
        if not isinstance(record, dict):
            issues.append(f"{prefix}_NOT_AN_OBJECT")
            continue
        record_id = record.get("covariance_evidence_record_id")
        source_id = record.get("source_id")
        parameter_a = record.get("source_parameter_id_a")
        parameter_b = record.get("source_parameter_id_b")
        if not _text(record_id):
            missing.append(f"{prefix}.covariance_evidence_record_id")
        elif record_id.strip() in seen_covariance_ids:
            issues.append(f"DUPLICATE_COVARIANCE_EVIDENCE_RECORD_ID:{record_id}")
        else:
            seen_covariance_ids.add(record_id.strip())
        if not _text(source_id) or not _text(parameter_a) or not _text(parameter_b):
            missing.append(f"{prefix}.source_id_or_parameter_pair")
            continue
        key = (source_id.strip(), parameter_a.strip(), parameter_b.strip())
        reversed_key = (source_id.strip(), parameter_b.strip(), parameter_a.strip())
        if key not in expected_covariance and reversed_key in expected_covariance:
            issues.append(f"COVARIANCE_PARAMETER_PAIR_NOT_CANONICAL_ORDER:{source_id}:{parameter_a}:{parameter_b}")
            continue
        if key in seen_covariance_terms:
            issues.append(f"DUPLICATE_SOURCE_COVARIANCE_EVIDENCE:{key[0]}:{key[1]}:{key[2]}")
            continue
        seen_covariance_terms.add(key)
        expected_term = expected_covariance.get(key)
        if expected_term is None:
            issues.append(f"COVARIANCE_EVIDENCE_REFERENCES_UNKNOWN_OR_UNEXPECTED_TERM:{key[0]}:{key[1]}:{key[2]}")
            continue
        value = record.get("reported_covariance")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            issues.append(f"INVALID_REPORTED_COVARIANCE_VALUE:{record_id}")
            continue
        relationship = record.get("covariance_relationship")
        if not isinstance(relationship, str) or relationship not in COVARIANCE_RELATIONSHIPS:
            issues.append(f"INVALID_COVARIANCE_RELATIONSHIP:{record_id}")
        elif relationship == "ZERO_COVARIANCE_SUPPORTED" and float(value) != 0.0:
            issues.append(f"ZERO_COVARIANCE_DECLARATION_HAS_NONZERO_VALUE:{record_id}")
        elif relationship == "NONZERO_COVARIANCE_MODELLED" and float(value) == 0.0:
            issues.append(f"NONZERO_COVARIANCE_DECLARATION_HAS_ZERO_VALUE:{record_id}")
        if not _text(record.get("unit")):
            missing.append(f"{prefix}.unit")
        elif record["unit"].strip() != expected_term["unit"]:
            issues.append(f"COVARIANCE_UNIT_MISMATCH:{key[0]}:{key[1]}:{key[2]}")
        for field in ("evidence_type", "evidence_reference", "document_locator", "covariance_basis_reference", "assessed_by", "assessed_on"):
            if field == "evidence_type":
                evidence_type = record.get(field)
                if not isinstance(evidence_type, str) or evidence_type not in EVIDENCE_TYPES:
                    issues.append(f"INVALID_COVARIANCE_EVIDENCE_TYPE:{record_id}")
            elif not _text(record.get(field)):
                missing.append(f"{prefix}.{field}")
        if _text(record.get("assessed_on")):
            import datetime
            try:
                parsed_date = datetime.date.fromisoformat(record["assessed_on"])
                if parsed_date.isoformat() != record["assessed_on"]:
                    raise ValueError
            except ValueError:
                issues.append(f"INVALID_COVARIANCE_EVIDENCE_ASSESSMENT_DATE:{record_id}")
        expected_value = expected_term["value"]
        if (
            isinstance(expected_value, bool)
            or not isinstance(expected_value, (int, float))
            or not math.isfinite(float(expected_value))
        ):
            issues.append(f"SOURCE_MODEL_COVARIANCE_VALUE_INVALID:{key[0]}:{key[1]}:{key[2]}")
            continue
        if not math.isclose(float(value), float(expected_value), rel_tol=1e-9, abs_tol=1e-15):
            issues.append(f"REPORTED_COVARIANCE_DOES_NOT_MATCH_SOURCE_MODEL:{key[0]}:{key[1]}:{key[2]}")
        if float(expected_value) == 0.0:
            if relationship != "ZERO_COVARIANCE_SUPPORTED":
                issues.append(f"ZERO_COVARIANCE_REQUIRES_EXPLICIT_SUPPORT:{key[0]}:{key[1]}:{key[2]}")
            result["zero_covariance_evidence_count"] += 1
        else:
            if relationship != "NONZERO_COVARIANCE_MODELLED":
                issues.append(f"NONZERO_COVARIANCE_REQUIRES_MODELLED_RELATIONSHIP:{key[0]}:{key[1]}:{key[2]}")
            result["nonzero_covariance_evidence_count"] += 1
        normalized_covariance_records.append({
            "covariance_evidence_record_id": record_id.strip() if _text(record_id) else None,
            "source_id": key[0],
            "source_parameter_id_a": key[1],
            "source_parameter_id_b": key[2],
            "unit": expected_term["unit"],
            "reported_covariance": float(value),
            "covariance_relationship": relationship,
            "evidence_type": record.get("evidence_type"),
            "evidence_reference": record.get("evidence_reference"),
            "document_locator": record.get("document_locator"),
            "covariance_basis_reference": record.get("covariance_basis_reference"),
            "assessed_by": record.get("assessed_by"),
            "assessed_on": record.get("assessed_on"),
        })

    for key in sorted(set(expected_covariance) - seen_covariance_terms):
        missing.append(f"covariance_evidence_for_source_parameter_pair[{key[0]}:{key[1]}:{key[2]}]")

    result["normalized_covariance_records"] = normalized_covariance_records
    result["normalized_covariance_record_count"] = len(normalized_covariance_records)

    sensitivity_records = batch.get("sensitivity_evidence_records")
    if not isinstance(sensitivity_records, list):
        missing.append("uncertainty_evidence_batch.sensitivity_evidence_records")
        sensitivity_records = []
    result["sensitivity_evidence_record_count"] = len(sensitivity_records)
    seen_sensitivity_ids: set[str] = set()
    seen_sensitivity_terms: set[tuple[str, str, str]] = set()
    normalized_sensitivity_records: list[dict[str, Any]] = []
    for index, record in enumerate(sensitivity_records):
        prefix = f"sensitivity_evidence_records[{index}]"
        if not isinstance(record, dict):
            issues.append(f"{prefix}_NOT_AN_OBJECT")
            continue
        record_id = record.get("sensitivity_evidence_record_id")
        source_id = record.get("source_id")
        target = record.get("target_parameter")
        parameter_id = record.get("source_parameter_id")
        if not _text(record_id):
            missing.append(f"{prefix}.sensitivity_evidence_record_id")
        elif record_id.strip() in seen_sensitivity_ids:
            issues.append(f"DUPLICATE_SENSITIVITY_EVIDENCE_RECORD_ID:{record_id}")
        else:
            seen_sensitivity_ids.add(record_id.strip())
        if not _text(source_id) or not _text(target) or not _text(parameter_id):
            missing.append(f"{prefix}.source_id_or_target_or_parameter_id")
            continue
        key = (source_id.strip(), target.strip(), parameter_id.strip())
        if key in seen_sensitivity_terms:
            issues.append(f"DUPLICATE_SENSITIVITY_EVIDENCE:{key[0]}:{key[1]}:{key[2]}")
            continue
        seen_sensitivity_terms.add(key)
        expected_term = expected_sensitivities.get(key)
        if expected_term is None:
            issues.append(f"SENSITIVITY_EVIDENCE_REFERENCES_UNKNOWN_OR_UNEXPECTED_TERM:{key[0]}:{key[1]}:{key[2]}")
            continue
        value = record.get("reported_sensitivity_coefficient")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
            issues.append(f"INVALID_REPORTED_SENSITIVITY_COEFFICIENT:{record_id}")
            continue
        relationship = record.get("coefficient_relationship")
        if not isinstance(relationship, str) or relationship not in SENSITIVITY_RELATIONSHIPS:
            issues.append(f"INVALID_SENSITIVITY_COEFFICIENT_RELATIONSHIP:{record_id}")
        elif relationship == "ZERO_SENSITIVITY_SUPPORTED" and float(value) != 0.0:
            issues.append(f"ZERO_SENSITIVITY_DECLARATION_HAS_NONZERO_VALUE:{record_id}")
        elif relationship == "NONZERO_SENSITIVITY_MODELLED" and float(value) == 0.0:
            issues.append(f"NONZERO_SENSITIVITY_DECLARATION_HAS_ZERO_VALUE:{record_id}")
        if not _text(record.get("unit")):
            missing.append(f"{prefix}.unit")
        elif record["unit"].strip() != expected_term["unit"].strip():
            issues.append(f"SENSITIVITY_UNIT_MISMATCH:{key[0]}:{key[1]}:{key[2]}")
        for field in ("evidence_type", "evidence_reference", "document_locator", "sensitivity_basis_reference", "assessed_by", "assessed_on"):
            if field == "evidence_type":
                evidence_type = record.get(field)
                if not isinstance(evidence_type, str) or evidence_type not in EVIDENCE_TYPES:
                    issues.append(f"INVALID_SENSITIVITY_EVIDENCE_TYPE:{record_id}")
            elif not _text(record.get(field)):
                missing.append(f"{prefix}.{field}")
        if _text(record.get("assessed_on")):
            import datetime
            try:
                parsed_date = datetime.date.fromisoformat(record["assessed_on"])
                if parsed_date.isoformat() != record["assessed_on"]:
                    raise ValueError
            except ValueError:
                issues.append(f"INVALID_SENSITIVITY_EVIDENCE_ASSESSMENT_DATE:{record_id}")
        expected_value = expected_term["value"]
        if isinstance(expected_value, bool) or not isinstance(expected_value, (int, float)) or not math.isfinite(float(expected_value)):
            issues.append(f"SOURCE_MODEL_SENSITIVITY_VALUE_INVALID:{key[0]}:{key[1]}:{key[2]}")
            continue
        if not math.isclose(float(value), float(expected_value), rel_tol=1e-9, abs_tol=1e-15):
            issues.append(f"REPORTED_SENSITIVITY_DOES_NOT_MATCH_SOURCE_MODEL:{key[0]}:{key[1]}:{key[2]}")
        if float(expected_value) == 0.0:
            if relationship != "ZERO_SENSITIVITY_SUPPORTED":
                issues.append(f"ZERO_SENSITIVITY_REQUIRES_EXPLICIT_SUPPORT:{key[0]}:{key[1]}:{key[2]}")
            result["zero_sensitivity_evidence_count"] += 1
        else:
            if relationship != "NONZERO_SENSITIVITY_MODELLED":
                issues.append(f"NONZERO_SENSITIVITY_REQUIRES_MODELLED_RELATIONSHIP:{key[0]}:{key[1]}:{key[2]}")
            result["nonzero_sensitivity_evidence_count"] += 1
        normalized_sensitivity_records.append({
            "sensitivity_evidence_record_id": record_id.strip() if _text(record_id) else None,
            "source_id": key[0],
            "target_parameter": key[1],
            "source_parameter_id": key[2],
            "reported_sensitivity_coefficient": float(value),
            "unit": expected_term["unit"],
            "coefficient_relationship": relationship,
            "evidence_type": record.get("evidence_type"),
            "evidence_reference": record.get("evidence_reference"),
            "document_locator": record.get("document_locator"),
            "sensitivity_basis_reference": record.get("sensitivity_basis_reference"),
            "assessed_by": record.get("assessed_by"),
            "assessed_on": record.get("assessed_on"),
        })

    for key in sorted(set(expected_sensitivities) - seen_sensitivity_terms):
        missing.append(f"sensitivity_evidence_for_target_source_pair[{key[0]}:{key[1]}:{key[2]}]")
    result["normalized_sensitivity_evidence_records"] = normalized_sensitivity_records
    result["normalized_sensitivity_evidence_record_count"] = len(normalized_sensitivity_records)
    result["normalized_records"] = normalized_records
    result["normalized_record_count"] = len(normalized_records)
    result["missing"] = sorted(set(missing))
    result["issues"] = sorted(set(issues))
    result["status"] = (
        "INVALID_UNCERTAINTY_EVIDENCE_BATCH" if issues
        else "BLOCKED_INCOMPLETE_UNCERTAINTY_EVIDENCE_BATCH" if missing
        else "NORMALIZED_EVIDENCE_MATCHES_SOURCE_MODEL_REVIEW_REQUIRED"
    )
    return result
