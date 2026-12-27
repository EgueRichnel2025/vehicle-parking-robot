# SPDX-License-Identifier: Apache-2.0
"""Tests for the quasi-static four-corner vehicle support screening model."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.simulation import (
    VehicleAcceleration,
    VehicleLoadCase,
    calculate_vehicle_support,
    four_corner_supports,
)


@pytest.fixture

def load_case() -> VehicleLoadCase:
    supports = four_corner_supports(
        wheelbase_m=2.720,
        front_track_m=1.593,
        rear_track_m=1.603,
        stiffness_n_m=1_000_000.0,
        capacity_n=9_000.0,
    )
    # 0.272 m forward CG offset corresponds to the historical 60% front-load
    # assumption for a 2.72 m wheelbase; it is not a measured Elantra CG.
    return VehicleLoadCase(1301.0, 0.272, 0.0, 0.55, supports)


def _front_share(result) -> float:
    front = sum(item.normal_force_n for item in result.reactions
                if item.name in ("FL", "FR"))
    return front / result.vertical_force_demand_n


def _right_share(result) -> float:
    right = sum(item.normal_force_n for item in result.reactions
                if item.name in ("FR", "RR"))
    return right / result.vertical_force_demand_n


def test_static_support_reactions_balance_and_recover_assumed_front_share(load_case):
    result = calculate_vehicle_support(load_case)
    assert result.equilibrium_found
    assert result.stable
    assert result.capacity_passed
    assert result.support_screen_passed
    assert _front_share(result) == pytest.approx(0.60, abs=1e-9)
    assert result.support_force_sum_n == pytest.approx(result.vertical_force_demand_n, abs=1e-7)
    assert result.force_balance_error_n < 1e-7
    assert result.moment_balance_error_x_nm < 1e-7
    assert result.moment_balance_error_y_nm < 1e-7
    assert all(item.contact for item in result.reactions)


def test_braking_moves_effective_cg_and_support_load_forward(load_case):
    static = calculate_vehicle_support(load_case)
    braking = calculate_vehicle_support(
        load_case, VehicleAcceleration(longitudinal_m_s2=-1.0)
    )
    assert braking.effective_cg_x_m > static.effective_cg_x_m
    assert _front_share(braking) > _front_share(static)
    assert braking.equilibrium_found


def test_forward_acceleration_moves_load_rearward(load_case):
    static = calculate_vehicle_support(load_case)
    accelerating = calculate_vehicle_support(
        load_case, VehicleAcceleration(longitudinal_m_s2=1.0)
    )
    assert accelerating.effective_cg_x_m < static.effective_cg_x_m
    assert _front_share(accelerating) < _front_share(static)


def test_positive_lateral_acceleration_loads_right_side_in_declared_axes(load_case):
    static = calculate_vehicle_support(load_case)
    lateral = calculate_vehicle_support(
        load_case, VehicleAcceleration(lateral_m_s2=0.8)
    )
    assert lateral.effective_cg_y_m < static.effective_cg_y_m
    assert _right_share(lateral) > _right_share(static)


def test_combined_acceleration_preserves_vertical_force_equilibrium(load_case):
    result = calculate_vehicle_support(
        load_case, VehicleAcceleration(-1.0, 0.8, 0.2)
    )
    assert result.equilibrium_found
    assert result.support_force_sum_n == pytest.approx(result.vertical_force_demand_n, abs=1e-6)
    assert result.vertical_force_demand_n == pytest.approx(
        load_case.mass_kg * (load_case.gravity_m_s2 + 0.2)
    )


@pytest.mark.parametrize("failed", ["FL", "FR"])
def test_front_support_failure_cannot_hold_forward_biased_vehicle(load_case, failed):
    result = calculate_vehicle_support(load_case, disabled_supports={failed})
    assert not result.equilibrium_found
    assert not result.stable
    assert result.support_margin_m < 0.0
    assert failed in result.disabled_supports


@pytest.mark.parametrize("failed", ["RL", "RR"])
def test_rear_support_failure_can_have_three_point_static_equilibrium(load_case, failed):
    result = calculate_vehicle_support(load_case, disabled_supports={failed})
    assert result.equilibrium_found
    assert result.stable
    assert result.capacity_passed
    assert len(result.active_supports) == 3
    assert failed not in result.active_supports
    assert result.support_force_sum_n == pytest.approx(result.vertical_force_demand_n, abs=1e-6)


def test_support_capacity_is_separate_from_geometric_static_stability(load_case):
    limited = replace(
        load_case,
        supports=tuple(replace(point, capacity_n=2_000.0)
                       for point in load_case.supports),
    )
    result = calculate_vehicle_support(limited)
    assert result.equilibrium_found
    assert result.stable
    assert not result.capacity_passed
    assert not result.support_screen_passed
    assert result.overloaded_supports


def test_asymmetric_support_stiffness_changes_corner_reactions_without_losing_balance(load_case):
    asymmetric = replace(
        load_case,
        supports=tuple(replace(point, stiffness_n_m=500_000.0)
                       if point.name == "FL" else point
                       for point in load_case.supports),
    )
    base_result = calculate_vehicle_support(load_case)
    changed_result = calculate_vehicle_support(asymmetric)
    base_fl = next(item.normal_force_n for item in base_result.reactions if item.name == "FL")
    changed_fl = next(item.normal_force_n for item in changed_result.reactions if item.name == "FL")
    assert changed_result.equilibrium_found
    assert changed_fl != pytest.approx(base_fl)
    assert changed_result.support_force_sum_n == pytest.approx(
        changed_result.vertical_force_demand_n, abs=1e-6
    )


def test_invalid_vertical_acceleration_is_rejected(load_case):
    with pytest.raises(ValueError, match="effective gravity"):
        calculate_vehicle_support(
            load_case,
            VehicleAcceleration(vertical_m_s2=-load_case.gravity_m_s2),
        )


def test_unknown_failed_support_is_rejected(load_case):
    with pytest.raises(ValueError, match="unknown disabled supports"):
        calculate_vehicle_support(load_case, disabled_supports={"CENTER"})


def test_factory_rejects_nonpositive_geometry_or_stiffness():
    with pytest.raises(ValueError, match="must be positive"):
        four_corner_supports(
            wheelbase_m=0.0,
            front_track_m=1.5,
            rear_track_m=1.5,
            stiffness_n_m=1e6,
            capacity_n=9000,
        )


def test_load_case_requires_four_named_vehicle_corners(load_case):
    with pytest.raises(ValueError, match="exactly four"):
        replace(load_case, supports=load_case.supports[:3])
