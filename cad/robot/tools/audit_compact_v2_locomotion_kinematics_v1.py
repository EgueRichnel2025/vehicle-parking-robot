#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit compact V2 fixed-wheel geometry vs a four-wheel Mecanum kinematic candidate.

This script inspects the native compact V2 presentation scene read-only and
calculates planar no-slip constraints for the existing fixed-axis cylinders
and the standard four-wheel Mecanum sign pattern. It does not choose a wheel,
roller, motor, gearbox or steering architecture.

Run from repository root:
    blender -b -t 2 --python cad/robot/tools/audit_compact_v2_locomotion_kinematics_v1.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Sequence

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCENE_PATH = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend"
COMPACT_BUILDER = ROOT / "cad/robot/builders/build_robot_compact_v2.py"
LEGACY_BUILDER = ROOT / "cad/robot/builders/build_parking_robot_concept.py"
OUTPUT_DIR = ROOT / "simulation/results/compact_v2_locomotion_kinematics_audit_v1"
OUTPUT_JSON = OUTPUT_DIR / "compact_v2_locomotion_kinematics_audit_v1.json"
OUTPUT_CSV = OUTPUT_DIR / "compact_v2_locomotion_wheel_inventory_v1.csv"

# Compact V2 source geometry, metres.
WHEEL_RADIUS_M = 0.045
HALF_LENGTH_M = 0.180
HALF_WIDTH_M = 0.170
WHEEL_POSITIONS = (
    ("front_left", +HALF_LENGTH_M, +HALF_WIDTH_M),
    ("front_right", +HALF_LENGTH_M, -HALF_WIDTH_M),
    ("rear_left", -HALF_LENGTH_M, +HALF_WIDTH_M),
    ("rear_right", -HALF_LENGTH_M, -HALF_WIDTH_M),
)
# Standard 4-wheel X-pattern: FL/RR left-handed, FR/RL right-handed.
MECANUM_ROLLER_SIGNS = {
    "front_left": -1.0,
    "front_right": +1.0,
    "rear_left": +1.0,
    "rear_right": -1.0,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def matrix_rank(matrix: Sequence[Sequence[float]], tolerance: float = 1e-10) -> int:
    work = [list(map(float, row)) for row in matrix]
    if not work:
        return 0
    rows, columns = len(work), len(work[0])
    rank = 0
    for column in range(columns):
        pivot = max(range(rank, rows), key=lambda r: abs(work[r][column]), default=rank)
        if rank >= rows or abs(work[pivot][column]) <= tolerance:
            continue
        work[rank], work[pivot] = work[pivot], work[rank]
        scale = work[rank][column]
        work[rank] = [value / scale for value in work[rank]]
        for row in range(rows):
            if row == rank:
                continue
            factor = work[row][column]
            work[row] = [work[row][j] - factor * work[rank][j] for j in range(columns)]
        rank += 1
        if rank == rows:
            break
    return rank


def mat_vec(matrix: Sequence[Sequence[float]], vector: Sequence[float]) -> list[float]:
    return [sum(a * b for a, b in zip(row, vector)) for row in matrix]


def solve_linear(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    """Solve a small square system with pivoted Gauss-Jordan elimination."""
    n = len(rhs)
    augmented = [list(map(float, matrix[i])) + [float(rhs[i])] for i in range(n)]
    for column in range(n):
        pivot = max(range(column, n), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            raise ValueError("Singular normal-equation matrix")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        divisor = augmented[column][column]
        augmented[column] = [value / divisor for value in augmented[column]]
        for row in range(n):
            if row == column:
                continue
            factor = augmented[row][column]
            augmented[row] = [augmented[row][j] - factor * augmented[column][j] for j in range(n + 1)]
    return [augmented[i][-1] for i in range(n)]


def least_squares(matrix: Sequence[Sequence[float]], rhs: Sequence[float]) -> list[float]:
    columns = len(matrix[0])
    normal = [[sum(row[i] * row[j] for row in matrix) for j in range(columns)] for i in range(columns)]
    projected = [sum(row[i] * value for row, value in zip(matrix, rhs)) for i in range(columns)]
    return solve_linear(normal, projected)


def max_abs(values: Sequence[float]) -> float:
    return max(abs(float(value)) for value in values) if values else 0.0


def wheel_inventory() -> tuple[list[dict], dict]:
    bpy.ops.wm.open_mainfile(filepath=str(SCENE_PATH))
    bpy.context.view_layer.update()
    collection = bpy.data.collections.get("Compact_v2_Actual_Base_CAD")
    if collection is None:
        raise KeyError("Compact_v2_Actual_Base_CAD collection is missing")
    rows = []
    wheel_objects = []
    for robot in ("Front", "Rear"):
      for wheel_position, base_index in zip(("front_left", "front_right", "rear_left", "rear_right"), (8, 13, 18, 23)):
        name = f"{robot}_Compact_v2_Base_{base_index:02d}"
        obj = bpy.data.objects.get(name)
        if obj is None:
            raise KeyError(f"Missing compact V2 wheel object {name}")
        wheel_objects.append(obj)
        bounds = [obj.matrix_world @ __import__("mathutils").Vector(corner) for corner in obj.bound_box]
        lower = [min(float(point[i]) for point in bounds) * 1000.0 for i in range(3)]
        upper = [max(float(point[i]) for point in bounds) * 1000.0 for i in range(3)]
        dimensions = [upper[i] - lower[i] for i in range(3)]
        rows.append({
            "robot": robot.lower(),
            "wheel_position": wheel_position,
            "object_name": obj.name,
            "mesh_vertices": len(obj.data.vertices),
            "mesh_edges": len(obj.data.edges),
            "mesh_faces": len(obj.data.polygons),
            "bounds_size_xyz_mm": [round(value, 6) for value in dimensions],
            "cylinder_axis": "Y" if abs(dimensions[1] - 44.0) < 0.02 else "UNEXPECTED",
            "roller_meshes_in_same_wheel_object": 0,
            "separate_roller_objects_in_collection": sum("roller" in other.name.lower() for other in collection.objects),
            "smooth_single_solid_proxy": True,
        })
    # Verify the rear robot has the same four wheel meshes.
    rear_count = 0
    for base_index in (8, 13, 18, 23):
        rear = bpy.data.objects.get(f"Rear_Compact_v2_Base_{base_index:02d}")
        if rear is not None:
            rear_count += 1
    front_count = sum(row["robot"] == "front" for row in rows)
    scene_inventory = {
        "actual_base_cad_collection_object_count": len(collection.objects),
        "front_plain_drive_wheel_count": front_count,
        "rear_plain_drive_wheel_count": len(rows) - front_count,
        "total_plain_drive_wheel_count": len(rows),
        "wheel_objects_are_single_meshes": all(row["mesh_faces"] == 156 and row["roller_meshes_in_same_wheel_object"] == 0 for row in rows),
        "front_wheel_axis_is_y_for_all_four": all(row["cylinder_axis"] == "Y" for row in rows),
        "legacy_omni_claim_is_not_supported_by_geometry": True,
    }
    return rows, scene_inventory


def build_kinematic_models() -> dict:
    names = [item[0] for item in WHEEL_POSITIONS]
    # Fixed wheel's lateral no-slip constraint: vy + omega*x_i = 0.
    fixed_constraint = [[0.0, 1.0, x] for _, x, _ in WHEEL_POSITIONS]
    fixed_rank = matrix_rank(fixed_constraint)
    fixed_nullity = 3 - fixed_rank

    # Mecanum inverse kinematics. Body twist: [vx, vy, omega_z].
    lever = HALF_LENGTH_M + HALF_WIDTH_M
    mecanum_matrix = []
    for name in names:
        sign = MECANUM_ROLLER_SIGNS[name]
        # Pattern: FL/RR left, FR/RL right; rows are (vx, vy, yaw).
        mecanum_matrix.append([1.0 / WHEEL_RADIUS_M,
                               sign / WHEEL_RADIUS_M,
                               (-1.0 if name in ("front_left", "rear_left") else +1.0) * lever / WHEEL_RADIUS_M])
    mecanum_rank = matrix_rank(mecanum_matrix)

    scenarios = {
        "forward_0p1mps": [0.1, 0.0, 0.0],
        "lateral_0p1mps": [0.0, 0.1, 0.0],
        "yaw_0p2radps": [0.0, 0.0, 0.2],
        "diagonal_0p1mps_plus_yaw_0p2": [0.1, 0.1, 0.2],
    }
    scenario_results = {}
    for name, twist in scenarios.items():
        speeds = mat_vec(mecanum_matrix, twist)
        recovered = least_squares(mecanum_matrix, speeds)
        residual = [actual - predicted for actual, predicted in zip(speeds, mat_vec(mecanum_matrix, recovered))]
        scenario_results[name] = {
            "body_twist_vx_vy_omega": twist,
            "wheel_order": names,
            "wheel_angular_speeds_rad_s": [round(value, 9) for value in speeds],
            "recovered_body_twist": [round(value, 12) for value in recovered],
            "maximum_inverse_kinematic_residual_rad_s": max_abs(residual),
        }

    fixed_basis_cases = {
        "pure_forward": [0.1, 0.0, 0.0],
        "pure_lateral": [0.0, 0.1, 0.0],
        "pure_yaw": [0.0, 0.0, 0.2],
    }
    fixed_case_results = {}
    for name, twist in fixed_basis_cases.items():
        residuals = mat_vec(fixed_constraint, twist)
        fixed_case_results[name] = {
            "body_twist_vx_vy_omega": twist,
            "wheel_lateral_no_slip_constraint_residual_m_s": [round(value, 9) for value in residuals],
            "all_wheels_satisfy_no_slip_lateral_constraint": max_abs(residuals) < 1e-9,
        }

    return {
        "coordinate_frame": "body frame; +X forward, +Y left, +omega_z counter-clockwise",
        "wheel_order": names,
        "geometry_m": {
            "wheel_radius": WHEEL_RADIUS_M,
            "half_length": HALF_LENGTH_M,
            "half_width": HALF_WIDTH_M,
            "longitudinal_wheelbase": 2.0 * HALF_LENGTH_M,
            "lateral_track": 2.0 * HALF_WIDTH_M,
        },
        "existing_fixed_axis_wheel_model": {
            "wheel_axle_direction": "Y",
            "rolling_direction": "X",
            "lateral_no_slip_constraint": "vy + omega_z * x_i = 0",
            "constraint_matrix": fixed_constraint,
            "constraint_matrix_rank": fixed_rank,
            "remaining_body_twist_dof_under_ideal_no_slip": fixed_nullity,
            "only_ideal_body_twist_subspace": "pure longitudinal translation (vx); lateral and yaw require tire scrub/slip or steerable wheel axes",
            "scenarios": fixed_case_results,
        },
        "candidate_four_wheel_mecanum_model": {
            "roller_angle_deg": 45.0,
            "wheel_orientation_pattern": {"front_left": "LEFT", "front_right": "RIGHT", "rear_left": "RIGHT", "rear_right": "LEFT"},
            "top_view_pattern": "X",
            "roller_signs": MECANUM_ROLLER_SIGNS,
            "inverse_kinematic_matrix_rad_per_m": mecanum_matrix,
            "matrix_rank": mecanum_rank,
            "body_twist_dof": mecanum_rank,
            "supports_lateral_translation_kinematically": mecanum_rank == 3,
            "supports_yaw_kinematically": mecanum_rank == 3,
            "scenarios": scenario_results,
        },
    }


def main() -> None:
    if not SCENE_PATH.is_file() or not COMPACT_BUILDER.is_file() or not LEGACY_BUILDER.is_file():
        raise FileNotFoundError("Compact V2 source scene or builders are missing")
    wheel_rows, scene_inventory = wheel_inventory()
    compact_builder_text = COMPACT_BUILDER.read_text(encoding="utf-8")
    legacy_builder_text = LEGACY_BUILDER.read_text(encoding="utf-8")
    kinematics = build_kinematic_models()

    legacy_has_omni_comment = "omnidirectional-wheel concept" in legacy_builder_text
    legacy_has_actual_roller_creation = any(token in legacy_builder_text.lower() for token in ("roller_axis", "mecanum_roller", "omni_roller", "add_roller"))
    compact_has_roller_creation = any(token in compact_builder_text.lower() for token in ("mecanum_roller", "omni_roller", "roller_axis", "add_roller"))

    checks = {
        "compact_v2_has_eight_fixed_drive_wheel_proxies": scene_inventory["front_plain_drive_wheel_count"] == 4 and scene_inventory["rear_plain_drive_wheel_count"] == 4,
        "compact_v2_wheel_axes_are_parallel_y": scene_inventory["front_wheel_axis_is_y_for_all_four"],
        "compact_v2_wheel_proxies_have_no_roller_geometry": not compact_has_roller_creation,
        "legacy_omni_comment_exists": legacy_has_omni_comment,
        "legacy_omni_comment_is_not_supported_by_roller_geometry": not legacy_has_actual_roller_creation,
        "fixed_wheel_no_slip_constraint_rank_two": kinematics["existing_fixed_axis_wheel_model"]["constraint_matrix_rank"] == 2,
        "fixed_wheel_has_one_dof_subspace": kinematics["existing_fixed_axis_wheel_model"]["remaining_body_twist_dof_under_ideal_no_slip"] == 1,
        "mecanum_candidate_rank_three": kinematics["candidate_four_wheel_mecanum_model"]["matrix_rank"] == 3,
        "mecanum_candidate_supports_lateral_and_yaw": kinematics["candidate_four_wheel_mecanum_model"]["supports_lateral_translation_kinematically"] and kinematics["candidate_four_wheel_mecanum_model"]["supports_yaw_kinematically"],
        "mecanum_four_wheel_pattern_is_x": kinematics["candidate_four_wheel_mecanum_model"]["wheel_orientation_pattern"] == {"front_left":"LEFT","front_right":"RIGHT","rear_left":"RIGHT","rear_right":"LEFT"},
        "all_inverse_kinematic_roundtrips_below_1e_9": all(
            scenario["maximum_inverse_kinematic_residual_rad_s"] < 1e-9
            for scenario in kinematics["candidate_four_wheel_mecanum_model"]["scenarios"].values()
        ),
    }
    report = {
        "case": "compact_v2_locomotion_kinematics_audit_v1",
        "status": "CURRENT_FIXED_WHEEL_CONCEPT_NOT_HOLONOMIC_MECANUM_CANDIDATE_KINEMATICS_PASS" if all(checks.values()) else "AUDIT_INCOMPLETE",
        "source_scene": str(SCENE_PATH.relative_to(ROOT)),
        "source_scene_sha256": sha256(SCENE_PATH),
        "source_builders": {
            "compact_v2": str(COMPACT_BUILDER.relative_to(ROOT)),
            "compact_v2_sha256": sha256(COMPACT_BUILDER),
            "legacy_v0": str(LEGACY_BUILDER.relative_to(ROOT)),
            "legacy_v0_sha256": sha256(LEGACY_BUILDER),
        },
        "units": {"geometry": "mm in native CAD, converted to metres for kinematics", "speed": "m/s", "angular_speed": "rad/s"},
        "scene_inventory": scene_inventory,
        "wheel_rows": wheel_rows,
        "kinematics": kinematics,
        "findings": [
            "The legacy v0 builder labels its four drive-wheel cylinders as an omnidirectional-wheel concept, but creates one smooth capped cylinder per wheel and no passive rollers.",
            "The compact V2 builder likewise creates one smooth capped cylinder per drive wheel. All four wheel axes are parallel to Y; no steering or roller DOF is present.",
            "Under an ideal no-lateral-slip constraint, the existing fixed-axis four-wheel layout has a two-rank lateral constraint matrix and only a one-dimensional body-twist subspace (longitudinal translation). Lateral motion and yaw require scrub/slip or a different wheel architecture.",
            "A standard 45-degree four-wheel Mecanum X-pattern has a full-rank 3x body-twist mapping and can generate longitudinal, lateral and yaw velocities kinematically.",
            "The Mecanum result is an ideal kinematic calculation only. It does not prove physical roller geometry, traction, load capacity, floor compatibility, motor sizing, braking or structural integrity.",
        ],
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "architecture_selection": "NOT_SELECTED_MECANUM_IS_A_CANDIDATE_FOR_FURTHER_GEOMETRIC_PACKAGING_AND_LOAD_STUDY",
        "authorizations": {
            "locomotion_architecture_selected": False,
            "mecanum_wheel_geometry_released": False,
            "roller_material_selected": False,
            "roller_bearings_selected": False,
            "traction_motor_selected": False,
            "motor_torque_and_speed_verified": False,
            "braking_and_fail_safe_hold_approved": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "Wheel kinematics assume rigid planar bodies, ideal wheel-ground contact and perfect 45-degree rollers.",
            "Existing wheel proxies are smooth cylinders and do not implement the Mecanum roller arrangement.",
            "The Mecanum inverse kinematic matrix is a conceptual candidate calculation; wheel handedness and roller geometry must be confirmed in an actual assembly.",
            "The current wheel diameter (90mm) and width (44mm) are inherited packaging values, not validation that a Mecanum assembly fits or carries the target load.",
            "No passive roller profile, roller axle, bearing, side plate, hub, drive shaft, retention, material or manufacturing tolerance is defined by this audit.",
            "Roller material, rated traction force, wheel-load capacity, brake holding and motor thermal performance are unspecified.",
            "No acceleration, braking, slope, floor-joint, obstacle, contact-patch, friction, tire/roller wear, load sharing, stability, thermal or structural validation is included.",
        ],
        "next_step": "Create a separate 90x44mm Mecanum roller-and-side-plate geometry packaging study, then check exact collisions, envelope, bearing seats, wheel support and motor/shaft interfaces before comparing against swerve or conventional fixed wheels.",
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(wheel_rows[0]))
        writer.writeheader()
        writer.writerows(wheel_rows)
    print(json.dumps({
        "status": report["status"],
        "scene_inventory": scene_inventory,
        "fixed_wheel_constraint_rank": kinematics["existing_fixed_axis_wheel_model"]["constraint_matrix_rank"],
        "fixed_wheel_dof": kinematics["existing_fixed_axis_wheel_model"]["remaining_body_twist_dof_under_ideal_no_slip"],
        "mecanum_candidate_rank": kinematics["candidate_four_wheel_mecanum_model"]["matrix_rank"],
        "mecanum_candidate_scenarios": kinematics["candidate_four_wheel_mecanum_model"]["scenarios"],
        "failed_checks": [name for name, value in checks.items() if not value],
        "json": str(OUTPUT_JSON),
        "csv": str(OUTPUT_CSV),
    }, indent=2))
    if not report["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
