#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Propose an explicit vehicle-map to Compact V2 native seat-frame mapping.

Consumes measured tyre-axis targets from the corrected vehicle visual proxy
and the existing two-platform static arm-reach report. Only reported seat
centres are transformed; this does not reposition CAD assemblies or certify
wheel contact, fit, clearance, load, or mechanical release.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_VEHICLE_AUDIT = ROOT / "cad/reports/vehicle/vehicle_reference_geometry_coordinate_aligned_v2.json"
DEFAULT_ROBOT_STUDY = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/vehicle/vehicle_dual_platform_reference_frame_mapping_v1.json"


def rotate_robot_native_to_vehicle_map(point_mm: list[float]) -> list[float]:
    """Candidate rigid frame mapping: Rz(pi), with origin shared at vehicle centre."""
    x, y, z = (float(value) for value in point_mm)
    return [-x, -y, z]


def _wheel_target(vehicle_audit: dict, robot_name: str, wheel_side: str) -> tuple[str, list[float]]:
    wheel_id = f"{robot_name.lower()}_{wheel_side.lower()}"
    if wheel_id not in vehicle_audit["wheel_axis_centres"]:
        raise ValueError(f"missing wheel axis target in vehicle geometry audit: {wheel_id}")
    target_m = vehicle_audit["wheel_axis_centres"][wheel_id]
    return wheel_id, [float(value) * 1000.0 for value in target_m]


def build_mapping(vehicle_audit_path: Path = DEFAULT_VEHICLE_AUDIT,
                  robot_study_path: Path = DEFAULT_ROBOT_STUDY) -> dict[str, Any]:
    vehicle = json.loads(vehicle_audit_path.read_text(encoding="utf-8"))
    robot = json.loads(robot_study_path.read_text(encoding="utf-8"))
    if not vehicle.get("all_checks_passed"):
        raise ValueError("corrected vehicle coordinate audit is not fully passing")

    modules = robot["system"]["modules"]
    if len(modules) != 8 or robot["system"].get("robots") != 2:
        raise ValueError("expected the existing two-platform/eight-arm integration study")
    module_records = []
    for index, module in enumerate(modules):
        wheel_id, target = _wheel_target(vehicle, module["robot"], module["wheel_side"])
        source_seat = [float(value) for value in module["world_seat_centre_mm"]]
        mapped_seat = rotate_robot_native_to_vehicle_map(source_seat)
        delta = [mapped_seat[axis] - target[axis] for axis in range(3)]
        module_records.append({
            "module_index": index,
            "platform_station": module["robot"].lower(),
            "wheel_side": module["wheel_side"].lower(),
            "wheel_axis_target_id": wheel_id,
            "native_robot_scene_shoe_seat_centre_mm": source_seat,
            "candidate_vehicle_map_shoe_seat_centre_mm": mapped_seat,
            "vehicle_map_wheel_axis_centre_mm": target,
            "shoe_seat_centre_minus_wheel_axis_centre_mm": delta,
            "target_seat_local_mm_from_source_study": module.get("target_seat_local_mm"),
            "source_contact_reference_clearance_mm": module.get("contact_reference_clearance_mm"),
            "module_relocation_world_x_mm": module.get("module_relocation_world_x_mm"),
        })

    by_station = {station: [record for record in module_records if record["platform_station"] == station]
                  for station in ("front", "rear")}
    checks = {
        "vehicle_coordinate_audit_passes": vehicle.get("all_checks_passed", False),
        "robot_source_study_is_static_deployed_geometry_only": robot.get("status") == "DEPLOYED_ARM_REACH_GEOMETRY_STUDY_ONLY",
        "exactly_four_front_seat_records": len(by_station["front"]) == 4,
        "exactly_four_rear_seat_records": len(by_station["rear"]) == 4,
        "all_front_station_points_map_to_positive_x": all(r["candidate_vehicle_map_shoe_seat_centre_mm"][0] > 0 for r in by_station["front"]),
        "all_rear_station_points_map_to_negative_x": all(r["candidate_vehicle_map_shoe_seat_centre_mm"][0] < 0 for r in by_station["rear"]),
        "left_side_points_map_to_positive_y": all(r["candidate_vehicle_map_shoe_seat_centre_mm"][1] > 0 for r in module_records if r["wheel_side"] == "left"),
        "right_side_points_map_to_negative_y": all(r["candidate_vehicle_map_shoe_seat_centre_mm"][1] < 0 for r in module_records if r["wheel_side"] == "right"),
        "all_points_are_finite": all(math.isfinite(v) for r in module_records for v in r["candidate_vehicle_map_shoe_seat_centre_mm"]),
    }
    source_reports = {
        "vehicle_geometry_audit": str(vehicle_audit_path.resolve().relative_to(ROOT.resolve())),
        "vehicle_blend": vehicle.get("source_blend"),
        "robot_arm_reach_study": str(robot_study_path.resolve().relative_to(ROOT.resolve())),
        "robot_output_scene": robot.get("output_scene"),
        "robot_output_scene_sha256": robot.get("output_scene_sha256"),
    }
    return {
        "schema_version": 1,
        "status": "PROVISIONAL_SEAT_CENTRE_FRAME_MAPPING_NOT_PLATFORM_POSE_OR_MECHANICAL_RELEASE",
        "project_vehicle_frame": {"origin": "vehicle reference body centre at ground-plane origin", "+X": "front", "+Y": "left", "+Z": "up", "units": "mm"},
        "candidate_robot_native_to_vehicle_map_transform": {
            "description": "Rz(+pi) about shared origin; rotate native robot scene points and axes 180 degrees around +Z",
            "homogeneous_matrix": [[-1.0, 0.0, 0.0, 0.0], [0.0, -1.0, 0.0, 0.0],
                                   [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]],
            "basis_mapping": {"native_robot_plus_x": "vehicle_map_minus_x", "native_robot_plus_y": "vehicle_map_minus_y", "native_robot_plus_z": "vehicle_map_plus_z"},
            "scope": "coordinate mapping proposal applied to reported world shoe-seat centre points only; no CAD source transforms changed",
        },
        "vehicle_axle_reference_frames_mm": {
            "front": {"origin": [vehicle["measured"]["front_axle_x_m"] * 1000.0, 0.0, 0.0], "wheel_axis_centres": {"left": [vehicle["wheel_axis_centres"]["front_left"][i] * 1000.0 for i in range(3)], "right": [vehicle["wheel_axis_centres"]["front_right"][i] * 1000.0 for i in range(3)]}},
            "rear": {"origin": [vehicle["measured"]["rear_axle_x_m"] * 1000.0, 0.0, 0.0], "wheel_axis_centres": {"left": [vehicle["wheel_axis_centres"]["rear_left"][i] * 1000.0 for i in range(3)], "right": [vehicle["wheel_axis_centres"]["rear_right"][i] * 1000.0 for i in range(3)]}},
            "wheelbase_m": vehicle["measured"]["wheelbase_m"],
            "front_track_m": vehicle["measured"]["front_track_m"],
            "rear_track_m": vehicle["measured"]["rear_track_m"],
        },
        "platform_module_seat_centres": module_records,
        "checks": checks,
        "all_coordinate_mapping_checks_passed": all(checks.values()),
        "mechanical_release": {
            "status": "NOT_RELEASED",
            "robot_platform_base_poses": "UNRESOLVED_NOT_DERIVED_FROM_SHOE_CENTRES",
            "wheel_contact_and_pressure": "NOT_VALIDATED",
            "robot_to_vehicle_clearance": "NOT_VALIDATED_BY_THIS_MAPPING",
            "motion_path_and_synchronization": "NOT_VALIDATED",
            "blockers": ["ROB-01_PARTIAL", "ROB-02_BLOCKED", "MOB-01_BLOCKED", "VEH-04_BLOCKED", "P1_METROLOGY_AND_LOAD_GATES_OPEN"],
        },
        "source_reports": source_reports,
        "limitations": [
            "The transform is a candidate frame reconciliation inferred from the sign conflict between the project vehicle convention and the existing study's named Front/Rear/Left/Right shoe-seat coordinates.",
            "Only the eight reported shoe-seat centres are transformed. The two platform CAD assemblies, root frames, wheel axes, and mechanical parts have not been transformed or recompiled here.",
            "The signed offsets between shoe-seat centres and tyre-axis centres are reported, not interpreted as contact-surface gaps; pad surface orientation and contact patch are not validated by point centres.",
            "The source arm-reach study is a static deployed geometry study, not a full deployment sweep or physical fit validation.",
            "No robot platform base pose, insertion corridor, load, material, force, contact pressure, tyre deformation or safety claim is made.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vehicle-audit", type=Path, default=DEFAULT_VEHICLE_AUDIT)
    parser.add_argument("--robot-study", type=Path, default=DEFAULT_ROBOT_STUDY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = build_mapping(args.vehicle_audit, args.robot_study)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "checks": result["checks"],
                      "all_coordinate_mapping_checks_passed": result["all_coordinate_mapping_checks_passed"],
                      "mechanical_release": result["mechanical_release"]}, indent=2))
    if not result["all_coordinate_mapping_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
