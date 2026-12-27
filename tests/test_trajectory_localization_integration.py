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


def test_stale_external_reference_causes_degraded_speed_then_latched_stop():
    from src.navigation import (
        LocalizationHealthConfig, LocalizationHealthLevel, LocalizationHealthMonitor,
    )

    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(2.0, 2.0), 5.0)
    localization = PlanarLocalizationFilter()
    health = LocalizationHealthConfig(
        imu_degraded_after_s=0.2,
        external_degraded_after_s=0.04,
        external_fault_after_s=0.12,
        position_std_degraded_m=0.5,
        position_std_fault_m=0.8,
        heading_std_degraded_rad=0.5,
        heading_std_fault_rad=0.8,
    )
    trajectory = DualPlatformTrajectoryController(
        mobility, localization_filter=localization,
        localization_health_monitor=LocalizationHealthMonitor(health),
    )
    wheels = MecanumKinematics(geometry).inverse(BodyTwist())
    trajectory.observe(wheels, wheels, 0.02, imu_yaw_rate_rad_s=0.0,
                       external_pose=Pose2D())
    target = Pose2D(x_m=1.0)
    healthy = trajectory.command(target, 0.1)
    assert trajectory.localization_health is not None
    assert trajectory.localization_health.level == LocalizationHealthLevel.HEALTHY

    for _ in range(3):
        trajectory.observe(wheels, wheels, 0.02, imu_yaw_rate_rad_s=0.0,
                           external_pose=None)
    assert trajectory.localization_health.level == LocalizationHealthLevel.DEGRADED
    degraded = trajectory.command(target, 0.1)
    assert degraded.tracking.command.vx_m_s == pytest.approx(healthy.tracking.command.vx_m_s * 0.5)

    for _ in range(6):
        trajectory.observe(wheels, wheels, 0.02, imu_yaw_rate_rad_s=0.0,
                           external_pose=None)
    assert trajectory.localization_health.level == LocalizationHealthLevel.FAULT
    assert trajectory.faulted
    stopped = trajectory.command(target, 0.1)
    assert stopped.faulted
    assert stopped.drive.front.requested_twist == BodyTwist()
    assert stopped.drive.rear.requested_twist == BodyTwist()
    assert stopped.drive.commands_match


def test_recovery_after_fault_requires_verified_reset_and_fresh_measurements():
    from src.navigation import LocalizationHealthConfig, LocalizationHealthMonitor

    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(1.0, 1.0), 5.0)
    localization = PlanarLocalizationFilter()
    monitor = LocalizationHealthMonitor(LocalizationHealthConfig(
        external_degraded_after_s=0.02,
        external_fault_after_s=0.06,
        imu_degraded_after_s=0.2,
        position_std_degraded_m=0.5,
        position_std_fault_m=0.8,
        heading_std_degraded_rad=0.5,
        heading_std_fault_rad=0.8,
    ))
    trajectory = DualPlatformTrajectoryController(
        mobility, localization_filter=localization, localization_health_monitor=monitor
    )
    wheels = MecanumKinematics(geometry).inverse(BodyTwist())
    for _ in range(4):
        trajectory.observe(wheels, wheels, 0.02, imu_yaw_rate_rad_s=0.0)
    assert trajectory.faulted
    with pytest.raises(RuntimeError):
        trajectory.reset_fault()
    trajectory.reset_fault(feedback_verified=True)
    trajectory.observe(wheels, wheels, 0.02, imu_yaw_rate_rad_s=0.0,
                       external_pose=Pose2D())
    assert trajectory.localization_health is not None
    assert not trajectory.localization_health.faulted
    assert not trajectory.faulted


def test_fault_reset_preserves_nonzero_world_pose_and_starts_degraded():
    from src.navigation import LocalizationHealthConfig, LocalizationHealthMonitor

    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(1.0, 1.0), 5.0)
    localization = PlanarLocalizationFilter(Pose2D(1.2, -0.4, 0.3))
    monitor = LocalizationHealthMonitor(LocalizationHealthConfig())
    trajectory = DualPlatformTrajectoryController(
        mobility, localization_filter=localization, localization_health_monitor=monitor
    )
    trajectory.observe(None, None, 0.02)
    with pytest.raises(RuntimeError):
        trajectory.reset_fault()
    trajectory.reset_fault(feedback_verified=True)
    assert localization.pose == Pose2D(1.2, -0.4, 0.3)
    assert trajectory.localization_health is not None
    assert trajectory.localization_health.degraded
    assert trajectory.localization_health.speed_scale == pytest.approx(0.5)


def test_platform_link_degradation_scales_both_commands_and_outage_stops_pair():
    from src.coordination import (
        DualPlatformSyncConfig, DualPlatformSyncSupervisor, PlatformLinkPacket,
    )

    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(2.0, 2.0), 5.0)
    supervisor = DualPlatformSyncSupervisor(config=DualPlatformSyncConfig(
        heartbeat_degraded_after_s=0.04,
        heartbeat_fault_after_s=0.12,
        healthy_recovery_samples=1,
    ))
    trajectory = DualPlatformTrajectoryController(
        mobility, synchronization_supervisor=supervisor,
    )
    for sequence in range(1, 3):
        status = trajectory.observe_links(
            (PlatformLinkPacket("front", sequence, sequence, 0, sequence * 0.02),),
            (PlatformLinkPacket("rear", sequence, sequence, 0, sequence * 0.02),),
            0.02,
        )
    assert status.healthy
    target = Pose2D(1.0, 0.25, 0.2)
    healthy = trajectory.command(target, 0.1)

    degraded = trajectory.observe_links(
        (PlatformLinkPacket("front", 3, 3, 0, 0.06),), (), 0.05,
    )
    assert degraded.degraded
    slowed = trajectory.command(target, 0.1)
    assert slowed.drive.front.requested_twist.vx_m_s == pytest.approx(
        healthy.drive.front.requested_twist.vx_m_s * 0.5)
    assert slowed.drive.rear.requested_twist == slowed.drive.front.requested_twist

    fault = trajectory.observe_links(
        (PlatformLinkPacket("front", 4, 4, 0, 0.11),), (), 0.10,
    )
    assert fault.faulted
    stopped = trajectory.command(target, 0.1)
    assert stopped.faulted
    assert stopped.drive.front.requested_twist == BodyTwist()
    assert stopped.drive.rear.requested_twist == BodyTwist()

    with pytest.raises(RuntimeError):
        trajectory.reset_fault(feedback_verified=True)
    trajectory.reset_fault(feedback_verified=True, new_command_epoch=1)
    assert trajectory.synchronization_status is not None
    assert trajectory.synchronization_status.degraded
    recovered = trajectory.observe_links(
        (PlatformLinkPacket("front", 1, 1, 1, 0.22),),
        (PlatformLinkPacket("rear", 1, 1, 1, 0.22),), 0.02,
    )
    assert recovered.healthy
    assert not trajectory.faulted


def test_waypoint_does_not_complete_during_synchronization_degradation():
    from src.coordination import DualPlatformSyncSupervisor, PlatformLinkPacket
    from src.navigation import PoseWaypoint, WaypointPathController, PathState

    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry,
        TwistAccelerationLimits(1.0, 1.0), 5.0)
    trajectory = DualPlatformTrajectoryController(
        mobility, synchronization_supervisor=DualPlatformSyncSupervisor(),
    )
    path = WaypointPathController(trajectory, [PoseWaypoint("already_here", Pose2D())])
    step = path.command(0.1)
    assert step.trajectory.tracking.reached
    assert path.state == PathState.RUNNING
    assert not step.route_complete
    for sequence in range(1, 6):
        trajectory.observe_links(
            (PlatformLinkPacket("front", sequence, sequence, 0, sequence * 0.02),),
            (PlatformLinkPacket("rear", sequence, sequence, 0, sequence * 0.02),), 0.02,
        )
    step = path.command(0.1)
    assert step.route_complete
    assert path.state == PathState.COMPLETE
