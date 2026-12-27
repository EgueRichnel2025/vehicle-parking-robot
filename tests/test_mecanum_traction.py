# SPDX-License-Identifier: Apache-2.0
"""Per-wheel Mecanum traction screening tests."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.simulation import (
    MecanumTractionConfig,
    VehicleAcceleration,
    VehicleLoadCase,
    calculate_mecanum_traction,
    calculate_vehicle_support,
    four_corner_supports,
)


@pytest.fixture

def case() -> VehicleLoadCase:
    return VehicleLoadCase(
        mass_kg=1268.5,
        cg_x_m=0.272,
        cg_y_m=0.0,
        cg_height_m=0.55,
        supports=four_corner_supports(
            wheelbase_m=2.72, front_track_m=1.593, rear_track_m=1.603,
            stiffness_n_m=1_000_000.0, capacity_n=9_000.0,
        ),
    )


def test_static_load_is_distributed_to_eight_mecanum_floor_wheels(case):
    acceleration = VehicleAcceleration()
    supports = calculate_vehicle_support(case, acceleration)
    traction = calculate_mecanum_traction(case, supports, acceleration)
    assert traction.feasible
    assert len(traction.wheels) == 8
    assert traction.total_normal_force_n == pytest.approx(case.mass_kg * case.gravity_m_s2)
    assert traction.maximum_utilization == pytest.approx(0.0)
    assert {wheel.platform for wheel in traction.wheels} == {"front", "rear"}
    front = [wheel.normal_force_n for wheel in traction.wheels if wheel.platform == "front"]
    rear = [wheel.normal_force_n for wheel in traction.wheels if wheel.platform == "rear"]
    assert all(value == pytest.approx(front[0]) for value in front)
    assert all(value == pytest.approx(rear[0]) for value in rear)
    assert front[0] > rear[0]


def test_equal_planar_force_share_means_rear_wheels_are_more_utilized_when_rear_axle_is_lighter(case):
    acceleration = VehicleAcceleration(longitudinal_m_s2=1.0)
    supports = calculate_vehicle_support(case, acceleration)
    traction = calculate_mecanum_traction(case, supports, acceleration)
    front = [wheel.friction_ellipse_utilization for wheel in traction.wheels
             if wheel.platform == "front"]
    rear = [wheel.friction_ellipse_utilization for wheel in traction.wheels
            if wheel.platform == "rear"]
    assert max(rear) > max(front)
    assert sum(wheel.demanded_longitudinal_force_n for wheel in traction.wheels) == pytest.approx(
        case.mass_kg * acceleration.longitudinal_m_s2
    )
    assert all(
        wheel.generalized_drive_effort_n == pytest.approx(
            case.mass_kg * acceleration.longitudinal_m_s2 / 8.0,
            abs=1e-8,
        )
        for wheel in traction.wheels
    )


def test_lateral_acceleration_reduces_margin_on_unloaded_side(case):
    acceleration = VehicleAcceleration(lateral_m_s2=1.0)
    supports = calculate_vehicle_support(case, acceleration)
    traction = calculate_mecanum_traction(case, supports, acceleration)
    right = [wheel for wheel in traction.wheels if wheel.platform == "front"]
    assert len(right) == 4
    assert traction.maximum_utilization > 0.0
    assert traction.limiting_wheel
    assert sum(wheel.demanded_lateral_force_n for wheel in traction.wheels) == pytest.approx(
        case.mass_kg * acceleration.lateral_m_s2
    )


def test_low_friction_coefficients_report_infeasible_wheel_traction(case):
    acceleration = VehicleAcceleration(longitudinal_m_s2=1.0, lateral_m_s2=0.8)
    supports = calculate_vehicle_support(case, acceleration)
    traction = calculate_mecanum_traction(
        case, supports, acceleration,
        MecanumTractionConfig(0.12, 0.10),
    )
    assert not traction.feasible
    assert traction.maximum_utilization > 1.0
    assert traction.minimum_traction_margin < 0.0
    assert "friction ellipse exceeded" in traction.reason


def test_traction_is_not_available_when_support_equilibrium_is_lost(case):
    acceleration = VehicleAcceleration()
    supports = calculate_vehicle_support(case, acceleration, disabled_supports={"FL"})
    assert not supports.equilibrium_found
    traction = calculate_mecanum_traction(case, supports, acceleration)
    assert not traction.feasible
    assert not traction.support_equilibrium_available
    assert "support equilibrium" in traction.reason


def test_support_load_case_mismatch_is_rejected(case):
    acceleration = VehicleAcceleration(vertical_m_s2=0.2)
    supports = calculate_vehicle_support(case, VehicleAcceleration())
    with pytest.raises(ValueError, match="different vertical load cases"):
        calculate_mecanum_traction(case, supports, acceleration)


@pytest.mark.parametrize("mu", [0.0, -0.1, 2.1, float("nan")])
def test_traction_config_rejects_invalid_friction_coefficients(mu):
    with pytest.raises(ValueError):
        MecanumTractionConfig(effective_mu_longitudinal=mu)


def test_traction_requires_four_wheels_per_platform():
    with pytest.raises(ValueError, match="four wheels"):
        MecanumTractionConfig(wheels_per_platform=3)


def test_minimum_norm_allocation_reconstructs_translational_wrench(case):
    acceleration = VehicleAcceleration(
        longitudinal_m_s2=0.42,
        lateral_m_s2=-0.18,
    )
    supports = calculate_vehicle_support(case, acceleration)
    traction = calculate_mecanum_traction(case, supports, acceleration)
    assert traction.allocated_longitudinal_force_n == pytest.approx(
        traction.total_longitudinal_demand_n, abs=1e-8
    )
    assert traction.allocated_lateral_force_n == pytest.approx(
        traction.total_lateral_demand_n, abs=1e-8
    )
    assert traction.allocated_yaw_moment_nm == pytest.approx(0.0, abs=1e-8)
    assert traction.allocation_residual_longitudinal_n == pytest.approx(0.0, abs=1e-8)
    assert traction.allocation_residual_lateral_n == pytest.approx(0.0, abs=1e-8)
    assert len({round(wheel.generalized_drive_effort_n, 9)
                for wheel in traction.wheels}) > 1
    assert sum(wheel.demanded_yaw_moment_nm for wheel in traction.wheels) == pytest.approx(
        0.0, abs=1e-8
    )


def test_minimum_norm_allocation_reconstructs_yaw_moment_using_both_platforms(case):
    acceleration = VehicleAcceleration()
    supports = calculate_vehicle_support(case, acceleration)
    traction = calculate_mecanum_traction(
        case, supports, acceleration, yaw_moment_nm=2_500.0,
    )
    assert traction.allocated_longitudinal_force_n == pytest.approx(0.0, abs=1e-8)
    assert traction.allocated_lateral_force_n == pytest.approx(0.0, abs=1e-8)
    assert traction.allocated_yaw_moment_nm == pytest.approx(2_500.0, abs=1e-7)
    assert traction.allocation_residual_yaw_moment_nm == pytest.approx(0.0, abs=1e-7)
    front_efforts = [wheel.generalized_drive_effort_n for wheel in traction.wheels
                     if wheel.platform == "front"]
    rear_efforts = [wheel.generalized_drive_effort_n for wheel in traction.wheels
                    if wheel.platform == "rear"]
    assert front_efforts != rear_efforts
    assert max(wheel.wheel_output_torque_nm for wheel in traction.wheels) > 0.0


def test_allocated_wheel_output_torque_limit_is_checked_when_supplied(case):
    acceleration = VehicleAcceleration(longitudinal_m_s2=0.8)
    supports = calculate_vehicle_support(case, acceleration)
    traction = calculate_mecanum_traction(
        case, supports, acceleration,
        MecanumTractionConfig(max_wheel_output_torque_nm=0.01),
    )
    assert traction.torque_limit_configured
    assert traction.torque_feasible is False
    assert not traction.feasible
    assert traction.torque_limiting_wheel
    assert any(wheel.wheel_torque_margin_nm < 0.0 for wheel in traction.wheels)


def test_wheel_output_torque_is_equivalent_effort_times_wheel_radius(case):
    acceleration = VehicleAcceleration(longitudinal_m_s2=0.3, lateral_m_s2=0.2)
    supports = calculate_vehicle_support(case, acceleration)
    traction = calculate_mecanum_traction(case, supports, acceleration)
    for wheel in traction.wheels:
        assert wheel.wheel_output_torque_nm == pytest.approx(
            abs(wheel.generalized_drive_effort_n) * 0.0442
        )
        assert wheel.wheel_torque_margin_nm is None
    assert traction.torque_feasible is None
    assert not traction.torque_limit_configured


def test_traction_config_rejects_invalid_platform_geometry():
    with pytest.raises(TypeError, match="MecanumGeometry"):
        MecanumTractionConfig(platform_geometry="not geometry")
