#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed AABB access-envelope clearance screen for TR24x5 V3 base-foot concepts."""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_base_foot_access_geometry_input_template_v1.json"
REVIEW = ROOT / "simulation/results/tr24x5_v3_base_foot_access_review_v1/tr24x5_v3_base_foot_access_review_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_v3_base_foot_access_geometry_audit_v1"
OUT_JSON = OUT_DIR / "tr24x5_v3_base_foot_access_geometry_audit_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_v3_base_foot_access_geometry_audit_v1.csv"
MEASUREMENT_QUALITY_AUDIT_SCRIPT = Path(__file__).with_name(
    "audit_tr24x5_v3_geometric_measurement_quality_v1.py"
)

VERIFIED_AUTHORITIES = {"MEASURED_ON_HARDWARE", "RELEASED_CAD", "AS_BUILT_VERIFIED"}
TARGET_COORDINATE_FRAME = "V3_PORTAL_GLOBAL"
TRANSFORM_TOLERANCE = 1e-6
REVIEW_STATUSES = {"NOT_ASSESSED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE"}
_MEASUREMENT_QUALITY_AUDITOR = None


def empty_frame_info() -> dict[str, Any]:
    return {
        "source_coordinate_frame": None,
        "target_coordinate_frame": TARGET_COORDINATE_FRAME,
        "transform_applied": False,
        "transform_reference": None,
        "transform_authority": None,
        "bounds_min_xyz_mm_in_portal_frame": None,
        "bounds_max_xyz_mm_in_portal_frame": None,
        "registration_status": "NOT_REQUIRED_GLOBAL_FRAME",
        "registration_point_count": 0,
        "registration_max_residual_mm": None,
        "registration_rms_residual_mm": None,
        "registration_tolerance_mm": None,
        "registration_evidence_reference": None,
        "registration_authority": None,
        "registration_tolerance_source_reference": None,
        "registration_uncertainty_evaluation_status": "NOT_REQUIRED_GLOBAL_FRAME",
        "registration_uncertainty_evaluation_method": None,
        "registration_uncertainty_model_reference": None,
        "registration_uncertainty_evaluation_reference": None,
        "registration_uncertainty_review_authority": None,
        "registration_uncertainty_coverage_probability": None,
        "registration_uncertainty_coverage_scope": None,
        "registration_uncertainty_decision_rule": None,
        "registration_uncertainty_decision_rule_source_reference": None,
        "registration_point_residual_upper_coverage_limits_mm": [],
        "registration_point_ids": [],
        "registration_point_evidence_references": [],
        "registration_point_local_evidence_references": [],
        "registration_point_portal_global_evidence_references": [],
        "registration_point_local_measurement_ids": [],
        "registration_point_portal_global_measurement_ids": [],
        "registration_measurement_quality_status": "NOT_EVALUATED",
        "local_measurement_batch_id": None,
        "portal_global_measurement_batch_id": None,
        "local_measurement_batch_status": None,
        "portal_global_measurement_batch_status": None,
        "local_measurement_batch_input_reference": None,
        "portal_global_measurement_batch_input_reference": None,
        "local_measurement_condition_signature": None,
        "portal_global_measurement_condition_signature": None,
        "local_maximum_estimated_uncertainty_mm": None,
        "local_maximum_estimated_uncertainty_type": None,
        "local_uncertainty_limit_source_reference": None,
        "portal_global_maximum_estimated_uncertainty_mm": None,
        "portal_global_maximum_estimated_uncertainty_type": None,
        "portal_global_uncertainty_limit_source_reference": None,
        "registration_measurement_pair_count": 0,
        "registration_point_residuals_mm": [],
    }


def is_filled(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        return any(is_filled(k) and is_filled(v) for k, v in value.items())
    if isinstance(value, (list, tuple, set)):
        return any(is_filled(x) for x in value)
    return True


def _determinant_3x3(matrix: list[list[float]]) -> float:
    return (
        matrix[0][0] * (matrix[1][1] * matrix[2][2] - matrix[1][2] * matrix[2][1])
        - matrix[0][1] * (matrix[1][0] * matrix[2][2] - matrix[1][2] * matrix[2][0])
        + matrix[0][2] * (matrix[1][0] * matrix[2][1] - matrix[1][1] * matrix[2][0])
    )


def transform_aabb_to_portal_frame(
    bounds_min: list[float], bounds_max: list[float], transform: Any,
) -> tuple[list[float] | None, list[float] | None, list[str]]:
    """Transform all eight corners of a local AABB using a rigid 4x4 local-to-portal matrix.

    Matrix convention: row-major homogeneous transform, column-vector points, millimetres;
    ``p_portal = R @ p_local + t``. Scale, shear, reflection and projective transforms are rejected.
    """
    issues: list[str] = []
    if not isinstance(transform, list) or len(transform) != 4 or any(
        not isinstance(row, list) or len(row) != 4 for row in transform
    ):
        return None, None, ["INVALID_LOCAL_TO_PORTAL_TRANSFORM_SHAPE"]
    matrix: list[list[float]] = []
    for row in transform:
        values: list[float] = []
        for value in row:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                return None, None, ["INVALID_LOCAL_TO_PORTAL_TRANSFORM_VALUE"]
            values.append(float(value))
        matrix.append(values)
    if any(not math.isclose(matrix[3][i], expected, rel_tol=0.0, abs_tol=1e-12)
           for i, expected in enumerate((0.0, 0.0, 0.0, 1.0))):
        return None, None, ["LOCAL_TO_PORTAL_TRANSFORM_NOT_HOMOGENEOUS_AFFINE"]

    rotation = [row[:3] for row in matrix[:3]]
    for row in range(3):
        for column in range(3):
            dot = sum(rotation[k][row] * rotation[k][column] for k in range(3))
            expected = 1.0 if row == column else 0.0
            if not math.isclose(dot, expected, rel_tol=0.0, abs_tol=TRANSFORM_TOLERANCE):
                issues.append("LOCAL_TO_PORTAL_ROTATION_NOT_ORTHONORMAL")
                break
        if issues:
            break
    determinant = _determinant_3x3(rotation)
    if not math.isclose(determinant, 1.0, rel_tol=0.0, abs_tol=TRANSFORM_TOLERANCE):
        issues.append("LOCAL_TO_PORTAL_ROTATION_NOT_PROPER_RIGHT_HANDED")
    if issues:
        return None, None, sorted(set(issues))

    corners = [
        [x, y, z]
        for x in (bounds_min[0], bounds_max[0])
        for y in (bounds_min[1], bounds_max[1])
        for z in (bounds_min[2], bounds_max[2])
    ]
    transformed = [
        [sum(rotation[i][j] * point[j] for j in range(3)) + matrix[i][3] for i in range(3)]
        for point in corners
    ]
    if any(not math.isfinite(value) for point in transformed for value in point):
        return None, None, ["LOCAL_TO_PORTAL_TRANSFORM_NONFINITE_RESULT"]
    portal_min = [min(point[axis] for point in transformed) for axis in range(3)]
    portal_max = [max(point[axis] for point in transformed) for axis in range(3)]
    return portal_min, portal_max, []


def _point3(value: Any) -> list[float] | None:
    if not isinstance(value, list) or len(value) != 3:
        return None
    if any(isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(float(item))
           for item in value):
        return None
    return [float(item) for item in value]


def _has_non_collinear_triplet(points: list[list[float]]) -> bool:
    if len(points) < 3:
        return False
    origin = points[0]
    for index_a in range(1, len(points) - 1):
        a = [points[index_a][axis] - origin[axis] for axis in range(3)]
        for index_b in range(index_a + 1, len(points)):
            b = [points[index_b][axis] - origin[axis] for axis in range(3)]
            cross = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
            if math.sqrt(sum(item * item for item in cross)) > 1e-9:
                return True
    return False



def _measurement_quality_auditor():
    """Load the shared measurement-quality audit without duplicating its rules."""
    global _MEASUREMENT_QUALITY_AUDITOR
    if _MEASUREMENT_QUALITY_AUDITOR is not None:
        return _MEASUREMENT_QUALITY_AUDITOR
    spec = importlib.util.spec_from_file_location(
        "tr24x5_v3_measurement_quality_audit", MEASUREMENT_QUALITY_AUDIT_SCRIPT
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("MEASUREMENT_QUALITY_AUDIT_MODULE_UNAVAILABLE")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _MEASUREMENT_QUALITY_AUDITOR = module
    return module


def _read_batch_input(reference: Any, label: str) -> tuple[dict[str, Any] | None, str | None, list[str], list[str]]:
    missing: list[str] = []
    issues: list[str] = []
    if reference is None or (isinstance(reference, str) and not reference.strip()):
        missing.append(f"registration_measurement_batch_inputs.{label}_batch_input_reference")
        return None, None, missing, issues
    if not isinstance(reference, str):
        issues.append(f"{label.upper()}_MEASUREMENT_BATCH_REFERENCE_MUST_BE_A_STRING")
        return None, None, missing, issues
    candidate = Path(reference.strip())
    if candidate.is_absolute():
        issues.append(f"{label.upper()}_MEASUREMENT_BATCH_REFERENCE_MUST_BE_REPOSITORY_RELATIVE")
        return None, reference, missing, issues
    root = ROOT.resolve()
    resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        issues.append(f"{label.upper()}_MEASUREMENT_BATCH_REFERENCE_ESCAPES_REPOSITORY")
        return None, reference, missing, issues
    if not resolved.is_file():
        missing.append(f"{label}.{reference}")
        return None, reference, missing, issues
    try:
        data = json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        issues.append(f"{label.upper()}_MEASUREMENT_BATCH_INPUT_UNREADABLE_OR_INVALID_JSON")
        return None, reference, missing, issues
    if not isinstance(data, dict):
        issues.append(f"{label.upper()}_MEASUREMENT_BATCH_INPUT_NOT_AN_OBJECT")
        return None, reference, missing, issues
    return data, reference, missing, issues


def _measurement_records_by_datum(
    audit_result: dict[str, Any], label: str,
) -> tuple[dict[tuple[str, str], dict[str, Any]], list[str], list[str]]:
    missing: list[str] = []
    issues: list[str] = []
    records = audit_result.get("measurement_results")
    if not isinstance(records, list):
        return {}, missing, [f"{label.upper()}_QUALITY_AUDIT_MEASUREMENT_RESULTS_INVALID"]
    by_datum: dict[tuple[str, str], dict[str, Any]] = {}
    seen_point_ids: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            issues.append(f"{label.upper()}_QUALITY_AUDIT_RECORD_{index}_INVALID")
            continue
        point_id = record.get("point_id")
        feature_id = record.get("feature_id")
        if not isinstance(point_id, str) or not point_id.strip() or not isinstance(feature_id, str) or not feature_id.strip():
            issues.append(f"{label.upper()}_QUALITY_AUDIT_RECORD_{index}_DATUM_ID_INVALID")
            continue
        key = (point_id.strip(), feature_id.strip())
        if key in by_datum:
            issues.append(f"{label.upper()}_MULTIPLE_MEASUREMENTS_FOR_DATUM:{key[0]}:{key[1]}")
            continue
        if key[0] in seen_point_ids:
            issues.append(f"{label.upper()}_DUPLICATE_POINT_ID_ACROSS_FEATURES:{key[0]}")
        seen_point_ids.add(key[0])
        if record.get("record_status") != "MEASUREMENT_RECORD_COMPLETE_REVIEW_REQUIRED":
            if record.get("missing_fields"):
                missing.append(f"{label}.measurement[{index}].quality_record_incomplete")
            else:
                issues.append(f"{label.upper()}_MEASUREMENT_RECORD_NOT_QUALIFIED:{key[0]}")
        if record.get("quality_limit_failures"):
            issues.append(f"{label.upper()}_MEASUREMENT_RECORD_FAILS_QUALITY_LIMIT:{key[0]}")
        xyz = _point3(record.get("xyz_mm"))
        if xyz is None:
            issues.append(f"{label.upper()}_MEASUREMENT_RECORD_COORDINATES_INVALID:{key[0]}")
        evidence = record.get("evidence_reference")
        if not isinstance(evidence, str) or not evidence.strip():
            missing.append(f"{label}.measurement[{index}].evidence_reference")
        if record.get("record_status") == "MEASUREMENT_RECORD_COMPLETE_REVIEW_REQUIRED" and xyz is not None:
            by_datum[key] = {**record, "xyz_mm": xyz}
    return by_datum, missing, issues


def build_quality_gated_registration_pairs(
    region: dict[str, Any], label: str,
) -> tuple[list[dict[str, Any]], dict[str, Any], list[str], list[str]]:
    """Pair local/global datum observations only after both batches pass the shared quality audit."""
    quality_info = {
        "registration_measurement_quality_status": "BLOCKED_MISSING_MEASUREMENT_BATCHES",
        "local_measurement_batch_id": None,
        "portal_global_measurement_batch_id": None,
        "local_measurement_batch_status": None,
        "portal_global_measurement_batch_status": None,
        "local_measurement_batch_input_reference": None,
        "portal_global_measurement_batch_input_reference": None,
        "local_measurement_condition_signature": None,
        "portal_global_measurement_condition_signature": None,
        "local_maximum_estimated_uncertainty_mm": None,
        "local_maximum_estimated_uncertainty_type": None,
        "local_uncertainty_limit_source_reference": None,
        "portal_global_maximum_estimated_uncertainty_mm": None,
        "portal_global_maximum_estimated_uncertainty_type": None,
        "portal_global_uncertainty_limit_source_reference": None,
        "registration_measurement_pair_count": 0,
    }
    missing: list[str] = []
    issues: list[str] = []
    sources = region.get("registration_measurement_batch_inputs")
    if sources is None:
        missing.append(f"{label}.registration_measurement_batch_inputs")
        return [], quality_info, missing, issues
    if not isinstance(sources, dict):
        issues.append(f"{label.upper()}_REGISTRATION_MEASUREMENT_BATCH_INPUTS_NOT_AN_OBJECT")
        quality_info["registration_measurement_quality_status"] = "INVALID_MEASUREMENT_BATCH_INPUTS"
        return [], quality_info, missing, issues

    local_data, local_reference, local_missing, local_issues = _read_batch_input(
        sources.get("local_batch_input_reference"), f"{label}.local"
    )
    portal_data, portal_reference, portal_missing, portal_issues = _read_batch_input(
        sources.get("portal_global_batch_input_reference"), f"{label}.portal_global"
    )
    missing.extend(local_missing + portal_missing)
    issues.extend(local_issues + portal_issues)
    quality_info["local_measurement_batch_input_reference"] = local_reference
    quality_info["portal_global_measurement_batch_input_reference"] = portal_reference
    if local_data is None or portal_data is None or issues or missing:
        quality_info["registration_measurement_quality_status"] = "BLOCKED_MEASUREMENT_BATCH_INPUTS_UNAVAILABLE"
        return [], quality_info, missing, issues

    quality_audit = _measurement_quality_auditor()
    local_audit = quality_audit.audit(local_data)
    portal_audit = quality_audit.audit(portal_data)
    local_status = local_audit.get("batch_status")
    portal_status = portal_audit.get("batch_status")
    local_batch_id = local_audit.get("measurement_batch_id")
    portal_batch_id = portal_audit.get("measurement_batch_id")
    quality_info.update({
        "local_measurement_batch_id": local_batch_id,
        "portal_global_measurement_batch_id": portal_batch_id,
        "local_measurement_batch_status": local_status,
        "portal_global_measurement_batch_status": portal_status,
    })
    if local_batch_id is not None and portal_batch_id is not None and local_batch_id == portal_batch_id:
        issues.append(f"{label.upper()}_LOCAL_AND_PORTAL_BATCH_IDS_MUST_BE_DISTINCT")
    required_status = "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"
    for batch_label, batch_data, audit_result, status in (
        ("local", local_data, local_audit, local_status),
        ("portal_global", portal_data, portal_audit, portal_status),
    ):
        criteria = audit_result.get("acceptance_criteria", {})
        declared = batch_data.get("acceptance_criteria", {})
        quality_info[f"{batch_label}_maximum_estimated_uncertainty_mm"] = (
            criteria.get("maximum_estimated_uncertainty_mm")
            if isinstance(criteria, dict) else None
        )
        quality_info[f"{batch_label}_maximum_estimated_uncertainty_type"] = (
            criteria.get("maximum_estimated_uncertainty_type")
            if isinstance(criteria, dict) else None
        )
        quality_info[f"{batch_label}_uncertainty_limit_source_reference"] = (
            declared.get("uncertainty_limit_source_reference")
            if isinstance(declared, dict) else None
        )
        declared_criteria = batch_data.get("acceptance_criteria", {})
        if (
            not isinstance(criteria, dict)
            or criteria.get("maximum_estimated_uncertainty_mm") is None
            or criteria.get("maximum_estimated_uncertainty_type") not in {
                "STANDARD_UNCERTAINTY", "EXPANDED_UNCERTAINTY"
            }
            or not isinstance(declared, dict)
            or not isinstance(declared.get("uncertainty_limit_source_reference"), str)
            or not declared["uncertainty_limit_source_reference"].strip()
        ):
            missing.append(
                f"{label}.{batch_label}_batch_requires_sourced_maximum_estimated_uncertainty"
            )
        if status != required_status:
            if status in {
                "BLOCKED_INCOMPLETE_MEASUREMENT_DATA",
                "COMPLETE_RECORDS_REVIEW_REQUIRED_NO_ACCEPTANCE_LIMITS",
            }:
                missing.append(f"{label}.{batch_label}_batch_quality_gate:{status}")
            else:
                issues.append(f"{label.upper()}_{batch_label.upper()}_BATCH_QUALITY_GATE_FAILED:{status}")
        if audit_result.get("unit") != "mm":
            issues.append(f"{label.upper()}_{batch_label.upper()}_BATCH_UNIT_NOT_MM")
    local_frame = local_audit.get("coordinate_frame")
    portal_frame = portal_audit.get("coordinate_frame")
    expected_local_frame = region.get("coordinate_frame")
    if local_frame != expected_local_frame:
        issues.append(f"{label.upper()}_LOCAL_BATCH_COORDINATE_FRAME_MISMATCH")
    if portal_frame != TARGET_COORDINATE_FRAME:
        issues.append(f"{label.upper()}_PORTAL_BATCH_COORDINATE_FRAME_MISMATCH")
    if issues or missing:
        quality_info["registration_measurement_quality_status"] = (
            "INVALID_MEASUREMENT_BATCH_QUALITY_OR_FRAME" if issues
            else "BLOCKED_MEASUREMENT_BATCH_QUALITY_OR_FRAME"
        )
        return [], quality_info, missing, issues

    def uncertainty_signature(audit_result: dict[str, Any], batch_label: str):
        records = audit_result.get("measurement_results", [])
        uncertainty_types = {
            record.get("uncertainty_type") for record in records if isinstance(record, dict)
        }
        if len(uncertainty_types) != 1:
            issues.append(f"{label.upper()}_{batch_label.upper()}_BATCH_UNCERTAINTY_TYPES_NOT_HOMOGENEOUS")
            return None, None
        uncertainty_type = next(iter(uncertainty_types))
        if uncertainty_type == "EXPANDED_UNCERTAINTY":
            coverage_factors = {
                record.get("uncertainty_coverage_factor")
                for record in records if isinstance(record, dict)
            }
            if len(coverage_factors) != 1:
                issues.append(f"{label.upper()}_{batch_label.upper()}_BATCH_COVERAGE_FACTORS_NOT_HOMOGENEOUS")
                return uncertainty_type, None
            return uncertainty_type, next(iter(coverage_factors))
        return uncertainty_type, None

    local_uncertainty_signature = uncertainty_signature(local_audit, "local")
    portal_uncertainty_signature = uncertainty_signature(portal_audit, "portal_global")
    if local_uncertainty_signature != portal_uncertainty_signature:
        issues.append(f"{label.upper()}_LOCAL_PORTAL_UNCERTAINTY_TYPES_DIFFER")
    if issues or missing:
        quality_info["registration_measurement_quality_status"] = (
            "INVALID_MEASUREMENT_BATCH_QUALITY_OR_FRAME" if issues
            else "BLOCKED_MEASUREMENT_BATCH_QUALITY_OR_FRAME"
        )
        return [], quality_info, missing, issues

    local_records, local_record_missing, local_record_issues = _measurement_records_by_datum(
        local_audit, f"{label}.local"
    )
    portal_records, portal_record_missing, portal_record_issues = _measurement_records_by_datum(
        portal_audit, f"{label}.portal_global"
    )
    missing.extend(local_record_missing + portal_record_missing)
    issues.extend(local_record_issues + portal_record_issues)
    condition_fields = (
        "measured_at", "measurement_session_id", "measured_by", "instrument_id",
        "measurement_method", "operating_conditions_reference",
    )

    def condition_signature(
        records: dict[tuple[str, str], dict[str, Any]], batch_label: str,
    ) -> dict[str, Any] | None:
        signatures = {
            tuple(record.get(field) for field in condition_fields)
            for record in records.values()
        }
        if len(signatures) != 1:
            issues.append(
                f"{label.upper()}_{batch_label.upper()}_REGISTRATION_BATCH_CONDITIONS_NOT_HOMOGENEOUS"
            )
            return None
        values = next(iter(signatures))
        return dict(zip(condition_fields, values))

    local_condition_signature = condition_signature(local_records, "local")
    portal_condition_signature = condition_signature(portal_records, "portal_global")
    quality_info["local_measurement_condition_signature"] = local_condition_signature
    quality_info["portal_global_measurement_condition_signature"] = portal_condition_signature
    if issues or missing:
        quality_info["registration_measurement_quality_status"] = (
            "INVALID_MEASUREMENT_DATUM_PAIRS" if issues else "BLOCKED_INCOMPLETE_MEASUREMENT_DATUM_PAIRS"
        )
        return [], quality_info, missing, issues

    local_keys = set(local_records)
    portal_keys = set(portal_records)
    if local_keys != portal_keys:
        local_only = sorted(local_keys - portal_keys)
        portal_only = sorted(portal_keys - local_keys)
        issues.append(
            f"{label.upper()}_LOCAL_PORTAL_DATUM_SETS_DIFFER:"
            f"local_only={local_only};portal_only={portal_only}"
        )
    if missing or issues:
        quality_info["registration_measurement_quality_status"] = (
            "INVALID_MEASUREMENT_DATUM_PAIRS" if issues else "BLOCKED_INCOMPLETE_MEASUREMENT_DATUM_PAIRS"
        )
        return [], quality_info, missing, issues

    pairs: list[dict[str, Any]] = []
    for point_id, feature_id in sorted(local_keys):
        local_record = local_records[(point_id, feature_id)]
        portal_record = portal_records[(point_id, feature_id)]
        local_evidence = local_record["evidence_reference"]
        portal_evidence = portal_record["evidence_reference"]
        pairs.append({
            "point_id": point_id,
            "local_xyz_mm": local_record["xyz_mm"],
            "portal_global_xyz_mm": portal_record["xyz_mm"],
            "local_measurement_id": local_record["measurement_id"],
            "portal_global_measurement_id": portal_record["measurement_id"],
            "local_estimated_uncertainty_mm": local_record["estimated_uncertainty_mm"],
            "portal_global_estimated_uncertainty_mm": portal_record["estimated_uncertainty_mm"],
            "local_uncertainty_type": local_record["uncertainty_type"],
            "portal_global_uncertainty_type": portal_record["uncertainty_type"],
            "local_uncertainty_coverage_factor": local_record["uncertainty_coverage_factor"],
            "portal_global_uncertainty_coverage_factor": portal_record["uncertainty_coverage_factor"],
            "local_evidence_reference": local_evidence,
            "portal_global_evidence_reference": portal_evidence,
            "evidence_reference": f"local:{local_evidence}|portal_global:{portal_evidence}",
        })
    quality_info["registration_measurement_pair_count"] = len(pairs)
    quality_info["registration_measurement_quality_status"] = "BOTH_BATCHES_MEET_DECLARED_QUALITY_LIMITS"
    return pairs, quality_info, missing, issues


def validate_registration_residual_uncertainty_evaluation(
    evaluation: Any, point_ids: list[str], residuals: list[float],
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Validate externally evaluated upper coverage limits for scalar point residuals.

    This audit deliberately does not synthesize a covariance model from scalar point
    uncertainties. The supplied coverage limits must come from a documented model
    that includes both measurement batches, transform uncertainty and material
    correlations for the residual measurand.
    """
    metrics: dict[str, Any] = {
        "registration_uncertainty_evaluation_status": "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION",
        "registration_uncertainty_evaluation_method": None,
        "registration_uncertainty_model_reference": None,
        "registration_uncertainty_evaluation_reference": None,
        "registration_uncertainty_review_authority": None,
        "registration_uncertainty_coverage_probability": None,
        "registration_uncertainty_coverage_scope": None,
        "registration_uncertainty_decision_rule": None,
        "registration_uncertainty_decision_rule_source_reference": None,
        "registration_point_residual_upper_coverage_limits_mm": [],
    }
    missing: list[str] = []
    issues: list[str] = []
    if not isinstance(evaluation, dict):
        missing.append("registration_residual_uncertainty_evaluation")
        return metrics, missing, issues

    method = evaluation.get("evaluation_method")
    if not isinstance(method, str) or method not in {
        "GUM_FIRST_ORDER", "MONTE_CARLO", "OTHER_DOCUMENTED"
    }:
        if method is None or method == "":
            missing.append("registration_residual_uncertainty_evaluation.evaluation_method")
        else:
            issues.append("INVALID_REGISTRATION_RESIDUAL_UNCERTAINTY_EVALUATION_METHOD")
    else:
        metrics["registration_uncertainty_evaluation_method"] = method

    for field, metric_key in (
        ("model_reference", "registration_uncertainty_model_reference"),
        ("evaluation_evidence_reference", "registration_uncertainty_evaluation_reference"),
        ("review_authority", "registration_uncertainty_review_authority"),
        ("decision_rule_source_reference", "registration_uncertainty_decision_rule_source_reference"),
    ):
        value = evaluation.get(field)
        if not isinstance(value, str) or not value.strip():
            missing.append(f"registration_residual_uncertainty_evaluation.{field}")
        elif metric_key:
            metrics[metric_key] = value.strip()

    probability = evaluation.get("coverage_probability")
    if (
        isinstance(probability, bool)
        or not isinstance(probability, (int, float))
        or not math.isfinite(float(probability))
        or not 0.0 < float(probability) < 1.0
    ):
        if probability is None:
            missing.append("registration_residual_uncertainty_evaluation.coverage_probability")
        else:
            issues.append("INVALID_REGISTRATION_RESIDUAL_COVERAGE_PROBABILITY")
    else:
        metrics["registration_uncertainty_coverage_probability"] = float(probability)

    coverage_scope = evaluation.get("coverage_scope")
    if coverage_scope != "JOINT_ALL_REGISTRATION_POINT_RESIDUALS":
        if coverage_scope is None or coverage_scope == "":
            missing.append("registration_residual_uncertainty_evaluation.coverage_scope")
        else:
            issues.append("UNSUPPORTED_REGISTRATION_RESIDUAL_COVERAGE_SCOPE")
    else:
        metrics["registration_uncertainty_coverage_scope"] = coverage_scope

    decision_rule = evaluation.get("decision_rule")
    if decision_rule != "UPPER_COVERAGE_LIMIT_WITHIN_TOLERANCE":
        if decision_rule is None or decision_rule == "":
            missing.append("registration_residual_uncertainty_evaluation.decision_rule")
        else:
            issues.append("UNSUPPORTED_REGISTRATION_UNCERTAINTY_DECISION_RULE")
    else:
        metrics["registration_uncertainty_decision_rule"] = decision_rule

    point_results = evaluation.get("point_results")
    if not isinstance(point_results, list):
        missing.append("registration_residual_uncertainty_evaluation.point_results")
        return metrics, missing, issues

    by_point: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(point_results):
        if not isinstance(item, dict):
            issues.append(f"INVALID_REGISTRATION_RESIDUAL_UNCERTAINTY_POINT_RESULT_{index}")
            continue
        point_id = item.get("point_id")
        if not isinstance(point_id, str) or not point_id.strip():
            issues.append(f"INVALID_REGISTRATION_RESIDUAL_UNCERTAINTY_POINT_ID_{index}")
            continue
        point_id = point_id.strip()
        if point_id in by_point:
            issues.append(f"DUPLICATE_REGISTRATION_RESIDUAL_UNCERTAINTY_POINT_ID:{point_id}")
            continue
        by_point[point_id] = item

    unexpected_ids = sorted(set(by_point) - set(point_ids))
    if unexpected_ids:
        issues.append(
            "UNEXPECTED_REGISTRATION_RESIDUAL_UNCERTAINTY_POINT_IDS:" + ",".join(unexpected_ids)
        )

    upper_limits: list[float | None] = []
    for point_id, residual in zip(point_ids, residuals):
        item = by_point.get(point_id)
        if item is None:
            missing.append(
                f"registration_residual_uncertainty_evaluation.point_results[{point_id}]"
            )
            upper_limits.append(None)
            continue
        upper_limit = item.get("residual_upper_coverage_limit_mm")
        if (
            isinstance(upper_limit, bool)
            or not isinstance(upper_limit, (int, float))
            or not math.isfinite(float(upper_limit))
            or float(upper_limit) < 0.0
        ):
            if upper_limit is None:
                missing.append(
                    f"registration_residual_uncertainty_evaluation.point_results[{point_id}].residual_upper_coverage_limit_mm"
                )
            else:
                issues.append(f"INVALID_RESIDUAL_UPPER_COVERAGE_LIMIT_MM:{point_id}")
            upper_limits.append(None)
            continue
        if float(upper_limit) + 1e-12 < residual:
            issues.append(f"RESIDUAL_UPPER_COVERAGE_LIMIT_BELOW_OBSERVED_RESIDUAL:{point_id}")
        evidence = item.get("evidence_reference")
        if not isinstance(evidence, str) or not evidence.strip():
            missing.append(
                f"registration_residual_uncertainty_evaluation.point_results[{point_id}].evidence_reference"
            )
        upper_limits.append(float(upper_limit))

    metrics["registration_point_residual_upper_coverage_limits_mm"] = upper_limits
    if issues:
        metrics["registration_uncertainty_evaluation_status"] = "INVALID_REGISTRATION_UNCERTAINTY_EVALUATION"
    elif missing:
        metrics["registration_uncertainty_evaluation_status"] = "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
    else:
        metrics["registration_uncertainty_evaluation_status"] = "EVALUATED_REVIEW_REQUIRED"
    return metrics, missing, sorted(set(issues))


def verify_transform_registration(
    transform: Any, point_pairs: Any, tolerance_mm: Any,
    uncertainty_evaluation: Any = None,
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Verify a rigid transform and apply guarded acceptance to externally evaluated residual uncertainty."""
    metrics = {
        "registration_status": "BLOCKED_MISSING_REGISTRATION_EVIDENCE",
        "registration_point_count": 0,
        "registration_max_residual_mm": None,
        "registration_rms_residual_mm": None,
        "registration_tolerance_mm": None,
        "registration_uncertainty_evaluation_status": "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION",
        "registration_uncertainty_evaluation_method": None,
        "registration_uncertainty_model_reference": None,
        "registration_uncertainty_evaluation_reference": None,
        "registration_uncertainty_review_authority": None,
        "registration_uncertainty_coverage_probability": None,
        "registration_uncertainty_coverage_scope": None,
        "registration_uncertainty_decision_rule": None,
        "registration_uncertainty_decision_rule_source_reference": None,
        "registration_point_residual_upper_coverage_limits_mm": [],
        "registration_point_ids": [],
        "registration_point_evidence_references": [],
        "registration_point_local_evidence_references": [],
        "registration_point_portal_global_evidence_references": [],
        "registration_point_residuals_mm": [],
    }
    missing: list[str] = []
    issues: list[str] = []
    matrix_min, matrix_max, matrix_issues = transform_aabb_to_portal_frame([0.0, 0.0, 0.0], [0.0, 0.0, 0.0], transform)
    if matrix_issues or matrix_min is None or matrix_max is None:
        issues.extend(matrix_issues or ["INVALID_TRANSFORM_FOR_REGISTRATION"])
        metrics["registration_status"] = "INVALID_REGISTRATION_TRANSFORM"
        return metrics, missing, sorted(set(issues))
    if isinstance(tolerance_mm, bool) or not isinstance(tolerance_mm, (int, float)) or not math.isfinite(float(tolerance_mm)) or float(tolerance_mm) <= 0:
        issues.append("INVALID_REGISTRATION_TOLERANCE_MM")
    else:
        metrics["registration_tolerance_mm"] = float(tolerance_mm)
    if point_pairs is None or point_pairs == []:
        missing.append("registration_point_pairs")
        if issues:
            metrics["registration_status"] = "INVALID_REGISTRATION_EVIDENCE"
        return metrics, missing, issues
    if not isinstance(point_pairs, list):
        issues.append("REGISTRATION_POINT_PAIRS_NOT_A_LIST")
        metrics["registration_status"] = "INVALID_REGISTRATION_EVIDENCE"
        return metrics, missing, issues
    if len(point_pairs) < 4:
        missing.append("registration_point_pairs_at_least_four_required")

    local_points: list[list[float]] = []
    portal_points: list[list[float]] = []
    point_ids: list[str] = []
    point_evidence_references: list[str] = []
    point_local_evidence_references: list[str] = []
    point_portal_evidence_references: list[str] = []
    point_local_measurement_ids: list[str | None] = []
    point_portal_measurement_ids: list[str | None] = []
    point_local_uncertainties: list[float | None] = []
    point_portal_uncertainties: list[float | None] = []
    point_local_uncertainty_types: list[str | None] = []
    point_portal_uncertainty_types: list[str | None] = []
    point_local_coverage_factors: list[float | None] = []
    point_portal_coverage_factors: list[float | None] = []
    for index, pair in enumerate(point_pairs):
        if not isinstance(pair, dict):
            issues.append(f"INVALID_REGISTRATION_POINT_PAIR_{index}")
            continue
        point_id = pair.get("point_id")
        local = _point3(pair.get("local_xyz_mm"))
        portal = _point3(pair.get("portal_global_xyz_mm"))
        point_evidence = pair.get("evidence_reference")
        local_evidence = pair.get("local_evidence_reference")
        portal_evidence = pair.get("portal_global_evidence_reference")
        if not isinstance(point_id, str) or not point_id.strip() or local is None or portal is None:
            issues.append(f"INVALID_REGISTRATION_POINT_PAIR_{index}")
            continue
        if not isinstance(point_evidence, str) or not point_evidence.strip():
            missing.append(f"registration_point_pairs[{index}].evidence_reference")
        if isinstance(local_evidence, str) and isinstance(portal_evidence, str):
            if not local_evidence.strip() or not portal_evidence.strip():
                missing.append(f"registration_point_pairs[{index}].local_or_portal_evidence_reference")
        elif local_evidence is not None or portal_evidence is not None:
            issues.append(f"INVALID_REGISTRATION_POINT_PAIR_EVIDENCE_{index}")
        point_ids.append(point_id.strip())
        point_evidence_references.append(point_evidence.strip() if isinstance(point_evidence, str) else "")
        point_local_evidence_references.append(local_evidence.strip() if isinstance(local_evidence, str) else "")
        point_portal_evidence_references.append(portal_evidence.strip() if isinstance(portal_evidence, str) else "")
        point_local_measurement_ids.append(pair.get("local_measurement_id"))
        point_portal_measurement_ids.append(pair.get("portal_global_measurement_id"))
        point_local_uncertainties.append(pair.get("local_estimated_uncertainty_mm"))
        point_portal_uncertainties.append(pair.get("portal_global_estimated_uncertainty_mm"))
        point_local_uncertainty_types.append(pair.get("local_uncertainty_type"))
        point_portal_uncertainty_types.append(pair.get("portal_global_uncertainty_type"))
        point_local_coverage_factors.append(pair.get("local_uncertainty_coverage_factor"))
        point_portal_coverage_factors.append(pair.get("portal_global_uncertainty_coverage_factor"))
        local_points.append(local)
        portal_points.append(portal)
    if len(set(point_ids)) != len(point_ids):
        issues.append("DUPLICATE_REGISTRATION_POINT_IDS")
    if len({tuple(point) for point in local_points}) != len(local_points):
        issues.append("DUPLICATE_LOCAL_REGISTRATION_COORDINATES")
    if len({tuple(point) for point in portal_points}) != len(portal_points):
        issues.append("DUPLICATE_PORTAL_REGISTRATION_COORDINATES")
    metrics["registration_point_count"] = len(local_points)
    metrics["registration_point_ids"] = point_ids
    metrics["registration_point_evidence_references"] = point_evidence_references
    metrics["registration_point_local_evidence_references"] = point_local_evidence_references
    metrics["registration_point_portal_global_evidence_references"] = point_portal_evidence_references
    metrics["registration_point_local_measurement_ids"] = point_local_measurement_ids
    metrics["registration_point_portal_global_measurement_ids"] = point_portal_measurement_ids
    if 3 <= len(local_points) and not _has_non_collinear_triplet(local_points):
        issues.append("LOCAL_REGISTRATION_POINTS_COLLINEAR")
    if 3 <= len(portal_points) and not _has_non_collinear_triplet(portal_points):
        issues.append("PORTAL_REGISTRATION_POINTS_COLLINEAR")
    if len(local_points) < 3 or len(portal_points) < 3:
        missing.append("at_least_three_valid_non_collinear_registration_point_pairs")
    if issues:
        metrics["registration_status"] = "INVALID_REGISTRATION_EVIDENCE"
        return metrics, missing, sorted(set(issues))

    matrix = [[float(value) for value in row] for row in transform]
    residuals: list[float] = []
    for local, portal in zip(local_points, portal_points):
        mapped = [sum(matrix[row][column] * local[column] for column in range(3)) + matrix[row][3]
                  for row in range(3)]
        residuals.append(math.hypot(*(mapped[axis] - portal[axis] for axis in range(3))))
    if any(not math.isfinite(value) for value in residuals):
        metrics["registration_status"] = "INVALID_REGISTRATION_EVIDENCE"
        issues.append("NONFINITE_REGISTRATION_RESIDUAL")
        return metrics, missing, issues
    maximum = max(residuals)
    rms = math.hypot(*residuals) / math.sqrt(len(residuals))
    metrics["registration_max_residual_mm"] = maximum
    metrics["registration_rms_residual_mm"] = rms
    if len(point_pairs) < 4:
        uncertainty_metrics = {
            "registration_uncertainty_evaluation_status": "NOT_EVALUATED_INSUFFICIENT_REGISTRATION_REDUNDANCY",
            "registration_uncertainty_evaluation_method": None,
            "registration_uncertainty_model_reference": None,
            "registration_uncertainty_evaluation_reference": None,
            "registration_uncertainty_coverage_probability": None,
            "registration_uncertainty_decision_rule_source_reference": None,
            "registration_point_residual_upper_coverage_limits_mm": [],
        }
        uncertainty_missing, uncertainty_issues = [], []
    else:
        uncertainty_metrics, uncertainty_missing, uncertainty_issues = (
            validate_registration_residual_uncertainty_evaluation(
                uncertainty_evaluation, point_ids, residuals,
            )
        )
    metrics.update(uncertainty_metrics)
    missing.extend(uncertainty_missing)
    issues.extend(uncertainty_issues)
    upper_limits = metrics["registration_point_residual_upper_coverage_limits_mm"]
    uncertainty_point_results = (
        uncertainty_evaluation.get("point_results", [])
        if isinstance(uncertainty_evaluation, dict)
        and isinstance(uncertainty_evaluation.get("point_results"), list)
        else []
    )
    uncertainty_results_by_point = {
        item["point_id"].strip(): item
        for item in uncertainty_point_results
        if isinstance(item, dict)
        and isinstance(item.get("point_id"), str)
        and item["point_id"].strip()
    }
    metrics["registration_point_residuals_mm"] = [
        {
            "point_id": point_id,
            "evidence_reference": evidence_reference,
            "local_evidence_reference": local_evidence_reference,
            "portal_global_evidence_reference": portal_evidence_reference,
            "local_measurement_id": local_measurement_id,
            "portal_global_measurement_id": portal_measurement_id,
            "local_estimated_uncertainty_mm": local_uncertainty,
            "portal_global_estimated_uncertainty_mm": portal_uncertainty,
            "local_uncertainty_type": local_uncertainty_type,
            "portal_global_uncertainty_type": portal_uncertainty_type,
            "local_uncertainty_coverage_factor": local_coverage_factor,
            "portal_global_uncertainty_coverage_factor": portal_coverage_factor,
            "residual_mm": residual,
            "residual_upper_coverage_limit_mm": upper_limit,
            "residual_uncertainty_evidence_reference": (
                uncertainty_results_by_point.get(point_id, {}).get("evidence_reference")
            ),
        }
        for (
            point_id, evidence_reference, local_evidence_reference,
            portal_evidence_reference, local_measurement_id, portal_measurement_id,
            local_uncertainty, portal_uncertainty, local_uncertainty_type,
            portal_uncertainty_type, local_coverage_factor, portal_coverage_factor,
            residual, upper_limit,
        ) in zip(
            point_ids, point_evidence_references, point_local_evidence_references,
            point_portal_evidence_references, point_local_measurement_ids,
            point_portal_measurement_ids, point_local_uncertainties, point_portal_uncertainties,
            point_local_uncertainty_types, point_portal_uncertainty_types,
            point_local_coverage_factors, point_portal_coverage_factors, residuals,
            upper_limits,
        )
    ]
    if len(point_pairs) < 4:
        metrics["registration_status"] = "BLOCKED_INSUFFICIENT_REGISTRATION_REDUNDANCY"
    elif issues:
        metrics["registration_status"] = "INVALID_REGISTRATION_UNCERTAINTY_EVALUATION"
    elif maximum > float(tolerance_mm):
        metrics["registration_status"] = "REGISTRATION_RESIDUAL_EXCEEDS_TOLERANCE"
        issues.append("TRANSFORM_REGISTRATION_RESIDUAL_EXCEEDS_TOLERANCE")
    elif missing:
        metrics["registration_status"] = "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
    elif any(value is not None and value > float(tolerance_mm) for value in upper_limits):
        metrics["registration_status"] = "REGISTRATION_RESIDUAL_UNCERTAINTY_EXCEEDS_TOLERANCE"
        issues.append("TRANSFORM_REGISTRATION_RESIDUAL_UNCERTAINTY_EXCEEDS_TOLERANCE")
    else:
        metrics["registration_status"] = "REGISTRATION_WITHIN_UNCERTAINTY_GUARDED_TOLERANCE"
    return metrics, missing, issues


def parse_bounds(
    region: Any, label: str,
) -> tuple[list[float] | None, list[float] | None, list[str], list[str], dict[str, Any]]:
    missing: list[str] = []
    issues: list[str] = []
    frame_info = empty_frame_info()
    if not isinstance(region, dict):
        return None, None, [f"{label}"], [f"{label.upper()}_NOT_AN_OBJECT"], frame_info
    for field in ("id", "source_reference"):
        if not is_filled(region.get(field)):
            missing.append(f"{label}.{field}")
    authority = region.get("geometry_authority")
    if authority in (None, "", "NOT_VERIFIED"):
        missing.append(f"{label}.geometry_authority")
    elif authority not in VERIFIED_AUTHORITIES:
        issues.append(f"{label.upper()}_GEOMETRY_AUTHORITY_NOT_VERIFIED")
    parsed: list[list[float]] = []
    for field in ("bounds_min_xyz_mm", "bounds_max_xyz_mm"):
        raw = region.get(field)
        if not isinstance(raw, list) or len(raw) != 3:
            missing.append(f"{label}.{field}")
            parsed.append([])
            continue
        values: list[float] = []
        for value in raw:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                issues.append(f"{label.upper()}_INVALID_{field.upper()}")
                values = []
                break
            values.append(float(value))
        parsed.append(values)
    if len(parsed[0]) == 3 and len(parsed[1]) == 3:
        for axis, (lo, hi) in enumerate(zip(parsed[0], parsed[1])):
            if lo > hi:
                issues.append(f"{label.upper()}_MIN_EXCEEDS_MAX_AXIS_{axis}")

    coordinate_frame = region.get("coordinate_frame")
    if not isinstance(coordinate_frame, str) or not coordinate_frame.strip():
        missing.append(f"{label}.coordinate_frame")
    else:
        coordinate_frame = coordinate_frame.strip()
        frame_info["source_coordinate_frame"] = coordinate_frame
    transform = region.get("transform_to_v3_portal_global")
    transform_reference = region.get("transform_reference")
    transform_authority = region.get("transform_authority")
    registration_point_pairs = region.get("registration_point_pairs")
    registration_tolerance = region.get("registration_tolerance_mm")
    registration_tolerance_source = region.get("registration_tolerance_source_reference")
    registration_evidence = region.get("registration_evidence_reference")
    registration_authority = region.get("registration_authority")
    registration_uncertainty_evaluation = region.get("registration_residual_uncertainty_evaluation")
    frame_info["transform_reference"] = transform_reference
    frame_info["transform_authority"] = transform_authority
    frame_info["registration_evidence_reference"] = registration_evidence
    frame_info["registration_authority"] = registration_authority
    frame_info["registration_tolerance_source_reference"] = registration_tolerance_source

    if isinstance(coordinate_frame, str) and coordinate_frame == TARGET_COORDINATE_FRAME:
        frame_info["registration_measurement_quality_status"] = "NOT_REQUIRED_GLOBAL_FRAME"
        unexpected = (
            transform, transform_reference, transform_authority, registration_point_pairs,
            registration_tolerance, registration_tolerance_source, registration_evidence,
            registration_authority, region.get("registration_measurement_batch_inputs"),
            registration_uncertainty_evaluation,
        )
        manual_points_unexpected = registration_point_pairs not in (None, [])
        if any(is_filled(item) for item in unexpected) or manual_points_unexpected:
            issues.append(f"{label.upper()}_UNEXPECTED_TRANSFORM_OR_REGISTRATION_FOR_PORTAL_GLOBAL_FRAME")
    elif isinstance(coordinate_frame, str) and coordinate_frame.strip():
        if not is_filled(transform):
            missing.append(f"{label}.transform_to_v3_portal_global")
        if not is_filled(transform_reference):
            missing.append(f"{label}.transform_reference")
        if transform_authority in (None, "", "NOT_VERIFIED"):
            missing.append(f"{label}.transform_authority")
        elif transform_authority not in VERIFIED_AUTHORITIES:
            issues.append(f"{label.upper()}_TRANSFORM_AUTHORITY_NOT_VERIFIED")
        if not is_filled(registration_evidence):
            missing.append(f"{label}.registration_evidence_reference")
        if registration_authority in (None, "", "NOT_VERIFIED"):
            missing.append(f"{label}.registration_authority")
        elif registration_authority not in VERIFIED_AUTHORITIES:
            issues.append(f"{label.upper()}_REGISTRATION_AUTHORITY_NOT_VERIFIED")
        if not is_filled(registration_tolerance_source):
            missing.append(f"{label}.registration_tolerance_source_reference")
        transform_validation_issues: list[str] = []
        if is_filled(transform):
            _, _, transform_validation_issues = transform_aabb_to_portal_frame(
                [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], transform
            )
            issues.extend(
                f"{label.upper()}_{item}" for item in transform_validation_issues
            )
        quality_pairs, quality_metrics, quality_missing, quality_issues = (
            build_quality_gated_registration_pairs(region, label)
        )
        for key, value in quality_metrics.items():
            frame_info[key] = value
        missing.extend(quality_missing)
        issues.extend(quality_issues)
        if registration_point_pairs not in (None, []):
            issues.append(f"{label.upper()}_MANUAL_REGISTRATION_POINT_PAIRS_NOT_QUALITY_AUDITED")
        if (
            is_filled(transform) and not transform_validation_issues
            and quality_pairs and not quality_missing and not quality_issues
        ):
            registration_metrics, registration_missing, registration_issues = verify_transform_registration(
                transform, quality_pairs, registration_tolerance,
                registration_uncertainty_evaluation,
            )
        else:
            registration_metrics = {
                "registration_status": (
                    "INVALID_REGISTRATION_TRANSFORM" if transform_validation_issues
                    else "BLOCKED_MISSING_REGISTRATION_EVIDENCE"
                ),
                "registration_point_count": 0,
                "registration_max_residual_mm": None,
                "registration_rms_residual_mm": None,
                "registration_tolerance_mm": None,
                "registration_uncertainty_evaluation_status": "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION",
                "registration_uncertainty_evaluation_method": None,
                "registration_uncertainty_model_reference": None,
                "registration_uncertainty_evaluation_reference": None,
                "registration_uncertainty_coverage_probability": None,
                "registration_uncertainty_decision_rule_source_reference": None,
                "registration_point_residual_upper_coverage_limits_mm": [],
                "registration_point_ids": [],
                "registration_point_evidence_references": [],
                "registration_point_local_evidence_references": [],
                "registration_point_portal_global_evidence_references": [],
                "registration_point_local_measurement_ids": [],
                "registration_point_portal_global_measurement_ids": [],
                "registration_point_residuals_mm": [],
            }
            registration_missing, registration_issues = [], []
        missing.extend(f"{label}.{item}" for item in registration_missing)
        issues.extend(f"{label.upper()}_{item}" for item in registration_issues)
        for key, value in registration_metrics.items():
            frame_info[key] = value
        transform_evidence_complete = (
            is_filled(transform_reference)
            and transform_authority in VERIFIED_AUTHORITIES
            and is_filled(registration_evidence)
            and registration_authority in VERIFIED_AUTHORITIES
            and is_filled(registration_tolerance_source)
        )
        if (transform_evidence_complete
                and frame_info["registration_measurement_quality_status"] == "BOTH_BATCHES_MEET_DECLARED_QUALITY_LIMITS"
            and registration_metrics["registration_status"] == "REGISTRATION_WITHIN_UNCERTAINTY_GUARDED_TOLERANCE"
                and not registration_missing
                and not registration_issues):
            if len(parsed[0]) == 3 and len(parsed[1]) == 3 and all(
                lo <= hi for lo, hi in zip(parsed[0], parsed[1])
            ):
                transformed_min, transformed_max, transform_issues = transform_aabb_to_portal_frame(
                    parsed[0], parsed[1], transform
                )
                issues.extend(f"{label.upper()}_{item}" for item in transform_issues)
                if transformed_min is not None and transformed_max is not None:
                    parsed = [transformed_min, transformed_max]
                    frame_info["transform_applied"] = True

    if len(parsed[0]) == 3 and len(parsed[1]) == 3 and not issues:
        frame_info["bounds_min_xyz_mm_in_portal_frame"] = parsed[0]
        frame_info["bounds_max_xyz_mm_in_portal_frame"] = parsed[1]
    return (parsed[0] or None), (parsed[1] or None), missing, issues, frame_info


def aabb_clearance(
    access_min: list[float], access_max: list[float],
    obstacle_min: list[float], obstacle_max: list[float],
) -> dict[str, Any]:
    """Return nearest Euclidean separation between two enclosing AABBs."""
    axis_gaps = [
        max(0.0, obstacle_min[i] - access_max[i], access_min[i] - obstacle_max[i])
        for i in range(3)
    ]
    clearance = math.hypot(*axis_gaps)
    intersection_lengths = [
        min(access_max[i], obstacle_max[i]) - max(access_min[i], obstacle_min[i])
        for i in range(3)
    ]
    if all(length > 0.0 for length in intersection_lengths):
        relation = "AABB_OVERLAP"
    elif clearance <= 1e-9:
        relation = "AABB_TOUCH_OR_ZERO_CLEARANCE"
    else:
        relation = "AABB_SEPARATED"
    overlap_volume = math.prod(max(0.0, length) for length in intersection_lengths)
    return {
        "axis_separation_xyz_mm": axis_gaps,
        "minimum_aabb_separation_mm": clearance,
        "relation": relation,
        "intersection_extent_xyz_mm": intersection_lengths,
        "aabb_overlap_volume_mm3": overlap_volume,
    }


def audit_check(check: Any, architecture_code: str, index: int) -> dict[str, Any]:
    location = f"architecture[{architecture_code}].checks[{index}]"
    if not isinstance(check, dict):
        return {
            "location": location, "criterion_id": None,
            "geometry_result": "INVALID_INPUT",
            "missing_fields": ["check object"], "issues": ["CHECK_NOT_AN_OBJECT"],
            "minimum_aabb_separation_mm": None, "required_clearance_mm": None,
            "access_coordinate_transform": empty_frame_info(),
            "obstruction_coordinate_transform": empty_frame_info(),
        }
    missing: list[str] = []
    issues: list[str] = []
    declared = check.get("review_status")
    if declared not in REVIEW_STATUSES:
        issues.append("UNKNOWN_DECLARED_REVIEW_STATUS")
    if not is_filled(check.get("reviewer")):
        missing.append("reviewer")
    review_date = check.get("review_date")
    if not is_filled(review_date):
        missing.append("review_date")
    elif not isinstance(review_date, str):
        issues.append("INVALID_REVIEW_DATE")
    else:
        try:
            date.fromisoformat(review_date)
        except ValueError:
            issues.append("INVALID_REVIEW_DATE")
    evidence = check.get("evidence_references")
    if not isinstance(evidence, list) or not evidence:
        missing.append("evidence_references")
    elif any(not isinstance(item, str) or not item.strip() for item in evidence):
        issues.append("EMPTY_OR_INVALID_EVIDENCE_REFERENCE")
    if declared == "NOT_APPLICABLE":
        if not is_filled(check.get("not_applicable_reason")):
            issues.append("NOT_APPLICABLE_REASON_MISSING")
        result = "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT" if issues else ("BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE" if missing else "NOT_APPLICABLE_JUSTIFIED")
        return {
            "location": location,
            "criterion_id": check.get("criterion_id"),
            "declared_review_status": declared,
            "geometry_result": result,
            "missing_fields": missing,
            "issues": issues,
            "minimum_aabb_separation_mm": None,
            "required_clearance_mm": None,
            "aabb_metrics": None,
            "access_coordinate_transform": empty_frame_info(),
            "obstruction_coordinate_transform": empty_frame_info(),
        }
    access_min, access_max, access_missing, access_issues, access_frame = parse_bounds(check.get("access_region"), "access_region")
    obstacle_min, obstacle_max, obstacle_missing, obstacle_issues, obstacle_frame = parse_bounds(check.get("obstruction_region"), "obstruction_region")
    missing.extend(access_missing + obstacle_missing)
    issues.extend(access_issues + obstacle_issues)
    required = check.get("required_clearance_mm")
    requirement_source = check.get("requirement_source_reference")
    if required is not None:
        if isinstance(required, bool) or not isinstance(required, (int, float)) or not math.isfinite(float(required)) or float(required) < 0:
            issues.append("INVALID_REQUIRED_CLEARANCE_MM")
        if not is_filled(requirement_source):
            missing.append("requirement_source_reference")
    metrics = None
    result = "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    if issues:
        result = "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    elif missing:
        result = "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    elif access_min is not None and access_max is not None and obstacle_min is not None and obstacle_max is not None:
        metrics = aabb_clearance(access_min, access_max, obstacle_min, obstacle_max)
        clearance = metrics["minimum_aabb_separation_mm"]
        if required is None:
            result = "GEOMETRY_ONLY_NO_ACCEPTANCE_THRESHOLD"
        elif metrics["relation"] != "AABB_SEPARATED":
            result = "AABB_OVERLAP_OR_CONTACT_REQUIRES_EXACT_GEOMETRY_REVIEW"
        elif clearance + 1e-9 < float(required):
            result = "AABB_CLEARANCE_BELOW_REQUIREMENT"
        else:
            result = "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE"
    if declared == "PASS" and result != "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE":
        issues.append("DECLARED_PASS_NOT_SUPPORTED_BY_GEOMETRY_AUDIT")
        if result == "GEOMETRY_ONLY_NO_ACCEPTANCE_THRESHOLD":
            result = "INVALID_DECLARED_PASS_WITHOUT_CLEARANCE_REQUIREMENT"
    return {
        "location": location,
        "criterion_id": check.get("criterion_id"),
        "declared_review_status": declared,
        "geometry_result": result,
        "missing_fields": missing,
        "issues": issues,
        "minimum_aabb_separation_mm": metrics["minimum_aabb_separation_mm"] if metrics else None,
        "required_clearance_mm": float(required) if isinstance(required, (int, float)) and not isinstance(required, bool) else None,
        "aabb_metrics": metrics,
        "access_coordinate_transform": access_frame,
        "obstruction_coordinate_transform": obstacle_frame,
    }


def audit(data: dict[str, Any], review: dict[str, Any]) -> dict[str, Any]:
    expected = {
        a["code"]: {"id": a["id"], "criteria": {c["id"] for c in a["checks"]}}
        for a in review.get("architectures", [])
    }
    declared_frame = data.get("coordinate_frame") if isinstance(data.get("coordinate_frame"), dict) else {}
    if declared_frame.get("name") != TARGET_COORDINATE_FRAME:
        schema_issues_frame = ["TARGET_COORDINATE_FRAME_MISMATCH"]
    else:
        schema_issues_frame = []
    architectures = data.get("architectures") if isinstance(data.get("architectures"), list) else []
    seen_codes: list[str] = []
    results: list[dict[str, Any]] = []
    schema_issues: list[str] = list(schema_issues_frame)
    all_checks: list[dict[str, Any]] = []
    for architecture in architectures:
        if not isinstance(architecture, dict):
            schema_issues.append("ARCHITECTURE_NOT_AN_OBJECT")
            continue
        code = architecture.get("code", "UNKNOWN")
        seen_codes.append(code)
        if code not in expected:
            schema_issues.append(f"UNEXPECTED_ARCHITECTURE_{code}")
        elif architecture.get("id") != expected[code]["id"]:
            schema_issues.append(f"ARCHITECTURE_ID_MISMATCH_{code}")
        checks = architecture.get("checks") if isinstance(architecture.get("checks"), list) else []
        check_results = [audit_check(check, code, i) for i, check in enumerate(checks)]
        all_checks.extend(check_results)
        ids = [x.get("criterion_id") for x in checks if isinstance(x, dict)]
        actual = set(ids)
        if code in expected:
            missing = sorted(expected[code]["criteria"] - actual)
            unexpected = sorted(actual - expected[code]["criteria"])
        else:
            missing, unexpected = [], sorted(actual)
        duplicate = sorted({item for item in ids if ids.count(item) > 1})
        if missing:
            schema_issues.append(f"MISSING_CRITERIA_{code}:{','.join(missing)}")
        if unexpected:
            schema_issues.append(f"UNEXPECTED_CRITERIA_{code}:{','.join(unexpected)}")
        if duplicate:
            schema_issues.append(f"DUPLICATE_CRITERIA_{code}:{','.join(duplicate)}")
        results.append({"code": code, "id": architecture.get("id"), "check_count": len(check_results), "missing_criteria": missing, "unexpected_criteria": unexpected, "duplicate_criteria": duplicate, "checks": check_results})
    duplicates = sorted({code for code in seen_codes if seen_codes.count(code) > 1})
    if duplicates:
        schema_issues.append(f"DUPLICATE_ARCHITECTURES:{','.join(duplicates)}")
    missing_architectures = sorted(set(expected) - set(seen_codes))
    if missing_architectures:
        schema_issues.append(f"MISSING_ARCHITECTURES:{','.join(missing_architectures)}")
    unexpected_architectures = sorted(set(seen_codes) - set(expected))
    geometrically_closed = bool(all_checks) and not schema_issues and all(
        x["geometry_result"] in {"AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE", "NOT_APPLICABLE_JUSTIFIED"}
        for x in all_checks
    )
    result_counts: dict[str, int] = {}
    for check in all_checks:
        result_counts[check["geometry_result"]] = result_counts.get(check["geometry_result"], 0) + 1
    status = "GEOMETRY_ACCESS_REVIEW_COMPLETE_NO_ENGINEERING_RELEASE" if geometrically_closed else "BLOCKED_INCOMPLETE_OR_FAILED_ACCESS_GEOMETRY"
    return {
        "schema": "tr24x5_v3_base_foot_access_geometry_audit_v1",
        "target_coordinate_frame": TARGET_COORDINATE_FRAME,
        "source": str(SOURCE.relative_to(ROOT)),
        "intake_status": data.get("status", "UNKNOWN"),
        "architecture_count": len(results),
        "check_count": len(all_checks),
        "geometry_result_counts": result_counts,
        "schema_issues": schema_issues,
        "missing_architectures": missing_architectures,
        "unexpected_architectures": unexpected_architectures,
        "architecture_results": results,
        "geometry_access_review_status": status,
        "all_access_checks_geometrically_closed": geometrically_closed,
        "architecture_selection_authorized": False,
        "connection_dimensioning_authorized": False,
        "structural_fea_authorized": False,
        "fabrication_release": False,
        "loading_release": False,
        "limitations": [
            "This is an axis-aligned bounding-box broad-phase screen, not an exact CAD solid collision or ray/visibility analysis.",
            "Access and obstruction bounds are normalized into V3_PORTAL_GLOBAL; non-global inputs require a traceable, verified rigid 4x4 local-to-portal transform and four or more corresponding registration-point pairs.",
            "Transforms accept rotation plus translation in millimetres only; scale, shear, reflection and projective transforms are rejected. Registration point residuals are checked against a sourced tolerance before all eight AABB corners are transformed.",
            "The audit requires an externally evaluated upper coverage limit for every registration residual; it does not propagate scalar point uncertainties or independently validate the external covariance model, transform uncertainty, coverage calculation or reviewer authority.",
            "Registration acceptance uses the declared upper-coverage-limit-within-tolerance decision rule; coverage probability and decision-rule source must be justified for the intended false-acceptance risk.",
            "The audit reports maximum and RMS registration residuals but cannot independently certify datum identity, calibration or the provenance of physical measurements.",
            "AABB overlap can be a conservative false positive. An AABB clearance pass is only a lower-bound geometry result and still needs an exact CAD/process review.",
            "The audit checks evidence metadata and arithmetic consistency, but does not independently verify source drawings, measurements, tools or process qualifications.",
            "No geometry pass authorizes structural design, welding, lifting, fabrication or loading.",
        ],
    }


def build() -> dict[str, Any]:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    result = audit(data, review)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with OUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        fields = [
            "architecture_code", "architecture_id", "criterion_id", "geometry_result",
            "minimum_aabb_separation_mm", "required_clearance_mm",
            "access_source_coordinate_frame", "access_transform_applied",
            "access_transform_reference", "access_registration_status",
            "access_registration_measurement_quality_status",
            "access_local_measurement_batch_id", "access_local_measurement_batch_status",
            "access_local_measurement_batch_input_reference",
            "access_portal_global_measurement_batch_id",
            "access_portal_global_measurement_batch_status",
            "access_portal_global_measurement_batch_input_reference",
            "access_local_measurement_condition_signature",
            "access_portal_global_measurement_condition_signature",
            "access_local_maximum_estimated_uncertainty_mm",
            "access_local_maximum_estimated_uncertainty_type",
            "access_local_uncertainty_limit_source_reference",
            "access_portal_global_maximum_estimated_uncertainty_mm",
            "access_portal_global_maximum_estimated_uncertainty_type",
            "access_portal_global_uncertainty_limit_source_reference",
            "access_registration_measurement_pair_count", "access_registration_point_count",
            "access_registration_max_residual_mm", "access_registration_rms_residual_mm",
            "access_registration_tolerance_mm", "access_registration_evidence_reference",
            "access_registration_authority", "access_registration_tolerance_source_reference",
            "access_registration_uncertainty_evaluation_status",
            "access_registration_uncertainty_evaluation_method",
            "access_registration_uncertainty_model_reference",
            "access_registration_uncertainty_evaluation_reference",
            "access_registration_uncertainty_review_authority",
            "access_registration_uncertainty_coverage_probability",
            "access_registration_uncertainty_coverage_scope",
            "access_registration_uncertainty_decision_rule",
            "access_registration_uncertainty_decision_rule_source_reference",
            "access_registration_point_residual_upper_coverage_limits_mm",
            "access_registration_point_ids", "access_registration_point_evidence_references",
            "access_registration_point_local_evidence_references",
            "access_registration_point_portal_global_evidence_references",
            "access_registration_point_local_measurement_ids",
            "access_registration_point_portal_global_measurement_ids",
            "access_registration_point_residuals_mm",
            "obstruction_source_coordinate_frame", "obstruction_transform_applied",
            "obstruction_transform_reference", "obstruction_registration_status",
            "obstruction_registration_measurement_quality_status",
            "obstruction_local_measurement_batch_id", "obstruction_local_measurement_batch_status",
            "obstruction_local_measurement_batch_input_reference",
            "obstruction_portal_global_measurement_batch_id",
            "obstruction_portal_global_measurement_batch_status",
            "obstruction_portal_global_measurement_batch_input_reference",
            "obstruction_local_measurement_condition_signature",
            "obstruction_portal_global_measurement_condition_signature",
            "obstruction_local_maximum_estimated_uncertainty_mm",
            "obstruction_local_maximum_estimated_uncertainty_type",
            "obstruction_local_uncertainty_limit_source_reference",
            "obstruction_portal_global_maximum_estimated_uncertainty_mm",
            "obstruction_portal_global_maximum_estimated_uncertainty_type",
            "obstruction_portal_global_uncertainty_limit_source_reference",
            "obstruction_registration_measurement_pair_count", "obstruction_registration_point_count",
            "obstruction_registration_max_residual_mm", "obstruction_registration_rms_residual_mm",
            "obstruction_registration_tolerance_mm", "obstruction_registration_evidence_reference",
            "obstruction_registration_authority", "obstruction_registration_tolerance_source_reference",
            "obstruction_registration_uncertainty_evaluation_status",
            "obstruction_registration_uncertainty_evaluation_method",
            "obstruction_registration_uncertainty_model_reference",
            "obstruction_registration_uncertainty_evaluation_reference",
            "obstruction_registration_uncertainty_review_authority",
            "obstruction_registration_uncertainty_coverage_probability",
            "obstruction_registration_uncertainty_coverage_scope",
            "obstruction_registration_uncertainty_decision_rule",
            "obstruction_registration_uncertainty_decision_rule_source_reference",
            "obstruction_registration_point_residual_upper_coverage_limits_mm",
            "obstruction_registration_point_ids", "obstruction_registration_point_evidence_references",
            "obstruction_registration_point_local_evidence_references",
            "obstruction_registration_point_portal_global_evidence_references",
            "obstruction_registration_point_local_measurement_ids",
            "obstruction_registration_point_portal_global_measurement_ids",
            "obstruction_registration_point_residuals_mm", "missing_fields", "issues",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for architecture in result["architecture_results"]:
            for check in architecture["checks"]:
                writer.writerow({
                    "architecture_code": architecture["code"],
                    "architecture_id": architecture["id"],
                    "criterion_id": check["criterion_id"],
                    "geometry_result": check["geometry_result"],
                    "minimum_aabb_separation_mm": check["minimum_aabb_separation_mm"],
                    "required_clearance_mm": check["required_clearance_mm"],
                    "access_source_coordinate_frame": check["access_coordinate_transform"]["source_coordinate_frame"],
                    "access_transform_applied": check["access_coordinate_transform"]["transform_applied"],
                    "access_transform_reference": check["access_coordinate_transform"]["transform_reference"],
                    "access_registration_status": check["access_coordinate_transform"]["registration_status"],
                    "access_registration_measurement_quality_status": check["access_coordinate_transform"]["registration_measurement_quality_status"],
                    "access_local_measurement_batch_id": check["access_coordinate_transform"]["local_measurement_batch_id"],
                    "access_local_measurement_batch_status": check["access_coordinate_transform"]["local_measurement_batch_status"],
                    "access_local_measurement_batch_input_reference": check["access_coordinate_transform"]["local_measurement_batch_input_reference"],
                    "access_portal_global_measurement_batch_id": check["access_coordinate_transform"]["portal_global_measurement_batch_id"],
                    "access_portal_global_measurement_batch_status": check["access_coordinate_transform"]["portal_global_measurement_batch_status"],
                    "access_portal_global_measurement_batch_input_reference": check["access_coordinate_transform"]["portal_global_measurement_batch_input_reference"],
                    "access_local_measurement_condition_signature": json.dumps(
                        check["access_coordinate_transform"]["local_measurement_condition_signature"],
                        ensure_ascii=False, separators=(",", ":"),
                    ),
                    "access_portal_global_measurement_condition_signature": json.dumps(
                        check["access_coordinate_transform"]["portal_global_measurement_condition_signature"],
                        ensure_ascii=False, separators=(",", ":"),
                    ),
                    "access_local_maximum_estimated_uncertainty_mm": check["access_coordinate_transform"]["local_maximum_estimated_uncertainty_mm"],
                    "access_local_maximum_estimated_uncertainty_type": check["access_coordinate_transform"]["local_maximum_estimated_uncertainty_type"],
                    "access_local_uncertainty_limit_source_reference": check["access_coordinate_transform"]["local_uncertainty_limit_source_reference"],
                    "access_portal_global_maximum_estimated_uncertainty_mm": check["access_coordinate_transform"]["portal_global_maximum_estimated_uncertainty_mm"],
                    "access_portal_global_maximum_estimated_uncertainty_type": check["access_coordinate_transform"]["portal_global_maximum_estimated_uncertainty_type"],
                    "access_portal_global_uncertainty_limit_source_reference": check["access_coordinate_transform"]["portal_global_uncertainty_limit_source_reference"],
                    "access_registration_measurement_pair_count": check["access_coordinate_transform"]["registration_measurement_pair_count"],
                    "access_registration_point_count": check["access_coordinate_transform"]["registration_point_count"],
                    "access_registration_max_residual_mm": check["access_coordinate_transform"]["registration_max_residual_mm"],
                    "access_registration_tolerance_mm": check["access_coordinate_transform"]["registration_tolerance_mm"],
                    "access_registration_evidence_reference": check["access_coordinate_transform"]["registration_evidence_reference"],
                    "access_registration_authority": check["access_coordinate_transform"]["registration_authority"],
                    "access_registration_tolerance_source_reference": check["access_coordinate_transform"]["registration_tolerance_source_reference"],
                    "access_registration_uncertainty_evaluation_status": check["access_coordinate_transform"]["registration_uncertainty_evaluation_status"],
                    "access_registration_uncertainty_evaluation_method": check["access_coordinate_transform"]["registration_uncertainty_evaluation_method"],
                    "access_registration_uncertainty_model_reference": check["access_coordinate_transform"]["registration_uncertainty_model_reference"],
                    "access_registration_uncertainty_evaluation_reference": check["access_coordinate_transform"]["registration_uncertainty_evaluation_reference"],
                    "access_registration_uncertainty_review_authority": check["access_coordinate_transform"]["registration_uncertainty_review_authority"],
                    "access_registration_uncertainty_coverage_probability": check["access_coordinate_transform"]["registration_uncertainty_coverage_probability"],
                    "access_registration_uncertainty_coverage_scope": check["access_coordinate_transform"]["registration_uncertainty_coverage_scope"],
                    "access_registration_uncertainty_decision_rule": check["access_coordinate_transform"]["registration_uncertainty_decision_rule"],
                    "access_registration_uncertainty_decision_rule_source_reference": check["access_coordinate_transform"]["registration_uncertainty_decision_rule_source_reference"],
                    "access_registration_point_residual_upper_coverage_limits_mm": json.dumps(check["access_coordinate_transform"]["registration_point_residual_upper_coverage_limits_mm"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_point_ids": ";".join(check["access_coordinate_transform"]["registration_point_ids"]),
                    "access_registration_point_evidence_references": ";".join(check["access_coordinate_transform"]["registration_point_evidence_references"]),
                    "access_registration_point_local_evidence_references": ";".join(check["access_coordinate_transform"]["registration_point_local_evidence_references"]),
                    "access_registration_point_portal_global_evidence_references": ";".join(check["access_coordinate_transform"]["registration_point_portal_global_evidence_references"]),
                    "access_registration_point_local_measurement_ids": ";".join(
                        str(item) for item in check["access_coordinate_transform"]["registration_point_local_measurement_ids"]
                    ),
                    "access_registration_point_portal_global_measurement_ids": ";".join(
                        str(item) for item in check["access_coordinate_transform"]["registration_point_portal_global_measurement_ids"]
                    ),
                    "access_registration_point_residuals_mm": json.dumps(check["access_coordinate_transform"]["registration_point_residuals_mm"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_rms_residual_mm": check["access_coordinate_transform"]["registration_rms_residual_mm"],
                    "obstruction_source_coordinate_frame": check["obstruction_coordinate_transform"]["source_coordinate_frame"],
                    "obstruction_transform_applied": check["obstruction_coordinate_transform"]["transform_applied"],
                    "obstruction_transform_reference": check["obstruction_coordinate_transform"]["transform_reference"],
                    "obstruction_registration_status": check["obstruction_coordinate_transform"]["registration_status"],
                    "obstruction_registration_measurement_quality_status": check["obstruction_coordinate_transform"]["registration_measurement_quality_status"],
                    "obstruction_local_measurement_batch_id": check["obstruction_coordinate_transform"]["local_measurement_batch_id"],
                    "obstruction_local_measurement_batch_status": check["obstruction_coordinate_transform"]["local_measurement_batch_status"],
                    "obstruction_local_measurement_batch_input_reference": check["obstruction_coordinate_transform"]["local_measurement_batch_input_reference"],
                    "obstruction_portal_global_measurement_batch_id": check["obstruction_coordinate_transform"]["portal_global_measurement_batch_id"],
                    "obstruction_portal_global_measurement_batch_status": check["obstruction_coordinate_transform"]["portal_global_measurement_batch_status"],
                    "obstruction_portal_global_measurement_batch_input_reference": check["obstruction_coordinate_transform"]["portal_global_measurement_batch_input_reference"],
                    "obstruction_local_measurement_condition_signature": json.dumps(
                        check["obstruction_coordinate_transform"]["local_measurement_condition_signature"],
                        ensure_ascii=False, separators=(",", ":"),
                    ),
                    "obstruction_portal_global_measurement_condition_signature": json.dumps(
                        check["obstruction_coordinate_transform"]["portal_global_measurement_condition_signature"],
                        ensure_ascii=False, separators=(",", ":"),
                    ),
                    "obstruction_local_maximum_estimated_uncertainty_mm": check["obstruction_coordinate_transform"]["local_maximum_estimated_uncertainty_mm"],
                    "obstruction_local_maximum_estimated_uncertainty_type": check["obstruction_coordinate_transform"]["local_maximum_estimated_uncertainty_type"],
                    "obstruction_local_uncertainty_limit_source_reference": check["obstruction_coordinate_transform"]["local_uncertainty_limit_source_reference"],
                    "obstruction_portal_global_maximum_estimated_uncertainty_mm": check["obstruction_coordinate_transform"]["portal_global_maximum_estimated_uncertainty_mm"],
                    "obstruction_portal_global_maximum_estimated_uncertainty_type": check["obstruction_coordinate_transform"]["portal_global_maximum_estimated_uncertainty_type"],
                    "obstruction_portal_global_uncertainty_limit_source_reference": check["obstruction_coordinate_transform"]["portal_global_uncertainty_limit_source_reference"],
                    "obstruction_registration_measurement_pair_count": check["obstruction_coordinate_transform"]["registration_measurement_pair_count"],
                    "obstruction_registration_point_count": check["obstruction_coordinate_transform"]["registration_point_count"],
                    "obstruction_registration_max_residual_mm": check["obstruction_coordinate_transform"]["registration_max_residual_mm"],
                    "obstruction_registration_tolerance_mm": check["obstruction_coordinate_transform"]["registration_tolerance_mm"],
                    "obstruction_registration_evidence_reference": check["obstruction_coordinate_transform"]["registration_evidence_reference"],
                    "obstruction_registration_authority": check["obstruction_coordinate_transform"]["registration_authority"],
                    "obstruction_registration_tolerance_source_reference": check["obstruction_coordinate_transform"]["registration_tolerance_source_reference"],
                    "obstruction_registration_uncertainty_evaluation_status": check["obstruction_coordinate_transform"]["registration_uncertainty_evaluation_status"],
                    "obstruction_registration_uncertainty_evaluation_method": check["obstruction_coordinate_transform"]["registration_uncertainty_evaluation_method"],
                    "obstruction_registration_uncertainty_model_reference": check["obstruction_coordinate_transform"]["registration_uncertainty_model_reference"],
                    "obstruction_registration_uncertainty_evaluation_reference": check["obstruction_coordinate_transform"]["registration_uncertainty_evaluation_reference"],
                    "obstruction_registration_uncertainty_review_authority": check["obstruction_coordinate_transform"]["registration_uncertainty_review_authority"],
                    "obstruction_registration_uncertainty_coverage_probability": check["obstruction_coordinate_transform"]["registration_uncertainty_coverage_probability"],
                    "obstruction_registration_uncertainty_coverage_scope": check["obstruction_coordinate_transform"]["registration_uncertainty_coverage_scope"],
                    "obstruction_registration_uncertainty_decision_rule": check["obstruction_coordinate_transform"]["registration_uncertainty_decision_rule"],
                    "obstruction_registration_uncertainty_decision_rule_source_reference": check["obstruction_coordinate_transform"]["registration_uncertainty_decision_rule_source_reference"],
                    "obstruction_registration_point_residual_upper_coverage_limits_mm": json.dumps(check["obstruction_coordinate_transform"]["registration_point_residual_upper_coverage_limits_mm"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_point_ids": ";".join(check["obstruction_coordinate_transform"]["registration_point_ids"]),
                    "obstruction_registration_point_evidence_references": ";".join(check["obstruction_coordinate_transform"]["registration_point_evidence_references"]),
                    "obstruction_registration_point_local_evidence_references": ";".join(check["obstruction_coordinate_transform"]["registration_point_local_evidence_references"]),
                    "obstruction_registration_point_portal_global_evidence_references": ";".join(check["obstruction_coordinate_transform"]["registration_point_portal_global_evidence_references"]),
                    "obstruction_registration_point_local_measurement_ids": ";".join(
                        str(item) for item in check["obstruction_coordinate_transform"]["registration_point_local_measurement_ids"]
                    ),
                    "obstruction_registration_point_portal_global_measurement_ids": ";".join(
                        str(item) for item in check["obstruction_coordinate_transform"]["registration_point_portal_global_measurement_ids"]
                    ),
                    "obstruction_registration_point_residuals_mm": json.dumps(check["obstruction_coordinate_transform"]["registration_point_residuals_mm"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_rms_residual_mm": check["obstruction_coordinate_transform"]["registration_rms_residual_mm"],
                    "missing_fields": ";".join(check["missing_fields"]),
                    "issues": ";".join(check["issues"]),
                })
    print(f"{result['geometry_access_review_status']}: {result['check_count']} checks / {result['geometry_result_counts']}")
    return result


if __name__ == "__main__":
    build()
