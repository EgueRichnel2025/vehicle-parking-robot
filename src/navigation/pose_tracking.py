# SPDX-License-Identifier: Apache-2.0
"""Holonomic planar pose tracking for simulation and control integration."""
from __future__ import annotations

from dataclasses import dataclass
import math

from src.mobility import BodyTwist, Pose2D, wrap_angle


@dataclass(frozen=True, slots=True)
class PoseTrackingLimits:
    maximum_linear_speed_m_s: float = 0.25
    maximum_yaw_rate_rad_s: float = 0.35
    position_tolerance_m: float = 0.015
    heading_tolerance_rad: float = math.radians(2.0)
    settling_linear_speed_m_s: float = 0.015
    settling_yaw_rate_rad_s: float = 0.02

    def __post_init__(self) -> None:
        for name in ("maximum_linear_speed_m_s", "maximum_yaw_rate_rad_s",
                     "position_tolerance_m", "heading_tolerance_rad",
                     "settling_linear_speed_m_s", "settling_yaw_rate_rad_s"):
            value = float(getattr(self, name))
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(f"{name} must be finite and greater than zero")
            object.__setattr__(self, name, value)


@dataclass(frozen=True, slots=True)
class PoseTrackingResult:
    command: BodyTwist
    position_error_m: float
    heading_error_rad: float
    reached: bool


class MecanumPoseController:
    """Proportional world-pose feedback converted into bounded body velocity."""

    def __init__(self, limits: PoseTrackingLimits = PoseTrackingLimits(),
                 position_gain_s: float = 1.2, heading_gain_s: float = 1.5) -> None:
        self.limits = limits
        self.position_gain_s = self._positive(position_gain_s, "position_gain_s")
        self.heading_gain_s = self._positive(heading_gain_s, "heading_gain_s")

    @staticmethod
    def _positive(value: float, name: str) -> float:
        result = float(value)
        if not math.isfinite(result) or result <= 0.0:
            raise ValueError(f"{name} must be finite and greater than zero")
        return result

    def update(self, current: Pose2D, target: Pose2D,
               current_twist: BodyTwist | None = None) -> PoseTrackingResult:
        dx = target.x_m - current.x_m
        dy = target.y_m - current.y_m
        distance = math.hypot(dx, dy)
        heading_error = wrap_angle(target.yaw_rad - current.yaw_rad)
        if distance <= self.limits.position_tolerance_m and abs(heading_error) <= self.limits.heading_tolerance_rad:
            velocity = current_twist or BodyTwist()
            settled = (math.hypot(velocity.vx_m_s, velocity.vy_m_s)
                       <= self.limits.settling_linear_speed_m_s
                       and abs(velocity.yaw_rate_rad_s)
                       <= self.limits.settling_yaw_rate_rad_s)
            # Hold zero while the platforms physically settle inside the pose deadband.
            return PoseTrackingResult(BodyTwist(), distance, heading_error, settled)

        # Convert world-frame proportional correction into the current body frame.
        vx_world = self.position_gain_s * dx
        vy_world = self.position_gain_s * dy
        vx_body = math.cos(current.yaw_rad) * vx_world + math.sin(current.yaw_rad) * vy_world
        vy_body = -math.sin(current.yaw_rad) * vx_world + math.cos(current.yaw_rad) * vy_world
        speed = math.hypot(vx_body, vy_body)
        if speed > self.limits.maximum_linear_speed_m_s:
            scale = self.limits.maximum_linear_speed_m_s / speed
            vx_body *= scale
            vy_body *= scale
        yaw_rate = max(-self.limits.maximum_yaw_rate_rad_s,
                       min(self.limits.maximum_yaw_rate_rad_s, self.heading_gain_s * heading_error))
        return PoseTrackingResult(BodyTwist(vx_body, vy_body, yaw_rate), distance, heading_error, False)
