#!/usr/bin/env python3
"""Validate the empty or populated Compact V2 Mecanum chassis survey.

A complete survey is only a metrology package pending engineering review. It
never changes ROB-02/MOB-01 gates or grants physical design authority.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE_PATH = ROOT / "cad/reports/robot/compact_v2_mecanum_chassis_interface_metrology_template_v1.json"
DEFAULT_REPORT_PATH = ROOT / "cad/reports/robot/compact_v2_mecanum_chassis_interface_metrology_validation_v1.json"

STATIONS = [
    ("FRONT_W1", "FRONT_PLATFORM", "W1"),
    ("FRONT_W2", "FRONT_PLATFORM", "W2"),
    ("FRONT_W3", "FRONT_PLATFORM", "W3"),
    ("FRONT_W4", "FRONT_PLATFORM", "W4"),
    ("REAR_W1", "REAR_PLATFORM", "W1"),
    ("REAR_W2", "REAR_PLATFORM", "W2"),
    ("REAR_W3", "REAR_PLATFORM", "W3"),
    ("REAR_W4", "REAR_PLATFORM", "W4"),
]

MEASUREMENT_FIELDS = {
    "interface_origin_x_mm": "mm",
    "interface_origin_y_mm": "mm",
    "interface_origin_z_mm": "mm",
    "mount_face_width_mm": "mm",
    "mount_face_length_mm": "mm",
    "mount_face_flatness_mm": "mm",
    "mount_face_roll_deg": "deg",
    "mount_face_pitch_deg": "deg",
    "mount_face_yaw_deg": "deg",
}
CLEARANCE_DIRECTIONS = ("inboard", "outboard", "above", "below", "forward", "aft")
REQUIRED_CONTEXT = (
    "vehicle_build_id",
    "robot_assembly_id",
    "robot_revision",
    "configuration_revision",
    "survey_date",
    "operator_id",
    "measurement_condition",
)
REQUIRED_STATION_FIELDS = {
    "station_id", "platform_id", "wheel_station_id", "host_member_id",
    "host_member_revision", "datum_scheme", *MEASUREMENT_FIELDS,
    "clearance_envelope", "obstruction_map",
}


def empty_measurement(unit: str) -> dict[str, Any]:
    return {
        "status": "not_measured",
        "unit": unit,
        "readings": [None, None, None],
        "method": None,
        "instrument_id": None,
        "instrument_resolution": None,
        "expanded_uncertainty": None,
        "calibration_certificate_ref": None,
        "datum_ref": None,
        "photo_refs": [],
        "not_applicable_reason": None,
        "not_applicable_reviewed_by": None,
        "not_applicable_reviewed_on": None,
    }


def build_template() -> dict[str, Any]:
    stations: list[dict[str, Any]] = []
    for station_id, platform_id, wheel_station_id in STATIONS:
        station: dict[str, Any] = {
            "station_id": station_id,
            "platform_id": platform_id,
            "wheel_station_id": wheel_station_id,
            "host_member_id": None,
            "host_member_revision": None,
            "datum_scheme": {
                "A": None,
                "B": None,
                "C": None,
                "photo_refs": [],
            },
        }
        for field, unit in MEASUREMENT_FIELDS.items():
            station[field] = empty_measurement(unit)
        station["clearance_envelope"] = {
            direction: empty_measurement("mm") for direction in CLEARANCE_DIRECTIONS
        }
        station["obstruction_map"] = {
            "description": None,
            "observed_features": [],
            "photo_refs": [],
        }
        stations.append(station)

    return {
        "schema_id": "compact_v2_mecanum_chassis_interface_metrology_v1",
        "schema_version": 1,
        "record_status": "NOT_MEASURED",
        "authority": "METROLOGY_CAPTURE_ONLY_NOT_PHYSICAL_DESIGN_AUTHORITY",
        "survey_context": {key: None for key in REQUIRED_CONTEXT},
        "repeat_policy": {
            "minimum_independent_readings_per_numeric_characteristic": 3,
            "note": "Repeat readings document measurement repeatability; they are not manufacturing tolerances.",
        },
        "stations": stations,
    }


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _validate_measurement(
    measurement: Any, expected_unit: str, label: str, issues: list[str]
) -> tuple[bool, bool]:
    """Return (complete, physically_measured)."""
    if not isinstance(measurement, dict):
        issues.append(f"{label}: measurement record must be an object")
        return False, False
    status = measurement.get("status")
    if measurement.get("unit") != expected_unit:
        issues.append(f"{label}: unit must be {expected_unit}")
    if status == "not_applicable":
        required = (
            "not_applicable_reason", "not_applicable_reviewed_by",
            "not_applicable_reviewed_on",
        )
        if not all(_nonempty(measurement.get(key)) for key in required):
            issues.append(f"{label}: N/A requires a rationale, reviewer and review date")
            return False, False
        try:
            date.fromisoformat(measurement["not_applicable_reviewed_on"])
        except (TypeError, ValueError):
            issues.append(f"{label}: N/A review date must use YYYY-MM-DD")
            return False, False
        return True, False
    if status != "measured":
        issues.append(f"{label}: not measured")
        return False, False

    readings = measurement.get("readings")
    if not isinstance(readings, list) or len(readings) != 3 or not all(_finite_number(v) for v in readings):
        issues.append(f"{label}: exactly three finite numeric readings are required")
    for key in ("method", "instrument_id", "calibration_certificate_ref", "datum_ref"):
        if not _nonempty(measurement.get(key)):
            issues.append(f"{label}: {key} is required")
    resolution = measurement.get("instrument_resolution")
    uncertainty = measurement.get("expanded_uncertainty")
    if not _finite_number(resolution) or resolution <= 0:
        issues.append(f"{label}: instrument_resolution must be a positive finite number")
    if not _finite_number(uncertainty) or uncertainty < 0:
        issues.append(f"{label}: expanded_uncertainty must be a non-negative finite number")
    photos = measurement.get("photo_refs")
    if not isinstance(photos, list) or not photos or not all(_nonempty(item) for item in photos):
        issues.append(f"{label}: at least one traceable photo/evidence reference is required")

    complete = not any(issue.startswith(f"{label}:") for issue in issues)
    return complete, complete


def validate_record(record: dict[str, Any]) -> dict[str, Any]:
    issues: list[str] = []
    if record.get("schema_id") != "compact_v2_mecanum_chassis_interface_metrology_v1":
        issues.append("schema_id: unsupported schema")
    if record.get("schema_version") != 1:
        issues.append("schema_version: must equal 1")
    context = record.get("survey_context")
    if not isinstance(context, dict):
        context = {}
        issues.append("survey_context: object is required")
    for key in REQUIRED_CONTEXT:
        if not _nonempty(context.get(key)):
            issues.append(f"survey_context.{key}: required")
    if _nonempty(context.get("survey_date")):
        try:
            date.fromisoformat(context["survey_date"])
        except ValueError:
            issues.append("survey_context.survey_date: must use YYYY-MM-DD")

    stations = record.get("stations")
    if not isinstance(stations, list):
        stations = []
        issues.append("stations: list is required")
    station_ids = [item.get("station_id") for item in stations if isinstance(item, dict)]
    if len(stations) != len(STATIONS) or set(station_ids) != {item[0] for item in STATIONS}:
        issues.append("stations: exactly the eight named candidate capture stations are required")
    if len(station_ids) != len(set(station_ids)):
        issues.append("stations: station_id values must be unique")

    complete_characteristics = 0
    measured_characteristics = 0
    expected_characteristics = len(STATIONS) * (len(MEASUREMENT_FIELDS) + len(CLEARANCE_DIRECTIONS))
    for station in stations:
        if not isinstance(station, dict):
            continue
        station_id = station.get("station_id", "<unknown>")
        missing = REQUIRED_STATION_FIELDS - set(station)
        extra = set(station) - REQUIRED_STATION_FIELDS
        for key in sorted(missing):
            issues.append(f"{station_id}: missing field {key}")
        for key in sorted(extra):
            issues.append(f"{station_id}: unexpected field {key}")
        expected_identity = next((item for item in STATIONS if item[0] == station_id), None)
        if expected_identity and (station.get("platform_id"), station.get("wheel_station_id")) != expected_identity[1:]:
            issues.append(f"{station_id}: platform_id/wheel_station_id do not match the capture key")
        for key in ("host_member_id", "host_member_revision"):
            if not _nonempty(station.get(key)):
                issues.append(f"{station_id}.{key}: actual as-built identity is required")
        datum = station.get("datum_scheme")
        if not isinstance(datum, dict) or not all(_nonempty(datum.get(axis)) for axis in ("A", "B", "C")):
            issues.append(f"{station_id}.datum_scheme: physical datums A, B and C must be described")
        elif not isinstance(datum.get("photo_refs"), list) or not datum["photo_refs"]:
            issues.append(f"{station_id}.datum_scheme: datum-identification photos are required")

        for field, unit in MEASUREMENT_FIELDS.items():
            complete, measured = _validate_measurement(
                station.get(field), unit, f"{station_id}.{field}", issues
            )
            complete_characteristics += int(complete)
            measured_characteristics += int(measured)
        clearance = station.get("clearance_envelope")
        if not isinstance(clearance, dict) or set(clearance) != set(CLEARANCE_DIRECTIONS):
            issues.append(f"{station_id}.clearance_envelope: all six directions are required")
        else:
            for direction in CLEARANCE_DIRECTIONS:
                complete, measured = _validate_measurement(
                    clearance[direction], "mm", f"{station_id}.clearance_envelope.{direction}", issues
                )
                complete_characteristics += int(complete)
                measured_characteristics += int(measured)
        obstruction = station.get("obstruction_map")
        if not isinstance(obstruction, dict) or not _nonempty(obstruction.get("description")):
            issues.append(f"{station_id}.obstruction_map: inspection description is required")
        elif not isinstance(obstruction.get("photo_refs"), list) or not obstruction["photo_refs"]:
            issues.append(f"{station_id}.obstruction_map: overview/clearance photos are required")
        elif not isinstance(obstruction.get("observed_features"), list):
            issues.append(f"{station_id}.obstruction_map.observed_features: list is required")

    # Only an untouched canonical file is a template; any edits make it a
    # survey record whose omissions or structural errors are INCOMPLETE.
    if record == build_template():
        status = "TEMPLATE_EMPTY"
    elif complete_characteristics == expected_characteristics and not issues:
        status = "MEASUREMENTS_COMPLETE_PENDING_REVIEW"
    else:
        status = "INCOMPLETE"

    return {
        "schema_id": "compact_v2_mecanum_chassis_interface_metrology_validation_v1",
        "schema_version": 1,
        "status": status,
        "source_record_status": record.get("record_status"),
        "station_count_expected": len(STATIONS),
        "field_count_per_station": 17,
        "numeric_characteristics_expected": expected_characteristics,
        "numeric_characteristics_complete": complete_characteristics,
        "numeric_characteristics_measured": measured_characteristics,
        "independent_readings_expected_if_all_measured": expected_characteristics * 3,
        "physical_acceptance": False,
        "engineering_review_required": True,
        "issues": issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=TEMPLATE_PATH, help="survey JSON to validate")
    parser.add_argument("--output", type=Path, default=DEFAULT_REPORT_PATH, help="validation JSON output")
    parser.add_argument("--init-template", action="store_true", help="write a fresh empty template and exit")
    parser.add_argument("--require-complete", action="store_true", help="return exit code 2 unless measurements are complete")
    args = parser.parse_args()

    if args.init_template:
        TEMPLATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        TEMPLATE_PATH.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Template written: {TEMPLATE_PATH.relative_to(ROOT)}")
        return 0

    try:
        record = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read survey JSON: {exc}")
        return 2
    if not isinstance(record, dict):
        print("Survey root must be a JSON object")
        return 2

    report = validate_record(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in (
        "status", "station_count_expected", "field_count_per_station",
        "numeric_characteristics_expected", "numeric_characteristics_complete",
        "numeric_characteristics_measured", "physical_acceptance", "engineering_review_required",
    )}, ensure_ascii=False, indent=2))
    if args.require_complete and report["status"] != "MEASUREMENTS_COMPLETE_PENDING_REVIEW":
        return 2
    return 0 if report["status"] in ("TEMPLATE_EMPTY", "MEASUREMENTS_COMPLETE_PENDING_REVIEW") else 1


if __name__ == "__main__":
    raise SystemExit(main())
