# SPDX-License-Identifier: Apache-2.0
"""Time-parameterized, low-speed planar parking paths using quintic segments.

The module defines kinematic reference paths only. It does not model steering,
vehicle dynamics, tyre forces, suspension, localization, or feedback tracking.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TypeAlias


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _positive(value: float, name: str) -> float:
    result = _finite(value, name)
    if result <= 0.0:
        raise ValueError(f"{name} must be positive")
    return result


def wrap_angle(angle_rad: float) -> float:
    return (angle_rad + math.pi) % (2.0 * math.pi) - math.pi


def quintic_blend(u: float) -> float:
    """C2 smooth interpolation 0→1 with zero endpoint velocity/acceleration."""
    value = min(1.0, max(0.0, _finite(u, "u")))
    return value**3 * (10.0 + value * (-15.0 + 6.0 * value))


def quintic_blend_rate(u: float) -> float:
    """Derivative of ``quintic_blend`` with respect to normalized time."""
    value = min(1.0, max(0.0, _finite(u, "u")))
    return 30.0 * value**2 * (1.0 - value)**2


def quintic_segment_duration(distance_m: float, maximum_speed_m_s: float) -> float:
    """Minimum duration giving the requested upper bound for a quintic segment."""
    distance = _positive(distance_m, "distance_m")
    speed = _positive(maximum_speed_m_s, "maximum_speed_m_s")
    return 1.875 * distance / speed


@dataclass(frozen=True, slots=True)
class PathReference:
    time_s: float
    segment_id: str
    x_m: float
    y_m: float
    yaw_rad: float
    speed_m_s: float
    yaw_rate_rad_s: float
    curvature_inv_m: float
    normalized_progress: float


@dataclass(frozen=True, slots=True)
class SlowParkingLine:
    segment_id: str
    start_x_m: float
    start_y_m: float
    end_x_m: float
    end_y_m: float
    yaw_rad: float
    maximum_speed_m_s: float
    heading_tolerance_rad: float = 1e-6

    def __post_init__(self) -> None:
        if not isinstance(self.segment_id, str) or not self.segment_id.strip():
            raise ValueError("segment_id must be a non-empty string")
        object.__setattr__(self, "segment_id", self.segment_id.strip())
        for name in ("start_x_m", "start_y_m", "end_x_m", "end_y_m", "yaw_rad"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))
        speed = _positive(self.maximum_speed_m_s, "maximum_speed_m_s")
        object.__setattr__(self, "maximum_speed_m_s", speed)
        tolerance = _positive(self.heading_tolerance_rad, "heading_tolerance_rad")
        object.__setattr__(self, "heading_tolerance_rad", tolerance)
        dx, dy = self.end_x_m - self.start_x_m, self.end_y_m - self.start_y_m
        length = math.hypot(dx, dy)
        if length <= 1e-9:
            raise ValueError("line segment must have non-zero length")
        travel_heading = math.atan2(dy, dx)
        if abs(wrap_angle(travel_heading - self.yaw_rad)) > tolerance:
            raise ValueError("line yaw_rad must point from the start to the end")

    @property
    def length_m(self) -> float:
        return math.hypot(self.end_x_m - self.start_x_m,
                          self.end_y_m - self.start_y_m)

    @property
    def duration_s(self) -> float:
        return quintic_segment_duration(self.length_m, self.maximum_speed_m_s)

    @property
    def start_pose(self) -> tuple[float, float, float]:
        return self.start_x_m, self.start_y_m, self.yaw_rad

    @property
    def end_pose(self) -> tuple[float, float, float]:
        return self.end_x_m, self.end_y_m, self.yaw_rad

    def evaluate(self, time_s: float, absolute_time_s: float = 0.0) -> PathReference:
        local = min(self.duration_s, max(0.0, _finite(time_s, "time_s")))
        if math.isclose(local, 0.0, rel_tol=0.0, abs_tol=1e-12):
            local = 0.0
        elif math.isclose(local, self.duration_s, rel_tol=0.0, abs_tol=1e-12):
            local = self.duration_s
        u = local / self.duration_s
        blend = quintic_blend(u)
        blend_rate = quintic_blend_rate(u) / self.duration_s
        dx, dy = self.end_x_m - self.start_x_m, self.end_y_m - self.start_y_m
        speed = self.length_m * blend_rate
        return PathReference(
            absolute_time_s + local,
            self.segment_id,
            self.start_x_m + blend * dx,
            self.start_y_m + blend * dy,
            self.yaw_rad,
            speed,
            0.0,
            0.0,
            blend,
        )


@dataclass(frozen=True, slots=True)
class SlowParkingArc:
    segment_id: str
    center_x_m: float
    center_y_m: float
    radius_m: float
    start_angle_rad: float
    sweep_angle_rad: float
    maximum_speed_m_s: float
    angular_tolerance_rad: float = 1e-6

    def __post_init__(self) -> None:
        if not isinstance(self.segment_id, str) or not self.segment_id.strip():
            raise ValueError("segment_id must be a non-empty string")
        object.__setattr__(self, "segment_id", self.segment_id.strip())
        for name in ("center_x_m", "center_y_m", "start_angle_rad", "sweep_angle_rad"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))
        object.__setattr__(self, "radius_m", _positive(self.radius_m, "radius_m"))
        object.__setattr__(self, "maximum_speed_m_s", _positive(
            self.maximum_speed_m_s, "maximum_speed_m_s"
        ))
        tolerance = _positive(self.angular_tolerance_rad, "angular_tolerance_rad")
        object.__setattr__(self, "angular_tolerance_rad", tolerance)
        if abs(self.sweep_angle_rad) <= 1e-9 or abs(self.sweep_angle_rad) > 2.0 * math.pi + tolerance:
            raise ValueError("sweep_angle_rad must be non-zero and no greater than 2*pi")

    @property
    def length_m(self) -> float:
        return self.radius_m * abs(self.sweep_angle_rad)

    @property
    def duration_s(self) -> float:
        return quintic_segment_duration(self.length_m, self.maximum_speed_m_s)

    @property
    def direction_sign(self) -> int:
        return 1 if self.sweep_angle_rad > 0.0 else -1

    @property
    def start_pose(self) -> tuple[float, float, float]:
        theta = self.start_angle_rad
        return (
            self.center_x_m + self.radius_m * math.cos(theta),
            self.center_y_m + self.radius_m * math.sin(theta),
            theta + self.direction_sign * math.pi / 2.0,
        )

    @property
    def end_pose(self) -> tuple[float, float, float]:
        theta = self.start_angle_rad + self.sweep_angle_rad
        return (
            self.center_x_m + self.radius_m * math.cos(theta),
            self.center_y_m + self.radius_m * math.sin(theta),
            theta + self.direction_sign * math.pi / 2.0,
        )

    def evaluate(self, time_s: float, absolute_time_s: float = 0.0) -> PathReference:
        local = min(self.duration_s, max(0.0, _finite(time_s, "time_s")))
        if math.isclose(local, 0.0, rel_tol=0.0, abs_tol=1e-12):
            local = 0.0
        elif math.isclose(local, self.duration_s, rel_tol=0.0, abs_tol=1e-12):
            local = self.duration_s
        u = local / self.duration_s
        blend = quintic_blend(u)
        blend_rate = quintic_blend_rate(u) / self.duration_s
        theta = self.start_angle_rad + self.sweep_angle_rad * blend
        speed = self.length_m * blend_rate
        yaw = theta + self.direction_sign * math.pi / 2.0
        yaw_rate = self.sweep_angle_rad * blend_rate
        return PathReference(
            absolute_time_s + local,
            self.segment_id,
            self.center_x_m + self.radius_m * math.cos(theta),
            self.center_y_m + self.radius_m * math.sin(theta),
            yaw,
            speed,
            yaw_rate,
            self.direction_sign / self.radius_m,
            blend,
        )


SlowParkingSegment: TypeAlias = SlowParkingLine | SlowParkingArc


@dataclass(frozen=True, slots=True)
class SlowParkingPath:
    segments: tuple[SlowParkingSegment, ...]
    continuity_tolerance_m: float = 1e-6
    continuity_tolerance_rad: float = 1e-6

    def __post_init__(self) -> None:
        if not self.segments:
            raise ValueError("parking path must contain at least one segment")
        for name in ("continuity_tolerance_m", "continuity_tolerance_rad"):
            object.__setattr__(self, name, _positive(getattr(self, name), name))
        ids = [segment.segment_id for segment in self.segments]
        if len(ids) != len(set(ids)):
            raise ValueError("segment_id values must be unique")
        for index, (left, right) in enumerate(zip(self.segments, self.segments[1:])):
            lx, ly, lyaw = left.end_pose
            rx, ry, ryaw = right.start_pose
            gap = math.hypot(rx - lx, ry - ly)
            yaw_gap = abs(wrap_angle(ryaw - lyaw))
            if gap > self.continuity_tolerance_m:
                raise ValueError(f"segments {index} and {index + 1} have a position discontinuity")
            if yaw_gap > self.continuity_tolerance_rad:
                raise ValueError(f"segments {index} and {index + 1} have a heading discontinuity")

    @property
    def duration_s(self) -> float:
        return sum(segment.duration_s for segment in self.segments)

    @property
    def start_pose(self) -> tuple[float, float, float]:
        return self.segments[0].start_pose

    @property
    def end_pose(self) -> tuple[float, float, float]:
        return self.segments[-1].end_pose

    def evaluate(self, time_s: float) -> PathReference:
        time = _finite(time_s, "time_s")
        if time < 0.0:
            raise ValueError("time_s must be nonnegative")
        elapsed = 0.0
        for index, segment in enumerate(self.segments):
            end = elapsed + segment.duration_s
            if time <= end or index == len(self.segments) - 1:
                return segment.evaluate(min(segment.duration_s, time - elapsed), elapsed)
            elapsed = end
        raise RuntimeError("unreachable path evaluation state")

    def sample(self, sample_period_s: float) -> tuple[PathReference, ...]:
        period = _positive(sample_period_s, "sample_period_s")
        count = int(math.floor(self.duration_s / period + 1e-12))
        times = [index * period for index in range(count + 1)]
        if not math.isclose(times[-1], self.duration_s, rel_tol=0.0, abs_tol=1e-10):
            times.append(self.duration_s)
        return tuple(self.evaluate(time) for time in times)
