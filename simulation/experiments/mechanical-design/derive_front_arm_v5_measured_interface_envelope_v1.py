#!/usr/bin/env python3
"""Derive a traceable measurement envelope for the V5 chassis interface.

This deliberately produces only bounding envelopes and uncertainty bounds. It
never generates a saddle, mounting hardware, load-bearing geometry or a release.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
METROLOGY_SCRIPT = ROOT / "simulation/experiments/mechanical-design/front_arm_v5_chassis_interface_metrology_v1.py"
DEFAULT_INPUT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_measured_envelope_v1.json"


def _load_metrology_module() -> Any:
    spec = importlib.util.spec_from_file_location("front_arm_v5_metrology", METROLOGY_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load metrology validator: {METROLOGY_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _bounds(item: dict[str, Any]) -> dict[str, float]:
    values = [float(row["value_mm"]) for row in item["observations"]]
    uncertainty = float(item["expanded_uncertainty_mm"])
    return {
        "observed_min_mm": min(values),
        "observed_max_mm": max(values),
        "expanded_uncertainty_mm": uncertainty,
        "lower_bound_mm": min(values) - uncertainty,
        "upper_bound_mm": max(values) + uncertainty,
        "range_mm": max(values) - min(values),
    }


def derive_envelope(record: dict[str, Any]) -> dict[str, Any]:
    metrology = _load_metrology_module()
    validation = metrology.validate_record(record)
    base: dict[str, Any] = {
        "schema_version": "1.0",
        "study": "front_arm_v5_chassis_interface_measured_envelope_v1",
        "source_study": record.get("study"),
        "status": "BLOCKED_INCOMPLETE_PHYSICAL_METROLOGY",
        "scope": "measurement-derived bounding envelope only; not a saddle, support or structural design",
        "physical_interface_input_complete": validation["physical_interface_input_complete"],
        "metrology_status": validation["status"],
        "measurement_definitions_complete": validation["measurement_definitions_complete"],
        "measurement_definitions_expected": validation["measurement_definitions_expected"],
        "structure_type": validation["structure_type"],
        "component_id": record.get("context", {}).get("component_id"),
        "sample_id": record.get("context", {}).get("sample_id"),
        "errors": validation["errors"],
        "warnings": list(validation["warnings"]),
        "geometry_generation_allowed": False,
        "support_geometry_generation_allowed": False,
        "fit_accepted": False,
        "load_path_approved": False,
        "fea_authorized": False,
        "manufacturing_release_authorized": False,
        "loaded_motion_authorized": False,
        "vehicle_lifting_authorized": False,
        "derived_envelope": None,
        "decision": "No CAD support geometry is generated. Complete physical measurements and obtain engineering review before defining a mounting architecture.",
    }
    if validation["errors"] or not validation["physical_interface_input_complete"]:
        base["warnings"].append("Measured envelope unavailable: physical measurement record is incomplete or invalid.")
        return base

    measurements = record["measurements"]
    names = {
        "outer_width_y": "host.outer_width_y_mm",
        "outer_height_z": "host.outer_height_z_mm",
        "corner_radius_top_inboard": "host.corner_radius_top_inboard_mm",
        "corner_radius_top_outboard": "host.corner_radius_top_outboard_mm",
        "corner_radius_bottom_inboard": "host.corner_radius_bottom_inboard_mm",
        "corner_radius_bottom_outboard": "host.corner_radius_bottom_outboard_mm",
        "mount_usable_length_x": "mount_zone.usable_length_x_mm",
        "mount_usable_width_y": "mount_zone.usable_width_y_mm",
        "clearance_above": "mount_zone.clearance_above_mm",
        "clearance_below": "mount_zone.clearance_below_mm",
        "clearance_inboard": "mount_zone.inboard_clearance_mm",
        "clearance_outboard": "mount_zone.outboard_clearance_mm",
        "distance_to_member_end": "mount_zone.distance_to_longeron_end_mm",
        "distance_to_crossmember": "mount_zone.distance_to_adjacent_crossmember_mm",
    }
    envelope = {key: _bounds(measurements[source]) for key, source in names.items()}
    wall_summaries: dict[str, Any] = {}
    for face in record["context"].get("required_wall_faces", []):
        wall_summaries[face] = _bounds(record["wall_thickness_by_face"][face])

    structure_type = record["context"]["structure_type"]
    base.update({
        "status": "MEASURED_ENVELOPE_READY_FOR_ENGINEERING_REVIEW",
        "derived_envelope": {
            "units": "mm",
            "method": "worst-observed-value expanded by the recorded expanded uncertainty; no averaging or nominal fit selected",
            "outer_section": {
                "width_y": envelope["outer_width_y"],
                "height_z": envelope["outer_height_z"],
                "corner_radii": {key: value for key, value in envelope.items() if key.startswith("corner_radius_")},
                "top_surface_flatness": _bounds(measurements["host.top_surface_flatness_mm"]),
                "top_surface_slope_across_width": _bounds(measurements["host.top_surface_slope_across_width_mm"]),
                "longitudinal_straightness": _bounds(measurements["host.longitudinal_straightness_mm"]),
                "wall_thickness_by_face": wall_summaries,
            },
            "mount_zone": {
                "usable_length_x_lower_bound_mm": envelope["mount_usable_length_x"]["lower_bound_mm"],
                "usable_width_y_lower_bound_mm": envelope["mount_usable_width_y"]["lower_bound_mm"],
                "clearance_lower_bounds_mm": {
                    key: envelope[key]["lower_bound_mm"]
                    for key in ("clearance_above", "clearance_below", "clearance_inboard", "clearance_outboard", "distance_to_member_end", "distance_to_crossmember")
                },
            },
            "full_section_topology_reconstructed": False,
            "cross_section_shape_assumed": False,
            "fit_clearance_selected": False,
            "attachment_architecture_selected": False,
            "structure_type": structure_type,
        },
        "decision": "A conservative measurement envelope is available for engineering review. It is not a CAD fit, support geometry, contact definition, load path or manufacturing drawing.",
    })
    if structure_type in {"open_channel", "other"}:
        base["warnings"].append("Section topology is not reconstructible from the current metrology schema for this section type; a traceable profile outline/drawing and review are still required.")
    base["warnings"].append("Bounds are based on the recorded expanded uncertainties; instrument calibration, measurement method and source evidence still require independent review.")
    return base


def _read_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: JSON root must be an object")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--require-complete", action="store_true", help="return exit 2 unless physical metrology is complete")
    args = parser.parse_args()
    try:
        record = _read_object(args.input)
        report = derive_envelope(record)
    except (OSError, json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
        print(f"INPUT_ERROR: {exc}")
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("METROLOGY", f"{report['measurement_definitions_complete']}/{report['measurement_definitions_expected']}")
    print("STRUCTURE_TYPE", report["structure_type"])
    print("SUPPORT_GEOMETRY_GENERATION_ALLOWED", report["support_geometry_generation_allowed"])
    print("REPORT", args.output)
    if report["errors"]:
        return 1
    if args.require_complete and not report["physical_interface_input_complete"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
