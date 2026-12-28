# SPDX-License-Identifier: Apache-2.0
"""Planar oriented-rectangle geometry for low-speed parking envelope audits."""
from __future__ import annotations

from dataclasses import dataclass
import math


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


@dataclass(frozen=True, slots=True)
class OrientedRectangle2D:
    """Rectangle pose and full dimensions in the world plane; yaw is CCW."""

    x_m: float
    y_m: float
    yaw_rad: float
    length_m: float
    width_m: float
    object_id: str = "rectangle"

    def __post_init__(self) -> None:
        for name in ("x_m", "y_m", "yaw_rad"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))
        object.__setattr__(self, "length_m", _positive(self.length_m, "length_m"))
        object.__setattr__(self, "width_m", _positive(self.width_m, "width_m"))
        if not isinstance(self.object_id, str) or not self.object_id.strip():
            raise ValueError("object_id must be a non-empty string")
        object.__setattr__(self, "object_id", self.object_id.strip())

    @property
    def half_length_m(self) -> float:
        return self.length_m / 2.0

    @property
    def half_width_m(self) -> float:
        return self.width_m / 2.0

    def corners_world_m(self) -> tuple[tuple[float, float], ...]:
        """Return four counter-clockwise corners, starting at local front-left."""
        c, s = math.cos(self.yaw_rad), math.sin(self.yaw_rad)
        local = (
            (self.half_length_m, self.half_width_m),
            (-self.half_length_m, self.half_width_m),
            (-self.half_length_m, -self.half_width_m),
            (self.half_length_m, -self.half_width_m),
        )
        return tuple(
            (self.x_m + c * x - s * y, self.y_m + s * x + c * y)
            for x, y in local
        )


def separating_axis_margin_m(first: OrientedRectangle2D,
                             second: OrientedRectangle2D) -> float:
    """Return the largest signed separating-axis projection gap.

    Positive values certify separation along at least one rectangle face axis;
    zero means touching and negative values indicate overlap. This is a SAT
    projection margin, not an exact Euclidean distance between polygon edges.
    """
    a = first.corners_world_m()
    b = second.corners_world_m()
    axes = (
        (math.cos(first.yaw_rad), math.sin(first.yaw_rad)),
        (-math.sin(first.yaw_rad), math.cos(first.yaw_rad)),
        (math.cos(second.yaw_rad), math.sin(second.yaw_rad)),
        (-math.sin(second.yaw_rad), math.cos(second.yaw_rad)),
    )
    gaps = []
    for axis_x, axis_y in axes:
        projection_a = [x * axis_x + y * axis_y for x, y in a]
        projection_b = [x * axis_x + y * axis_y for x, y in b]
        gap = max(
            min(projection_b) - max(projection_a),
            min(projection_a) - max(projection_b),
        )
        gaps.append(gap)
    return max(gaps)


def rectangles_overlap(first: OrientedRectangle2D,
                        second: OrientedRectangle2D,
                        tolerance_m: float = 0.0) -> bool:
    """Return whether OBBs overlap or are closer than the requested SAT margin."""
    tolerance = _finite(tolerance_m, "tolerance_m")
    if tolerance < 0.0:
        raise ValueError("tolerance_m must be nonnegative")
    return separating_axis_margin_m(first, second) <= tolerance
