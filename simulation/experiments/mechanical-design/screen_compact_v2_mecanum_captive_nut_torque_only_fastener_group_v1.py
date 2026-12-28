#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen the nine-fastener Mecanum side-plate group under wheel-torque demand only."""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOAD_REPORT = ROOT / "simulation/results/hardware_runtime_closed_loop_v1.json"
CENTRES_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
ROLLER_LOAD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_pin_bending_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json"

TORQUE_MULTIPLIERS = (1.0, 1.5, 2.0)
FACE_SHARES = {
    "single_face_takes_full_wheel_torque": 1.0,
    "two_faces_share_torque_equally": 0.5,
}


def _finite(value: object, label: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _group_response(
    points: list[dict[str, float | int]],
    moment_nmm: float,
) -> dict[str, object]:
    """Linear elastic bolt-group response to a pure in-plane couple.

    Coordinates are the attachment locations in the wheel-side X/Z plane.
    All fasteners are assigned equal in-plane stiffness.  The response is a
    kinematic/force-distribution proxy, not a joint-capacity calculation.
    """
    count = len(points)
    if count < 2:
        raise ValueError("At least two fastener points are required")
    cx = sum(float(point["x_mm"]) for point in points) / count
    cz = sum(float(point["z_mm"]) for point in points) / count
    offsets = [
        (float(point["x_mm"]) - cx, float(point["z_mm"]) - cz)
        for point in points
    ]
    polar_sum = sum(dx * dx + dz * dz for dx, dz in offsets)
    if polar_sum <= 0.0:
        raise ValueError("Fastener-group polar sum must be positive")

    loads = []
    sum_fx = 0.0
    sum_fz = 0.0
    reconstructed_moment = 0.0
    for point, (dx, dz) in zip(points, offsets):
        fx = -moment_nmm * dz / polar_sum
        fz = moment_nmm * dx / polar_sum
        magnitude = math.hypot(fx, fz)
        sum_fx += fx
        sum_fz += fz
        reconstructed_moment += dx * fz - dz * fx
        loads.append({
            "candidate_index": int(point["candidate_index"]),
            "x_mm": float(point["x_mm"]),
            "z_mm": float(point["z_mm"]),
            "radius_from_group_centroid_mm": math.hypot(dx, dz),
            "in_plane_shear_x_n": fx,
            "in_plane_shear_z_n": fz,
            "in_plane_shear_magnitude_n": magnitude,
        })

    magnitudes = [float(row["in_plane_shear_magnitude_n"]) for row in loads]
    return {
        "group_centroid_x_mm": cx,
        "group_centroid_z_mm": cz,
        "bolt_group_polar_sum_r2_mm2": polar_sum,
        "applied_moment_nmm": moment_nmm,
        "resultant_force_x_n": sum_fx,
        "resultant_force_z_n": sum_fz,
        "reconstructed_moment_nmm": reconstructed_moment,
        "maximum_fastener_shear_n": max(magnitudes),
        "mean_fastener_shear_n": sum(magnitudes) / count,
        "minimum_fastener_shear_n": min(magnitudes),
        "fasteners": loads,
    }


def run_screen() -> dict[str, object]:
    load_data = json.loads(LOAD_REPORT.read_text(encoding="utf-8"))
    roller_data = json.loads(ROLLER_LOAD_REPORT.read_text(encoding="utf-8"))
    nominal = next(
        row for row in load_data["summaries"]
        if row["case"] == "nominal_full_closed_loop_mission"
    )
    peak_torques = {
        str(key): _finite(value, f"peak wheel torque {key}")
        for key, value in nominal["peak_wheel_output_torque_nm"].items()
    }
    if not peak_torques:
        raise ValueError("Nominal mission contains no per-wheel peak torque values")
    torque_nm = max(peak_torques.values())

    grouped: dict[tuple[str, str, str], list[dict[str, float | int]]] = defaultdict(list)
    with CENTRES_CSV.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["robot_end"], row["wheel_position"], row["face_side"])
            grouped[key].append({
                "candidate_index": int(row["candidate_index"]),
                "x_mm": _finite(row["x_mm"], "x_mm"),
                "z_mm": _finite(row["z_mm"], "z_mm"),
            })

    if len(grouped) != 16 or any(len(points) != 9 for points in grouped.values()):
        raise ValueError("Expected 16 interfaces with exactly 9 fastener centres each")

    interfaces = []
    for (robot_end, wheel_position, face_side), points in sorted(grouped.items()):
        base = _group_response(points, torque_nm * 1000.0)
        interfaces.append({
            "robot_end": robot_end,
            "wheel_position": wheel_position,
            "face_side": face_side,
            "fastener_count": len(points),
            "group_centroid_x_mm": base["group_centroid_x_mm"],
            "group_centroid_z_mm": base["group_centroid_z_mm"],
            "bolt_group_polar_sum_r2_mm2": base["bolt_group_polar_sum_r2_mm2"],
            "base_full_torque_one_face_response": {
                "applied_moment_nmm": base["applied_moment_nmm"],
                "resultant_force_x_n": base["resultant_force_x_n"],
                "resultant_force_z_n": base["resultant_force_z_n"],
                "reconstructed_moment_nmm": base["reconstructed_moment_nmm"],
                "maximum_fastener_shear_n": base["maximum_fastener_shear_n"],
                "mean_fastener_shear_n": base["mean_fastener_shear_n"],
                "minimum_fastener_shear_n": base["minimum_fastener_shear_n"],
                "fasteners": base["fasteners"],
            },
        })

    scenarios = []
    for share_name, face_share in FACE_SHARES.items():
        for multiplier in TORQUE_MULTIPLIERS:
            moment_nmm = torque_nm * 1000.0 * face_share * multiplier
            responses = [
                _group_response(
                    [
                        {"candidate_index": int(row["candidate_index"]),
                         "x_mm": float(row["x_mm"]),
                         "z_mm": float(row["z_mm"])}
                        for row in item["base_full_torque_one_face_response"]["fasteners"]
                    ],
                    moment_nmm,
                )
                for item in interfaces
            ]
            scenarios.append({
                "scenario": share_name,
                "face_torque_share_fraction": face_share,
                "torque_sensitivity_multiplier": multiplier,
                "per_face_moment_nmm": moment_nmm,
                "maximum_fastener_in_plane_shear_across_16_interfaces_n": max(
                    float(response["maximum_fastener_shear_n"]) for response in responses
                ),
                "minimum_fastener_in_plane_shear_across_16_interfaces_n": min(
                    float(response["minimum_fastener_shear_n"]) for response in responses
                ),
                "mean_fastener_in_plane_shear_across_16_interfaces_n": sum(
                    float(response["mean_fastener_shear_n"]) for response in responses
                ) / len(responses),
                "force_and_moment_equilibrium_max_residual": max(
                    abs(float(response["resultant_force_x_n"])) +
                    abs(float(response["resultant_force_z_n"])) +
                    abs(float(response["reconstructed_moment_nmm"]) - moment_nmm)
                    for response in responses
                ),
            })

    load_basis = load_data["load_and_traction_model"]
    roller_load = roller_data["load_case"]
    return {
        "audit": "compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1",
        "status": "TORQUE_ONLY_FASTENER_GROUP_SENSITIVITY_COMPLETED_NOT_STRUCTURAL",
        "sources": {
            "wheel_torque_report": str(LOAD_REPORT.relative_to(ROOT)),
            "attachment_centres": str(CENTRES_CSV.relative_to(ROOT)),
            "wheel_normal_load_reference": str(ROLLER_LOAD_REPORT.relative_to(ROOT)),
            "mission_case": nominal["case"],
        },
        "torque_input": {
            "per_wheel_peak_torque_nm": peak_torques,
            "screening_torque_nm_used_for_all_groups": torque_nm,
            "source_field": "summaries[nominal_full_closed_loop_mission].peak_wheel_output_torque_nm",
            "wheel_output_torque_limit_configured": nominal["wheel_output_torque_limit_configured"],
            "configured_wheel_output_torque_limit_nm": load_basis["max_wheel_output_torque_nm"],
            "interpretation": (
                "Maximum simulated traction-demand torque in the nominal mission. "
                "It is not a motor/reducer stall torque, a rated torque limit, or a verified upper bound."
            ),
        },
        "vehicle_load_context": {
            "vehicle_mass_kg": load_basis["mass_kg"],
            "vehicle_mass_status": load_basis["mass_status"],
            "front_static_share_assumption": load_basis["front_static_share_assumption"],
            "cg_height_m_assumption": load_basis["cg_height_m_assumption"],
            "front_platform_wheel_normal_load_n": roller_load["front_platform_wheel_normal_load_n"],
            "rear_platform_wheel_normal_load_n": roller_load["rear_platform_wheel_normal_load_n"],
            "normal_load_interpretation": (
                "These vertical wheel-support reactions are provisional system inputs. "
                "They are not converted into M3 tension, shear, bearing or prying loads because "
                "the physical carrier-to-side-plate load path is not defined."
            ),
            "yaw_moment_demand_nm": load_basis["yaw_moment_demand_nm"],
            "yaw_moment_status": load_basis["yaw_moment_status"],
            "mecanum_contact_geometry_status": load_basis["mecanum_contact_geometry_audit"]["status"],
        },
        "geometry": {
            "interfaces": len(interfaces),
            "fasteners_per_interface": 9,
            "total_fastener_sites": sum(int(item["fastener_count"]) for item in interfaces),
            "source_candidate_centres_csv": str(CENTRES_CSV.relative_to(ROOT)),
            "attachment_radius_from_group_centroid_mm": [
                min(
                    float(site["radius_from_group_centroid_mm"])
                    for site in item["base_full_torque_one_face_response"]["fasteners"]
                )
                for item in interfaces
            ],
            "nominal_fastener_definition": "V4 M3x0.5 threaded captive-nut geometry proxy; no helical thread flanks",
        },
        "method": {
            "force_model": "2D rigid-plate elastic bolt-group distribution under a pure couple only",
            "distribution": "equal in-plane stiffness at all nine fasteners; force magnitude proportional to radius from the group centroid",
            "equations": [
                "x_bar = sum(x_i)/n; z_bar = sum(z_i)/n",
                "J_g = sum((x_i-x_bar)^2 + (z_i-z_bar)^2)",
                "F_xi = -M*(z_i-z_bar)/J_g",
                "F_zi = M*(x_i-x_bar)/J_g",
                "F_i = sqrt(F_xi^2 + F_zi^2)",
            ],
            "face_share_cases_are_assumptions": True,
            "torque_multipliers_are_sensitivity_axes_not_dynamic_factors": True,
        },
        "interfaces": interfaces,
        "scenarios": scenarios,
        "not_modelled": [
            "direct in-plane force resultant in addition to the pure couple",
            "axial separation, screw tension, prying and cap/side-plate bending",
            "frictional load transfer from clamp preload and loss of preload",
            "bolt-hole bearing, edge tear-out, net-section failure and local monoblock stress",
            "thread stripping, fastener proof/tensile strength, fatigue, vibration loosening and corrosion",
            "unequal fastener stiffness, clearances, slip before bearing and nonlinear contact",
            "actual motor/reducer stall or current-limit torque and transient wheel torque",
            "verified mechanical connection between the two wheel faces or equal torque sharing",
        ],
        "interpretation": (
            "This is a traceable torque-only bolt-group sensitivity, not a design load case. "
            "The calculated in-plane fastener forces cannot establish the M3 joint as adequate. "
            "The separate vertical wheel load remains unallocated because the physical joint/load path "
            "and the roller/plate/carrier contact reactions are not defined."
        ),
        "authorizations": {
            "fastener_material_selected": False,
            "fastener_strength_grade_selected": False,
            "preload_or_tightening_torque_selected": False,
            "thread_stripping_capacity_validated": False,
            "anti_rotation_capacity_validated": False,
            "joint_strength_validated": False,
            "loaded_operation_authorized": False,
            "structural_release": False,
            "manufacturing_release": False,
        },
    }


def main() -> None:
    report = run_screen()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    summary = {
        "status": report["status"],
        "torque_input": report["torque_input"],
        "geometry": report["geometry"],
        "scenarios": report["scenarios"],
        "output": str(OUTPUT.relative_to(ROOT)),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
