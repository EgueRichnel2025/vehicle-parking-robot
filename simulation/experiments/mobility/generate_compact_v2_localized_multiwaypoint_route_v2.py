#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run a noisy dual-platform route with wheel/IMU/external-pose fusion."""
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
    LocalizationConfig,
    MecanumPoseController,
    PathState,
    PlanarLocalizationFilter,
    PoseTrackingLimits,
    PoseWaypoint,
    WaypointPathController,
)
from src.simulation import (
    DualMecanumPlant,
    ExternalPoseSensorConfig,
    ImuSensorConfig,
    MecanumPlantConfig,
)

OUTPUT_CSV = ROOT / "simulation/results/compact_v2_localized_multiwaypoint_route_v2.csv"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_localized_multiwaypoint_route_v2.json"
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
        "heading_error_rad": abs((actual.yaw_rad - target.yaw_rad + math.pi) % (2.0 * math.pi) - math.pi),
    }


def _midpoint_pose(front: Pose2D, rear: Pose2D) -> Pose2D:
    yaw = front.yaw_rad + 0.5 * (
        (rear.yaw_rad - front.yaw_rad + math.pi) % (2.0 * math.pi) - math.pi
    )
    return Pose2D(0.5 * (front.x_m + rear.x_m),
                  0.5 * (front.y_m + rear.y_m), yaw)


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
    localization_config = LocalizationConfig()
    localization = PlanarLocalizationFilter(config=localization_config)
    trajectory = DualPlatformTrajectoryController(
        mobility, pose_controller,
        maximum_position_disagreement_m=0.12,
        maximum_heading_disagreement_rad=0.18,
        maximum_twist_disagreement_m_s=0.15,
        maximum_yaw_rate_disagreement_rad_s=0.20,
        localization_filter=localization,
    )
    path = WaypointPathController(trajectory, WAYPOINTS)

    front_plant_config = MecanumPlantConfig(
        actuator_time_constant_s=0.09,
        command_delay_s=0.04,
        encoder_noise_std_rad_s=0.002,
        wheel_slip_ratios=(0.015, 0.015, 0.015, 0.015),
    )
    rear_plant_config = MecanumPlantConfig(
        actuator_time_constant_s=0.09,
        command_delay_s=0.04,
        encoder_noise_std_rad_s=0.002,
        wheel_slip_ratios=(0.030, 0.030, 0.030, 0.030),
    )
    imu_config = ImuSensorConfig(
        gyro_bias_rad_s=0.018,
        gyro_noise_std_rad_s=0.004,
        dropout_probability=0.015,
    )
    external_config = ExternalPoseSensorConfig(
        position_noise_std_m=0.012,
        heading_noise_std_rad=0.006,
        dropout_probability=0.08,
    )
    plant = DualMecanumPlant(
        geometry, geometry, front_plant_config, rear_plant_config,
        seed=SEED, imu_config=imu_config,
        external_pose_config=external_config,
    )

    rows: list[dict[str, object]] = []
    peak_encoder_noise = 0.0
    peak_pair_disagreement = 0.0
    accepted_external = 0
    rejected_external = 0
    external_available = 0
    imu_available = 0
    completion_time_s: float | None = None
    final_feedback = None

    def append_sample(sample_index: int, step, feedback) -> None:
        nonlocal peak_encoder_noise, peak_pair_disagreement
        nonlocal accepted_external, rejected_external, external_available, imu_available
        odometry = path.observe(
            feedback.front_encoder_wheels,
            feedback.rear_encoder_wheels,
            DT_S,
            imu_yaw_rate_rad_s=feedback.imu_yaw_rate_rad_s,
            external_pose=feedback.external_pose,
        )
        fused_reading = trajectory.localization_reading
        fused_pose = fused_reading.pose if fused_reading else Pose2D()
        truth_midpoint = _midpoint_pose(feedback.front_true_pose, feedback.rear_true_pose)
        if odometry is not None:
            peak_pair_disagreement = max(
                peak_pair_disagreement, odometry.displacement_disagreement_m
            )
        if feedback.imu_yaw_rate_rad_s is not None:
            imu_available += 1
        if feedback.external_pose is not None:
            external_available += 1
        if fused_reading is not None:
            accepted_external += int(fused_reading.external_pose_used)
            rejected_external += int(fused_reading.external_pose_rejected)

        for platform, encoder, actual, truth, wheel_pose in (
            ("front", feedback.front_encoder_wheels, feedback.front_actual_wheels,
             feedback.front_true_pose, mobility.front.odometry.pose),
            ("rear", feedback.rear_encoder_wheels, feedback.rear_actual_wheels,
             feedback.rear_true_pose, mobility.rear.odometry.pose),
        ):
            encoder_values = encoder.as_dict()
            actual_values = actual.as_dict()
            peak_encoder_noise = max(
                peak_encoder_noise,
                *(abs(encoder_values[name] - actual_values[name]) for name in encoder_values),
            )
            rows.append({
                "time_s": round(sample_index * DT_S, 9),
                "platform": platform,
                "path_state": path.state.value,
                "waypoint_index": step.waypoint_index if step.waypoint_index is not None else -1,
                "waypoint_name": step.waypoint_name or "",
                "waypoint_reached": step.waypoint_reached,
                "route_complete": path.state == PathState.COMPLETE,
                "faulted": trajectory.faulted,
                "fault_reason": trajectory.fault_reason,
                "command_vx_m_s": getattr(step.trajectory.drive, platform).achieved_command_twist.vx_m_s,
                "command_vy_m_s": getattr(step.trajectory.drive, platform).achieved_command_twist.vy_m_s,
                "command_yaw_rate_rad_s": getattr(step.trajectory.drive, platform).achieved_command_twist.yaw_rate_rad_s,
                **{f"encoder_{name}_rad_s": value for name, value in encoder_values.items()},
                **{f"actual_{name}_rad_s": value for name, value in actual_values.items()},
                "wheel_odometry_x_m": wheel_pose.x_m,
                "wheel_odometry_y_m": wheel_pose.y_m,
                "wheel_odometry_yaw_rad": wheel_pose.yaw_rad,
                "fused_x_m": fused_pose.x_m,
                "fused_y_m": fused_pose.y_m,
                "fused_yaw_rad": fused_pose.yaw_rad,
                "truth_x_m": truth.x_m,
                "truth_y_m": truth.y_m,
                "truth_yaw_rad": truth.yaw_rad,
                "fused_position_error_to_midpoint_m": math.hypot(
                    fused_pose.x_m - truth_midpoint.x_m,
                    fused_pose.y_m - truth_midpoint.y_m,
                ),
                "wheel_position_error_to_midpoint_m": math.hypot(
                    0.5 * (mobility.front.odometry.pose.x_m + mobility.rear.odometry.pose.x_m) - truth_midpoint.x_m,
                    0.5 * (mobility.front.odometry.pose.y_m + mobility.rear.odometry.pose.y_m) - truth_midpoint.y_m,
                ),
                "imu_yaw_rate_rad_s": feedback.imu_yaw_rate_rad_s if feedback.imu_yaw_rate_rad_s is not None else "",
                "external_pose_available": feedback.external_pose is not None,
                "external_pose_accepted": fused_reading.external_pose_used if fused_reading else False,
                "external_pose_rejected": fused_reading.external_pose_rejected if fused_reading else False,
                "external_innovation_squared": fused_reading.external_innovation_squared if fused_reading and fused_reading.external_innovation_squared is not None else "",
                "estimated_gyro_bias_rad_s": fused_reading.estimated_gyro_bias_rad_s if fused_reading else 0.0,
                "fused_position_std_m": fused_reading.position_std_m if fused_reading else 0.0,
                "fused_heading_std_rad": fused_reading.heading_std_rad if fused_reading else 0.0,
            })

    for sample in range(MAX_STEPS):
        step = path.command(DT_S)
        feedback = plant.step(step.trajectory.drive, DT_S)
        final_feedback = feedback
        append_sample(sample, step, feedback)
        if step.route_complete:
            completion_time_s = round(sample * DT_S, 9)
            break
        if path.state == PathState.FAULT:
            break

    if path.state == PathState.COMPLETE:
        for hold in range(POST_COMPLETE_HOLD_STEPS):
            sample += 1
            step = path.command(DT_S)
            feedback = plant.step(step.trajectory.drive, DT_S)
            final_feedback = feedback
            append_sample(sample, step, feedback)

    if final_feedback is None:
        raise RuntimeError("simulation produced no samples")

    truth_midpoint = _midpoint_pose(final_feedback.front_true_pose, final_feedback.rear_true_pose)
    final_wheel_midpoint = _midpoint_pose(
        mobility.front.odometry.pose, mobility.rear.odometry.pose
    )
    fused_pose = trajectory.localization_reading.pose if trajectory.localization_reading else Pose2D()
    summary: dict[str, object] = {
        "scenario": "compact_v2_localized_multiwaypoint_route_v2",
        "status": "COMPLETE" if path.state == PathState.COMPLETE and not trajectory.faulted else path.state.value,
        "sample_period_s": DT_S,
        "simulation_steps_including_hold": (len(rows) // 2),
        "route_completion_time_s": completion_time_s,
        "post_completion_hold_steps": POST_COMPLETE_HOLD_STEPS if completion_time_s is not None else 0,
        "completed_waypoints": list(path.completed),
        "waypoints": [{"name": item.name, "pose": asdict(item.pose)} for item in WAYPOINTS],
        "plant_model": {
            "front_wheels": asdict(front_plant_config),
            "rear_wheels": asdict(rear_plant_config),
            "imu": asdict(imu_config),
            "external_pose_sensor": asdict(external_config),
            "seed": SEED,
        },
        "localization_filter": asdict(localization_config),
        "sensor_counts": {
            "imu_available_samples": imu_available,
            "external_pose_available_samples": external_available,
            "external_pose_accepted_samples": accepted_external,
            "external_pose_rejected_samples": rejected_external,
        },
        "measured_results": {
            "faulted": trajectory.faulted,
            "fault_reason": trajectory.fault_reason,
            "estimated_gyro_bias_rad_s": trajectory.localization_reading.estimated_gyro_bias_rad_s if trajectory.localization_reading else None,
            "true_imu_bias_rad_s": imu_config.gyro_bias_rad_s,
            "fused_final_error_to_truth_midpoint": _pose_error(fused_pose, truth_midpoint),
            "wheel_odometry_final_error_to_truth_midpoint": _pose_error(final_wheel_midpoint, truth_midpoint),
            "peak_wheel_encoder_noise_rad_s": peak_encoder_noise,
            "peak_pair_wheel_odometry_disagreement_m": peak_pair_disagreement,
            "final_fused_position_std_m": trajectory.localization_reading.position_std_m if trajectory.localization_reading else None,
            "final_fused_heading_std_rad": trajectory.localization_reading.heading_std_rad if trajectory.localization_reading else None,
            "front_truth_error_to_final_waypoint": _pose_error(final_feedback.front_true_pose, WAYPOINTS[-1].pose),
            "rear_truth_error_to_final_waypoint": _pose_error(final_feedback.rear_true_pose, WAYPOINTS[-1].pose),
        },
        "interpretation": [
            "Wheel kinematics provide body-frame translation and fallback yaw rate.",
            "The IMU z-gyro provides yaw rate after online bias estimation; gyro dropout falls back to wheel yaw rate.",
            "The external planar pose measurement corrects position, heading and gyro-bias drift; outliers are rejected by normalized innovation gating.",
            "The external reference is generated from the simulated ground-truth midpoint and is therefore an idealized independent localization source, not a real camera/GNSS system.",
            "Common-mode slip is not observable from wheel encoders alone; an independent absolute reference is required to constrain it.",
            "This EKF and plant are reference implementations, not calibrated, time-synchronized or safety-certified vehicle localization systems.",
        ],
        "outputs": {
            "csv": str(OUTPUT_CSV.relative_to(ROOT)),
            "json": str(OUTPUT_JSON.relative_to(ROOT)),
        },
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
        "route_completion_time_s": summary["route_completion_time_s"],
        "completed_waypoints": summary["completed_waypoints"],
        "sensor_counts": summary["sensor_counts"],
        "measured_results": summary["measured_results"],
        "csv": str(OUTPUT_CSV),
        "json": str(OUTPUT_JSON),
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
