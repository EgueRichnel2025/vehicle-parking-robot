# SPDX-License-Identifier: Apache-2.0
"""Eight-wheel Mecanum wrench allocation and traction screening.

The wheel effort allocation is the minimum-norm solution dual to the current
45-degree Mecanum kinematic matrix. It allocates a requested planar wrench to
the two four-wheel platforms, including their longitudinal separation.

The resulting longitudinal/lateral values are generalized-force projections.
They are useful for first-pass wheel loading and torque sensitivity, but are
not a resolved roller-contact force model. Friction values remain assumptions.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ..mobility import (
    COMPACT_V2_MECANUM_HALF_LENGTH_M,
    COMPACT_V2_MECANUM_HALF_WIDTH_M,
    COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M,
    MecanumGeometry,
)
from ..mobility.layout import WHEEL_ORDER, WHEEL_POSITION_SIGNS
from .vehicle_support import VehicleAcceleration, VehicleLoadCase, VehicleSupportResult


def _finite(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _solve_3x3(matrix: list[list[float]], rhs: list[float]) -> tuple[float, float, float]:
    augmented = [
        list(map(float, row)) + [float(value)]
        for row, value in zip(matrix, rhs, strict=True)
    ]
    for column in range(3):
        pivot = max(range(column, 3), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            raise ValueError("combined Mecanum wheel geometry cannot span a planar wrench")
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


@dataclass(frozen=True, slots=True)
class MecanumTractionConfig:
    effective_mu_longitudinal: float = 0.55
    effective_mu_lateral: float = 0.35
    wheels_per_platform: int = 4
    platform_geometry: MecanumGeometry = MecanumGeometry(
        COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M,
        COMPACT_V2_MECANUM_HALF_LENGTH_M,
        COMPACT_V2_MECANUM_HALF_WIDTH_M,
    )
    max_wheel_output_torque_nm: float | None = None

    def __post_init__(self) -> None:
        for name in ("effective_mu_longitudinal", "effective_mu_lateral"):
            value = _finite(name, getattr(self, name))
            if not 0.0 < value <= 2.0:
                raise ValueError(f"{name} must be in (0, 2]")
            object.__setattr__(self, name, value)
        if (isinstance(self.wheels_per_platform, bool)
                or not isinstance(self.wheels_per_platform, int)
                or self.wheels_per_platform != 4):
            raise ValueError("the current dual-platform layout requires four wheels per platform")
        if not isinstance(self.platform_geometry, MecanumGeometry):
            raise TypeError("platform_geometry must be MecanumGeometry")
        if self.max_wheel_output_torque_nm is not None:
            limit = _finite("max_wheel_output_torque_nm", self.max_wheel_output_torque_nm)
            if limit <= 0.0:
                raise ValueError("max_wheel_output_torque_nm must be positive when configured")
            object.__setattr__(self, "max_wheel_output_torque_nm", limit)


@dataclass(frozen=True, slots=True)
class MecanumWheelTraction:
    wheel_name: str
    wheel_position: str
    platform: str
    roller_hand: int
    normal_force_n: float
    generalized_drive_effort_n: float
    demanded_longitudinal_force_n: float
    demanded_lateral_force_n: float
    demanded_yaw_moment_nm: float
    longitudinal_capacity_n: float
    lateral_capacity_n: float
    friction_ellipse_utilization: float
    traction_margin: float
    wheel_output_torque_nm: float
    wheel_torque_margin_nm: float | None


@dataclass(frozen=True, slots=True)
class MecanumTractionResult:
    feasible: bool
    support_equilibrium_available: bool
    total_longitudinal_demand_n: float
    total_lateral_demand_n: float
    total_yaw_moment_demand_nm: float
    allocated_longitudinal_force_n: float
    allocated_lateral_force_n: float
    allocated_yaw_moment_nm: float
    allocation_residual_longitudinal_n: float
    allocation_residual_lateral_n: float
    allocation_residual_yaw_moment_nm: float
    total_normal_force_n: float
    maximum_utilization: float
    minimum_traction_margin: float
    limiting_wheel: str
    maximum_wheel_output_torque_nm: float
    torque_limit_configured: bool
    torque_feasible: bool | None
    torque_limiting_wheel: str | None
    wheels: tuple[MecanumWheelTraction, ...]
    reason: str


def calculate_mecanum_traction(
    load_case: VehicleLoadCase,
    support_result: VehicleSupportResult,
    acceleration: VehicleAcceleration,
    config: MecanumTractionConfig = MecanumTractionConfig(),
    *,
    yaw_moment_nm: float = 0.0,
) -> MecanumTractionResult:
    """Allocate the requested planar wrench over eight Mecanum wheels.

    The minimum-norm allocation solves A.T @ wheel_efforts = [Fx, Fy, Mz],
    where each row of A is dual to the existing 45-degree Mecanum wheel-speed
    constraint. Front and rear platform origins are taken from the support
    model's front/rear axle x coordinates, so the full two-platform yaw lever
    is included.

    The longitudinal/lateral force values are generalized-force projections,
    not detailed roller contact vectors. The optional wheel torque ceiling is
    an output-shaft limit at each wheel, not a motor-shaft rating. Leave it
    unset until a verified drivetrain torque limit is available.
    """
    if not isinstance(load_case, VehicleLoadCase):
        raise TypeError("load_case must be VehicleLoadCase")
    if not isinstance(support_result, VehicleSupportResult):
        raise TypeError("support_result must be VehicleSupportResult")
    if not isinstance(acceleration, VehicleAcceleration):
        raise TypeError("acceleration must be VehicleAcceleration")
    if not isinstance(config, MecanumTractionConfig):
        raise TypeError("config must be MecanumTractionConfig")
    yaw_moment = _finite("yaw_moment_nm", yaw_moment_nm)

    total_fx = load_case.mass_kg * acceleration.longitudinal_m_s2
    total_fy = load_case.mass_kg * acceleration.lateral_m_s2
    expected_vertical = load_case.mass_kg * (
        load_case.gravity_m_s2 + acceleration.vertical_m_s2
    )
    if not math.isclose(
        expected_vertical, support_result.vertical_force_demand_n,
        rel_tol=1e-7, abs_tol=1e-5,
    ):
        raise ValueError("support result and traction acceleration use different vertical load cases")

    support_by_name = {point.name: point for point in load_case.supports}
    front_origin_x = 0.5 * (
        support_by_name["FL"].x_m + support_by_name["FR"].x_m
    )
    rear_origin_x = 0.5 * (
        support_by_name["RL"].x_m + support_by_name["RR"].x_m
    )
    reactions = {reaction.name: reaction.normal_force_n for reaction in support_result.reactions}
    axle_loads = {
        "front": reactions.get("FL", 0.0) + reactions.get("FR", 0.0),
        "rear": reactions.get("RL", 0.0) + reactions.get("RR", 0.0),
    }
    origins = {"front": front_origin_x, "rear": rear_origin_x}
    geometry = config.platform_geometry

    # Each scalar effort contributes [1, -hand, -(y + hand*x)] to the
    # generalized body wrench. The platform x origin is included in x.
    wheel_rows: list[tuple[str, str, str, int, float, float, tuple[float, float, float]]] = []
    for platform in ("front", "rear"):
        for index, name in enumerate(WHEEL_ORDER, start=1):
            x_sign, y_sign = WHEEL_POSITION_SIGNS[name]
            hand = geometry.roller_hands[index - 1]
            x_m = origins[platform] + x_sign * geometry.half_length_m
            y_m = y_sign * geometry.half_width_m
            row = (1.0, -float(hand), -(y_m + hand * x_m))
            wheel_rows.append((
                f"{platform}_platform_W{index}",
                name,
                platform,
                hand,
                axle_loads[platform] / config.wheels_per_platform,
                geometry.wheel_radius_m,
                row,
            ))

    gram = [[0.0] * 3 for _ in range(3)]
    for _name, _position, _platform, _hand, _normal, _radius, row in wheel_rows:
        for i in range(3):
            for j in range(3):
                gram[i][j] += row[i] * row[j]
    dual = _solve_3x3(gram, [total_fx, total_fy, yaw_moment])

    wheel_assessments: list[MecanumWheelTraction] = []
    for name, position, platform, hand, normal, radius, row in wheel_rows:
        effort = sum(row[index] * dual[index] for index in range(3))
        force_x = effort
        force_y = -hand * effort
        moment_z = row[2] * effort
        capacity_x = config.effective_mu_longitudinal * normal
        capacity_y = config.effective_mu_lateral * normal
        if not support_result.equilibrium_found:
            utilization = math.inf if abs(effort) > 0.0 else 0.0
        elif capacity_x <= 0.0 or capacity_y <= 0.0:
            utilization = math.inf if abs(effort) > 0.0 else 0.0
        else:
            utilization = math.sqrt(
                (force_x / capacity_x) ** 2 + (force_y / capacity_y) ** 2
            )
        wheel_torque = abs(effort) * radius
        torque_margin = (
            None if config.max_wheel_output_torque_nm is None
            else config.max_wheel_output_torque_nm - wheel_torque
        )
        wheel_assessments.append(MecanumWheelTraction(
            wheel_name=name,
            wheel_position=position,
            platform=platform,
            roller_hand=hand,
            normal_force_n=normal,
            generalized_drive_effort_n=effort,
            demanded_longitudinal_force_n=force_x,
            demanded_lateral_force_n=force_y,
            demanded_yaw_moment_nm=moment_z,
            longitudinal_capacity_n=capacity_x,
            lateral_capacity_n=capacity_y,
            friction_ellipse_utilization=utilization,
            traction_margin=1.0 - utilization,
            wheel_output_torque_nm=wheel_torque,
            wheel_torque_margin_nm=torque_margin,
        ))

    allocated_fx = sum(item.demanded_longitudinal_force_n for item in wheel_assessments)
    allocated_fy = sum(item.demanded_lateral_force_n for item in wheel_assessments)
    allocated_mz = sum(item.demanded_yaw_moment_nm for item in wheel_assessments)
    maximum = max(item.friction_ellipse_utilization for item in wheel_assessments)
    limiting = max(
        wheel_assessments, key=lambda item: item.friction_ellipse_utilization
    ).wheel_name
    minimum_margin = min(item.traction_margin for item in wheel_assessments)
    support_available = support_result.equilibrium_found and support_result.stable
    torque_configured = config.max_wheel_output_torque_nm is not None
    max_torque = max(item.wheel_output_torque_nm for item in wheel_assessments)
    torque_limiting = max(
        wheel_assessments, key=lambda item: item.wheel_output_torque_nm
    ).wheel_name
    torque_feasible = (
        None if not torque_configured
        else max_torque <= config.max_wheel_output_torque_nm + 1e-12
    )
    feasible = support_available and maximum <= 1.0 and torque_feasible is not False
    if not support_available:
        reason = "vehicle support equilibrium is unavailable; traction cannot be established"
    elif maximum > 1.0:
        reason = f"friction ellipse exceeded at {limiting} (utilization {maximum:.3f})"
    elif torque_feasible is False:
        reason = (
            f"wheel output torque limit exceeded at {torque_limiting} "
            f"({max_torque:.3f} N.m)"
        )
    else:
        reason = "allocated eight-wheel Mecanum wrench is within configured screening limits"

    return MecanumTractionResult(
        feasible=feasible,
        support_equilibrium_available=support_available,
        total_longitudinal_demand_n=total_fx,
        total_lateral_demand_n=total_fy,
        total_yaw_moment_demand_nm=yaw_moment,
        allocated_longitudinal_force_n=allocated_fx,
        allocated_lateral_force_n=allocated_fy,
        allocated_yaw_moment_nm=allocated_mz,
        allocation_residual_longitudinal_n=allocated_fx - total_fx,
        allocation_residual_lateral_n=allocated_fy - total_fy,
        allocation_residual_yaw_moment_nm=allocated_mz - yaw_moment,
        total_normal_force_n=sum(item.normal_force_n for item in wheel_assessments),
        maximum_utilization=maximum,
        minimum_traction_margin=minimum_margin,
        limiting_wheel=limiting,
        maximum_wheel_output_torque_nm=max_torque,
        torque_limit_configured=torque_configured,
        torque_feasible=torque_feasible,
        torque_limiting_wheel=torque_limiting if torque_configured else None,
        wheels=tuple(wheel_assessments),
        reason=reason,
    )
