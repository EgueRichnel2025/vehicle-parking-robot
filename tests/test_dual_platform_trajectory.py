# SPDX-License-Identifier: Apache-2.0
import pytest

from src.control import DualPlatformMobilityController, DualPlatformTrajectoryController
from src.mobility import BodyTwist, MecanumGeometry, Pose2D, TwistAccelerationLimits, WheelSpeeds
from src.navigation import MecanumPoseController, PoseTrackingLimits


@pytest.fixture
def trajectory():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry, TwistAccelerationLimits(0.8, 1.0), 5.0)
    tracker = MecanumPoseController(PoseTrackingLimits(0.18, 0.25, 0.008, 0.015), 2.0, 2.0)
    return DualPlatformTrajectoryController(mobility, tracker)


def test_shared_target_commands_both_platforms_identically(trajectory):
    step = trajectory.command(Pose2D(0.5, 0.2, 0.3), 0.1)
    assert not step.faulted
    assert step.drive.commands_match
    assert step.drive.front.wheel_speeds == step.drive.rear.wheel_speeds


def test_pair_converges_to_waypoint_with_synthetic_encoder_feedback(trajectory):
    for _ in range(900):
        step = trajectory.command(Pose2D(0.35, -0.12, 0.25), 0.02)
        feedback = trajectory.observe(step.drive.front.wheel_speeds, step.drive.rear.wheel_speeds, 0.02)
        assert feedback is not None
        if step.tracking.reached:
            break
    assert step.tracking.reached
    assert feedback.front.pose.x_m == pytest.approx(0.35, abs=0.015)
    assert feedback.front.pose.y_m == pytest.approx(-0.12, abs=0.015)
    assert feedback.front.pose.yaw_rad == pytest.approx(0.25, abs=0.015)
    assert feedback.displacement_disagreement_m == pytest.approx(0.0, abs=1e-10)


def test_missing_feedback_latches_fault_and_both_commands_ramp_to_zero(trajectory):
    moving = trajectory.command(Pose2D(1.0, 0.0, 0.0), 0.1)
    trajectory.observe(None, moving.drive.rear.wheel_speeds, 0.1)
    stopped = trajectory.command(Pose2D(1.0, 0.0, 0.0), 0.1)
    assert stopped.faulted
    assert "encodeur absent" in stopped.fault_reason
    assert stopped.drive.front.requested_twist == BodyTwist()
    assert stopped.drive.rear.requested_twist == BodyTwist()
    assert stopped.drive.commands_match


def test_excessive_platform_drift_latches_coordinated_fault(trajectory):
    trajectory.mobility.front.odometry.reset(Pose2D(x_m=0.2))
    trajectory.mobility.rear.odometry.reset(Pose2D())
    reading = trajectory.observe(WheelSpeeds(0, 0, 0, 0), WheelSpeeds(0, 0, 0, 0), 0.1)
    assert reading.displacement_disagreement_m == pytest.approx(0.2)
    step = trajectory.command(Pose2D(1.0, 0.0, 0.0), 0.1)
    assert step.faulted
    assert "divergence de position" in step.fault_reason
    assert step.drive.front.requested_twist == BodyTwist()
    assert step.drive.rear.requested_twist == BodyTwist()


def test_fault_reset_requires_explicit_feedback_verification(trajectory):
    trajectory.observe(None, WheelSpeeds(0, 0, 0, 0), 0.1)
    with pytest.raises(RuntimeError):
        trajectory.reset_fault()
    trajectory.reset_fault(feedback_verified=True)
    assert not trajectory.faulted


def test_fault_is_latched_until_verified_reset(trajectory):
    trajectory.observe(None, None, 0.1)
    trajectory.observe(WheelSpeeds(0, 0, 0, 0), WheelSpeeds(0, 0, 0, 0), 0.1)
    assert trajectory.faulted
