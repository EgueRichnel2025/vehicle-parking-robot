# SPDX-License-Identifier: Apache-2.0
"""Motor-side operating-point tests for the eight Mecanum traction drives."""
from __future__ import annotations

import pytest

from src.mobility import BodyTwist, MecanumGeometry
from src.simulation import (
    MecanumDriveConfig,
    VehicleAcceleration,
    VehicleLoadCase,
    calculate_mecanum_drive_envelope,
    calculate_mecanum_traction,
    calculate_vehicle_support,
    four_corner_supports,
)


@pytest.fixture

def drive_inputs():
    geometry = MecanumGeometry(0.0442, 0.180, 0.170)
    load_case = VehicleLoadCase(
        mass_kg=1268.5,
        cg_x_m=0.272,
        cg_y_m=0.0,
        cg_height_m=0.55,
        supports=four_corner_supports(
            wheelbase_m=2.72, front_track_m=1.593, rear_track_m=1.603,
            stiffness_n_m=1_000_000.0, capacity_n=9_000.0,
        ),
    )
    acceleration = VehicleAcceleration(longitudinal_m_s2=0.35, lateral_m_s2=0.12)
    support = calculate_vehicle_support(load_case, acceleration)
    traction = calculate_mecanum_traction(load_case, support, acceleration)
    return geometry, traction


def test_drive_envelope_maps_wheel_demand_through_ratio_and_efficiency(drive_inputs):
    geometry, traction = drive_inputs
    ratio = 12.0
    efficiency = 0.84
    result = calculate_mecanum_drive_envelope(
        traction,
        BodyTwist(vx_m_s=0.8, vy_m_s=0.15, yaw_rate_rad_s=0.1),
        BodyTwist(vx_m_s=0.8, vy_m_s=0.15, yaw_rate_rad_s=0.1),
        geometry,
        MecanumDriveConfig(ratio, efficiency),
    )
    assert len(result.wheels) == 8
    assert result.feasible is None
    assert not result.motor_limits_configured
    for point in result.wheels:
        assert point.motor_speed_rad_s == pytest.approx(point.wheel_speed_rad_s * ratio)
        assert point.required_motor_torque_nm == pytest.approx(
            point.wheel_output_torque_nm / (ratio * efficiency)
        )
        assert point.required_motor_mechanical_power_w * efficiency == pytest.approx(
            point.wheel_mechanical_power_w
        )
        assert point.motor_torque_margin_nm is None
        assert point.motor_speed_margin_rpm is None
        assert point.motor_power_margin_w is None


def test_reduction_ratio_trades_motor_torque_for_motor_speed(drive_inputs):
    geometry, traction = drive_inputs
    twists = BodyTwist(vx_m_s=1.0, vy_m_s=0.2, yaw_rate_rad_s=0.15)
    low = calculate_mecanum_drive_envelope(
        traction, twists, twists, geometry, MecanumDriveConfig(8.0, 0.9),
    )
    high = calculate_mecanum_drive_envelope(
        traction, twists, twists, geometry, MecanumDriveConfig(16.0, 0.9),
    )
    assert high.maximum_required_motor_torque_nm == pytest.approx(
        low.maximum_required_motor_torque_nm / 2.0
    )
    assert high.maximum_motor_speed_rpm == pytest.approx(
        low.maximum_motor_speed_rpm * 2.0
    )
    assert high.maximum_required_motor_mechanical_power_w == pytest.approx(
        low.maximum_required_motor_mechanical_power_w
    )


def test_individual_motor_limits_are_checked(drive_inputs):
    geometry, traction = drive_inputs
    moving = BodyTwist(vx_m_s=1.0)
    unconstrained = calculate_mecanum_drive_envelope(
        traction, moving, moving, geometry, MecanumDriveConfig(10.0, 0.85),
    )
    result = calculate_mecanum_drive_envelope(
        traction, moving, moving, geometry,
        MecanumDriveConfig(
            10.0, 0.85,
            motor_torque_limit_nm=unconstrained.maximum_required_motor_torque_nm * 0.9,
            motor_speed_limit_rpm=unconstrained.maximum_motor_speed_rpm * 0.9,
            motor_mechanical_power_limit_w=(
                unconstrained.maximum_required_motor_mechanical_power_w * 0.9
            ),
        ),
    )
    assert result.feasible is False
    assert "motor torque exceeded" in result.reason
    assert "motor speed exceeded" in result.reason
    assert "motor mechanical power exceeded" in result.reason
    assert min(point.motor_torque_margin_nm for point in result.wheels) < 0.0
    assert min(point.motor_speed_margin_rpm for point in result.wheels) < 0.0
    assert min(point.motor_power_margin_w for point in result.wheels) < 0.0


def test_configured_motor_limits_can_pass(drive_inputs):
    geometry, traction = drive_inputs
    moving = BodyTwist(vx_m_s=0.5)
    baseline = calculate_mecanum_drive_envelope(
        traction, moving, moving, geometry, MecanumDriveConfig(10.0, 0.9),
    )
    result = calculate_mecanum_drive_envelope(
        traction, moving, moving, geometry,
        MecanumDriveConfig(
            10.0, 0.9,
            motor_torque_limit_nm=baseline.maximum_required_motor_torque_nm * 1.1,
            motor_speed_limit_rpm=baseline.maximum_motor_speed_rpm * 1.1,
            motor_mechanical_power_limit_w=baseline.maximum_required_motor_mechanical_power_w * 1.1,
        ),
    )
    assert result.feasible is True
    assert result.reason == "all configured motor-side screening limits are satisfied"


def test_zero_speed_keeps_torque_demand_but_zero_mechanical_power(drive_inputs):
    geometry, traction = drive_inputs
    result = calculate_mecanum_drive_envelope(
        traction, BodyTwist(), BodyTwist(), geometry, MecanumDriveConfig(10.0, 0.8),
    )
    assert result.maximum_motor_speed_rpm == pytest.approx(0.0)
    assert result.maximum_required_motor_mechanical_power_w == pytest.approx(0.0)
    assert result.maximum_required_motor_torque_nm > 0.0


@pytest.mark.parametrize("ratio", [0.0, -1.0, float("nan")])
def test_config_rejects_invalid_reduction_ratio(ratio):
    with pytest.raises(ValueError, match="reduction_ratio"):
        MecanumDriveConfig(ratio, 0.9)


@pytest.mark.parametrize("efficiency", [0.0, -0.1, 1.01, float("nan")])
def test_config_rejects_invalid_gearbox_efficiency(efficiency):
    with pytest.raises(ValueError, match="gearbox_efficiency"):
        MecanumDriveConfig(10.0, efficiency)


@pytest.mark.parametrize("field", [
    "motor_torque_limit_nm", "motor_speed_limit_rpm", "motor_mechanical_power_limit_w",
])
def test_config_rejects_nonpositive_motor_limits(field):
    with pytest.raises(ValueError, match=field):
        MecanumDriveConfig(10.0, 0.9, **{field: 0.0})


def test_envelope_rejects_unknown_input_types(drive_inputs):
    geometry, traction = drive_inputs
    with pytest.raises(TypeError, match="MecanumTractionResult"):
        calculate_mecanum_drive_envelope(
            object(), BodyTwist(), BodyTwist(), geometry, MecanumDriveConfig(10.0, 0.9),
        )



def test_duty_accumulator_computes_time_weighted_torque_speed_and_energy(drive_inputs):
    from src.simulation import MecanumDriveDutyAccumulator

    geometry, traction = drive_inputs
    moving = BodyTwist(vx_m_s=0.75, vy_m_s=0.1)
    stopped = BodyTwist()
    config = MecanumDriveConfig(12.0, 0.85)
    moving_envelope = calculate_mecanum_drive_envelope(
        traction, moving, moving, geometry, config,
    )
    stopped_envelope = calculate_mecanum_drive_envelope(
        traction, stopped, stopped, geometry, config,
    )
    accumulator = MecanumDriveDutyAccumulator()
    accumulator.add(moving_envelope, 0.25)
    accumulator.add(stopped_envelope, 0.75)
    summary = accumulator.summary()
    assert summary.sample_count == 2
    assert summary.duration_s == pytest.approx(1.0)
    assert len(summary.wheels) == 8
    moving_by_name = {wheel.wheel_name: wheel for wheel in moving_envelope.wheels}
    stopped_by_name = {wheel.wheel_name: wheel for wheel in stopped_envelope.wheels}
    for duty in summary.wheels:
        moving_wheel = moving_by_name[duty.wheel_name]
        stopped_wheel = stopped_by_name[duty.wheel_name]
        expected_torque = moving_wheel.required_motor_torque_nm
        assert duty.peak_motor_torque_nm == pytest.approx(expected_torque)
        assert duty.rms_motor_torque_nm == pytest.approx(expected_torque)
        assert duty.mean_absolute_motor_torque_nm == pytest.approx(expected_torque)
        assert duty.peak_motor_speed_rpm == pytest.approx(moving_wheel.motor_speed_rpm)
        assert duty.mean_absolute_motor_speed_rpm == pytest.approx(
            abs(moving_wheel.motor_speed_rpm) * 0.25
        )
        assert duty.peak_motor_mechanical_power_w == pytest.approx(
            moving_wheel.required_motor_mechanical_power_w
        )
        assert duty.mechanical_energy_j == pytest.approx(
            moving_wheel.required_motor_mechanical_power_w * 0.25
            + stopped_wheel.required_motor_mechanical_power_w * 0.75
        )


def test_duty_accumulator_empty_summary_is_explicit():
    from src.simulation import MecanumDriveDutyAccumulator

    summary = MecanumDriveDutyAccumulator().summary()
    assert summary.sample_count == 0
    assert summary.duration_s == 0.0
    assert summary.wheels == ()


def test_duty_accumulator_rejects_invalid_intervals(drive_inputs):
    from src.simulation import MecanumDriveDutyAccumulator

    geometry, traction = drive_inputs
    envelope = calculate_mecanum_drive_envelope(
        traction, BodyTwist(), BodyTwist(), geometry, MecanumDriveConfig(10.0, 0.9),
    )
    accumulator = MecanumDriveDutyAccumulator()
    for dt in (0.0, -0.1, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="dt_s"):
            accumulator.add(envelope, dt)
    with pytest.raises(TypeError, match="MecanumDriveEnvelopeResult"):
        accumulator.add(object(), 0.02)


def test_duty_accumulator_rejects_duplicate_wheel_samples(drive_inputs):
    from dataclasses import replace
    from src.simulation import MecanumDriveDutyAccumulator

    geometry, traction = drive_inputs
    envelope = calculate_mecanum_drive_envelope(
        traction, BodyTwist(), BodyTwist(), geometry, MecanumDriveConfig(10.0, 0.9),
    )
    malformed = replace(envelope, wheels=envelope.wheels[:-1] + (envelope.wheels[0],))
    with pytest.raises(ValueError, match="duplicate wheel"):
        MecanumDriveDutyAccumulator().add(malformed, 0.02)
