# SPDX-License-Identifier: Apache-2.0
from simulation.experiments.mobility.generate_compact_v2_dual_platform_mecanum_command_profile_v1 import (
    PLATFORMS,
    build_rows,
)


def test_profile_contains_identical_front_and_rear_body_setpoints():
    rows = build_rows()
    assert len(rows) == 192
    front = [row for row in rows if row["platform"] == "front"]
    rear = [row for row in rows if row["platform"] == "rear"]
    assert len(front) == len(rear) == 96
    assert PLATFORMS == ("front", "rear")
    body_fields = ("time_s", "segment", "vx_m_s", "vy_m_s", "yaw_rate_rad_s")
    for front_row, rear_row in zip(front, rear, strict=True):
        assert tuple(front_row[field] for field in body_fields) == tuple(
            rear_row[field] for field in body_fields
        )


def test_profile_has_forward_lateral_yaw_and_combined_segments():
    rows = build_rows()
    segments = {row["segment"] for row in rows}
    assert {
        "approach_forward",
        "lateral_alignment",
        "heading_adjustment",
        "combined_reposition",
        "settle_after_reposition",
    } <= segments


def test_stopped_segments_command_zero_wheel_speed():
    rows = build_rows()
    stopped = [row for row in rows if row["segment"].startswith("settle_")]
    wheel_fields = (
        "front_left_rad_s", "front_right_rad_s", "rear_left_rad_s", "rear_right_rad_s"
    )
    assert stopped
    assert all(row[field] == 0.0 for row in stopped for field in wheel_fields)
