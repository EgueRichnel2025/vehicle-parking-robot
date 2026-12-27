# SPDX-License-Identifier: Apache-2.0
import pytest

from src.control import DualPlatformMobilityController, DualPlatformTrajectoryController
from src.mobility import BodyTwist, MecanumGeometry, MecanumKinematics, Pose2D, TwistAccelerationLimits, WheelSpeeds
from src.navigation import LocalizationConfig, PlanarLocalizationFilter


def test_trajectory_uses_fused_pose_instead_of_wheel_average():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(1.0, 1.0), 5.0)
    localization = PlanarLocalizationFilter()
    trajectory = DualPlatformTrajectoryController(mobility,
        localization_filter=localization)

    # Both encoder odometers travel 0.40 m, while the external reference says 0.32 m.
    wheel_rates = MecanumKinematics(geometry).inverse(BodyTwist(vx_m_s=0.20))
    for index in range(20):
        trajectory.observe(wheel_rates, wheel_rates, 0.1,
                           imu_yaw_rate_rad_s=0.0,
                           external_pose=Pose2D(x_m=0.016 * (index + 1)))
    assert trajectory.localization_reading is not None
    assert trajectory.localization_reading.pose.x_m == pytest.approx(0.32, abs=0.03)
    assert mobility.front.odometry.pose.x_m > trajectory.localization_reading.pose.x_m

    step = trajectory.command(Pose2D(x_m=0.5), 0.1)
    assert step.tracking.position_error_m == pytest.approx(
        0.5 - trajectory.localization_reading.pose.x_m, abs=1e-9)


def test_trajectory_without_localizer_keeps_wheel_average_fallback():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(1.0, 1.0), 5.0)
    trajectory = DualPlatformTrajectoryController(mobility)
    trajectory.observe(WheelSpeeds(1, 1, 1, 1), WheelSpeeds(1, 1, 1, 1), 0.1,
                       imu_yaw_rate_rad_s=0.0, external_pose=Pose2D(x_m=10.0))
    assert trajectory.localization_reading is None
    assert trajectory.last_odometry is not None
    step = trajectory.command(Pose2D(x_m=1.0), 0.1)
    assert step.tracking.position_error_m == pytest.approx(
        abs(1.0 - mobility.front.odometry.pose.x_m))


def test_localization_filter_is_reset_only_after_verified_fault_reset():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(1.0, 1.0), 5.0)
    localization = PlanarLocalizationFilter()
    trajectory = DualPlatformTrajectoryController(mobility, localization_filter=localization)
    trajectory.observe(None, WheelSpeeds(0, 0, 0, 0), 0.1)
    with pytest.raises(RuntimeError):
        trajectory.reset_fault()
    trajectory.reset_fault(feedback_verified=True)
    assert trajectory.localization_reading is None
    assert localization.pose == Pose2D()
