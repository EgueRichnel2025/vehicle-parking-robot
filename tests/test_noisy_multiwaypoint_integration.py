# SPDX-License-Identifier: Apache-2.0
import math

from src.control import DualPlatformMobilityController, DualPlatformTrajectoryController
from src.mobility import MecanumGeometry, Pose2D, TwistAccelerationLimits
from src.navigation import (
    MecanumPoseController, PathState, PoseTrackingLimits, PoseWaypoint, WaypointPathController,
)
from src.simulation import DualMecanumPlant, MecanumPlantConfig


def test_four_waypoint_route_completes_with_lag_delay_noise_and_slip():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(
        geometry, geometry, TwistAccelerationLimits(0.45, 0.65), 4.5
    )
    pose_controller = MecanumPoseController(
        PoseTrackingLimits(0.16, 0.22, 0.018, 0.025, 0.012, 0.018), 1.5, 1.8
    )
    trajectory = DualPlatformTrajectoryController(mobility, pose_controller,
                                                   0.12, 0.18, 0.15, 0.20)
    route = WaypointPathController(trajectory, [
        PoseWaypoint("approach", Pose2D(0.24, 0.00, 0.00)),
        PoseWaypoint("lateral", Pose2D(0.24, 0.13, 0.00)),
        PoseWaypoint("reorient", Pose2D(0.24, 0.13, 0.28)),
        PoseWaypoint("center", Pose2D(0.40, 0.04, 0.42)),
    ])
    front = MecanumPlantConfig(0.09, 0.04, 0.002, (0.015,) * 4)
    rear = MecanumPlantConfig(0.09, 0.04, 0.002, (0.030,) * 4)
    plant = DualMecanumPlant(geometry, geometry, front, rear, seed=20261227)

    completion_time = None
    peak_pair_error = 0.0
    for sample in range(1000):
        step = route.command(0.02)
        feedback = plant.step(step.trajectory.drive, 0.02)
        odometry = route.observe(feedback.front_encoder_wheels, feedback.rear_encoder_wheels, 0.02)
        if odometry is not None:
            peak_pair_error = max(peak_pair_error, odometry.displacement_disagreement_m)
        if step.route_complete:
            completion_time = sample * 0.02
            break
        assert route.state != PathState.FAULT
    assert route.state == PathState.COMPLETE
    assert route.completed == ["approach", "lateral", "reorient", "center"]
    assert completion_time is not None and completion_time < 12.0
    assert not trajectory.faulted

    # Wheel odometry follows shaft encoder rates and cannot identify common-mode slip.
    front_error = math.hypot(mobility.front.odometry.pose.x_m - feedback.front_true_pose.x_m,
                             mobility.front.odometry.pose.y_m - feedback.front_true_pose.y_m)
    rear_error = math.hypot(mobility.rear.odometry.pose.x_m - feedback.rear_true_pose.x_m,
                            mobility.rear.odometry.pose.y_m - feedback.rear_true_pose.y_m)
    true_pair_gap = math.hypot(feedback.front_true_pose.x_m - feedback.rear_true_pose.x_m,
                               feedback.front_true_pose.y_m - feedback.rear_true_pose.y_m)
    assert front_error > 0.003
    assert rear_error > front_error
    assert true_pair_gap > 0.003
    assert peak_pair_error < 0.001

    # Route completion keeps both platforms on a bounded stop command.
    for _ in range(30):
        hold = route.command(0.02)
        hold_feedback = plant.step(hold.trajectory.drive, 0.02)
        route.observe(hold_feedback.front_encoder_wheels, hold_feedback.rear_encoder_wheels, 0.02)
        assert hold.path_state == PathState.COMPLETE
