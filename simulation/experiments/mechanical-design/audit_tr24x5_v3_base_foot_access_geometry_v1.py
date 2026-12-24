#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed AABB access-envelope clearance screen for TR24x5 V3 base-foot concepts."""
from __future__ import annotations

import csv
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

VERIFIED_AUTHORITIES = {"MEASURED_ON_HARDWARE", "RELEASED_CAD", "AS_BUILT_VERIFIED"}
TARGET_COORDINATE_FRAME = "V3_PORTAL_GLOBAL"
INPUT_SCHEMA = "tr24x5_v3_base_foot_access_geometry_input_template_v1"
INPUT_CASE = "tr24x5_v3_base_foot_access_geometry_v1"
INPUT_UNITS = "mm"
REQUIRED_ACCESS_REGION_TYPES = {
    "assembly_sequence": "SWEPT_ASSEMBLY_ENVELOPE",
    "weld_torch_access": "TORCH_AND_OPERATOR_ACCESS_ENVELOPE",
    "bolt_tool_access": "TOOL_AND_COUNTERHOLD_ENVELOPE",
    "visual_inspection": "INSPECTOR_LINE_OF_SIGHT_ENVELOPE",
    "ndt_access": "NDT_PROBE_AND_OPERATOR_ENVELOPE",
    "maintenance_access": "REMOVAL_AND_SERVICE_SWEPT_ENVELOPE",
    "corrosion_protection": "PREPARATION_AND_COATING_ACCESS_ENVELOPE",
}
TRANSFORM_TOLERANCE = 1e-6
REVIEW_STATUSES = {"NOT_ASSESSED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE"}


def _finite_float(value: Any) -> float | None:
    """Convert a JSON numeric value to a finite float without leaking overflow errors."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        converted = float(value)
    except (OverflowError, ValueError):
        return None
    return converted if math.isfinite(converted) else None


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
        "registration_point_ids": [],
        "registration_point_residuals_mm": [],
        "registration_local_datum_spread_index": None,
        "registration_portal_datum_spread_index": None,
        "registration_local_datum_span_mm": None,
        "registration_portal_datum_span_mm": None,
        "registration_local_minimum_spacing_mm": None,
        "registration_portal_minimum_spacing_mm": None,
    }


def _text_or_none(value: Any) -> str | None:
    """Return normalized non-empty text, never leaking malformed values into JSON output."""
    if not isinstance(value, str) or not value.strip():
        return None
    return value.strip()


def _validate_text_field(
    value: Any,
    missing_field: str,
    invalid_issue: str,
    missing: list[str],
    issues: list[str],
) -> bool:
    """Require a non-empty string for an auditable identifier or evidence reference."""
    if value is None or (isinstance(value, str) and not value.strip()):
        missing.append(missing_field)
        return False
    if not isinstance(value, str):
        issues.append(invalid_issue)
        return False
    return True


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
            converted = _finite_float(value)
            if converted is None:
                return None, None, ["INVALID_LOCAL_TO_PORTAL_TRANSFORM_VALUE"]
            values.append(converted)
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
    if not all(math.isfinite(value) for point in transformed for value in point):
        return None, None, ["TRANSFORMED_AABB_COORDINATE_NONFINITE"]
    portal_min = [min(point[axis] for point in transformed) for axis in range(3)]
    portal_max = [max(point[axis] for point in transformed) for axis in range(3)]
    return portal_min, portal_max, []


def _point3(value: Any) -> list[float] | None:
    if not isinstance(value, list) or len(value) != 3:
        return None
    converted = [_finite_float(item) for item in value]
    if any(item is None for item in converted):
        return None
    return [item for item in converted if item is not None]


def _point_set_diagnostics(points: list[list[float]]) -> dict[str, float | None]:
    """Return spread, physical span and minimum pair spacing for one datum set.

    The dimensionless spread index is the maximum centroid-based double-area divided by the
    point-set diameter squared. It has no engineering acceptance threshold. Span and minimum
    spacing retain physical millimetres so reviewers can interpret the scale of the datum set.
    """
    diagnostics: dict[str, float | None] = {
        "spread_index": None,
        "span_mm": None,
        "minimum_spacing_mm": None,
    }
    if len(points) < 2:
        return diagnostics
    span = 0.0
    minimum_spacing = math.inf
    for first in range(len(points) - 1):
        for second in range(first + 1, len(points)):
            distance = math.dist(points[first], points[second])
            if not math.isfinite(distance):
                return diagnostics
            span = max(span, distance)
            minimum_spacing = min(minimum_spacing, distance)
    diagnostics["span_mm"] = span
    diagnostics["minimum_spacing_mm"] = minimum_spacing
    if len(points) < 3 or span <= 0.0:
        return diagnostics
    try:
        centroid = [
            math.fsum(point[axis] / len(points) for point in points)
            for axis in range(3)
        ]
    except OverflowError:
        return diagnostics
    normalized = [
        [(point[axis] - centroid[axis]) / span for axis in range(3)]
        for point in points
    ]
    if not all(math.isfinite(value) for point in normalized for value in point):
        return diagnostics
    maximum_double_area = 0.0
    for index_a in range(len(normalized) - 1):
        a = normalized[index_a]
        for index_b in range(index_a + 1, len(normalized)):
            b = normalized[index_b]
            cross = [
                a[1] * b[2] - a[2] * b[1],
                a[2] * b[0] - a[0] * b[2],
                a[0] * b[1] - a[1] * b[0],
            ]
            maximum_double_area = max(maximum_double_area, math.hypot(*cross))
    diagnostics["spread_index"] = maximum_double_area
    return diagnostics


def _point_set_spread_index(points: list[list[float]]) -> float | None:
    """Return the dimensionless centroid-based datum spread index."""
    return _point_set_diagnostics(points)["spread_index"]


def _has_non_collinear_triplet(points: list[list[float]]) -> bool:
    spread_index = _point_set_spread_index(points)
    # Use a floating-point resolution guard, not an arbitrary physical datum-spacing limit.
    return spread_index is not None and spread_index > 64.0 * math.ulp(1.0)


def verify_transform_registration(
    transform: Any, point_pairs: Any, tolerance_mm: Any,
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Verify a local-to-portal rigid transform against independent corresponding datum points."""
    metrics = {
        "registration_status": "BLOCKED_MISSING_REGISTRATION_EVIDENCE",
        "registration_point_count": 0,
        "registration_max_residual_mm": None,
        "registration_rms_residual_mm": None,
        "registration_tolerance_mm": None,
        "registration_point_ids": [],
        "registration_point_residuals_mm": [],
        "registration_local_datum_spread_index": None,
        "registration_portal_datum_spread_index": None,
        "registration_local_datum_span_mm": None,
        "registration_portal_datum_span_mm": None,
        "registration_local_minimum_spacing_mm": None,
        "registration_portal_minimum_spacing_mm": None,
    }
    missing: list[str] = []
    issues: list[str] = []
    matrix_min, matrix_max, matrix_issues = transform_aabb_to_portal_frame([0.0, 0.0, 0.0], [0.0, 0.0, 0.0], transform)
    if matrix_issues or matrix_min is None or matrix_max is None:
        issues.extend(matrix_issues or ["INVALID_TRANSFORM_FOR_REGISTRATION"])
        metrics["registration_status"] = "INVALID_REGISTRATION_TRANSFORM"
        return metrics, missing, sorted(set(issues))
    tolerance_value = _finite_float(tolerance_mm)
    if tolerance_value is None or tolerance_value <= 0.0:
        issues.append("INVALID_REGISTRATION_TOLERANCE_MM")
    else:
        metrics["registration_tolerance_mm"] = tolerance_value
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
    for index, pair in enumerate(point_pairs):
        if not isinstance(pair, dict):
            issues.append(f"INVALID_REGISTRATION_POINT_PAIR_{index}")
            continue
        point_id = pair.get("point_id")
        local = _point3(pair.get("local_xyz_mm"))
        portal = _point3(pair.get("portal_global_xyz_mm"))
        if not isinstance(point_id, str) or not point_id.strip() or local is None or portal is None:
            issues.append(f"INVALID_REGISTRATION_POINT_PAIR_{index}")
            continue
        point_ids.append(point_id.strip())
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
    local_diagnostics = _point_set_diagnostics(local_points)
    portal_diagnostics = _point_set_diagnostics(portal_points)
    metrics["registration_local_datum_spread_index"] = local_diagnostics["spread_index"]
    metrics["registration_portal_datum_spread_index"] = portal_diagnostics["spread_index"]
    metrics["registration_local_datum_span_mm"] = local_diagnostics["span_mm"]
    metrics["registration_portal_datum_span_mm"] = portal_diagnostics["span_mm"]
    metrics["registration_local_minimum_spacing_mm"] = local_diagnostics["minimum_spacing_mm"]
    metrics["registration_portal_minimum_spacing_mm"] = portal_diagnostics["minimum_spacing_mm"]
    local_spread = local_diagnostics["spread_index"]
    portal_spread = portal_diagnostics["spread_index"]
    if len(local_points) >= 3:
        if local_spread is None:
            issues.append("LOCAL_REGISTRATION_POINT_SPREAD_NOT_COMPUTABLE")
        elif local_spread <= 64.0 * math.ulp(1.0):
            issues.append("LOCAL_REGISTRATION_POINTS_COLLINEAR")
    if len(portal_points) >= 3:
        if portal_spread is None:
            issues.append("PORTAL_REGISTRATION_POINT_SPREAD_NOT_COMPUTABLE")
        elif portal_spread <= 64.0 * math.ulp(1.0):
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
        if not all(math.isfinite(value) for value in mapped):
            metrics["registration_status"] = "INVALID_REGISTRATION_EVIDENCE"
            issues.append("TRANSFORMED_REGISTRATION_POINT_COORDINATE_NONFINITE")
            return metrics, missing, sorted(set(issues))
        residual = math.dist(mapped, portal)
        if not math.isfinite(residual):
            metrics["registration_status"] = "INVALID_REGISTRATION_EVIDENCE"
            issues.append("REGISTRATION_POINT_RESIDUAL_NONFINITE")
            return metrics, missing, sorted(set(issues))
        residuals.append(residual)
    maximum = max(residuals)
    residual_scale = maximum
    rms = 0.0 if residual_scale == 0.0 else residual_scale * math.sqrt(
        sum((value / residual_scale) ** 2 for value in residuals) / len(residuals)
    )
    metrics["registration_max_residual_mm"] = maximum
    metrics["registration_rms_residual_mm"] = rms
    metrics["registration_point_residuals_mm"] = [
        {"point_id": point_id, "residual_mm": residual}
        for point_id, residual in zip(point_ids, residuals)
    ]
    if tolerance_value is None or maximum > tolerance_value:
        metrics["registration_status"] = "REGISTRATION_RESIDUAL_EXCEEDS_TOLERANCE"
        issues.append("TRANSFORM_REGISTRATION_RESIDUAL_EXCEEDS_TOLERANCE")
    elif len(point_pairs) < 4:
        metrics["registration_status"] = "BLOCKED_INSUFFICIENT_REGISTRATION_REDUNDANCY"
    else:
        metrics["registration_status"] = "REGISTRATION_WITHIN_TOLERANCE"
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
        _validate_text_field(
            region.get(field),
            f"{label}.{field}",
            f"{label.upper()}_{field.upper()}_NOT_A_STRING",
            missing,
            issues,
        )
    authority = region.get("geometry_authority")
    if authority is None or authority == "" or authority == "NOT_VERIFIED":
        missing.append(f"{label}.geometry_authority")
    elif not isinstance(authority, str) or authority not in VERIFIED_AUTHORITIES:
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
            converted = _finite_float(value)
            if converted is None:
                issues.append(f"{label.upper()}_INVALID_{field.upper()}")
                values = []
                break
            values.append(converted)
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
    frame_info["transform_reference"] = _text_or_none(transform_reference)
    frame_info["transform_authority"] = _text_or_none(transform_authority)
    frame_info["registration_evidence_reference"] = _text_or_none(registration_evidence)
    frame_info["registration_authority"] = _text_or_none(registration_authority)
    frame_info["registration_tolerance_source_reference"] = _text_or_none(
        registration_tolerance_source
    )

    if isinstance(coordinate_frame, str) and coordinate_frame == TARGET_COORDINATE_FRAME:
        unexpected = (transform, transform_reference, transform_authority, registration_point_pairs,
                      registration_tolerance, registration_tolerance_source, registration_evidence,
                      registration_authority)
        if any(is_filled(item) for item in unexpected):
            issues.append(f"{label.upper()}_UNEXPECTED_TRANSFORM_OR_REGISTRATION_FOR_PORTAL_GLOBAL_FRAME")
    elif isinstance(coordinate_frame, str) and coordinate_frame.strip():
        if not is_filled(transform):
            missing.append(f"{label}.transform_to_v3_portal_global")
        _validate_text_field(
            transform_reference,
            f"{label}.transform_reference",
            f"{label.upper()}_TRANSFORM_REFERENCE_NOT_A_STRING",
            missing,
            issues,
        )
        if transform_authority is None or transform_authority == "" or transform_authority == "NOT_VERIFIED":
            missing.append(f"{label}.transform_authority")
        elif not isinstance(transform_authority, str) or transform_authority not in VERIFIED_AUTHORITIES:
            issues.append(f"{label.upper()}_TRANSFORM_AUTHORITY_NOT_VERIFIED")
        _validate_text_field(
            registration_evidence,
            f"{label}.registration_evidence_reference",
            f"{label.upper()}_REGISTRATION_EVIDENCE_REFERENCE_NOT_A_STRING",
            missing,
            issues,
        )
        if registration_authority is None or registration_authority == "" or registration_authority == "NOT_VERIFIED":
            missing.append(f"{label}.registration_authority")
        elif not isinstance(registration_authority, str) or registration_authority not in VERIFIED_AUTHORITIES:
            issues.append(f"{label.upper()}_REGISTRATION_AUTHORITY_NOT_VERIFIED")
        _validate_text_field(
            registration_tolerance_source,
            f"{label}.registration_tolerance_source_reference",
            f"{label.upper()}_REGISTRATION_TOLERANCE_SOURCE_REFERENCE_NOT_A_STRING",
            missing,
            issues,
        )
        if is_filled(transform):
            registration_metrics, registration_missing, registration_issues = verify_transform_registration(
                transform, registration_point_pairs, registration_tolerance
            )
        else:
            registration_metrics = {
                "registration_status": "BLOCKED_MISSING_REGISTRATION_EVIDENCE",
                "registration_point_count": 0,
                "registration_max_residual_mm": None,
                "registration_rms_residual_mm": None,
                "registration_tolerance_mm": None,
                "registration_point_ids": [],
                "registration_point_residuals_mm": [],
                "registration_local_datum_spread_index": None,
                "registration_portal_datum_spread_index": None,
                "registration_local_datum_span_mm": None,
                "registration_portal_datum_span_mm": None,
                "registration_local_minimum_spacing_mm": None,
                "registration_portal_minimum_spacing_mm": None,
            }
            registration_missing, registration_issues = [], []
        missing.extend(f"{label}.{item}" for item in registration_missing)
        issues.extend(f"{label.upper()}_{item}" for item in registration_issues)
        for key, value in registration_metrics.items():
            frame_info[key] = value
        transform_evidence_complete = (
            is_filled(transform_reference)
            and isinstance(transform_authority, str)
            and transform_authority in VERIFIED_AUTHORITIES
            and is_filled(registration_evidence)
            and isinstance(registration_authority, str)
            and registration_authority in VERIFIED_AUTHORITIES
            and is_filled(registration_tolerance_source)
        )
        if (transform_evidence_complete
                and registration_metrics["registration_status"] == "REGISTRATION_WITHIN_TOLERANCE"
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
    if not all(math.isfinite(gap) for gap in axis_gaps):
        raise ValueError("NONFINITE_AABB_AXIS_SEPARATION")
    clearance = math.hypot(*axis_gaps)
    if not math.isfinite(clearance):
        raise ValueError("NONFINITE_AABB_CLEARANCE")
    intersection_lengths = [
        min(access_max[i], obstacle_max[i]) - max(access_min[i], obstacle_min[i])
        for i in range(3)
    ]
    if not all(math.isfinite(length) for length in intersection_lengths):
        raise ValueError("NONFINITE_AABB_INTERSECTION_EXTENT")
    if all(length > 0.0 for length in intersection_lengths):
        relation = "AABB_OVERLAP"
    elif clearance <= 1e-9:
        relation = "AABB_TOUCH_OR_ZERO_CLEARANCE"
    else:
        relation = "AABB_SEPARATED"
    overlap_volume = math.prod(max(0.0, length) for length in intersection_lengths)
    if not math.isfinite(overlap_volume):
        overlap_volume = None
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
    if not isinstance(declared, str) or declared not in REVIEW_STATUSES:
        issues.append("UNKNOWN_DECLARED_REVIEW_STATUS")
    _validate_text_field(
        check.get("reviewer"), "reviewer", "REVIEWER_NOT_A_STRING", missing, issues
    )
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
    if evidence is None or evidence == []:
        missing.append("evidence_references")
    elif not isinstance(evidence, list):
        issues.append("EVIDENCE_REFERENCES_NOT_A_LIST")
    elif any(not isinstance(item, str) or not item.strip() for item in evidence):
        issues.append("EMPTY_OR_INVALID_EVIDENCE_REFERENCE")
    if declared == "NOT_APPLICABLE":
        not_applicable_reason = check.get("not_applicable_reason")
        if not isinstance(not_applicable_reason, str):
            issues.append(
                "NOT_APPLICABLE_REASON_MISSING"
                if not_applicable_reason is None
                else "NOT_APPLICABLE_REASON_NOT_A_STRING"
            )
        elif not not_applicable_reason.strip():
            issues.append("NOT_APPLICABLE_REASON_MISSING")
        result = "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT" if issues else ("BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE" if missing else "NOT_APPLICABLE_JUSTIFIED")
        return {
            "location": location,
            "criterion_id": _text_or_none(check.get("criterion_id")),
            "declared_review_status": _text_or_none(declared),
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
    required_value = _finite_float(required) if required is not None else None
    if required is not None:
        if required_value is None or required_value < 0.0:
            issues.append("INVALID_REQUIRED_CLEARANCE_MM")
        _validate_text_field(
            requirement_source,
            "requirement_source_reference",
            "REQUIREMENT_SOURCE_REFERENCE_NOT_A_STRING",
            missing,
            issues,
        )
    metrics = None
    result = "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    if issues:
        result = "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    elif missing:
        result = "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    elif access_min is not None and access_max is not None and obstacle_min is not None and obstacle_max is not None:
        try:
            metrics = aabb_clearance(access_min, access_max, obstacle_min, obstacle_max)
        except ValueError:
            issues.append("AABB_DERIVED_GEOMETRY_NONFINITE")
            result = "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
        else:
            clearance = metrics["minimum_aabb_separation_mm"]
            if required is None:
                result = "GEOMETRY_ONLY_NO_ACCEPTANCE_THRESHOLD"
            elif metrics["relation"] != "AABB_SEPARATED":
                result = "AABB_OVERLAP_OR_CONTACT_REQUIRES_EXACT_GEOMETRY_REVIEW"
            elif required_value is None or clearance + 1e-9 < required_value:
                result = "AABB_CLEARANCE_BELOW_REQUIREMENT"
            else:
                result = "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE"
    if declared == "PASS" and result != "AABB_CLEARANCE_PASS_NOT_ENGINEERING_RELEASE":
        issues.append("DECLARED_PASS_NOT_SUPPORTED_BY_GEOMETRY_AUDIT")
        if result == "GEOMETRY_ONLY_NO_ACCEPTANCE_THRESHOLD":
            result = "INVALID_DECLARED_PASS_WITHOUT_CLEARANCE_REQUIREMENT"
    return {
        "location": location,
        "criterion_id": _text_or_none(check.get("criterion_id")),
        "declared_review_status": _text_or_none(declared),
        "geometry_result": result,
        "missing_fields": missing,
        "issues": issues,
        "minimum_aabb_separation_mm": metrics["minimum_aabb_separation_mm"] if metrics else None,
        "required_clearance_mm": required_value,
        "aabb_metrics": metrics,
        "access_coordinate_transform": access_frame,
        "obstruction_coordinate_transform": obstacle_frame,
    }


def audit(data: dict[str, Any], review: dict[str, Any]) -> dict[str, Any]:
    root_schema_issues: list[str] = []
    if not isinstance(data, dict):
        root_schema_issues.append("INPUT_ROOT_NOT_AN_OBJECT")
        data = {}
    if not isinstance(review, dict):
        root_schema_issues.append("REVIEW_REFERENCE_ROOT_NOT_AN_OBJECT")
        review = {}

    expected: dict[str, dict[str, Any]] = {}
    reference_architectures = review.get("architectures", [])
    if not isinstance(reference_architectures, list) or not reference_architectures:
        root_schema_issues.append("REFERENCE_ARCHITECTURES_NOT_A_NONEMPTY_LIST")
        reference_architectures = []
    for reference_index, reference_architecture in enumerate(reference_architectures):
        if not isinstance(reference_architecture, dict):
            root_schema_issues.append(f"REFERENCE_ARCHITECTURE_NOT_AN_OBJECT_INDEX_{reference_index}")
            continue
        reference_code = reference_architecture.get("code")
        if not isinstance(reference_code, str) or not reference_code.strip():
            root_schema_issues.append(f"INVALID_REFERENCE_ARCHITECTURE_CODE_INDEX_{reference_index}")
            continue
        reference_code = reference_code.strip()
        if reference_code in expected:
            root_schema_issues.append(f"DUPLICATE_REFERENCE_ARCHITECTURE_CODE_{reference_code}")
            continue
        reference_checks = reference_architecture.get("checks")
        if not isinstance(reference_checks, list):
            root_schema_issues.append(f"REFERENCE_CHECKS_NOT_A_LIST_{reference_code}")
            reference_checks = []
        reference_criteria: set[str] = set()
        for criterion_index, reference_check in enumerate(reference_checks):
            if not isinstance(reference_check, dict):
                root_schema_issues.append(
                    f"REFERENCE_CHECK_NOT_AN_OBJECT_{reference_code}_INDEX_{criterion_index}"
                )
                continue
            criterion_id = reference_check.get("id")
            if not isinstance(criterion_id, str) or not criterion_id.strip():
                root_schema_issues.append(
                    f"INVALID_REFERENCE_CRITERION_ID_{reference_code}_INDEX_{criterion_index}"
                )
                continue
            normalized_criterion_id = criterion_id.strip()
            if normalized_criterion_id in reference_criteria:
                root_schema_issues.append(
                    f"DUPLICATE_REFERENCE_CRITERION_ID_{reference_code}_{normalized_criterion_id}"
                )
            reference_criteria.add(normalized_criterion_id)
        expected[reference_code] = {
            "id": reference_architecture.get("id"),
            "criteria": reference_criteria,
        }
    schema_issues_frame: list[str] = []
    if data.get("schema") != INPUT_SCHEMA:
        schema_issues_frame.append("INPUT_SCHEMA_MISMATCH")
    if data.get("case") != INPUT_CASE:
        schema_issues_frame.append("INPUT_CASE_MISMATCH")
    if data.get("units") != INPUT_UNITS:
        schema_issues_frame.append("INPUT_UNITS_NOT_MM")
    declared_frame = data.get("coordinate_frame") if isinstance(data.get("coordinate_frame"), dict) else {}
    if declared_frame.get("name") != TARGET_COORDINATE_FRAME:
        schema_issues_frame.append("TARGET_COORDINATE_FRAME_MISMATCH")

    input_criteria = data.get("criteria")
    if not isinstance(input_criteria, list):
        schema_issues_frame.append("INPUT_CRITERIA_NOT_A_LIST")
        input_criteria = []
    input_criterion_ids: list[str] = []
    for criterion_index, criterion in enumerate(input_criteria):
        if not isinstance(criterion, dict):
            schema_issues_frame.append(f"INPUT_CRITERION_NOT_AN_OBJECT_INDEX_{criterion_index}")
            continue
        criterion_id = criterion.get("id")
        if not isinstance(criterion_id, str) or not criterion_id.strip():
            schema_issues_frame.append(f"INVALID_INPUT_CRITERION_ID_INDEX_{criterion_index}")
            continue
        criterion_id = criterion_id.strip()
        input_criterion_ids.append(criterion_id)
        expected_region_type = REQUIRED_ACCESS_REGION_TYPES.get(criterion_id)
        if expected_region_type is None:
            schema_issues_frame.append(f"UNEXPECTED_INPUT_CRITERION_{criterion_id}")
        elif criterion.get("required_access_region_type") != expected_region_type:
            schema_issues_frame.append(f"INPUT_CRITERION_REGION_TYPE_MISMATCH_{criterion_id}")
    input_criterion_counts: dict[str, int] = {}
    for criterion_id in input_criterion_ids:
        input_criterion_counts[criterion_id] = input_criterion_counts.get(criterion_id, 0) + 1
    duplicate_input_criteria = sorted(
        criterion_id for criterion_id, count in input_criterion_counts.items() if count > 1
    )
    if duplicate_input_criteria:
        schema_issues_frame.append(f"DUPLICATE_INPUT_CRITERIA:{','.join(duplicate_input_criteria)}")
    missing_input_criteria = sorted(set(REQUIRED_ACCESS_REGION_TYPES) - set(input_criterion_ids))
    unexpected_input_criteria = sorted(set(input_criterion_ids) - set(REQUIRED_ACCESS_REGION_TYPES))
    if missing_input_criteria:
        schema_issues_frame.append(f"MISSING_INPUT_CRITERIA:{','.join(missing_input_criteria)}")
    if unexpected_input_criteria:
        schema_issues_frame.append(f"UNEXPECTED_INPUT_CRITERIA:{','.join(unexpected_input_criteria)}")

    raw_architectures = data.get("architectures")
    if not isinstance(raw_architectures, list):
        root_schema_issues.append("INPUT_ARCHITECTURES_NOT_A_LIST")
        architectures = []
    else:
        architectures = raw_architectures
    seen_codes: list[str] = []
    results: list[dict[str, Any]] = []
    schema_issues: list[str] = [*root_schema_issues, *schema_issues_frame]
    all_checks: list[dict[str, Any]] = []
    for architecture_index, architecture in enumerate(architectures):
        if not isinstance(architecture, dict):
            schema_issues.append(f"ARCHITECTURE_NOT_AN_OBJECT_INDEX_{architecture_index}")
            continue
        raw_code = architecture.get("code")
        if not isinstance(raw_code, str) or not raw_code.strip():
            schema_issues.append(f"INVALID_ARCHITECTURE_CODE_INDEX_{architecture_index}")
            code = f"INVALID_INDEX_{architecture_index}"
        else:
            code = raw_code.strip()
        seen_codes.append(code)
        if code not in expected:
            schema_issues.append(f"UNEXPECTED_ARCHITECTURE_{code}")
        elif architecture.get("id") != expected[code]["id"]:
            schema_issues.append(f"ARCHITECTURE_ID_MISMATCH_{code}")
        raw_checks = architecture.get("checks")
        if not isinstance(raw_checks, list):
            schema_issues.append(f"CHECKS_NOT_A_LIST_{code}")
            checks = []
        else:
            checks = raw_checks
        check_results = [audit_check(check, code, i) for i, check in enumerate(checks)]
        for check_index, (check, check_result) in enumerate(zip(checks, check_results)):
            if not isinstance(check, dict):
                continue
            raw_criterion_id = check.get("criterion_id")
            criterion_id = raw_criterion_id.strip() if isinstance(raw_criterion_id, str) else None
            expected_region_type = REQUIRED_ACCESS_REGION_TYPES.get(criterion_id)
            declared_region_type = check.get("access_region_type")
            check_result["declared_access_region_type"] = _text_or_none(declared_region_type)
            check_result["expected_access_region_type"] = expected_region_type
            if expected_region_type is not None and declared_region_type != expected_region_type:
                issue = "ACCESS_REGION_TYPE_DOES_NOT_MATCH_CRITERION"
                check_result["issues"].append(issue)
                check_result["geometry_result"] = "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
                schema_issues.append(
                    f"ACCESS_REGION_TYPE_MISMATCH_{code}_INDEX_{check_index}_{criterion_id}"
                )
        all_checks.extend(check_results)

        criterion_ids: list[str] = []
        for check_index, check in enumerate(checks):
            if not isinstance(check, dict):
                continue
            criterion_id = check.get("criterion_id")
            if not isinstance(criterion_id, str) or not criterion_id.strip():
                schema_issues.append(f"INVALID_CRITERION_ID_{code}_INDEX_{check_index}")
                continue
            criterion_ids.append(criterion_id.strip())
        actual = set(criterion_ids)
        if code in expected:
            missing = sorted(expected[code]["criteria"] - actual)
            unexpected = sorted(actual - expected[code]["criteria"])
        else:
            missing, unexpected = [], sorted(actual)
        criterion_counts: dict[str, int] = {}
        for criterion_id in criterion_ids:
            criterion_counts[criterion_id] = criterion_counts.get(criterion_id, 0) + 1
        duplicate = sorted(item for item, count in criterion_counts.items() if count > 1)
        if missing:
            schema_issues.append(f"MISSING_CRITERIA_{code}:{','.join(missing)}")
        if unexpected:
            schema_issues.append(f"UNEXPECTED_CRITERIA_{code}:{','.join(unexpected)}")
        if duplicate:
            schema_issues.append(f"DUPLICATE_CRITERIA_{code}:{','.join(duplicate)}")
        results.append({"code": code, "id": _text_or_none(architecture.get("id")), "check_count": len(check_results), "missing_criteria": missing, "unexpected_criteria": unexpected, "duplicate_criteria": duplicate, "checks": check_results})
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
    declared_review_status_counts: dict[str, int] = {}
    for check in all_checks:
        result_counts[check["geometry_result"]] = result_counts.get(check["geometry_result"], 0) + 1
        declared_status = check["declared_review_status"] or "MISSING_OR_INVALID"
        declared_review_status_counts[declared_status] = (
            declared_review_status_counts.get(declared_status, 0) + 1
        )
    status = "GEOMETRY_ACCESS_REVIEW_COMPLETE_NO_ENGINEERING_RELEASE" if geometrically_closed else "BLOCKED_INCOMPLETE_OR_FAILED_ACCESS_GEOMETRY"
    return {
        "schema": "tr24x5_v3_base_foot_access_geometry_audit_v1",
        "input_schema": _text_or_none(data.get("schema")),
        "input_case": _text_or_none(data.get("case")),
        "input_units": _text_or_none(data.get("units")),
        "target_coordinate_frame": TARGET_COORDINATE_FRAME,
        "source": str(SOURCE.relative_to(ROOT)),
        "intake_status": _text_or_none(data.get("status")) or "UNKNOWN",
        "architecture_count": len(results),
        "check_count": len(all_checks),
        "geometry_result_counts": result_counts,
        "declared_review_status_counts": declared_review_status_counts,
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
            "The audit reports maximum and RMS registration residuals plus dimensionless local/portal datum-spread diagnostics; spread indices have no acceptance threshold and cannot certify datum identity, calibration or measurement provenance.",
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
    OUT_JSON.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with OUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        fields = [
            "architecture_code",
            "architecture_id",
            "criterion_id",
            "geometry_result",
            "minimum_aabb_separation_mm",
            "required_clearance_mm",
            "access_source_coordinate_frame",
            "access_transform_applied",
            "access_transform_reference",
            "access_registration_status",
            "access_registration_point_count",
            "access_registration_max_residual_mm",
            "access_registration_tolerance_mm",
            "access_registration_evidence_reference",
            "access_registration_authority",
            "access_registration_tolerance_source_reference",
            "access_registration_point_ids",
            "access_registration_point_residuals_mm",
            "access_registration_local_datum_spread_index",
            "access_registration_portal_datum_spread_index",
            "access_registration_local_datum_span_mm",
            "access_registration_portal_datum_span_mm",
            "access_registration_local_minimum_spacing_mm",
            "access_registration_portal_minimum_spacing_mm",
            "access_registration_rms_residual_mm",
            "obstruction_source_coordinate_frame",
            "obstruction_transform_applied",
            "obstruction_transform_reference",
            "obstruction_registration_status",
            "obstruction_registration_point_count",
            "obstruction_registration_max_residual_mm",
            "obstruction_registration_tolerance_mm",
            "obstruction_registration_evidence_reference",
            "obstruction_registration_authority",
            "obstruction_registration_tolerance_source_reference",
            "obstruction_registration_point_ids",
            "obstruction_registration_point_residuals_mm",
            "obstruction_registration_local_datum_spread_index",
            "obstruction_registration_portal_datum_spread_index",
            "obstruction_registration_local_datum_span_mm",
            "obstruction_registration_portal_datum_span_mm",
            "obstruction_registration_local_minimum_spacing_mm",
            "obstruction_registration_portal_minimum_spacing_mm",
            "obstruction_registration_rms_residual_mm",
            "missing_fields",
            "issues",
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
                    "access_registration_point_count": check["access_coordinate_transform"]["registration_point_count"],
                    "access_registration_max_residual_mm": check["access_coordinate_transform"]["registration_max_residual_mm"],
                    "access_registration_tolerance_mm": check["access_coordinate_transform"]["registration_tolerance_mm"],
                    "access_registration_evidence_reference": check["access_coordinate_transform"]["registration_evidence_reference"],
                    "access_registration_authority": check["access_coordinate_transform"]["registration_authority"],
                    "access_registration_tolerance_source_reference": check["access_coordinate_transform"]["registration_tolerance_source_reference"],
                    "access_registration_point_ids": ";".join(check["access_coordinate_transform"]["registration_point_ids"]),
                    "access_registration_point_residuals_mm": ";".join(str(item["residual_mm"]) for item in check["access_coordinate_transform"]["registration_point_residuals_mm"]),
                    "access_registration_rms_residual_mm": check["access_coordinate_transform"]["registration_rms_residual_mm"],
                    "access_registration_local_datum_spread_index": (
                        check["access_coordinate_transform"]["registration_local_datum_spread_index"]
                    ),
                    "access_registration_portal_datum_spread_index": (
                        check["access_coordinate_transform"]["registration_portal_datum_spread_index"]
                    ),
                    "access_registration_local_datum_span_mm": (
                        check["access_coordinate_transform"]["registration_local_datum_span_mm"]
                    ),
                    "access_registration_portal_datum_span_mm": (
                        check["access_coordinate_transform"]["registration_portal_datum_span_mm"]
                    ),
                    "access_registration_local_minimum_spacing_mm": (
                        check["access_coordinate_transform"]["registration_local_minimum_spacing_mm"]
                    ),
                    "access_registration_portal_minimum_spacing_mm": (
                        check["access_coordinate_transform"]["registration_portal_minimum_spacing_mm"]
                    ),
                    "obstruction_source_coordinate_frame": check["obstruction_coordinate_transform"]["source_coordinate_frame"],
                    "obstruction_transform_applied": check["obstruction_coordinate_transform"]["transform_applied"],
                    "obstruction_transform_reference": check["obstruction_coordinate_transform"]["transform_reference"],
                    "obstruction_registration_status": check["obstruction_coordinate_transform"]["registration_status"],
                    "obstruction_registration_point_count": check["obstruction_coordinate_transform"]["registration_point_count"],
                    "obstruction_registration_max_residual_mm": check["obstruction_coordinate_transform"]["registration_max_residual_mm"],
                    "obstruction_registration_tolerance_mm": check["obstruction_coordinate_transform"]["registration_tolerance_mm"],
                    "obstruction_registration_evidence_reference": check["obstruction_coordinate_transform"]["registration_evidence_reference"],
                    "obstruction_registration_authority": check["obstruction_coordinate_transform"]["registration_authority"],
                    "obstruction_registration_tolerance_source_reference": check["obstruction_coordinate_transform"]["registration_tolerance_source_reference"],
                    "obstruction_registration_point_ids": ";".join(check["obstruction_coordinate_transform"]["registration_point_ids"]),
                    "obstruction_registration_point_residuals_mm": ";".join(str(item["residual_mm"]) for item in check["obstruction_coordinate_transform"]["registration_point_residuals_mm"]),
                    "obstruction_registration_rms_residual_mm": check["obstruction_coordinate_transform"]["registration_rms_residual_mm"],
                    "obstruction_registration_local_datum_spread_index": (
                        check["obstruction_coordinate_transform"]["registration_local_datum_spread_index"]
                    ),
                    "obstruction_registration_portal_datum_spread_index": (
                        check["obstruction_coordinate_transform"]["registration_portal_datum_spread_index"]
                    ),
                    "obstruction_registration_local_datum_span_mm": (
                        check["obstruction_coordinate_transform"]["registration_local_datum_span_mm"]
                    ),
                    "obstruction_registration_portal_datum_span_mm": (
                        check["obstruction_coordinate_transform"]["registration_portal_datum_span_mm"]
                    ),
                    "obstruction_registration_local_minimum_spacing_mm": (
                        check["obstruction_coordinate_transform"]["registration_local_minimum_spacing_mm"]
                    ),
                    "obstruction_registration_portal_minimum_spacing_mm": (
                        check["obstruction_coordinate_transform"]["registration_portal_minimum_spacing_mm"]
                    ),
                    "missing_fields": ";".join(check["missing_fields"]),
                    "issues": ";".join(check["issues"]),
                })
    print(f"{result['geometry_access_review_status']}: {result['check_count']} checks / {result['geometry_result_counts']}")
    return result


if __name__ == "__main__":
    build()
