# SPDX-License-Identifier: Apache-2.0
"""Planar inverse and forward kinematics for a four-wheel Mecanum platform.

This is a reference model for simulation and software integration. The default
wheel signs describe a conventional 45-degree X-roller arrangement; they are
not yet a verified motor-polarity map for the current CAD packaging study.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping

from .layout import DEFAULT_ROLLER_HANDS, WHEEL_ORDER, WHEEL_POSITION_SIGNS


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


@dataclass(frozen=True, slots=True)
class BodyTwist:
    """Desired planar body velocity in the robot frame (x forward, y left)."""

    vx_m_s: float = 0.0
    vy_m_s: float = 0.0
    yaw_rate_rad_s: float = 0.0

    def __post_init__(self) -> None:
        for name in ("vx_m_s", "vy_m_s", "yaw_rate_rad_s"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))


@dataclass(frozen=True, slots=True)
class WheelSpeeds:
    """Signed wheel angular speeds in rad/s, in ``WHEEL_ORDER``."""

    front_left_rad_s: float
    front_right_rad_s: float
    rear_left_rad_s: float
    rear_right_rad_s: float

    def __post_init__(self) -> None:
        for name in WHEEL_ORDER:
            field_name = f"{name}_rad_s"
            object.__setattr__(self, field_name, _finite(getattr(self, field_name), field_name))

    def as_dict(self) -> dict[str, float]:
        return {name: getattr(self, f"{name}_rad_s") for name in WHEEL_ORDER}

    @classmethod
    def from_mapping(cls, values: Mapping[str, float]) -> "WheelSpeeds":
        missing = [name for name in WHEEL_ORDER if name not in values]
        if missing:
            raise ValueError(f"missing wheel speeds: {', '.join(missing)}")
        return cls(**{f"{name}_rad_s": values[name] for name in WHEEL_ORDER})


@dataclass(frozen=True, slots=True)
class KinematicEstimate:
    """Body twist reconstructed from wheel speeds and its wheel residuals."""

    twist: BodyTwist
    residuals_m_s: Mapping[str, float]
    rms_residual_m_s: float


@dataclass(frozen=True, slots=True)
class MecanumGeometry:
    """Four-wheel rectangular layout; dimensions are measured from body centre."""

    wheel_radius_m: float
    half_length_m: float
    half_width_m: float
    roller_angle_deg: float = 45.0
    roller_hands: tuple[int, int, int, int] = DEFAULT_ROLLER_HANDS

    def __post_init__(self) -> None:
        for name in ("wheel_radius_m", "half_length_m", "half_width_m"):
            object.__setattr__(self, name, _positive(getattr(self, name), name))
        angle = _finite(self.roller_angle_deg, "roller_angle_deg")
        if not math.isclose(angle, 45.0, abs_tol=1e-9):
            raise ValueError("this kinematic model currently supports 45-degree rollers only")
        object.__setattr__(self, "roller_angle_deg", angle)
        hands = tuple(self.roller_hands)
        if len(hands) != 4 or any(type(hand) is not int or hand not in (-1, +1) for hand in hands):
            raise ValueError("roller_hands must contain four +1/-1 integer signs")
        object.__setattr__(self, "roller_hands", hands)

    @property
    def yaw_lever_m(self) -> float:
        """Maximum yaw lever implied by this roller-hand pattern and wheel layout."""
        return max(
            abs(
                y_sign * self.half_width_m
                + hand * x_sign * self.half_length_m
            )
            for (x_sign, y_sign), hand in zip(
                WHEEL_POSITION_SIGNS.values(), self.roller_hands, strict=True
            )
        )


class MecanumKinematics:
    """Translate between body twist and the four wheel angular velocities."""

    def __init__(self, geometry: MecanumGeometry) -> None:
        self.geometry = geometry
        self._rows = tuple(
            (
                1.0,
                -float(hand),
                -(
                    y_sign * geometry.half_width_m
                    + hand * x_sign * geometry.half_length_m
                ),
            )
            for (x_sign, y_sign), hand in zip(
                WHEEL_POSITION_SIGNS.values(), geometry.roller_hands, strict=True
            )
        )

    def inverse(self, twist: BodyTwist) -> WheelSpeeds:
        """Compute wheel angular velocities for a requested body-frame twist."""
        radius = self.geometry.wheel_radius_m
        components = (twist.vx_m_s, twist.vy_m_s, twist.yaw_rate_rad_s)
        values = [sum(a * b for a, b in zip(row, components, strict=True)) / radius for row in self._rows]
        return WheelSpeeds(*values)

    def forward(self, wheel_speeds: WheelSpeeds) -> KinematicEstimate:
        """Estimate body twist by least squares from four signed wheel speeds."""
        radius = self.geometry.wheel_radius_m
        measured = [value * radius for value in wheel_speeds.as_dict().values()]
        # Solve (A^T A)x = A^T b. The symmetric four-wheel sign matrix is
        # full-rank for positive half-length and half-width.
        normal = [[0.0] * 3 for _ in range(3)]
        rhs = [0.0] * 3
        for row, speed in zip(self._rows, measured, strict=True):
            for i in range(3):
                rhs[i] += row[i] * speed
                for j in range(3):
                    normal[i][j] += row[i] * row[j]
        vx, vy, yaw_rate = _solve_3x3(normal, rhs)
        twist = BodyTwist(vx, vy, yaw_rate)
        predicted = self.inverse(twist).as_dict()
        residuals = {
            name: (predicted[name] - wheel_speeds.as_dict()[name]) * radius
            for name in WHEEL_ORDER
        }
        rms = math.sqrt(sum(value * value for value in residuals.values()) / len(residuals))
        return KinematicEstimate(twist, residuals, rms)


def _solve_3x3(matrix: list[list[float]], rhs: list[float]) -> tuple[float, float, float]:
    """Small pivoted Gaussian elimination without a NumPy runtime dependency."""
    augmented = [list(map(float, row)) + [float(value)] for row, value in zip(matrix, rhs, strict=True)]
    for column in range(3):
        pivot = max(range(column, 3), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            raise ValueError("wheel layout does not provide a full-rank planar solution")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        divisor = augmented[column][column]
        augmented[column] = [value / divisor for value in augmented[column]]
        for row in range(3):
            if row == column:
                continue
            factor = augmented[row][column]
            augmented[row] = [
                augmented[row][index] - factor * augmented[column][index]
                for index in range(4)
            ]
    return tuple(augmented[index][3] for index in range(3))  # type: ignore[return-value]


def desaturate_wheel_speeds(
    wheel_speeds: WheelSpeeds,
    maximum_speed_rad_s: float,
) -> tuple[WheelSpeeds, float]:
    """Scale all wheel commands uniformly to respect a common speed limit.

    Returns ``(scaled_speeds, scale_factor)``. Uniform scaling preserves the
    commanded translation/rotation ratio; it does not impose acceleration,
    torque, braking or traction limits.
    """
    limit = _positive(maximum_speed_rad_s, "maximum_speed_rad_s")
    values = wheel_speeds.as_dict()
    peak = max(abs(value) for value in values.values())
    scale = min(1.0, limit / peak) if peak > 0.0 else 1.0
    scaled = WheelSpeeds.from_mapping({name: value * scale for name, value in values.items()})
    return scaled, scale
