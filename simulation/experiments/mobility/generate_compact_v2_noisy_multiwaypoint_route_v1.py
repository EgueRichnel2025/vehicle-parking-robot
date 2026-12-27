#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Simulate a two-platform multi-waypoint route with lag, latency, noise and slip."""
from __future__ import annotations

import csv
import json
import math
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.control import DualPlatformMobilityController, DualPlatformTrajectoryController
from src.mobility import MecanumGeometry, Pose2D, TwistAccelerationLimits
from src.navigation import (
    MecanumPoseController,
    PathState,
    PoseTrackingLimits,
    PoseWaypoint,
    WaypointPathController,
)
from src.simulation import DualMecanumPlant, MecanumPlantConfig

OUTPUT_CSV = ROOT / "simulation/results/compact_v2_noisy_multiwaypoint_route_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_noisy_multiwaypoint_route_v1.json"
DT_S = 0.02
MAX_STEPS = 1400
POST_COMPLETE_HOLD_STEPS = 30
SEED = 20261227

WAYPOINTS = (
    PoseWaypoint("approach_entry", Pose2D(0.24, 0.00, 0.00)),
    PoseWaypoint("lateral_alignment", Pose2D(0.24, 0.13, 0.00)),
    PoseWaypoint("heading_alignment", Pose2D(0.24, 0.13, 0.28)),
    PoseWaypoint("final_centering", Pose2D(0.40, 0.04, 0.42)),
)


def _pose_error(actual: Pose2D, target: Pose2D) -> dict[str, float]:
    return {
        "position_error_m": math.hypot(actual.x_m - target.x_m, actual.y_m - target.y_m),
        "heading_error_rad": abs((actual.yaw_rad - target.yaw_rad + math.pi) % (2 * math.pi) - math.pi),
    }


def build_simulation() -> tuple[list[dict[str, object]], dict[str, object]]:
    geometry = MecanumGeometry(0.0442, 0.180, 0.170)
    mobility = DualPlatformMobilityController(
        geometry, geometry, TwistAccelerationLimits(0.45, 0.65), 4.5
    )
    pose_controller = MecanumPoseController(
        PoseTrackingLimits(
            maximum_linear_speed_m_s=0.16,
            maximum_yaw_rate_rad_s=0.22,
            position_tolerance_m=0.018,
            heading_tolerance_rad=0.025,
            settling_linear_speed_m_s=0.012,
            settling_yaw_rate_rad_s=0.018,
        ),
        position_gain_s=1.5,
        heading_gain_s=1.8,
    )
    trajectory = DualPlatformTrajectoryController(
        mobility,
        pose_controller,
        maximum_position_disagreement_m=0.12,
        maximum_heading_disagreement_rad=0.18,
        maximum_twist_disagreement_m_s=0.15,
        maximum_yaw_rate_disagreement_rad_s=0.20,
    )
    path = WaypointPathController(trajectory, WAYPOINTS)

    front_plant = MecanumPlantConfig(
        actuator_time_constant_s=0.09,
        command_delay_s=0.04,
        encoder_noise_std_rad_s=0.002,
        wheel_slip_ratios=(0.015, 0.015, 0.015, 0.015),
    )
    rear_plant = MecanumPlantConfig(
        actuator_time_constant_s=0.09,
        command_delay_s=0.04,
        encoder_noise_std_rad_s=0.002,
        wheel_slip_ratios=(0.030, 0.030, 0.030, 0.030),
    )
    plant = DualMecanumPlant(geometry, geometry, front_plant, rear_plant, seed=SEED)

    rows: list[dict[str, object]] = []
    peak_encoder_noise = 0.0
    peak_pair_displacement = 0.0
    completed_at_s: float | None = None
    final_step = None
    final_feedback = None

    for sample in range(MAX_STEPS):
        time_s = round(sample * DT_S, 9)
        path_step = path.command(DT_S)
        feedback = plant.step(path_step.trajectory.drive, DT_S)
        odometry = path.observe(
            feedback.front_encoder_wheels,
            feedback.rear_encoder_wheels,
            DT_S,
        )
        final_step = path_step
        final_feedback = feedback
        if odometry is not None:
            peak_pair_displacement = max(peak_pair_displacement, odometry.displacement_disagreement_m)

        for platform, encoder, actual, truth, estimate in (
            ("front", feedback.front_encoder_wheels, feedback.front_actual_wheels,
             feedback.front_true_pose, mobility.front.odometry.pose),
            ("rear", feedback.rear_encoder_wheels, feedback.rear_actual_wheels,
             feedback.rear_true_pose, mobility.rear.odometry.pose),
        ):
            encoder_map = encoder.as_dict()
            actual_map = actual.as_dict()
            peak_encoder_noise = max(
                peak_encoder_noise,
                *(abs(encoder_map[name] - actual_map[name]) for name in encoder_map),
            )
            rows.append({
                "time_s": time_s,
                "platform": platform,
                "path_state": path.state.value,
                "waypoint_index": path_step.waypoint_index if path_step.waypoint_index is not None else -1,
                "waypoint_name": path_step.waypoint_name or "",
                "waypoint_reached": path_step.waypoint_reached,
                "route_complete": path.state == PathState.COMPLETE,
                "faulted": trajectory.faulted,
                "fault_reason": trajectory.fault_reason,
                "tracking_position_error_m": path_step.trajectory.tracking.position_error_m,
                "tracking_heading_error_rad": path_step.trajectory.tracking.heading_error_rad,
                "command_vx_m_s": getattr(path_step.trajectory.drive, platform).achieved_command_twist.vx_m_s,
                "command_vy_m_s": getattr(path_step.trajectory.drive, platform).achieved_command_twist.vy_m_s,
                "command_yaw_rate_rad_s": getattr(path_step.trajectory.drive, platform).achieved_command_twist.yaw_rate_rad_s,
                **{f"encoder_{name}_rad_s": value for name, value in encoder_map.items()},
                **{f"actual_{name}_rad_s": value for name, value in actual_map.items()},
                "odometry_x_m": estimate.x_m,
                "odometry_y_m": estimate.y_m,
                "odometry_yaw_rad": estimate.yaw_rad,
                "truth_x_m": truth.x_m,
                "truth_y_m": truth.y_m,
                "truth_yaw_rad": truth.yaw_rad,
                "truth_position_error_m": math.hypot(estimate.x_m - truth.x_m, estimate.y_m - truth.y_m),
                "truth_heading_error_rad": abs((estimate.yaw_rad - truth.yaw_rad + math.pi) % (2 * math.pi) - math.pi),
            })

        if path_step.route_complete:
            completed_at_s = time_s
            break
        if path.state == PathState.FAULT:
            break

    if path.state == PathState.COMPLETE:
        for hold_sample in range(POST_COMPLETE_HOLD_STEPS):
            time_s = round((sample + hold_sample + 1) * DT_S, 9)
            hold_step = path.command(DT_S)
            feedback = plant.step(hold_step.trajectory.drive, DT_S)
            path.observe(feedback.front_encoder_wheels, feedback.rear_encoder_wheels, DT_S)
            final_step = hold_step
            final_feedback = feedback
            for platform, encoder, actual, truth, estimate in (
                ("front", feedback.front_encoder_wheels, feedback.front_actual_wheels,
                 feedback.front_true_pose, mobility.front.odometry.pose),
                ("rear", feedback.rear_encoder_wheels, feedback.rear_actual_wheels,
                 feedback.rear_true_pose, mobility.rear.odometry.pose),
            ):
                encoder_map = encoder.as_dict()
                actual_map = actual.as_dict()
                peak_encoder_noise = max(peak_encoder_noise,
                    *(abs(encoder_map[name] - actual_map[name]) for name in encoder_map))
                rows.append({
                    "time_s": time_s, "platform": platform, "path_state": path.state.value,
                    "waypoint_index": -1, "waypoint_name": "", "waypoint_reached": False,
                    "route_complete": path.state == PathState.COMPLETE,
                    "faulted": trajectory.faulted, "fault_reason": trajectory.fault_reason,
                    "tracking_position_error_m": 0.0, "tracking_heading_error_rad": 0.0,
                    "command_vx_m_s": getattr(hold_step.trajectory.drive, platform).achieved_command_twist.vx_m_s,
                    "command_vy_m_s": getattr(hold_step.trajectory.drive, platform).achieved_command_twist.vy_m_s,
                    "command_yaw_rate_rad_s": getattr(hold_step.trajectory.drive, platform).achieved_command_twist.yaw_rate_rad_s,
                    **{f"encoder_{name}_rad_s": value for name, value in encoder_map.items()},
                    **{f"actual_{name}_rad_s": value for name, value in actual_map.items()},
                    "odometry_x_m": estimate.x_m, "odometry_y_m": estimate.y_m,
                    "odometry_yaw_rad": estimate.yaw_rad,
                    "truth_x_m": truth.x_m, "truth_y_m": truth.y_m, "truth_yaw_rad": truth.yaw_rad,
                    "truth_position_error_m": math.hypot(estimate.x_m - truth.x_m, estimate.y_m - truth.y_m),
                    "truth_heading_error_rad": abs((estimate.yaw_rad - truth.yaw_rad + math.pi) % (2 * math.pi) - math.pi),
                })

    if final_feedback is None or final_step is None:
        raise RuntimeError("simulation produced no samples")

    target = WAYPOINTS[-1].pose
    front_error = _pose_error(final_feedback.front_true_pose, target)
    rear_error = _pose_error(final_feedback.rear_true_pose, target)
    final_encoder_speed = max(
        abs(value)
        for measured in (final_feedback.front_encoder_wheels, final_feedback.rear_encoder_wheels)
        for value in measured.as_dict().values()
    )
    summary: dict[str, object] = {
        "scenario": "compact_v2_noisy_multiwaypoint_route_v1",
        "status": "COMPLETE" if path.state == PathState.COMPLETE and not trajectory.faulted else path.state.value,
        "sample_period_s": DT_S,
        "simulation_steps": len(rows) // 2,
        "route_completion_time_s": completed_at_s,
        "post_completion_hold_steps": POST_COMPLETE_HOLD_STEPS if completed_at_s is not None else 0,
        "waypoints": [{"name": item.name, "pose": asdict(item.pose)} for item in WAYPOINTS],
        "completed_waypoints": list(path.completed),
        "plant_model": {
            "front": asdict(front_plant), "rear": asdict(rear_plant),
            "seed": SEED,
            "description": "First-order wheel actuator lag, sample-quantized command delay, independent Gaussian shaft-encoder noise and per-wheel traction slip.",
        },
        "controller_scenario": {
            "linear_acceleration_limit_m_s2": 0.45,
            "yaw_acceleration_limit_rad_s2": 0.65,
            "maximum_wheel_speed_rad_s": 4.5,
            "pose_limits": asdict(pose_controller.limits),
            "pair_disagreement_limits": {
                "position_m": 0.12, "heading_rad": 0.18,
                "twist_m_s": 0.15, "yaw_rate_rad_s": 0.20,
            },
        },
        "measured_results": {
            "faulted": trajectory.faulted,
            "fault_reason": trajectory.fault_reason,
            "peak_pair_odometry_disagreement_m": peak_pair_displacement,
            "peak_encoder_noise_rad_s": peak_encoder_noise,
            "final_maximum_encoder_rate_rad_s": final_encoder_speed,
            "front_truth_error_to_final_target": front_error,
            "rear_truth_error_to_final_target": rear_error,
            "front_estimated_vs_truth_position_error_m": math.hypot(
                mobility.front.odometry.pose.x_m - final_feedback.front_true_pose.x_m,
                mobility.front.odometry.pose.y_m - final_feedback.front_true_pose.y_m),
            "rear_estimated_vs_truth_position_error_m": math.hypot(
                mobility.rear.odometry.pose.x_m - final_feedback.rear_true_pose.x_m,
                mobility.rear.odometry.pose.y_m - final_feedback.rear_true_pose.y_m),
        },
        "important_interpretation": [
            "Encoder noise, command latency and a first-order motor-speed response are represented in this software plant.",
            "Uniform wheel slip reduces ground travel but does not reduce shaft-encoder readings; wheel-only odometry therefore overestimates true travel.",
            "The controller does not independently detect common-mode slip. That requires external localization, inertial sensing or another independent ground-motion measurement.",
            "The pair drift monitor detects differential wheel-odometry disagreement, not equal slip on both platforms.",
            "The simplified plant is not a validated tire model, rigid-body vehicle dynamics model, collision model or proof of physical stopping distance.",
            "All motor, wheel, traction, encoder and platform parameters are illustrative and must be identified on hardware before any physical deployment.",
        ],
        "outputs": {"csv": str(OUTPUT_CSV.relative_to(ROOT)), "json": str(OUTPUT_JSON.relative_to(ROOT))},
    }
    return rows, summary


def main() -> None:
    rows, summary = build_simulation()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    OUTPUT_JSON.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": summary["status"],
        "simulation_steps": summary["simulation_steps"],
        "route_completion_time_s": summary["route_completion_time_s"],
        "completed_waypoints": summary["completed_waypoints"],
        "measured_results": summary["measured_results"],
        "csv": str(OUTPUT_CSV), "json": str(OUTPUT_JSON),
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
