#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed quality and traceability audit for TR24x5 V3 coordinate measurements."""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SOURCE = (
    ROOT / "simulation/inputs/mechanical-design/"
    "tr24x5_v3_geometric_measurement_quality_input_template_v1.json"
)
OUT_DIR = ROOT / "simulation/results/tr24x5_v3_geometric_measurement_quality_v1"
OUT_JSON = OUT_DIR / "tr24x5_v3_geometric_measurement_quality_audit_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_v3_geometric_measurement_quality_records_v1.csv"
OUT_REPEATABILITY_CSV = OUT_DIR / "tr24x5_v3_geometric_measurement_quality_repeatability_groups_v1.csv"
UNCERTAINTY_TYPES = {"STANDARD_UNCERTAINTY", "EXPANDED_UNCERTAINTY"}
UNCERTAINTY_BASES = {
    "CALIBRATION_CERTIFICATE",
    "INSTRUMENT_SPECIFICATION",
    "REPEATABILITY_STUDY",
    "ENGINEERING_ESTIMATE",
}


def _filled(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, tuple, set)):
        return bool(value) and any(_filled(item) for item in value)
    if isinstance(value, dict):
        return bool(value) and any(_filled(key) and _filled(item) for key, item in value.items())
    return True


def _json_safe(value: Any) -> Any:
    """Replace non-finite numbers recursively so invalid input remains reportable as strict JSON."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _required_text_fields(
    item: dict[str, Any],
    fields: tuple[str, ...],
    prefix: str,
    missing: list[str],
    issues: list[str],
) -> None:
    for field in fields:
        value = item.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(f"{prefix}.{field}" if prefix else field)
        elif not isinstance(value, str):
            issue = (
                f"{prefix.upper()}_INVALID_{field.upper()}_TYPE"
                if prefix else f"INVALID_{field.upper()}_TYPE"
            )
            issues.append(issue)


def _iso_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == value else None


def _finite_number(
    value: Any, *, positive: bool = False, nonnegative: bool = False
) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(parsed):
        return None
    if positive and parsed <= 0.0:
        return None
    if nonnegative and parsed < 0.0:
        return None
    return parsed


def _point3(value: Any) -> list[float] | None:
    if not isinstance(value, list) or len(value) != 3:
        return None
    parsed = [_finite_number(item) for item in value]
    if any(item is None for item in parsed):
        return None
    return [float(item) for item in parsed]


def _instrument_audit(instruments: Any) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    by_id: dict[str, dict[str, Any]] = {}
    issues: list[dict[str, Any]] = []
    if not isinstance(instruments, list):
        return {}, [{
            "index": None,
            "status": "INVALID_INSTRUMENT_REGISTER",
            "issues": ["INSTRUMENT_REGISTER_NOT_A_LIST"],
            "missing_fields": [],
        }]
    serial_owners: dict[str, str] = {}
    for index, item in enumerate(instruments):
        if not isinstance(item, dict):
            issues.append({
                "index": index,
                "status": "INVALID_INSTRUMENT_RECORD",
                "issues": ["INSTRUMENT_NOT_AN_OBJECT"],
                "missing_fields": [],
            })
            continue
        instrument_id = item.get("instrument_id")
        if not isinstance(instrument_id, str) or not instrument_id.strip():
            invalid_id = not (instrument_id is None or isinstance(instrument_id, str))
            issues.append({
                "index": index,
                "status": (
                    "INVALID_INSTRUMENT_RECORD" if invalid_id
                    else "INCOMPLETE_INSTRUMENT_RECORD"
                ),
                "issues": ["INVALID_INSTRUMENT_ID_TYPE"] if invalid_id else [],
                "missing_fields": [] if invalid_id else ["instrument_id"],
            })
            continue
        instrument_id = instrument_id.strip()
        missing: list[str] = []
        record_issues: list[str] = []
        _required_text_fields(
            item,
            (
                "instrument_type", "manufacturer", "model", "serial_number",
                "calibration_certificate_reference", "resolution_source_reference",
            ),
            "instrument", missing, record_issues,
        )
        for field in ("calibration_date", "calibration_valid_until", "resolution_mm"):
            if not _filled(item.get(field)):
                missing.append(field)
        calibration_date = _iso_date(item.get("calibration_date"))
        valid_until = _iso_date(item.get("calibration_valid_until"))
        if _filled(item.get("calibration_date")) and calibration_date is None:
            record_issues.append("INVALID_CALIBRATION_DATE")
        if _filled(item.get("calibration_valid_until")) and valid_until is None:
            record_issues.append("INVALID_CALIBRATION_VALID_UNTIL")
        if calibration_date and valid_until and calibration_date > valid_until:
            record_issues.append("CALIBRATION_VALIDITY_INTERVAL_INVERTED")
        resolution = _finite_number(item.get("resolution_mm"), positive=True)
        if _filled(item.get("resolution_mm")) and resolution is None:
            record_issues.append("INVALID_INSTRUMENT_RESOLUTION_MM")
        serial = item.get("serial_number")
        if isinstance(serial, str) and serial.strip():
            serial = serial.strip()
            if serial in serial_owners:
                record_issues.append("DUPLICATE_INSTRUMENT_SERIAL_NUMBER")
            else:
                serial_owners[serial] = instrument_id
        if instrument_id in by_id:
            record_issues.append("DUPLICATE_INSTRUMENT_ID")
        if record_issues:
            status = "INVALID_INSTRUMENT_RECORD"
        elif missing:
            status = "INCOMPLETE_INSTRUMENT_RECORD"
        else:
            status = "INSTRUMENT_REGISTERED_CALIBRATION_REVIEW_REQUIRED"
        normalized = {
            **item,
            "instrument_id": instrument_id,
            "calibration_date_parsed": calibration_date,
            "calibration_valid_until_parsed": valid_until,
            "resolution_mm_parsed": resolution,
            "instrument_record_status": status,
            "instrument_missing_fields": missing,
            "instrument_issues": record_issues,
        }
        if instrument_id not in by_id:
            by_id[instrument_id] = normalized
        if missing or record_issues:
            issues.append({
                "index": index, "instrument_id": instrument_id, "status": status,
                "issues": record_issues, "missing_fields": missing,
            })
    return by_id, issues


def _audit_acceptance_criteria(criteria: Any) -> tuple[dict[str, Any], list[str], list[str]]:
    if not isinstance(criteria, dict):
        return {}, [], ["ACCEPTANCE_CRITERIA_NOT_AN_OBJECT"]
    normalized: dict[str, Any] = {}
    missing: list[str] = []
    issues: list[str] = []
    minimum = criteria.get("minimum_repetitions_per_point")
    if minimum is None:
        missing.append("minimum_repetitions_per_point")
    elif isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 1:
        issues.append("INVALID_MINIMUM_REPETITIONS_PER_POINT")
    else:
        normalized["minimum_repetitions_per_point"] = minimum
    normalized["maximum_estimated_uncertainty_type"] = None
    for key, reference_key in (
        ("maximum_estimated_uncertainty_mm", "uncertainty_limit_source_reference"),
        ("maximum_repeatability_range_mm", "repeatability_limit_source_reference"),
    ):
        raw = criteria.get(key)
        if raw is None:
            normalized[key] = None
            if _filled(criteria.get(reference_key)):
                issues.append(f"{reference_key.upper()}_WITHOUT_NUMERIC_LIMIT")
            continue
        parsed = _finite_number(raw, nonnegative=True)
        if parsed is None:
            issues.append(f"INVALID_{key.upper()}")
            continue
        normalized[key] = parsed
        if not _filled(criteria.get(reference_key)):
            missing.append(reference_key)
        elif not isinstance(criteria.get(reference_key), str):
            issues.append(f"INVALID_{reference_key.upper()}_TYPE")
        if key == "maximum_estimated_uncertainty_mm":
            uncertainty_type = criteria.get("maximum_estimated_uncertainty_type")
            if not _filled(uncertainty_type):
                missing.append("maximum_estimated_uncertainty_type")
            elif not isinstance(uncertainty_type, str) or uncertainty_type not in UNCERTAINTY_TYPES:
                issues.append("INVALID_MAXIMUM_ESTIMATED_UNCERTAINTY_TYPE")
            else:
                normalized["maximum_estimated_uncertainty_type"] = uncertainty_type
    if (
        criteria.get("maximum_estimated_uncertainty_mm") is None
        and _filled(criteria.get("maximum_estimated_uncertainty_type"))
    ):
        issues.append("UNCERTAINTY_LIMIT_TYPE_WITHOUT_NUMERIC_LIMIT")
    if (
        normalized.get("maximum_repeatability_range_mm") is not None
        and normalized.get("minimum_repetitions_per_point") is not None
        and normalized["minimum_repetitions_per_point"] < 2
    ):
        issues.append("REPEATABILITY_LIMIT_REQUIRES_AT_LEAST_TWO_REPETITIONS")
    return normalized, missing, issues



def _audit_coordinate_bounds(value: Any) -> tuple[dict[str, Any] | None, list[str], list[str]]:
    if value is None:
        return None, [], []
    if not isinstance(value, dict):
        return None, [], ["COORDINATE_BOUNDS_NOT_AN_OBJECT"]
    raw_min = value.get("bounds_min_xyz_mm")
    raw_max = value.get("bounds_max_xyz_mm")
    reference = value.get("source_reference")
    if raw_min is None and raw_max is None and not _filled(reference):
        return None, [], []
    missing: list[str] = []
    issues: list[str] = []
    minimum = _point3(raw_min)
    maximum = _point3(raw_max)
    if minimum is None:
        if raw_min is None:
            missing.append("coordinate_bounds.bounds_min_xyz_mm")
        else:
            issues.append("INVALID_COORDINATE_BOUNDS_MIN")
    if maximum is None:
        if raw_max is None:
            missing.append("coordinate_bounds.bounds_max_xyz_mm")
        else:
            issues.append("INVALID_COORDINATE_BOUNDS_MAX")
    if not _filled(reference):
        missing.append("coordinate_bounds.source_reference")
    elif not isinstance(reference, str):
        issues.append("INVALID_COORDINATE_BOUNDS_SOURCE_REFERENCE_TYPE")
    if minimum is not None and maximum is not None:
        if any(low > high for low, high in zip(minimum, maximum)):
            issues.append("COORDINATE_BOUNDS_MIN_EXCEEDS_MAX")
    if missing or issues:
        return None, missing, issues
    normalized = {
        "bounds_min_xyz_mm": minimum,
        "bounds_max_xyz_mm": maximum,
        "source_reference": reference,
    }
    return normalized, missing, issues


def _repeatability_covariance(points: list[list[float]]) -> dict[str, Any] | None:
    """Estimate coordinate scatter and arithmetic-mean covariance from repeats.

    The sample covariance uses the unbiased n-1 denominator. The covariance of
    the arithmetic mean is S/n and is applicable only when that mean is the
    coordinate estimator actually used for the registered point.
    """
    count = len(points)
    if count < 2:
        return None
    mean = [sum(point[axis] for point in points) / count for axis in range(3)]
    covariance = [
        [
            sum((point[row] - mean[row]) * (point[col] - mean[col]) for point in points)
            / (count - 1)
            for col in range(3)
        ]
        for row in range(3)
    ]
    if any(not math.isfinite(value) for row in covariance for value in row):
        return None
    mean_covariance = [[value / count for value in row] for row in covariance]
    sample_standard_deviations = [math.sqrt(max(0.0, covariance[i][i])) for i in range(3)]
    mean_standard_errors = [
        math.sqrt(max(0.0, mean_covariance[i][i])) for i in range(3)
    ]
    zero_variance_axes = [
        axis_name for axis_name, axis in zip(("X", "Y", "Z"), range(3))
        if covariance[axis][axis] <= 0.0
    ]
    correlation: list[list[float | None]] = []
    for row in range(3):
        correlation_row: list[float | None] = []
        for col in range(3):
            row_scale = math.sqrt(max(0.0, covariance[row][row]))
            col_scale = math.sqrt(max(0.0, covariance[col][col]))
            if row_scale == 0.0 or col_scale == 0.0:
                correlation_row.append(None)
            else:
                value = covariance[row][col] / row_scale / col_scale
                if not math.isfinite(value):
                    return None
                # Floating-point roundoff can put a mathematically valid value
                # a few ulps outside [-1, 1].
                correlation_row.append(max(-1.0, min(1.0, value)))
        correlation.append(correlation_row)
    return {
        "observed_arithmetic_mean_xyz_mm": mean,
        "repeatability_sample_covariance_mm2": covariance,
        "arithmetic_mean_covariance_mm2": mean_covariance,
        "repeatability_sample_standard_deviation_xyz_mm": sample_standard_deviations,
        "arithmetic_mean_standard_error_xyz_mm": mean_standard_errors,
        "coordinate_correlation_matrix": correlation,
        "zero_observed_variance_axes": zero_variance_axes,
        "covariance_source_model_eligibility": (
            "BLOCKED_ZERO_OBSERVED_VARIANCE_AXES" if zero_variance_axes
            else "REQUIRES_REVIEW_AND_SEPARATE_DISTRIBUTION_EVIDENCE"
        ),
        "covariance_estimator": "UNBIASED_SAMPLE_COVARIANCE_DIVISOR_N_MINUS_1",
        "sample_covariance_degrees_of_freedom": count - 1,
        "sample_covariance_rank_upper_bound": min(3, count - 1),
        "mean_covariance_rule": "SAMPLE_COVARIANCE_DIVIDED_BY_REPETITION_COUNT",
    }


def audit(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        return {
            "schema": "tr24x5_v3_geometric_measurement_quality_audit_v1",
            "batch_status": "INVALID_MEASUREMENT_BATCH",
            "batch_issues": ["MEASUREMENT_BATCH_NOT_AN_OBJECT"],
            "batch_missing_fields": [],
            "measurement_count": 0,
            "complete_measurement_count": 0,
            "blocked_measurement_count": 0,
            "invalid_measurement_count": 0,
            "instrument_count": 0,
            "instrument_results": [],
            "instrument_issue_count": 0,
            "invalid_instrument_count": 0,
            "incomplete_instrument_count": 0,
            "invalid_repeatability_point_count": 0,
            "point_count": 0,
            "repeatability_group_count": 0,
            "repeatability_covariance_estimated_group_count": 0,
            "repeatability_covariance_groups_with_zero_observed_variance_axes": 0,
            "repeatability_covariance_not_computable_group_count": 0,
            "points_below_minimum_repetitions": 0,
            "records_exceeding_uncertainty_limit": 0,
            "records_outside_declared_coordinate_bounds": 0,
            "points_exceeding_repeatability_limit": 0,
            "measurement_results": [],
            "point_results": [],
            "metrology_certification": False,
            "engineering_release_authorized": False,
            "limitations": [
                "This audit checks record quality and declared limits; it is not metrology "
                "certification or engineering approval."
            ],
        }

    metadata_value = data.get("survey_metadata")
    metadata = metadata_value if isinstance(metadata_value, dict) else {}
    batch_missing: list[str] = []
    batch_issues: list[str] = []
    if metadata_value is None:
        batch_missing.extend(
            f"survey_metadata.{field}"
            for field in ("surveyed_by", "site_name", "coordinate_frame", "survey_method")
        )
    elif not isinstance(metadata_value, dict):
        batch_issues.append("SURVEY_METADATA_NOT_AN_OBJECT")
    _required_text_fields(data, ("measurement_batch_id",), "", batch_missing, batch_issues)
    _required_text_fields(
        metadata,
        ("surveyed_by", "site_name", "coordinate_frame", "survey_method"),
        "survey_metadata", batch_missing, batch_issues,
    )
    if not _filled(metadata.get("survey_date")):
        batch_missing.append("survey_date")
    elif not isinstance(metadata.get("survey_date"), str):
        batch_issues.append("INVALID_SURVEY_DATE_TYPE")
    if data.get("unit") != "mm":
        batch_issues.append("UNSUPPORTED_OR_UNDECLARED_COORDINATE_UNIT")
    if (
        isinstance(metadata.get("survey_date"), str)
        and _filled(metadata.get("survey_date"))
        and _iso_date(metadata.get("survey_date")) is None
    ):
        batch_issues.append("INVALID_SURVEY_DATE")
    station_or_setup_id = metadata.get("station_or_setup_id")
    station_or_setup_evidence_reference = metadata.get("station_or_setup_evidence_reference")
    if _filled(station_or_setup_id):
        if not isinstance(station_or_setup_id, str):
            batch_issues.append("INVALID_STATION_OR_SETUP_ID_TYPE")
        if not isinstance(station_or_setup_evidence_reference, str) or not station_or_setup_evidence_reference.strip():
            batch_missing.append("survey_metadata.station_or_setup_evidence_reference")
    elif _filled(station_or_setup_evidence_reference):
        if not isinstance(station_or_setup_evidence_reference, str):
            batch_issues.append("INVALID_STATION_OR_SETUP_EVIDENCE_REFERENCE_TYPE")
        else:
            batch_issues.append("STATION_OR_SETUP_EVIDENCE_WITHOUT_ID")
    coordinate_estimator = metadata.get("coordinate_estimator")
    coordinate_estimator_evidence = metadata.get("coordinate_estimator_evidence_reference")
    supported_coordinate_estimators = {"SINGLE_OBSERVATION", "ARITHMETIC_MEAN"}
    if _filled(coordinate_estimator) and (
        not isinstance(coordinate_estimator, str)
        or coordinate_estimator not in supported_coordinate_estimators
    ):
        batch_issues.append("UNSUPPORTED_COORDINATE_ESTIMATOR")
    if coordinate_estimator == "ARITHMETIC_MEAN":
        if coordinate_estimator_evidence is None or (
            isinstance(coordinate_estimator_evidence, str) and not coordinate_estimator_evidence.strip()
        ):
            batch_missing.append("survey_metadata.coordinate_estimator_evidence_reference")
        elif not isinstance(coordinate_estimator_evidence, str):
            batch_issues.append("INVALID_COORDINATE_ESTIMATOR_EVIDENCE_REFERENCE_TYPE")
    elif _filled(coordinate_estimator_evidence):
        if not isinstance(coordinate_estimator_evidence, str):
            batch_issues.append("INVALID_COORDINATE_ESTIMATOR_EVIDENCE_REFERENCE_TYPE")
        else:
            batch_issues.append("COORDINATE_ESTIMATOR_EVIDENCE_WITHOUT_ARITHMETIC_MEAN")
    if data.get("schema") != "tr24x5_v3_geometric_measurement_batch_v1":
        batch_issues.append("UNKNOWN_MEASUREMENT_BATCH_SCHEMA")

    coordinate_bounds, bounds_missing, bounds_issues = _audit_coordinate_bounds(
        data.get("coordinate_bounds")
    )
    batch_missing.extend(bounds_missing)
    batch_issues.extend(bounds_issues)
    instruments, instrument_issues = _instrument_audit(data.get("instruments", []))
    criteria, criteria_missing, criteria_issues = _audit_acceptance_criteria(
        data.get("acceptance_criteria", {})
    )
    batch_missing.extend(f"acceptance_criteria.{field}" for field in criteria_missing)
    batch_issues.extend(criteria_issues)

    measurements = data.get("measurements")
    if measurements is None:
        batch_missing.append("measurements")
        measurements = []
    elif not isinstance(measurements, list):
        batch_issues.append("MEASUREMENTS_NOT_A_LIST")
        measurements = []
    seen_ids: set[str] = set()
    records: list[dict[str, Any]] = []
    point_groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for index, item in enumerate(measurements):
        record_missing: list[str] = []
        record_issues: list[str] = []
        quality_limit_failures: list[str] = []
        if not isinstance(item, dict):
            records.append({
                "record_index": index, "measurement_id": None, "point_id": None,
                "feature_id": None, "measured_at": None,
                "measurement_session_id": None,
                "operating_conditions_reference": None,
                "measured_by": None, "measurement_method": None,
                "instrument_id": None,
                "calibration_status": "NOT_ASSESSED",
                "instrument_resolution_mm": None,
                "instrument_resolution_source_reference": None,
                "calibration_certificate_reference": None,
                "xyz_mm": None,
                "estimated_uncertainty_mm": None, "uncertainty_basis": None,
                "uncertainty_type": None, "uncertainty_coverage_factor": None,
                "evidence_reference": None, "uncertainty_evidence_reference": None,
                "record_status": "INVALID_MEASUREMENT_RECORD", "missing_fields": [],
                "issues": ["MEASUREMENT_NOT_AN_OBJECT"], "quality_limit_failures": [],
            })
            continue
        measurement_id = item.get("measurement_id")
        point_id = item.get("point_id")
        feature_id = item.get("feature_id")
        _required_text_fields(
            item,
            (
                "measurement_id", "point_id", "feature_id", "measured_by",
                "measurement_session_id", "operating_conditions_reference",
                "instrument_id", "measurement_method", "evidence_reference",
            ),
            "", record_missing, record_issues,
        )
        if not _filled(item.get("measured_at")):
            record_missing.append("measured_at")
        uncertainty_value_supplied = _filled(item.get("estimated_uncertainty_mm"))
        uncertainty_metadata_fields = (
            "uncertainty_basis", "uncertainty_type", "uncertainty_evidence_reference"
        )
        if uncertainty_value_supplied:
            for field in uncertainty_metadata_fields:
                if not _filled(item.get(field)):
                    record_missing.append(field)
        elif criteria.get("maximum_estimated_uncertainty_mm") is not None:
            record_missing.extend(("estimated_uncertainty_mm", *uncertainty_metadata_fields))
        elif any(_filled(item.get(field)) for field in (*uncertainty_metadata_fields, "uncertainty_coverage_factor")):
            record_issues.append("UNCERTAINTY_METADATA_WITHOUT_ESTIMATED_UNCERTAINTY")
        if (
            measurement_id is None
            or (isinstance(measurement_id, str) and not measurement_id.strip())
        ):
            measurement_id_norm = None
        elif not isinstance(measurement_id, str):
            record_issues.append("INVALID_MEASUREMENT_ID")
            measurement_id_norm = None
        else:
            measurement_id_norm = measurement_id.strip()
            if measurement_id_norm in seen_ids:
                record_issues.append("DUPLICATE_MEASUREMENT_ID")
            seen_ids.add(measurement_id_norm)
        if _filled(item.get("measured_at")) and _iso_date(item.get("measured_at")) is None:
            record_issues.append("INVALID_MEASUREMENT_DATE")
        measured_date = _iso_date(item.get("measured_at"))
        xyz = _point3(item.get("xyz_mm"))
        if xyz is None:
            if item.get("xyz_mm") is None:
                record_missing.append("xyz_mm")
            else:
                record_issues.append("INVALID_XYZ_MM")
        elif coordinate_bounds is not None:
            lower = coordinate_bounds["bounds_min_xyz_mm"]
            upper = coordinate_bounds["bounds_max_xyz_mm"]
            if any(value < lower[axis] or value > upper[axis] for axis, value in enumerate(xyz)):
                quality_limit_failures.append("COORDINATE_OUTSIDE_DECLARED_BOUNDS")
        uncertainty = _finite_number(item.get("estimated_uncertainty_mm"), nonnegative=True)
        if _filled(item.get("estimated_uncertainty_mm")) and uncertainty is None:
            record_issues.append("INVALID_ESTIMATED_UNCERTAINTY_MM")
        basis = item.get("uncertainty_basis")
        if _filled(basis) and (not isinstance(basis, str) or basis not in UNCERTAINTY_BASES):
            record_issues.append("UNKNOWN_UNCERTAINTY_BASIS")
        uncertainty_evidence_reference = item.get("uncertainty_evidence_reference")
        if _filled(uncertainty_evidence_reference) and not isinstance(uncertainty_evidence_reference, str):
            record_issues.append("INVALID_UNCERTAINTY_EVIDENCE_REFERENCE_TYPE")
        uncertainty_type = item.get("uncertainty_type")
        if _filled(uncertainty_type) and (
            not isinstance(uncertainty_type, str) or uncertainty_type not in UNCERTAINTY_TYPES
        ):
            record_issues.append("UNKNOWN_UNCERTAINTY_TYPE")
        coverage_factor = item.get("uncertainty_coverage_factor")
        if uncertainty_type == "EXPANDED_UNCERTAINTY":
            if not _filled(coverage_factor):
                record_missing.append("uncertainty_coverage_factor")
            elif _finite_number(coverage_factor, positive=True) is None:
                record_issues.append("INVALID_UNCERTAINTY_COVERAGE_FACTOR")
        elif _filled(coverage_factor):
            record_issues.append("COVERAGE_FACTOR_ONLY_ALLOWED_FOR_EXPANDED_UNCERTAINTY")
        limit_uncertainty_type = criteria.get("maximum_estimated_uncertainty_type")
        uncertainty_limit = criteria.get("maximum_estimated_uncertainty_mm")
        uncertainty_limit_comparable = (
            uncertainty_limit is not None
            and isinstance(uncertainty_type, str)
            and uncertainty_type in UNCERTAINTY_TYPES
            and isinstance(limit_uncertainty_type, str)
            and limit_uncertainty_type in UNCERTAINTY_TYPES
            and uncertainty_type == limit_uncertainty_type
        )
        if (
            uncertainty_limit is not None
            and isinstance(uncertainty_type, str)
            and uncertainty_type in UNCERTAINTY_TYPES
            and isinstance(limit_uncertainty_type, str)
            and limit_uncertainty_type in UNCERTAINTY_TYPES
            and uncertainty_type != limit_uncertainty_type
        ):
            record_missing.append("uncertainty_type_comparable_to_declared_limit")
        if (
            isinstance(point_id, str) and point_id.strip()
            and isinstance(feature_id, str) and feature_id.strip()
        ):
            point_key = (point_id.strip(), feature_id.strip())
        else:
            point_key = None

        instrument_id = item.get("instrument_id")
        instrument = (
            instruments.get(instrument_id.strip())
            if isinstance(instrument_id, str) else None
        )
        calibration_status = "BLOCKED_INSTRUMENT_NOT_REGISTERED"
        if instrument is not None:
            if instrument["instrument_record_status"] == "INVALID_INSTRUMENT_RECORD":
                calibration_status = "INVALID_INSTRUMENT_RECORD"
                record_issues.extend(instrument["instrument_issues"])
            elif instrument["instrument_missing_fields"]:
                calibration_status = "BLOCKED_INCOMPLETE_INSTRUMENT_RECORD"
                record_missing.extend(
                    f"instrument.{field}" for field in instrument["instrument_missing_fields"]
                )
            elif measured_date is not None:
                cal_start = instrument["calibration_date_parsed"]
                cal_end = instrument["calibration_valid_until_parsed"]
                if (
                    cal_start and cal_end and cal_start <= measured_date <= cal_end
                    and _filled(instrument.get("calibration_certificate_reference"))
                ):
                    calibration_status = "DOCUMENTED_CALIBRATION_INTERVAL_COVERS_MEASUREMENT_DATE"
                elif cal_start and measured_date < cal_start:
                    calibration_status = "MEASUREMENT_PRECEDES_CALIBRATION"
                    record_issues.append("MEASUREMENT_PRECEDES_CALIBRATION_DATE")
                elif cal_end and measured_date > cal_end:
                    calibration_status = "CALIBRATION_EXPIRED_ON_MEASUREMENT_DATE"
                    record_issues.append("INSTRUMENT_CALIBRATION_EXPIRED_ON_MEASUREMENT_DATE")
                else:
                    calibration_status = "BLOCKED_CALIBRATION_DATE_UNVERIFIED"
                    record_missing.append("instrument.calibration_validity_for_measurement_date")
            else:
                calibration_status = "BLOCKED_MEASUREMENT_DATE_UNVERIFIED"
        else:
            record_missing.append("registered_instrument")

        if uncertainty is not None and uncertainty_limit_comparable:
            if uncertainty > uncertainty_limit:
                quality_limit_failures.append("ESTIMATED_UNCERTAINTY_EXCEEDS_DECLARED_LIMIT")
        if record_issues:
            status = "INVALID_MEASUREMENT_RECORD"
        elif record_missing:
            status = "BLOCKED_INCOMPLETE_MEASUREMENT_RECORD"
        else:
            status = "MEASUREMENT_RECORD_COMPLETE_REVIEW_REQUIRED"
        record = {
            "record_index": index,
            "measurement_id": measurement_id_norm,
            "point_id": point_id.strip() if isinstance(point_id, str) else point_id,
            "feature_id": feature_id.strip() if isinstance(feature_id, str) else feature_id,
            "measured_at": item.get("measured_at"),
            "measurement_session_id": (
                item["measurement_session_id"].strip()
                if isinstance(item.get("measurement_session_id"), str)
                else item.get("measurement_session_id")
            ),
            "operating_conditions_reference": (
                item["operating_conditions_reference"].strip()
                if isinstance(item.get("operating_conditions_reference"), str)
                else item.get("operating_conditions_reference")
            ),
            "measured_by": (
                item["measured_by"].strip()
                if isinstance(item.get("measured_by"), str) else item.get("measured_by")
            ),
            "measurement_method": (
                item["measurement_method"].strip()
                if isinstance(item.get("measurement_method"), str) else item.get("measurement_method")
            ),
            "instrument_id": instrument_id.strip() if isinstance(instrument_id, str) else instrument_id,
            "calibration_status": calibration_status,
            "instrument_resolution_mm": (
                instrument.get("resolution_mm_parsed") if instrument else None
            ),
            "instrument_resolution_source_reference": (
                instrument.get("resolution_source_reference") if instrument else None
            ),
            "calibration_certificate_reference": (
                instrument.get("calibration_certificate_reference") if instrument else None
            ),
            "xyz_mm": xyz,
            "estimated_uncertainty_mm": uncertainty,
            "uncertainty_basis": basis,
            "uncertainty_type": uncertainty_type,
            "uncertainty_coverage_factor": (
                _finite_number(coverage_factor, positive=True)
                if uncertainty_type == "EXPANDED_UNCERTAINTY" else None
            ),
            "evidence_reference": item.get("evidence_reference"),
            "uncertainty_evidence_reference": item.get("uncertainty_evidence_reference"),
            "record_status": status,
            "missing_fields": record_missing,
            "issues": record_issues,
            "quality_limit_failures": quality_limit_failures,
        }
        records.append(record)
        if point_key is not None:
            point_groups[point_key].append(record)

    point_results: list[dict[str, Any]] = []
    repeatability_failures = 0
    repetition_shortfalls = 0
    for (point_id, feature_id), group in sorted(point_groups.items()):
        valid_records = [
            record for record in group
            if record["record_status"] == "MEASUREMENT_RECORD_COMPLETE_REVIEW_REQUIRED"
            and record["xyz_mm"] is not None
        ]

        # A repeatability group holds the specified conditions fixed. The batch
        # site is common to all records; the remaining VIM conditions are explicit.
        condition_groups: dict[tuple[str, str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
        for record in valid_records:
            condition_key = (
                record["measured_at"],
                record["measurement_session_id"],
                record["measured_by"],
                record["instrument_id"],
                record["measurement_method"],
                record["operating_conditions_reference"],
            )
            condition_groups[condition_key].append(record)

        repeatability_group_results: list[dict[str, Any]] = []
        repeatability_ranges: list[float] = []
        total_pairwise_comparisons = 0
        invalid_repeatability_group = False
        maximum_group_measurement_count = 0
        for condition_key, condition_records in sorted(condition_groups.items()):
            points = [record["xyz_mm"] for record in condition_records]
            group_range = None
            comparisons = 0
            if len(points) >= 2:
                distances = [
                    math.hypot(*(a[axis] - b[axis] for axis in range(3)))
                    for index, a in enumerate(points)
                    for b in points[index + 1:]
                ]
                if any(not math.isfinite(value) for value in distances):
                    group_status = "INVALID_NONFINITE_REPEATABILITY_RESULT"
                    invalid_repeatability_group = True
                else:
                    group_range = max(distances)
                    comparisons = len(distances)
                    group_status = "REPEATABILITY_COMPUTED"
                    repeatability_ranges.append(group_range)
                    total_pairwise_comparisons += comparisons
            else:
                group_status = "NOT_COMPUTABLE_SINGLE_MEASUREMENT"
            maximum_group_measurement_count = max(maximum_group_measurement_count, len(points))
            covariance_result = _repeatability_covariance(points) if len(points) >= 2 else None
            if len(points) >= 2 and covariance_result is None:
                group_status = "INVALID_NONFINITE_REPEATABILITY_COVARIANCE_RESULT"
                invalid_repeatability_group = True
            repeatability_group_results.append({
                "measured_at": condition_key[0],
                "measurement_session_id": condition_key[1],
                "measured_by": condition_key[2],
                "instrument_id": condition_key[3],
                "measurement_method": condition_key[4],
                "operating_conditions_reference": condition_key[5],
                "measurement_count": len(condition_records),
                "measurement_ids": [record["measurement_id"] for record in condition_records],
                "pairwise_comparison_count": comparisons,
                "repeatability_range_mm": group_range,
                "repeatability_covariance_status": (
                    "ESTIMATED_FROM_REPEATED_OBSERVATIONS_REVIEW_REQUIRED"
                    if covariance_result is not None else "NOT_COMPUTABLE"
                ),
                **(covariance_result or {
                    "observed_arithmetic_mean_xyz_mm": None,
                    "repeatability_sample_covariance_mm2": None,
                    "arithmetic_mean_covariance_mm2": None,
                    "repeatability_sample_standard_deviation_xyz_mm": None,
                    "arithmetic_mean_standard_error_xyz_mm": None,
                    "coordinate_correlation_matrix": None,
                    "zero_observed_variance_axes": [],
                    "covariance_source_model_eligibility": "NOT_COMPUTABLE",
                    "covariance_estimator": None,
                    "sample_covariance_degrees_of_freedom": None,
                    "sample_covariance_rank_upper_bound": None,
                    "mean_covariance_rule": None,
                }),
                "repeatability_status": group_status,
            })

        repeatability = max(repeatability_ranges, default=None)
        repeatability_status = (
            "INVALID_NONFINITE_REPEATABILITY_RESULT" if invalid_repeatability_group
            else "REPEATABILITY_COMPUTED" if repeatability_ranges
            else "NOT_COMPUTABLE_NO_REPEATED_CONDITIONS"
            if len(valid_records) >= 2
            else "NOT_COMPUTABLE_SINGLE_MEASUREMENT"
        )
        minimum_repetitions = criteria.get("minimum_repetitions_per_point", 1)
        if maximum_group_measurement_count < minimum_repetitions:
            repetition_shortfalls += 1
        if repeatability is not None and criteria.get("maximum_repeatability_range_mm") is not None:
            if repeatability > criteria["maximum_repeatability_range_mm"]:
                repeatability_failures += 1
                repeatability_status = "REPEATABILITY_EXCEEDS_DECLARED_LIMIT"
        point_results.append({
            "point_id": point_id,
            "feature_id": feature_id,
            "measurement_count": len(group),
            "complete_coordinate_count": len(valid_records),
            "repeatability_group_count": len(condition_groups),
            "repeatability_assessed_group_count": len(repeatability_ranges),
            "max_measurements_in_one_repeatability_group": maximum_group_measurement_count,
            "pairwise_comparison_count": total_pairwise_comparisons,
            "repeatability_range_mm": repeatability,
            "repeatability_group_results": repeatability_group_results,
            "uncertainty_types": sorted({
                record["uncertainty_type"] for record in valid_records
                if record["uncertainty_type"] in UNCERTAINTY_TYPES
            }),
            "maximum_estimated_uncertainty_mm": (
                max(
                    (record["estimated_uncertainty_mm"] for record in valid_records
                     if record["estimated_uncertainty_mm"] is not None),
                    default=None,
                )
                if len({record["uncertainty_type"] for record in valid_records}) == 1
                else None
            ),
            "minimum_repetitions_required": minimum_repetitions,
            "repeatability_status": repeatability_status,
            "repetition_requirement_met": maximum_group_measurement_count >= minimum_repetitions,
        })

    invalid_count = sum(
        record["record_status"] == "INVALID_MEASUREMENT_RECORD" for record in records
    )
    invalid_instrument_count = sum(
        item["status"] in {"INVALID_INSTRUMENT_RECORD", "INVALID_INSTRUMENT_REGISTER"}
        for item in instrument_issues
    )
    incomplete_instrument_count = sum(
        item["status"] == "INCOMPLETE_INSTRUMENT_RECORD" for item in instrument_issues
    )
    invalid_repeatability_count = sum(
        item["repeatability_status"] == "INVALID_NONFINITE_REPEATABILITY_RESULT"
        or any(
            group["repeatability_status"] == "INVALID_NONFINITE_REPEATABILITY_COVARIANCE_RESULT"
            for group in item["repeatability_group_results"]
        )
        for item in point_results
    )
    blocked_count = sum(
        record["record_status"] == "BLOCKED_INCOMPLETE_MEASUREMENT_RECORD"
        for record in records
    )
    complete_count = sum(
        record["record_status"] == "MEASUREMENT_RECORD_COMPLETE_REVIEW_REQUIRED"
        for record in records
    )
    failed_uncertainty = sum(
        "ESTIMATED_UNCERTAINTY_EXCEEDS_DECLARED_LIMIT" in record["quality_limit_failures"]
        for record in records
    )
    failed_coordinate_bounds = sum(
        "COORDINATE_OUTSIDE_DECLARED_BOUNDS" in record["quality_limit_failures"]
        for record in records
    )
    criteria_declared = (
        coordinate_bounds is not None
        or any(
            criteria.get(key) is not None
            for key in ("maximum_estimated_uncertainty_mm", "maximum_repeatability_range_mm")
        )
    )
    if batch_issues or invalid_count or invalid_instrument_count or invalid_repeatability_count:
        batch_status = "INVALID_MEASUREMENT_DATA"
    elif not records:
        batch_status = "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"
    elif batch_missing or blocked_count or incomplete_instrument_count or repetition_shortfalls:
        batch_status = "BLOCKED_INCOMPLETE_MEASUREMENT_DATA"
    elif failed_uncertainty or repeatability_failures:
        batch_status = "FAILS_DECLARED_QUALITY_LIMITS"
    elif criteria_declared:
        batch_status = "MEETS_DECLARED_QUALITY_LIMITS_REVIEW_REQUIRED"
    else:
        batch_status = "COMPLETE_RECORDS_REVIEW_REQUIRED_NO_ACCEPTANCE_LIMITS"

    all_repeatability_groups = [
        group
        for point in point_results
        for group in point["repeatability_group_results"]
    ]
    covariance_estimated_count = sum(
        group["repeatability_covariance_status"] == "ESTIMATED_FROM_REPEATED_OBSERVATIONS_REVIEW_REQUIRED"
        for group in all_repeatability_groups
    )
    covariance_zero_axis_count = sum(
        bool(group.get("zero_observed_variance_axes")) for group in all_repeatability_groups
    )
    covariance_not_computable_count = sum(
        group["repeatability_covariance_status"] == "NOT_COMPUTABLE"
        for group in all_repeatability_groups
    )

    result = {
        "schema": "tr24x5_v3_geometric_measurement_quality_audit_v1",
        "source_schema": data.get("schema"),
        "measurement_batch_id": data.get("measurement_batch_id"),
        "site_name": metadata.get("site_name"),
        "station_or_setup_id": station_or_setup_id.strip() if isinstance(station_or_setup_id, str) and station_or_setup_id.strip() else None,
        "station_or_setup_evidence_reference": station_or_setup_evidence_reference.strip() if isinstance(station_or_setup_evidence_reference, str) and station_or_setup_evidence_reference.strip() else None,
        "survey_date": metadata.get("survey_date"),
        "surveyor": metadata.get("surveyed_by"),
        "coordinate_frame": metadata.get("coordinate_frame"),
        "coordinate_estimator": coordinate_estimator or None,
        "coordinate_estimator_evidence_reference": (
            coordinate_estimator_evidence.strip()
            if isinstance(coordinate_estimator_evidence, str) else None
        ),
        "unit": data.get("unit"),
        "batch_status": batch_status,
        "batch_missing_fields": sorted(set(batch_missing)),
        "batch_issues": sorted(set(batch_issues)),
        "measurement_count": len(records),
        "complete_measurement_count": complete_count,
        "blocked_measurement_count": blocked_count,
        "invalid_measurement_count": invalid_count,
        "instrument_count": len(instruments),
        "instrument_results": [
            {
                "instrument_id": instrument_id,
                "instrument_type": instrument.get("instrument_type"),
                "manufacturer": instrument.get("manufacturer"),
                "model": instrument.get("model"),
                "serial_number": instrument.get("serial_number"),
                "resolution_mm": instrument.get("resolution_mm_parsed"),
                "resolution_source_reference": instrument.get("resolution_source_reference"),
                "calibration_date": instrument.get("calibration_date"),
                "calibration_valid_until": instrument.get("calibration_valid_until"),
                "calibration_certificate_reference": (
                    instrument.get("calibration_certificate_reference")
                ),
                "status": instrument.get("instrument_record_status"),
                "missing_fields": instrument.get("instrument_missing_fields", []),
                "issues": instrument.get("instrument_issues", []),
            }
            for instrument_id, instrument in sorted(instruments.items())
        ],
        "instrument_issue_count": len(instrument_issues),
        "invalid_instrument_count": invalid_instrument_count,
        "incomplete_instrument_count": incomplete_instrument_count,
        "invalid_repeatability_point_count": invalid_repeatability_count,
        "instrument_issues": instrument_issues,
        "point_count": len(point_results),
        "repeatability_group_count": len(all_repeatability_groups),
        "repeatability_covariance_estimated_group_count": covariance_estimated_count,
        "repeatability_covariance_groups_with_zero_observed_variance_axes": covariance_zero_axis_count,
        "repeatability_covariance_not_computable_group_count": covariance_not_computable_count,
        "points_below_minimum_repetitions": repetition_shortfalls,
        "records_exceeding_uncertainty_limit": failed_uncertainty,
        "records_outside_declared_coordinate_bounds": failed_coordinate_bounds,
        "coordinate_bounds": coordinate_bounds,
        "points_exceeding_repeatability_limit": repeatability_failures,
        "acceptance_criteria": criteria,
        "acceptance_criteria_declared": criteria_declared,
        "measurement_results": records,
        "point_results": point_results,
        "metrology_certification": False,
        "engineering_release_authorized": False,
        "limitations": [
            "This audit checks record completeness, instrument calibration dates, numerical "
            "validity, and only the quality limits explicitly declared in the input.",
            "A calibration date within its stated validity interval does not independently verify "
            "the certificate, instrument condition, operator competence, method suitability, "
            "or measurement traceability.",
            "Estimated uncertainty is accepted as supplied with its basis and evidence; "
            "this script does not derive a metrological uncertainty budget.",
            "Repeatability groups require the same declared date, session, operator, instrument, "
            "method, operating-conditions reference and batch site. The audit cannot independently "
            "verify that those conditions were physically held constant or that the session was short.",
            "Measurements under changed conditions are not pooled as repeatability; this audit does "
            "not calculate intermediate precision or reproducibility.",
            "Within-group covariance is estimated from repeated observations using the unbiased "
            "sample covariance (n-1). It describes within-session coordinate scatter only and "
            "does not include common calibration, datum, scale, alignment, thermal or other "
            "systematic effects.",
            "The covariance of an arithmetic mean is reported as S/n, but it is applicable only "
            "when the registered coordinate is actually the arithmetic mean of the listed repeats "
            "and the observations can reasonably be treated as independent within that group.",
            "No probability distribution or normality assumption is inferred from the repeatability "
            "sample covariance; an uncertainty source model requires separate technical review.",
            "Meeting declared data-quality limits is not metrology certification, geometric "
            "acceptance, structural validation, or engineering release.",
        ],
    }
    return _json_safe(result)


def build() -> dict[str, Any]:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    result = audit(data)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    fields = [
        "record_index", "measurement_id", "point_id", "feature_id", "measured_at",
        "measurement_session_id", "operating_conditions_reference",
        "measured_by", "measurement_method",
        "instrument_id", "calibration_status", "instrument_resolution_mm",
        "instrument_resolution_source_reference", "calibration_certificate_reference",
        "x_mm", "y_mm", "z_mm",
        "estimated_uncertainty_mm", "uncertainty_basis", "uncertainty_type",
        "uncertainty_coverage_factor", "evidence_reference",
        "uncertainty_evidence_reference", "record_status", "missing_fields", "issues",
        "quality_limit_failures",
    ]
    with OUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for record in result["measurement_results"]:
            xyz = record["xyz_mm"] or [None, None, None]
            writer.writerow({
                "record_index": record["record_index"], "measurement_id": record["measurement_id"],
                "point_id": record["point_id"], "feature_id": record["feature_id"],
                "measured_at": record["measured_at"],
                "measurement_session_id": record["measurement_session_id"],
                "operating_conditions_reference": record["operating_conditions_reference"],
                "measured_by": record["measured_by"],
                "measurement_method": record["measurement_method"],
                "instrument_id": record["instrument_id"],
                "calibration_status": record["calibration_status"],
                "instrument_resolution_mm": record["instrument_resolution_mm"],
                "instrument_resolution_source_reference": (
                    record["instrument_resolution_source_reference"]
                ),
                "calibration_certificate_reference": (
                    record["calibration_certificate_reference"]
                ),
                "x_mm": xyz[0],
                "y_mm": xyz[1],
                "z_mm": xyz[2],
                "estimated_uncertainty_mm": record["estimated_uncertainty_mm"],
                "uncertainty_basis": record["uncertainty_basis"],
                "uncertainty_type": record["uncertainty_type"],
                "uncertainty_coverage_factor": record["uncertainty_coverage_factor"],
                "evidence_reference": record["evidence_reference"],
                "uncertainty_evidence_reference": record["uncertainty_evidence_reference"],
                "record_status": record["record_status"],
                "missing_fields": ";".join(record["missing_fields"]),
                "issues": ";".join(record["issues"]),
                "quality_limit_failures": ";".join(record["quality_limit_failures"]),
            })
    repeatability_fields = [
        "point_id", "feature_id", "measured_at", "measurement_session_id",
        "measured_by", "instrument_id", "measurement_method",
        "operating_conditions_reference", "measurement_count", "measurement_ids",
        "pairwise_comparison_count", "repeatability_range_mm",
        "repeatability_covariance_status", "observed_arithmetic_mean_xyz_mm",
        "repeatability_sample_covariance_mm2", "arithmetic_mean_covariance_mm2",
        "repeatability_sample_standard_deviation_xyz_mm",
        "arithmetic_mean_standard_error_xyz_mm", "coordinate_correlation_matrix",
        "zero_observed_variance_axes", "covariance_source_model_eligibility",
        "covariance_estimator", "sample_covariance_degrees_of_freedom",
        "sample_covariance_rank_upper_bound", "mean_covariance_rule", "repeatability_status",
    ]
    with OUT_REPEATABILITY_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=repeatability_fields, lineterminator="\n")
        writer.writeheader()
        for point in result["point_results"]:
            for group in point["repeatability_group_results"]:
                writer.writerow({
                    key: (
                        json.dumps(value, ensure_ascii=False, allow_nan=False)
                        if isinstance(value, (list, dict)) else value
                    )
                    for key, value in {
                        "point_id": point["point_id"],
                        "feature_id": point["feature_id"],
                        **group,
                    }.items()
                })
    print(
        f"{result['batch_status']}: "
        f"{result['complete_measurement_count']}/{result['measurement_count']} "
        f"complete measurement records; {result['point_count']} points"
    )
    return result


if __name__ == "__main__":
    build()
