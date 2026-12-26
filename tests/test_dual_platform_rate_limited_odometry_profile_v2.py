# SPDX-License-Identifier: Apache-2.0
from simulation.experiments.mobility.generate_compact_v2_dual_platform_rate_limited_odometry_profile_v2 import (
    MAX_LINEAR_ACCEL_M_S2,
    MAX_YAW_ACCEL_RAD_S2,
    MAX_WHEEL_SPEED_RAD_S,
    PLATFORMS,
    SAMPLE_PERIOD_S,
    build_rows,
)


def test_profile_contains_two_platforms_and_101_samples_each():
    rows = build_rows()
    assert len(rows) == 202
    assert PLATFORMS == ("front", "rear")
    assert {row["platform"] for row in rows} == {"front", "rear"}
    assert len([row for row in rows if row["platform"] == "front"]) == 101
    assert len([row for row in rows if row["platform"] == "rear"]) == 101


def test_pair_command_and_ideal_odometry_remain_aligned_throughout_profile():
    rows = build_rows()
    front = [row for row in rows if row["platform"] == "front"]
    rear = [row for row in rows if row["platform"] == "rear"]
    assert len(front) == len(rear)
    for left, right in zip(front, rear, strict=True):
        for field in (
            "achieved_vx_m_s", "achieved_vy_m_s", "achieved_yaw_rate_rad_s",
            "odometry_x_m", "odometry_y_m", "odometry_yaw_rad",
        ):
            assert left[field] == right[field]
        assert left["pair_displacement_disagreement_m"] == 0.0
        assert left["pair_heading_disagreement_rad"] == 0.0


def test_command_acceleration_limits_are_respected_sample_to_sample():
    front = [row for row in build_rows() if row["platform"] == "front"]
    for previous, current in zip(front, front[1:]):
        dt = current["time_s"] - previous["time_s"]
        dvx = current["achieved_vx_m_s"] - previous["achieved_vx_m_s"]
        dvy = current["achieved_vy_m_s"] - previous["achieved_vy_m_s"]
        dyaw = current["achieved_yaw_rate_rad_s"] - previous["achieved_yaw_rate_rad_s"]
        assert (dvx**2 + dvy**2) ** 0.5 / dt <= MAX_LINEAR_ACCEL_M_S2 + 1e-9
        assert abs(dyaw) / dt <= MAX_YAW_ACCEL_RAD_S2 + 1e-9


def test_wheel_speed_and_inverse_forward_odometry_contract_are_respected():
    rows = build_rows()
    wheel_fields = (
        "front_left_rad_s", "front_right_rad_s", "rear_left_rad_s", "rear_right_rad_s"
    )
    assert max(abs(row[field]) for row in rows for field in wheel_fields) <= MAX_WHEEL_SPEED_RAD_S + 1e-12
    for row in rows:
        assert row["odometry_vx_m_s"] == row["achieved_vx_m_s"]
        assert row["odometry_vy_m_s"] == row["achieved_vy_m_s"]
        assert row["odometry_yaw_rate_rad_s"] == row["achieved_yaw_rate_rad_s"]
        assert row["odometry_residual_rms_m_s"] < 1e-12


def test_controlled_final_stop_reaches_zero_velocity_and_preserves_displacement():
    front = [row for row in build_rows() if row["platform"] == "front"]
    assert front[-1]["time_s"] == 10.0
    assert front[-1]["segment"] == "controlled_final_stop"
    assert front[-1]["achieved_vx_m_s"] == 0.0
    assert front[-1]["achieved_vy_m_s"] == 0.0
    assert front[-1]["achieved_yaw_rate_rad_s"] == 0.0
    assert front[-1]["odometry_x_m"] > 0.0
    assert front[-1]["odometry_y_m"] > 0.0


def test_profile_uses_expected_sample_period_and_has_initial_zero_state():
    rows = [row for row in build_rows() if row["platform"] == "front"]
    assert SAMPLE_PERIOD_S == 0.1
    assert rows[0]["time_s"] == 0.0
    assert rows[0]["achieved_vx_m_s"] == 0.0
    assert rows[0]["odometry_x_m"] == 0.0
