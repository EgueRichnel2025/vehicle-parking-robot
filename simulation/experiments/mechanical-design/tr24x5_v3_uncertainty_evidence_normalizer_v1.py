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

    One evidence record is required for every random source parameter. For a
    diagonal block the normalized value must equal its source standard
    uncertainty. For a full covariance block it must equal sqrt(C[j,j]); the
    off-diagonal covariance still requires its separate covariance evidence.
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
        for parameter_id, unit in zip(parameter_ids, parameter_units):
            key = (source_id, parameter_id)
            if key in expected:
                issues.append(f"DUPLICATE_EXPECTED_SOURCE_PARAMETER:{source_id}:{parameter_id}")
            expected[key] = {"unit": unit, "block": block, "index": len(expected)}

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
