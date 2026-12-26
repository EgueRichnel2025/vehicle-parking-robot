#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate a rate-limited two-platform Mecanum command/ideal-odometry trace.

This is a software command/odometry integration scenario with ideal encoder
feedback. It is not a closed-loop trajectory controller or an actuator,
traction, physics, collision or vehicle-lifting simulation.
"""
from __future__ import annotations

import csv
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.control.dual_platform_mobility import DualPlatformMobilityController
from src.mobility import BodyTwist, MecanumGeometry, TwistAccelerationLimits
from src.mobility.layout import ROLLER_HAND_BY_WHEEL, WHEEL_ORDER

OUTPUT_CSV = ROOT / "simulation/results/compact_v2_dual_platform_rate_limited_odometry_profile_v2.csv"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_dual_platform_rate_limited_odometry_profile_v2.json"
SAMPLE_PERIOD_S = 0.1
PLATFORMS = ("front", "rear")
WHEEL_RADIUS_M = 0.0442
HALF_LENGTH_M = 0.180
HALF_WIDTH_M = 0.170
MAX_LINEAR_ACCEL_M_S2 = 0.12
MAX_YAW_ACCEL_RAD_S2 = 0.18
MAX_WHEEL_SPEED_RAD_S = 5.0


@dataclass(frozen=True, slots=True)
class Segment:
    name: str
    start_s: float
    end_s: float
    twist: BodyTwist


SEGMENTS = (
    Segment("approach_forward", 0.0, 2.0, BodyTwist(vx_m_s=0.12)),
    Segment("settle_after_approach", 2.0, 2.5, BodyTwist()),
    Segment("lateral_alignment", 2.5, 4.0, BodyTwist(vy_m_s=0.06)),
    Segment("settle_after_alignment", 4.0, 4.5, BodyTwist()),
    Segment("heading_adjustment", 4.5, 6.5, BodyTwist(yaw_rate_rad_s=0.12)),
    Segment("settle_after_heading", 6.5, 7.0, BodyTwist()),
    Segment("combined_reposition", 7.0, 9.0, BodyTwist(0.08, 0.04, 0.06)),
    Segment("controlled_final_stop", 9.0, 10.0, BodyTwist()),
)


def segment_at(time_s: float) -> Segment:
    for item in SEGMENTS:
        if item.start_s <= time_s < item.end_s:
            return item
    if math.isclose(time_s, SEGMENTS[-1].end_s, abs_tol=1e-12):
        return SEGMENTS[-1]
    raise ValueError(f"No command segment covers t={time_s:.3f}s")


def _platform_row(time_s: float, platform: str, segment: Segment, command, feedback, pair) -> dict[str, float | str]:
    wheel_speeds = command.wheel_speeds.as_dict()
    return {
        "time_s": round(time_s, 9),
        "platform": platform,
        "segment": segment.name,
        "requested_vx_m_s": segment.twist.vx_m_s,
        "requested_vy_m_s": segment.twist.vy_m_s,
        "requested_yaw_rate_rad_s": segment.twist.yaw_rate_rad_s,
        "limited_vx_m_s": command.acceleration_limited_twist.vx_m_s,
        "limited_vy_m_s": command.acceleration_limited_twist.vy_m_s,
        "limited_yaw_rate_rad_s": command.acceleration_limited_twist.yaw_rate_rad_s,
        "achieved_vx_m_s": command.achieved_command_twist.vx_m_s,
        "achieved_vy_m_s": command.achieved_command_twist.vy_m_s,
        "achieved_yaw_rate_rad_s": command.achieved_command_twist.yaw_rate_rad_s,
        "wheel_speed_scale": command.wheel_speed_scale,
        **{f"{name}_rad_s": value for name, value in wheel_speeds.items()},
        "odometry_vx_m_s": feedback.estimate.twist.vx_m_s,
        "odometry_vy_m_s": feedback.estimate.twist.vy_m_s,
        "odometry_yaw_rate_rad_s": feedback.estimate.twist.yaw_rate_rad_s,
        "odometry_residual_rms_m_s": feedback.estimate.rms_residual_m_s,
        "odometry_x_m": feedback.pose.x_m,
        "odometry_y_m": feedback.pose.y_m,
        "odometry_yaw_rad": feedback.pose.yaw_rad,
        "pair_displacement_disagreement_m": pair.displacement_disagreement_m,
        "pair_heading_disagreement_rad": pair.heading_disagreement_rad,
        "pair_twist_disagreement_m_s": pair.twist_disagreement_m_s,
        "pair_yaw_rate_disagreement_rad_s": pair.yaw_rate_disagreement_rad_s,
    }


def build_rows() -> list[dict[str, float | str]]:
    geometry = MecanumGeometry(WHEEL_RADIUS_M, HALF_LENGTH_M, HALF_WIDTH_M)
    controller = DualPlatformMobilityController(
        geometry,
        geometry,
        TwistAccelerationLimits(MAX_LINEAR_ACCEL_M_S2, MAX_YAW_ACCEL_RAD_S2),
        MAX_WHEEL_SPEED_RAD_S,
    )
    rows: list[dict[str, float | str]] = []
    sample_count = round(SEGMENTS[-1].end_s / SAMPLE_PERIOD_S)
    for sample in range(sample_count + 1):
        time_s = round(sample * SAMPLE_PERIOD_S, 9)
        segment = segment_at(time_s)
        # At t=0 the platforms start at rest; subsequent values are interval-end commands.
        target = BodyTwist() if sample == 0 else segment.twist
        pair_command = controller.command(target, SAMPLE_PERIOD_S)
        # Ideal encoders mirror the issued wheel commands; this intentionally
        # excludes actuator lag, noise, wheel slip and ground-contact effects.
        pair_feedback = controller.observe(
            pair_command.front.wheel_speeds,
            pair_command.rear.wheel_speeds,
            SAMPLE_PERIOD_S,
        )
        rows.append(_platform_row(time_s, "front", segment, pair_command.front, pair_feedback.front, pair_feedback))
        rows.append(_platform_row(time_s, "rear", segment, pair_command.rear, pair_feedback.rear, pair_feedback))
    return rows


def main() -> None:
    rows = build_rows()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0])
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    front_rows = [row for row in rows if row["platform"] == "front"]
    linear_accelerations = []
    yaw_accelerations = []
    for previous, current in zip(front_rows, front_rows[1:]):
        dt = float(current["time_s"]) - float(previous["time_s"])
        dvx = float(current["achieved_vx_m_s"]) - float(previous["achieved_vx_m_s"])
        dvy = float(current["achieved_vy_m_s"]) - float(previous["achieved_vy_m_s"])
        dyaw = float(current["achieved_yaw_rate_rad_s"]) - float(previous["achieved_yaw_rate_rad_s"])
        linear_accelerations.append(math.hypot(dvx, dvy) / dt)
        yaw_accelerations.append(abs(dyaw) / dt)

    wheel_columns = [f"{name}_rad_s" for name in WHEEL_ORDER]
    summary = {
        "case": "compact_v2_dual_platform_rate_limited_odometry_profile_v2",
        "status": "RATE_LIMITED_COMMANDS_AND_IDEAL_WHEEL_ODOMETRY_PROFILE_GENERATED_NOT_DYNAMICS_SIMULATION",
        "sample_period_s": SAMPLE_PERIOD_S,
        "platforms": list(PLATFORMS),
        "samples_per_platform": len(front_rows),
        "total_rows": len(rows),
        "geometry_scenario": {
            "wheel_radius_m": WHEEL_RADIUS_M,
            "half_length_m": HALF_LENGTH_M,
            "half_width_m": HALF_WIDTH_M,
            "roller_angle_deg": 45.0,
            "wheel_order": list(WHEEL_ORDER),
            "roller_hand_pattern": ROLLER_HAND_BY_WHEEL,
            "yaw_lever_m": geometry_yaw_lever_m(),
        },
        "command_limits_scenario": {
            "maximum_linear_acceleration_m_s2": MAX_LINEAR_ACCEL_M_S2,
            "maximum_yaw_acceleration_rad_s2": MAX_YAW_ACCEL_RAD_S2,
            "maximum_wheel_speed_rad_s": MAX_WHEEL_SPEED_RAD_S,
        },
        "measured_profile_maxima": {
            "linear_acceleration_m_s2": max(linear_accelerations, default=0.0),
            "yaw_acceleration_rad_s2": max(yaw_accelerations, default=0.0),
            "absolute_wheel_speed_rad_s": max(abs(float(row[column])) for row in rows for column in wheel_columns),
            "pair_displacement_disagreement_m": max(float(row["pair_displacement_disagreement_m"]) for row in rows),
            "pair_heading_disagreement_rad": max(float(row["pair_heading_disagreement_rad"]) for row in rows),
            "pair_twist_disagreement_m_s": max(float(row["pair_twist_disagreement_m_s"]) for row in rows),
        },
        "segments": [
            {"name": item.name, "start_s": item.start_s, "end_s": item.end_s, "twist": asdict(item.twist)}
            for item in SEGMENTS
        ],
        "feedback_model": "Ideal wheel encoders exactly follow the issued wheel-speed commands; feedback is synthetic and noiseless.",
        "control_scope": "Rate-limited command generation plus wheel-odometry observation; no pose-error feedback or wheel-speed servo is implemented.",
        "outputs": {
            "csv": str(OUTPUT_CSV.relative_to(ROOT)),
            "json": str(OUTPUT_JSON.relative_to(ROOT)),
        },
        "limitations": [
            "Acceleration limits are illustrative software-scenario parameters, not motor, gearbox, tire or structure ratings.",
            "The limiter bounds commanded body-frame velocity change; it does not prove inertial acceleration, jerk, torque or braking limits.",
            "Wheel feedback is ideal and generated from the commands; no encoder quantization, sensor noise, missed counts or wheel slip is modeled.",
            "Odometry uses wheel kinematics and exact constant-twist SE(2) integration; no IMU, external localization, bias correction or map fusion is present.",
            "The two platforms start at separate local origins; the reported pair disagreement compares displacement since reset, not absolute vehicle-relative pose.",
            "No actuator dynamics, traction, contact mechanics, collision avoidance, lift sequencing or vehicle loads are modeled.",
            "Wheel roller hand and motor polarity must still be verified against the actual physical motor wiring and wheel assembly.",
        ],
    }
    OUTPUT_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": summary["status"],
        "samples_per_platform": summary["samples_per_platform"],
        "total_rows": summary["total_rows"],
        "measured_profile_maxima": summary["measured_profile_maxima"],
        "csv": str(OUTPUT_CSV),
        "json": str(OUTPUT_JSON),
    }, indent=2))


def geometry_yaw_lever_m() -> float:
    return HALF_LENGTH_M + HALF_WIDTH_M


if __name__ == "__main__":
    main()
