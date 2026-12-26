# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.mobility import BodyTwist, Pose2D, wrap_angle
from src.navigation import MecanumPoseController, PoseTrackingLimits


def test_pose_controller_drives_toward_world_target_in_body_frame():
    controller = MecanumPoseController(PoseTrackingLimits(0.2, 0.3))
    result = controller.update(Pose2D(0.0, 0.0, math.pi / 2), Pose2D(1.0, 0.0, 0.0))
    assert result.command.vx_m_s == pytest.approx(0.0, abs=1e-12)
    assert result.command.vy_m_s == pytest.approx(-0.2)
    assert result.command.yaw_rate_rad_s < 0.0
    assert not result.reached


def test_pose_controller_bounds_linear_norm_and_yaw_rate():
    controller = MecanumPoseController(PoseTrackingLimits(0.15, 0.2))
    result = controller.update(Pose2D(), Pose2D(10.0, 10.0, math.pi))
    assert math.hypot(result.command.vx_m_s, result.command.vy_m_s) == pytest.approx(0.15)
    assert abs(result.command.yaw_rate_rad_s) == pytest.approx(0.2)


def test_pose_controller_stops_inside_position_and_heading_tolerances():
    controller = MecanumPoseController(PoseTrackingLimits(position_tolerance_m=0.02,
                                                           heading_tolerance_rad=0.05))
    result = controller.update(Pose2D(0.01, -0.01, math.pi - 0.01),
                               Pose2D(0.0, 0.0, -math.pi + 0.01))
    assert result.reached
    assert result.command.vx_m_s == 0.0
    assert result.command.vy_m_s == 0.0
    assert result.command.yaw_rate_rad_s == 0.0


def test_heading_error_uses_shortest_wrapped_direction():
    controller = MecanumPoseController()
    result = controller.update(Pose2D(yaw_rad=math.pi - 0.02), Pose2D(yaw_rad=-math.pi + 0.02))
    assert result.heading_error_rad == pytest.approx(0.04)
    assert result.command.yaw_rate_rad_s > 0.0
    assert wrap_angle(result.heading_error_rad) == pytest.approx(0.04)


def test_invalid_tracking_limits_are_rejected():
    with pytest.raises(ValueError):
        PoseTrackingLimits(maximum_linear_speed_m_s=0.0)


def test_pose_inside_deadband_waits_for_linear_and_yaw_motion_to_settle():
    controller = MecanumPoseController(PoseTrackingLimits(
        position_tolerance_m=0.02,
        heading_tolerance_rad=0.04,
        settling_linear_speed_m_s=0.01,
        settling_yaw_rate_rad_s=0.015,
    ))
    moving = controller.update(Pose2D(), Pose2D(0.01, 0.0, 0.01),
                               BodyTwist(0.08, 0.0, 0.03))
    assert not moving.reached
    assert moving.command == BodyTwist()
    settled = controller.update(Pose2D(), Pose2D(0.01, 0.0, 0.01),
                                 BodyTwist(0.005, 0.0, 0.01))
    assert settled.reached
    assert settled.command == BodyTwist()
