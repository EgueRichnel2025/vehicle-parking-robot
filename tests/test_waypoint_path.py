# SPDX-License-Identifier: Apache-2.0
import pytest

from src.control import DualPlatformMobilityController, DualPlatformTrajectoryController
from src.mobility import BodyTwist, MecanumGeometry, Pose2D, TwistAccelerationLimits, WheelSpeeds
from src.navigation import (
    MecanumPoseController, PathState, PoseTrackingLimits, PoseWaypoint, WaypointPathController,
)


@pytest.fixture
def path():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry, TwistAccelerationLimits(0.8, 1.0), 5.0)
    tracker = MecanumPoseController(PoseTrackingLimits(0.18, 0.25, 0.01, 0.02, 0.01, 0.015), 2.0, 2.0)
    trajectory = DualPlatformTrajectoryController(mobility, tracker)
    return WaypointPathController(trajectory, [
        PoseWaypoint("entry", Pose2D(0.2, 0.0, 0.0)),
        PoseWaypoint("lateral", Pose2D(0.2, 0.1, 0.0)),
    ])


def test_path_rejects_empty_and_duplicate_waypoints():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(geometry, geometry, TwistAccelerationLimits(0.2, 0.2), 5.0)
    trajectory = DualPlatformTrajectoryController(mobility)
    with pytest.raises(ValueError):
        WaypointPathController(trajectory, [])
    repeated = [PoseWaypoint("same", Pose2D()), PoseWaypoint("same", Pose2D(1, 0, 0))]
    with pytest.raises(ValueError):
        WaypointPathController(trajectory, repeated)


def test_path_advances_only_after_waypoint_is_reached(path):
    first = path.command(0.1)
    assert first.path_state == PathState.RUNNING
    assert first.waypoint_name == "entry"
    assert first.completed_waypoints == ()
    for _ in range(1000):
        step = path.command(0.02)
        path.observe(step.trajectory.drive.front.wheel_speeds,
                     step.trajectory.drive.rear.wheel_speeds, 0.02)
        if step.waypoint_reached:
            break
    assert step.waypoint_reached
    assert step.waypoint_name == "entry"
    assert step.path_state == PathState.RUNNING
    next_step = path.command(0.02)
    assert next_step.waypoint_name == "lateral"
    assert next_step.completed_waypoints == ("entry",)


def test_completed_path_keeps_requesting_stop_instead_of_retracking(path):
    # Use exact synthetic feedback for a simple deterministic route.
    for _ in range(2000):
        step = path.command(0.02)
        path.observe(step.trajectory.drive.front.wheel_speeds,
                     step.trajectory.drive.rear.wheel_speeds, 0.02)
        if step.route_complete:
            break
    assert step.route_complete
    assert step.path_state == PathState.COMPLETE
    for _ in range(12):
        hold = path.command(0.02)
        assert hold.path_state == PathState.COMPLETE
        assert hold.trajectory.drive.front.requested_twist == BodyTwist()
        assert hold.trajectory.drive.rear.requested_twist == BodyTwist()
        path.observe(hold.trajectory.drive.front.wheel_speeds,
                     hold.trajectory.drive.rear.wheel_speeds, 0.02)


def test_path_faults_and_retains_stop_behavior(path):
    path.observe(None, WheelSpeeds(0, 0, 0, 0), 0.02)
    step = path.command(0.02)
    assert step.path_state == PathState.FAULT
    assert step.trajectory.faulted
    assert step.trajectory.drive.front.requested_twist == BodyTwist()
    assert step.trajectory.drive.rear.requested_twist == BodyTwist()


def test_fault_reset_resumes_unfinished_route_only_after_verification(path):
    path.observe(None, WheelSpeeds(0, 0, 0, 0), 0.02)
    faulted = path.command(0.02)
    assert faulted.path_state == PathState.FAULT
    with pytest.raises(RuntimeError):
        path.reset_fault()
    path.reset_fault(feedback_verified=True)
    assert path.state == PathState.RUNNING
    resumed = path.command(0.02)
    assert resumed.path_state == PathState.RUNNING
    assert resumed.waypoint_name == "entry"
    assert resumed.trajectory.drive.commands_match
