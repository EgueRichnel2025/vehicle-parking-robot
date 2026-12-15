#!/usr/bin/env python3
"""Validate measured geometry inputs for the V8 saddle/RHS/weld joint.

This tool audits metrology completeness and repeatability only. It does not
select dimensions, infer fit, approve a weld, authorize FEA, or qualify a joint.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import fmean
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_validation_v1.json"

# Each feature needs readings at three distinct locations/stations. This is a
# minimum coverage rule for the input record, not a manufacturing tolerance.
MEASUREMENT_SPECS: dict[str, str] = {
    "rhs.outer_width_mm": "positive",
    "rhs.outer_height_mm": "positive",
    "rhs.wall_thickness.left_mm": "positive",
    "rhs.wall_thickness.right_mm": "positive",
    "rhs.wall_thickness.top_mm": "positive",
    "rhs.wall_thickness.bottom_mm": "positive",
    "rhs.corner_radius.top_left_mm": "positive",
    "rhs.corner_radius.top_right_mm": "positive",
    "rhs.corner_radius.bottom_left_mm": "positive",
    "rhs.corner_radius.bottom_right_mm": "positive",
    "rhs.seam_offset_from_lower_datum_mm": "signed",
    "saddle.pocket_opening_width_mm": "positive",
    "saddle.pocket_depth_mm": "positive",
    "saddle.inside_radius.left_mm": "positive",
    "saddle.inside_radius.right_mm": "positive",
    "interface.gap.left_mm": "nonnegative",
    "interface.gap.right_mm": "nonnegative",
    "interface.gap.crown_mm": "nonnegative",
    "interface.gap.front_end_mm": "nonnegative",
    "interface.gap.rear_end_mm": "nonnegative",
    "weld.leg_horizontal_mm": "positive",
    "weld.leg_vertical_mm": "positive",
    "weld.toe_radius_mm": "positive",
    "weld.root_radius_mm": "positive",
    "weld.face_convexity_mm": "signed",
    "weld.runout_length_mm": "nonnegative",
    "weld.termination_radius_mm": "positive",
}
MIN_OBSERVATIONS = 3


def _finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def validate_record(record: dict[str, Any]) -> dict[str, Any]:
    """Return a transparent completeness/consistency report for a metrology record."""
    errors: list[str] = []
    warnings: list[str] = []
    if record.get("schema_version") != "1.0":
        errors.append("schema_version must be '1.0'")
    if record.get("units") != "mm":
        errors.append("units must be 'mm'")

    measurements = record.get("measurements")
    if not isinstance(measurements, dict):
        measurements = {}
        errors.append("measurements must be a JSON object")

    missing_keys = sorted(set(MEASUREMENT_SPECS) - set(measurements))
    unexpected_keys = sorted(set(measurements) - set(MEASUREMENT_SPECS))
    if missing_keys:
        errors.append(f"missing measurement definitions: {', '.join(missing_keys)}")
    if unexpected_keys:
        warnings.append(f"unrecognized measurement definitions ignored: {', '.join(unexpected_keys)}")

    summaries: dict[str, Any] = {}
    incomplete: list[str] = []
    complete_count = 0
    for name, kind in MEASUREMENT_SPECS.items():
        item = measurements.get(name)
        if not isinstance(item, dict):
            incomplete.append(name)
            summaries[name] = {"status": "missing_definition", "observation_count": 0}
            continue

        field_error_count_before = len(errors)
        observations = item.get("observations", [])
        if not isinstance(observations, list):
            errors.append(f"{name}: observations must be a list")
            observations = []

        values: list[float] = []
        stations: list[str] = []
        for index, observation in enumerate(observations):
            if not isinstance(observation, dict):
                errors.append(f"{name}: observation {index + 1} must be an object")
                continue
            station = observation.get("station")
            value = observation.get("value_mm")
            if not isinstance(station, str) or not station.strip():
                errors.append(f"{name}: observation {index + 1} needs a non-empty station")
            else:
                stations.append(station.strip().casefold())
            if not _finite_number(value):
                errors.append(f"{name}: observation {index + 1} value_mm must be finite numeric")
                continue
            numeric = float(value)
            if kind == "positive" and numeric <= 0:
                errors.append(f"{name}: values must be > 0 mm")
            elif kind == "nonnegative" and numeric < 0:
                errors.append(f"{name}: values must be >= 0 mm")
            values.append(numeric)

        if len(stations) != len(set(stations)):
            errors.append(f"{name}: station labels must be unique within the measurement")

        method = item.get("method")
        instrument = item.get("instrument")
        resolution = item.get("resolution_mm")
        uncertainty = item.get("expanded_uncertainty_mm")
        metadata_ok = isinstance(method, str) and bool(method.strip()) and isinstance(instrument, str) and bool(instrument.strip())
        metadata_ok = metadata_ok and _finite_number(resolution) and float(resolution) > 0
        metadata_ok = metadata_ok and _finite_number(uncertainty) and float(uncertainty) >= 0
        enough_observations = len(values) >= MIN_OBSERVATIONS and len(stations) >= MIN_OBSERVATIONS

        if len(values) != len(observations):
            errors.append(f"{name}: one or more observations have invalid numeric values")
        if observations and not metadata_ok:
            errors.append(f"{name}: measured values require method, instrument, positive resolution and nonnegative expanded uncertainty")
        field_valid = len(errors) == field_error_count_before
        if enough_observations and metadata_ok and len(values) == len(observations) and field_valid:
            complete_count += 1
            average = fmean(values)
            summaries[name] = {
                "status": "recorded",
                "observation_count": len(values),
                "minimum_mm": min(values),
                "maximum_mm": max(values),
                "mean_mm": average,
                "range_mm": max(values) - min(values),
                "expanded_uncertainty_mm": float(uncertainty),
                "instrument_resolution_mm": float(resolution),
            }
        else:
            incomplete.append(name)
            summaries[name] = {
                "status": "incomplete",
                "observation_count": len(values),
                "required_observations": MIN_OBSERVATIONS,
                "metadata_complete": bool(metadata_ok),
            }

    notes = record.get("context", {})
    if not isinstance(notes, dict):
        errors.append("context must be a JSON object")
        notes = {}
    for key in ("rhs_seam_description", "material_identification", "measurement_condition"):
        if not isinstance(notes.get(key), str) or not notes[key].strip():
            warnings.append(f"context.{key} has not been documented")

    complete = complete_count == len(MEASUREMENT_SPECS) and not missing_keys and not errors
    if errors:
        status = "invalid_measurement_record"
    elif complete:
        status = "measurements_complete_pending_engineering_review"
    else:
        status = "incomplete_measurements"

    return {
        "schema_version": "1.0",
        "study": "front_arm_v8_joint_metrology_validation_v1",
        "status": status,
        "units": "mm",
        "measurement_definitions_expected": len(MEASUREMENT_SPECS),
        "measurement_definitions_complete": complete_count,
        "measurement_definitions_incomplete": len(MEASUREMENT_SPECS) - complete_count,
        "minimum_observations_per_definition": MIN_OBSERVATIONS,
        "metrology_input_complete": complete,
        "design_acceptance": None,
        "fit_acceptance": None,
        "fea_restart_authorized": False,
        "manufacturing_release_authorized": False,
        "summaries": summaries,
        "incomplete_measurements": sorted(set(incomplete)),
        "warnings": warnings,
        "errors": errors,
        "interpretation": (
            "Completeness and repeatability record only. Engineering review must establish datums, uncertainty adequacy, "
            "fit interpretation, finite-radius CAD, mesh strategy and independent verification before any new FEA. "
            "This report assigns no tolerance, allowable, pass/fail or fabrication approval."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--require-complete", action="store_true", help="return exit code 2 unless all measurement definitions are complete")
    args = parser.parse_args()

    try:
        record = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"INPUT_ERROR: {exc}")
        return 1
    if not isinstance(record, dict):
        print("INPUT_ERROR: root JSON value must be an object")
        return 1

    report = validate_record(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("COMPLETE", f"{report['measurement_definitions_complete']}/{report['measurement_definitions_expected']}")
    print("INCOMPLETE", len(report["incomplete_measurements"]))
    print("ERRORS", len(report["errors"]))
    print("REPORT", args.output)
    if report["errors"]:
        return 1
    if args.require_complete and not report["metrology_input_complete"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
