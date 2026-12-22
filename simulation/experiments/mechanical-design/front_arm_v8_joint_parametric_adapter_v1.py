#!/usr/bin/env python3
"""Prepare a station-preserving, measurement-derived V8 joint geometry packet.

This adapter does not build CAD. It maps traceable measurements to profile
parameters and blocks downstream geometry generation until engineering review.
No historical nominal dimensions are used as fallbacks.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import front_arm_v8_joint_metrology_v1 as metrology  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_INPUT = ROOT / "cad/reports/robot/front_arm_v8_joint_metrology_input_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/robot/front_arm_v8_joint_parametric_geometry_v1.json"

RHS_SECTION_FIELDS = (
    "rhs.outer_width_mm",
    "rhs.outer_height_mm",
    "rhs.wall_thickness.left_mm",
    "rhs.wall_thickness.right_mm",
    "rhs.wall_thickness.top_mm",
    "rhs.wall_thickness.bottom_mm",
    "rhs.corner_radius.top_left_mm",
    "rhs.corner_radius.top_right_mm",
    "rhs.corner_radius.bottom_left_mm",
    "rhs.corner_radius.bottom_right_mm",
)
SADDLE_SECTION_FIELDS = (
    "saddle.pocket_opening_width_mm",
    "saddle.pocket_depth_mm",
    "saddle.inside_radius.left_mm",
    "saddle.inside_radius.right_mm",
)
INTERFACE_FIELDS = (
    "interface.gap.left_mm",
    "interface.gap.right_mm",
    "interface.gap.crown_mm",
    "interface.gap.front_end_mm",
    "interface.gap.rear_end_mm",
)
WELD_PROFILE_FIELDS = (
    "weld.leg_horizontal_mm",
    "weld.leg_vertical_mm",
    "weld.toe_radius_mm",
    "weld.root_radius_mm",
    "weld.face_convexity_mm",
    "weld.runout_length_mm",
    "weld.termination_radius_mm",
)


def _measurement_map(record: dict[str, Any], field: str) -> dict[str, dict[str, Any]]:
    """Return station-indexed observations without averaging away local variation."""
    item = record["measurements"][field]
    uncertainty = float(item["expanded_uncertainty_mm"])
    return {
        observation["station"].strip(): {
            "value_mm": float(observation["value_mm"]),
            "expanded_uncertainty_mm": uncertainty,
            "lower_bound_mm": float(observation["value_mm"]) - uncertainty,
            "upper_bound_mm": float(observation["value_mm"]) + uncertainty,
        }
        for observation in item["observations"]
    }


def _measurement_provenance(record: dict[str, Any], field: str) -> dict[str, Any]:
    item = record["measurements"][field]
    return {
        "method": item["method"],
        "instrument": item["instrument"],
        "resolution_mm": float(item["resolution_mm"]),
        "expanded_uncertainty_mm": float(item["expanded_uncertainty_mm"]),
        "observations": [dict(observation) for observation in item["observations"]],
    }


def _station_alignment_errors(record: dict[str, Any], groups: tuple[tuple[str, ...], ...]) -> list[str]:
    errors: list[str] = []
    for group in groups:
        reference = group[0]
        reference_stations = {o["station"].strip() for o in record["measurements"][reference]["observations"]}
        for field in group[1:]:
            stations = {o["station"].strip() for o in record["measurements"][field]["observations"]}
            if stations != reference_stations:
                errors.append(
                    f"station mismatch: {field} must use the same named cross-section stations as {reference}"
                )
    return errors


def _section_profiles(record: dict[str, Any], fields: tuple[str, ...], station_order: list[str]) -> list[dict[str, Any]]:
    maps = {field: _measurement_map(record, field) for field in fields}
    result = []
    for station in station_order:
        result.append({
            "station": station,
            "parameters": {field: maps[field][station] for field in fields},
        })
    return result


def _geometry_checks(rhs_profiles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Check only necessary non-overlap conditions for a rounded RHS section."""
    findings: list[dict[str, Any]] = []
    for profile in rhs_profiles:
        station = profile["station"]
        p = profile["parameters"]

        def lower(field: str) -> float:
            return p[field]["lower_bound_mm"]

        def upper(field: str) -> float:
            return p[field]["upper_bound_mm"]

        checks = [
            (
                "top_corner_radii_fit_width",
                upper("rhs.corner_radius.top_left_mm") + upper("rhs.corner_radius.top_right_mm")
                < lower("rhs.outer_width_mm"),
                "upper-bound sum of top corner radii must be less than the lower-bound outer width",
            ),
            (
                "bottom_corner_radii_fit_width",
                upper("rhs.corner_radius.bottom_left_mm") + upper("rhs.corner_radius.bottom_right_mm")
                < lower("rhs.outer_width_mm"),
                "upper-bound sum of bottom corner radii must be less than the lower-bound outer width",
            ),
            (
                "left_corner_radii_fit_height",
                upper("rhs.corner_radius.top_left_mm") + upper("rhs.corner_radius.bottom_left_mm")
                < lower("rhs.outer_height_mm"),
                "upper-bound sum of left corner radii must be less than the lower-bound outer height",
            ),
            (
                "right_corner_radii_fit_height",
                upper("rhs.corner_radius.top_right_mm") + upper("rhs.corner_radius.bottom_right_mm")
                < lower("rhs.outer_height_mm"),
                "upper-bound sum of right corner radii must be less than the lower-bound outer height",
            ),
            (
                "left_right_wall_thickness_leave_interior_width",
                upper("rhs.wall_thickness.left_mm") + upper("rhs.wall_thickness.right_mm")
                < lower("rhs.outer_width_mm"),
                "upper-bound sum of left/right wall thickness must be less than lower-bound outer width",
            ),
            (
                "top_bottom_wall_thickness_leave_interior_height",
                upper("rhs.wall_thickness.top_mm") + upper("rhs.wall_thickness.bottom_mm")
                < lower("rhs.outer_height_mm"),
                "upper-bound sum of top/bottom wall thickness must be less than lower-bound outer height",
            ),
        ]
        for check_id, passed, condition in checks:
            findings.append({
                "station": station,
                "check": check_id,
                "status": "necessary_condition_satisfied" if passed else "geometry_inconsistency",
                "condition": condition,
            })
    return findings


def _context_errors(record: dict[str, Any]) -> list[str]:
    context = record.get("context")
    if not isinstance(context, dict):
        return ["context must be an object"]
    required = (
        "rhs_seam_description",
        "material_identification",
        "measurement_condition",
        "part_provenance",
        "measured_by",
        "measurement_date",
    )
    errors = [f"context.{field} is required before geometry parameterization" for field in required
              if not isinstance(context.get(field), str) or not context[field].strip()]
    if not errors:
        try:
            from datetime import date
            date.fromisoformat(context["measurement_date"])
        except ValueError:
            errors.append("context.measurement_date must use ISO format YYYY-MM-DD")
    return errors


def prepare_package(record: dict[str, Any]) -> dict[str, Any]:
    validation = metrology.validate_record(record)
    if validation["errors"]:
        return {
            "schema_version": "1.0",
            "study": "front_arm_v8_joint_parametric_geometry_v1",
            "status": "invalid_metrology_input",
            "measurement_definitions_complete": validation["measurement_definitions_complete"],
            "measurement_definitions_expected": validation["measurement_definitions_expected"],
            "input_errors": validation["errors"],
            "parametric_profiles": None,
            "geometry_build_authorized": False,
            "engineering_review_required": True,
        }

    if not validation["metrology_input_complete"]:
        return {
            "schema_version": "1.0",
            "study": "front_arm_v8_joint_parametric_geometry_v1",
            "status": "waiting_for_physical_measurements",
            "measurement_definitions_complete": validation["measurement_definitions_complete"],
            "measurement_definitions_expected": validation["measurement_definitions_expected"],
            "missing_measurements": validation["incomplete_measurements"],
            "parametric_profiles": None,
            "geometry_build_authorized": False,
            "engineering_review_required": True,
            "interpretation": "No fallback or nominal dimensions are inserted. CAD profile preparation is blocked until measured input is complete and internally consistent.",
        }

    context_errors = _context_errors(record)
    unmeasured_status = [
        f"{field}: status must be 'measured'"
        for field, item in record["measurements"].items()
        if field in metrology.MEASUREMENT_SPECS and item.get("status") != "measured"
    ]
    if context_errors or unmeasured_status:
        return {
            "schema_version": "1.0",
            "study": "front_arm_v8_joint_parametric_geometry_v1",
            "status": "incomplete_measurement_traceability",
            "measurement_definitions_complete": validation["measurement_definitions_complete"],
            "measurement_definitions_expected": validation["measurement_definitions_expected"],
            "input_errors": context_errors + unmeasured_status,
            "parametric_profiles": None,
            "geometry_build_authorized": False,
            "engineering_review_required": True,
        }

    alignment_errors = _station_alignment_errors(
        record,
        (RHS_SECTION_FIELDS, SADDLE_SECTION_FIELDS),
    )
    if alignment_errors:
        return {
            "schema_version": "1.0",
            "study": "front_arm_v8_joint_parametric_geometry_v1",
            "status": "invalid_station_mapping",
            "measurement_definitions_complete": validation["measurement_definitions_complete"],
            "measurement_definitions_expected": validation["measurement_definitions_expected"],
            "input_errors": alignment_errors,
            "parametric_profiles": None,
            "geometry_build_authorized": False,
            "engineering_review_required": True,
        }

    rhs_stations = [o["station"].strip() for o in record["measurements"][RHS_SECTION_FIELDS[0]]["observations"]]
    saddle_stations = [o["station"].strip() for o in record["measurements"][SADDLE_SECTION_FIELDS[0]]["observations"]]
    rhs_profiles = _section_profiles(record, RHS_SECTION_FIELDS, rhs_stations)
    saddle_profiles = _section_profiles(record, SADDLE_SECTION_FIELDS, saddle_stations)
    geometry_findings = _geometry_checks(rhs_profiles)
    geometry_errors = [
        f"{item['station']}: {item['check']} failed ({item['condition']})"
        for item in geometry_findings if item["status"] == "geometry_inconsistency"
    ]
    if geometry_errors:
        status = "inconsistent_measured_geometry"
    else:
        status = "geometry_parameters_ready_for_engineering_review"

    interface = {field: _measurement_provenance(record, field) for field in INTERFACE_FIELDS}
    weld = {field: _measurement_provenance(record, field) for field in WELD_PROFILE_FIELDS}
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return {
        "schema_version": "1.0",
        "study": "front_arm_v8_joint_parametric_geometry_v1",
        "status": status,
        "units": "mm",
        "input_sha256": hashlib.sha256(canonical).hexdigest(),
        "measurement_definitions_complete": validation["measurement_definitions_complete"],
        "measurement_definitions_expected": validation["measurement_definitions_expected"],
        "parametric_profiles": {
            "reference_frame": record.get("reference_frame", {}),
            "rhs_cross_sections": {
                "station_semantics": "named longitudinal measurement stations; no X coordinate inferred",
                "profiles": rhs_profiles,
            },
            "saddle_pocket_sections": {
                "station_semantics": "named longitudinal measurement stations; no X coordinate inferred",
                "profiles": saddle_profiles,
            },
            "interface_gaps": interface,
            "weld_coupon_profile": weld,
            "measurement_context": record.get("context", {}),
        },
        "geometry_preflight": {
            "status": "necessary_checks_passed" if not geometry_errors else "failed",
            "findings": geometry_findings,
            "errors": geometry_errors,
        },
        "geometry_build_authorized": False,
        "engineering_review_required": True,
        "interpretation": (
            "Station-preserving measured parameters only. The packet is not a CAD solid or a manufacturing definition. "
            "The checks are necessary geometric consistency checks, not complete profile validation. Datum alignment, "
            "corner-to-wall transitions, wall corner thickness, interface fit, seam placement, weld access and a CAD "
            "reconstruction review remain outstanding. A qualified reviewer must approve the parameter mapping before geometry generation."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        record = json.loads(args.input.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"INPUT_ERROR: {exc}")
        return 1
    if not isinstance(record, dict):
        print("INPUT_ERROR: root JSON value must be an object")
        return 1
    package = prepare_package(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(package, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", package["status"])
    print("MEASUREMENTS", f"{package['measurement_definitions_complete']}/{package['measurement_definitions_expected']}")
    print("GEOMETRY_BUILD_AUTHORIZED", package["geometry_build_authorized"])
    print("OUTPUT", args.output)
    return 1 if package["status"] in {"invalid_metrology_input", "invalid_station_mapping", "inconsistent_measured_geometry"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
