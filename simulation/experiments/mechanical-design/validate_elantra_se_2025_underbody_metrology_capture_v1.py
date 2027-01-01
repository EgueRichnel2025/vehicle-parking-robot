#!/usr/bin/env python3
"""Validate a traceable Elantra underbody geometry capture package.

Completeness only. This tool does not infer geometry, accept measurements,
approve clearance, or authorize vehicle support, fabrication, or operation.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "cad/reports/vehicle/elantra_se_2025_underbody_metrology_capture_template_v1.json"
REPORT = ROOT / "cad/reports/vehicle/elantra_se_2025_underbody_metrology_capture_validation_v1.json"

IDENTITY_FIELDS = (
    "model_year", "trim", "market", "powertrain", "transmission", "body_code",
    "production_date", "build_id_or_restricted_reference",
)
SURVEY_FIELDS = (
    "survey_date", "location", "operator_id", "vehicle_load_state",
    "fuel_state", "occupants_and_cargo", "installed_options_and_removed_parts",
    "tire_make_model_size_condition_pressure", "steering_and_suspension_state",
    "support_method_and_vehicle_stability", "ground_or_lift_reference_condition",
)
FRAME_FIELDS = (
    "frame_id", "origin_definition", "x_axis_definition", "y_axis_definition",
    "z_axis_definition", "gravity_reference_method", "registration_method",
    "registration_report_ref", "instrument_id", "calibration_certificate_ref",
)
FEATURE_STATUSES = {
    "measured", "oem_controlled_dimension", "photo_identification_only",
    "model_proxy_only", "unknown_not_accessible", "not_measured", "not_applicable",
}
MEASURED_KINDS = {"scalar", "point_xyz", "surface_capture"}
DIMENSION_TYPES = {
    "actual_linear", "projected", "coordinate", "diameter", "thickness",
    "angle", "profile", "other", "not_applicable",
}


def feature_template() -> dict[str, Any]:
    return {
        "feature_id": None,
        "description": None,
        "feature_kind": "scalar",
        "dimension_type": "not_applicable",
        "unit": None,
        "capture_status": "not_measured",
        "readings": [],
        "capture_file_refs": [],
        "capture_report_ref": None,
        "method": None,
        "instrument_id": None,
        "instrument_resolution": None,
        "expanded_uncertainty": None,
        "calibration_certificate_ref": None,
        "datum_ref": None,
        "evidence_refs": [],
        "endpoint_refs": [],
        "source_authority": None,
        "source_document_ref": None,
        "source_revision": None,
        "source_page_or_section": None,
        "vehicle_applicability_basis": None,
        "exception_reason": None,
        "not_applicable_reviewed_by": None,
        "not_applicable_reviewed_on": None,
    }


def component_template() -> dict[str, Any]:
    return {
        "component_id": None,
        "component_description": None,
        "vehicle_location": None,
        "variant_or_part_identity": None,
        "identity_evidence_refs": [],
        "visibility_and_access_notes": None,
        "photo_refs": [],
        "features": [],
    }


def build_template() -> dict[str, Any]:
    return {
        "schema_id": "elantra_se_2025_underbody_metrology_capture_v1",
        "schema_version": 1,
        "record_status": "NOT_MEASURED",
        "authority": "GEOMETRY_CAPTURE_ONLY_NOT_CLEARANCE_OR_SUPPORT_AUTHORITY",
        "vehicle_identity": {
            "identity_status": "unconfirmed",
            **{key: None for key in IDENTITY_FIELDS},
            "identity_evidence_refs": [],
        },
        "survey_state": {key: None for key in SURVEY_FIELDS},
        "frame_registration": {
            **{key: None for key in FRAME_FIELDS},
            "primary_control_point_refs": [],
            "independent_check_point_refs": [],
            "independent_check_residuals_mm": [],
            "expanded_registration_uncertainty_mm": None,
            "datum_photo_refs": [],
        },
        "components": [],
        "capture_rules": {
            "minimum_independent_scalar_or_point_readings": 3,
            "independent_frame_check_points_must_not_be_fit_points": True,
            "note": (
                "Empty template only. No vehicle geometry is pre-populated. "
                "Three repeat readings document repeatability, not a manufacturing tolerance."
            ),
        },
    }


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _known_text(value: Any) -> bool:
    if not _nonempty(value):
        return False
    normalized = value.strip().lower()
    return not (
        normalized == "unknown" or normalized.startswith(("unknown:", "unknown -", "unknown —",
        "not known", "not confirmed", "provisional", "n/a", "not applicable"))
    )


def _string_list(value: Any, *, minimum: int = 1) -> bool:
    return (
        isinstance(value, list) and len(value) >= minimum
        and all(_nonempty(item) for item in value)
        and len(value) == len(set(value))
    )


def _iso_date(value: Any) -> bool:
    if not _nonempty(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _check_measurement_metadata(feature: dict[str, Any], label: str, issues: list[str]) -> None:
    for key in ("method", "instrument_id", "calibration_certificate_ref", "datum_ref"):
        if not _nonempty(feature.get(key)):
            issues.append(f"{label}.{key}: required for measured data")
    if not _finite(feature.get("instrument_resolution")) or feature["instrument_resolution"] <= 0:
        issues.append(f"{label}.instrument_resolution: positive value required")
    if not _finite(feature.get("expanded_uncertainty")) or feature["expanded_uncertainty"] < 0:
        issues.append(f"{label}.expanded_uncertainty: non-negative value required")
    if not _string_list(feature.get("evidence_refs")):
        issues.append(f"{label}.evidence_refs: at least one unique evidence reference required")


def validate_feature(feature: Any, label: str, issues: list[str]) -> bool:
    if not isinstance(feature, dict):
        issues.append(f"{label}: object required")
        return False
    start = len(issues)
    if not _nonempty(feature.get("feature_id")) or not _nonempty(feature.get("description")):
        issues.append(f"{label}: feature_id and description required")
    kind = feature.get("feature_kind")
    status = feature.get("capture_status")
    dimension_type = feature.get("dimension_type")
    if kind not in MEASURED_KINDS:
        issues.append(f"{label}.feature_kind: must be scalar, point_xyz or surface_capture")
    if status not in FEATURE_STATUSES:
        issues.append(f"{label}.capture_status: unsupported status")
    if dimension_type not in DIMENSION_TYPES:
        issues.append(f"{label}.dimension_type: unsupported dimension type")

    if status == "measured":
        if kind == "scalar":
            if dimension_type in {"coordinate", "profile", "not_applicable"}:
                issues.append(f"{label}.dimension_type: scalar feature requires a scalar dimension type")
            if not _nonempty(feature.get("unit")):
                issues.append(f"{label}.unit: required")
            readings = feature.get("readings")
            if not isinstance(readings, list) or len(readings) != 3 or not all(_finite(v) for v in readings):
                issues.append(f"{label}.readings: exactly three finite scalar readings required")
            if dimension_type in {"actual_linear", "projected"}:
                endpoints = feature.get("endpoint_refs")
                if not _string_list(endpoints, minimum=2) or len(endpoints) != 2:
                    issues.append(f"{label}.endpoint_refs: two distinct endpoint references required")
        elif kind == "point_xyz":
            if feature.get("unit") != "mm" or dimension_type != "coordinate":
                issues.append(f"{label}: point_xyz requires unit mm and dimension_type coordinate")
            readings = feature.get("readings")
            valid = isinstance(readings, list) and len(readings) == 3
            if valid:
                valid = all(
                    isinstance(point, dict) and all(_finite(point.get(axis)) for axis in ("x", "y", "z"))
                    for point in readings
                )
            if not valid:
                issues.append(f"{label}.readings: exactly three finite XYZ readings required")
        elif kind == "surface_capture":
            if dimension_type != "profile" or feature.get("unit") not in (None, "mm"):
                issues.append(f"{label}: surface_capture requires profile dimension_type and optional mm unit")
            if not _string_list(feature.get("capture_file_refs")):
                issues.append(f"{label}.capture_file_refs: scan/point-cloud file reference required")
            if not _nonempty(feature.get("capture_report_ref")):
                issues.append(f"{label}.capture_report_ref: registration/quality report required")
        _check_measurement_metadata(feature, label, issues)

    elif status == "oem_controlled_dimension":
        if kind != "scalar" or not _finite(feature.get("readings")):
            issues.append(f"{label}: OEM-controlled dimension requires one scalar reading")
        if dimension_type in {"coordinate", "profile", "not_applicable"}:
            issues.append(f"{label}.dimension_type: OEM scalar requires a scalar dimension type")
        if dimension_type in {"actual_linear", "projected"}:
            endpoints = feature.get("endpoint_refs")
            if not _string_list(endpoints, minimum=2) or len(endpoints) != 2:
                issues.append(f"{label}.endpoint_refs: two distinct endpoint references required")
        if not _nonempty(feature.get("unit")):
            issues.append(f"{label}.unit: required for OEM-controlled dimension")
        for key in (
            "source_authority", "source_document_ref", "source_revision",
            "source_page_or_section", "vehicle_applicability_basis",
        ):
            if not _nonempty(feature.get(key)):
                issues.append(f"{label}.{key}: traceable OEM source and applicability required")
        if _nonempty(feature.get("source_document_ref")) and not _string_list(feature.get("evidence_refs")):
            issues.append(f"{label}.evidence_refs: source evidence reference required")
    elif status == "not_applicable":
        for key in ("exception_reason", "not_applicable_reviewed_by"):
            if not _nonempty(feature.get(key)):
                issues.append(f"{label}.{key}: required for not_applicable")
        if dimension_type != "not_applicable":
            issues.append(f"{label}.dimension_type: not_applicable status requires not_applicable type")
        if feature.get("readings") not in (None, []):
            issues.append(f"{label}.readings: not_applicable feature must not carry numeric readings")
        if not _iso_date(feature.get("not_applicable_reviewed_on")):
            issues.append(f"{label}.not_applicable_reviewed_on: valid YYYY-MM-DD date required")
    else:
        if not _nonempty(feature.get("exception_reason")):
            issues.append(f"{label}.exception_reason: explain why no measurement is available")
        if feature.get("readings") not in (None, []):
            issues.append(f"{label}.readings: non-measured statuses must not carry numeric readings")
        if kind == "point_xyz" and feature.get("capture_file_refs"):
            # A photo/scan may identify a feature, but it is not a measured XYZ point.
            pass
        if status == "photo_identification_only" and not _string_list(feature.get("evidence_refs")):
            issues.append(f"{label}.evidence_refs: photo identification requires evidence references")
        if status == "model_proxy_only" and not _string_list(feature.get("evidence_refs")):
            issues.append(f"{label}.evidence_refs: model proxy requires a model/source reference")

    valid = len(issues) == start
    if status in {"photo_identification_only", "model_proxy_only", "unknown_not_accessible", "not_measured"}:
        return False
    return valid


def validate_record(record: dict[str, Any]) -> dict[str, Any]:
    issues: list[str] = []
    if record.get("schema_id") != "elantra_se_2025_underbody_metrology_capture_v1" or record.get("schema_version") != 1:
        issues.append("schema: unsupported identifier or version")

    identity = record.get("vehicle_identity")
    if not isinstance(identity, dict):
        identity = {}
        issues.append("vehicle_identity: object required")
    if identity.get("identity_status") != "confirmed":
        issues.append("vehicle_identity.identity_status: exact vehicle/build identity must be confirmed")
    for key in IDENTITY_FIELDS:
        if not _known_text(identity.get(key)):
            issues.append(f"vehicle_identity.{key}: confirmed value required; UNKNOWN/provisional is not complete")
    if not _string_list(identity.get("identity_evidence_refs")):
        issues.append("vehicle_identity.identity_evidence_refs: source/build identity evidence required")
    if _nonempty(identity.get("production_date")) and not _iso_date(identity.get("production_date")):
        issues.append("vehicle_identity.production_date: must be YYYY-MM-DD")

    survey = record.get("survey_state")
    if not isinstance(survey, dict):
        survey = {}
        issues.append("survey_state: object required")
    for key in SURVEY_FIELDS:
        if not _known_text(survey.get(key)):
            issues.append(f"survey_state.{key}: verified state required; UNKNOWN is not complete")
    if _nonempty(survey.get("survey_date")) and not _iso_date(survey.get("survey_date")):
        issues.append("survey_state.survey_date: must be YYYY-MM-DD")

    frame = record.get("frame_registration")
    if not isinstance(frame, dict):
        frame = {}
        issues.append("frame_registration: object required")
    for key in FRAME_FIELDS:
        if not _known_text(frame.get(key)):
            issues.append(f"frame_registration.{key}: verified registration information required")
    for key, minimum in (("primary_control_point_refs", 3), ("independent_check_point_refs", 2), ("datum_photo_refs", 1)):
        if not _string_list(frame.get(key), minimum=minimum):
            issues.append(f"frame_registration.{key}: at least {minimum} unique references required")
    primary = set(frame.get("primary_control_point_refs", [])) if isinstance(frame.get("primary_control_point_refs"), list) else set()
    independent = set(frame.get("independent_check_point_refs", [])) if isinstance(frame.get("independent_check_point_refs"), list) else set()
    if primary & independent:
        issues.append("frame_registration: independent check points must be separate from fit/control points")
    residuals = frame.get("independent_check_residuals_mm")
    if not isinstance(residuals, list) or len(residuals) < 2 or not all(_finite(v) and v >= 0 for v in residuals):
        issues.append("frame_registration.independent_check_residuals_mm: at least two finite non-negative residuals required")
    if isinstance(residuals, list) and len(residuals) != len(independent):
        issues.append("frame_registration: one independent residual is required per independent check point")
    if not _finite(frame.get("expanded_registration_uncertainty_mm")) or frame["expanded_registration_uncertainty_mm"] < 0:
        issues.append("frame_registration.expanded_registration_uncertainty_mm: non-negative value required")

    components = record.get("components")
    if not isinstance(components, list):
        components = []
        issues.append("components: list required")
    component_ids: list[str] = []
    feature_ids: list[str] = []
    total_features = 0
    measured_features = 0
    oem_features = 0
    incomplete_features = 0
    not_applicable_features = 0
    component_summaries: list[dict[str, Any]] = []
    for ci, component in enumerate(components):
        label = f"components[{ci}]"
        if not isinstance(component, dict):
            issues.append(f"{label}: object required")
            continue
        cid = component.get("component_id")
        if not _nonempty(cid):
            issues.append(f"{label}.component_id: required")
        else:
            component_ids.append(cid)
        for key in ("component_description", "vehicle_location", "variant_or_part_identity", "visibility_and_access_notes"):
            if not _known_text(component.get(key)):
                issues.append(f"{label}.{key}: verified description required; UNKNOWN is not complete")
        if not _string_list(component.get("identity_evidence_refs")):
            issues.append(f"{label}.identity_evidence_refs: source or explicit unknown-basis reference required")
        if not _string_list(component.get("photo_refs")):
            issues.append(f"{label}.photo_refs: context photos required")
        features = component.get("features")
        if not isinstance(features, list) or not features:
            issues.append(f"{label}.features: at least one named feature required")
            features = []
        complete_count = 0
        for fi, feature in enumerate(features):
            total_features += 1
            before = len(issues)
            flabel = f"{label}.features[{fi}]"
            ok = validate_feature(feature, flabel, issues)
            if isinstance(feature, dict):
                fid = feature.get("feature_id")
                if _nonempty(fid):
                    feature_ids.append(fid)
                if feature.get("capture_status") == "measured":
                    measured_features += 1
                elif feature.get("capture_status") == "oem_controlled_dimension":
                    oem_features += 1
                elif feature.get("capture_status") == "not_applicable":
                    not_applicable_features += 1
                else:
                    incomplete_features += 1
            if ok and len(issues) == before:
                complete_count += 1
        component_summaries.append({
            "component_id": cid, "feature_count": len(features),
            "complete_feature_count": complete_count,
            "complete_pending_review": bool(features) and complete_count == len(features),
        })
    if not component_ids:
        issues.append("components: at least one component record required for a non-empty capture")
    if len(component_ids) != len(set(component_ids)):
        issues.append("components: component_id values must be unique")
    if len(feature_ids) != len(set(feature_ids)):
        issues.append("components: feature_id values must be globally unique")

    if record == build_template():
        status = "TEMPLATE_EMPTY"
    elif components and not issues and incomplete_features == 0:
        status = "CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW"
    else:
        status = "INCOMPLETE"

    return {
        "schema_id": "elantra_se_2025_underbody_metrology_capture_validation_v1",
        "schema_version": 1,
        "status": status,
        "component_count": len(components),
        "feature_count": total_features,
        "measured_feature_count": measured_features,
        "oem_controlled_feature_count": oem_features,
        "not_applicable_feature_count": not_applicable_features,
        "incomplete_feature_count": incomplete_features,
        "component_summaries": component_summaries,
        "issues": issues,
        "physical_acceptance": False,
        "independent_engineering_review_required": True,
        "underbody_clearance_authorized": False,
        "vehicle_contact_or_support_authorized": False,
        "loaded_lift_or_operation_authorized": False,
        "cad_master_update_authorized": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=TEMPLATE)
    parser.add_argument("--output", type=Path, default=REPORT)
    parser.add_argument("--init-template", action="store_true")
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    if args.init_template:
        args.input.parent.mkdir(parents=True, exist_ok=True)
        args.input.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Template written: {args.input}")
        return 0
    try:
        record = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read input: {exc}")
        return 2
    if not isinstance(record, dict):
        print("Input root must be a JSON object")
        return 2
    report = validate_record(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in (
        "status", "component_count", "feature_count", "measured_feature_count",
        "oem_controlled_feature_count", "not_applicable_feature_count",
        "incomplete_feature_count", "physical_acceptance",
    )}, indent=2, ensure_ascii=False))
    if args.require_complete and report["status"] != "CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW":
        return 2
    return 0 if report["status"] in {"TEMPLATE_EMPTY", "CAPTURE_COMPLETE_PENDING_INDEPENDENT_REVIEW"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
