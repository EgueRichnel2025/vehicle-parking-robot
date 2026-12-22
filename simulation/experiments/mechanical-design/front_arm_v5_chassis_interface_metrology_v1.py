#!/usr/bin/env python3
"""Prepare and validate physical metrology inputs for the V5 chassis mounting interface.

Completeness auditing only: this tool does not infer section thickness, assign a
material, accept a fit, size fasteners/welds, or authorize fabrication.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import fmean
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_validation_v1.json"

MEASUREMENT_SPECS: dict[str, str] = {
    "host.outer_width_y_mm": "positive",
    "host.outer_height_z_mm": "positive",
    "host.corner_radius_top_inboard_mm": "nonnegative",
    "host.corner_radius_top_outboard_mm": "nonnegative",
    "host.corner_radius_bottom_inboard_mm": "nonnegative",
    "host.corner_radius_bottom_outboard_mm": "nonnegative",
    "host.top_surface_flatness_mm": "nonnegative",
    "host.top_surface_slope_across_width_mm": "signed",
    "host.longitudinal_straightness_mm": "nonnegative",
    "mount_zone.usable_length_x_mm": "positive",
    "mount_zone.usable_width_y_mm": "positive",
    "mount_zone.clearance_above_mm": "nonnegative",
    "mount_zone.clearance_below_mm": "nonnegative",
    "mount_zone.inboard_clearance_mm": "nonnegative",
    "mount_zone.outboard_clearance_mm": "nonnegative",
    "mount_zone.distance_to_longeron_end_mm": "nonnegative",
    "mount_zone.distance_to_adjacent_crossmember_mm": "nonnegative",
}
MIN_OBSERVATIONS = 3
STRUCTURE_TYPES = {"unknown", "solid_bar", "closed_hollow_section", "open_channel", "other"}
PERMISSION_VALUES = {"unknown", "allowed", "prohibited"}


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _measurement_template() -> dict[str, Any]:
    return {
        "observations": [],
        "method": None,
        "instrument": None,
        "resolution_mm": None,
        "expanded_uncertainty_mm": None,
        "notes": "",
    }


def create_template() -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "study": "front_arm_v5_chassis_interface_metrology_input_v1",
        "units": "mm",
        "context": {
            "component_id": "left_longeron_or_host_member_at_front_left_V5_lift_mount",
            "sample_id": None,
            "physical_measurement_available": False,
            "structure_type": "unknown",
            "material_identification": {"status": "unverified", "grade": None, "evidence": None},
            "attachment_permissions": {"drilling": "unknown", "welding": "unknown"},
            "required_wall_faces": [],
            "datum_definition": "A: measured top/primary mounting face; B: inboard side face; C: transverse end face. Confirm and photograph actual datums before measuring.",
            "measurement_stations": ["near_pivot_end", "mount_zone_centre", "far_end"],
            "photo_references": [],
            "source_document_or_drawing": None,
            "measurement_condition": None,
            "operator": None,
            "temperature_c": None,
        },
        "measurements": {key: _measurement_template() for key in MEASUREMENT_SPECS},
        "wall_thickness_by_face": {},
    }


def _validate_measurement(name: str, item: Any, kind: str) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    if not isinstance(item, dict):
        return {"status": "missing_definition", "observation_count": 0}, errors
    observations = item.get("observations", [])
    if not isinstance(observations, list):
        return {"status": "invalid", "observation_count": 0}, [f"{name}: observations must be a list"]
    values: list[float] = []
    stations: list[str] = []
    for index, observation in enumerate(observations):
        if not isinstance(observation, dict):
            errors.append(f"{name}: observation {index + 1} must be an object")
            continue
        station = observation.get("station")
        value = observation.get("value_mm")
        if not isinstance(station, str) or not station.strip():
            errors.append(f"{name}: observation {index + 1} needs a station label")
        else:
            stations.append(station.strip().casefold())
        if not _finite(value):
            errors.append(f"{name}: observation {index + 1} value_mm must be finite numeric")
            continue
        number = float(value)
        if kind == "positive" and number <= 0:
            errors.append(f"{name}: observations must be > 0 mm")
        elif kind == "nonnegative" and number < 0:
            errors.append(f"{name}: observations must be >= 0 mm")
        values.append(number)
    if len(stations) != len(set(stations)):
        errors.append(f"{name}: station labels must be unique")

    method, instrument = item.get("method"), item.get("instrument")
    resolution, uncertainty = item.get("resolution_mm"), item.get("expanded_uncertainty_mm")
    metadata_ok = isinstance(method, str) and bool(method.strip()) and isinstance(instrument, str) and bool(instrument.strip())
    metadata_ok = metadata_ok and _finite(resolution) and float(resolution) > 0
    metadata_ok = metadata_ok and _finite(uncertainty) and float(uncertainty) >= 0
    enough = len(values) >= MIN_OBSERVATIONS and len(stations) >= MIN_OBSERVATIONS
    if observations and not metadata_ok:
        errors.append(f"{name}: measured values require method, instrument, positive resolution and nonnegative expanded uncertainty")
    valid = not errors
    complete = enough and metadata_ok and len(values) == len(observations) and valid
    summary: dict[str, Any] = {
        "status": "recorded" if complete else "incomplete",
        "observation_count": len(values),
        "required_observations": MIN_OBSERVATIONS,
        "metadata_complete": bool(metadata_ok),
    }
    if complete:
        summary.update({
            "minimum_mm": min(values),
            "maximum_mm": max(values),
            "mean_mm": fmean(values),
            "range_mm": max(values) - min(values),
            "instrument_resolution_mm": float(resolution),
            "expanded_uncertainty_mm": float(uncertainty),
        })
    return summary, errors


def validate_record(record: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    if record.get("schema_version") != "1.0":
        errors.append("schema_version must be '1.0'")
    if record.get("units") != "mm":
        errors.append("units must be 'mm'")
    context = record.get("context")
    if not isinstance(context, dict):
        context = {}
        errors.append("context must be an object")
    structure_type = context.get("structure_type", "unknown")
    if structure_type not in STRUCTURE_TYPES:
        errors.append(f"context.structure_type must be one of {sorted(STRUCTURE_TYPES)}")

    measurements = record.get("measurements")
    if not isinstance(measurements, dict):
        measurements = {}
        errors.append("measurements must be an object")
    missing = sorted(set(MEASUREMENT_SPECS) - set(measurements))
    unexpected = sorted(set(measurements) - set(MEASUREMENT_SPECS))
    if missing:
        errors.append("missing measurement definitions: " + ", ".join(missing))
    if unexpected:
        warnings.append("unrecognized measurement definitions ignored: " + ", ".join(unexpected))

    summaries: dict[str, Any] = {}
    incomplete: list[str] = []
    complete_count = 0
    for name, kind in MEASUREMENT_SPECS.items():
        summary, field_errors = _validate_measurement(name, measurements.get(name), kind)
        summaries[name] = summary
        errors.extend(field_errors)
        if summary["status"] == "recorded":
            complete_count += 1
        else:
            incomplete.append(name)

    wall_by_face = record.get("wall_thickness_by_face", {})
    if not isinstance(wall_by_face, dict):
        errors.append("wall_thickness_by_face must be an object")
        wall_by_face = {}
    wall_summaries: dict[str, Any] = {}
    wall_incomplete: list[str] = []
    if structure_type in {"closed_hollow_section", "open_channel"}:
        required_faces = context.get("required_wall_faces", [])
        if not isinstance(required_faces, list) or not required_faces or not all(isinstance(x, str) and x.strip() for x in required_faces):
            warnings.append("hollow/open section requires required_wall_faces to identify every measured wall")
            wall_incomplete.append("required_wall_faces")
        else:
            for face in required_faces:
                summary, field_errors = _validate_measurement(f"wall_thickness_by_face.{face}", wall_by_face.get(face), "positive")
                wall_summaries[face] = summary
                errors.extend(field_errors)
                if summary["status"] != "recorded":
                    wall_incomplete.append(face)
    elif wall_by_face:
        warnings.append("wall thickness values are present although structure_type is not hollow/open; review classification")

    material = context.get("material_identification", {})
    material_ok = isinstance(material, dict) and material.get("status") == "identified" and bool(material.get("grade")) and bool(material.get("evidence"))
    if not material_ok:
        warnings.append("material identification is not verified with a grade and traceable evidence")
    permissions = context.get("attachment_permissions", {})
    permissions_ok = isinstance(permissions, dict) and all(permissions.get(k) in {"allowed", "prohibited"} for k in ("drilling", "welding"))
    if not permissions_ok:
        warnings.append("drilling and welding permissions must be explicitly confirmed or prohibited")
    physical_ok = context.get("physical_measurement_available") is True and isinstance(context.get("sample_id"), str) and bool(context.get("sample_id").strip())
    if not physical_ok:
        warnings.append("no identified physical sample with actual measurements is recorded")
    refs = context.get("photo_references", [])
    evidence_ok = isinstance(refs, list) and len(refs) >= 2 and all(isinstance(x, str) and x.strip() for x in refs)
    if not evidence_ok:
        warnings.append("at least two traceable photo references are required for physical interface review")

    all_geometry_complete = complete_count == len(MEASUREMENT_SPECS) and not wall_incomplete and not errors
    complete = all_geometry_complete and material_ok and permissions_ok and physical_ok and evidence_ok and structure_type != "unknown"
    status = "invalid_measurement_record" if errors else ("measurements_complete_pending_engineering_review" if complete else "incomplete_physical_interface_inputs")
    return {
        "schema_version": "1.0",
        "study": "front_arm_v5_chassis_interface_metrology_validation_v1",
        "status": status,
        "units": "mm",
        "structure_type": structure_type,
        "measurement_definitions_expected": len(MEASUREMENT_SPECS),
        "measurement_definitions_complete": complete_count,
        "measurement_definitions_incomplete": len(MEASUREMENT_SPECS) - complete_count,
        "wall_faces_expected": context.get("required_wall_faces", []),
        "wall_faces_incomplete": wall_incomplete,
        "wall_thickness_summaries": wall_summaries,
        "physical_interface_input_complete": complete,
        "engineering_review_required": True,
        "design_acceptance": None,
        "fit_acceptance": None,
        "fastener_or_weld_sizing_authorized": False,
        "fea_authorized": False,
        "manufacturing_release_authorized": False,
        "loaded_motion_authorized": False,
        "vehicle_lifting_authorized": False,
        "summaries": summaries,
        "incomplete_measurements": incomplete,
        "warnings": warnings,
        "errors": errors,
        "interpretation": "This report checks measurement completeness, uniqueness of stations and instrument metadata only. It does not infer a cross-section, accept a fit, size a joint or approve fabrication.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--init-template", action="store_true", help="create the blank measurement form if the input does not exist")
    parser.add_argument("--require-complete", action="store_true", help="return exit 2 until physical interface evidence is complete")
    args = parser.parse_args()
    if args.init_template and not args.input.exists():
        args.input.parent.mkdir(parents=True, exist_ok=True)
        args.input.write_text(json.dumps(create_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not args.input.exists():
        print(f"INPUT_ERROR: {args.input} does not exist; use --init-template")
        return 1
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
    print("MEASUREMENTS", f"{report['measurement_definitions_complete']}/{report['measurement_definitions_expected']}")
    print("WALL_FACES_INCOMPLETE", len(report["wall_faces_incomplete"]))
    print("WARNINGS", len(report["warnings"]))
    print("ERRORS", len(report["errors"]))
    print("REPORT", args.output)
    if report["errors"]:
        return 1
    if args.require_complete and not report["physical_interface_input_complete"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
