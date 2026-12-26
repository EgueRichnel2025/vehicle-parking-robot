# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.control.dual_platform_mobility import DualPlatformMobilityController
from src.mobility import BodyTwist, MecanumGeometry, TwistAccelerationLimits, WheelSpeeds


@pytest.fixture
def controller():
    geometry = MecanumGeometry(0.0442, 0.180, 0.170)
    return DualPlatformMobilityController(
        geometry,
        geometry,
        TwistAccelerationLimits(0.12, 0.18),
        maximum_wheel_speed_rad_s=5.0,
    )


def test_pair_commands_match_for_identical_platforms(controller):
    result = controller.command(BodyTwist(0.1, 0.03, 0.08), 0.1)
    assert result.commands_match
    assert result.front.wheel_speeds == result.rear.wheel_speeds
    assert result.command_twist_error_m_s == pytest.approx(0.0)
    assert result.command_yaw_rate_error_rad_s == pytest.approx(0.0)


def test_pair_linear_acceleration_is_bounded(controller):
    result = controller.command(BodyTwist(vx_m_s=1.0), 0.1)
    assert result.front.acceleration_limited_twist.vx_m_s == pytest.approx(0.012)
    assert result.rear.acceleration_limited_twist.vx_m_s == pytest.approx(0.012)


def test_pair_commands_stay_synchronized_through_accel_and_stop(controller):
    targets = [BodyTwist(0.12, 0.05, 0.1)] * 20 + [BodyTwist()] * 20
    for target in targets:
        result = controller.command(target, 0.05)
        assert result.commands_match
        assert result.front.wheel_speeds == result.rear.wheel_speeds


def test_wheel_saturation_reports_achievable_twist_and_rebases_limiter():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    pair = DualPlatformMobilityController(
        geometry, geometry, TwistAccelerationLimits(100.0, 100.0), 2.0
    )
    result = pair.command(BodyTwist(0.5, 0.2, 0.4), 1.0)
    assert result.front.wheel_speed_scale < 1.0
    assert max(abs(v) for v in result.front.wheel_speeds.as_dict().values()) <= 2.0 + 1e-12
    assert result.front.achieved_command_twist.vx_m_s < result.front.acceleration_limited_twist.vx_m_s
    # A same-target follow-up must not jump as if the clipped command had been reached.
    next_result = pair.command(BodyTwist(0.5, 0.2, 0.4), 0.01)
    assert next_result.front.wheel_speed_scale <= 1.0
    assert max(abs(v) for v in next_result.front.wheel_speeds.as_dict().values()) <= 2.0 + 1e-12


def test_perfect_synthetic_feedback_keeps_pair_odometry_aligned(controller):
    for _ in range(30):
        commands = controller.command(BodyTwist(0.08, 0.02, 0.04), 0.1)
        feedback = controller.observe(commands.front.wheel_speeds, commands.rear.wheel_speeds, 0.1)
    assert feedback.displacement_disagreement_m == pytest.approx(0.0, abs=1e-12)
    assert feedback.heading_disagreement_rad == pytest.approx(0.0, abs=1e-12)
    assert feedback.twist_disagreement_m_s == pytest.approx(0.0, abs=1e-12)
    assert feedback.yaw_rate_disagreement_rad_s == pytest.approx(0.0, abs=1e-12)


def test_one_platform_wheel_feedback_error_is_visible_in_pair_odometry(controller):
    commands = controller.command(BodyTwist(0.1), 0.1)
    biased_front = WheelSpeeds(
        commands.front.wheel_speeds.front_left_rad_s + 2.0,
        commands.front.wheel_speeds.front_right_rad_s,
        commands.front.wheel_speeds.rear_left_rad_s,
        commands.front.wheel_speeds.rear_right_rad_s,
    )
    feedback = controller.observe(biased_front, commands.rear.wheel_speeds, 0.1)
    assert feedback.twist_disagreement_m_s > 0.0
    assert feedback.displacement_disagreement_m > 0.0


def test_separate_geometry_sizes_can_differ_without_creating_body_command_error():
    front = MecanumGeometry(0.0442, 0.18, 0.17)
    rear = MecanumGeometry(0.0500, 0.20, 0.19)
    pair = DualPlatformMobilityController(front, rear, TwistAccelerationLimits(0.2, 0.2), 5.0)
    result = pair.command(BodyTwist(0.1, -0.02, 0.03), 0.1)
    assert result.commands_match
    assert result.front.wheel_speeds != result.rear.wheel_speeds


def test_reset_clears_pair_odometry_and_slew_state(controller):
    commands = controller.command(BodyTwist(0.1), 0.1)
    controller.observe(commands.front.wheel_speeds, commands.rear.wheel_speeds, 0.1)
    controller.reset()
    stopped = controller.command(BodyTwist(), 0.1)
    assert stopped.front.acceleration_limited_twist == BodyTwist()
    assert stopped.rear.acceleration_limited_twist == BodyTwist()
    feedback = controller.observe(stopped.front.wheel_speeds, stopped.rear.wheel_speeds, 0.1)
    assert feedback.front.pose.x_m == pytest.approx(0.0)
    assert feedback.rear.pose.x_m == pytest.approx(0.0)


def test_controller_rejects_nonpositive_wheel_speed_limit():
    geometry = MecanumGeometry(0.05, 0.18, 0.17)
    with pytest.raises(ValueError):
        DualPlatformMobilityController(geometry, geometry, TwistAccelerationLimits(0.2, 0.2), 0.0)
