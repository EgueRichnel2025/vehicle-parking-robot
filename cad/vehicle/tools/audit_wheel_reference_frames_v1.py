#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit four wheel reference frames in the aligned vehicle Blender proxy.

This script reads a derived .blend scene and its reference parameters without
modifying either. Wheel origins are deliberately not treated as wheel centres:
the tyre mesh bounding-box centres define the reference origins.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / "cad/vehicle/blender/derived/elantra_se_2025_body_reference_coordinate_aligned_v2.blend"
DEFAULT_SPEC = ROOT / "cad/vehicle/specifications/vehicle_reference_parameters.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/four_wheel_reference_frames_v1.json"
WHEELS = {
    "front_left": {"tyre": "Front_Left_Tyre_195_65_R15", "rim": "Front_Left_15in_Alloy_Rim", "hub": "Front_Left_Hub", "side": "left", "axle": "front"},
    "front_right": {"tyre": "Front_Right_Tyre_195_65_R15", "rim": "Front_Right_15in_Alloy_Rim", "hub": "Front_Right_Hub", "side": "right", "axle": "front"},
    "rear_left": {"tyre": "Rear_Left_Tyre_195_65_R15", "rim": "Rear_Left_15in_Alloy_Rim", "hub": "Rear_Left_Hub", "side": "left", "axle": "rear"},
    "rear_right": {"tyre": "Rear_Right_Tyre_195_65_R15", "rim": "Rear_Right_15in_Alloy_Rim", "hub": "Rear_Right_Hub", "side": "right", "axle": "rear"},
}
CENTRE_TOLERANCE_M = 0.001
AXIS_RATIO_MIN = 1.5


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def display_path(path: Path) -> str:
    resolved = path.resolve()
    return resolved.relative_to(ROOT.resolve()).as_posix() if resolved.is_relative_to(ROOT.resolve()) else str(resolved)


def object_mesh_bounds(obj: bpy.types.Object, depsgraph) -> dict[str, Any]:
    evaluated = obj.evaluated_get(depsgraph)
    points = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    if len(points) != 8:
        raise ValueError(f"Unexpected bounding-box corner count for {obj.name}: {len(points)}")
    bounds = [[min(float(point[axis]) for point in points), max(float(point[axis]) for point in points)]
              for axis in range(3)]
    dimensions = [pair[1] - pair[0] for pair in bounds]
    centre = [(pair[0] + pair[1]) / 2.0 for pair in bounds]
    return {
        "object_name": obj.name,
        "mesh_centre_xyz_m": centre,
        "object_origin_xyz_m": [float(value) for value in evaluated.matrix_world.translation],
        "bounds_xyz_m": bounds,
        "dimensions_xyz_m": dimensions,
    }


def close_vec(a: list[float], b: list[float], tolerance: float) -> bool:
    return all(abs(x - y) <= tolerance for x, y in zip(a, b, strict=True))


def audit(source_blend: Path, spec_path: Path) -> dict[str, Any]:
    if not source_blend.is_file() or not spec_path.is_file():
        raise FileNotFoundError(source_blend if not source_blend.is_file() else spec_path)
    if bpy.app.version < (5, 2, 0):
        raise RuntimeError(f"Blender 5.2+ required, found {bpy.app.version_string}")
    source_hash_before = sha256(source_blend)
    spec_hash_before = sha256(spec_path)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    depsgraph = bpy.context.evaluated_depsgraph_get()

    wheel_records = {}
    for wheel_name, names in WHEELS.items():
        missing = [names[key] for key in ("tyre", "rim", "hub") if bpy.data.objects.get(names[key]) is None]
        if missing:
            raise ValueError(f"Wheel {wheel_name} is missing required objects: {missing}")
        tyre = object_mesh_bounds(bpy.data.objects[names["tyre"]], depsgraph)
        rim = object_mesh_bounds(bpy.data.objects[names["rim"]], depsgraph)
        hub = object_mesh_bounds(bpy.data.objects[names["hub"]], depsgraph)
        tyre_dimensions = tyre["dimensions_xyz_m"]
        axle_axis_index = min(range(3), key=lambda axis: tyre_dimensions[axis])
        radial_extent = max(tyre_dimensions[i] for i in range(3) if i != axle_axis_index)
        axis_ratio = radial_extent / max(tyre_dimensions[axle_axis_index], 1e-12)
        if axis_ratio < AXIS_RATIO_MIN:
            raise ValueError(f"Tyre bounding box does not show a distinct axle thickness axis: {wheel_name}")
        centre = tyre["mesh_centre_xyz_m"]
        rim_centre = rim["mesh_centre_xyz_m"]
        hub_centre = hub["mesh_centre_xyz_m"]
        expected_outboard_sign = 1.0 if names["side"] == "left" else -1.0
        wheel_record = {
            "wheel_id": wheel_name,
            "axle": names["axle"],
            "side": names["side"],
            "tyre": tyre,
            "rim": rim,
            "hub": hub,
            "reference_frame_vehicle_to_wheel": {
                "definition": "T_V_W: origin at tyre-mesh bounding-box centre; columns +X forward, +Y left, +Z up",
                "origin_xyz_m": centre,
                "rotation_matrix_vehicle_from_wheel": [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
                "homogeneous_matrix_row_major": [
                    [1.0, 0.0, 0.0, centre[0]],
                    [0.0, 1.0, 0.0, centre[1]],
                    [0.0, 0.0, 1.0, centre[2]],
                    [0.0, 0.0, 0.0, 1.0],
                ],
                "nominal_axle_axis_vehicle": [0.0, 1.0, 0.0],
                "outboard_direction_vehicle": [0.0, expected_outboard_sign, 0.0],
                "nominal_forward_rolling_direction_vehicle": [1.0, 0.0, 0.0],
                "nominal_ground_contact_point_xyz_m": [centre[0], centre[1], 0.0],
            },
            "measurement_checks": {
                "rim_mesh_centre_matches_tyre_mesh_centre_within_1mm": close_vec(centre, rim_centre, CENTRE_TOLERANCE_M),
                "hub_mesh_centre_matches_tyre_mesh_centre_within_1mm": close_vec(centre, hub_centre, CENTRE_TOLERANCE_M),
                "axle_thickness_axis_is_vehicle_y": axle_axis_index == 1,
                "nominal_tyre_bottom_matches_z0_within_1mm": abs(centre[2] - tyre_dimensions[2] / 2.0) <= CENTRE_TOLERANCE_M,
                "wheel_side_sign_matches_project_y": centre[1] * expected_outboard_sign > 0,
                "wheel_axle_sign_matches_project_x": centre[0] > 0 if names["axle"] == "front" else centre[0] < 0,
            },
        }
        wheel_record["measurement_checks"]["all_passed"] = all(wheel_record["measurement_checks"].values())
        wheel_records[wheel_name] = wheel_record

    centres = {name: row["reference_frame_vehicle_to_wheel"]["origin_xyz_m"]
               for name, row in wheel_records.items()}
    front_x = sum(centres[name][0] for name in ("front_left", "front_right")) / 2.0
    rear_x = sum(centres[name][0] for name in ("rear_left", "rear_right")) / 2.0
    front_track = abs(centres["front_left"][1] - centres["front_right"][1])
    rear_track = abs(centres["rear_left"][1] - centres["rear_right"][1])
    wheelbase = front_x - rear_x
    mean_radius = sum(row["tyre"]["dimensions_xyz_m"][2] / 2.0 for row in wheel_records.values()) / 4.0
    reference = {
        "front_axle_x_m": spec["front_axle_x"] / 1000.0,
        "rear_axle_x_m": spec["rear_axle_x"] / 1000.0,
        "front_track_m": spec["front_track"] / 1000.0,
        "rear_track_m": spec["rear_track"] / 1000.0,
        "wheelbase_m": spec["wheelbase"] / 1000.0,
        "tire_theoretical_radius_m": spec["tire_theoretical_diameter"] / 2000.0,
    }
    aggregate_checks = {
        "exactly_four_wheel_frames_defined": len(wheel_records) == 4,
        "all_four_wheel_local_checks_pass": all(row["measurement_checks"]["all_passed"] for row in wheel_records.values()),
        "front_axle_centres_positive_x": front_x > 0,
        "rear_axle_centres_negative_x": rear_x < 0,
        "left_centres_positive_y": all(centres[name][1] > 0 for name in ("front_left", "rear_left")),
        "right_centres_negative_y": all(centres[name][1] < 0 for name in ("front_right", "rear_right")),
        "measured_wheelbase_matches_proxy_parameters_within_2mm": abs(wheelbase - reference["wheelbase_m"]) <= 0.002,
        "front_track_matches_proxy_parameters_within_2mm": abs(front_track - reference["front_track_m"]) <= 0.002,
        "rear_track_matches_proxy_parameters_within_2mm": abs(rear_track - reference["rear_track_m"]) <= 0.002,
        "mean_tire_radius_matches_proxy_parameter_within_2mm": abs(mean_radius - reference["tire_theoretical_radius_m"]) <= 0.002,
    }
    source_hash_after = sha256(source_blend)
    spec_hash_after = sha256(spec_path)
    return {
        "schema_version": 1,
        "status": "FOUR_WHEEL_REFERENCE_FRAMES_MEASURED_ON_ALIGNED_VEHICLE_PROXY",
        "source_blend": display_path(source_blend),
        "source_blend_sha256_before": source_hash_before,
        "source_blend_sha256_after": source_hash_after,
        "source_blend_unchanged": source_hash_before == source_hash_after,
        "reference_spec": display_path(spec_path),
        "reference_spec_sha256_before": spec_hash_before,
        "reference_spec_sha256_after": spec_hash_after,
        "reference_spec_unchanged": spec_hash_before == spec_hash_after,
        "blender_version": bpy.app.version_string,
        "project_coordinate_convention": {"+X": "front", "+Y": "left", "+Z": "up"},
        "wheel_frame_convention": {
            "origin": "centre of tyre mesh world-space axis-aligned bounding box",
            "wheel_frame_axes": {"+X": "forward", "+Y": "vehicle left", "+Z": "up"},
            "nominal_axle_axis": "+Y consistently on all four wheel frames; outboard direction is +Y on left, -Y on right",
            "rotation_axis_for_nominal_wheel_spin": "+Y in wheel reference frame; motor sign depends on mirrored drive convention and is not assigned here",
            "steering_axis": "+Z is a frame convention only; steering joints are not modelled or calibrated",
            "ground_plane_assumption": "vehicle frame z=0; nominal unloaded tyre radius inferred from proxy mesh bounding box",
        },
        "wheel_frames": wheel_records,
        "aggregate_measured_geometry": {
            "front_axle_mean_x_m": front_x,
            "rear_axle_mean_x_m": rear_x,
            "wheelbase_m": wheelbase,
            "front_track_m": front_track,
            "rear_track_m": rear_track,
            "mean_tire_radius_m": mean_radius,
            "nominal_tire_ground_contact_z_m": min(row["reference_frame_vehicle_to_wheel"]["origin_xyz_m"][2]
                                                   - row["tyre"]["dimensions_xyz_m"][2] / 2.0
                                                   for row in wheel_records.values()),
        },
        "project_parameter_comparison": {"reference": reference},
        "checks": aggregate_checks,
        "all_checks_passed": all(aggregate_checks.values()) and source_hash_before == source_hash_after and spec_hash_before == spec_hash_after,
        "limitations": [
            "The scene is a parametric/visual reference proxy, not OEM wheel-hub, knuckle or suspension CAD.",
            "Wheel frame origins come from tyre mesh bounding-box centres; tyre object origins are at world zero in this source and are explicitly not used.",
            "The +Y axle direction and +Z steering-axis convention are reference frames only; they do not establish physical spindle orientation, kingpin inclination, caster, camber, toe or steering geometry.",
            "The z=0 tyre contact plane is an unloaded nominal proxy condition; no tire deformation, suspension travel, vehicle load, ground slope or compliance is represented.",
            "The 2 mm checks only compare generated proxy geometry against project parameters; they are not OEM validation or manufacturing tolerances.",
            "No hub bearing, brake, knuckle, halfshaft, bolt pattern, dynamic wheel spin, drivetrain sign, traction or physical test is qualified.",
        ],
    }


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source-blend", type=Path)
    parser.add_argument("--spec", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    source = (args.source_blend or root / DEFAULT_SOURCE.relative_to(ROOT)).resolve()
    spec = (args.spec or root / DEFAULT_SPEC.relative_to(ROOT)).resolve()
    output = (args.output or root / DEFAULT_OUTPUT.relative_to(ROOT)).resolve()
    result = audit(source, spec)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": display_path(output), "wheel_frames": {
        key: value["reference_frame_vehicle_to_wheel"]["origin_xyz_m"]
        for key, value in result["wheel_frames"].items()},
        "aggregate_measured_geometry": result["aggregate_measured_geometry"],
        "checks": result["checks"], "all_checks_passed": result["all_checks_passed"]}, indent=2))
    if not result["all_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
