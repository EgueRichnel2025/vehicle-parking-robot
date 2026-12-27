# SPDX-License-Identifier: Apache-2.0
"""First-pass bending and deflection screen for a Mecanum roller axle pin.

The model treats one roller pin as a simply supported circular beam between
side-plate hole centres. A central load is either distributed uniformly over
the barrel roller's axial length or idealized as a point load at midspan.
Material modulus and load-sharing assumptions are scenarios, not selections.
"""
from __future__ import annotations

from dataclasses import dataclass
import math


def _finite(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True, slots=True)
class MecanumRollerPinConfig:
    pin_diameter_mm: float = 3.0
    support_span_mm: float = 47.71821850626008
    distributed_load_span_mm: float = 25.993245276417486
    young_modulus_mpa: float = 200_000.0

    def __post_init__(self) -> None:
        for field in ("pin_diameter_mm", "support_span_mm", "young_modulus_mpa"):
            value = _finite(field, getattr(self, field))
            if value <= 0.0:
                raise ValueError(f"{field} must be positive")
            object.__setattr__(self, field, value)
        load_span = _finite("distributed_load_span_mm", self.distributed_load_span_mm)
        if load_span < 0.0 or load_span > self.support_span_mm:
            raise ValueError("distributed_load_span_mm must be between zero and support span")
        object.__setattr__(self, "distributed_load_span_mm", load_span)


@dataclass(frozen=True, slots=True)
class MecanumRollerPinResult:
    load_per_pin_n: float
    support_span_mm: float
    distributed_load_span_mm: float
    maximum_bending_moment_nmm: float
    maximum_bending_stress_mpa: float
    maximum_transverse_shear_stress_mpa: float
    midspan_deflection_mm: float
    pin_second_moment_of_area_mm4: float
    pin_diameter_mm: float
    young_modulus_mpa: float


def calculate_mecanum_roller_pin_screen(
    wheel_normal_load_n: float,
    config: MecanumRollerPinConfig = MecanumRollerPinConfig(),
    *,
    load_sharing_roller_count: int = 1,
    dynamic_load_factor: float = 1.0,
) -> MecanumRollerPinResult:
    """Calculate elastic beam demands for one roller axle pin.

    ``load_sharing_roller_count`` divides the wheel normal force equally among
    that many roller pins. The count is a sensitivity input and is not a claim
    that the physical wheel shares load that way. A zero distributed span
    represents a concentrated midspan point load; otherwise the load is
    uniform over the centred distributed span.
    """
    wheel_load = _finite("wheel_normal_load_n", wheel_normal_load_n)
    factor = _finite("dynamic_load_factor", dynamic_load_factor)
    if wheel_load < 0.0:
        raise ValueError("wheel_normal_load_n must be nonnegative")
    if factor <= 0.0:
        raise ValueError("dynamic_load_factor must be positive")
    if (isinstance(load_sharing_roller_count, bool)
            or not isinstance(load_sharing_roller_count, int)
            or load_sharing_roller_count < 1):
        raise ValueError("load_sharing_roller_count must be a positive integer")

    load = wheel_load * factor / load_sharing_roller_count
    span = config.support_span_mm
    patch = config.distributed_load_span_mm
    half = span / 2.0
    patch_start = (span - patch) / 2.0

    if patch == 0.0:
        moment = load * span / 4.0
    else:
        moment = load * (2.0 * span - patch) / 8.0

    # For a symmetric beam, centre deflection magnitude is the integral of
    # x*M(x)/(E*I) from the left support to midspan. Composite Simpson rule
    # integrates the exact piecewise bending-moment function deterministically.
    sections = 256
    step = half / sections

    def bending_moment(x: float) -> float:
        if patch == 0.0 or x <= patch_start:
            return load * x / 2.0
        intensity = load / patch
        return load * x / 2.0 - intensity * (x - patch_start) ** 2 / 2.0

    values = [
        x * bending_moment(x)
        for x in (index * step for index in range(sections + 1))
    ]
    integral = step / 3.0 * (
        values[0] + values[-1]
        + 4.0 * sum(values[index] for index in range(1, sections, 2))
        + 2.0 * sum(values[index] for index in range(2, sections, 2))
    )

    diameter = config.pin_diameter_mm
    area = math.pi * diameter ** 2 / 4.0
    second_moment = math.pi * diameter ** 4 / 64.0
    bending_stress = 32.0 * moment / (math.pi * diameter ** 3)
    maximum_shear_force = load / 2.0
    shear_stress = 4.0 * maximum_shear_force / (3.0 * area)
    deflection = integral / (config.young_modulus_mpa * second_moment)

    return MecanumRollerPinResult(
        load_per_pin_n=load,
        support_span_mm=span,
        distributed_load_span_mm=patch,
        maximum_bending_moment_nmm=moment,
        maximum_bending_stress_mpa=bending_stress,
        maximum_transverse_shear_stress_mpa=shear_stress,
        midspan_deflection_mm=deflection,
        pin_second_moment_of_area_mm4=second_moment,
        pin_diameter_mm=diameter,
        young_modulus_mpa=config.young_modulus_mpa,
    )
