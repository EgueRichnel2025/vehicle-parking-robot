# SPDX-License-Identifier: Apache-2.0
"""Per-wheel Mecanum traction screening driven by vehicle support reactions.

Each of the two under-axle platforms has four floor-contact Mecanum wheels.
Vehicle-induced axle normal load is split equally over those four wheels. The
required planar force is split equally over all eight wheels. The configured
coefficients are effective planar screening coefficients, not measured tyre,
roller or floor friction values.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .vehicle_support import VehicleAcceleration, VehicleLoadCase, VehicleSupportResult


def _finite(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True, slots=True)
class MecanumTractionConfig:
    effective_mu_longitudinal: float = 0.55
    effective_mu_lateral: float = 0.35
    wheels_per_platform: int = 4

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


@dataclass(frozen=True, slots=True)
class MecanumWheelTraction:
    wheel_name: str
    platform: str
    normal_force_n: float
    demanded_longitudinal_force_n: float
    demanded_lateral_force_n: float
    longitudinal_capacity_n: float
    lateral_capacity_n: float
    friction_ellipse_utilization: float
    traction_margin: float


@dataclass(frozen=True, slots=True)
class MecanumTractionResult:
    feasible: bool
    support_equilibrium_available: bool
    total_longitudinal_demand_n: float
    total_lateral_demand_n: float
    total_normal_force_n: float
    maximum_utilization: float
    minimum_traction_margin: float
    limiting_wheel: str
    wheels: tuple[MecanumWheelTraction, ...]
    reason: str


def calculate_mecanum_traction(
    load_case: VehicleLoadCase,
    support_result: VehicleSupportResult,
    acceleration: VehicleAcceleration,
    config: MecanumTractionConfig = MecanumTractionConfig(),
) -> MecanumTractionResult:
    """Estimate per-wheel friction-ellipse utilization for eight Mecanum wheels.

    It uses equal planar force sharing among the eight ground wheels and splits
    each axle's vehicle-induced normal load equally over the four wheels of
    the corresponding platform. Robot self-mass, yaw moment, Mecanum roller
    force projection, wheel torque limits, transient normal-load dynamics and
    floor/tire variability are outside this first screening model.
    """
    if not isinstance(load_case, VehicleLoadCase):
        raise TypeError("load_case must be VehicleLoadCase")
    if not isinstance(support_result, VehicleSupportResult):
        raise TypeError("support_result must be VehicleSupportResult")
    if not isinstance(acceleration, VehicleAcceleration):
        raise TypeError("acceleration must be VehicleAcceleration")
    if not isinstance(config, MecanumTractionConfig):
        raise TypeError("config must be MecanumTractionConfig")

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

    reactions = {reaction.name: reaction.normal_force_n for reaction in support_result.reactions}
    front_axle_load = reactions.get("FL", 0.0) + reactions.get("FR", 0.0)
    rear_axle_load = reactions.get("RL", 0.0) + reactions.get("RR", 0.0)
    wheel_count = 2 * config.wheels_per_platform
    fx_per_wheel = total_fx / wheel_count
    fy_per_wheel = total_fy / wheel_count
    wheel_assessments: list[MecanumWheelTraction] = []

    for platform, axle_load in (("front", front_axle_load), ("rear", rear_axle_load)):
        normal_per_wheel = axle_load / config.wheels_per_platform
        capacity_x = config.effective_mu_longitudinal * normal_per_wheel
        capacity_y = config.effective_mu_lateral * normal_per_wheel
        for index in range(1, config.wheels_per_platform + 1):
            if not support_result.equilibrium_found:
                utilization = math.inf if (abs(fx_per_wheel) + abs(fy_per_wheel)) > 0.0 else 0.0
            elif capacity_x <= 0.0 or capacity_y <= 0.0:
                utilization = math.inf if (abs(fx_per_wheel) + abs(fy_per_wheel)) > 0.0 else 0.0
            else:
                utilization = math.sqrt(
                    (fx_per_wheel / capacity_x) ** 2
                    + (fy_per_wheel / capacity_y) ** 2
                )
            wheel_assessments.append(MecanumWheelTraction(
                wheel_name=f"{platform}_platform_W{index}",
                platform=platform,
                normal_force_n=normal_per_wheel,
                demanded_longitudinal_force_n=fx_per_wheel,
                demanded_lateral_force_n=fy_per_wheel,
                longitudinal_capacity_n=capacity_x,
                lateral_capacity_n=capacity_y,
                friction_ellipse_utilization=utilization,
                traction_margin=1.0 - utilization,
            ))

    maximum = max((item.friction_ellipse_utilization for item in wheel_assessments), default=math.inf)
    limiting = max(wheel_assessments,
                   key=lambda item: item.friction_ellipse_utilization).wheel_name
    minimum_margin = min((item.traction_margin for item in wheel_assessments), default=-math.inf)
    support_available = support_result.equilibrium_found and support_result.stable
    feasible = support_available and maximum <= 1.0
    if not support_available:
        reason = "vehicle support equilibrium is unavailable; traction cannot be established"
    elif maximum > 1.0:
        reason = f"friction ellipse exceeded at {limiting} (utilization {maximum:.3f})"
    else:
        reason = "all eight wheel traction screens are within the configured friction ellipses"
    return MecanumTractionResult(
        feasible, support_available, total_fx, total_fy,
        sum(item.normal_force_n for item in wheel_assessments),
        maximum, minimum_margin, limiting, tuple(wheel_assessments), reason,
    )
