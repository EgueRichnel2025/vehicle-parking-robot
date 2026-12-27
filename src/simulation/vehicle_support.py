# SPDX-License-Identifier: Apache-2.0
"""Quasi-static four-point vehicle support and load-transfer screening model.

Coordinates: +X is forward, +Y is left and +Z is upward. Accelerations are
vehicle accelerations; the model uses the corresponding D'Alembert effective
load projection. It is a rigid-chassis / linear-support sensitivity model,
not a calibrated suspension or tire-contact model.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
import math
from typing import Iterable


_EPS = 1e-9


def _finite(name: str, value: float) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True, slots=True)
class SupportPoint:
    name: str
    x_m: float
    y_m: float
    stiffness_n_m: float
    capacity_n: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("support name must be a non-empty string")
        for field in ("x_m", "y_m"):
            object.__setattr__(self, field, _finite(field, getattr(self, field)))
        for field in ("stiffness_n_m", "capacity_n"):
            value = _finite(field, getattr(self, field))
            if value <= 0.0:
                raise ValueError(f"{field} must be greater than zero")
            object.__setattr__(self, field, value)


@dataclass(frozen=True, slots=True)
class VehicleLoadCase:
    mass_kg: float
    cg_x_m: float
    cg_y_m: float
    cg_height_m: float
    supports: tuple[SupportPoint, ...]
    gravity_m_s2: float = 9.80665

    def __post_init__(self) -> None:
        for field in ("mass_kg", "gravity_m_s2"):
            value = _finite(field, getattr(self, field))
            if value <= 0.0:
                raise ValueError(f"{field} must be greater than zero")
            object.__setattr__(self, field, value)
        for field in ("cg_x_m", "cg_y_m", "cg_height_m"):
            value = _finite(field, getattr(self, field))
            if field == "cg_height_m" and value < 0.0:
                raise ValueError("cg_height_m must be nonnegative")
            object.__setattr__(self, field, value)
        supports = tuple(self.supports)
        if len(supports) != 4 or any(not isinstance(item, SupportPoint) for item in supports):
            raise ValueError("exactly four SupportPoint definitions are required")
        names = [item.name for item in supports]
        if len(set(names)) != 4:
            raise ValueError("support names must be unique")
        required = {"FL", "FR", "RL", "RR"}
        if set(names) != required:
            raise ValueError("support names must be FL, FR, RL and RR")
        object.__setattr__(self, "supports", supports)


@dataclass(frozen=True, slots=True)
class VehicleAcceleration:
    """Vehicle acceleration; positive vertical acceleration points upward."""

    longitudinal_m_s2: float = 0.0
    lateral_m_s2: float = 0.0
    vertical_m_s2: float = 0.0

    def __post_init__(self) -> None:
        for field in ("longitudinal_m_s2", "lateral_m_s2", "vertical_m_s2"):
            object.__setattr__(self, field, _finite(field, getattr(self, field)))


@dataclass(frozen=True, slots=True)
class SupportReaction:
    name: str
    normal_force_n: float
    signed_trial_force_n: float
    contact: bool
    capacity_n: float
    utilization: float


@dataclass(frozen=True, slots=True)
class VehicleSupportResult:
    equilibrium_found: bool
    stable: bool
    effective_cg_x_m: float
    effective_cg_y_m: float
    support_margin_m: float
    vertical_force_demand_n: float
    support_force_sum_n: float
    force_balance_error_n: float
    moment_balance_error_x_nm: float
    moment_balance_error_y_nm: float
    reactions: tuple[SupportReaction, ...]
    active_supports: tuple[str, ...]
    overloaded_supports: tuple[str, ...]
    disabled_supports: tuple[str, ...]
    reason: str

    @property
    def maximum_capacity_utilization(self) -> float:
        return max((item.utilization for item in self.reactions), default=0.0)

    @property
    def capacity_passed(self) -> bool:
        return not self.overloaded_supports

    @property
    def support_screen_passed(self) -> bool:
        return self.equilibrium_found and self.stable and self.capacity_passed


def four_corner_supports(
    *,
    wheelbase_m: float,
    front_track_m: float,
    rear_track_m: float,
    stiffness_n_m: float,
    capacity_n: float,
) -> tuple[SupportPoint, ...]:
    """Build wheel-centre support stations; +X is the front axle."""
    values = {
        "wheelbase_m": wheelbase_m,
        "front_track_m": front_track_m,
        "rear_track_m": rear_track_m,
        "stiffness_n_m": stiffness_n_m,
        "capacity_n": capacity_n,
    }
    checked = {name: _finite(name, value) for name, value in values.items()}
    if any(value <= 0.0 for value in checked.values()):
        raise ValueError("wheelbase, tracks, stiffness and capacity must be positive")
    half_wheelbase = checked["wheelbase_m"] / 2.0
    return (
        SupportPoint("FL", half_wheelbase, checked["front_track_m"] / 2.0,
                     checked["stiffness_n_m"], checked["capacity_n"]),
        SupportPoint("FR", half_wheelbase, -checked["front_track_m"] / 2.0,
                     checked["stiffness_n_m"], checked["capacity_n"]),
        SupportPoint("RL", -half_wheelbase, checked["rear_track_m"] / 2.0,
                     checked["stiffness_n_m"], checked["capacity_n"]),
        SupportPoint("RR", -half_wheelbase, -checked["rear_track_m"] / 2.0,
                     checked["stiffness_n_m"], checked["capacity_n"]),
    )


def _solve_3x3(matrix: list[list[float]], vector: list[float]) -> list[float]:
    """Small pivoted Gaussian elimination; avoids a runtime NumPy dependency."""
    augmented = [list(map(float, row)) + [float(value)]
                 for row, value in zip(matrix, vector)]
    for column in range(3):
        pivot = max(range(column, 3), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            raise ArithmeticError("support geometry is singular")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        scale = augmented[column][column]
        for index in range(column, 4):
            augmented[column][index] /= scale
        for row in range(3):
            if row == column:
                continue
            factor = augmented[row][column]
            for index in range(column, 4):
                augmented[row][index] -= factor * augmented[column][index]
    return [augmented[index][3] for index in range(3)]


def _solve_support_set(
    supports: tuple[SupportPoint, ...],
    active_names: frozenset[str],
    target: tuple[float, float, float],
) -> tuple[list[float], dict[str, float], dict[str, float]]:
    matrix = [[0.0] * 3 for _ in range(3)]
    for point in supports:
        if point.name not in active_names:
            continue
        basis = (1.0, point.y_m, -point.x_m)
        for row in range(3):
            for column in range(3):
                matrix[row][column] += point.stiffness_n_m * basis[row] * basis[column]
    pose = _solve_3x3(matrix, list(target))
    compression: dict[str, float] = {}
    signed_forces: dict[str, float] = {}
    for point in supports:
        basis = (1.0, point.y_m, -point.x_m)
        deflection = sum(basis[index] * pose[index] for index in range(3))
        compression[point.name] = deflection
        signed_forces[point.name] = point.stiffness_n_m * deflection
    return pose, compression, signed_forces


def _convex_hull(points: Iterable[tuple[float, float]]) -> list[tuple[float, float]]:
    unique = sorted(set(points))
    if len(unique) <= 1:
        return unique

    def cross(o, a, b):
        return ((a[0] - o[0]) * (b[1] - o[1])
                - (a[1] - o[1]) * (b[0] - o[0]))

    lower: list[tuple[float, float]] = []
    for point in unique:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= _EPS:
            lower.pop()
        lower.append(point)
    upper: list[tuple[float, float]] = []
    for point in reversed(unique):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= _EPS:
            upper.pop()
        upper.append(point)
    return lower[:-1] + upper[:-1]


def _signed_polygon_margin(
    hull: list[tuple[float, float]], point: tuple[float, float]
) -> float:
    if len(hull) < 3:
        return float("-inf")
    margins: list[float] = []
    for start, end in zip(hull, hull[1:] + hull[:1]):
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        if length <= _EPS:
            continue
        # Hull is counter-clockwise; positive signed distance is inside.
        margins.append((dx * (point[1] - start[1])
                         - dy * (point[0] - start[0])) / length)
    return min(margins, default=float("-inf"))


def calculate_vehicle_support(
    load_case: VehicleLoadCase,
    acceleration: VehicleAcceleration = VehicleAcceleration(),
    *,
    disabled_supports: frozenset[str] | set[str] = frozenset(),
) -> VehicleSupportResult:
    """Solve unilateral spring reactions and effective-CG support margin.

    Identical chassis motion coordinates (heave/roll/pitch) couple the four
    vertical support springs. Supports may push upward but cannot pull down.
    A failed support is removed from the active set. If the remaining geometry
    cannot support the projected load, ``equilibrium_found`` is false.
    """
    if not isinstance(load_case, VehicleLoadCase):
        raise TypeError("load_case must be VehicleLoadCase")
    if not isinstance(acceleration, VehicleAcceleration):
        raise TypeError("acceleration must be VehicleAcceleration")
    disabled = frozenset(disabled_supports)
    known = {item.name for item in load_case.supports}
    unknown = disabled - known
    if unknown:
        raise ValueError(f"unknown disabled supports: {sorted(unknown)}")
    available = tuple(item for item in load_case.supports if item.name not in disabled)

    effective_gravity = load_case.gravity_m_s2 + acceleration.vertical_m_s2
    if effective_gravity <= 0.0:
        raise ValueError("vertical acceleration makes effective gravity nonpositive")
    demand = load_case.mass_kg * effective_gravity
    cg_x = (load_case.cg_x_m - load_case.cg_height_m
            * acceleration.longitudinal_m_s2 / effective_gravity)
    cg_y = (load_case.cg_y_m - load_case.cg_height_m
            * acceleration.lateral_m_s2 / effective_gravity)
    target = (demand, demand * cg_y, -demand * cg_x)

    solution = None
    available_names = tuple(item.name for item in available)
    # Prefer all four contacts; fall back to a three-point unilateral solution.
    for active_count in range(len(available), 2, -1):
        for selected in combinations(available_names, active_count):
            active = frozenset(selected)
            try:
                pose, compression, signed = _solve_support_set(
                    available, active, target
                )
            except ArithmeticError:
                continue
            active_compressed = all(compression[name] > _EPS for name in active)
            inactive_released = all(
                compression[name] <= 1e-7 for name in available_names if name not in active
            )
            if active_compressed and inactive_released:
                solution = (active, compression, signed)
                break
        if solution is not None:
            break

    hull_points = [
        (item.x_m, item.y_m) for item in available
    ]
    available_margin = _signed_polygon_margin(
        _convex_hull(hull_points), (cg_x, cg_y)
    )

    if solution is None:
        trial_signed: dict[str, float] = {item.name: 0.0 for item in load_case.supports}
        trial_compression: dict[str, float] = {item.name: 0.0 for item in load_case.supports}
        if len(available) >= 3:
            try:
                _pose, available_compression, available_signed = _solve_support_set(
                    available, frozenset(available_names), target
                )
                trial_compression.update(available_compression)
                trial_signed.update(available_signed)
            except ArithmeticError:
                pass
        reactions = tuple(
            SupportReaction(
                point.name,
                max(0.0, trial_signed[point.name]) if point.name not in disabled else 0.0,
                trial_signed.get(point.name, 0.0),
                point.name not in disabled and trial_signed.get(point.name, 0.0) > _EPS,
                point.capacity_n,
                max(0.0, trial_signed[point.name]) / point.capacity_n
                if point.name not in disabled else 0.0,
            )
            for point in load_case.supports
        )
        force_sum = sum(item.normal_force_n for item in reactions)
        moment_x = sum(point.y_m * reaction.normal_force_n
                       for point in load_case.supports
                       for reaction in reactions if reaction.name == point.name)
        moment_y = sum(-point.x_m * reaction.normal_force_n
                       for point in load_case.supports
                       for reaction in reactions if reaction.name == point.name)
        return VehicleSupportResult(
            False, False, cg_x, cg_y, available_margin, demand, force_sum,
            abs(demand - force_sum), abs(moment_x - demand * cg_y),
            abs(moment_y + demand * cg_x), reactions,
            tuple(item.name for item in reactions if item.contact),
            tuple(item.name for item in reactions if item.utilization > 1.0),
            tuple(sorted(disabled)),
            "no compressive equilibrium exists for the available support set; tipping or loss of support is predicted",
        )

    active, _compression, signed_forces = solution
    reactions = tuple(
        SupportReaction(
            point.name,
            max(0.0, signed_forces[point.name]) if point.name in active else 0.0,
            signed_forces.get(point.name, 0.0),
            point.name in active,
            point.capacity_n,
            max(0.0, signed_forces.get(point.name, 0.0)) / point.capacity_n
            if point.name in active else 0.0,
        )
        for point in load_case.supports
    )
    force_sum = sum(item.normal_force_n for item in reactions)
    moment_x = sum(point.y_m * reaction.normal_force_n
                   for point in load_case.supports
                   for reaction in reactions if reaction.name == point.name)
    moment_y = sum(-point.x_m * reaction.normal_force_n
                   for point in load_case.supports
                   for reaction in reactions if reaction.name == point.name)
    active_points = [item for item in available if item.name in active]
    margin = _signed_polygon_margin(
        _convex_hull((item.x_m, item.y_m) for item in active_points), (cg_x, cg_y)
    )
    overloaded = tuple(item.name for item in reactions if item.utilization > 1.0)
    return VehicleSupportResult(
        True, margin >= -1e-8, cg_x, cg_y, margin,
        demand, force_sum, abs(demand - force_sum),
        abs(moment_x - demand * cg_y), abs(moment_y + demand * cg_x), reactions,
        tuple(sorted(active)), overloaded, tuple(sorted(disabled)),
        "support reactions solved" if not overloaded else "one or more support reactions exceed the configured screening capacity",
    )
