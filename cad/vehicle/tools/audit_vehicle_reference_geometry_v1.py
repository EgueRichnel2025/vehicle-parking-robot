#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the detailed vehicle-reference Blender scene against project frames.

Run inside Blender with the source .blend opened. This script is read-only:
it reports geometry bounds, wheel axes, side labels, and source-file hashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SPEC = ROOT / "cad/vehicle/specifications/vehicle_reference_parameters.json"
DEFAULT_REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_geometry_audit_v1.json"
COLLECTIONS = {
    "body_shell": "01_BODY_SHELL",
    "glazing": "02_GLAZING",
    "wheels_and_tyres": "03_WHEELS_AND_TYRES",
    "exterior_trim_and_lights": "04_EXTERIOR_TRIM_AND_LIGHTS",
}
TYRE_NAMES = {
    "front_left": "Front_Left_Tyre_195_65_R15",
    "front_right": "Front_Right_Tyre_195_65_R15",
    "rear_left": "Rear_Left_Tyre_195_65_R15",
    "rear_right": "Rear_Right_Tyre_195_65_R15",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def object_bounds(obj, depsgraph) -> dict:
    evaluated = obj.evaluated_get(depsgraph)
    points = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    bounds = [[min(point[axis] for point in points), max(point[axis] for point in points)]
              for axis in range(3)]
    return {
        "bounds_m": bounds,
        "dimensions_m": [pair[1] - pair[0] for pair in bounds],
        "center_m": [(pair[0] + pair[1]) / 2.0 for pair in bounds],
    }


def collection_bounds(name: str, depsgraph) -> dict:
    collection = bpy.data.collections.get(name)
    if collection is None:
        raise ValueError(f"Required vehicle collection is missing: {name}")
    objects = [obj for obj in collection.objects if obj.type == "MESH"]
    if not objects:
        raise ValueError(f"Vehicle collection contains no mesh objects: {name}")
    all_points = []
    for obj in objects:
        evaluated = obj.evaluated_get(depsgraph)
        all_points.extend(evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box)
    bounds = [[min(point[axis] for point in all_points), max(point[axis] for point in all_points)]
              for axis in range(3)]
    return {
        "collection_name": name,
        "mesh_object_count": len(objects),
        "bounds_m": bounds,
        "dimensions_m": [pair[1] - pair[0] for pair in bounds],
    }


def audit_vehicle_reference(spec_path: Path, source_blend: Path) -> dict:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    source_hash_before = sha256(source_blend)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    collections = {key: collection_bounds(value, depsgraph) for key, value in COLLECTIONS.items()}
    wheels = {key: object_bounds(bpy.data.objects[name], depsgraph)
              for key, name in TYRE_NAMES.items() if bpy.data.objects.get(name)}
    missing_wheels = sorted(set(TYRE_NAMES) - set(wheels))
    if missing_wheels:
        raise ValueError(f"Vehicle reference is missing named tyres: {missing_wheels}")

    front_grille = object_bounds(bpy.data.objects["SE2025_Front_Grille"], depsgraph)
    rear_lamps = [object_bounds(bpy.data.objects[name], depsgraph)["center_m"][0]
                  for name in ("SE2025_Left_Rear_Lamp", "SE2025_Right_Rear_Lamp")]

    centres = {key: value["center_m"] for key, value in wheels.items()}
    measured_wheelbase = abs(centres["front_left"][0] - centres["rear_left"][0])
    measured_front_track = abs(centres["front_left"][1] - centres["front_right"][1])
    measured_rear_track = abs(centres["rear_left"][1] - centres["rear_right"][1])
    measured_tire_diameter = wheels["front_left"]["dimensions_m"][2]
    body_length, body_width, _ = collections["body_shell"]["dimensions_m"]
    mirror_to_mirror_width = collections["exterior_trim_and_lights"]["dimensions_m"][1]

    expected = {
        "overall_length_m": float(spec["overall_length"]) / 1000.0,
        "overall_width_m": float(spec["overall_width"]) / 1000.0,
        "wheelbase_m": float(spec["wheelbase"]) / 1000.0,
        "front_track_m": float(spec["front_track"]) / 1000.0,
        "rear_track_m": float(spec["rear_track"]) / 1000.0,
        "front_axle_x_m": float(spec["front_axle_x"]) / 1000.0,
        "rear_axle_x_m": float(spec["rear_axle_x"]) / 1000.0,
        "front_left_y_m": float(spec["front_wheel_y"]) / 1000.0,
        "rear_left_y_m": float(spec["rear_wheel_y"]) / 1000.0,
        "tire_diameter_m": float(spec["tire_theoretical_diameter"]) / 1000.0,
    }
    measured = {
        "body_shell_length_m": body_length,
        "body_shell_width_m": body_width,
        "mirror_to_mirror_width_m": mirror_to_mirror_width,
        "wheelbase_m": measured_wheelbase,
        "front_track_m": measured_front_track,
        "rear_track_m": measured_rear_track,
        "front_axle_x_m": (centres["front_left"][0] + centres["front_right"][0]) / 2,
        "rear_axle_x_m": (centres["rear_left"][0] + centres["rear_right"][0]) / 2,
        "front_left_y_m": centres["front_left"][1],
        "rear_left_y_m": centres["rear_left"][1],
        "tire_diameter_m": measured_tire_diameter,
        "front_grille_center_x_m": front_grille["center_m"][0],
        "rear_lamps_mean_x_m": sum(rear_lamps) / len(rear_lamps),
    }

    tolerance = 0.002  # 2 mm screening tolerance for geometry extracted from this proxy.
    checks = {
        "body_shell_length_matches_reference_within_2mm": abs(body_length - expected["overall_length_m"]) <= tolerance,
        "body_shell_width_matches_reference_within_2mm": abs(body_width - expected["overall_width_m"]) <= tolerance,
        "wheelbase_matches_reference_within_2mm": abs(measured_wheelbase - expected["wheelbase_m"]) <= tolerance,
        "front_track_matches_reference_within_2mm": abs(measured_front_track - expected["front_track_m"]) <= tolerance,
        "rear_track_matches_reference_within_2mm": abs(measured_rear_track - expected["rear_track_m"]) <= tolerance,
        "tire_diameter_matches_reference_within_2mm": abs(measured_tire_diameter - expected["tire_diameter_m"]) <= tolerance,
        "front_axle_sign_matches_project_plus_x_front": centres["front_left"][0] > 0 and centres["front_right"][0] > 0,
        "rear_axle_sign_matches_project_minus_x_rear": centres["rear_left"][0] < 0 and centres["rear_right"][0] < 0,
        "left_wheels_match_project_plus_y_left": centres["front_left"][1] > 0 and centres["rear_left"][1] > 0,
        "right_wheels_match_project_minus_y_right": centres["front_right"][1] < 0 and centres["rear_right"][1] < 0,
        "front_grille_is_on_positive_x_side": measured["front_grille_center_x_m"] > 0,
        "rear_lamps_are_on_negative_x_side": measured["rear_lamps_mean_x_m"] < 0,
    }
    source_hash_after = sha256(source_blend)
    return {
        "schema_version": 1,
        "status": "REFERENCE_GEOMETRY_MEASURED_COORDINATE_CONVENTION_AUDIT",
        "source_blend": str(source_blend.resolve().relative_to(ROOT.resolve()))
            if source_blend.resolve().is_relative_to(ROOT.resolve()) else str(source_blend.resolve()),
        "source_blend_sha256_before": source_hash_before,
        "source_blend_sha256_after": source_hash_after,
        "source_blend_unchanged": source_hash_before == source_hash_after,
        "blender_version": bpy.app.version_string,
        "project_coordinate_convention": {"+X": "front", "+Y": "left", "+Z": "up"},
        "reference_parameters_source": str(spec_path.resolve().relative_to(ROOT.resolve())),
        "expected_dimensions_and_axes": expected,
        "collections": collections,
        "wheel_axis_centres": centres,
        "measured": measured,
        "dimension_screen_tolerance_m": tolerance,
        "checks": checks,
        "dimension_checks_passed": all(value for key, value in checks.items() if "sign_matches" not in key and "wheels_match" not in key and "is_on_" not in key and "lamps_are_" not in key),
        "coordinate_convention_passed": all(value for key, value in checks.items() if "sign_matches" in key or "wheels_match" in key or "is_on_" in key or "lamps_are_" in key),
        "all_checks_passed": all(checks.values()) and source_hash_before == source_hash_after,
        "detected_coordinate_correction": "ROTATE_VEHICLE_GEOMETRY_180_DEGREES_AROUND_Z" if not all(checks.values()) else "NONE",
        "limitations": [
            "This report measures the current Blender reference proxy; it does not prove OEM authenticity or mechanical fit.",
            "The 2 mm tolerance is an audit threshold for this proxy and is not a manufacturing tolerance.",
            "The overall body width is measured on the body shell collection; mirror-to-mirror width is reported separately.",
            "Wheel positions are based on named tyre mesh bounding-box centres, not measured suspension or hub CAD datums.",
        ],
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument("--source-blend", type=Path, default=Path(bpy.data.filepath))
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args(argv)
    report = audit_vehicle_reference(args.spec, args.source_blend)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(args.report), "measured": report["measured"],
                      "checks": report["checks"], "all_checks_passed": report["all_checks_passed"]}, indent=2))
    # The pre-correction audit is allowed to exit successfully while recording a coordinate failure.

if __name__ == "__main__":
    main()
