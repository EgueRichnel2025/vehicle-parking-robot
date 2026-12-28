#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Multi-seed software audit of planar wheel/IMU/absolute-pose localization."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import random
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.control import DualPlatformMobilityController
from src.mobility import (
    BodyTwist,
    MecanumGeometry,
    MecanumKinematics,
    MecanumOdometry,
    Pose2D,
    TwistAccelerationLimits,
    WheelSpeeds,
)
from src.navigation import LocalizationConfig, PlanarLocalizationFilter
from src.simulation import (
    DualMecanumPlant,
    ExternalPoseSensorConfig,
    ImuSensorConfig,
    MecanumPlantConfig,
)

SAMPLE_PERIOD_S = 0.02
DURATION_S = 10.0
SEEDS = tuple(range(20261228, 20261240))
OUTLIER_PROBABILITY = 0.015


def _midpoint(front: Pose2D, rear: Pose2D) -> Pose2D:
    yaw_delta = (rear.yaw_rad - front.yaw_rad + math.pi) % (2.0 * math.pi) - math.pi
    return Pose2D(
        0.5 * (front.x_m + rear.x_m),
        0.5 * (front.y_m + rear.y_m),
        front.yaw_rad + 0.5 * yaw_delta,
    )


def _pose_error(estimate: Pose2D, truth: Pose2D) -> tuple[float, float]:
    position = math.hypot(estimate.x_m - truth.x_m, estimate.y_m - truth.y_m)
    heading = abs((estimate.yaw_rad - truth.yaw_rad + math.pi) % (2.0 * math.pi) - math.pi)
    return position, heading


def _mean_wheels(front: WheelSpeeds, rear: WheelSpeeds) -> WheelSpeeds:
    return WheelSpeeds.from_mapping({
        name: 0.5 * (front.as_dict()[name] + rear.as_dict()[name])
        for name in front.as_dict()
    })


def _target(time_s: float) -> BodyTwist:
    if time_s < 2.0:
        return BodyTwist(vx_m_s=0.16)
    if time_s < 4.0:
        return BodyTwist(vy_m_s=0.10)
    if time_s < 5.5:
        return BodyTwist(yaw_rate_rad_s=0.18)
    if time_s < 8.0:
        return BodyTwist(vx_m_s=0.10, vy_m_s=-0.05, yaw_rate_rad_s=0.12)
    return BodyTwist()


def run_seed(seed: int) -> dict[str, Any]:
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    kinematics = MecanumKinematics(geometry)
    mobility = DualPlatformMobilityController(
        geometry, geometry, TwistAccelerationLimits(0.7, 1.0), 4.5
    )
    front_cfg = MecanumPlantConfig(
        actuator_time_constant_s=0.045,
        command_delay_s=0.02,
        encoder_noise_std_rad_s=0.004,
        wheel_slip_ratios=(0.02, 0.02, 0.02, 0.02),
    )
    rear_cfg = MecanumPlantConfig(
        actuator_time_constant_s=0.055,
        command_delay_s=0.04,
        encoder_noise_std_rad_s=0.006,
        wheel_slip_ratios=(0.035, 0.035, 0.035, 0.035),
    )
    imu_cfg = ImuSensorConfig(
        gyro_bias_rad_s=0.018,
        gyro_noise_std_rad_s=0.006,
        dropout_probability=0.05,
    )
    external_cfg = ExternalPoseSensorConfig(
        position_noise_std_m=0.012,
        heading_noise_std_rad=0.008,
        dropout_probability=0.12,
    )
    plant = DualMecanumPlant(
        geometry, geometry, front_cfg, rear_cfg, seed,
        imu_config=imu_cfg, external_pose_config=external_cfg,
    )
    filter_ = PlanarLocalizationFilter(config=LocalizationConfig())
    wheel_odometry = MecanumOdometry(kinematics)
    outlier_rng = random.Random(seed + 100_000)
    steps = int(round(DURATION_S / SAMPLE_PERIOD_S))

    fused_position_errors: list[float] = []
    wheel_position_errors: list[float] = []
    fused_heading_errors: list[float] = []
    wheel_heading_errors: list[float] = []
    external_available = accepted = rejected = injected_outliers = 0
    imu_available = 0
    max_nis = 0.0
    final_reading = None
    final_truth = Pose2D()

    for sample in range(steps):
        time_s = sample * SAMPLE_PERIOD_S
        command = mobility.command(_target(time_s), SAMPLE_PERIOD_S)
        feedback = plant.step(command, SAMPLE_PERIOD_S)
        wheels = _mean_wheels(feedback.front_encoder_wheels, feedback.rear_encoder_wheels)
        wheel_twist = kinematics.forward(wheels).twist
        if feedback.external_pose is not None:
            external_available += 1
            measured_pose = feedback.external_pose
            if outlier_rng.random() < OUTLIER_PROBABILITY:
                injected_outliers += 1
                measured_pose = Pose2D(
                    measured_pose.x_m + (1.0 if sample % 2 else -1.0),
                    measured_pose.y_m + 0.7,
                    measured_pose.yaw_rad + 0.45,
                )
        else:
            measured_pose = None
        if feedback.imu_yaw_rate_rad_s is not None:
            imu_available += 1
        final_reading = filter_.update(
            wheel_twist, SAMPLE_PERIOD_S,
            imu_yaw_rate_rad_s=feedback.imu_yaw_rate_rad_s,
            external_pose=measured_pose,
        )
        if final_reading.external_pose_used:
            accepted += 1
        if final_reading.external_pose_rejected:
            rejected += 1
        if final_reading.external_innovation_squared is not None:
            max_nis = max(max_nis, final_reading.external_innovation_squared)
        wheel_reading = wheel_odometry.update(wheels, SAMPLE_PERIOD_S)
        final_truth = _midpoint(feedback.front_true_pose, feedback.rear_true_pose)
        fused_error, fused_heading_error = _pose_error(final_reading.pose, final_truth)
        wheel_error, wheel_heading_error = _pose_error(wheel_reading.pose, final_truth)
        fused_position_errors.append(fused_error)
        wheel_position_errors.append(wheel_error)
        fused_heading_errors.append(fused_heading_error)
        wheel_heading_errors.append(wheel_heading_error)

    assert final_reading is not None
    return {
        "seed": seed,
        "steps": steps,
        "duration_s": DURATION_S,
        "imu_available_samples": imu_available,
        "external_pose_available_samples": external_available,
        "external_pose_accepted_samples": accepted,
        "external_pose_rejected_samples": rejected,
        "injected_external_outliers": injected_outliers,
        "max_external_innovation_squared": max_nis,
        "estimated_gyro_bias_rad_s": final_reading.estimated_gyro_bias_rad_s,
        "true_gyro_bias_rad_s": imu_cfg.gyro_bias_rad_s,
        "final_fused_position_error_m": fused_position_errors[-1],
        "final_wheel_position_error_m": wheel_position_errors[-1],
        "mean_fused_position_error_m": sum(fused_position_errors) / steps,
        "mean_wheel_position_error_m": sum(wheel_position_errors) / steps,
        "max_fused_position_error_m": max(fused_position_errors),
        "max_wheel_position_error_m": max(wheel_position_errors),
        "final_fused_heading_error_rad": fused_heading_errors[-1],
        "final_wheel_heading_error_rad": wheel_heading_errors[-1],
        "final_fused_position_std_m": final_reading.position_std_m,
        "final_fused_heading_std_rad": final_reading.heading_std_rad,
        "fused_pose_final": {
            "x_m": final_reading.pose.x_m,
            "y_m": final_reading.pose.y_m,
            "yaw_rad": final_reading.pose.yaw_rad,
        },
        "truth_pose_final": {
            "x_m": final_truth.x_m,
            "y_m": final_truth.y_m,
            "yaw_rad": final_truth.yaw_rad,
        },
    }


def build_report(seeds: tuple[int, ...] = SEEDS) -> dict[str, Any]:
    results = [run_seed(seed) for seed in seeds]
    count = len(results)
    means = {
        key: sum(float(item[key]) for item in results) / count
        for key in (
            "final_fused_position_error_m", "final_wheel_position_error_m",
            "mean_fused_position_error_m", "mean_wheel_position_error_m",
            "final_fused_heading_error_rad", "final_wheel_heading_error_rad",
            "estimated_gyro_bias_rad_s", "final_fused_position_std_m",
            "final_fused_heading_std_rad",
        )
    }
    return {
        "schema_version": 1,
        "scenario": "planar_localization_multiseed_robustness_v1",
        "status": "SOFTWARE_MONTE_CARLO_NOT_SENSOR_CALIBRATION_OR_FIELD_VALIDATION",
        "sample_period_s": SAMPLE_PERIOD_S,
        "duration_s": DURATION_S,
        "seed_count": count,
        "seeds": list(seeds),
        "motion_profile": [
            {"start_s": 0.0, "end_s": 2.0, "vx_m_s": 0.16, "vy_m_s": 0.0, "yaw_rate_rad_s": 0.0},
            {"start_s": 2.0, "end_s": 4.0, "vx_m_s": 0.0, "vy_m_s": 0.10, "yaw_rate_rad_s": 0.0},
            {"start_s": 4.0, "end_s": 5.5, "vx_m_s": 0.0, "vy_m_s": 0.0, "yaw_rate_rad_s": 0.18},
            {"start_s": 5.5, "end_s": 8.0, "vx_m_s": 0.10, "vy_m_s": -0.05, "yaw_rate_rad_s": 0.12},
            {"start_s": 8.0, "end_s": 10.0, "vx_m_s": 0.0, "vy_m_s": 0.0, "yaw_rate_rad_s": 0.0},
        ],
        "sensor_profile": {
            "front_wheels": {"encoder_noise_std_rad_s": 0.004, "slip_ratio_each_wheel": 0.02,
                              "actuator_time_constant_s": 0.045, "command_delay_s": 0.02},
            "rear_wheels": {"encoder_noise_std_rad_s": 0.006, "slip_ratio_each_wheel": 0.035,
                             "actuator_time_constant_s": 0.055, "command_delay_s": 0.04},
            "imu": {"gyro_bias_rad_s": 0.018, "gyro_noise_std_rad_s": 0.006,
                    "dropout_probability": 0.05},
            "external_pose": {"position_noise_std_m": 0.012,
                              "heading_noise_std_rad": 0.008,
                              "dropout_probability": 0.12,
                              "additional_outlier_probability_given_available": OUTLIER_PROBABILITY,
                              "outlier_translation_m": [1.0, 0.7],
                              "outlier_heading_rad": 0.45},
        },
        "mean_metrics": means,
        "fused_final_position_better_than_wheel_only_seed_count": sum(
            item["final_fused_position_error_m"] < item["final_wheel_position_error_m"]
            for item in results
        ),
        "results": results,
        "limitations": [
            "The plant is a planar deterministic integration model with simplified actuator lag, delay, wheel slip and sensor statistics.",
            "The external pose stream is generated from simulated ground truth with added noise/dropout/outliers; it is not a real camera, GNSS, UWB or LiDAR scan-matching implementation.",
            "Wheel encoder noise, gyro bias/noise and dropout settings are illustrative and are not calibrated to hardware.",
            "The sweep compares fused localization against wheel-only odometry using the same simulated wheel observations; it does not establish general estimator optimality or safety bounds.",
            "No 3D localization, map matching, loop closure, time synchronization or physical test is included.",
        ],
    }


def write_report(output_dir: Path, seeds: tuple[int, ...] = SEEDS) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    result = build_report(seeds)
    json_path = output_dir / "planar_localization_multiseed_robustness_v1.json"
    csv_path = output_dir / "planar_localization_multiseed_robustness_v1.csv"
    json_path.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
                         encoding="utf-8")
    rows = result["results"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return json_path, csv_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("simulation/results"))
    args = parser.parse_args()
    json_path, csv_path = write_report(args.output_dir)
    report = json.loads(json_path.read_text(encoding="utf-8"))
    print(json.dumps({
        "json": str(json_path),
        "csv": str(csv_path),
        "seed_count": report["seed_count"],
        "mean_metrics": report["mean_metrics"],
        "fused_better_count": report["fused_final_position_better_than_wheel_only_seed_count"],
    }, indent=2))


if __name__ == "__main__":
    main()
