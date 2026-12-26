# SPDX-License-Identifier: Apache-2.0
"""Simulation-first command and odometry coordination for two Mecanum platforms."""
from __future__ import annotations

from dataclasses import dataclass
import math

from src.mobility import (
    BodyTwist,
    MecanumGeometry,
    MecanumKinematics,
    MecanumOdometry,
    OdometryReading,
    Pose2D,
    TwistAccelerationLimits,
    TwistRateLimiter,
    WheelSpeeds,
    desaturate_wheel_speeds,
    wrap_angle,
)


@dataclass(frozen=True, slots=True)
class PlatformDriveCommand:
    requested_twist: BodyTwist
    acceleration_limited_twist: BodyTwist
    achieved_command_twist: BodyTwist
    wheel_speeds: WheelSpeeds
    wheel_speed_scale: float


@dataclass(frozen=True, slots=True)
class DualPlatformDriveCommand:
    front: PlatformDriveCommand
    rear: PlatformDriveCommand
    command_twist_error_m_s: float
    command_yaw_rate_error_rad_s: float

    @property
    def commands_match(self) -> bool:
        return self.command_twist_error_m_s <= 1e-9 and self.command_yaw_rate_error_rad_s <= 1e-9


@dataclass(frozen=True, slots=True)
class DualPlatformOdometry:
    front: OdometryReading
    rear: OdometryReading
    displacement_disagreement_m: float
    heading_disagreement_rad: float
    twist_disagreement_m_s: float
    yaw_rate_disagreement_rad_s: float


class MecanumPlatformController:
    """Acceleration-limited wheel command and wheel-feedback odometry for one platform."""

    def __init__(
        self,
        geometry: MecanumGeometry,
        acceleration_limits: TwistAccelerationLimits,
        maximum_wheel_speed_rad_s: float,
        initial_pose: Pose2D | None = None,
    ) -> None:
        self.kinematics = MecanumKinematics(geometry)
        self.limiter = TwistRateLimiter(acceleration_limits)
        self.odometry = MecanumOdometry(self.kinematics, initial_pose)
        self.maximum_wheel_speed_rad_s = float(maximum_wheel_speed_rad_s)
        if not math.isfinite(self.maximum_wheel_speed_rad_s) or self.maximum_wheel_speed_rad_s <= 0.0:
            raise ValueError("maximum_wheel_speed_rad_s must be finite and greater than zero")

    def command(self, target: BodyTwist, dt_s: float) -> PlatformDriveCommand:
        limited = self.limiter.update(target, dt_s)
        requested_wheels = self.kinematics.inverse(limited)
        wheel_speeds, scale = desaturate_wheel_speeds(requested_wheels, self.maximum_wheel_speed_rad_s)
        achieved = self.kinematics.forward(wheel_speeds).twist
        # Rebase the limiter to the achievable command after wheel-speed saturation.
        self.limiter.reset(achieved)
        return PlatformDriveCommand(
            requested_twist=target,
            acceleration_limited_twist=limited,
            achieved_command_twist=achieved,
            wheel_speeds=wheel_speeds,
            wheel_speed_scale=scale,
        )

    def observe(self, measured_wheel_speeds: WheelSpeeds, dt_s: float) -> OdometryReading:
        return self.odometry.update(measured_wheel_speeds, dt_s)

    def reset(self, pose: Pose2D | None = None, twist: BodyTwist | None = None) -> None:
        self.odometry.reset(pose)
        self.limiter.reset(twist)


class DualPlatformMobilityController:
    """Keep front/rear mobility commands aligned and compare their odometry.

    The platforms are assumed to share the same body-frame axes: +X forward,
    +Y left, positive yaw counter-clockwise. Each odometer starts at its own
    local origin, so disagreement compares displacement since reset rather
    than the platforms' distinct physical starting positions.
    """

    def __init__(
        self,
        front_geometry: MecanumGeometry,
        rear_geometry: MecanumGeometry,
        acceleration_limits: TwistAccelerationLimits,
        maximum_wheel_speed_rad_s: float,
    ) -> None:
        self.front = MecanumPlatformController(front_geometry, acceleration_limits, maximum_wheel_speed_rad_s)
        self.rear = MecanumPlatformController(rear_geometry, acceleration_limits, maximum_wheel_speed_rad_s)

    def command(self, target: BodyTwist, dt_s: float) -> DualPlatformDriveCommand:
        front = self.front.command(target, dt_s)
        rear = self.rear.command(target, dt_s)
        twist_error = math.hypot(
            front.achieved_command_twist.vx_m_s - rear.achieved_command_twist.vx_m_s,
            front.achieved_command_twist.vy_m_s - rear.achieved_command_twist.vy_m_s,
        )
        yaw_error = abs(
            front.achieved_command_twist.yaw_rate_rad_s - rear.achieved_command_twist.yaw_rate_rad_s
        )
        return DualPlatformDriveCommand(front, rear, twist_error, yaw_error)

    def observe(
        self,
        front_measured_wheels: WheelSpeeds,
        rear_measured_wheels: WheelSpeeds,
        dt_s: float,
    ) -> DualPlatformOdometry:
        front = self.front.observe(front_measured_wheels, dt_s)
        rear = self.rear.observe(rear_measured_wheels, dt_s)
        displacement_error = math.hypot(
            front.pose.x_m - rear.pose.x_m,
            front.pose.y_m - rear.pose.y_m,
        )
        heading_error = abs(wrap_angle(front.pose.yaw_rad - rear.pose.yaw_rad))
        twist_error = math.hypot(
            front.estimate.twist.vx_m_s - rear.estimate.twist.vx_m_s,
            front.estimate.twist.vy_m_s - rear.estimate.twist.vy_m_s,
        )
        yaw_rate_error = abs(front.estimate.twist.yaw_rate_rad_s - rear.estimate.twist.yaw_rate_rad_s)
        return DualPlatformOdometry(
            front, rear, displacement_error, heading_error, twist_error, yaw_rate_error
        )

    def reset(self) -> None:
        self.front.reset()
        self.rear.reset()
