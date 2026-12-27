# SPDX-License-Identifier: Apache-2.0
"""Acceleration and yaw-acceleration limiting for planar velocity commands."""
from __future__ import annotations

from dataclasses import dataclass
import math

from .mecanum_kinematics import BodyTwist


def _positive(value: float, name: str) -> float:
    result = float(value)
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be finite and greater than zero")
    return result


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True, slots=True)
class TwistAccelerationLimits:
    """Body-frame linear acceleration magnitude and yaw acceleration bounds."""

    max_linear_accel_m_s2: float
    max_yaw_accel_rad_s2: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "max_linear_accel_m_s2", _positive(self.max_linear_accel_m_s2, "max_linear_accel_m_s2"))
        object.__setattr__(self, "max_yaw_accel_rad_s2", _positive(self.max_yaw_accel_rad_s2, "max_yaw_accel_rad_s2"))


class TwistRateLimiter:
    """Slew a body-twist command without exceeding configured acceleration.

    The translational delta is limited by its 2-D Euclidean norm, so diagonal
    commands cannot exceed the configured acceleration by changing both axes
    independently. Yaw acceleration is limited separately.
    """

    def __init__(self, limits: TwistAccelerationLimits, initial: BodyTwist | None = None) -> None:
        self.limits = limits
        self._current = initial or BodyTwist()

    @property
    def current(self) -> BodyTwist:
        return self._current

    def reset(self, twist: BodyTwist | None = None) -> None:
        self._current = twist or BodyTwist()

    def update(self, target: BodyTwist, dt_s: float) -> BodyTwist:
        dt = _positive(dt_s, "dt_s")
        dx = target.vx_m_s - self._current.vx_m_s
        dy = target.vy_m_s - self._current.vy_m_s
        delta_norm = math.hypot(dx, dy)
        max_delta = self.limits.max_linear_accel_m_s2 * dt
        if delta_norm > max_delta:
            scale = max_delta / delta_norm
            dx *= scale
            dy *= scale

        yaw_delta = target.yaw_rate_rad_s - self._current.yaw_rate_rad_s
        max_yaw_delta = self.limits.max_yaw_accel_rad_s2 * dt
        yaw_delta = max(-max_yaw_delta, min(max_yaw_delta, yaw_delta))

        self._current = BodyTwist(
            self._current.vx_m_s + dx,
            self._current.vy_m_s + dy,
            self._current.yaw_rate_rad_s + yaw_delta,
        )
        return self._current
