# SPDX-License-Identifier: Apache-2.0
import pytest

from src.mobility import MecanumGeometry, WheelSpeeds
from src.simulation import DualMecanumPlant, MecanumPlantConfig
from src.control import DualPlatformMobilityController
from src.mobility import TwistAccelerationLimits, BodyTwist


GEOMETRY = MecanumGeometry(0.0442, 0.18, 0.17)


def _drive(speed=1.0):
    mobility = DualPlatformMobilityController(GEOMETRY, GEOMETRY,
        TwistAccelerationLimits(100.0, 100.0), 10.0)
    return mobility.command(BodyTwist(vx_m_s=speed), 1.0)


def test_actuator_lag_and_command_delay_are_applied():
    plant = DualMecanumPlant(GEOMETRY, GEOMETRY,
        MecanumPlantConfig(0.1, 0.04), MecanumPlantConfig(0.1, 0.04))
    command = _drive(0.2)
    first = plant.step(command, 0.02)
    second = plant.step(command, 0.02)
    third = plant.step(command, 0.02)
    assert max(abs(v) for v in first.front_actual_wheels.as_dict().values()) == 0.0
    assert max(abs(v) for v in second.front_actual_wheels.as_dict().values()) == 0.0
    assert max(abs(v) for v in third.front_actual_wheels.as_dict().values()) > 0.0
    assert max(abs(v) for v in third.front_actual_wheels.as_dict().values()) < max(
        abs(v) for v in command.front.wheel_speeds.as_dict().values())


def test_encoder_noise_is_reproducible_with_fixed_seed():
    config = MecanumPlantConfig(0.05, 0.0, 0.04)
    first = DualMecanumPlant(GEOMETRY, GEOMETRY, config, config, seed=17)
    second = DualMecanumPlant(GEOMETRY, GEOMETRY, config, config, seed=17)
    command = _drive(0.15)
    for _ in range(3):
        a = first.step(command, 0.02)
        b = second.step(command, 0.02)
        assert a.front_encoder_wheels == b.front_encoder_wheels
        assert a.rear_encoder_wheels == b.rear_encoder_wheels
    assert a.front_encoder_wheels != a.front_actual_wheels


def test_wheel_slip_reduces_true_motion_but_not_shaft_encoder_rate():
    no_slip = DualMecanumPlant(GEOMETRY, GEOMETRY, MecanumPlantConfig(0.03), MecanumPlantConfig(0.03), 5)
    slip_cfg = MecanumPlantConfig(0.03, wheel_slip_ratios=(0.2, 0.2, 0.2, 0.2))
    with_slip = DualMecanumPlant(GEOMETRY, GEOMETRY, slip_cfg, slip_cfg, 5)
    command = _drive(0.2)
    for _ in range(100):
        reference = no_slip.step(command, 0.02)
        slipped = with_slip.step(command, 0.02)
    assert slipped.front_true_pose.x_m < reference.front_true_pose.x_m
    assert slipped.front_actual_wheels == pytest.approx(reference.front_actual_wheels)
    assert slipped.front_encoder_wheels == pytest.approx(reference.front_encoder_wheels)


def test_plant_rejects_invalid_slip_and_invalid_timestep():
    with pytest.raises(ValueError):
        MecanumPlantConfig(wheel_slip_ratios=(0.0, 0.0, 1.0, 0.0))
    plant = DualMecanumPlant(GEOMETRY, GEOMETRY)
    with pytest.raises(ValueError):
        plant.step(_drive(0.1), 0.0)
