# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.mobility import (
    BodyTwist,
    MecanumGeometry,
    MecanumKinematics,
    MecanumOdometry,
    Pose2D,
    WheelSpeeds,
    wrap_angle,
)


@pytest.fixture
def odometry():
    kinematics = MecanumKinematics(MecanumGeometry(0.05, 0.18, 0.17))
    return MecanumOdometry(kinematics)


def test_straight_forward_motion_integrates_in_world_x(odometry):
    wheels = odometry.kinematics.inverse(BodyTwist(vx_m_s=1.0))
    reading = odometry.update(wheels, 1.0)
    assert reading.pose.x_m == pytest.approx(1.0)
    assert reading.pose.y_m == pytest.approx(0.0, abs=1e-12)
    assert reading.pose.yaw_rad == pytest.approx(0.0)


def test_lateral_motion_integrates_in_world_y(odometry):
    wheels = odometry.kinematics.inverse(BodyTwist(vy_m_s=0.5))
    reading = odometry.update(wheels, 2.0)
    assert reading.pose.x_m == pytest.approx(0.0, abs=1e-12)
    assert reading.pose.y_m == pytest.approx(1.0)


def test_forward_motion_respects_existing_world_heading(odometry):
    odometry.reset(Pose2D(yaw_rad=math.pi / 2))
    wheels = odometry.kinematics.inverse(BodyTwist(vx_m_s=1.0))
    reading = odometry.update(wheels, 0.75)
    assert reading.pose.x_m == pytest.approx(0.0, abs=1e-12)
    assert reading.pose.y_m == pytest.approx(0.75)


def test_pure_rotation_changes_heading_without_translation(odometry):
    wheels = odometry.kinematics.inverse(BodyTwist(yaw_rate_rad_s=math.pi / 2))
    reading = odometry.update(wheels, 1.0)
    assert reading.pose.x_m == pytest.approx(0.0, abs=1e-12)
    assert reading.pose.y_m == pytest.approx(0.0, abs=1e-12)
    assert reading.pose.yaw_rad == pytest.approx(math.pi / 2)


def test_constant_twist_uses_exact_se2_exponential_integration(odometry):
    # vx=1m/s and yaw=1rad/s over pi/2s gives local displacement (1, 1).
    wheels = odometry.kinematics.inverse(BodyTwist(vx_m_s=1.0, yaw_rate_rad_s=1.0))
    reading = odometry.update(wheels, math.pi / 2)
    assert reading.pose.x_m == pytest.approx(1.0)
    assert reading.pose.y_m == pytest.approx(1.0)
    assert reading.pose.yaw_rad == pytest.approx(math.pi / 2)


def test_curved_lateral_motion_integrates_with_the_same_se2_map(odometry):
    wheels = odometry.kinematics.inverse(BodyTwist(vy_m_s=1.0, yaw_rate_rad_s=1.0))
    reading = odometry.update(wheels, math.pi / 2)
    assert reading.pose.x_m == pytest.approx(-1.0)
    assert reading.pose.y_m == pytest.approx(1.0)


def test_multiple_updates_equal_one_constant_twist_interval(odometry):
    twist = BodyTwist(0.7, -0.2, 0.35)
    wheels = odometry.kinematics.inverse(twist)
    whole = MecanumOdometry(odometry.kinematics)
    whole.update(wheels, 1.2)
    for _ in range(12):
        odometry.update(wheels, 0.1)
    assert odometry.pose.x_m == pytest.approx(whole.pose.x_m, abs=1e-12)
    assert odometry.pose.y_m == pytest.approx(whole.pose.y_m, abs=1e-12)
    assert odometry.pose.yaw_rad == pytest.approx(whole.pose.yaw_rad, abs=1e-12)


def test_yaw_wraps_when_crossing_positive_pi(odometry):
    odometry.reset(Pose2D(yaw_rad=math.pi - 0.1))
    wheels = odometry.kinematics.inverse(BodyTwist(yaw_rate_rad_s=0.2))
    reading = odometry.update(wheels, 1.0)
    assert reading.pose.yaw_rad == pytest.approx(-math.pi + 0.1)


def test_reset_restores_pose_to_requested_origin(odometry):
    wheels = odometry.kinematics.inverse(BodyTwist(vx_m_s=1.0))
    odometry.update(wheels, 1.0)
    odometry.reset(Pose2D(2.0, -3.0, 0.4))
    assert odometry.pose == Pose2D(2.0, -3.0, 0.4)


def test_update_rejects_nonpositive_or_nonfinite_dt(odometry):
    for dt in (0.0, -0.1, math.inf, math.nan):
        with pytest.raises(ValueError):
            odometry.update(WheelSpeeds(0.0, 0.0, 0.0, 0.0), dt)


def test_pose_rejects_nonfinite_values():
    with pytest.raises(ValueError, match="finite"):
        Pose2D(x_m=math.nan)


def test_wrap_angle_maps_to_half_open_pi_interval():
    assert wrap_angle(math.pi) == pytest.approx(-math.pi)
    assert wrap_angle(-math.pi) == pytest.approx(-math.pi)
    assert wrap_angle(3 * math.pi) == pytest.approx(-math.pi)
