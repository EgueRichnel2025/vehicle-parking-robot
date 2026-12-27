# SPDX-License-Identifier: Apache-2.0
"""Planar Mecanum wheel odometry using exact constant-twist SE(2) integration."""
from __future__ import annotations

from dataclasses import dataclass
import math

from .mecanum_kinematics import KinematicEstimate, MecanumKinematics, WheelSpeeds


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _positive(value: float, name: str) -> float:
    result = _finite(value, name)
    if result <= 0.0:
        raise ValueError(f"{name} must be greater than zero")
    return result


def wrap_angle(angle_rad: float) -> float:
    """Wrap an angle to [-pi, pi)."""
    return (float(angle_rad) + math.pi) % (2.0 * math.pi) - math.pi


@dataclass(frozen=True, slots=True)
class Pose2D:
    """World-frame planar pose; yaw is counter-clockwise from world +X."""

    x_m: float = 0.0
    y_m: float = 0.0
    yaw_rad: float = 0.0

    def __post_init__(self) -> None:
        for name in ("x_m", "y_m", "yaw_rad"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))
        object.__setattr__(self, "yaw_rad", wrap_angle(self.yaw_rad))


@dataclass(frozen=True, slots=True)
class OdometryReading:
    estimate: KinematicEstimate
    pose: Pose2D
    dt_s: float


class MecanumOdometry:
    """Integrate wheel-derived body twists into a world-frame pose estimate.

    The body twist is treated as constant over each update interval and is
    integrated with the SE(2) exponential map. This avoids the heading error
    caused by simply multiplying body velocities by ``dt`` during a turn.
    """

    def __init__(self, kinematics: MecanumKinematics, initial_pose: Pose2D | None = None) -> None:
        self.kinematics = kinematics
        self._pose = initial_pose or Pose2D()

    @property
    def pose(self) -> Pose2D:
        return self._pose

    def reset(self, pose: Pose2D | None = None) -> None:
        self._pose = pose or Pose2D()

    def update(self, wheel_speeds: WheelSpeeds, dt_s: float) -> OdometryReading:
        dt = _positive(dt_s, "dt_s")
        estimate = self.kinematics.forward(wheel_speeds)
        twist = estimate.twist
        yaw_delta = twist.yaw_rate_rad_s * dt

        if abs(twist.yaw_rate_rad_s) < 1e-9:
            dx_body = twist.vx_m_s * dt
            dy_body = twist.vy_m_s * dt
        else:
            sin_delta = math.sin(yaw_delta)
            one_minus_cos = 1.0 - math.cos(yaw_delta)
            omega = twist.yaw_rate_rad_s
            dx_body = (sin_delta * twist.vx_m_s - one_minus_cos * twist.vy_m_s) / omega
            dy_body = (one_minus_cos * twist.vx_m_s + sin_delta * twist.vy_m_s) / omega

        heading = self._pose.yaw_rad
        dx_world = math.cos(heading) * dx_body - math.sin(heading) * dy_body
        dy_world = math.sin(heading) * dx_body + math.cos(heading) * dy_body
        self._pose = Pose2D(
            x_m=self._pose.x_m + dx_world,
            y_m=self._pose.y_m + dy_world,
            yaw_rad=self._pose.yaw_rad + yaw_delta,
        )
        return OdometryReading(estimate=estimate, pose=self._pose, dt_s=dt)
