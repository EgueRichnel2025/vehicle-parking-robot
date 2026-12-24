#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a joint registration-input covariance from traceable uncertainty source blocks."""
from __future__ import annotations

import hashlib
import json
import math
from typing import Any

SOURCE_MODEL_SCHEMA = "tr24x5_v3_registration_uncertainty_source_model_v1"


def _finite_number(value: Any) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(float(value))
    )


def _validate_covariance_matrix(
    value: Any, dimension: int, label: str,
) -> tuple[Any | None, list[str]]:
    """Validate a symmetric positive-semidefinite covariance matrix."""
    issues: list[str] = []
    if not isinstance(value, list) or len(value) != dimension:
        return None, [f"{label}_COVARIANCE_MATRIX_SHAPE_INVALID"]
    if any(
        not isinstance(row, list)
        or len(row) != dimension
        or any(not _finite_number(item) for item in row)
        for row in value
    ):
        return None, [f"{label}_COVARIANCE_MATRIX_VALUE_INVALID"]

    try:
        import numpy as np
    except ImportError:
        return None, ["NUMPY_REQUIRED_FOR_REGISTRATION_COVARIANCE_BUILDER"]

    matrix = np.asarray(value, dtype=float)
    if not np.allclose(matrix, matrix.T, rtol=1e-10, atol=1e-24):
        return None, [f"{label}_COVARIANCE_MATRIX_NOT_SYMMETRIC"]
    diagonal = np.diag(matrix)
    if np.any(diagonal < 0.0):
        return None, [f"{label}_COVARIANCE_MATRIX_NEGATIVE_VARIANCE"]
    if np.any(diagonal == 0.0):
        return None, [f"{label}_COVARIANCE_MATRIX_ZERO_SOURCE_VARIANCE"]

    # Normalize by standard deviations so PSD tolerance is not tied to mixed units
    # (e.g. mm², rad² and mm·rad in the same block).
    scales = np.sqrt(diagonal)
    active = scales > 0.0
    inactive = ~active
    if np.any(inactive) and np.any(np.abs(matrix[inactive, :]) > 1e-24):
        return None, [f"{label}_COVARIANCE_ZERO_VARIANCE_WITH_NONZERO_COVARIANCE"]
    active_covariance = matrix[np.ix_(active, active)]
    active_scales = scales[active]
    correlation = active_covariance / np.outer(active_scales, active_scales)
    correlation = 0.5 * (correlation + correlation.T)
    try:
        minimum_eigenvalue = float(np.linalg.eigvalsh(correlation).min())
    except np.linalg.LinAlgError:
        return None, [f"{label}_COVARIANCE_EIGENDECOMPOSITION_FAILED"]
    if minimum_eigenvalue < -1e-9:
        return None, [f"{label}_COVARIANCE_MATRIX_NOT_POSITIVE_SEMIDEFINITE"]
    return matrix, issues


def build_joint_input_distribution(
    source_model: Any,
    target_parameter_order: list[str],
) -> tuple[list[float] | None, list[list[float]] | None, dict[str, Any], list[str], list[str]]:
    """Assemble target mean and covariance using independent source blocks.

    For source block b, source vector z_b has mean mu_b and covariance C_b.
    Its sparse linear effects are represented by A_b, where target perturbations
    are q_b = A_b z_b. Independent blocks combine as:

        mu_q = sum_b A_b mu_b
        Sigma_q = sum_b A_b C_b A_b.T

    Correlated effects must live in the same source block. Independence between
    different blocks must be explicitly declared and supported by evidence.
    """
    summary: dict[str, Any] = {
        "source_model_status": "BLOCKED_MISSING_SOURCE_MODEL",
        "source_model_schema": None,
        "source_model_reference": None,
        "source_model_sha256": None,
        "source_model_review_authority": None,
        "between_block_relationship": None,
        "between_block_independence_evidence_reference": None,
        "source_block_count": 0,
        "source_parameter_count": 0,
        "effect_count": 0,
        "zero_uncertainty_target_count": 0,
        "source_ids": [],
        "source_block_summaries": [],
    }
    missing: list[str] = []
    issues: list[str] = []
    if not isinstance(source_model, dict):
        missing.append("registration_residual_uncertainty_evaluation.uncertainty_source_model")
        return None, None, summary, missing, issues

    try:
        canonical_source_model = json.dumps(
            source_model,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        summary["source_model_sha256"] = hashlib.sha256(
            canonical_source_model.encode("utf-8")
        ).hexdigest()
    except (TypeError, ValueError):
        issues.append("REGISTRATION_UNCERTAINTY_SOURCE_MODEL_NOT_CANONICAL_JSON")

    schema = source_model.get("schema")
    if schema != SOURCE_MODEL_SCHEMA:
        if schema is None or schema == "":
            missing.append("uncertainty_source_model.schema")
        else:
            issues.append("UNSUPPORTED_REGISTRATION_UNCERTAINTY_SOURCE_MODEL_SCHEMA")
    else:
        summary["source_model_schema"] = schema

    for field, summary_key in (
        ("model_reference", "source_model_reference"),
        ("review_authority", "source_model_review_authority"),
        ("between_block_independence_evidence_reference", "between_block_independence_evidence_reference"),
    ):
        value = source_model.get(field)
        if not isinstance(value, str) or not value.strip():
            missing.append(f"uncertainty_source_model.{field}")
        else:
            summary[summary_key] = value.strip()

    relationship = source_model.get("between_block_relationship")
    if relationship != "INDEPENDENT_SOURCE_BLOCKS":
        if relationship is None or relationship == "":
            missing.append("uncertainty_source_model.between_block_relationship")
        else:
            issues.append("UNSUPPORTED_UNCERTAINTY_SOURCE_BLOCK_RELATIONSHIP")
    else:
        summary["between_block_relationship"] = relationship

    if not isinstance(target_parameter_order, list) or not target_parameter_order:
        issues.append("REGISTRATION_UNCERTAINTY_TARGET_PARAMETER_ORDER_INVALID")
        return None, None, summary, missing, issues
    if len(set(target_parameter_order)) != len(target_parameter_order):
        issues.append("REGISTRATION_UNCERTAINTY_TARGET_PARAMETER_ORDER_HAS_DUPLICATES")
        return None, None, summary, missing, issues

    try:
        import numpy as np
    except ImportError:
        issues.append("NUMPY_REQUIRED_FOR_REGISTRATION_COVARIANCE_BUILDER")
        return None, None, summary, missing, issues

    target_index = {name: index for index, name in enumerate(target_parameter_order)}
    target_count = len(target_parameter_order)
    target_mean = np.zeros(target_count, dtype=float)
    target_covariance = np.zeros((target_count, target_count), dtype=float)
    covered_targets: set[str] = set()
    source_ids_seen: set[str] = set()
    source_ids: list[str] = []
    source_block_summaries: list[dict[str, Any]] = []
    source_parameter_count = 0
    effect_count = 0

    blocks = source_model.get("source_blocks")
    if not isinstance(blocks, list) or not blocks:
        missing.append("uncertainty_source_model.source_blocks")
        blocks = []

    for block_index, block in enumerate(blocks):
        block_label = f"REGISTRATION_UNCERTAINTY_SOURCE_BLOCK_{block_index}"
        if not isinstance(block, dict):
            issues.append(f"{block_label}_NOT_AN_OBJECT")
            continue

        source_id = block.get("source_id")
        if not isinstance(source_id, str) or not source_id.strip():
            missing.append(f"uncertainty_source_model.source_blocks[{block_index}].source_id")
            continue
        source_id = source_id.strip()
        if source_id in source_ids_seen:
            issues.append(f"DUPLICATE_REGISTRATION_UNCERTAINTY_SOURCE_ID:{source_id}")
            continue
        source_ids_seen.add(source_id)
        source_ids.append(source_id)
        block_summary = {
            "source_id": source_id,
            "source_type": block.get("source_type"),
            "distribution": block.get("distribution"),
            "within_block_relationship": block.get("within_block_relationship"),
            "within_block_independence_evidence_reference": block.get("within_block_independence_evidence_reference"),
            "uncertainty_input_representation": (
                "SOURCE_STANDARD_UNCERTAINTIES"
                if block.get("within_block_relationship") == "INDEPENDENT_SOURCE_PARAMETERS"
                else "SOURCE_COVARIANCE_MATRIX"
            ),
            "source_reference": block.get("source_reference"),
            "covariance_evidence_reference": block.get("covariance_evidence_reference"),
            "independence_basis_reference": block.get("independence_basis_reference"),
            "source_parameter_ids": [],
            "source_parameter_units": [],
            "effect_targets": [],
            "source_parameter_count": None,
            "effect_count": None,
        }
        source_block_summaries.append(block_summary)

        for field in ("source_type", "source_reference", "covariance_evidence_reference", "independence_basis_reference"):
            value = block.get(field)
            if not isinstance(value, str) or not value.strip():
                missing.append(f"uncertainty_source_model.source_blocks[{source_id}].{field}")
        block_distribution = block.get("distribution")
        if block_distribution != "MULTIVARIATE_NORMAL":
            if block_distribution is None or block_distribution == "":
                missing.append(f"uncertainty_source_model.source_blocks[{source_id}].distribution")
            else:
                issues.append(f"{block_label}_UNSUPPORTED_SOURCE_DISTRIBUTION")

        parameter_ids = block.get("source_parameter_ids")
        parameter_units = block.get("source_parameter_units")
        if not isinstance(parameter_ids, list) or not parameter_ids or any(
            not isinstance(item, str) or not item.strip() for item in parameter_ids
        ):
            missing.append(f"uncertainty_source_model.source_blocks[{source_id}].source_parameter_ids")
            continue
        normalized_ids = [item.strip() for item in parameter_ids]
        block_summary["source_parameter_ids"] = normalized_ids
        if len(set(normalized_ids)) != len(normalized_ids):
            issues.append(f"{block_label}_DUPLICATE_SOURCE_PARAMETER_IDS")
            continue
        dimension = len(normalized_ids)
        block_summary["source_parameter_count"] = dimension
        source_parameter_count += dimension
        if not isinstance(parameter_units, list) or len(parameter_units) != dimension or any(
            not isinstance(item, str) or not item.strip() for item in parameter_units
        ):
            missing.append(f"uncertainty_source_model.source_blocks[{source_id}].source_parameter_units")
            continue
        parameter_units = [item.strip() for item in parameter_units]
        block_summary["source_parameter_units"] = parameter_units

        source_mean = block.get("source_mean_vector")
        if not isinstance(source_mean, list) or len(source_mean) != dimension:
            missing.append(f"uncertainty_source_model.source_blocks[{source_id}].source_mean_vector")
            continue
        if any(not _finite_number(item) for item in source_mean):
            issues.append(f"{block_label}_SOURCE_MEAN_VECTOR_INVALID")
            continue

        within_block_relationship = block.get("within_block_relationship")
        block_summary["within_block_relationship"] = within_block_relationship
        if within_block_relationship == "INDEPENDENT_SOURCE_PARAMETERS":
            independence_reference = block.get("within_block_independence_evidence_reference")
            if not isinstance(independence_reference, str) or not independence_reference.strip():
                missing.append(
                    f"uncertainty_source_model.source_blocks[{source_id}].within_block_independence_evidence_reference"
                )
            standard_uncertainties = block.get("source_standard_uncertainties")
            if not isinstance(standard_uncertainties, list) or len(standard_uncertainties) != dimension:
                missing.append(
                    f"uncertainty_source_model.source_blocks[{source_id}].source_standard_uncertainties"
                )
                continue
            if any(
                not _finite_number(item) or float(item) < 0.0
                for item in standard_uncertainties
            ):
                issues.append(f"{block_label}_SOURCE_STANDARD_UNCERTAINTIES_INVALID")
                continue
            if any(float(item) == 0.0 for item in standard_uncertainties):
                issues.append(f"{block_label}_SOURCE_STANDARD_UNCERTAINTIES_ZERO_SOURCE_VARIANCE")
                continue
            if block.get("source_covariance_matrix") is not None:
                issues.append(f"{block_label}_UNEXPECTED_COVARIANCE_MATRIX_FOR_INDEPENDENT_PARAMETERS")
                continue
            covariance = np.diag(np.square(np.asarray(standard_uncertainties, dtype=float)))
        elif within_block_relationship == "FULL_COVARIANCE_MATRIX":
            if block.get("source_standard_uncertainties") not in (None, []):
                issues.append(f"{block_label}_UNEXPECTED_STANDARD_UNCERTAINTIES_WITH_FULL_COVARIANCE")
                continue
            covariance_input = block.get("source_covariance_matrix")
            if covariance_input is None:
                missing.append(f"uncertainty_source_model.source_blocks[{source_id}].source_covariance_matrix")
                continue
            covariance, covariance_issues = _validate_covariance_matrix(
                covariance_input, dimension, block_label,
            )
            issues.extend(covariance_issues)
            if covariance is None:
                continue
        elif within_block_relationship is None or within_block_relationship == "":
            missing.append(f"uncertainty_source_model.source_blocks[{source_id}].within_block_relationship")
            continue
        else:
            issues.append(f"{block_label}_UNSUPPORTED_WITHIN_BLOCK_RELATIONSHIP")
            continue

        effects = block.get("effects")
        if not isinstance(effects, list) or not effects:
            missing.append(f"uncertainty_source_model.source_blocks[{source_id}].effects")
            continue
        sensitivity = np.zeros((target_count, dimension), dtype=float)
        targets_in_block: set[str] = set()
        block_effect_start = effect_count
        for effect_index, effect in enumerate(effects):
            if not isinstance(effect, dict):
                issues.append(f"{block_label}_EFFECT_{effect_index}_NOT_AN_OBJECT")
                continue
            target = effect.get("target_parameter")
            if not isinstance(target, str) or not target.strip():
                missing.append(f"uncertainty_source_model.source_blocks[{source_id}].effects[{effect_index}].target_parameter")
                continue
            target = target.strip()
            if target not in target_index:
                issues.append(f"{block_label}_UNKNOWN_TARGET_PARAMETER:{target}")
                continue
            if target in targets_in_block:
                issues.append(f"{block_label}_DUPLICATE_TARGET_EFFECT:{target}")
                continue
            coefficients = effect.get("sensitivity_coefficients")
            coefficient_units = effect.get("sensitivity_coefficient_units")
            if not isinstance(coefficients, list) or len(coefficients) != dimension:
                issues.append(f"{block_label}_EFFECT_SENSITIVITY_SHAPE_INVALID:{target}")
                continue
            if any(not _finite_number(item) for item in coefficients):
                issues.append(f"{block_label}_EFFECT_SENSITIVITY_VALUE_INVALID:{target}")
                continue
            if not any(float(item) != 0.0 for item in coefficients):
                issues.append(f"{block_label}_EFFECT_ZERO_SENSITIVITY_VECTOR:{target}")
                continue
            if not isinstance(coefficient_units, list) or len(coefficient_units) != dimension or any(
                not isinstance(item, str) or not item.strip() for item in coefficient_units
            ):
                missing.append(f"uncertainty_source_model.source_blocks[{source_id}].effects[{effect_index}].sensitivity_coefficient_units")
                continue
            if target.endswith("_mm"):
                target_unit = "mm"
            elif target.endswith("_rad"):
                target_unit = "rad"
            else:
                issues.append(f"{block_label}_TARGET_PARAMETER_UNIT_UNRECOGNIZED:{target}")
                continue
            expected_coefficient_units = [
                f"{target_unit}/{source_unit}" for source_unit in parameter_units
            ]
            if coefficient_units != expected_coefficient_units:
                issues.append(f"{block_label}_EFFECT_SENSITIVITY_UNITS_MISMATCH:{target}")
                continue
            sensitivity[target_index[target], :] = np.asarray(coefficients, dtype=float)
            block_summary["effect_targets"].append(target)
            targets_in_block.add(target)
            covered_targets.add(target)
            effect_count += 1

        block_summary["effect_count"] = effect_count - block_effect_start
        target_mean += sensitivity @ np.asarray(source_mean, dtype=float)
        target_covariance += sensitivity @ covariance @ sensitivity.T

    # Parameters with no stochastic source must be explicitly declared fixed,
    # with evidence and authority; they are never assumed exact by omission.
    fixed_targets = source_model.get("zero_uncertainty_target_parameters")
    if fixed_targets is None:
        missing.append("uncertainty_source_model.zero_uncertainty_target_parameters")
        fixed_targets = []
    if not isinstance(fixed_targets, list):
        issues.append("REGISTRATION_UNCERTAINTY_ZERO_TARGET_DECLARATIONS_NOT_A_LIST")
        fixed_targets = []
    fixed_seen: set[str] = set()
    for index, fixed in enumerate(fixed_targets):
        if not isinstance(fixed, dict):
            issues.append(f"REGISTRATION_UNCERTAINTY_ZERO_TARGET_DECLARATION_{index}_NOT_AN_OBJECT")
            continue
        target = fixed.get("target_parameter")
        if not isinstance(target, str) or not target.strip():
            missing.append(f"uncertainty_source_model.zero_uncertainty_target_parameters[{index}].target_parameter")
            continue
        target = target.strip()
        if target not in target_index:
            issues.append(f"REGISTRATION_UNCERTAINTY_ZERO_TARGET_UNKNOWN_PARAMETER:{target}")
            continue
        if target in fixed_seen or target in covered_targets:
            issues.append(f"REGISTRATION_UNCERTAINTY_ZERO_TARGET_DUPLICATE_OR_ALREADY_MODELED:{target}")
            continue
        fixed_seen.add(target)
        for field in ("rationale", "evidence_reference", "review_authority"):
            value = fixed.get(field)
            if not isinstance(value, str) or not value.strip():
                missing.append(f"uncertainty_source_model.zero_uncertainty_target_parameters[{index}].{field}")
        covered_targets.add(target)

    uncovered = sorted(set(target_parameter_order) - covered_targets)
    for target in uncovered:
        missing.append(f"uncertainty_source_model.target_parameter_model_or_zero_declaration[{target}]")

    if not source_ids:
        missing.append("uncertainty_source_model.source_blocks_with_valid_ids")

    if missing or issues:
        summary.update({
            "source_model_status": "INVALID_SOURCE_MODEL" if issues else "BLOCKED_INCOMPLETE_SOURCE_MODEL",
            "source_block_count": len(source_ids),
            "source_parameter_count": source_parameter_count,
            "effect_count": effect_count,
            "zero_uncertainty_target_count": len(fixed_seen),
            "source_ids": source_ids,
            "source_block_summaries": source_block_summaries,
        })
        return None, None, summary, sorted(set(missing)), sorted(set(issues))

    target_covariance = 0.5 * (target_covariance + target_covariance.T)
    if not np.all(np.isfinite(target_mean)) or not np.all(np.isfinite(target_covariance)):
        issues.append("REGISTRATION_UNCERTAINTY_ASSEMBLED_DISTRIBUTION_NONFINITE")
    elif not np.any(np.diag(target_covariance) > 0.0):
        issues.append("REGISTRATION_UNCERTAINTY_ASSEMBLED_DISTRIBUTION_ZERO_TOTAL_VARIANCE")

    summary.update({
        "source_model_status": "BUILT_REVIEW_REQUIRED" if not issues else "INVALID_SOURCE_MODEL",
        "source_block_count": len(source_ids),
        "source_parameter_count": source_parameter_count,
        "effect_count": effect_count,
        "zero_uncertainty_target_count": len(fixed_seen),
        "source_ids": source_ids,
        "source_block_summaries": source_block_summaries,
    })
    if issues:
        return None, None, summary, [], sorted(set(issues))
    return target_mean.tolist(), target_covariance.tolist(), summary, [], []
