#!/usr/bin/env python3
"""Pure validation and profile geometry helpers for measured V8 section review."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PACKAGE = ROOT / "cad/reports/robot/front_arm_v8_joint_parametric_geometry_v1.json"
DEFAULT_GATE = ROOT / "cad/reports/robot/front_arm_v8_joint_geometry_review_gate_v1.json"

RHS_FIELDS = {
    "width": "rhs.outer_width_mm",
    "height": "rhs.outer_height_mm",
    "top_left": "rhs.corner_radius.top_left_mm",
    "top_right": "rhs.corner_radius.top_right_mm",
    "bottom_left": "rhs.corner_radius.bottom_left_mm",
    "bottom_right": "rhs.corner_radius.bottom_right_mm",
}
SADDLE_FIELDS = {
    "opening": "saddle.pocket_opening_width_mm",
    "depth": "saddle.pocket_depth_mm",
    "left_radius": "saddle.inside_radius.left_mm",
    "right_radius": "saddle.inside_radius.right_mm",
}


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _value(profile: dict[str, Any], field: str) -> float:
    item = profile["parameters"][field]
    if not isinstance(item, dict) or not _finite(item.get("value_mm")):
        raise ValueError(f"missing finite measured value for {field}")
    return float(item["value_mm"])


def validate_review_gate(package: dict[str, Any], gate: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if package.get("status") != "geometry_parameters_ready_for_engineering_review":
        errors.append("parametric package is not complete and geometrically consistent")
    if package.get("geometry_build_authorized") is not False:
        errors.append("package authorization flag must remain false; the review gate is separate")
    if package.get("measurement_definitions_complete") != 27 or package.get("measurement_definitions_expected") != 27:
        errors.append("all 27 metrology definitions must be complete")
    preflight = package.get("geometry_preflight")
    if not isinstance(preflight, dict) or preflight.get("status") != "necessary_checks_passed":
        errors.append("parametric package geometry preflight has not passed")
    source_hash = package.get("input_sha256")
    hash_is_valid = isinstance(source_hash, str) and len(source_hash) == 64
    if hash_is_valid:
        try:
            int(source_hash, 16)
        except ValueError:
            hash_is_valid = False
    if not hash_is_valid:
        errors.append("package input_sha256 is missing or malformed")
    if gate.get("schema_version") != "1.0":
        errors.append("review gate schema_version must be '1.0'")
    if gate.get("status") != "approved_for_profile_visualization_only":
        errors.append("review gate is not explicitly approved for profile visualization")
    if gate.get("approval_scope") != "profile_visualization_only":
        errors.append("approval_scope must be profile_visualization_only")
    if gate.get("source_input_sha256") != source_hash:
        errors.append("review gate source_input_sha256 does not match the measured input package")

    reviewer = gate.get("reviewer")
    if not isinstance(reviewer, dict):
        errors.append("reviewer metadata is required")
    else:
        for key in ("name_or_id", "role", "review_date"):
            if not isinstance(reviewer.get(key), str) or not reviewer[key].strip():
                errors.append(f"reviewer.{key} is required")
        if isinstance(reviewer.get("review_date"), str) and reviewer["review_date"].strip():
            try:
                from datetime import date
                date.fromisoformat(reviewer["review_date"])
            except ValueError:
                errors.append("reviewer.review_date must use ISO format YYYY-MM-DD")

    transform = gate.get("rhs_to_saddle_transform")
    if not isinstance(transform, dict):
        errors.append("rhs_to_saddle_transform is required")
    else:
        for group, expected in (("translation_mm", ("x", "y", "z")), ("rotation_deg", ("x", "y", "z"))):
            values = transform.get(group)
            if not isinstance(values, dict) or any(not _finite(values.get(axis)) for axis in expected):
                errors.append(f"rhs_to_saddle_transform.{group} must define finite x/y/z values")

    stations = package.get("parametric_profiles") or {}
    if not isinstance(stations, dict):
        stations = {}
    rhs_section = stations.get("rhs_cross_sections") or {}
    saddle_section = stations.get("saddle_pocket_sections") or {}
    rhs_profiles = rhs_section.get("profiles", []) if isinstance(rhs_section, dict) else []
    saddle_profiles = saddle_section.get("profiles", []) if isinstance(saddle_section, dict) else []
    rhs_names = [p.get("station") for p in rhs_profiles if isinstance(p, dict)]
    saddle_names = [p.get("station") for p in saddle_profiles if isinstance(p, dict)]
    if not rhs_names or not saddle_names:
        errors.append("both RHS and saddle profile stations are required")
    elif set(rhs_names) != set(saddle_names) or len(rhs_names) != len(set(rhs_names)) or len(saddle_names) != len(set(saddle_names)):
        errors.append("RHS and saddle profile station names must be identical and unique")
    station_x = gate.get("station_x_mm")
    if not isinstance(station_x, dict):
        errors.append("station_x_mm mapping is required")
    else:
        if set(station_x) != set(rhs_names):
            errors.append("station_x_mm must map every measured station exactly once")
        else:
            values = [station_x[name] for name in rhs_names]
            if any(not _finite(value) for value in values):
                errors.append("station_x_mm values must be finite")
            elif len(set(float(value) for value in values)) != len(values):
                errors.append("station_x_mm coordinates must be unique")
            elif values != sorted(values):
                errors.append("station_x_mm coordinates must follow the profile station order")
    return errors


def rounded_rectangle_profile(width_mm: float, height_mm: float, radii: dict[str, float], segments_per_corner: int = 8) -> list[tuple[float, float]]:
    """Create a CCW Y/Z outline with independently measured corner radii."""
    if not _finite(width_mm) or not _finite(height_mm) or width_mm <= 0 or height_mm <= 0:
        raise ValueError("rounded rectangle width and height must be positive finite values")
    if not isinstance(segments_per_corner, int) or segments_per_corner < 2:
        raise ValueError("segments_per_corner must be an integer >= 2")
    required = ("top_left", "top_right", "bottom_left", "bottom_right")
    if any(key not in radii or not _finite(radii[key]) or radii[key] <= 0 for key in required):
        raise ValueError("all four corner radii must be positive finite values")
    tl, tr, bl, br = (float(radii[key]) for key in required)
    if tl + tr >= width_mm or bl + br >= width_mm or tl + bl >= height_mm or tr + br >= height_mm:
        raise ValueError("corner radii overlap or do not fit inside the measured section")

    ymin, ymax = -width_mm / 2.0, width_mm / 2.0
    zmin, zmax = -height_mm / 2.0, height_mm / 2.0
    corners = [
        (ymax - tr, zmax - tr, tr, 0.0, 90.0),
        (ymin + tl, zmax - tl, tl, 90.0, 180.0),
        (ymin + bl, zmin + bl, bl, 180.0, 270.0),
        (ymax - br, zmin + br, br, 270.0, 360.0),
    ]
    points: list[tuple[float, float]] = []
    for cy, cz, radius, a0, a1 in corners:
        for index in range(segments_per_corner + 1):
            angle = math.radians(a0 + (a1 - a0) * index / segments_per_corner)
            point = (cy + radius * math.cos(angle), cz + radius * math.sin(angle))
            if not points or math.dist(points[-1], point) > 1e-9:
                points.append(point)
    return points


def saddle_pocket_profile(opening_mm: float, depth_mm: float, left_radius_mm: float, right_radius_mm: float, segments_per_corner: int = 8) -> list[tuple[float, float]]:
    """Create an open U-pocket boundary path; top endpoints remain open."""
    values = (opening_mm, depth_mm, left_radius_mm, right_radius_mm)
    if any(not _finite(value) or value <= 0 for value in values):
        raise ValueError("pocket opening, depth and inside radii must be positive finite values")
    if not isinstance(segments_per_corner, int) or segments_per_corner < 2:
        raise ValueError("segments_per_corner must be an integer >= 2")
    if left_radius_mm + right_radius_mm >= opening_mm:
        raise ValueError("pocket inside radii overlap across the measured opening")
    if max(left_radius_mm, right_radius_mm) >= depth_mm:
        raise ValueError("pocket inside radius must be smaller than measured pocket depth")
    ymin, ymax = -opening_mm / 2.0, opening_mm / 2.0
    bottom_z = -depth_mm
    points: list[tuple[float, float]] = [(ymin, 0.0), (ymin, bottom_z + left_radius_mm)]
    # Left bottom corner: from wall tangent (angle 180°) to floor tangent (270°).
    lc = (ymin + left_radius_mm, bottom_z + left_radius_mm)
    for index in range(segments_per_corner + 1):
        a = math.radians(180.0 + 90.0 * index / segments_per_corner)
        point = (lc[0] + left_radius_mm * math.cos(a), lc[1] + left_radius_mm * math.sin(a))
        if math.dist(points[-1], point) > 1e-9:
            points.append(point)
    points.append((ymax - right_radius_mm, bottom_z))
    # Right bottom corner: floor tangent (270°) to wall tangent (360°).
    rc = (ymax - right_radius_mm, bottom_z + right_radius_mm)
    for index in range(segments_per_corner + 1):
        a = math.radians(270.0 + 90.0 * index / segments_per_corner)
        point = (rc[0] + right_radius_mm * math.cos(a), rc[1] + right_radius_mm * math.sin(a))
        if math.dist(points[-1], point) > 1e-9:
            points.append(point)
    points.append((ymax, 0.0))
    return points


def prepare_scene_payload(package: dict[str, Any], gate: dict[str, Any]) -> dict[str, Any]:
    errors = validate_review_gate(package, gate)
    if errors:
        raise ValueError("profile scene preflight blocked: " + "; ".join(errors))
    profiles = package["parametric_profiles"]
    rhs_by_name = {p["station"]: p for p in profiles["rhs_cross_sections"]["profiles"]}
    saddle_by_name = {p["station"]: p for p in profiles["saddle_pocket_sections"]["profiles"]}
    station_names = list(rhs_by_name)
    station_data = []
    for station in station_names:
        rhs = rhs_by_name[station]
        saddle = saddle_by_name[station]
        rp = rhs["parameters"]
        sp = saddle["parameters"]
        rhs_loop = rounded_rectangle_profile(
            _value(rhs, RHS_FIELDS["width"]),
            _value(rhs, RHS_FIELDS["height"]),
            {key: _value(rhs, field) for key, field in RHS_FIELDS.items() if key not in ("width", "height")},
        )
        pocket_path = saddle_pocket_profile(
            _value(saddle, SADDLE_FIELDS["opening"]),
            _value(saddle, SADDLE_FIELDS["depth"]),
            _value(saddle, SADDLE_FIELDS["left_radius"]),
            _value(saddle, SADDLE_FIELDS["right_radius"]),
        )
        station_data.append({
            "station": station,
            "x_mm": float(gate["station_x_mm"][station]),
            "rhs_outer_loop_yz_mm": rhs_loop,
            "saddle_pocket_path_yz_mm": pocket_path,
        })
    return {
        "status": "profile_visualization_only",
        "source_input_sha256": package["input_sha256"],
        "approval": gate["reviewer"],
        "station_data": station_data,
        "rhs_to_saddle_transform": gate["rhs_to_saddle_transform"],
        "manufacturing_release_authorized": False,
        "solid_geometry_created": False,
        "interpretation": "Measured section curves only; no wall solids, saddle external envelope, weld solids, contact, or manufacturing geometry is inferred.",
    }


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, default=DEFAULT_PACKAGE)
    parser.add_argument("--gate", type=Path, default=DEFAULT_GATE)
    args = parser.parse_args()
    try:
        package = json.loads(args.package.read_text(encoding="utf-8"))
        gate = json.loads(args.gate.read_text(encoding="utf-8"))
        payload = prepare_scene_payload(package, gate)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print("BLOCKED", exc)
        return 2
    print("READY", payload["status"], "stations", len(payload["station_data"]))
    print("SCOPE", payload["interpretation"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
