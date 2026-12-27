#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate a shared kinematic setpoint profile for the two compact V2 platforms.

This writes a command trace only. It does not simulate dynamics, localization,
traction, motor response, collisions, lift coordination or real hardware.
"""
from __future__ import annotations

import csv
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.mobility import BodyTwist, MecanumGeometry, MecanumKinematics
from src.mobility.layout import ROLLER_HAND_BY_WHEEL, WHEEL_ORDER
OUTPUT_CSV = ROOT / "simulation/results/compact_v2_dual_platform_mecanum_command_profile_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_dual_platform_mecanum_command_profile_v1.json"
SAMPLE_PERIOD_S = 0.1
PLATFORMS = ("front", "rear")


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
    Segment("settle_after_reposition", 9.0, 9.5, BodyTwist()),
)


def build_rows() -> list[dict[str, float | str]]:
    geometry = MecanumGeometry(
        wheel_radius_m=0.0442,
        half_length_m=0.180,
        half_width_m=0.170,
    )
    kinematics = MecanumKinematics(geometry)
    rows: list[dict[str, float | str]] = []
    sample_count = round(SEGMENTS[-1].end_s / SAMPLE_PERIOD_S)
    for sample in range(sample_count + 1):
        time_s = round(sample * SAMPLE_PERIOD_S, 9)
        segment = next(
            (item for item in SEGMENTS if item.start_s <= time_s < item.end_s),
            SEGMENTS[-1],
        )
        wheel_speeds = kinematics.inverse(segment.twist).as_dict()
        for platform in PLATFORMS:
            rows.append({
                "time_s": time_s,
                "platform": platform,
                "segment": segment.name,
                "vx_m_s": segment.twist.vx_m_s,
                "vy_m_s": segment.twist.vy_m_s,
                "yaw_rate_rad_s": segment.twist.yaw_rate_rad_s,
                **{f"{name}_rad_s": value for name, value in wheel_speeds.items()},
            })
    return rows


def main() -> None:
    rows = build_rows()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0])
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    wheel_columns = [name for name in fieldnames if name.endswith("_rad_s")]
    summary = {
        "case": "compact_v2_dual_platform_mecanum_command_profile_v1",
        "status": "KINEMATIC_SETPOINT_PROFILE_GENERATED_NOT_DYNAMICS_SIMULATION",
        "sample_period_s": SAMPLE_PERIOD_S,
        "platforms": list(PLATFORMS),
        "samples_per_platform": len(rows) // len(PLATFORMS),
        "total_rows": len(rows),
        "geometry_scenario": {
            "wheel_radius_m": 0.0442,
            "half_length_m": 0.180,
            "half_width_m": 0.170,
            "roller_angle_deg": 45.0,
            "wheel_order": list(WHEEL_ORDER),
            "roller_hand_pattern": ROLLER_HAND_BY_WHEEL,
        },
        "segments": [
            {
                "name": item.name,
                "start_s": item.start_s,
                "end_s": item.end_s,
                "twist": asdict(item.twist),
            }
            for item in SEGMENTS
        ],
        "maximum_absolute_wheel_speed_rad_s": max(
            abs(float(row[column])) for row in rows for column in wheel_columns
        ),
        "outputs": {
            "csv": str(OUTPUT_CSV.relative_to(ROOT)),
            "json": str(OUTPUT_JSON.relative_to(ROOT)),
        },
        "limitations": [
            "The profile assigns identical body-frame setpoints to front and rear platforms; it does not prove synchronization or collision-free trajectories.",
            "Segment changes are instantaneous. No acceleration, jerk, torque, current, braking or traction model is applied.",
            "Wheel sign convention is a software reference and has not yet been verified against CAD roller orientation and motor polarity.",
            "The Mecanum wheel packaging study exceeds the previous wheel envelope; the mechanical architecture is not selected or released.",
            "No perception, odometry, feedback controller, obstacle avoidance or mission state machine is included.",
        ],
    }
    OUTPUT_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": summary["status"],
        "samples_per_platform": summary["samples_per_platform"],
        "total_rows": summary["total_rows"],
        "maximum_absolute_wheel_speed_rad_s": summary["maximum_absolute_wheel_speed_rad_s"],
        "csv": str(OUTPUT_CSV),
        "json": str(OUTPUT_JSON),
    }, indent=2))


if __name__ == "__main__":
    main()
