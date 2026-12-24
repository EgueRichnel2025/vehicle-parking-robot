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
TRANSFORM_TOLERANCE = 1e-6
REVIEW_STATUSES = {"NOT_ASSESSED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE"}


def empty_frame_info() -> dict[str, Any]:
    return {
        "source_coordinate_frame": None,
        "target_coordinate_frame": TARGET_COORDINATE_FRAME,
        "transform_applied": False,
        "transform_reference": None,
        "transform_authority": None,
        "bounds_min_xyz_mm_in_portal_frame": None,
        "bounds_max_xyz_mm_in_portal_frame": None,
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
    portal_min = [min(point[axis] for point in transformed) for axis in range(3)]
    portal_max = [max(point[axis] for point in transformed) for axis in range(3)]
    return portal_min, portal_max, []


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
    frame_info["transform_reference"] = transform_reference
    frame_info["transform_authority"] = transform_authority

    if isinstance(coordinate_frame, str) and coordinate_frame == TARGET_COORDINATE_FRAME:
        if is_filled(transform) or is_filled(transform_reference) or is_filled(transform_authority):
            issues.append(f"{label.upper()}_UNEXPECTED_TRANSFORM_FOR_PORTAL_GLOBAL_FRAME")
    elif isinstance(coordinate_frame, str) and coordinate_frame.strip():
        if not is_filled(transform):
            missing.append(f"{label}.transform_to_v3_portal_global")
        if not is_filled(transform_reference):
            missing.append(f"{label}.transform_reference")
        if transform_authority in (None, "", "NOT_VERIFIED"):
            missing.append(f"{label}.transform_authority")
        elif transform_authority not in VERIFIED_AUTHORITIES:
            issues.append(f"{label.upper()}_TRANSFORM_AUTHORITY_NOT_VERIFIED")
        if transform is not None and len(parsed[0]) == 3 and len(parsed[1]) == 3 and all(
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
    clearance = math.sqrt(sum(gap * gap for gap in axis_gaps))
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
            "Access and obstruction bounds are normalized into V3_PORTAL_GLOBAL; non-global inputs require a traceable, verified rigid 4x4 local-to-portal transform.",
            "Transforms accept rotation plus translation in millimetres only; scale, shear, reflection and projective transforms are rejected. All eight AABB corners are transformed before recomputing the enclosing portal-frame AABB.",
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
        fields = ["architecture_code", "architecture_id", "criterion_id", "geometry_result", "minimum_aabb_separation_mm", "required_clearance_mm", "access_source_coordinate_frame", "access_transform_applied", "access_transform_reference", "obstruction_source_coordinate_frame", "obstruction_transform_applied", "obstruction_transform_reference", "missing_fields", "issues"]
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
                    "obstruction_source_coordinate_frame": check["obstruction_coordinate_transform"]["source_coordinate_frame"],
                    "obstruction_transform_applied": check["obstruction_coordinate_transform"]["transform_applied"],
                    "obstruction_transform_reference": check["obstruction_coordinate_transform"]["transform_reference"],
                    "missing_fields": ";".join(check["missing_fields"]),
                    "issues": ";".join(check["issues"]),
                })
    print(f"{result['geometry_access_review_status']}: {result['check_count']} checks / {result['geometry_result_counts']}")
    return result


if __name__ == "__main__":
    build()
