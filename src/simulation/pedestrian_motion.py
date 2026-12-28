# SPDX-License-Identifier: Apache-2.0
"""Deterministic kinematic pedestrian placeholders for protected-sidewalk scenes.

These trajectories animate whole pedestrian placeholders. They do not model
articulated gait, human biomechanics, pedestrian intent, or collision response.
"""
from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True, slots=True)
class PedestrianRoute:
    pedestrian_id: str
    x_start_m: float
    x_end_m: float
    y_center_m: float
    yaw_rad: float
    cycle_period_s: float = 10.0
    phase_rad: float = 0.0
    sidewalk_y_min_m: float = 6.73
    sidewalk_y_max_m: float = 8.37
    body_clearance_radius_m: float = 0.20
    maximum_speed_m_s: float = 0.80

    def __post_init__(self) -> None:
        if not isinstance(self.pedestrian_id, str) or not self.pedestrian_id.strip():
            raise ValueError("pedestrian_id must be a non-empty string")
        object.__setattr__(self, "pedestrian_id", self.pedestrian_id.strip())
        for name in (
            "x_start_m", "x_end_m", "y_center_m", "yaw_rad", "phase_rad",
            "sidewalk_y_min_m", "sidewalk_y_max_m", "body_clearance_radius_m",
            "maximum_speed_m_s",
        ):
            value = float(getattr(self, name))
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
            object.__setattr__(self, name, value)
        period = float(self.cycle_period_s)
        if not math.isfinite(period) or period <= 0.0:
            raise ValueError("cycle_period_s must be finite and positive")
        object.__setattr__(self, "cycle_period_s", period)
        if self.sidewalk_y_min_m >= self.sidewalk_y_max_m:
            raise ValueError("sidewalk bounds must be ordered")
        if self.body_clearance_radius_m <= 0.0:
            raise ValueError("body_clearance_radius_m must be positive")
        if self.maximum_speed_m_s <= 0.0:
            raise ValueError("maximum_speed_m_s must be positive")
        if not self.sidewalk_y_min_m + self.body_clearance_radius_m <= self.y_center_m <= \
                self.sidewalk_y_max_m - self.body_clearance_radius_m:
            raise ValueError("pedestrian body footprint must remain inside the protected sidewalk")
        peak_speed = abs(self.x_end_m - self.x_start_m) * math.pi / self.cycle_period_s
        if peak_speed > self.maximum_speed_m_s + 1e-12:
            raise ValueError("route exceeds configured maximum pedestrian speed")


@dataclass(frozen=True, slots=True)
class PedestrianMotionState:
    pedestrian_id: str
    time_s: float
    x_m: float
    y_m: float
    z_m: float
    yaw_rad: float
    vx_m_s: float
    vy_m_s: float
    speed_m_s: float
    sidewalk_clearance_m: float


def pedestrian_motion_state(route: PedestrianRoute, time_s: float) -> PedestrianMotionState:
    """Evaluate a smooth out-and-back sidewalk trajectory without articulated gait."""
    t = float(time_s)
    if not math.isfinite(t) or t < 0.0:
        raise ValueError("time_s must be finite and nonnegative")
    omega = 2.0 * math.pi / route.cycle_period_s
    phase = omega * t + route.phase_rad
    half_span = 0.5 * (route.x_end_m - route.x_start_m)
    midpoint = 0.5 * (route.x_start_m + route.x_end_m)
    x = midpoint - half_span * math.cos(phase)
    vx = half_span * omega * math.sin(phase)
    # Small vertical bob and heading sway make the placeholder motion visible;
    # they are presentation-only and are not a biomechanical gait model.
    z = 0.006 * (1.0 - math.cos(2.0 * phase))
    yaw = route.yaw_rad + 0.025 * math.sin(phase)
    lateral_half_clearance = min(
        route.y_center_m - route.sidewalk_y_min_m,
        route.sidewalk_y_max_m - route.y_center_m,
    ) - route.body_clearance_radius_m
    if lateral_half_clearance < -1e-12:
        raise RuntimeError("route body footprint left the protected sidewalk")
    return PedestrianMotionState(
        route.pedestrian_id, t, x, route.y_center_m, z, yaw,
        vx, 0.0, abs(vx), max(0.0, lateral_half_clearance),
    )


def sample_pedestrian_route(route: PedestrianRoute, sample_period_s: float,
                            duration_s: float) -> tuple[PedestrianMotionState, ...]:
    """Sample a closed interval [0, duration] with a deterministic fixed period."""
    dt = float(sample_period_s)
    duration = float(duration_s)
    if not math.isfinite(dt) or dt <= 0.0:
        raise ValueError("sample_period_s must be finite and positive")
    if not math.isfinite(duration) or duration < 0.0:
        raise ValueError("duration_s must be finite and nonnegative")
    count = int(math.floor(duration / dt + 1e-12))
    times = [index * dt for index in range(count + 1)]
    if not math.isclose(times[-1], duration, rel_tol=0.0, abs_tol=1e-10):
        times.append(duration)
    return tuple(pedestrian_motion_state(route, time_s) for time_s in times)


def pedestrian_gait_angles(
    time_s: float,
    speed_m_s: float,
    direction_sign: int = 1,
    cadence_hz: float = 1.6,
    maximum_leg_swing_rad: float = 0.35,
    maximum_arm_swing_rad: float = 0.20,
    full_swing_speed_m_s: float = 0.18,
) -> dict[str, float]:
    """Return a simple alternating limb-swing pose for visual animation only.

    The amplitudes scale linearly from zero speed to ``full_swing_speed_m_s``.
    ``direction_sign`` reverses the gait phase when the pedestrian reverses.
    This is not a biomechanical gait, foot-placement, or contact model.
    """
    time = float(time_s)
    speed = float(speed_m_s)
    cadence = float(cadence_hz)
    leg_amplitude = float(maximum_leg_swing_rad)
    arm_amplitude = float(maximum_arm_swing_rad)
    full_speed = float(full_swing_speed_m_s)
    if not math.isfinite(time) or time < 0.0:
        raise ValueError("time_s must be finite and nonnegative")
    if not math.isfinite(speed) or speed < 0.0:
        raise ValueError("speed_m_s must be finite and nonnegative")
    if direction_sign not in (-1, 1):
        raise ValueError("direction_sign must be -1 or +1")
    if not math.isfinite(cadence) or cadence <= 0.0:
        raise ValueError("cadence_hz must be finite and positive")
    if not math.isfinite(leg_amplitude) or not 0.0 <= leg_amplitude <= math.pi / 2.0:
        raise ValueError("maximum_leg_swing_rad must be in [0, pi/2]")
    if not math.isfinite(arm_amplitude) or not 0.0 <= arm_amplitude <= math.pi / 2.0:
        raise ValueError("maximum_arm_swing_rad must be in [0, pi/2]")
    if not math.isfinite(full_speed) or full_speed <= 0.0:
        raise ValueError("full_swing_speed_m_s must be finite and positive")
    scale = min(1.0, speed / full_speed)
    phase = 2.0 * math.pi * cadence * time * direction_sign
    result: dict[str, float] = {}
    for side in (-1, 1):
        limb_phase = phase + (math.pi if side < 0 else 0.0)
        leg_swing = leg_amplitude * scale * math.sin(limb_phase)
        arm_swing = -arm_amplitude * scale * math.sin(limb_phase)
        result[f"leg_{side}"] = leg_swing
        result[f"arm_{side}"] = arm_swing
    return result
