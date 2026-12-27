#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise localization supervision under repeatable sensor outage windows."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.control import DualPlatformMobilityController, DualPlatformTrajectoryController
from src.mobility import MecanumGeometry, Pose2D, TwistAccelerationLimits
from src.navigation import (
    LocalizationConfig,
    LocalizationHealthConfig,
    LocalizationHealthLevel,
    LocalizationHealthMonitor,
    MecanumPoseController,
    PathState,
    PlanarLocalizationFilter,
    PoseTrackingLimits,
    PoseWaypoint,
    WaypointPathController,
)
from src.simulation import DualMecanumPlant, ExternalPoseSensorConfig, ImuSensorConfig, MecanumPlantConfig

OUTPUT_CSV = ROOT / "simulation/results/compact_v2_localization_fault_response_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_localization_fault_response_v1.json"
DT_S = 0.02
MAX_STEPS = 900
SEED = 20261227


def _build_case(name: str):
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(
        geometry, geometry, TwistAccelerationLimits(0.45, 0.65), 4.5
    )
    pose = MecanumPoseController(
        PoseTrackingLimits(0.16, 0.22, 0.018, 0.025, 0.012, 0.018), 1.5, 1.8
    )
    health_config = LocalizationHealthConfig(
        imu_degraded_after_s=0.20,
        external_degraded_after_s=0.30,
        external_fault_after_s=0.80,
        maximum_external_rejection_streak=3,
        external_rejection_fault_streak=8,
        position_std_degraded_m=0.10,
        heading_std_degraded_rad=0.15,
        position_std_fault_m=0.25,
        heading_std_fault_rad=0.35,
        gyro_bias_degraded_rad_s=0.08,
        degraded_speed_scale=0.50,
    )
    localization = PlanarLocalizationFilter(config=LocalizationConfig())
    monitor = LocalizationHealthMonitor(health_config)
    trajectory = DualPlatformTrajectoryController(
        mobility, pose,
        maximum_position_disagreement_m=0.12,
        maximum_heading_disagreement_rad=0.18,
        maximum_twist_disagreement_m_s=0.15,
        maximum_yaw_rate_disagreement_rad_s=0.20,
        localization_filter=localization,
        localization_health_monitor=monitor,
    )
    path = WaypointPathController(trajectory, [
        PoseWaypoint("approach", Pose2D(0.24, 0.0, 0.0)),
        PoseWaypoint("lateral", Pose2D(0.24, 0.13, 0.0)),
        PoseWaypoint("reorient", Pose2D(0.24, 0.13, 0.28)),
        PoseWaypoint("center", Pose2D(0.40, 0.04, 0.42)),
    ])
    front = MecanumPlantConfig(0.09, 0.04, 0.002, (0.015,) * 4)
    rear = MecanumPlantConfig(0.09, 0.04, 0.002, (0.03,) * 4)
    imu = ImuSensorConfig(0.018, 0.004, 0.0)
    external = ExternalPoseSensorConfig(0.012, 0.006, 0.0)
    plant = DualMecanumPlant(geometry, geometry, front, rear, SEED,
                             imu_config=imu, external_pose_config=external)
    return path, trajectory, plant


def run_case(name: str, imu_outage: tuple[float, float] | None,
             external_outage: tuple[float, float] | None) -> tuple[list[dict[str, object]], dict[str, object]]:
    path, trajectory, plant = _build_case(name)
    rows: list[dict[str, object]] = []
    degraded_samples = 0
    healthy_samples = 0
    fault_time_s: float | None = None
    completed_at_s: float | None = None
    previous_level = None
    transitions: list[dict[str, object]] = []

    for sample in range(MAX_STEPS):
        time_s = sample * DT_S
        imu_available = not (imu_outage and imu_outage[0] <= time_s < imu_outage[1])
        external_available = not (
            external_outage and external_outage[0] <= time_s < external_outage[1]
        )
        plant.set_sensor_availability(imu=imu_available, external_pose=external_available)
        step = path.command(DT_S)
        feedback = plant.step(step.trajectory.drive, DT_S)
        path.observe(
            feedback.front_encoder_wheels,
            feedback.rear_encoder_wheels,
            DT_S,
            imu_yaw_rate_rad_s=feedback.imu_yaw_rate_rad_s,
            external_pose=feedback.external_pose,
        )
        status = trajectory.localization_health
        level = status.level if status else LocalizationHealthLevel.HEALTHY
        if level == LocalizationHealthLevel.DEGRADED:
            degraded_samples += 1
        elif level == LocalizationHealthLevel.HEALTHY:
            healthy_samples += 1
        if level != previous_level:
            transitions.append({"time_s": round(time_s, 3), "level": level.value,
                                "reason": "; ".join(status.reasons) if status else "no monitor"})
            previous_level = level
        rows.append({
            "case": name,
            "time_s": round(time_s, 3),
            "path_state": path.state.value,
            "health_level": level.value,
            "imu_available": feedback.imu_yaw_rate_rad_s is not None,
            "external_pose_available": feedback.external_pose is not None,
            "speed_scale": status.speed_scale if status else 1.0,
            "position_std_m": status.position_std_m if status else "",
            "heading_std_rad": status.heading_std_rad if status else "",
            "imu_age_s": status.imu_age_s if status else "",
            "external_pose_age_s": status.external_pose_age_s if status else "",
            "external_rejection_streak": status.external_rejection_streak if status else 0,
            "faulted": trajectory.faulted,
            "fault_reason": trajectory.fault_reason,
            "completed_waypoints": "|".join(path.completed),
        })
        if step.route_complete and completed_at_s is None:
            completed_at_s = time_s
            break
        if path.state == PathState.FAULT:
            fault_time_s = time_s
            break

    final_status = trajectory.localization_health
    result = {
        "case": name,
        "path_state": path.state.value,
        "completed_waypoints": list(path.completed),
        "faulted": trajectory.faulted,
        "fault_reason": trajectory.fault_reason,
        "fault_time_s": fault_time_s,
        "route_completion_time_s": completed_at_s,
        "healthy_samples": healthy_samples,
        "degraded_samples": degraded_samples,
        "health_transitions": transitions,
        "final_health_level": final_status.level.value if final_status else None,
        "final_health_reasons": list(final_status.reasons) if final_status else [],
        "expected_behavior": {
            "imu_only_outage": "DEGRADED speed-limited mode, then recovery after IMU returns",
            "external_pose_outage": "DEGRADED grace period followed by latched coordinated stop",
        }[name],
    }
    return rows, result


def build() -> tuple[list[dict[str, object]], dict[str, object]]:
    cases = (
        ("imu_only_outage", (1.0, 2.0), None),
        ("external_pose_outage", None, (1.0, 4.0)),
    )
    all_rows: list[dict[str, object]] = []
    results = []
    for name, imu_outage, external_outage in cases:
        rows, result = run_case(name, imu_outage, external_outage)
        all_rows.extend(rows)
        results.append(result)
    summary = {
        "scenario": "compact_v2_localization_fault_response_v1",
        "sample_period_s": DT_S,
        "sensor_outage_cases": [
            {"case": name, "imu_outage_s": imu, "external_pose_outage_s": external}
            for name, imu, external in cases
        ],
        "results": results,
        "limitations": [
            "The outage schedule is deterministic software fault injection; it does not emulate electrical, thermal, protocol or timing faults in actual sensor hardware.",
            "Sensor freshness is measured in simulation update intervals, not wall-clock timestamps or transport latency.",
            "A healthy/degraded/fault decision depends on illustrative covariance and timeout thresholds that require sensor characterization and safety analysis before hardware use.",
            "The coordinated response requests bounded deceleration through the software limiter; an independent hardwired emergency stop and measured stopping-distance validation remain mandatory for any physical system.",
        ],
    }
    return all_rows, summary


def main() -> None:
    rows, summary = build()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    OUTPUT_JSON.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
