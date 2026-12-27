# SPDX-License-Identifier: Apache-2.0
"""Sequential waypoint execution on top of the dual-platform pose controller."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Iterable

from src.mobility import Pose2D, WheelSpeeds

if TYPE_CHECKING:
    from src.control.dual_platform_trajectory import DualPlatformTrajectoryController, TrajectoryStep


class PathState(str, Enum):
    READY = "READY"
    RUNNING = "RUNNING"
    COMPLETE = "COMPLETE"
    FAULT = "FAULT"


@dataclass(frozen=True, slots=True)
class PoseWaypoint:
    name: str
    pose: Pose2D

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("waypoint name must not be empty")
        if not isinstance(self.pose, Pose2D):
            raise TypeError("waypoint pose must be a Pose2D")


@dataclass(frozen=True, slots=True)
class WaypointPathStep:
    path_state: PathState
    waypoint_index: int | None
    waypoint_name: str | None
    completed_waypoints: tuple[str, ...]
    waypoint_reached: bool
    route_complete: bool
    trajectory: "TrajectoryStep"


class WaypointPathController:
    """Advance through named pose targets and preserve a latched fault state.

    A waypoint is completed only when the pose controller reports both the
    position and heading errors inside their configured tolerances. The
    command for that cycle is already zero; the following cycle starts the
    next waypoint. Once complete, the controller keeps requesting a bounded
    stop rather than re-acquiring the final pose.
    """

    def __init__(self, trajectory: "DualPlatformTrajectoryController",
                 waypoints: Iterable[PoseWaypoint]) -> None:
        self.trajectory = trajectory
        self.waypoints = tuple(waypoints)
        if not self.waypoints:
            raise ValueError("a waypoint path must contain at least one waypoint")
        names = [item.name for item in self.waypoints]
        if len(set(names)) != len(names):
            raise ValueError("waypoint names must be unique within a path")
        self.index = 0
        self.state = PathState.READY
        self.completed: list[str] = []

    def command(self, dt_s: float) -> WaypointPathStep:
        if self.trajectory.faulted:
            self.state = PathState.FAULT
        if self.state == PathState.FAULT:
            safe_index = min(self.index, len(self.waypoints) - 1)
            trajectory_step = self.trajectory.stop(dt_s)
            return WaypointPathStep(self.state, safe_index, self.waypoints[safe_index].name,
                                    tuple(self.completed), False, False, trajectory_step)
        if self.state == PathState.COMPLETE:
            stopped = self.trajectory.stop(dt_s)
            return WaypointPathStep(self.state, None, None, tuple(self.completed),
                                    False, True, stopped)

        current = self.waypoints[self.index]
        trajectory_step = self.trajectory.command(current.pose, dt_s)
        if trajectory_step.faulted:
            self.state = PathState.FAULT
        else:
            self.state = PathState.RUNNING
            if trajectory_step.tracking.reached and self.trajectory.synchronization_healthy:
                self.completed.append(current.name)
                reached_index = self.index
                self.index += 1
                if self.index >= len(self.waypoints):
                    self.state = PathState.COMPLETE
                return WaypointPathStep(
                    self.state, reached_index, current.name, tuple(self.completed),
                    True, self.state == PathState.COMPLETE, trajectory_step,
                )
        return WaypointPathStep(self.state, self.index, current.name,
                                tuple(self.completed), False, False, trajectory_step)

    def reset_fault(self, *, feedback_verified: bool = False,
                    new_command_epoch: int | None = None) -> None:
        """Resume the unfinished route after the underlying fault is verified and reset."""
        self.trajectory.reset_fault(
            feedback_verified=feedback_verified, new_command_epoch=new_command_epoch
        )
        self.state = PathState.COMPLETE if self.index >= len(self.waypoints) else PathState.RUNNING

    def observe(self, front_wheels: WheelSpeeds | None, rear_wheels: WheelSpeeds | None,
                dt_s: float, *, imu_yaw_rate_rad_s: float | None = None,
                external_pose: Pose2D | None = None):
        reading = self.trajectory.observe(
            front_wheels, rear_wheels, dt_s,
            imu_yaw_rate_rad_s=imu_yaw_rate_rad_s, external_pose=external_pose,
        )
        if self.trajectory.faulted:
            self.state = PathState.FAULT
        return reading
