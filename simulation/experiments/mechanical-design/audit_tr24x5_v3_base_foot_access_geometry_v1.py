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
REGISTRATION_UNCERTAINTY_MODEL_SCRIPT = Path(__file__).with_name(
    "tr24x5_v3_registration_uncertainty_model_v1.py"
)

VERIFIED_AUTHORITIES = {"MEASURED_ON_HARDWARE", "RELEASED_CAD", "AS_BUILT_VERIFIED"}
TARGET_COORDINATE_FRAME = "V3_PORTAL_GLOBAL"
TRANSFORM_TOLERANCE = 1e-6
REVIEW_STATUSES = {"NOT_ASSESSED", "PASS", "FAIL", "BLOCKED", "NOT_APPLICABLE"}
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
_MEASUREMENT_QUALITY_AUDITOR = None
_REGISTRATION_UNCERTAINTY_MODEL_BUILDER = None
_PAIRED_CROSS_FRAME_REPEATABILITY_ESTIMATOR = None


def _empty_paired_cross_frame_repeatability_metrics() -> dict[str, Any]:
    return {
        "registration_paired_cross_frame_repeatability_status": "NOT_PROVIDED_NO_PAIRED_CROSS_FRAME_CAMPAIGN",
        "registration_paired_cross_frame_repeatability_campaign_id": None,
        "registration_paired_cross_frame_repeatability_pairing_method": None,
        "registration_paired_cross_frame_repeatability_approved_protocol_reference": None,
        "registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference": None,
        "registration_paired_cross_frame_repeatability_pairing_evidence_reference": None,
        "registration_paired_cross_frame_repeatability_independence_evidence_reference": None,
        "registration_paired_cross_frame_repeatability_protocol_approved_by": None,
        "registration_paired_cross_frame_repeatability_protocol_approved_at": None,
        "registration_paired_cross_frame_repeatability_first_acquisition_started_at": None,
        "registration_paired_cross_frame_repeatability_pair_count": 0,
        "registration_paired_cross_frame_repeatability_covariance_rank": None,
        "registration_paired_cross_frame_repeatability_covariance_rank_upper_bound": None,
        "registration_paired_cross_frame_repeatability_covariance_rank_deficiency": None,
        "registration_paired_cross_frame_repeatability_covariance_rank_review_status": None,
        "registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank": None,
        "registration_paired_cross_frame_repeatability_covariance_condition_number": None,
        "registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2": None,
        "registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2": None,
        "registration_paired_cross_frame_repeatability_shared_component_ids": [],
        "registration_paired_cross_frame_repeatability_cross_covariance_mm2": None,
        "registration_paired_cross_frame_repeatability_stationarity_diagnostic_status": None,
        "registration_paired_cross_frame_repeatability_trend_diagnostics": [],
        "registration_paired_cross_frame_repeatability_loo_sensitivity_status": None,
        "registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change": None,
        "registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id": None,
        "registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change": None,
        "registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id": None,
        "registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count": None,
        "registration_paired_cross_frame_repeatability_sample_count_sensitivity_status": None,
        "registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank": None,
        "registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change": None,
        "registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change": None,
        "registration_paired_cross_frame_repeatability_bootstrap_status": None,
        "registration_paired_cross_frame_repeatability_bootstrap_replicate_count": None,
        "registration_paired_cross_frame_repeatability_bootstrap_confidence_level": None,
        "registration_paired_cross_frame_repeatability_bootstrap_diagnostics": None,
        "registration_paired_cross_frame_repeatability_acquisition_context_status": None,
        "registration_paired_cross_frame_repeatability_acquisition_context_diagnostics": None,
        "registration_paired_cross_frame_repeatability_combined_context_covariance_status": None,
        "registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change": None,
        "registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change": None,
        "registration_paired_cross_frame_repeatability_residual_diagnostics_status": None,
        "registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status": None,
        "registration_paired_cross_frame_repeatability_residual_nonlinearity_status": None,
        "registration_paired_cross_frame_repeatability_residual_interaction_status": None,
        "registration_paired_cross_frame_repeatability_blocked_holdout_status": None,
        "registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count": None,
        "registration_paired_cross_frame_repeatability_blocked_holdout_pair_count": None,
        "registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm": None,
        "registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline": None,
        "registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_status": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_fold_count": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_regime_status": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_huber_status": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_ransac_status": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count": None,
        "registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm": None,
        "registration_paired_cross_frame_repeatability_pair_influence_status": None,
        "registration_paired_cross_frame_repeatability_pair_influence_available_omission_count": None,
        "registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage": None,
        "registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id": None,
        "registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id": None,
        "registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id": None,
        "registration_paired_cross_frame_repeatability_robust_regression_status": None,
        "registration_paired_cross_frame_repeatability_huber_status": None,
        "registration_paired_cross_frame_repeatability_huber_downweighted_pair_count": None,
        "registration_paired_cross_frame_repeatability_huber_minimum_pair_weight": None,
        "registration_paired_cross_frame_repeatability_huber_relative_coefficient_change": None,
        "registration_paired_cross_frame_repeatability_ransac_status": None,
        "registration_paired_cross_frame_repeatability_ransac_consensus_pair_count": None,
        "registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids": None,
        "registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change": None,
        "registration_paired_cross_frame_repeatability_change_point_status": None,
        "registration_paired_cross_frame_repeatability_change_point_diagnostics": None,
        "registration_paired_cross_frame_repeatability_sequential_dependence_status": None,
        "registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics": None,
        "registration_paired_cross_frame_repeatability_candidate": None,
        "registration_paired_cross_frame_repeatability_missing": [],
        "registration_paired_cross_frame_repeatability_issues": [],
    }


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
        "registration_local_datum_spread_index": None,
        "registration_portal_datum_spread_index": None,
        "registration_local_datum_span_mm": None,
        "registration_portal_datum_span_mm": None,
        "registration_local_minimum_spacing_mm": None,
        "registration_portal_minimum_spacing_mm": None,
        "registration_tolerance_mm": None,
        "registration_evidence_reference": None,
        "registration_authority": None,
        "registration_tolerance_source_reference": None,
        "registration_uncertainty_evaluation_status": "NOT_REQUIRED_GLOBAL_FRAME",
        "registration_uncertainty_evaluation_method": None,
        "registration_uncertainty_distribution": None,
        "registration_uncertainty_model_reference": None,
        "registration_uncertainty_source_model_schema": None,
        "registration_uncertainty_source_model_sha256": None,
        "registration_uncertainty_review_authority": None,
        "registration_uncertainty_source_model_status": "NOT_REQUIRED_GLOBAL_FRAME",
        "registration_uncertainty_between_block_relationship": None,
        "registration_uncertainty_between_block_independence_evidence_reference": None,
        "registration_uncertainty_source_block_count": 0,
        "registration_uncertainty_source_parameter_count": 0,
        "registration_uncertainty_effect_count": 0,
        "registration_uncertainty_zero_uncertainty_target_count": 0,
        "registration_uncertainty_source_ids": [],
        "registration_uncertainty_source_blocks_summary": [],
        "registration_systematic_source_register_status": "NOT_REQUIRED_GLOBAL_FRAME",
        "registration_systematic_source_register_sha256": None,
        "registration_systematic_source_register_category_statuses": {},
        "registration_systematic_source_register_effect_count": 0,
        "registration_systematic_source_register_correction_event_count": 0,
        "registration_systematic_source_register_physical_source_count": 0,
        "registration_systematic_source_register_correction_parameter_mapping_count": 0,
        "registration_systematic_correction_mean_link_status": "NOT_REQUIRED_GLOBAL_FRAME",
        "registration_systematic_correction_mean_link_count": 0,
        "registration_systematic_correction_mean_event_count": 0,
        "registration_systematic_correction_mean_applied_record_count": 0,
        "registration_systematic_correction_mean_record_reuse_count": 0,
        "registration_systematic_unlinked_nonzero_mean_count": 0,
        "registration_systematic_correction_mean_links": [],
        "registration_systematic_source_register_registered_block_ids": [],
        "registration_systematic_source_register_excluded_block_ids": [],
        "registration_uncertainty_evidence_batch_status": "NOT_REQUIRED_GLOBAL_FRAME",
        "registration_uncertainty_evidence_batch_sha256": None,
        "registration_uncertainty_evidence_source_model_sha256": None,
        "registration_uncertainty_evidence_record_count": 0,
        "registration_uncertainty_evidence_normalized_record_count": 0,
        "registration_uncertainty_evidence_expanded_conversion_count": 0,
        "registration_uncertainty_evidence_bound_conversion_count": 0,
        "registration_uncertainty_normalized_evidence_records": [],
        "registration_uncertainty_mean_evidence_record_count": 0,
        "registration_uncertainty_mean_evidence_normalized_record_count": 0,
        "registration_uncertainty_zero_mean_evidence_count": 0,
        "registration_uncertainty_nonzero_mean_evidence_count": 0,
        "registration_uncertainty_normalized_mean_evidence_records": [],
        "registration_uncertainty_evidence_covariance_record_count": 0,
        "registration_uncertainty_evidence_normalized_covariance_record_count": 0,
        "registration_uncertainty_evidence_zero_covariance_count": 0,
        "registration_uncertainty_evidence_nonzero_covariance_count": 0,
        "registration_uncertainty_normalized_covariance_records": [],
        "registration_uncertainty_sensitivity_evidence_record_count": 0,
        "registration_uncertainty_normalized_sensitivity_evidence_record_count": 0,
        "registration_uncertainty_zero_sensitivity_evidence_count": 0,
        "registration_uncertainty_nonzero_sensitivity_evidence_count": 0,
        "registration_uncertainty_normalized_sensitivity_evidence_records": [],
        "registration_uncertainty_coverage_probability": None,
        "registration_uncertainty_coverage_scope": None,
        "registration_uncertainty_decision_rule": None,
        "registration_uncertainty_decision_rule_source_reference": None,
        "registration_uncertainty_sample_count": None,
        "registration_uncertainty_random_seed": None,
        "registration_uncertainty_quantile_confidence_level": None,
        "registration_uncertainty_quantile_order_statistic": None,
        "registration_uncertainty_covariance_dimension": None,
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm": None,
        "registration_uncertainty_sample_maximum_min_mm": None,
        "registration_uncertainty_sample_maximum_median_mm": None,
        "registration_uncertainty_sample_maximum_max_mm": None,
        "registration_point_ids": [],
        "registration_point_evidence_references": [],
        "registration_point_local_evidence_references": [],
        "registration_point_portal_global_evidence_references": [],
        "registration_point_local_measurement_ids": [],
        "registration_point_portal_global_measurement_ids": [],
        "registration_point_local_measurement_id_sets": [],
        "registration_point_portal_global_measurement_id_sets": [],
        "registration_point_repeatability_covariance_candidates": [],
        "registration_repeatability_covariance_candidate_count": 0,
        "registration_repeatability_covariance_source_model_status": "NOT_AVAILABLE_SINGLE_OBSERVATIONS_OR_NO_REPEATABILITY_DATA",
        "registration_repeatability_component_accounting_status": "NOT_PROVIDED_NO_JOINT_REPEATABILITY_CAMPAIGN",
        "registration_repeatability_component_campaign_id": None,
        "registration_repeatability_component_candidate_use": None,
        "registration_repeatability_component_count": 0,
        "registration_repeatability_component_ids": [],
        "registration_repeatability_component_scope_evidence_reference": None,
        "registration_repeatability_component_source_model_count": 0,
        "registration_repeatability_component_overlap_count": 0,
        "registration_repeatability_component_overlap_ids": [],
        "registration_repeatability_component_duplicate_source_count": 0,
        "registration_repeatability_component_duplicate_source_ids": [],
        "registration_repeatability_component_promoted_source_block_id": None,
        "registration_cross_frame_repeatability_status": "NOT_APPLICABLE_NO_REPEATABILITY_IN_BOTH_FRAMES",
        "registration_cross_frame_repeatability_assessment_count": 0,
        "registration_cross_frame_repeatability_source_model_sha256": None,
        "registration_cross_frame_repeatability_relationship_counts": {},
        "registration_cross_frame_repeatability_shared_context_count": 0,
        "registration_cross_frame_repeatability_shared_contexts": [],
        "registration_cross_frame_repeatability_same_component_count": 0,
        "registration_cross_frame_repeatability_correlated_component_pair_count": 0,
        "registration_cross_frame_repeatability_independent_component_pair_count": 0,
        "registration_cross_frame_repeatability_unresolved_component_pair_count": 0,
        "registration_cross_frame_repeatability_assessment_summaries": [],
        **_empty_paired_cross_frame_repeatability_metrics(),
        "registration_measurement_quality_status": "NOT_EVALUATED",
        "local_measurement_batch_id": None,
        "portal_global_measurement_batch_id": None,
        "local_measurement_batch_status": None,
        "portal_global_measurement_batch_status": None,
        "local_measurement_batch_input_reference": None,
        "portal_global_measurement_batch_input_reference": None,
        "local_measurement_condition_signature": None,
        "portal_global_measurement_condition_signature": None,
        "local_coordinate_estimator": None,
        "local_coordinate_estimator_evidence_reference": None,
        "portal_global_coordinate_estimator": None,
        "portal_global_coordinate_estimator_evidence_reference": None,
        "local_maximum_estimated_uncertainty_mm": None,
        "local_maximum_estimated_uncertainty_type": None,
        "local_uncertainty_limit_source_reference": None,
        "portal_global_maximum_estimated_uncertainty_mm": None,
        "portal_global_maximum_estimated_uncertainty_type": None,
        "portal_global_uncertainty_limit_source_reference": None,
        "registration_measurement_pair_count": 0,
        "registration_point_residuals_mm": [],
    }


def _finite_float(value: Any) -> float | None:
    """Convert a JSON numeric value to a finite float without leaking overflow errors."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        converted = float(value)
    except (OverflowError, ValueError):
        return None
    return converted if math.isfinite(converted) else None


def _text_or_none(value: Any) -> str | None:
    """Return normalized non-empty text, never leaking malformed metadata into JSON/CSV."""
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
    if any(not math.isfinite(value) for point in transformed for value in point):
        return None, None, ["LOCAL_TO_PORTAL_TRANSFORM_NONFINITE_RESULT"]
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
    """Return scale-free spread and physical datum span/minimum spacing.

    The spread index is a geometric diagnostic only, not an acceptance threshold. Physical
    span and minimum spacing remain in millimetres so the datum distribution is interpretable.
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
    return _point_set_diagnostics(points)["spread_index"]


def _registration_residual_metrics(
    transform: list[list[float]],
    local_points: list[list[float]],
    portal_points: list[list[float]],
) -> tuple[list[float], float | None, float | None, str | None]:
    """Compute nominal point residuals with explicit finite-coordinate and norm guards."""
    if len(local_points) != len(portal_points) or not local_points:
        return [], None, None, "REGISTRATION_POINT_SET_LENGTH_MISMATCH"
    residuals: list[float] = []
    for local, portal in zip(local_points, portal_points):
        mapped = [
            sum(transform[row][column] * local[column] for column in range(3))
            + transform[row][3]
            for row in range(3)
        ]
        if not all(math.isfinite(value) for value in mapped):
            return [], None, None, "TRANSFORMED_REGISTRATION_POINT_COORDINATE_NONFINITE"
        residual = math.hypot(*(mapped[axis] - portal[axis] for axis in range(3)))
        if not math.isfinite(residual):
            return [], None, None, "REGISTRATION_POINT_RESIDUAL_NONFINITE"
        residuals.append(residual)
    maximum = max(residuals)
    rms = math.hypot(*residuals) / math.sqrt(len(residuals))
    if not math.isfinite(maximum) or not math.isfinite(rms):
        return [], None, None, "REGISTRATION_POINT_RESIDUAL_NONFINITE"
    return residuals, maximum, rms, None


def _has_non_collinear_triplet(points: list[list[float]]) -> bool:
    spread_index = _point_set_spread_index(points)
    # Float-resolution guard, rather than an arbitrary physical length/area threshold.
    return spread_index is not None and spread_index > 64.0 * math.ulp(1.0)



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
    """Reduce qualified readings to one registration coordinate per datum.

    Repeated readings are usable only when the batch explicitly declares an
    evidence-backed arithmetic-mean coordinate estimator and all readings for
    a datum belong to exactly one fixed repeatability group.
    """
    from collections import defaultdict

    missing: list[str] = []
    issues: list[str] = []
    records = audit_result.get("measurement_results")
    if not isinstance(records, list):
        return {}, missing, [f"{label.upper()}_QUALITY_AUDIT_MEASUREMENT_RESULTS_INVALID"]
    by_datum: dict[tuple[str, str], dict[str, Any]] = {}
    raw_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    seen_point_features: dict[str, str] = {}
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
        previous_feature = seen_point_features.get(key[0])
        if previous_feature is not None and previous_feature != key[1]:
            issues.append(f"{label.upper()}_DUPLICATE_POINT_ID_ACROSS_FEATURES:{key[0]}")
        else:
            seen_point_features[key[0]] = key[1]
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
            raw_groups[key].append({**record, "xyz_mm": xyz})

    point_results = audit_result.get("point_results")
    point_result_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    if isinstance(point_results, list):
        for point_result in point_results:
            if isinstance(point_result, dict):
                point_key = (point_result.get("point_id"), point_result.get("feature_id"))
                if all(isinstance(value, str) for value in point_key):
                    point_result_by_key[point_key] = point_result

    estimator = audit_result.get("coordinate_estimator")
    estimator_evidence = audit_result.get("coordinate_estimator_evidence_reference")
    for key, datum_records in sorted(raw_groups.items()):
        point_id, feature_id = key
        if len(datum_records) == 1:
            if estimator == "ARITHMETIC_MEAN":
                issues.append(
                    f"{label.upper()}_ARITHMETIC_MEAN_ESTIMATOR_REQUIRES_REPEATED_OBSERVATIONS:{point_id}"
                )
                continue
            if estimator not in (None, "SINGLE_OBSERVATION"):
                issues.append(f"{label.upper()}_UNSUPPORTED_COORDINATE_ESTIMATOR:{point_id}")
                continue
            record = datum_records[0]
            by_datum[key] = {
                **record,
                "measurement_ids": [record["measurement_id"]],
                "coordinate_estimator": "SINGLE_OBSERVATION",
                "coordinate_estimator_evidence_reference": None,
                "repeatability_group_count": 0,
                "repeatability_sample_covariance_mm2": None,
                "arithmetic_mean_covariance_mm2": None,
                "coordinate_correlation_matrix": None,
                "zero_observed_variance_axes": [],
                "covariance_source_model_eligibility": "NOT_COMPUTABLE_SINGLE_OBSERVATION",
            }
            continue

        if estimator != "ARITHMETIC_MEAN":
            issues.append(
                f"{label.upper()}_REPEATED_MEASUREMENTS_REQUIRE_DECLARED_ARITHMETIC_MEAN:{point_id}:{feature_id}"
            )
            continue
        if not isinstance(estimator_evidence, str) or not estimator_evidence.strip():
            missing.append(f"{label}.coordinate_estimator_evidence_reference")
            continue
        point_result = point_result_by_key.get(key)
        repeatability_groups = (
            point_result.get("repeatability_group_results", [])
            if isinstance(point_result, dict) else []
        )
        if not isinstance(repeatability_groups, list) or len(repeatability_groups) != 1:
            issues.append(
                f"{label.upper()}_REPEATED_MEASUREMENTS_SPAN_MULTIPLE_CONDITION_GROUPS:{point_id}:{feature_id}"
            )
            continue
        repeatability_group = repeatability_groups[0]
        ids_in_group = repeatability_group.get("measurement_ids")
        record_ids = [record.get("measurement_id") for record in datum_records]
        if (
            not isinstance(ids_in_group, list)
            or sorted(ids_in_group) != sorted(record_ids)
            or repeatability_group.get("measurement_count") != len(datum_records)
            or repeatability_group.get("repeatability_status") != "REPEATABILITY_COMPUTED"
        ):
            issues.append(
                f"{label.upper()}_REPEATED_MEASUREMENTS_NOT_ONE_COMPLETE_REPEATABILITY_GROUP:{point_id}:{feature_id}"
            )
            continue
        mean_xyz = _point3(repeatability_group.get("observed_arithmetic_mean_xyz_mm"))
        mean_covariance = repeatability_group.get("arithmetic_mean_covariance_mm2")
        sample_covariance = repeatability_group.get("repeatability_sample_covariance_mm2")
        if mean_xyz is None or not isinstance(mean_covariance, list) or not isinstance(sample_covariance, list):
            issues.append(
                f"{label.upper()}_REPEATABILITY_COVARIANCE_NOT_COMPUTABLE:{point_id}:{feature_id}"
            )
            continue
        if repeatability_group.get("covariance_source_model_eligibility") == "BLOCKED_ZERO_OBSERVED_VARIANCE_AXES":
            # The arithmetic mean remains a usable point estimate, but this group
            # must not be promoted as a complete 3D uncertainty source block.
            covariance_eligibility = "BLOCKED_ZERO_OBSERVED_VARIANCE_AXES"
        else:
            covariance_eligibility = repeatability_group.get("covariance_source_model_eligibility")
        by_datum[key] = {
            "measurement_id": None,
            "measurement_ids": record_ids,
            "point_id": point_id,
            "feature_id": feature_id,
            "measured_at": repeatability_group.get("measured_at"),
            "measurement_session_id": repeatability_group.get("measurement_session_id"),
            "operating_conditions_reference": repeatability_group.get("operating_conditions_reference"),
            "measured_by": repeatability_group.get("measured_by"),
            "instrument_id": repeatability_group.get("instrument_id"),
            "measurement_method": repeatability_group.get("measurement_method"),
            "xyz_mm": mean_xyz,
            "estimated_uncertainty_mm": None,
            "uncertainty_type": None,
            "uncertainty_coverage_factor": None,
            "evidence_reference": ";".join(
                str(record["evidence_reference"]) for record in datum_records
            ),
            "coordinate_estimator": "ARITHMETIC_MEAN",
            "coordinate_estimator_evidence_reference": estimator_evidence.strip(),
            "repeatability_group_count": 1,
            "repeatability_measurement_count": len(datum_records),
            "repeatability_sample_covariance_mm2": sample_covariance,
            "arithmetic_mean_covariance_mm2": mean_covariance,
            "coordinate_correlation_matrix": repeatability_group.get("coordinate_correlation_matrix"),
            "repeatability_sample_standard_deviation_xyz_mm": repeatability_group.get("repeatability_sample_standard_deviation_xyz_mm"),
            "arithmetic_mean_standard_error_xyz_mm": repeatability_group.get("arithmetic_mean_standard_error_xyz_mm"),
            "zero_observed_variance_axes": repeatability_group.get("zero_observed_variance_axes", []),
            "covariance_source_model_eligibility": covariance_eligibility,
            "repeatability_covariance_evidence_reference": (
                f"{label}.measurement_quality_audit#point={point_id};feature={feature_id};"
                f"session={repeatability_group.get('measurement_session_id')}"
            ),
        }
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
        "local_coordinate_estimator": None,
        "local_coordinate_estimator_evidence_reference": None,
        "portal_global_coordinate_estimator": None,
        "portal_global_coordinate_estimator_evidence_reference": None,
        "local_maximum_estimated_uncertainty_mm": None,
        "local_maximum_estimated_uncertainty_type": None,
        "local_uncertainty_limit_source_reference": None,
        "portal_global_maximum_estimated_uncertainty_mm": None,
        "portal_global_maximum_estimated_uncertainty_type": None,
        "portal_global_uncertainty_limit_source_reference": None,
        "registration_measurement_pair_count": 0,
        "local_repeatability_component_ids": [],
        "local_repeatability_component_scope_evidence_reference": None,
        "portal_global_repeatability_component_ids": [],
        "portal_global_repeatability_component_scope_evidence_reference": None,
        "joint_datum_repeatability_component_candidate": None,
        "local_repeatability_context": None,
        "portal_global_repeatability_context": None,
        "shared_repeatability_contexts": [],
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
        "local_coordinate_estimator": local_audit.get("coordinate_estimator"),
        "local_coordinate_estimator_evidence_reference": local_audit.get("coordinate_estimator_evidence_reference"),
        "portal_global_coordinate_estimator": portal_audit.get("coordinate_estimator"),
        "portal_global_coordinate_estimator_evidence_reference": portal_audit.get("coordinate_estimator_evidence_reference"),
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

    local_has_repeatability = any(record.get("repeatability_group_count", 0) > 0 for record in local_records.values())
    portal_has_repeatability = any(record.get("repeatability_group_count", 0) > 0 for record in portal_records.values())
    observed_component_sets: list[set[str]] = []
    component_scope_references: list[str] = []
    for batch_label, batch_data, has_repeatability in (
        ("local", local_data, local_has_repeatability),
        ("portal_global", portal_data, portal_has_repeatability),
    ):
        component_ids = batch_data.get("repeatability_component_ids")
        component_scope_reference = batch_data.get("repeatability_component_scope_evidence_reference")
        if has_repeatability:
            if not isinstance(component_ids, list) or not component_ids or any(not isinstance(x, str) or not x.strip() for x in component_ids):
                missing.append(f"{label}.{batch_label}_batch.repeatability_component_ids")
                component_ids = []
            elif len({x.strip() for x in component_ids}) != len(component_ids):
                issues.append(f"{label.upper()}_{batch_label.upper()}_DUPLICATE_REPEATABILITY_COMPONENT_IDS")
            if not isinstance(component_scope_reference, str) or not component_scope_reference.strip():
                missing.append(f"{label}.{batch_label}_batch.repeatability_component_scope_evidence_reference")
            else:
                component_scope_references.append(component_scope_reference.strip())
            observed_component_sets.append({x.strip() for x in component_ids if isinstance(x, str) and x.strip()})
            quality_info[f"{batch_label}_repeatability_component_ids"] = [x.strip() for x in component_ids if isinstance(x, str) and x.strip()]
            quality_info[f"{batch_label}_repeatability_component_scope_evidence_reference"] = component_scope_reference.strip() if isinstance(component_scope_reference, str) and component_scope_reference.strip() else None
    if local_has_repeatability or portal_has_repeatability:
        combined_component_ids = sorted(set().union(*observed_component_sets)) if observed_component_sets else []
        if combined_component_ids:
            quality_info["joint_datum_repeatability_component_candidate"] = {
                "campaign_id": f"REGISTRATION-BATCH-REPEATABILITY:{local_batch_id}:{portal_batch_id}",
                "repeatability_component_ids": combined_component_ids,
                "component_scope_evidence_reference": ";".join(sorted(set(component_scope_references))),
                "candidate_use": "VALIDATION_ONLY_NOT_ADDED_TO_PROPAGATION",
                "promoted_source_block_id": None,
                "promotion_status": "CANDIDATE_REQUIRES_METROLOGIST_REVIEW",
            }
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

    def repeatability_context(batch_data: dict[str, Any], audit_result: dict[str, Any], signature: dict[str, Any] | None) -> dict[str, Any]:
        metadata = batch_data.get("survey_metadata", {})
        metadata = metadata if isinstance(metadata, dict) else {}
        instrument_id = signature.get("instrument_id") if isinstance(signature, dict) else None
        instrument_records = audit_result.get("instrument_results", [])
        instrument = next((
            item for item in instrument_records
            if isinstance(item, dict) and item.get("instrument_id") == instrument_id
        ), {}) if isinstance(instrument_records, list) else {}
        return {
            "instrument_id": instrument_id,
            "instrument_serial_number": instrument.get("serial_number"),
            "calibration_certificate_reference": instrument.get("calibration_certificate_reference"),
            "calibration_date": instrument.get("calibration_date"),
            "calibration_valid_until": instrument.get("calibration_valid_until"),
            "measurement_session_id": signature.get("measurement_session_id") if isinstance(signature, dict) else None,
            "measured_by": signature.get("measured_by") if isinstance(signature, dict) else None,
            "measurement_method": signature.get("measurement_method") if isinstance(signature, dict) else None,
            "operating_conditions_reference": signature.get("operating_conditions_reference") if isinstance(signature, dict) else None,
            "station_or_setup_id": metadata.get("station_or_setup_id"),
            "station_or_setup_evidence_reference": metadata.get("station_or_setup_evidence_reference"),
        }

    local_repeatability_context = repeatability_context(local_data, local_audit, local_condition_signature)
    portal_repeatability_context = repeatability_context(portal_data, portal_audit, portal_condition_signature)
    quality_info["local_repeatability_context"] = local_repeatability_context
    quality_info["portal_global_repeatability_context"] = portal_repeatability_context
    shared_context_fields = (
        ("instrument_id", "INSTRUMENT_ID"),
        ("instrument_serial_number", "INSTRUMENT_SERIAL_NUMBER"),
        ("calibration_certificate_reference", "CALIBRATION_CERTIFICATE"),
        ("measurement_session_id", "MEASUREMENT_SESSION"),
        ("measured_by", "OPERATOR"),
        ("measurement_method", "MEASUREMENT_METHOD"),
        ("operating_conditions_reference", "OPERATING_CONDITIONS"),
        ("station_or_setup_id", "STATION_OR_SETUP"),
    )
    shared_contexts = []
    for field, context_type in shared_context_fields:
        local_value = local_repeatability_context.get(field)
        portal_value = portal_repeatability_context.get(field)
        if isinstance(local_value, str) and local_value.strip() and local_value == portal_value:
            shared_contexts.append({
                "context_type": context_type,
                "context_id": local_value.strip(),
                "evidence_reference": (
                    local_repeatability_context.get("station_or_setup_evidence_reference")
                    if field == "station_or_setup_id" else None
                ),
            })
    quality_info["shared_repeatability_contexts"] = shared_contexts
    if (
        local_repeatability_context.get("instrument_id")
        == portal_repeatability_context.get("instrument_id")
        and local_repeatability_context.get("instrument_id") is not None
        and local_repeatability_context.get("instrument_serial_number")
        != portal_repeatability_context.get("instrument_serial_number")
    ):
        issues.append(f"{label.upper()}_SAME_INSTRUMENT_ID_RESOLVES_TO_DIFFERENT_SERIAL_NUMBERS")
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
            "local_measurement_id": local_record.get("measurement_id"),
            "portal_global_measurement_id": portal_record.get("measurement_id"),
            "local_measurement_ids": local_record.get("measurement_ids", []),
            "portal_global_measurement_ids": portal_record.get("measurement_ids", []),
            "local_coordinate_estimator": local_record.get("coordinate_estimator"),
            "portal_global_coordinate_estimator": portal_record.get("coordinate_estimator"),
            "local_coordinate_estimator_evidence_reference": local_record.get("coordinate_estimator_evidence_reference"),
            "portal_global_coordinate_estimator_evidence_reference": portal_record.get("coordinate_estimator_evidence_reference"),
            "local_estimated_uncertainty_mm": local_record.get("estimated_uncertainty_mm"),
            "portal_global_estimated_uncertainty_mm": portal_record.get("estimated_uncertainty_mm"),
            "local_uncertainty_type": local_record.get("uncertainty_type"),
            "portal_global_uncertainty_type": portal_record.get("uncertainty_type"),
            "local_uncertainty_coverage_factor": local_record.get("uncertainty_coverage_factor"),
            "portal_global_uncertainty_coverage_factor": portal_record.get("uncertainty_coverage_factor"),
            "local_repeatability_sample_covariance_mm2": local_record.get("repeatability_sample_covariance_mm2"),
            "portal_global_repeatability_sample_covariance_mm2": portal_record.get("repeatability_sample_covariance_mm2"),
            "local_arithmetic_mean_covariance_mm2": local_record.get("arithmetic_mean_covariance_mm2"),
            "portal_global_arithmetic_mean_covariance_mm2": portal_record.get("arithmetic_mean_covariance_mm2"),
            "local_coordinate_correlation_matrix": local_record.get("coordinate_correlation_matrix"),
            "portal_global_coordinate_correlation_matrix": portal_record.get("coordinate_correlation_matrix"),
            "local_covariance_source_model_eligibility": local_record.get("covariance_source_model_eligibility"),
            "portal_global_covariance_source_model_eligibility": portal_record.get("covariance_source_model_eligibility"),
            "local_repeatability_covariance_evidence_reference": local_record.get("repeatability_covariance_evidence_reference"),
            "portal_global_repeatability_covariance_evidence_reference": portal_record.get("repeatability_covariance_evidence_reference"),
            "local_evidence_reference": local_evidence,
            "portal_global_evidence_reference": portal_evidence,
            "evidence_reference": f"local:{local_evidence}|portal_global:{portal_evidence}",
        })
    quality_info["registration_measurement_pair_count"] = len(pairs)
    quality_info["registration_measurement_quality_status"] = "BOTH_BATCHES_MEET_DECLARED_QUALITY_LIMITS"
    return pairs, quality_info, missing, issues


def _uncertainty_evidence_normalizer():
    """Load uncertainty evidence normalizer next to this audit."""
    script = Path(__file__).resolve().with_name("tr24x5_v3_uncertainty_evidence_normalizer_v1.py")
    spec = importlib.util.spec_from_file_location("tr24x5_uncertainty_evidence_normalizer", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load uncertainty evidence normalizer")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _systematic_source_register_auditor():
    """Load the systematic-effect preflight audit next to this script."""
    script = Path(__file__).resolve().with_name("tr24x5_v3_systematic_source_register_audit_v1.py")
    spec = importlib.util.spec_from_file_location("tr24x5_systematic_source_register_audit", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load systematic source register audit module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _joint_datum_repeatability_auditor():
    """Load the joint datum-repeatability component overlap auditor."""
    script = Path(__file__).resolve().with_name("tr24x5_v3_joint_datum_repeatability_v1.py")
    spec = importlib.util.spec_from_file_location("tr24x5_joint_datum_repeatability", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load joint datum repeatability auditor")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _paired_cross_frame_repeatability_estimator():
    """Load the paired-campaign cross-frame covariance estimator once per process."""
    global _PAIRED_CROSS_FRAME_REPEATABILITY_ESTIMATOR
    if _PAIRED_CROSS_FRAME_REPEATABILITY_ESTIMATOR is not None:
        return _PAIRED_CROSS_FRAME_REPEATABILITY_ESTIMATOR
    script = Path(__file__).resolve().with_name("tr24x5_v3_cross_frame_repeatability_v1.py")
    spec = importlib.util.spec_from_file_location("tr24x5_cross_frame_repeatability", script)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load paired cross-frame repeatability estimator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _PAIRED_CROSS_FRAME_REPEATABILITY_ESTIMATOR = module
    return module


def _evaluate_optional_paired_cross_frame_repeatability_campaign(
    evaluation: Any,
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Estimate an optional paired campaign without promoting it to propagation."""
    metrics = _empty_paired_cross_frame_repeatability_metrics()
    if not isinstance(evaluation, dict):
        return metrics, [], []
    campaign_input = evaluation.get("paired_cross_frame_repeatability_campaign")
    if campaign_input is None:
        return metrics, [], []
    try:
        estimator = _paired_cross_frame_repeatability_estimator()
        result = estimator.estimate_paired_cross_frame_repeatability(campaign_input)
    except (RuntimeError, ImportError, AttributeError, OSError, ValueError) as exc:
        result = {
            "status": "INVALID_PAIRED_CROSS_FRAME_REPEATABILITY_CAMPAIGN",
            "issues": [f"PAIRED_CROSS_FRAME_REPEATABILITY_ESTIMATOR_UNAVAILABLE:{type(exc).__name__}"],
            "missing": [],
            "candidate": None,
        }
    candidate = result.get("candidate")
    bootstrap = candidate.get("bootstrap_cross_frame_covariance_uncertainty", {}) if isinstance(candidate, dict) else {}
    metrics.update({
        "registration_paired_cross_frame_repeatability_status": result.get("status"),
        "registration_paired_cross_frame_repeatability_campaign_id": candidate.get("campaign_id") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_pairing_method": candidate.get("pairing_method") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_approved_protocol_reference": candidate.get("approved_protocol_reference") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference": candidate.get("protocol_approval_evidence_reference") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_pairing_evidence_reference": candidate.get("pairing_evidence_reference") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_independence_evidence_reference": candidate.get("paired_round_independence_evidence_reference") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_protocol_approved_by": candidate.get("protocol_approved_by") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_protocol_approved_at": candidate.get("protocol_approved_at") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_first_acquisition_started_at": candidate.get("first_paired_acquisition_started_at") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_pair_count": candidate.get("paired_round_count", 0) if isinstance(candidate, dict) else 0,
        "registration_paired_cross_frame_repeatability_covariance_rank": candidate.get("sample_covariance_rank") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_covariance_rank_upper_bound": candidate.get("sample_covariance_rank_upper_bound") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_covariance_rank_deficiency": candidate.get("sample_covariance_rank_deficiency") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_covariance_rank_review_status": candidate.get("sample_covariance_rank_review_status") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank": candidate.get("minimum_paired_round_count_for_possible_full_rank") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_covariance_condition_number": candidate.get("sample_covariance_condition_number") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2": candidate.get("sample_covariance_minimum_eigenvalue_mm2") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2": candidate.get("sample_covariance_maximum_eigenvalue_mm2") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_shared_component_ids": candidate.get("shared_component_ids", []) if isinstance(candidate, dict) else [],
        "registration_paired_cross_frame_repeatability_cross_covariance_mm2": candidate.get("cross_frame_sample_covariance_mm2") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_stationarity_diagnostic_status": candidate.get("stationarity_diagnostic_status") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_trend_diagnostics": candidate.get("stationarity_trend_diagnostics", []) if isinstance(candidate, dict) else [],
        "registration_paired_cross_frame_repeatability_loo_sensitivity_status": candidate.get("leave_one_pair_out_sensitivity", {}).get("status") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change": candidate.get("leave_one_pair_out_sensitivity", {}).get("maximum_joint_covariance_relative_frobenius_change") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id": candidate.get("leave_one_pair_out_sensitivity", {}).get("most_influential_pair_id_joint_covariance") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change": candidate.get("leave_one_pair_out_sensitivity", {}).get("maximum_cross_frame_covariance_relative_frobenius_change") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id": candidate.get("leave_one_pair_out_sensitivity", {}).get("most_influential_pair_id_cross_frame_covariance") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count": candidate.get("leave_one_pair_out_sensitivity", {}).get("rank_changed_omission_count") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_sample_count_sensitivity_status": candidate.get("sample_count_sensitivity", {}).get("status") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank": candidate.get("sample_count_sensitivity", {}).get("first_prefix_pair_count_matching_final_covariance_rank") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change": candidate.get("sample_count_sensitivity", {}).get("maximum_joint_covariance_relative_frobenius_change_vs_full") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change": candidate.get("sample_count_sensitivity", {}).get("maximum_cross_frame_covariance_relative_frobenius_change_vs_full") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_bootstrap_status": bootstrap.get("status"),
        "registration_paired_cross_frame_repeatability_bootstrap_replicate_count": bootstrap.get("replicate_count", bootstrap.get("requested_replicate_count")),
        "registration_paired_cross_frame_repeatability_bootstrap_confidence_level": bootstrap.get("confidence_level", bootstrap.get("requested_confidence_level")),
        "registration_paired_cross_frame_repeatability_bootstrap_diagnostics": bootstrap if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_acquisition_context_status": candidate.get("acquisition_context_sensitivity", {}).get("status") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_acquisition_context_diagnostics": candidate.get("acquisition_context_sensitivity") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_combined_context_covariance_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change": (
            (candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("covariance_comparison") or {}).get("joint_covariance_relative_frobenius_change")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change": (
            (candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("covariance_comparison") or {}).get("cross_frame_covariance_relative_frobenius_change")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_residual_diagnostics_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("residual_diagnostics", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("residual_diagnostics", {}).get("heteroscedasticity_screen", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_residual_nonlinearity_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("residual_diagnostics", {}).get("nonlinearity_screen", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_residual_interaction_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("residual_diagnostics", {}).get("interaction_screen", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_blocked_holdout_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("blocked_holdout_validation", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("blocked_holdout_validation", {}).get("training_pair_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_blocked_holdout_pair_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("blocked_holdout_validation", {}).get("holdout_pair_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm": (
            (candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("blocked_holdout_validation", {}).get("pooled_metrics") or {}).get("rmse_mm")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline": (
            (candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("blocked_holdout_validation", {}).get("pooled_metrics") or {}).get("rmse_skill_vs_training_mean_baseline")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("blocked_holdout_validation", {}).get("holdout_cross_frame_residual_covariance_rank")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_fold_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("fold_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("successful_fold_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm": (
            (candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("pooled_metrics") or {}).get("rmse_mm")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline": (
            (candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("pooled_metrics") or {}).get("rmse_skill_vs_fold_specific_training_mean_baseline")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm": (
            (candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("fold_rmse_summary_mm") or {}).get("range")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_regime_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("regime_sensitivity", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("regime_sensitivity", {}).get("configuration_transition_window", {}).get("group_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("regime_sensitivity", {}).get("declared_intervention", {}).get("group_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("regime_sensitivity", {}).get("environmental_deviation", {}).get("group_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count": (
            len(candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("regime_sensitivity", {}).get("configuration_state_by_frame", {}))
            if isinstance(candidate, dict) and candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("regime_sensitivity") else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_huber_status": (
            ((candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("robust_prediction_sensitivity") or {}).get("huber") or {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count": (
            ((candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("robust_prediction_sensitivity") or {}).get("huber") or {}).get("successful_fold_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm": (
            (((candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("robust_prediction_sensitivity") or {}).get("huber") or {}).get("pooled_metrics") or {}).get("rmse_mm")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_ransac_status": (
            ((candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("robust_prediction_sensitivity") or {}).get("ransac") or {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count": (
            ((candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("robust_prediction_sensitivity") or {}).get("ransac") or {}).get("successful_fold_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm": (
            (((candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("rolling_origin_validation", {}).get("robust_prediction_sensitivity") or {}).get("ransac") or {}).get("pooled_metrics") or {}).get("rmse_mm")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_pair_influence_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("pair_influence_diagnostics", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_pair_influence_available_omission_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("pair_influence_diagnostics", {}).get("available_pair_omission_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("pair_influence_diagnostics", {}).get("maximum_leverage")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("pair_influence_diagnostics", {}).get("maximum_generalized_cook_distance_pair_id")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("pair_influence_diagnostics", {}).get("maximum_relative_coefficient_change_pair_id")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("pair_influence_diagnostics", {}).get("maximum_cross_frame_residual_covariance_change_pair_id")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_robust_regression_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_huber_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("huber", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_huber_downweighted_pair_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("huber", {}).get("downweighted_pair_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_huber_minimum_pair_weight": (
            min((item.get("weight", 1.0) for item in candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("huber", {}).get("pair_weights", [])), default=None)
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_huber_relative_coefficient_change": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("huber", {}).get("relative_coefficient_frobenius_change_vs_ols")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_ransac_status": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("ransac", {}).get("status")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_ransac_consensus_pair_count": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("ransac", {}).get("consensus_pair_count")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids": (
            candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("ransac", {}).get("candidate_non_consensus_pair_ids", [])
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change": (
            (candidate.get("acquisition_context_sensitivity", {}).get("combined_condition_covariance_sensitivity", {}).get("robust_regression_sensitivity", {}).get("ransac", {}).get("refitted_model") or {}).get("relative_coefficient_frobenius_change_vs_ols")
            if isinstance(candidate, dict) else None
        ),
        "registration_paired_cross_frame_repeatability_change_point_status": candidate.get("change_point_sensitivity", {}).get("status") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_change_point_diagnostics": candidate.get("change_point_sensitivity") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_sequential_dependence_status": candidate.get("sequential_dependence_sensitivity", {}).get("status") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics": candidate.get("sequential_dependence_sensitivity") if isinstance(candidate, dict) else None,
        "registration_paired_cross_frame_repeatability_candidate": candidate,
        "registration_paired_cross_frame_repeatability_missing": result.get("missing", []),
        "registration_paired_cross_frame_repeatability_issues": result.get("issues", []),
    })
    missing = [
        f"registration_residual_uncertainty_evaluation.paired_cross_frame_repeatability_campaign.{item}"
        for item in result.get("missing", [])
    ]
    return metrics, missing, list(result.get("issues", []))


def _registration_uncertainty_model_builder():
    """Load the structured source-block covariance builder once per process."""
    global _REGISTRATION_UNCERTAINTY_MODEL_BUILDER
    if _REGISTRATION_UNCERTAINTY_MODEL_BUILDER is not None:
        return _REGISTRATION_UNCERTAINTY_MODEL_BUILDER
    spec = importlib.util.spec_from_file_location(
        "tr24x5_v3_registration_uncertainty_model", REGISTRATION_UNCERTAINTY_MODEL_SCRIPT
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("REGISTRATION_UNCERTAINTY_MODEL_MODULE_UNAVAILABLE")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _REGISTRATION_UNCERTAINTY_MODEL_BUILDER = module
    return module


def _registration_covariance_parameter_order(point_ids: list[str]) -> list[str]:
    """Return the canonical order for the joint input-error covariance matrix."""
    axes = ("X", "Y", "Z")
    order = [f"local:{point_id}:{axis}_mm" for point_id in point_ids for axis in axes]
    order.extend(
        f"portal_global:{point_id}:{axis}_mm"
        for point_id in point_ids for axis in axes
    )
    order.extend(f"transform_rotation_global:{axis}_rad" for axis in axes)
    order.extend(f"transform_translation_global:{axis}_mm" for axis in axes)
    return order


def _rotation_vectors_to_matrices(rotation_vectors: Any, np: Any):
    """Convert global-frame rotation vectors to SO(3) matrices with Rodrigues' formula."""
    vectors = np.asarray(rotation_vectors, dtype=float)
    angles = np.linalg.norm(vectors, axis=1)
    skew = np.zeros((len(vectors), 3, 3), dtype=float)
    skew[:, 0, 1] = -vectors[:, 2]
    skew[:, 0, 2] = vectors[:, 1]
    skew[:, 1, 0] = vectors[:, 2]
    skew[:, 1, 2] = -vectors[:, 0]
    skew[:, 2, 0] = -vectors[:, 1]
    skew[:, 2, 1] = vectors[:, 0]
    skew_squared = np.matmul(skew, skew)
    matrices = np.broadcast_to(np.eye(3), (len(vectors), 3, 3)).copy()
    small = angles < 1e-8
    if np.any(small):
        matrices[small] += skew[small] + 0.5 * skew_squared[small]
    if np.any(~small):
        theta = angles[~small]
        matrices[~small] += (
            (np.sin(theta) / theta)[:, None, None] * skew[~small]
            + ((1.0 - np.cos(theta)) / (theta * theta))[:, None, None]
            * skew_squared[~small]
        )
    return matrices


def validate_registration_residual_uncertainty_evaluation(
    evaluation: Any,
    point_ids: list[str],
    local_points: list[list[float]],
    portal_points: list[list[float]],
    transform: Any,
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Propagate a full correlated covariance model through the nonlinear residual model.

    The covariance vector contains local and global point-coordinate perturbations,
    followed by a small global-frame rotation-vector perturbation (rad) and global
    translation perturbation (mm). A joint multivariate-normal model is sampled; the
    random variable of interest is the maximum Euclidean residual over all datums.
    """
    metrics: dict[str, Any] = {
        "registration_uncertainty_evaluation_status": "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION",
        "registration_uncertainty_evaluation_method": None,
        "registration_uncertainty_distribution": None,
        "registration_uncertainty_model_reference": None,
        "registration_uncertainty_source_model_schema": None,
        "registration_uncertainty_source_model_sha256": None,
        "registration_uncertainty_review_authority": None,
        "registration_uncertainty_source_model_status": "BLOCKED_MISSING_SOURCE_MODEL",
        "registration_uncertainty_between_block_relationship": None,
        "registration_uncertainty_between_block_independence_evidence_reference": None,
        "registration_uncertainty_source_block_count": 0,
        "registration_uncertainty_source_parameter_count": 0,
        "registration_uncertainty_effect_count": 0,
        "registration_uncertainty_zero_uncertainty_target_count": 0,
        "registration_uncertainty_source_ids": [],
        "registration_uncertainty_source_blocks_summary": [],
        "registration_repeatability_component_accounting_status": "NOT_PROVIDED_NO_JOINT_REPEATABILITY_CAMPAIGN",
        "registration_repeatability_component_campaign_id": None,
        "registration_repeatability_component_candidate_use": None,
        "registration_repeatability_component_count": 0,
        "registration_repeatability_component_ids": [],
        "registration_repeatability_component_scope_evidence_reference": None,
        "registration_repeatability_component_source_model_count": 0,
        "registration_repeatability_component_overlap_count": 0,
        "registration_repeatability_component_overlap_ids": [],
        "registration_repeatability_component_duplicate_source_count": 0,
        "registration_repeatability_component_duplicate_source_ids": [],
        "registration_repeatability_component_promoted_source_block_id": None,
        "registration_cross_frame_repeatability_status": "NOT_APPLICABLE_NO_REPEATABILITY_IN_BOTH_FRAMES",
        "registration_cross_frame_repeatability_assessment_count": 0,
        "registration_cross_frame_repeatability_source_model_sha256": None,
        "registration_cross_frame_repeatability_relationship_counts": {},
        "registration_cross_frame_repeatability_shared_context_count": 0,
        "registration_cross_frame_repeatability_shared_contexts": [],
        "registration_cross_frame_repeatability_same_component_count": 0,
        "registration_cross_frame_repeatability_correlated_component_pair_count": 0,
        "registration_cross_frame_repeatability_independent_component_pair_count": 0,
        "registration_cross_frame_repeatability_unresolved_component_pair_count": 0,
        "registration_cross_frame_repeatability_assessment_summaries": [],
        **_empty_paired_cross_frame_repeatability_metrics(),
        "registration_systematic_source_register_status": "BLOCKED_MISSING_SYSTEMATIC_SOURCE_REGISTER",
        "registration_systematic_source_register_sha256": None,
        "registration_systematic_source_register_category_statuses": {},
        "registration_systematic_source_register_effect_count": 0,
        "registration_systematic_source_register_correction_event_count": 0,
        "registration_systematic_source_register_physical_source_count": 0,
        "registration_systematic_source_register_correction_parameter_mapping_count": 0,
        "registration_systematic_correction_mean_link_status": "NOT_REQUIRED_GLOBAL_FRAME",
        "registration_systematic_correction_mean_link_count": 0,
        "registration_systematic_correction_mean_event_count": 0,
        "registration_systematic_correction_mean_applied_record_count": 0,
        "registration_systematic_correction_mean_record_reuse_count": 0,
        "registration_systematic_unlinked_nonzero_mean_count": 0,
        "registration_systematic_correction_mean_links": [],
        "registration_systematic_source_register_registered_block_ids": [],
        "registration_systematic_source_register_excluded_block_ids": [],
        "registration_uncertainty_evidence_batch_status": "BLOCKED_MISSING_UNCERTAINTY_EVIDENCE_BATCH",
        "registration_uncertainty_evidence_batch_sha256": None,
        "registration_uncertainty_evidence_source_model_sha256": None,
        "registration_uncertainty_evidence_record_count": 0,
        "registration_uncertainty_evidence_normalized_record_count": 0,
        "registration_uncertainty_evidence_expanded_conversion_count": 0,
        "registration_uncertainty_evidence_bound_conversion_count": 0,
        "registration_uncertainty_normalized_evidence_records": [],
        "registration_uncertainty_mean_evidence_record_count": 0,
        "registration_uncertainty_mean_evidence_normalized_record_count": 0,
        "registration_uncertainty_zero_mean_evidence_count": 0,
        "registration_uncertainty_nonzero_mean_evidence_count": 0,
        "registration_uncertainty_normalized_mean_evidence_records": [],
        "registration_uncertainty_evidence_covariance_record_count": 0,
        "registration_uncertainty_evidence_normalized_covariance_record_count": 0,
        "registration_uncertainty_evidence_zero_covariance_count": 0,
        "registration_uncertainty_evidence_nonzero_covariance_count": 0,
        "registration_uncertainty_normalized_covariance_records": [],
        "registration_uncertainty_sensitivity_evidence_record_count": 0,
        "registration_uncertainty_normalized_sensitivity_evidence_record_count": 0,
        "registration_uncertainty_zero_sensitivity_evidence_count": 0,
        "registration_uncertainty_nonzero_sensitivity_evidence_count": 0,
        "registration_uncertainty_normalized_sensitivity_evidence_records": [],
        "registration_uncertainty_coverage_probability": None,
        "registration_uncertainty_coverage_scope": None,
        "registration_uncertainty_decision_rule": None,
        "registration_uncertainty_decision_rule_source_reference": None,
        "registration_uncertainty_sample_count": None,
        "registration_uncertainty_random_seed": None,
        "registration_uncertainty_quantile_confidence_level": None,
        "registration_uncertainty_quantile_order_statistic": None,
        "registration_uncertainty_covariance_dimension": None,
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm": None,
        "registration_uncertainty_sample_maximum_min_mm": None,
        "registration_uncertainty_sample_maximum_median_mm": None,
        "registration_uncertainty_sample_maximum_max_mm": None,
    }
    missing: list[str] = []
    issues: list[str] = []
    if not isinstance(evaluation, dict):
        missing.append("registration_residual_uncertainty_evaluation")
        return metrics, missing, issues

    method = evaluation.get("evaluation_method")
    if method != "MONTE_CARLO":
        if method is None or method == "":
            missing.append("registration_residual_uncertainty_evaluation.evaluation_method")
        else:
            issues.append("UNSUPPORTED_REGISTRATION_RESIDUAL_UNCERTAINTY_METHOD")
    else:
        metrics["registration_uncertainty_evaluation_method"] = method

    source_model = evaluation.get("uncertainty_source_model")
    target_parameter_order = _registration_covariance_parameter_order(point_ids)
    try:
        source_builder = _registration_uncertainty_model_builder()
        mean_vector, covariance, source_summary, source_missing, source_issues = (
            source_builder.build_joint_input_distribution(source_model, target_parameter_order)
        )
    except (RuntimeError, ImportError, AttributeError, OSError) as exc:
        mean_vector, covariance = None, None
        source_summary = {
            "source_model_status": "INVALID_SOURCE_MODEL",
            "source_model_reference": None,
            "source_model_schema": None,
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
        source_missing, source_issues = [], [f"REGISTRATION_UNCERTAINTY_SOURCE_MODEL_BUILDER_UNAVAILABLE:{type(exc).__name__}"]
    metrics.update({
        "registration_uncertainty_model_reference": source_summary.get("source_model_reference"),
        "registration_uncertainty_source_model_schema": source_summary.get("source_model_schema"),
        "registration_uncertainty_source_model_sha256": source_summary.get("source_model_sha256"),
        "registration_uncertainty_review_authority": source_summary.get("source_model_review_authority"),
        "registration_uncertainty_source_model_status": source_summary.get("source_model_status"),
        "registration_uncertainty_between_block_relationship": source_summary.get("between_block_relationship"),
        "registration_uncertainty_between_block_independence_evidence_reference": source_summary.get("between_block_independence_evidence_reference"),
        "registration_uncertainty_source_block_count": source_summary.get("source_block_count", 0),
        "registration_uncertainty_source_parameter_count": source_summary.get("source_parameter_count", 0),
        "registration_uncertainty_effect_count": source_summary.get("effect_count", 0),
        "registration_uncertainty_zero_uncertainty_target_count": source_summary.get("zero_uncertainty_target_count", 0),
        "registration_uncertainty_source_ids": source_summary.get("source_ids", []),
        "registration_uncertainty_source_blocks_summary": source_summary.get("source_block_summaries", []),
    })
    missing.extend(source_missing)
    issues.extend(source_issues)

    # A covariance model is not considered complete until every source block and
    # each relevant systematic-effect category has been explicitly accounted for.
    register_auditor = None
    try:
        register_auditor = _systematic_source_register_auditor()
        register_summary = register_auditor.audit_systematic_source_register(
            evaluation.get("systematic_source_register"), source_model, target_parameter_order,
        )
    except (RuntimeError, ImportError, AttributeError, OSError) as exc:
        register_summary = {
            "status": "INVALID_SYSTEMATIC_SOURCE_REGISTER",
            "register_sha256": None,
            "category_statuses": {},
            "effect_count": 0,
            "physical_source_count": 0,
            "registered_source_block_ids": [],
            "excluded_source_block_ids": [],
            "missing": [],
            "issues": [f"SYSTEMATIC_SOURCE_REGISTER_AUDITOR_UNAVAILABLE:{type(exc).__name__}"],
        }
    repeatability_candidate = evaluation.get("joint_datum_repeatability_candidate")
    if repeatability_candidate is None:
        repeatability_component_summary = {
            "status": "NOT_PROVIDED_NO_JOINT_REPEATABILITY_CAMPAIGN",
            "campaign_id": None,
            "candidate_use": None,
            "repeatability_component_count": 0,
            "source_model_component_count": 0,
            "overlap_component_count": 0,
            "overlap_component_ids": [],
            "duplicated_source_component_count": 0,
            "duplicated_source_component_ids": [],
            "promoted_source_block_id": None,
            "missing": [],
            "issues": [],
        }
    else:
        try:
            repeatability_auditor = _joint_datum_repeatability_auditor()
            repeatability_component_summary = repeatability_auditor.audit_repeatability_component_overlap(
                repeatability_candidate, source_model,
            )
        except (RuntimeError, ImportError, AttributeError, OSError) as exc:
            repeatability_component_summary = {
                "status": "INVALID_REPEATABILITY_COMPONENT_ACCOUNTING",
                "campaign_id": None,
                "candidate_use": None,
                "repeatability_component_count": 0,
                "source_model_component_count": 0,
                "overlap_component_count": 0,
                "overlap_component_ids": [],
                "duplicated_source_component_count": 0,
                "duplicated_source_component_ids": [],
                "promoted_source_block_id": None,
                "missing": [],
                "issues": [f"REPEATABILITY_COMPONENT_AUDITOR_UNAVAILABLE:{type(exc).__name__}"],
            }
        for item in repeatability_component_summary.get("missing", []):
            missing.append(f"registration_residual_uncertainty_evaluation.{item}")
        for item in repeatability_component_summary.get("issues", []):
            issues.append(item)

    metrics.update({
        "registration_repeatability_component_accounting_status": repeatability_component_summary.get("status"),
        "registration_repeatability_component_campaign_id": repeatability_component_summary.get("campaign_id"),
        "registration_repeatability_component_candidate_use": repeatability_component_summary.get("candidate_use"),
        "registration_repeatability_component_count": repeatability_component_summary.get("repeatability_component_count", 0),
        "registration_repeatability_component_ids": repeatability_component_summary.get("repeatability_component_ids", []),
        "registration_repeatability_component_scope_evidence_reference": repeatability_component_summary.get("component_scope_evidence_reference"),
        "registration_repeatability_component_source_model_count": repeatability_component_summary.get("source_model_component_count", 0),
        "registration_repeatability_component_overlap_count": repeatability_component_summary.get("overlap_component_count", 0),
        "registration_repeatability_component_overlap_ids": repeatability_component_summary.get("overlap_component_ids", []),
        "registration_repeatability_component_duplicate_source_count": repeatability_component_summary.get("duplicated_source_component_count", 0),
        "registration_repeatability_component_duplicate_source_ids": repeatability_component_summary.get("duplicated_source_component_ids", []),
        "registration_repeatability_component_promoted_source_block_id": repeatability_component_summary.get("promoted_source_block_id"),
    })

    metrics.update({
        "registration_systematic_source_register_status": register_summary.get("status"),
        "registration_systematic_source_register_sha256": register_summary.get("register_sha256"),
        "registration_systematic_source_register_category_statuses": register_summary.get("category_statuses", {}),
        "registration_systematic_source_register_effect_count": register_summary.get("effect_count", 0),
        "registration_systematic_source_register_physical_source_count": register_summary.get("physical_source_count", 0),
        "registration_systematic_source_register_registered_block_ids": register_summary.get("registered_source_block_ids", []),
        "registration_systematic_source_register_excluded_block_ids": register_summary.get("excluded_source_block_ids", []),
    })
    missing.extend(
        f"registration_residual_uncertainty_evaluation.{item}"
        for item in register_summary.get("missing", [])
    )
    issues.extend(register_summary.get("issues", []))

    try:
        evidence_normalizer = _uncertainty_evidence_normalizer()
        evidence_summary = evidence_normalizer.normalize_uncertainty_evidence_batch(
            evaluation.get("uncertainty_evidence_batch"), source_model,
        )
    except (RuntimeError, ImportError, AttributeError, OSError) as exc:
        evidence_summary = {
            "status": "INVALID_UNCERTAINTY_EVIDENCE_BATCH",
            "batch_sha256": None,
            "source_model_sha256": None,
            "evidence_record_count": 0,
            "normalized_record_count": 0,
            "expanded_uncertainty_conversion_count": 0,
            "maximum_error_bound_conversion_count": 0,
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
            "normalized_records": [],
            "mean_evidence_record_count": 0,
            "normalized_mean_evidence_record_count": 0,
            "zero_mean_evidence_count": 0,
            "nonzero_mean_evidence_count": 0,
            "normalized_mean_evidence_records": [],
            "missing": [],
            "issues": [f"UNCERTAINTY_EVIDENCE_NORMALIZER_UNAVAILABLE:{type(exc).__name__}"],
        }
    try:
        if register_auditor is None:
            register_auditor = _systematic_source_register_auditor()
        correction_link_summary = register_auditor.audit_systematic_correction_mean_consistency(
            evaluation.get("systematic_source_register"),
            source_model,
            evidence_summary.get("normalized_mean_evidence_records", []),
        )
    except (RuntimeError, ImportError, AttributeError, OSError) as exc:
        correction_link_summary = {
            "status": "INVALID_SYSTEMATIC_CORRECTION_MEAN_LINK",
            "link_count": 0,
            "correction_event_count": 0,
            "applied_correction_record_count": 0,
            "correction_record_reuse_count": 0,
            "unlinked_nonzero_mean_count": 0,
            "links": [],
            "missing": [],
            "issues": [f"SYSTEMATIC_CORRECTION_MEAN_LINK_AUDITOR_UNAVAILABLE:{type(exc).__name__}"],
        }
    for item in correction_link_summary.get("missing", []):
        missing.append(f"registration_residual_uncertainty_evaluation.{item}")
    for item in correction_link_summary.get("issues", []):
        issues.append(item)
    if correction_link_summary.get("issues"):
        register_summary["status"] = "INVALID_SYSTEMATIC_SOURCE_REGISTER"
    elif correction_link_summary.get("missing") and register_summary.get("status") == "SYSTEMATIC_SOURCE_REGISTER_REVIEW_REQUIRED":
        register_summary["status"] = "BLOCKED_INCOMPLETE_SYSTEMATIC_SOURCE_REGISTER"

    metrics.update({
        "registration_systematic_source_register_status": register_summary.get("status"),
        "registration_systematic_source_register_correction_parameter_mapping_count": register_summary.get("correction_parameter_mapping_count", 0),
        "registration_systematic_source_register_correction_event_count": register_summary.get("correction_event_count", 0),
        "registration_systematic_correction_mean_link_status": correction_link_summary.get("status"),
        "registration_systematic_correction_mean_link_count": correction_link_summary.get("link_count", 0),
        "registration_systematic_correction_mean_event_count": correction_link_summary.get("correction_event_count", 0),
        "registration_systematic_correction_mean_applied_record_count": correction_link_summary.get("applied_correction_record_count", 0),
        "registration_systematic_correction_mean_record_reuse_count": correction_link_summary.get("correction_record_reuse_count", 0),
        "registration_systematic_unlinked_nonzero_mean_count": correction_link_summary.get("unlinked_nonzero_mean_count", 0),
        "registration_systematic_correction_mean_links": correction_link_summary.get("links", []),
        "registration_uncertainty_evidence_batch_status": evidence_summary.get("status"),
        "registration_uncertainty_evidence_batch_sha256": evidence_summary.get("batch_sha256"),
        "registration_uncertainty_evidence_source_model_sha256": evidence_summary.get("source_model_sha256"),
        "registration_uncertainty_evidence_record_count": evidence_summary.get("evidence_record_count", 0),
        "registration_uncertainty_evidence_normalized_record_count": evidence_summary.get("normalized_record_count", 0),
        "registration_uncertainty_evidence_expanded_conversion_count": evidence_summary.get("expanded_uncertainty_conversion_count", 0),
        "registration_uncertainty_evidence_bound_conversion_count": evidence_summary.get("maximum_error_bound_conversion_count", 0),
        "registration_uncertainty_normalized_evidence_records": evidence_summary.get("normalized_records", []),
        "registration_uncertainty_mean_evidence_record_count": evidence_summary.get("mean_evidence_record_count", 0),
        "registration_uncertainty_mean_evidence_normalized_record_count": evidence_summary.get("normalized_mean_evidence_record_count", 0),
        "registration_uncertainty_zero_mean_evidence_count": evidence_summary.get("zero_mean_evidence_count", 0),
        "registration_uncertainty_nonzero_mean_evidence_count": evidence_summary.get("nonzero_mean_evidence_count", 0),
        "registration_uncertainty_normalized_mean_evidence_records": evidence_summary.get("normalized_mean_evidence_records", []),
        "registration_uncertainty_evidence_covariance_record_count": evidence_summary.get("covariance_evidence_record_count", 0),
        "registration_uncertainty_evidence_normalized_covariance_record_count": evidence_summary.get("normalized_covariance_record_count", 0),
        "registration_uncertainty_evidence_zero_covariance_count": evidence_summary.get("zero_covariance_evidence_count", 0),
        "registration_uncertainty_evidence_nonzero_covariance_count": evidence_summary.get("nonzero_covariance_evidence_count", 0),
        "registration_uncertainty_normalized_covariance_records": evidence_summary.get("normalized_covariance_records", []),
        "registration_uncertainty_sensitivity_evidence_record_count": evidence_summary.get("sensitivity_evidence_record_count", 0),
        "registration_uncertainty_normalized_sensitivity_evidence_record_count": evidence_summary.get("normalized_sensitivity_evidence_record_count", 0),
        "registration_uncertainty_zero_sensitivity_evidence_count": evidence_summary.get("zero_sensitivity_evidence_count", 0),
        "registration_uncertainty_nonzero_sensitivity_evidence_count": evidence_summary.get("nonzero_sensitivity_evidence_count", 0),
        "registration_uncertainty_normalized_sensitivity_evidence_records": evidence_summary.get("normalized_sensitivity_evidence_records", []),
    })
    missing.extend(
        f"registration_residual_uncertainty_evaluation.{item}"
        for item in evidence_summary.get("missing", [])
    )
    issues.extend(evidence_summary.get("issues", []))

    cross_frame_context = evaluation.get("cross_frame_repeatability_context")
    if isinstance(cross_frame_context, dict):
        try:
            repeatability_auditor = _joint_datum_repeatability_auditor()
            cross_frame_summary = repeatability_auditor.audit_cross_frame_repeatability_relationship(
                cross_frame_context.get("local_component_ids"),
                cross_frame_context.get("portal_global_component_ids"),
                cross_frame_context.get("shared_contexts", []),
                evaluation.get("cross_frame_repeatability_assessments"),
                source_model,
                evidence_summary.get("normalized_covariance_records", []),
            )
        except (RuntimeError, ImportError, AttributeError, OSError) as exc:
            cross_frame_summary = {
                "status": "INVALID_CROSS_FRAME_REPEATABILITY_RELATIONSHIP",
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
                "issues": [f"CROSS_FRAME_REPEATABILITY_AUDITOR_UNAVAILABLE:{type(exc).__name__}"],
            }
        for item in cross_frame_summary.get("missing", []):
            missing.append(f"registration_residual_uncertainty_evaluation.{item}")
        for item in cross_frame_summary.get("issues", []):
            issues.append(item)
    else:
        cross_frame_summary = {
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
    paired_campaign_metrics, paired_campaign_missing, paired_campaign_issues = (
        _evaluate_optional_paired_cross_frame_repeatability_campaign(evaluation)
    )
    metrics.update(paired_campaign_metrics)
    missing.extend(paired_campaign_missing)
    issues.extend(paired_campaign_issues)

    metrics.update({
        "registration_cross_frame_repeatability_status": cross_frame_summary.get("status"),
        "registration_cross_frame_repeatability_assessment_count": cross_frame_summary.get("assessment_count", 0),
        "registration_cross_frame_repeatability_source_model_sha256": cross_frame_summary.get("source_model_sha256"),
        "registration_cross_frame_repeatability_relationship_counts": cross_frame_summary.get("relationship_counts", {}),
        "registration_cross_frame_repeatability_shared_context_count": cross_frame_summary.get("shared_context_count", 0),
        "registration_cross_frame_repeatability_shared_contexts": cross_frame_summary.get("shared_contexts", []),
        "registration_cross_frame_repeatability_same_component_count": cross_frame_summary.get("same_component_count", 0),
        "registration_cross_frame_repeatability_correlated_component_pair_count": cross_frame_summary.get("correlated_component_pair_count", 0),
        "registration_cross_frame_repeatability_independent_component_pair_count": cross_frame_summary.get("independent_component_pair_count", 0),
        "registration_cross_frame_repeatability_unresolved_component_pair_count": cross_frame_summary.get("unresolved_component_pair_count", 0),
        "registration_cross_frame_repeatability_assessment_summaries": cross_frame_summary.get("assessment_summaries", []),
    })

    decision_rule_source = evaluation.get("decision_rule_source_reference")
    if not isinstance(decision_rule_source, str) or not decision_rule_source.strip():
        missing.append("registration_residual_uncertainty_evaluation.decision_rule_source_reference")
    else:
        metrics["registration_uncertainty_decision_rule_source_reference"] = decision_rule_source.strip()

    distribution = evaluation.get("distribution")
    if distribution != "MULTIVARIATE_NORMAL":
        if distribution is None or distribution == "":
            missing.append("registration_residual_uncertainty_evaluation.distribution")
        else:
            issues.append("UNSUPPORTED_REGISTRATION_RESIDUAL_UNCERTAINTY_DISTRIBUTION")
    else:
        metrics["registration_uncertainty_distribution"] = distribution

    def probability_field(field: str, metric_key: str) -> float | None:
        value = evaluation.get(field)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            or not 0.0 < float(value) < 1.0
        ):
            if value is None:
                missing.append(f"registration_residual_uncertainty_evaluation.{field}")
            else:
                issues.append(f"INVALID_REGISTRATION_RESIDUAL_{field.upper()}")
            return None
        result = float(value)
        metrics[metric_key] = result
        return result

    coverage_probability = probability_field(
        "coverage_probability", "registration_uncertainty_coverage_probability"
    )
    quantile_confidence = probability_field(
        "quantile_confidence_level", "registration_uncertainty_quantile_confidence_level"
    )

    coverage_scope = evaluation.get("coverage_scope")
    if coverage_scope != "JOINT_MAX_RESIDUAL_ALL_REGISTRATION_POINTS":
        if coverage_scope is None or coverage_scope == "":
            missing.append("registration_residual_uncertainty_evaluation.coverage_scope")
        else:
            issues.append("UNSUPPORTED_REGISTRATION_RESIDUAL_COVERAGE_SCOPE")
    else:
        metrics["registration_uncertainty_coverage_scope"] = coverage_scope

    decision_rule = evaluation.get("decision_rule")
    if decision_rule != "JOINT_MAXIMUM_RESIDUAL_UPPER_COVERAGE_LIMIT_WITHIN_TOLERANCE":
        if decision_rule is None or decision_rule == "":
            missing.append("registration_residual_uncertainty_evaluation.decision_rule")
        else:
            issues.append("UNSUPPORTED_REGISTRATION_UNCERTAINTY_DECISION_RULE")
    else:
        metrics["registration_uncertainty_decision_rule"] = decision_rule

    sample_count = evaluation.get("sample_count")
    if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 10000 or sample_count > 1000000:
        if sample_count is None:
            missing.append("registration_residual_uncertainty_evaluation.sample_count")
        else:
            issues.append("INVALID_REGISTRATION_UNCERTAINTY_SAMPLE_COUNT")
    else:
        metrics["registration_uncertainty_sample_count"] = sample_count

    random_seed = evaluation.get("random_seed")
    if isinstance(random_seed, bool) or not isinstance(random_seed, int) or random_seed < 0 or random_seed > 2**32 - 1:
        if random_seed is None:
            missing.append("registration_residual_uncertainty_evaluation.random_seed")
        else:
            issues.append("INVALID_REGISTRATION_UNCERTAINTY_RANDOM_SEED")
    else:
        metrics["registration_uncertainty_random_seed"] = random_seed

    dimension = len(target_parameter_order)
    metrics["registration_uncertainty_covariance_dimension"] = dimension
    covariance_factor = None
    if mean_vector is None or covariance is None:
        if not source_missing and not source_issues:
            issues.append("REGISTRATION_UNCERTAINTY_SOURCE_MODEL_DID_NOT_BUILD_DISTRIBUTION")
    else:
        # Revalidate the assembled matrix before factorization. Individual source blocks
        # are checked by the builder; this guards numerical aggregation and serialization.
        try:
            import numpy as np
            covariance_array = np.asarray(covariance, dtype=float)
            if covariance_array.shape != (dimension, dimension) or not np.all(np.isfinite(covariance_array)):
                issues.append("REGISTRATION_ASSEMBLED_JOINT_COVARIANCE_MATRIX_INVALID_SHAPE_OR_VALUE")
            elif not np.allclose(covariance_array, covariance_array.T, rtol=1e-10, atol=1e-24):
                issues.append("REGISTRATION_ASSEMBLED_JOINT_COVARIANCE_MATRIX_NOT_SYMMETRIC")
            else:
                variances = np.diag(covariance_array)
                if np.any(variances < 0.0):
                    issues.append("REGISTRATION_ASSEMBLED_JOINT_COVARIANCE_MATRIX_NEGATIVE_VARIANCE")
                elif not np.any(variances > 0.0):
                    issues.append("REGISTRATION_ASSEMBLED_JOINT_COVARIANCE_MATRIX_ZERO_TOTAL_VARIANCE")
                else:
                    scales = np.sqrt(variances)
                    active = scales > 0.0
                    inactive = ~active
                    if np.any(inactive) and np.any(np.abs(covariance_array[inactive, :]) > 1e-24):
                        issues.append("REGISTRATION_ASSEMBLED_ZERO_VARIANCE_WITH_NONZERO_COVARIANCE")
                    else:
                        active_covariance = covariance_array[np.ix_(active, active)]
                        active_scales = scales[active]
                        correlation = active_covariance / np.outer(active_scales, active_scales)
                        correlation = 0.5 * (correlation + correlation.T)
                        eigenvalues, eigenvectors = np.linalg.eigh(correlation)
                        if float(eigenvalues.min()) < -1e-9:
                            issues.append("REGISTRATION_ASSEMBLED_COVARIANCE_NOT_POSITIVE_SEMIDEFINITE")
                        else:
                            eigenvalues = np.maximum(eigenvalues, 0.0)
                            active_factor = (
                                active_scales[:, None]
                                * eigenvectors
                                * np.sqrt(eigenvalues)[None, :]
                            )
                            covariance_factor = np.zeros((dimension, dimension), dtype=float)
                            covariance_factor[np.ix_(active, range(dimension))] = active_factor
        except ImportError:
            issues.append("NUMPY_REQUIRED_FOR_REGISTRATION_UNCERTAINTY_MONTE_CARLO")
        except (ValueError, np.linalg.LinAlgError):
            issues.append("REGISTRATION_ASSEMBLED_COVARIANCE_EIGENDECOMPOSITION_FAILED")

    if missing or issues:
        metrics["registration_uncertainty_evaluation_status"] = (
            "INVALID_REGISTRATION_UNCERTAINTY_EVALUATION" if issues
            else "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
        )
        return metrics, missing, sorted(set(issues))

    try:
        import numpy as np
        from scipy.stats import binom
    except ImportError:
        issues.append("SCIPY_REQUIRED_FOR_REGISTRATION_MONTE_CARLO_QUANTILE_CONFIDENCE")
        metrics["registration_uncertainty_evaluation_status"] = "INVALID_REGISTRATION_UNCERTAINTY_EVALUATION"
        return metrics, missing, issues

    # One-sided exact binomial order-statistic index: the selected sample order
    # statistic is an upper confidence bound for the requested distribution quantile.
    order_statistic = int(binom.ppf(
        quantile_confidence, sample_count, coverage_probability,
    )) + 1
    if order_statistic < 1 or order_statistic > sample_count:
        issues.append("REGISTRATION_UNCERTAINTY_MONTE_CARLO_SAMPLE_COUNT_INSUFFICIENT_FOR_QUANTILE_CONFIDENCE")
        metrics["registration_uncertainty_evaluation_status"] = "INVALID_REGISTRATION_UNCERTAINTY_EVALUATION"
        return metrics, missing, issues

    point_count = len(point_ids)
    local_nominal = np.asarray(local_points, dtype=float)
    portal_nominal = np.asarray(portal_points, dtype=float)
    transform_matrix = np.asarray(transform, dtype=float)
    rotation = transform_matrix[:3, :3]
    translation = transform_matrix[:3, 3]
    rng = np.random.default_rng(random_seed)
    maximum_residual_samples = np.empty(sample_count, dtype=float)
    sample_offset = 0
    chunk_size = 2000
    try:
        while sample_offset < sample_count:
            current_count = min(chunk_size, sample_count - sample_offset)
            standard_normal = rng.standard_normal((current_count, dimension))
            perturbations = np.asarray(mean_vector, dtype=float)[None, :] + standard_normal @ covariance_factor.T
            local_noise = perturbations[:, : 3 * point_count].reshape(current_count, point_count, 3)
            portal_start = 3 * point_count
            portal_noise = perturbations[:, portal_start : portal_start + 3 * point_count].reshape(
                current_count, point_count, 3
            )
            rotation_noise = perturbations[:, 6 * point_count : 6 * point_count + 3]
            translation_noise = perturbations[:, 6 * point_count + 3 : 6 * point_count + 6]
            local_samples = local_nominal[None, :, :] + local_noise
            mapped = np.einsum("ij,bnj->bni", rotation, local_samples) + translation[None, None, :]
            rotation_perturbation = _rotation_vectors_to_matrices(rotation_noise, np)
            mapped = np.einsum("bij,bnj->bni", rotation_perturbation, mapped)
            mapped += translation_noise[:, None, :]
            portal_samples = portal_nominal[None, :, :] + portal_noise
            residual_vectors = mapped - portal_samples
            point_norms = np.linalg.norm(residual_vectors, axis=2)
            maximum_residual_samples[sample_offset : sample_offset + current_count] = np.max(
                point_norms, axis=1
            )
            sample_offset += current_count
    except (FloatingPointError, ValueError, np.linalg.LinAlgError):
        issues.append("REGISTRATION_UNCERTAINTY_MONTE_CARLO_PROPAGATION_FAILED")
        metrics["registration_uncertainty_evaluation_status"] = "INVALID_REGISTRATION_UNCERTAINTY_EVALUATION"
        return metrics, missing, issues

    if not np.all(np.isfinite(maximum_residual_samples)):
        issues.append("NONFINITE_REGISTRATION_UNCERTAINTY_MONTE_CARLO_RESULT")
        metrics["registration_uncertainty_evaluation_status"] = "INVALID_REGISTRATION_UNCERTAINTY_EVALUATION"
        return metrics, missing, issues

    ordered = np.partition(maximum_residual_samples, order_statistic - 1)
    joint_upper_limit = float(ordered[order_statistic - 1])
    metrics.update({
        "registration_uncertainty_quantile_order_statistic": order_statistic,
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm": joint_upper_limit,
        "registration_uncertainty_sample_maximum_min_mm": float(np.min(maximum_residual_samples)),
        "registration_uncertainty_sample_maximum_median_mm": float(np.median(maximum_residual_samples)),
        "registration_uncertainty_sample_maximum_max_mm": float(np.max(maximum_residual_samples)),
        "registration_uncertainty_evaluation_status": "EVALUATED_REVIEW_REQUIRED",
    })
    return metrics, missing, issues

def verify_transform_registration(
    transform: Any, point_pairs: Any, tolerance_mm: Any,
    uncertainty_evaluation: Any = None,
) -> tuple[dict[str, Any], list[str], list[str]]:
    """Verify a rigid transform and guard acceptance with joint Monte Carlo residual coverage."""
    metrics = {
        "registration_status": "BLOCKED_MISSING_REGISTRATION_EVIDENCE",
        "registration_point_count": 0,
        "registration_max_residual_mm": None,
        "registration_rms_residual_mm": None,
        "registration_local_datum_spread_index": None,
        "registration_portal_datum_spread_index": None,
        "registration_local_datum_span_mm": None,
        "registration_portal_datum_span_mm": None,
        "registration_local_minimum_spacing_mm": None,
        "registration_portal_minimum_spacing_mm": None,
        "registration_tolerance_mm": None,
        "registration_uncertainty_evaluation_status": "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION",
        "registration_uncertainty_evaluation_method": None,
        "registration_uncertainty_distribution": None,
        "registration_uncertainty_model_reference": None,
        "registration_uncertainty_source_model_schema": None,
        "registration_uncertainty_source_model_sha256": None,
        "registration_uncertainty_review_authority": None,
        "registration_uncertainty_source_model_status": "BLOCKED_MISSING_SOURCE_MODEL",
        "registration_uncertainty_between_block_relationship": None,
        "registration_uncertainty_between_block_independence_evidence_reference": None,
        "registration_uncertainty_source_block_count": 0,
        "registration_uncertainty_source_parameter_count": 0,
        "registration_uncertainty_effect_count": 0,
        "registration_uncertainty_zero_uncertainty_target_count": 0,
        "registration_uncertainty_source_ids": [],
        "registration_uncertainty_source_blocks_summary": [],
        "registration_uncertainty_coverage_probability": None,
        "registration_uncertainty_coverage_scope": None,
        "registration_uncertainty_decision_rule": None,
        "registration_uncertainty_decision_rule_source_reference": None,
        "registration_uncertainty_sample_count": None,
        "registration_uncertainty_random_seed": None,
        "registration_uncertainty_quantile_confidence_level": None,
        "registration_uncertainty_quantile_order_statistic": None,
        "registration_uncertainty_covariance_dimension": None,
        "registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm": None,
        "registration_uncertainty_sample_maximum_min_mm": None,
        "registration_uncertainty_sample_maximum_median_mm": None,
        "registration_uncertainty_sample_maximum_max_mm": None,
        "registration_point_ids": [],
        "registration_point_evidence_references": [],
        "registration_point_local_evidence_references": [],
        "registration_point_portal_global_evidence_references": [],
        "registration_point_local_measurement_ids": [],
        "registration_point_portal_global_measurement_ids": [],
        "registration_point_local_measurement_id_sets": [],
        "registration_point_portal_global_measurement_id_sets": [],
        "registration_point_repeatability_covariance_candidates": [],
        "registration_repeatability_covariance_candidate_count": 0,
        "registration_repeatability_covariance_source_model_status": "NOT_AVAILABLE_SINGLE_OBSERVATIONS_OR_NO_REPEATABILITY_DATA",
        "registration_point_residuals_mm": [],
    }
    missing: list[str] = []
    issues: list[str] = []
    matrix_min, matrix_max, matrix_issues = transform_aabb_to_portal_frame([0.0, 0.0, 0.0], [0.0, 0.0, 0.0], transform)
    if matrix_issues or matrix_min is None or matrix_max is None:
        issues.extend(matrix_issues or ["INVALID_TRANSFORM_FOR_REGISTRATION"])
        metrics["registration_status"] = "INVALID_REGISTRATION_TRANSFORM"
        return metrics, missing, sorted(set(issues))
    tolerance_value = _finite_float(tolerance_mm)
    if tolerance_value is None or tolerance_value <= 0:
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
    point_evidence_references: list[str] = []
    point_local_evidence_references: list[str] = []
    point_portal_evidence_references: list[str] = []
    point_local_measurement_ids: list[str | None] = []
    point_portal_measurement_ids: list[str | None] = []
    point_local_measurement_id_sets: list[list[str]] = []
    point_portal_measurement_id_sets: list[list[str]] = []
    point_repeatability_covariance_candidates: list[dict[str, Any]] = []
    point_local_coordinate_estimators: list[str | None] = []
    point_portal_coordinate_estimators: list[str | None] = []
    point_local_estimator_evidence_references: list[str | None] = []
    point_portal_estimator_evidence_references: list[str | None] = []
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
        point_local_measurement_id_sets.append(pair.get("local_measurement_ids", []))
        point_portal_measurement_id_sets.append(pair.get("portal_global_measurement_ids", []))
        point_local_coordinate_estimators.append(pair.get("local_coordinate_estimator"))
        point_portal_coordinate_estimators.append(pair.get("portal_global_coordinate_estimator"))
        point_local_estimator_evidence_references.append(pair.get("local_coordinate_estimator_evidence_reference"))
        point_portal_estimator_evidence_references.append(pair.get("portal_global_coordinate_estimator_evidence_reference"))
        point_repeatability_covariance_candidates.append({
            "local": {
                "sample_covariance_mm2": pair.get("local_repeatability_sample_covariance_mm2"),
                "arithmetic_mean_covariance_mm2": pair.get("local_arithmetic_mean_covariance_mm2"),
                "correlation_matrix": pair.get("local_coordinate_correlation_matrix"),
                "source_model_eligibility": pair.get("local_covariance_source_model_eligibility"),
                "evidence_reference": pair.get("local_repeatability_covariance_evidence_reference"),
            },
            "portal_global": {
                "sample_covariance_mm2": pair.get("portal_global_repeatability_sample_covariance_mm2"),
                "arithmetic_mean_covariance_mm2": pair.get("portal_global_arithmetic_mean_covariance_mm2"),
                "correlation_matrix": pair.get("portal_global_coordinate_correlation_matrix"),
                "source_model_eligibility": pair.get("portal_global_covariance_source_model_eligibility"),
                "evidence_reference": pair.get("portal_global_repeatability_covariance_evidence_reference"),
            },
        })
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
    local_diagnostics = _point_set_diagnostics(local_points)
    portal_diagnostics = _point_set_diagnostics(portal_points)
    metrics.update({
        "registration_local_datum_spread_index": local_diagnostics["spread_index"],
        "registration_portal_datum_spread_index": portal_diagnostics["spread_index"],
        "registration_local_datum_span_mm": local_diagnostics["span_mm"],
        "registration_portal_datum_span_mm": portal_diagnostics["span_mm"],
        "registration_local_minimum_spacing_mm": local_diagnostics["minimum_spacing_mm"],
        "registration_portal_minimum_spacing_mm": portal_diagnostics["minimum_spacing_mm"],
    })
    metrics["registration_point_ids"] = point_ids
    metrics["registration_point_evidence_references"] = point_evidence_references
    metrics["registration_point_local_evidence_references"] = point_local_evidence_references
    metrics["registration_point_portal_global_evidence_references"] = point_portal_evidence_references
    metrics["registration_point_local_measurement_ids"] = point_local_measurement_ids
    metrics["registration_point_portal_global_measurement_ids"] = point_portal_measurement_ids
    metrics["registration_point_local_measurement_id_sets"] = point_local_measurement_id_sets
    metrics["registration_point_portal_global_measurement_id_sets"] = point_portal_measurement_id_sets
    metrics["registration_point_repeatability_covariance_candidates"] = point_repeatability_covariance_candidates
    repeatability_covariance_candidate_count = sum(
        candidate.get(frame, {}).get("arithmetic_mean_covariance_mm2") is not None
        for candidate in point_repeatability_covariance_candidates
        for frame in ("local", "portal_global")
    )
    metrics["registration_repeatability_covariance_candidate_count"] = repeatability_covariance_candidate_count
    metrics["registration_repeatability_covariance_source_model_status"] = (
        "CANDIDATES_AVAILABLE_NOT_PROMOTED_REQUIRES_CROSS_DATUM_AND_CROSS_FRAME_COVARIANCE_REVIEW"
        if repeatability_covariance_candidate_count
        else "NOT_AVAILABLE_SINGLE_OBSERVATIONS_OR_NO_REPEATABILITY_DATA"
    )
    if len(local_points) >= 3:
        local_spread = local_diagnostics["spread_index"]
        if local_spread is None:
            issues.append("LOCAL_REGISTRATION_POINT_SPREAD_NOT_COMPUTABLE")
        elif local_spread <= 64.0 * math.ulp(1.0):
            issues.append("LOCAL_REGISTRATION_POINTS_COLLINEAR")
    if len(portal_points) >= 3:
        portal_spread = portal_diagnostics["spread_index"]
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
    residuals, maximum, rms, residual_issue = _registration_residual_metrics(
        matrix, local_points, portal_points,
    )
    if residual_issue is not None:
        metrics["registration_status"] = "INVALID_REGISTRATION_EVIDENCE"
        issues.append(residual_issue)
        return metrics, missing, issues
    assert maximum is not None and rms is not None
    metrics["registration_max_residual_mm"] = maximum
    metrics["registration_rms_residual_mm"] = rms
    if len(point_pairs) < 4:
        paired_campaign_metrics, paired_campaign_missing, paired_campaign_issues = (
            _evaluate_optional_paired_cross_frame_repeatability_campaign(uncertainty_evaluation)
        )
        metrics.update(paired_campaign_metrics)
        missing.extend(paired_campaign_missing)
        issues.extend(paired_campaign_issues)
        metrics["registration_uncertainty_evaluation_status"] = (
            "NOT_EVALUATED_INSUFFICIENT_REGISTRATION_REDUNDANCY"
        )
        uncertainty_missing, uncertainty_issues = [], []
    else:
        uncertainty_metrics, uncertainty_missing, uncertainty_issues = (
            validate_registration_residual_uncertainty_evaluation(
                uncertainty_evaluation,
                point_ids,
                local_points,
                portal_points,
                transform,
            )
        )
        metrics.update(uncertainty_metrics)
    missing.extend(uncertainty_missing)
    issues.extend(uncertainty_issues)
    metrics["registration_point_residuals_mm"] = [
        {
            "point_id": point_id,
            "evidence_reference": evidence_reference,
            "local_evidence_reference": local_evidence_reference,
            "portal_global_evidence_reference": portal_evidence_reference,
            "local_measurement_id": local_measurement_id,
            "portal_global_measurement_id": portal_measurement_id,
            "local_measurement_ids": local_measurement_id_set,
            "portal_global_measurement_ids": portal_measurement_id_set,
            "local_coordinate_estimator": local_coordinate_estimator,
            "portal_global_coordinate_estimator": portal_coordinate_estimator,
            "local_coordinate_estimator_evidence_reference": local_estimator_evidence_reference,
            "portal_global_coordinate_estimator_evidence_reference": portal_estimator_evidence_reference,
            "repeatability_covariance_candidates": repeatability_covariance_candidate,
            "local_estimated_uncertainty_mm": local_uncertainty,
            "portal_global_estimated_uncertainty_mm": portal_uncertainty,
            "local_uncertainty_type": local_uncertainty_type,
            "portal_global_uncertainty_type": portal_uncertainty_type,
            "local_uncertainty_coverage_factor": local_coverage_factor,
            "portal_global_uncertainty_coverage_factor": portal_coverage_factor,
            "residual_mm": residual,
        }
        for (
            point_id, evidence_reference, local_evidence_reference,
            portal_evidence_reference, local_measurement_id, portal_measurement_id,
            local_measurement_id_set, portal_measurement_id_set,
            local_coordinate_estimator, portal_coordinate_estimator,
            local_estimator_evidence_reference, portal_estimator_evidence_reference,
            repeatability_covariance_candidate,
            local_uncertainty, portal_uncertainty, local_uncertainty_type,
            portal_uncertainty_type, local_coverage_factor, portal_coverage_factor, residual,
        ) in zip(
            point_ids, point_evidence_references, point_local_evidence_references,
            point_portal_evidence_references, point_local_measurement_ids,
            point_portal_measurement_ids, point_local_measurement_id_sets,
            point_portal_measurement_id_sets, point_local_coordinate_estimators,
            point_portal_coordinate_estimators, point_local_estimator_evidence_references,
            point_portal_estimator_evidence_references, point_repeatability_covariance_candidates,
            point_local_uncertainties, point_portal_uncertainties,
            point_local_uncertainty_types, point_portal_uncertainty_types,
            point_local_coverage_factors, point_portal_coverage_factors, residuals,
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
    elif metrics["registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"] > float(tolerance_mm):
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
        _validate_text_field(
            region.get(field), f"{label}.{field}",
            f"{label.upper()}_{field.upper()}_NOT_A_STRING", missing, issues,
        )
    authority = region.get("geometry_authority")
    if authority is None or (isinstance(authority, str) and authority in ("", "NOT_VERIFIED")):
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
    if registration_tolerance is not None:
        tolerance_value = _finite_float(registration_tolerance)
        if tolerance_value is None or tolerance_value <= 0:
            issues.append(f"{label.upper()}_INVALID_REGISTRATION_TOLERANCE_MM")
    registration_evidence = region.get("registration_evidence_reference")
    registration_authority = region.get("registration_authority")
    registration_uncertainty_evaluation = region.get("registration_residual_uncertainty_evaluation")
    batch_inputs = region.get("registration_measurement_batch_inputs")
    if batch_inputs is not None and not isinstance(batch_inputs, dict):
        issues.append(f"{label.upper()}_REGISTRATION_MEASUREMENT_BATCH_INPUTS_NOT_AN_OBJECT")
    frame_info["transform_reference"] = _text_or_none(transform_reference)
    frame_info["transform_authority"] = _text_or_none(transform_authority)
    frame_info["registration_evidence_reference"] = _text_or_none(registration_evidence)
    frame_info["registration_authority"] = _text_or_none(registration_authority)
    frame_info["registration_tolerance_source_reference"] = _text_or_none(registration_tolerance_source)
    for field, value in (
        ("transform_reference", transform_reference),
        ("registration_evidence_reference", registration_evidence),
        ("registration_tolerance_source_reference", registration_tolerance_source),
    ):
        if value is not None and not isinstance(value, str):
            issues.append(f"{label.upper()}_{field.upper()}_NOT_A_STRING")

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
        if transform_authority is None or (isinstance(transform_authority, str) and transform_authority in ("", "NOT_VERIFIED")):
            missing.append(f"{label}.transform_authority")
        elif not isinstance(transform_authority, str) or transform_authority not in VERIFIED_AUTHORITIES:
            issues.append(f"{label.upper()}_TRANSFORM_AUTHORITY_NOT_VERIFIED")
        if not is_filled(registration_evidence):
            missing.append(f"{label}.registration_evidence_reference")
        if registration_authority is None or (isinstance(registration_authority, str) and registration_authority in ("", "NOT_VERIFIED")):
            missing.append(f"{label}.registration_authority")
        elif not isinstance(registration_authority, str) or registration_authority not in VERIFIED_AUTHORITIES:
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
        if registration_point_pairs is not None and not isinstance(registration_point_pairs, list):
            issues.append(f"{label.upper()}_REGISTRATION_POINT_PAIRS_NOT_A_LIST")
            issues.append(f"{label.upper()}_MANUAL_REGISTRATION_POINT_PAIRS_NOT_QUALITY_AUDITED")
        elif registration_point_pairs:
            manual_local_points: list[list[float]] = []
            manual_portal_points: list[list[float]] = []
            manual_ids: list[str] = []
            for pair_index, pair in enumerate(registration_point_pairs):
                if not isinstance(pair, dict):
                    issues.append(f"{label.upper()}_INVALID_REGISTRATION_POINT_PAIR_{pair_index}")
                    continue
                point_id = pair.get("point_id")
                local_point = _point3(pair.get("local_xyz_mm"))
                portal_point = _point3(pair.get("portal_global_xyz_mm"))
                if not isinstance(point_id, str) or not point_id.strip() or local_point is None or portal_point is None:
                    issues.append(f"{label.upper()}_INVALID_REGISTRATION_POINT_PAIR_{pair_index}")
                    continue
                manual_ids.append(point_id.strip())
                manual_local_points.append(local_point)
                manual_portal_points.append(portal_point)
            if len(set(manual_ids)) != len(manual_ids):
                issues.append(f"{label.upper()}_DUPLICATE_REGISTRATION_POINT_IDS")
            if len({tuple(point) for point in manual_local_points}) != len(manual_local_points):
                issues.append(f"{label.upper()}_DUPLICATE_LOCAL_REGISTRATION_COORDINATES")
            if len({tuple(point) for point in manual_portal_points}) != len(manual_portal_points):
                issues.append(f"{label.upper()}_DUPLICATE_PORTAL_REGISTRATION_COORDINATES")
            if len(manual_local_points) >= 3 and not _has_non_collinear_triplet(manual_local_points):
                issues.append(f"{label.upper()}_LOCAL_REGISTRATION_POINTS_COLLINEAR")
            if len(manual_portal_points) >= 3 and not _has_non_collinear_triplet(manual_portal_points):
                issues.append(f"{label.upper()}_PORTAL_REGISTRATION_POINTS_COLLINEAR")
            issues.append(f"{label.upper()}_MANUAL_REGISTRATION_POINT_PAIRS_NOT_QUALITY_AUDITED")
        if (
            is_filled(transform) and not transform_validation_issues
            and quality_pairs and not quality_missing and not quality_issues
        ):
            uncertainty_evaluation_for_audit = registration_uncertainty_evaluation
            auto_repeatability_candidate = quality_metrics.get("joint_datum_repeatability_component_candidate")
            if auto_repeatability_candidate is not None:
                uncertainty_evaluation_for_audit = dict(registration_uncertainty_evaluation) if isinstance(registration_uncertainty_evaluation, dict) else {}
                uncertainty_evaluation_for_audit["cross_frame_repeatability_context"] = {
                    "local_component_ids": quality_metrics.get("local_repeatability_component_ids", []),
                    "portal_global_component_ids": quality_metrics.get("portal_global_repeatability_component_ids", []),
                    "local_context": quality_metrics.get("local_repeatability_context"),
                    "portal_global_context": quality_metrics.get("portal_global_repeatability_context"),
                    "shared_contexts": quality_metrics.get("shared_repeatability_contexts", []),
                }
                supplied_repeatability_candidate = uncertainty_evaluation_for_audit.get("joint_datum_repeatability_candidate")
                if isinstance(supplied_repeatability_candidate, dict):
                    combined_ids = sorted(set(auto_repeatability_candidate["repeatability_component_ids"]) | {
                        item.strip() for item in supplied_repeatability_candidate.get("repeatability_component_ids", [])
                        if isinstance(item, str) and item.strip()
                    })
                    auto_repeatability_candidate = {
                        **supplied_repeatability_candidate,
                        "campaign_id": f"{supplied_repeatability_candidate.get('campaign_id')}+{auto_repeatability_candidate['campaign_id']}",
                        "repeatability_component_ids": combined_ids,
                        "component_scope_evidence_reference": ";".join(sorted({
                            item for item in (
                                supplied_repeatability_candidate.get("component_scope_evidence_reference"),
                                auto_repeatability_candidate.get("component_scope_evidence_reference"),
                            ) if isinstance(item, str) and item.strip()
                        })),
                    }
                uncertainty_evaluation_for_audit["joint_datum_repeatability_candidate"] = auto_repeatability_candidate
            registration_metrics, registration_missing, registration_issues = verify_transform_registration(
                transform, quality_pairs, registration_tolerance,
                uncertainty_evaluation_for_audit,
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
                **{
                    key: value for key, value in empty_frame_info().items()
                    if key.startswith("registration_uncertainty_")
                },
                "registration_uncertainty_evaluation_status": (
                    "INVALID_REGISTRATION_TRANSFORM" if transform_validation_issues
                    else "BLOCKED_MISSING_REGISTRATION_UNCERTAINTY_EVALUATION"
                ),
                "registration_uncertainty_source_model_status": (
                    "INVALID_SOURCE_MODEL" if transform_validation_issues
                    else "BLOCKED_MISSING_SOURCE_MODEL"
                ),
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
            and isinstance(transform_authority, str)
            and transform_authority in VERIFIED_AUTHORITIES
            and is_filled(registration_evidence)
            and isinstance(registration_authority, str)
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
    numerical_issues: list[str] = []
    derived_geometry_nonfinite = not all(
        math.isfinite(value) for value in (*axis_gaps, clearance, *intersection_lengths)
    )
    if derived_geometry_nonfinite:
        numerical_issues.append("AABB_DERIVED_GEOMETRY_NONFINITE")
        relation = "AABB_NUMERIC_OVERFLOW_BLOCKED"
    elif all(length > 0.0 for length in intersection_lengths):
        relation = "AABB_OVERLAP"
    elif clearance <= 1e-9:
        relation = "AABB_TOUCH_OR_ZERO_CLEARANCE"
    else:
        relation = "AABB_SEPARATED"
    overlap_volume: float | None = None
    if not derived_geometry_nonfinite:
        volume = math.prod(max(0.0, length) for length in intersection_lengths)
        if math.isfinite(volume):
            overlap_volume = volume
        else:
            # Volume is a descriptive metric only; its overflow does not change the AABB relation.
            numerical_issues.append("AABB_OVERLAP_VOLUME_NONFINITE_OVERFLOW")
    return {
        "axis_separation_xyz_mm": axis_gaps,
        "minimum_aabb_separation_mm": clearance if math.isfinite(clearance) else None,
        "relation": relation,
        "intersection_extent_xyz_mm": intersection_lengths if all(math.isfinite(v) for v in intersection_lengths) else None,
        "aabb_overlap_volume_mm3": overlap_volume,
        "numerical_issues": numerical_issues,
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
        check.get("reviewer"), "reviewer", "REVIEWER_NOT_A_STRING", missing, issues,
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
    if not isinstance(evidence, list):
        issues.append("EVIDENCE_REFERENCES_NOT_A_LIST")
    elif not evidence:
        missing.append("evidence_references")
    elif any(not isinstance(item, str) or not item.strip() for item in evidence):
        issues.append("EMPTY_OR_INVALID_EVIDENCE_REFERENCE")
    if declared == "NOT_APPLICABLE":
        reason = check.get("not_applicable_reason")
        if reason is not None and not isinstance(reason, str):
            issues.append("NOT_APPLICABLE_REASON_NOT_A_STRING")
        elif not isinstance(reason, str) or not reason.strip():
            issues.append("NOT_APPLICABLE_REASON_MISSING")
        result = "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT" if issues else ("BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE" if missing else "NOT_APPLICABLE_JUSTIFIED")
        return {
            "location": location,
            "criterion_id": _text_or_none(check.get("criterion_id")),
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
    required_value = _finite_float(required) if required is not None else None
    requirement_source = check.get("requirement_source_reference")
    if required is not None:
        if required_value is None or required_value < 0:
            issues.append("INVALID_REQUIRED_CLEARANCE_MM")
        _validate_text_field(
            requirement_source, "requirement_source_reference",
            "REQUIREMENT_SOURCE_REFERENCE_NOT_A_STRING", missing, issues,
        )
    metrics = None
    result = "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    if issues:
        result = "INVALID_OR_UNVERIFIED_GEOMETRY_INPUT"
    elif missing:
        result = "BLOCKED_INCOMPLETE_GEOMETRY_EVIDENCE"
    elif access_min is not None and access_max is not None and obstacle_min is not None and obstacle_max is not None:
        metrics = aabb_clearance(access_min, access_max, obstacle_min, obstacle_max)
        numerical_issues = metrics.get("numerical_issues", [])
        derived_issues = [
            item for item in numerical_issues
            if item == "AABB_DERIVED_GEOMETRY_NONFINITE"
        ]
        if derived_issues:
            issues.extend(derived_issues)
            metrics = None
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
        "declared_review_status": declared if isinstance(declared, str) else None,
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
            "The audit propagates a declared joint multivariate-normal mean/covariance model through the nonlinear rigid-transform residual model by Monte Carlo; the model must include local/global point errors and all six rigid-transform perturbations, with justified cross-correlations.",
            "Repeated-observation arithmetic means require an explicit evidence-backed estimator declaration and a single fixed repeatability group per datum. Per-point S and S/n matrices are exported only as candidates; they are not inserted as independent source blocks because cross-datum and local/global common-source covariance must be established separately.",
            "The audit checks covariance symmetry, positive semidefiniteness, parameter ordering and numerical propagation, but does not independently establish the physical validity of the covariance, corrections, distributional assumption, source evidence or reviewer authority.",
            "Registration acceptance compares the nominal maximum residual and a one-sided finite-sample upper confidence bound for the requested quantile of the joint maximum residual distribution against the sourced tolerance; coverage and confidence levels must be justified for the intended false-acceptance risk.",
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
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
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
            "access_registration_uncertainty_distribution",
            "access_registration_uncertainty_model_reference",
            "access_registration_uncertainty_source_model_schema",
            "access_registration_uncertainty_source_model_sha256",
            "access_registration_uncertainty_review_authority",
            "access_registration_uncertainty_source_model_status",
            "access_registration_uncertainty_between_block_relationship",
            "access_registration_uncertainty_between_block_independence_evidence_reference",
            "access_registration_uncertainty_source_block_count",
            "access_registration_uncertainty_source_parameter_count",
            "access_registration_uncertainty_effect_count",
            "access_registration_uncertainty_zero_uncertainty_target_count",
            "access_registration_uncertainty_source_ids",
            "access_registration_uncertainty_source_blocks_summary",
            "access_registration_systematic_source_register_status", "access_registration_systematic_source_register_sha256",
            "access_registration_systematic_source_register_category_statuses",
            "access_registration_systematic_source_register_effect_count", "access_registration_systematic_source_register_physical_source_count",
            "access_registration_systematic_source_register_correction_parameter_mapping_count",
            "access_registration_systematic_source_register_correction_event_count",
            "access_registration_systematic_correction_mean_link_status", "access_registration_systematic_correction_mean_link_count",
            "access_registration_systematic_correction_mean_event_count",
            "access_registration_systematic_correction_mean_applied_record_count",
            "access_registration_systematic_correction_mean_record_reuse_count",
            "access_registration_systematic_correction_mean_links",
            "access_registration_systematic_unlinked_nonzero_mean_count",
            "access_registration_systematic_source_register_registered_block_ids",
            "access_registration_systematic_source_register_excluded_block_ids",
            "access_registration_uncertainty_evidence_batch_status", "access_registration_uncertainty_evidence_batch_sha256",
            "access_registration_uncertainty_evidence_source_model_sha256",
            "access_registration_uncertainty_evidence_record_count", "access_registration_uncertainty_evidence_normalized_record_count",
            "access_registration_uncertainty_evidence_expanded_conversion_count", "access_registration_uncertainty_evidence_bound_conversion_count",
            "access_registration_uncertainty_normalized_evidence_records",
            "access_registration_uncertainty_mean_evidence_record_count",
            "access_registration_uncertainty_mean_evidence_normalized_record_count",
            "access_registration_uncertainty_zero_mean_evidence_count",
            "access_registration_uncertainty_nonzero_mean_evidence_count",
            "access_registration_uncertainty_normalized_mean_evidence_records",
            "access_registration_uncertainty_evidence_covariance_record_count", "access_registration_uncertainty_evidence_normalized_covariance_record_count",
            "access_registration_uncertainty_evidence_zero_covariance_count", "access_registration_uncertainty_evidence_nonzero_covariance_count",
            "access_registration_uncertainty_normalized_covariance_records",
            "access_registration_uncertainty_sensitivity_evidence_record_count", "access_registration_uncertainty_normalized_sensitivity_evidence_record_count",
            "access_registration_uncertainty_zero_sensitivity_evidence_count", "access_registration_uncertainty_nonzero_sensitivity_evidence_count",
            "access_registration_uncertainty_normalized_sensitivity_evidence_records",
            "access_registration_uncertainty_coverage_probability",
            "access_registration_uncertainty_coverage_scope",
            "access_registration_uncertainty_decision_rule",
            "access_registration_uncertainty_decision_rule_source_reference",
            "access_registration_uncertainty_sample_count",
            "access_registration_uncertainty_random_seed",
            "access_registration_uncertainty_quantile_confidence_level",
            "access_registration_uncertainty_quantile_order_statistic",
            "access_registration_uncertainty_covariance_dimension",
            "access_registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm",
            "access_registration_uncertainty_sample_maximum_min_mm",
            "access_registration_uncertainty_sample_maximum_median_mm",
            "access_registration_uncertainty_sample_maximum_max_mm",
            "access_registration_local_datum_spread_index",
            "access_registration_portal_datum_spread_index",
            "access_registration_local_datum_span_mm",
            "access_registration_portal_datum_span_mm",
            "access_registration_local_minimum_spacing_mm",
            "access_registration_portal_minimum_spacing_mm",
            "access_registration_point_ids", "access_registration_point_evidence_references",
            "access_registration_point_local_evidence_references",
            "access_registration_point_portal_global_evidence_references",
            "access_registration_point_local_measurement_ids",
            "access_registration_point_portal_global_measurement_ids",
            "access_registration_point_local_measurement_id_sets",
            "access_registration_point_portal_global_measurement_id_sets",
            "access_registration_cross_frame_repeatability_status",
            "access_registration_cross_frame_repeatability_assessment_count",
            "access_registration_cross_frame_repeatability_source_model_sha256",
            "access_registration_cross_frame_repeatability_relationship_counts",
            "access_registration_cross_frame_repeatability_shared_context_count",
            "access_registration_cross_frame_repeatability_shared_contexts",
            "access_registration_cross_frame_repeatability_same_component_count",
            "access_registration_cross_frame_repeatability_correlated_component_pair_count",
            "access_registration_cross_frame_repeatability_independent_component_pair_count",
            "access_registration_cross_frame_repeatability_unresolved_component_pair_count",
            "access_registration_cross_frame_repeatability_assessment_summaries",
            "access_registration_paired_cross_frame_repeatability_status",
            "access_registration_paired_cross_frame_repeatability_campaign_id",
            "access_registration_paired_cross_frame_repeatability_pairing_method",
            "access_registration_paired_cross_frame_repeatability_approved_protocol_reference",
            "access_registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference",
            "access_registration_paired_cross_frame_repeatability_pairing_evidence_reference",
            "access_registration_paired_cross_frame_repeatability_independence_evidence_reference",
            "access_registration_paired_cross_frame_repeatability_protocol_approved_by",
            "access_registration_paired_cross_frame_repeatability_protocol_approved_at",
            "access_registration_paired_cross_frame_repeatability_first_acquisition_started_at",
            "access_registration_paired_cross_frame_repeatability_pair_count",
            "access_registration_paired_cross_frame_repeatability_covariance_rank",
            "access_registration_paired_cross_frame_repeatability_covariance_rank_upper_bound",
            "access_registration_paired_cross_frame_repeatability_covariance_rank_deficiency",
            "access_registration_paired_cross_frame_repeatability_covariance_rank_review_status",
            "access_registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank",
            "access_registration_paired_cross_frame_repeatability_covariance_condition_number",
            "access_registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2",
            "access_registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2",
            "access_registration_paired_cross_frame_repeatability_shared_component_ids",
            "access_registration_paired_cross_frame_repeatability_cross_covariance_mm2",
            "access_registration_paired_cross_frame_repeatability_stationarity_diagnostic_status",
            "access_registration_paired_cross_frame_repeatability_trend_diagnostics",
            "access_registration_paired_cross_frame_repeatability_loo_sensitivity_status",
            "access_registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change",
            "access_registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id",
            "access_registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change",
            "access_registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id",
            "access_registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count",
            "access_registration_paired_cross_frame_repeatability_sample_count_sensitivity_status",
            "access_registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank",
            "access_registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change",
            "access_registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change",
            "access_registration_paired_cross_frame_repeatability_bootstrap_status",
            "access_registration_paired_cross_frame_repeatability_bootstrap_replicate_count",
            "access_registration_paired_cross_frame_repeatability_bootstrap_confidence_level",
            "access_registration_paired_cross_frame_repeatability_bootstrap_diagnostics",
            "access_registration_paired_cross_frame_repeatability_acquisition_context_status",
            "access_registration_paired_cross_frame_repeatability_acquisition_context_diagnostics",
            "access_registration_paired_cross_frame_repeatability_combined_context_covariance_status",
            "access_registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change",
            "access_registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change",
            "access_registration_paired_cross_frame_repeatability_residual_diagnostics_status",
            "access_registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status",
            "access_registration_paired_cross_frame_repeatability_residual_nonlinearity_status",
            "access_registration_paired_cross_frame_repeatability_residual_interaction_status",
            "access_registration_paired_cross_frame_repeatability_blocked_holdout_status",
            "access_registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count",
            "access_registration_paired_cross_frame_repeatability_blocked_holdout_pair_count",
            "access_registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm",
            "access_registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline",
            "access_registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_status",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_fold_count",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_regime_status",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_huber_status",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_ransac_status",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count",
            "access_registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm",
            "access_registration_paired_cross_frame_repeatability_pair_influence_status",
            "access_registration_paired_cross_frame_repeatability_pair_influence_available_omission_count",
            "access_registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage",
            "access_registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id",
            "access_registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id",
            "access_registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id",
            "access_registration_paired_cross_frame_repeatability_robust_regression_status",
            "access_registration_paired_cross_frame_repeatability_huber_status",
            "access_registration_paired_cross_frame_repeatability_huber_downweighted_pair_count",
            "access_registration_paired_cross_frame_repeatability_huber_minimum_pair_weight",
            "access_registration_paired_cross_frame_repeatability_huber_relative_coefficient_change",
            "access_registration_paired_cross_frame_repeatability_ransac_status",
            "access_registration_paired_cross_frame_repeatability_ransac_consensus_pair_count",
            "access_registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids",
            "access_registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change",
            "access_registration_paired_cross_frame_repeatability_change_point_status",
            "access_registration_paired_cross_frame_repeatability_change_point_diagnostics",
            "access_registration_paired_cross_frame_repeatability_sequential_dependence_status",
            "access_registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics",
            "access_registration_repeatability_component_accounting_status",
            "access_registration_repeatability_component_campaign_id",
            "access_registration_repeatability_component_candidate_use",
            "access_registration_repeatability_component_count",
            "access_registration_repeatability_component_ids",
            "access_registration_repeatability_component_scope_evidence_reference",
            "access_registration_repeatability_component_source_model_count",
            "access_registration_repeatability_component_overlap_count",
            "access_registration_repeatability_component_overlap_ids",
            "access_registration_repeatability_component_duplicate_source_count",
            "access_registration_repeatability_component_duplicate_source_ids",
            "access_registration_repeatability_component_promoted_source_block_id",
            "access_registration_point_repeatability_covariance_candidates",
            "access_registration_repeatability_covariance_candidate_count",
            "access_registration_repeatability_covariance_source_model_status",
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
            "obstruction_registration_uncertainty_distribution",
            "obstruction_registration_uncertainty_model_reference",
            "obstruction_registration_uncertainty_source_model_schema",
            "obstruction_registration_uncertainty_source_model_sha256",
            "obstruction_registration_uncertainty_review_authority",
            "obstruction_registration_uncertainty_source_model_status",
            "obstruction_registration_uncertainty_between_block_relationship",
            "obstruction_registration_uncertainty_between_block_independence_evidence_reference",
            "obstruction_registration_uncertainty_source_block_count",
            "obstruction_registration_uncertainty_source_parameter_count",
            "obstruction_registration_uncertainty_effect_count",
            "obstruction_registration_uncertainty_zero_uncertainty_target_count",
            "obstruction_registration_uncertainty_source_ids",
            "obstruction_registration_uncertainty_source_blocks_summary",
            "obstruction_registration_systematic_source_register_status", "obstruction_registration_systematic_source_register_sha256",
            "obstruction_registration_systematic_source_register_category_statuses",
            "obstruction_registration_systematic_source_register_effect_count", "obstruction_registration_systematic_source_register_physical_source_count",
            "obstruction_registration_systematic_source_register_correction_parameter_mapping_count",
            "obstruction_registration_systematic_source_register_correction_event_count",
            "obstruction_registration_systematic_correction_mean_link_status", "obstruction_registration_systematic_correction_mean_link_count",
            "obstruction_registration_systematic_correction_mean_event_count",
            "obstruction_registration_systematic_correction_mean_applied_record_count",
            "obstruction_registration_systematic_correction_mean_record_reuse_count",
            "obstruction_registration_systematic_correction_mean_links",
            "obstruction_registration_systematic_unlinked_nonzero_mean_count",
            "obstruction_registration_systematic_source_register_registered_block_ids",
            "obstruction_registration_systematic_source_register_excluded_block_ids",
            "obstruction_registration_uncertainty_evidence_batch_status", "obstruction_registration_uncertainty_evidence_batch_sha256",
            "obstruction_registration_uncertainty_evidence_source_model_sha256",
            "obstruction_registration_uncertainty_evidence_record_count", "obstruction_registration_uncertainty_evidence_normalized_record_count",
            "obstruction_registration_uncertainty_evidence_expanded_conversion_count", "obstruction_registration_uncertainty_evidence_bound_conversion_count",
            "obstruction_registration_uncertainty_normalized_evidence_records",
            "obstruction_registration_uncertainty_mean_evidence_record_count",
            "obstruction_registration_uncertainty_mean_evidence_normalized_record_count",
            "obstruction_registration_uncertainty_zero_mean_evidence_count",
            "obstruction_registration_uncertainty_nonzero_mean_evidence_count",
            "obstruction_registration_uncertainty_normalized_mean_evidence_records",
            "obstruction_registration_uncertainty_evidence_covariance_record_count", "obstruction_registration_uncertainty_evidence_normalized_covariance_record_count",
            "obstruction_registration_uncertainty_evidence_zero_covariance_count", "obstruction_registration_uncertainty_evidence_nonzero_covariance_count",
            "obstruction_registration_uncertainty_normalized_covariance_records",
            "obstruction_registration_uncertainty_sensitivity_evidence_record_count", "obstruction_registration_uncertainty_normalized_sensitivity_evidence_record_count",
            "obstruction_registration_uncertainty_zero_sensitivity_evidence_count", "obstruction_registration_uncertainty_nonzero_sensitivity_evidence_count",
            "obstruction_registration_uncertainty_normalized_sensitivity_evidence_records",
            "obstruction_registration_uncertainty_coverage_probability",
            "obstruction_registration_uncertainty_coverage_scope",
            "obstruction_registration_uncertainty_decision_rule",
            "obstruction_registration_uncertainty_decision_rule_source_reference",
            "obstruction_registration_uncertainty_sample_count",
            "obstruction_registration_uncertainty_random_seed",
            "obstruction_registration_uncertainty_quantile_confidence_level",
            "obstruction_registration_uncertainty_quantile_order_statistic",
            "obstruction_registration_uncertainty_covariance_dimension",
            "obstruction_registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm",
            "obstruction_registration_uncertainty_sample_maximum_min_mm",
            "obstruction_registration_uncertainty_sample_maximum_median_mm",
            "obstruction_registration_uncertainty_sample_maximum_max_mm",
            "obstruction_registration_local_datum_spread_index",
            "obstruction_registration_portal_datum_spread_index",
            "obstruction_registration_local_datum_span_mm",
            "obstruction_registration_portal_datum_span_mm",
            "obstruction_registration_local_minimum_spacing_mm",
            "obstruction_registration_portal_minimum_spacing_mm",
            "obstruction_registration_point_ids", "obstruction_registration_point_evidence_references",
            "obstruction_registration_point_local_evidence_references",
            "obstruction_registration_point_portal_global_evidence_references",
            "obstruction_registration_point_local_measurement_ids",
            "obstruction_registration_point_portal_global_measurement_ids",
            "obstruction_registration_point_local_measurement_id_sets",
            "obstruction_registration_point_portal_global_measurement_id_sets",
            "obstruction_registration_cross_frame_repeatability_status",
            "obstruction_registration_cross_frame_repeatability_assessment_count",
            "obstruction_registration_cross_frame_repeatability_source_model_sha256",
            "obstruction_registration_cross_frame_repeatability_relationship_counts",
            "obstruction_registration_cross_frame_repeatability_shared_context_count",
            "obstruction_registration_cross_frame_repeatability_shared_contexts",
            "obstruction_registration_cross_frame_repeatability_same_component_count",
            "obstruction_registration_cross_frame_repeatability_correlated_component_pair_count",
            "obstruction_registration_cross_frame_repeatability_independent_component_pair_count",
            "obstruction_registration_cross_frame_repeatability_unresolved_component_pair_count",
            "obstruction_registration_cross_frame_repeatability_assessment_summaries",
            "obstruction_registration_paired_cross_frame_repeatability_status",
            "obstruction_registration_paired_cross_frame_repeatability_campaign_id",
            "obstruction_registration_paired_cross_frame_repeatability_pairing_method",
            "obstruction_registration_paired_cross_frame_repeatability_approved_protocol_reference",
            "obstruction_registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference",
            "obstruction_registration_paired_cross_frame_repeatability_pairing_evidence_reference",
            "obstruction_registration_paired_cross_frame_repeatability_independence_evidence_reference",
            "obstruction_registration_paired_cross_frame_repeatability_protocol_approved_by",
            "obstruction_registration_paired_cross_frame_repeatability_protocol_approved_at",
            "obstruction_registration_paired_cross_frame_repeatability_first_acquisition_started_at",
            "obstruction_registration_paired_cross_frame_repeatability_pair_count",
            "obstruction_registration_paired_cross_frame_repeatability_covariance_rank",
            "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_upper_bound",
            "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_deficiency",
            "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_review_status",
            "obstruction_registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank",
            "obstruction_registration_paired_cross_frame_repeatability_covariance_condition_number",
            "obstruction_registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2",
            "obstruction_registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2",
            "obstruction_registration_paired_cross_frame_repeatability_shared_component_ids",
            "obstruction_registration_paired_cross_frame_repeatability_cross_covariance_mm2",
            "obstruction_registration_paired_cross_frame_repeatability_stationarity_diagnostic_status",
            "obstruction_registration_paired_cross_frame_repeatability_trend_diagnostics",
            "obstruction_registration_paired_cross_frame_repeatability_loo_sensitivity_status",
            "obstruction_registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change",
            "obstruction_registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id",
            "obstruction_registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change",
            "obstruction_registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id",
            "obstruction_registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count",
            "obstruction_registration_paired_cross_frame_repeatability_sample_count_sensitivity_status",
            "obstruction_registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank",
            "obstruction_registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change",
            "obstruction_registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change",
            "obstruction_registration_paired_cross_frame_repeatability_bootstrap_status",
            "obstruction_registration_paired_cross_frame_repeatability_bootstrap_replicate_count",
            "obstruction_registration_paired_cross_frame_repeatability_bootstrap_confidence_level",
            "obstruction_registration_paired_cross_frame_repeatability_bootstrap_diagnostics",
            "obstruction_registration_paired_cross_frame_repeatability_acquisition_context_status",
            "obstruction_registration_paired_cross_frame_repeatability_acquisition_context_diagnostics",
            "obstruction_registration_paired_cross_frame_repeatability_combined_context_covariance_status",
            "obstruction_registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change",
            "obstruction_registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change",
            "obstruction_registration_paired_cross_frame_repeatability_residual_diagnostics_status",
            "obstruction_registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status",
            "obstruction_registration_paired_cross_frame_repeatability_residual_nonlinearity_status",
            "obstruction_registration_paired_cross_frame_repeatability_residual_interaction_status",
            "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_status",
            "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count",
            "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_pair_count",
            "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm",
            "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline",
            "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_status",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_fold_count",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_regime_status",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_huber_status",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_ransac_status",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count",
            "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm",
            "obstruction_registration_paired_cross_frame_repeatability_pair_influence_status",
            "obstruction_registration_paired_cross_frame_repeatability_pair_influence_available_omission_count",
            "obstruction_registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage",
            "obstruction_registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id",
            "obstruction_registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id",
            "obstruction_registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id",
            "obstruction_registration_paired_cross_frame_repeatability_robust_regression_status",
            "obstruction_registration_paired_cross_frame_repeatability_huber_status",
            "obstruction_registration_paired_cross_frame_repeatability_huber_downweighted_pair_count",
            "obstruction_registration_paired_cross_frame_repeatability_huber_minimum_pair_weight",
            "obstruction_registration_paired_cross_frame_repeatability_huber_relative_coefficient_change",
            "obstruction_registration_paired_cross_frame_repeatability_ransac_status",
            "obstruction_registration_paired_cross_frame_repeatability_ransac_consensus_pair_count",
            "obstruction_registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids",
            "obstruction_registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change",
            "obstruction_registration_paired_cross_frame_repeatability_change_point_status",
            "obstruction_registration_paired_cross_frame_repeatability_change_point_diagnostics",
            "obstruction_registration_paired_cross_frame_repeatability_sequential_dependence_status",
            "obstruction_registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics",
            "obstruction_registration_repeatability_component_accounting_status",
            "obstruction_registration_repeatability_component_campaign_id",
            "obstruction_registration_repeatability_component_candidate_use",
            "obstruction_registration_repeatability_component_count",
            "obstruction_registration_repeatability_component_ids",
            "obstruction_registration_repeatability_component_scope_evidence_reference",
            "obstruction_registration_repeatability_component_source_model_count",
            "obstruction_registration_repeatability_component_overlap_count",
            "obstruction_registration_repeatability_component_overlap_ids",
            "obstruction_registration_repeatability_component_duplicate_source_count",
            "obstruction_registration_repeatability_component_duplicate_source_ids",
            "obstruction_registration_repeatability_component_promoted_source_block_id",
            "obstruction_registration_point_repeatability_covariance_candidates",
            "obstruction_registration_repeatability_covariance_candidate_count",
            "obstruction_registration_repeatability_covariance_source_model_status",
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
                    "access_registration_uncertainty_distribution": check["access_coordinate_transform"]["registration_uncertainty_distribution"],
                    "access_registration_uncertainty_model_reference": check["access_coordinate_transform"]["registration_uncertainty_model_reference"],
                    "access_registration_uncertainty_source_model_schema": check["access_coordinate_transform"]["registration_uncertainty_source_model_schema"],
                    "access_registration_uncertainty_source_model_sha256": check["access_coordinate_transform"]["registration_uncertainty_source_model_sha256"],
                    "access_registration_uncertainty_review_authority": check["access_coordinate_transform"]["registration_uncertainty_review_authority"],
                    "access_registration_uncertainty_source_model_status": check["access_coordinate_transform"]["registration_uncertainty_source_model_status"],
                    "access_registration_uncertainty_between_block_relationship": check["access_coordinate_transform"]["registration_uncertainty_between_block_relationship"],
                    "access_registration_uncertainty_between_block_independence_evidence_reference": check["access_coordinate_transform"]["registration_uncertainty_between_block_independence_evidence_reference"],
                    "access_registration_uncertainty_source_block_count": check["access_coordinate_transform"]["registration_uncertainty_source_block_count"],
                    "access_registration_uncertainty_source_parameter_count": check["access_coordinate_transform"]["registration_uncertainty_source_parameter_count"],
                    "access_registration_uncertainty_effect_count": check["access_coordinate_transform"]["registration_uncertainty_effect_count"],
                    "access_registration_uncertainty_zero_uncertainty_target_count": check["access_coordinate_transform"]["registration_uncertainty_zero_uncertainty_target_count"],
                    "access_registration_uncertainty_source_ids": json.dumps(check["access_coordinate_transform"]["registration_uncertainty_source_ids"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_uncertainty_source_blocks_summary": json.dumps(check["access_coordinate_transform"]["registration_uncertainty_source_blocks_summary"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_systematic_source_register_status": check["access_coordinate_transform"]["registration_systematic_source_register_status"],
                    "access_registration_systematic_source_register_sha256": check["access_coordinate_transform"]["registration_systematic_source_register_sha256"],
                    "access_registration_systematic_source_register_category_statuses": json.dumps(check["access_coordinate_transform"]["registration_systematic_source_register_category_statuses"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_systematic_source_register_effect_count": check["access_coordinate_transform"]["registration_systematic_source_register_effect_count"],
                    "access_registration_systematic_source_register_physical_source_count": check["access_coordinate_transform"]["registration_systematic_source_register_physical_source_count"],
                    "access_registration_systematic_source_register_correction_parameter_mapping_count": check["access_coordinate_transform"]["registration_systematic_source_register_correction_parameter_mapping_count"],
                    "access_registration_systematic_source_register_correction_event_count": check["access_coordinate_transform"]["registration_systematic_source_register_correction_event_count"],
                    "access_registration_systematic_correction_mean_link_status": check["access_coordinate_transform"]["registration_systematic_correction_mean_link_status"],
                    "access_registration_systematic_correction_mean_link_count": check["access_coordinate_transform"]["registration_systematic_correction_mean_link_count"],
                    "access_registration_systematic_correction_mean_event_count": check["access_coordinate_transform"]["registration_systematic_correction_mean_event_count"],
                    "access_registration_systematic_correction_mean_applied_record_count": check["access_coordinate_transform"]["registration_systematic_correction_mean_applied_record_count"],
                    "access_registration_systematic_correction_mean_record_reuse_count": check["access_coordinate_transform"]["registration_systematic_correction_mean_record_reuse_count"],
                    "access_registration_systematic_correction_mean_links": json.dumps(check["access_coordinate_transform"]["registration_systematic_correction_mean_links"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_systematic_unlinked_nonzero_mean_count": check["access_coordinate_transform"]["registration_systematic_unlinked_nonzero_mean_count"],
                    "access_registration_systematic_source_register_registered_block_ids": json.dumps(check["access_coordinate_transform"]["registration_systematic_source_register_registered_block_ids"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_systematic_source_register_excluded_block_ids": json.dumps(check["access_coordinate_transform"]["registration_systematic_source_register_excluded_block_ids"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_uncertainty_evidence_batch_status": check["access_coordinate_transform"]["registration_uncertainty_evidence_batch_status"],
                    "access_registration_uncertainty_evidence_batch_sha256": check["access_coordinate_transform"]["registration_uncertainty_evidence_batch_sha256"],
                    "access_registration_uncertainty_evidence_source_model_sha256": check["access_coordinate_transform"]["registration_uncertainty_evidence_source_model_sha256"],
                    "access_registration_uncertainty_evidence_record_count": check["access_coordinate_transform"]["registration_uncertainty_evidence_record_count"],
                    "access_registration_uncertainty_evidence_normalized_record_count": check["access_coordinate_transform"]["registration_uncertainty_evidence_normalized_record_count"],
                    "access_registration_uncertainty_evidence_expanded_conversion_count": check["access_coordinate_transform"]["registration_uncertainty_evidence_expanded_conversion_count"],
                    "access_registration_uncertainty_evidence_bound_conversion_count": check["access_coordinate_transform"]["registration_uncertainty_evidence_bound_conversion_count"],
                    "access_registration_uncertainty_normalized_evidence_records": json.dumps(check["access_coordinate_transform"]["registration_uncertainty_normalized_evidence_records"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_uncertainty_mean_evidence_record_count": check["access_coordinate_transform"]["registration_uncertainty_mean_evidence_record_count"],
                    "access_registration_uncertainty_mean_evidence_normalized_record_count": check["access_coordinate_transform"]["registration_uncertainty_mean_evidence_normalized_record_count"],
                    "access_registration_uncertainty_zero_mean_evidence_count": check["access_coordinate_transform"]["registration_uncertainty_zero_mean_evidence_count"],
                    "access_registration_uncertainty_nonzero_mean_evidence_count": check["access_coordinate_transform"]["registration_uncertainty_nonzero_mean_evidence_count"],
                    "access_registration_uncertainty_normalized_mean_evidence_records": json.dumps(check["access_coordinate_transform"]["registration_uncertainty_normalized_mean_evidence_records"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_uncertainty_evidence_covariance_record_count": check["access_coordinate_transform"]["registration_uncertainty_evidence_covariance_record_count"],
                    "access_registration_uncertainty_evidence_normalized_covariance_record_count": check["access_coordinate_transform"]["registration_uncertainty_evidence_normalized_covariance_record_count"],
                    "access_registration_uncertainty_evidence_zero_covariance_count": check["access_coordinate_transform"]["registration_uncertainty_evidence_zero_covariance_count"],
                    "access_registration_uncertainty_evidence_nonzero_covariance_count": check["access_coordinate_transform"]["registration_uncertainty_evidence_nonzero_covariance_count"],
                    "access_registration_uncertainty_normalized_covariance_records": json.dumps(check["access_coordinate_transform"]["registration_uncertainty_normalized_covariance_records"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_uncertainty_sensitivity_evidence_record_count": check["access_coordinate_transform"]["registration_uncertainty_sensitivity_evidence_record_count"],
                    "access_registration_uncertainty_normalized_sensitivity_evidence_record_count": check["access_coordinate_transform"]["registration_uncertainty_normalized_sensitivity_evidence_record_count"],
                    "access_registration_uncertainty_zero_sensitivity_evidence_count": check["access_coordinate_transform"]["registration_uncertainty_zero_sensitivity_evidence_count"],
                    "access_registration_uncertainty_nonzero_sensitivity_evidence_count": check["access_coordinate_transform"]["registration_uncertainty_nonzero_sensitivity_evidence_count"],
                    "access_registration_uncertainty_normalized_sensitivity_evidence_records": json.dumps(check["access_coordinate_transform"]["registration_uncertainty_normalized_sensitivity_evidence_records"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_uncertainty_coverage_probability": check["access_coordinate_transform"]["registration_uncertainty_coverage_probability"],
                    "access_registration_uncertainty_coverage_scope": check["access_coordinate_transform"]["registration_uncertainty_coverage_scope"],
                    "access_registration_uncertainty_decision_rule": check["access_coordinate_transform"]["registration_uncertainty_decision_rule"],
                    "access_registration_uncertainty_decision_rule_source_reference": check["access_coordinate_transform"]["registration_uncertainty_decision_rule_source_reference"],
                    "access_registration_uncertainty_sample_count": check["access_coordinate_transform"]["registration_uncertainty_sample_count"],
                    "access_registration_uncertainty_random_seed": check["access_coordinate_transform"]["registration_uncertainty_random_seed"],
                    "access_registration_uncertainty_quantile_confidence_level": check["access_coordinate_transform"]["registration_uncertainty_quantile_confidence_level"],
                    "access_registration_uncertainty_quantile_order_statistic": check["access_coordinate_transform"]["registration_uncertainty_quantile_order_statistic"],
                    "access_registration_uncertainty_covariance_dimension": check["access_coordinate_transform"]["registration_uncertainty_covariance_dimension"],
                    "access_registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm": check["access_coordinate_transform"]["registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"],
                    "access_registration_uncertainty_sample_maximum_min_mm": check["access_coordinate_transform"]["registration_uncertainty_sample_maximum_min_mm"],
                    "access_registration_uncertainty_sample_maximum_median_mm": check["access_coordinate_transform"]["registration_uncertainty_sample_maximum_median_mm"],
                    "access_registration_uncertainty_sample_maximum_max_mm": check["access_coordinate_transform"]["registration_uncertainty_sample_maximum_max_mm"],
                    "access_registration_local_datum_spread_index": check["access_coordinate_transform"]["registration_local_datum_spread_index"],
                    "access_registration_portal_datum_spread_index": check["access_coordinate_transform"]["registration_portal_datum_spread_index"],
                    "access_registration_local_datum_span_mm": check["access_coordinate_transform"]["registration_local_datum_span_mm"],
                    "access_registration_portal_datum_span_mm": check["access_coordinate_transform"]["registration_portal_datum_span_mm"],
                    "access_registration_local_minimum_spacing_mm": check["access_coordinate_transform"]["registration_local_minimum_spacing_mm"],
                    "access_registration_portal_minimum_spacing_mm": check["access_coordinate_transform"]["registration_portal_minimum_spacing_mm"],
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
                    "access_registration_point_local_measurement_id_sets": json.dumps(check["access_coordinate_transform"]["registration_point_local_measurement_id_sets"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_point_portal_global_measurement_id_sets": json.dumps(check["access_coordinate_transform"]["registration_point_portal_global_measurement_id_sets"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_cross_frame_repeatability_status": check["access_coordinate_transform"]["registration_cross_frame_repeatability_status"],
                    "access_registration_cross_frame_repeatability_assessment_count": check["access_coordinate_transform"]["registration_cross_frame_repeatability_assessment_count"],
                    "access_registration_cross_frame_repeatability_source_model_sha256": check["access_coordinate_transform"]["registration_cross_frame_repeatability_source_model_sha256"],
                    "access_registration_cross_frame_repeatability_relationship_counts": json.dumps(check["access_coordinate_transform"]["registration_cross_frame_repeatability_relationship_counts"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_cross_frame_repeatability_shared_context_count": check["access_coordinate_transform"]["registration_cross_frame_repeatability_shared_context_count"],
                    "access_registration_cross_frame_repeatability_shared_contexts": json.dumps(check["access_coordinate_transform"]["registration_cross_frame_repeatability_shared_contexts"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_cross_frame_repeatability_same_component_count": check["access_coordinate_transform"]["registration_cross_frame_repeatability_same_component_count"],
                    "access_registration_cross_frame_repeatability_correlated_component_pair_count": check["access_coordinate_transform"]["registration_cross_frame_repeatability_correlated_component_pair_count"],
                    "access_registration_cross_frame_repeatability_independent_component_pair_count": check["access_coordinate_transform"]["registration_cross_frame_repeatability_independent_component_pair_count"],
                    "access_registration_cross_frame_repeatability_unresolved_component_pair_count": check["access_coordinate_transform"]["registration_cross_frame_repeatability_unresolved_component_pair_count"],
                    "access_registration_cross_frame_repeatability_assessment_summaries": json.dumps(check["access_coordinate_transform"]["registration_cross_frame_repeatability_assessment_summaries"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_paired_cross_frame_repeatability_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_status"],
                    "access_registration_paired_cross_frame_repeatability_campaign_id": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_campaign_id"],
                    "access_registration_paired_cross_frame_repeatability_pairing_method": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pairing_method"],
                    "access_registration_paired_cross_frame_repeatability_approved_protocol_reference": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_approved_protocol_reference"],
                    "access_registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference"],
                    "access_registration_paired_cross_frame_repeatability_pairing_evidence_reference": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pairing_evidence_reference"],
                    "access_registration_paired_cross_frame_repeatability_independence_evidence_reference": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_independence_evidence_reference"],
                    "access_registration_paired_cross_frame_repeatability_protocol_approved_by": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_protocol_approved_by"],
                    "access_registration_paired_cross_frame_repeatability_protocol_approved_at": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_protocol_approved_at"],
                    "access_registration_paired_cross_frame_repeatability_first_acquisition_started_at": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_first_acquisition_started_at"],
                    "access_registration_paired_cross_frame_repeatability_pair_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_count"],
                    "access_registration_paired_cross_frame_repeatability_covariance_rank": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_rank"],
                    "access_registration_paired_cross_frame_repeatability_covariance_rank_upper_bound": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_rank_upper_bound"],
                    "access_registration_paired_cross_frame_repeatability_covariance_rank_deficiency": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_rank_deficiency"],
                    "access_registration_paired_cross_frame_repeatability_covariance_rank_review_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_rank_review_status"],
                    "access_registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank"],
                    "access_registration_paired_cross_frame_repeatability_covariance_condition_number": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_condition_number"],
                    "access_registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2"],
                    "access_registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2"],
                    "access_registration_paired_cross_frame_repeatability_shared_component_ids": json.dumps(check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_shared_component_ids"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_paired_cross_frame_repeatability_cross_covariance_mm2": json.dumps(check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_cross_covariance_mm2"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_paired_cross_frame_repeatability_stationarity_diagnostic_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_stationarity_diagnostic_status"],
                    "access_registration_paired_cross_frame_repeatability_trend_diagnostics": json.dumps(check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_trend_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_paired_cross_frame_repeatability_loo_sensitivity_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_sensitivity_status"],
                    "access_registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change"],
                    "access_registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id"],
                    "access_registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change"],
                    "access_registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id"],
                    "access_registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count"],
                    "access_registration_paired_cross_frame_repeatability_sample_count_sensitivity_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_sample_count_sensitivity_status"],
                    "access_registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank"],
                    "access_registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change"],
                    "access_registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change"],
                    "access_registration_paired_cross_frame_repeatability_bootstrap_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_bootstrap_status"],
                    "access_registration_paired_cross_frame_repeatability_bootstrap_replicate_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_bootstrap_replicate_count"],
                    "access_registration_paired_cross_frame_repeatability_bootstrap_confidence_level": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_bootstrap_confidence_level"],
                    "access_registration_paired_cross_frame_repeatability_bootstrap_diagnostics": json.dumps(check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_bootstrap_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_paired_cross_frame_repeatability_acquisition_context_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_acquisition_context_status"],
                    "access_registration_paired_cross_frame_repeatability_acquisition_context_diagnostics": json.dumps(check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_acquisition_context_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_paired_cross_frame_repeatability_combined_context_covariance_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_combined_context_covariance_status"],
                    "access_registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change"],
                    "access_registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change"],
                    "access_registration_paired_cross_frame_repeatability_residual_diagnostics_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_residual_diagnostics_status"],
                    "access_registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status"],
                    "access_registration_paired_cross_frame_repeatability_residual_nonlinearity_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_residual_nonlinearity_status"],
                    "access_registration_paired_cross_frame_repeatability_residual_interaction_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_residual_interaction_status"],
                    "access_registration_paired_cross_frame_repeatability_blocked_holdout_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_status"],
                    "access_registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count"],
                    "access_registration_paired_cross_frame_repeatability_blocked_holdout_pair_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_pair_count"],
                    "access_registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm"],
                    "access_registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline"],
                    "access_registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_status"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_fold_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_fold_count"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_regime_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_regime_status"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_huber_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_huber_status"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_ransac_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_ransac_status"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count"],
                    "access_registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm"],
                    "access_registration_paired_cross_frame_repeatability_pair_influence_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_status"],
                    "access_registration_paired_cross_frame_repeatability_pair_influence_available_omission_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_available_omission_count"],
                    "access_registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage"],
                    "access_registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id"],
                    "access_registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id"],
                    "access_registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id"],
                    "access_registration_paired_cross_frame_repeatability_robust_regression_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_robust_regression_status"],
                    "access_registration_paired_cross_frame_repeatability_huber_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_huber_status"],
                    "access_registration_paired_cross_frame_repeatability_huber_downweighted_pair_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_huber_downweighted_pair_count"],
                    "access_registration_paired_cross_frame_repeatability_huber_minimum_pair_weight": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_huber_minimum_pair_weight"],
                    "access_registration_paired_cross_frame_repeatability_huber_relative_coefficient_change": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_huber_relative_coefficient_change"],
                    "access_registration_paired_cross_frame_repeatability_ransac_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_status"],
                    "access_registration_paired_cross_frame_repeatability_ransac_consensus_pair_count": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_consensus_pair_count"],
                    "access_registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids": json.dumps(check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids"], ensure_ascii=False, separators=(",", ":")) if check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids"] is not None else "",
                    "access_registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change"],
                    "access_registration_paired_cross_frame_repeatability_change_point_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_change_point_status"],
                    "access_registration_paired_cross_frame_repeatability_change_point_diagnostics": json.dumps(check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_change_point_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_paired_cross_frame_repeatability_sequential_dependence_status": check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_sequential_dependence_status"],
                    "access_registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics": json.dumps(check["access_coordinate_transform"]["registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_repeatability_component_accounting_status": check["access_coordinate_transform"]["registration_repeatability_component_accounting_status"],
                    "access_registration_repeatability_component_campaign_id": check["access_coordinate_transform"]["registration_repeatability_component_campaign_id"],
                    "access_registration_repeatability_component_candidate_use": check["access_coordinate_transform"]["registration_repeatability_component_candidate_use"],
                    "access_registration_repeatability_component_count": check["access_coordinate_transform"]["registration_repeatability_component_count"],
                    "access_registration_repeatability_component_ids": json.dumps(check["access_coordinate_transform"]["registration_repeatability_component_ids"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_repeatability_component_scope_evidence_reference": check["access_coordinate_transform"]["registration_repeatability_component_scope_evidence_reference"],
                    "access_registration_repeatability_component_source_model_count": check["access_coordinate_transform"]["registration_repeatability_component_source_model_count"],
                    "access_registration_repeatability_component_overlap_count": check["access_coordinate_transform"]["registration_repeatability_component_overlap_count"],
                    "access_registration_repeatability_component_overlap_ids": json.dumps(check["access_coordinate_transform"]["registration_repeatability_component_overlap_ids"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_repeatability_component_duplicate_source_count": check["access_coordinate_transform"]["registration_repeatability_component_duplicate_source_count"],
                    "access_registration_repeatability_component_duplicate_source_ids": json.dumps(check["access_coordinate_transform"]["registration_repeatability_component_duplicate_source_ids"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_repeatability_component_promoted_source_block_id": check["access_coordinate_transform"]["registration_repeatability_component_promoted_source_block_id"],
                    "access_registration_point_repeatability_covariance_candidates": json.dumps(check["access_coordinate_transform"]["registration_point_repeatability_covariance_candidates"], ensure_ascii=False, separators=(",", ":")),
                    "access_registration_repeatability_covariance_candidate_count": check["access_coordinate_transform"]["registration_repeatability_covariance_candidate_count"],
                    "access_registration_repeatability_covariance_source_model_status": check["access_coordinate_transform"]["registration_repeatability_covariance_source_model_status"],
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
                    "obstruction_registration_uncertainty_distribution": check["obstruction_coordinate_transform"]["registration_uncertainty_distribution"],
                    "obstruction_registration_uncertainty_model_reference": check["obstruction_coordinate_transform"]["registration_uncertainty_model_reference"],
                    "obstruction_registration_uncertainty_source_model_schema": check["obstruction_coordinate_transform"]["registration_uncertainty_source_model_schema"],
                    "obstruction_registration_uncertainty_source_model_sha256": check["obstruction_coordinate_transform"]["registration_uncertainty_source_model_sha256"],
                    "obstruction_registration_uncertainty_review_authority": check["obstruction_coordinate_transform"]["registration_uncertainty_review_authority"],
                    "obstruction_registration_uncertainty_source_model_status": check["obstruction_coordinate_transform"]["registration_uncertainty_source_model_status"],
                    "obstruction_registration_uncertainty_between_block_relationship": check["obstruction_coordinate_transform"]["registration_uncertainty_between_block_relationship"],
                    "obstruction_registration_uncertainty_between_block_independence_evidence_reference": check["obstruction_coordinate_transform"]["registration_uncertainty_between_block_independence_evidence_reference"],
                    "obstruction_registration_uncertainty_source_block_count": check["obstruction_coordinate_transform"]["registration_uncertainty_source_block_count"],
                    "obstruction_registration_uncertainty_source_parameter_count": check["obstruction_coordinate_transform"]["registration_uncertainty_source_parameter_count"],
                    "obstruction_registration_uncertainty_effect_count": check["obstruction_coordinate_transform"]["registration_uncertainty_effect_count"],
                    "obstruction_registration_uncertainty_zero_uncertainty_target_count": check["obstruction_coordinate_transform"]["registration_uncertainty_zero_uncertainty_target_count"],
                    "obstruction_registration_uncertainty_source_ids": json.dumps(check["obstruction_coordinate_transform"]["registration_uncertainty_source_ids"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_uncertainty_source_blocks_summary": json.dumps(check["obstruction_coordinate_transform"]["registration_uncertainty_source_blocks_summary"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_systematic_source_register_status": check["obstruction_coordinate_transform"]["registration_systematic_source_register_status"],
                    "obstruction_registration_systematic_source_register_sha256": check["obstruction_coordinate_transform"]["registration_systematic_source_register_sha256"],
                    "obstruction_registration_systematic_source_register_category_statuses": json.dumps(check["obstruction_coordinate_transform"]["registration_systematic_source_register_category_statuses"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_systematic_source_register_effect_count": check["obstruction_coordinate_transform"]["registration_systematic_source_register_effect_count"],
                    "obstruction_registration_systematic_source_register_physical_source_count": check["obstruction_coordinate_transform"]["registration_systematic_source_register_physical_source_count"],
                    "obstruction_registration_systematic_source_register_correction_parameter_mapping_count": check["obstruction_coordinate_transform"]["registration_systematic_source_register_correction_parameter_mapping_count"],
                    "obstruction_registration_systematic_source_register_correction_event_count": check["obstruction_coordinate_transform"]["registration_systematic_source_register_correction_event_count"],
                    "obstruction_registration_systematic_correction_mean_link_status": check["obstruction_coordinate_transform"]["registration_systematic_correction_mean_link_status"],
                    "obstruction_registration_systematic_correction_mean_link_count": check["obstruction_coordinate_transform"]["registration_systematic_correction_mean_link_count"],
                    "obstruction_registration_systematic_correction_mean_event_count": check["obstruction_coordinate_transform"]["registration_systematic_correction_mean_event_count"],
                    "obstruction_registration_systematic_correction_mean_applied_record_count": check["obstruction_coordinate_transform"]["registration_systematic_correction_mean_applied_record_count"],
                    "obstruction_registration_systematic_correction_mean_record_reuse_count": check["obstruction_coordinate_transform"]["registration_systematic_correction_mean_record_reuse_count"],
                    "obstruction_registration_systematic_correction_mean_links": json.dumps(check["obstruction_coordinate_transform"]["registration_systematic_correction_mean_links"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_systematic_unlinked_nonzero_mean_count": check["obstruction_coordinate_transform"]["registration_systematic_unlinked_nonzero_mean_count"],
                    "obstruction_registration_systematic_source_register_registered_block_ids": json.dumps(check["obstruction_coordinate_transform"]["registration_systematic_source_register_registered_block_ids"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_systematic_source_register_excluded_block_ids": json.dumps(check["obstruction_coordinate_transform"]["registration_systematic_source_register_excluded_block_ids"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_uncertainty_evidence_batch_status": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_batch_status"],
                    "obstruction_registration_uncertainty_evidence_batch_sha256": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_batch_sha256"],
                    "obstruction_registration_uncertainty_evidence_source_model_sha256": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_source_model_sha256"],
                    "obstruction_registration_uncertainty_evidence_record_count": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_record_count"],
                    "obstruction_registration_uncertainty_evidence_normalized_record_count": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_normalized_record_count"],
                    "obstruction_registration_uncertainty_evidence_expanded_conversion_count": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_expanded_conversion_count"],
                    "obstruction_registration_uncertainty_evidence_bound_conversion_count": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_bound_conversion_count"],
                    "obstruction_registration_uncertainty_normalized_evidence_records": json.dumps(check["obstruction_coordinate_transform"]["registration_uncertainty_normalized_evidence_records"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_uncertainty_mean_evidence_record_count": check["obstruction_coordinate_transform"]["registration_uncertainty_mean_evidence_record_count"],
                    "obstruction_registration_uncertainty_mean_evidence_normalized_record_count": check["obstruction_coordinate_transform"]["registration_uncertainty_mean_evidence_normalized_record_count"],
                    "obstruction_registration_uncertainty_zero_mean_evidence_count": check["obstruction_coordinate_transform"]["registration_uncertainty_zero_mean_evidence_count"],
                    "obstruction_registration_uncertainty_nonzero_mean_evidence_count": check["obstruction_coordinate_transform"]["registration_uncertainty_nonzero_mean_evidence_count"],
                    "obstruction_registration_uncertainty_normalized_mean_evidence_records": json.dumps(check["obstruction_coordinate_transform"]["registration_uncertainty_normalized_mean_evidence_records"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_uncertainty_evidence_covariance_record_count": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_covariance_record_count"],
                    "obstruction_registration_uncertainty_evidence_normalized_covariance_record_count": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_normalized_covariance_record_count"],
                    "obstruction_registration_uncertainty_evidence_zero_covariance_count": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_zero_covariance_count"],
                    "obstruction_registration_uncertainty_evidence_nonzero_covariance_count": check["obstruction_coordinate_transform"]["registration_uncertainty_evidence_nonzero_covariance_count"],
                    "obstruction_registration_uncertainty_normalized_covariance_records": json.dumps(check["obstruction_coordinate_transform"]["registration_uncertainty_normalized_covariance_records"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_uncertainty_sensitivity_evidence_record_count": check["obstruction_coordinate_transform"]["registration_uncertainty_sensitivity_evidence_record_count"],
                    "obstruction_registration_uncertainty_normalized_sensitivity_evidence_record_count": check["obstruction_coordinate_transform"]["registration_uncertainty_normalized_sensitivity_evidence_record_count"],
                    "obstruction_registration_uncertainty_zero_sensitivity_evidence_count": check["obstruction_coordinate_transform"]["registration_uncertainty_zero_sensitivity_evidence_count"],
                    "obstruction_registration_uncertainty_nonzero_sensitivity_evidence_count": check["obstruction_coordinate_transform"]["registration_uncertainty_nonzero_sensitivity_evidence_count"],
                    "obstruction_registration_uncertainty_normalized_sensitivity_evidence_records": json.dumps(check["obstruction_coordinate_transform"]["registration_uncertainty_normalized_sensitivity_evidence_records"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_uncertainty_coverage_probability": check["obstruction_coordinate_transform"]["registration_uncertainty_coverage_probability"],
                    "obstruction_registration_uncertainty_coverage_scope": check["obstruction_coordinate_transform"]["registration_uncertainty_coverage_scope"],
                    "obstruction_registration_uncertainty_decision_rule": check["obstruction_coordinate_transform"]["registration_uncertainty_decision_rule"],
                    "obstruction_registration_uncertainty_decision_rule_source_reference": check["obstruction_coordinate_transform"]["registration_uncertainty_decision_rule_source_reference"],
                    "obstruction_registration_uncertainty_sample_count": check["obstruction_coordinate_transform"]["registration_uncertainty_sample_count"],
                    "obstruction_registration_uncertainty_random_seed": check["obstruction_coordinate_transform"]["registration_uncertainty_random_seed"],
                    "obstruction_registration_uncertainty_quantile_confidence_level": check["obstruction_coordinate_transform"]["registration_uncertainty_quantile_confidence_level"],
                    "obstruction_registration_uncertainty_quantile_order_statistic": check["obstruction_coordinate_transform"]["registration_uncertainty_quantile_order_statistic"],
                    "obstruction_registration_uncertainty_covariance_dimension": check["obstruction_coordinate_transform"]["registration_uncertainty_covariance_dimension"],
                    "obstruction_registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm": check["obstruction_coordinate_transform"]["registration_uncertainty_joint_maximum_residual_upper_coverage_limit_mm"],
                    "obstruction_registration_uncertainty_sample_maximum_min_mm": check["obstruction_coordinate_transform"]["registration_uncertainty_sample_maximum_min_mm"],
                    "obstruction_registration_uncertainty_sample_maximum_median_mm": check["obstruction_coordinate_transform"]["registration_uncertainty_sample_maximum_median_mm"],
                    "obstruction_registration_uncertainty_sample_maximum_max_mm": check["obstruction_coordinate_transform"]["registration_uncertainty_sample_maximum_max_mm"],
                    "obstruction_registration_local_datum_spread_index": check["obstruction_coordinate_transform"]["registration_local_datum_spread_index"],
                    "obstruction_registration_portal_datum_spread_index": check["obstruction_coordinate_transform"]["registration_portal_datum_spread_index"],
                    "obstruction_registration_local_datum_span_mm": check["obstruction_coordinate_transform"]["registration_local_datum_span_mm"],
                    "obstruction_registration_portal_datum_span_mm": check["obstruction_coordinate_transform"]["registration_portal_datum_span_mm"],
                    "obstruction_registration_local_minimum_spacing_mm": check["obstruction_coordinate_transform"]["registration_local_minimum_spacing_mm"],
                    "obstruction_registration_portal_minimum_spacing_mm": check["obstruction_coordinate_transform"]["registration_portal_minimum_spacing_mm"],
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
                    "obstruction_registration_point_local_measurement_id_sets": json.dumps(check["obstruction_coordinate_transform"]["registration_point_local_measurement_id_sets"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_point_portal_global_measurement_id_sets": json.dumps(check["obstruction_coordinate_transform"]["registration_point_portal_global_measurement_id_sets"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_cross_frame_repeatability_status": check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_status"],
                    "obstruction_registration_cross_frame_repeatability_assessment_count": check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_assessment_count"],
                    "obstruction_registration_cross_frame_repeatability_source_model_sha256": check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_source_model_sha256"],
                    "obstruction_registration_cross_frame_repeatability_relationship_counts": json.dumps(check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_relationship_counts"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_cross_frame_repeatability_shared_context_count": check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_shared_context_count"],
                    "obstruction_registration_cross_frame_repeatability_shared_contexts": json.dumps(check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_shared_contexts"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_cross_frame_repeatability_same_component_count": check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_same_component_count"],
                    "obstruction_registration_cross_frame_repeatability_correlated_component_pair_count": check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_correlated_component_pair_count"],
                    "obstruction_registration_cross_frame_repeatability_independent_component_pair_count": check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_independent_component_pair_count"],
                    "obstruction_registration_cross_frame_repeatability_unresolved_component_pair_count": check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_unresolved_component_pair_count"],
                    "obstruction_registration_cross_frame_repeatability_assessment_summaries": json.dumps(check["obstruction_coordinate_transform"]["registration_cross_frame_repeatability_assessment_summaries"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_paired_cross_frame_repeatability_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_campaign_id": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_campaign_id"],
                    "obstruction_registration_paired_cross_frame_repeatability_pairing_method": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pairing_method"],
                    "obstruction_registration_paired_cross_frame_repeatability_approved_protocol_reference": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_approved_protocol_reference"],
                    "obstruction_registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_protocol_approval_evidence_reference"],
                    "obstruction_registration_paired_cross_frame_repeatability_pairing_evidence_reference": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pairing_evidence_reference"],
                    "obstruction_registration_paired_cross_frame_repeatability_independence_evidence_reference": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_independence_evidence_reference"],
                    "obstruction_registration_paired_cross_frame_repeatability_protocol_approved_by": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_protocol_approved_by"],
                    "obstruction_registration_paired_cross_frame_repeatability_protocol_approved_at": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_protocol_approved_at"],
                    "obstruction_registration_paired_cross_frame_repeatability_first_acquisition_started_at": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_first_acquisition_started_at"],
                    "obstruction_registration_paired_cross_frame_repeatability_pair_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_covariance_rank": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_rank"],
                    "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_upper_bound": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_rank_upper_bound"],
                    "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_deficiency": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_rank_deficiency"],
                    "obstruction_registration_paired_cross_frame_repeatability_covariance_rank_review_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_rank_review_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_minimum_pair_count_for_full_rank"],
                    "obstruction_registration_paired_cross_frame_repeatability_covariance_condition_number": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_condition_number"],
                    "obstruction_registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_minimum_eigenvalue_mm2"],
                    "obstruction_registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_covariance_maximum_eigenvalue_mm2"],
                    "obstruction_registration_paired_cross_frame_repeatability_shared_component_ids": json.dumps(check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_shared_component_ids"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_paired_cross_frame_repeatability_cross_covariance_mm2": json.dumps(check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_cross_covariance_mm2"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_paired_cross_frame_repeatability_stationarity_diagnostic_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_stationarity_diagnostic_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_trend_diagnostics": json.dumps(check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_trend_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_paired_cross_frame_repeatability_loo_sensitivity_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_sensitivity_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_max_joint_covariance_relative_change"],
                    "obstruction_registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_most_influential_joint_pair_id"],
                    "obstruction_registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_max_cross_frame_covariance_relative_change"],
                    "obstruction_registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_most_influential_cross_frame_pair_id"],
                    "obstruction_registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_loo_rank_changed_omission_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_sample_count_sensitivity_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_sample_count_sensitivity_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_first_prefix_pair_count_matching_final_covariance_rank"],
                    "obstruction_registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_sample_count_max_joint_covariance_relative_change"],
                    "obstruction_registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_sample_count_max_cross_frame_covariance_relative_change"],
                    "obstruction_registration_paired_cross_frame_repeatability_bootstrap_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_bootstrap_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_bootstrap_replicate_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_bootstrap_replicate_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_bootstrap_confidence_level": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_bootstrap_confidence_level"],
                    "obstruction_registration_paired_cross_frame_repeatability_bootstrap_diagnostics": json.dumps(check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_bootstrap_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_paired_cross_frame_repeatability_acquisition_context_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_acquisition_context_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_acquisition_context_diagnostics": json.dumps(check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_acquisition_context_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_paired_cross_frame_repeatability_combined_context_covariance_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_combined_context_covariance_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_combined_context_covariance_relative_change"],
                    "obstruction_registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_combined_context_cross_covariance_relative_change"],
                    "obstruction_registration_paired_cross_frame_repeatability_residual_diagnostics_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_residual_diagnostics_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_residual_heteroscedasticity_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_residual_nonlinearity_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_residual_nonlinearity_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_residual_interaction_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_residual_interaction_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_training_pair_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_pair_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_pair_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_mm"],
                    "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_pooled_rmse_skill_vs_mean_baseline"],
                    "obstruction_registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_blocked_holdout_cross_covariance_rank"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_fold_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_fold_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_successful_fold_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_mm"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_pooled_rmse_skill_vs_baseline"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_fold_rmse_range_mm"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_regime_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_regime_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_configuration_transition_group_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_intervention_group_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_environmental_deviation_group_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_configuration_state_field_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_huber_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_huber_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_huber_successful_fold_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_huber_pooled_rmse_mm"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_ransac_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_ransac_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_ransac_successful_fold_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_rolling_origin_ransac_pooled_rmse_mm"],
                    "obstruction_registration_paired_cross_frame_repeatability_pair_influence_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_pair_influence_available_omission_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_available_omission_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_maximum_leverage"],
                    "obstruction_registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_maximum_cook_pair_id"],
                    "obstruction_registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_maximum_coefficient_change_pair_id"],
                    "obstruction_registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_pair_influence_maximum_cross_covariance_change_pair_id"],
                    "obstruction_registration_paired_cross_frame_repeatability_robust_regression_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_robust_regression_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_huber_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_huber_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_huber_downweighted_pair_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_huber_downweighted_pair_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_huber_minimum_pair_weight": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_huber_minimum_pair_weight"],
                    "obstruction_registration_paired_cross_frame_repeatability_huber_relative_coefficient_change": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_huber_relative_coefficient_change"],
                    "obstruction_registration_paired_cross_frame_repeatability_ransac_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_ransac_consensus_pair_count": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_consensus_pair_count"],
                    "obstruction_registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids": json.dumps(check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids"], ensure_ascii=False, separators=(",", ":")) if check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_candidate_non_consensus_pair_ids"] is not None else "",
                    "obstruction_registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_ransac_relative_coefficient_change"],
                    "obstruction_registration_paired_cross_frame_repeatability_change_point_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_change_point_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_change_point_diagnostics": json.dumps(check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_change_point_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_paired_cross_frame_repeatability_sequential_dependence_status": check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_sequential_dependence_status"],
                    "obstruction_registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics": json.dumps(check["obstruction_coordinate_transform"]["registration_paired_cross_frame_repeatability_sequential_dependence_diagnostics"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_repeatability_component_accounting_status": check["obstruction_coordinate_transform"]["registration_repeatability_component_accounting_status"],
                    "obstruction_registration_repeatability_component_campaign_id": check["obstruction_coordinate_transform"]["registration_repeatability_component_campaign_id"],
                    "obstruction_registration_repeatability_component_candidate_use": check["obstruction_coordinate_transform"]["registration_repeatability_component_candidate_use"],
                    "obstruction_registration_repeatability_component_count": check["obstruction_coordinate_transform"]["registration_repeatability_component_count"],
                    "obstruction_registration_repeatability_component_ids": json.dumps(check["obstruction_coordinate_transform"]["registration_repeatability_component_ids"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_repeatability_component_scope_evidence_reference": check["obstruction_coordinate_transform"]["registration_repeatability_component_scope_evidence_reference"],
                    "obstruction_registration_repeatability_component_source_model_count": check["obstruction_coordinate_transform"]["registration_repeatability_component_source_model_count"],
                    "obstruction_registration_repeatability_component_overlap_count": check["obstruction_coordinate_transform"]["registration_repeatability_component_overlap_count"],
                    "obstruction_registration_repeatability_component_overlap_ids": json.dumps(check["obstruction_coordinate_transform"]["registration_repeatability_component_overlap_ids"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_repeatability_component_duplicate_source_count": check["obstruction_coordinate_transform"]["registration_repeatability_component_duplicate_source_count"],
                    "obstruction_registration_repeatability_component_duplicate_source_ids": json.dumps(check["obstruction_coordinate_transform"]["registration_repeatability_component_duplicate_source_ids"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_repeatability_component_promoted_source_block_id": check["obstruction_coordinate_transform"]["registration_repeatability_component_promoted_source_block_id"],
                    "obstruction_registration_point_repeatability_covariance_candidates": json.dumps(check["obstruction_coordinate_transform"]["registration_point_repeatability_covariance_candidates"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_repeatability_covariance_candidate_count": check["obstruction_coordinate_transform"]["registration_repeatability_covariance_candidate_count"],
                    "obstruction_registration_repeatability_covariance_source_model_status": check["obstruction_coordinate_transform"]["registration_repeatability_covariance_source_model_status"],
                    "obstruction_registration_point_residuals_mm": json.dumps(check["obstruction_coordinate_transform"]["registration_point_residuals_mm"], ensure_ascii=False, separators=(",", ":")),
                    "obstruction_registration_rms_residual_mm": check["obstruction_coordinate_transform"]["registration_rms_residual_mm"],
                    "missing_fields": ";".join(check["missing_fields"]),
                    "issues": ";".join(check["issues"]),
                })
    print(f"{result['geometry_access_review_status']}: {result['check_count']} checks / {result['geometry_result_counts']}")
    return result


if __name__ == "__main__":
    build()
