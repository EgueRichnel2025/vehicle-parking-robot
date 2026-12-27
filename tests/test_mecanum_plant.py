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


def test_imu_and_external_pose_sensors_report_bias_noise_and_dropout():
    from src.simulation import ExternalPoseSensorConfig, ImuSensorConfig

    imu = ImuSensorConfig(gyro_bias_rad_s=0.03, gyro_noise_std_rad_s=0.0)
    reference = ExternalPoseSensorConfig(position_noise_std_m=0.0,
                                         heading_noise_std_rad=0.0)
    plant = DualMecanumPlant(GEOMETRY, GEOMETRY,
        MecanumPlantConfig(0.03), MecanumPlantConfig(0.03),
        seed=8, imu_config=imu, external_pose_config=reference)
    command = _drive(0.1)
    sample = plant.step(command, 0.02)
    assert sample.imu_yaw_rate_rad_s == pytest.approx(0.03, abs=1e-10)
    assert sample.external_pose is not None

    dropout_plant = DualMecanumPlant(GEOMETRY, GEOMETRY,
        MecanumPlantConfig(0.03), MecanumPlantConfig(0.03),
        seed=9,
        imu_config=ImuSensorConfig(dropout_probability=0.9),
        external_pose_config=ExternalPoseSensorConfig(dropout_probability=0.9))
    samples = [dropout_plant.step(command, 0.02) for _ in range(100)]
    assert any(item.imu_yaw_rate_rad_s is None for item in samples)
    assert any(item.external_pose is None for item in samples)
    assert any(item.imu_yaw_rate_rad_s is not None for item in samples)
    assert any(item.external_pose is not None for item in samples)


def test_sensor_dropout_probabilities_must_be_valid():
    from src.simulation import ExternalPoseSensorConfig, ImuSensorConfig

    with pytest.raises(ValueError):
        ImuSensorConfig(dropout_probability=1.0)
    with pytest.raises(ValueError):
        ExternalPoseSensorConfig(heading_noise_std_rad=-0.1)


def test_plant_supports_persistent_sensor_outage_and_recovery():
    from src.simulation import ExternalPoseSensorConfig, ImuSensorConfig

    plant = DualMecanumPlant(
        GEOMETRY, GEOMETRY,
        MecanumPlantConfig(0.03), MecanumPlantConfig(0.03), seed=101,
        imu_config=ImuSensorConfig(),
        external_pose_config=ExternalPoseSensorConfig(),
    )
    command = _drive(0.1)
    healthy = plant.step(command, 0.02)
    assert healthy.imu_yaw_rate_rad_s is not None
    assert healthy.external_pose is not None

    plant.set_sensor_availability(imu=False, external_pose=False)
    outage = plant.step(command, 0.02)
    assert outage.imu_yaw_rate_rad_s is None
    assert outage.external_pose is None

    plant.set_sensor_availability(imu=True, external_pose=False)
    partial = plant.step(command, 0.02)
    assert partial.imu_yaw_rate_rad_s is not None
    assert partial.external_pose is None

    plant.set_sensor_availability(imu=True, external_pose=True)
    recovered = plant.step(command, 0.02)
    assert recovered.imu_yaw_rate_rad_s is not None
    assert recovered.external_pose is not None


def test_body_acceleration_is_estimated_from_ground_effective_wheel_motion():
    mobility = DualPlatformMobilityController(
        GEOMETRY, GEOMETRY, TwistAccelerationLimits(100.0, 100.0), 10.0
    )
    plant = DualMecanumPlant(
        GEOMETRY, GEOMETRY,
        MecanumPlantConfig(actuator_time_constant_s=0.05),
        MecanumPlantConfig(actuator_time_constant_s=0.05),
    )
    command = mobility.command(BodyTwist(vx_m_s=0.2), 0.02)
    first = plant.step(command, 0.02)
    second = plant.step(command, 0.02)
    assert first.front_acceleration.longitudinal_m_s2 == 0.0
    assert second.front_acceleration.longitudinal_m_s2 > 0.0
    assert second.front_acceleration.longitudinal_m_s2 == pytest.approx(
        second.rear_acceleration.longitudinal_m_s2
    )
    assert second.front_acceleration.lateral_m_s2 == pytest.approx(0.0, abs=1e-10)


def test_body_acceleration_includes_rotating_frame_centripetal_term():
    mobility = DualPlatformMobilityController(
        GEOMETRY, GEOMETRY, TwistAccelerationLimits(100.0, 100.0), 10.0
    )
    plant = DualMecanumPlant(
        GEOMETRY, GEOMETRY,
        MecanumPlantConfig(actuator_time_constant_s=0.005),
        MecanumPlantConfig(actuator_time_constant_s=0.005),
    )
    command = mobility.command(BodyTwist(vx_m_s=0.2, yaw_rate_rad_s=0.4), 0.02)
    samples = [plant.step(command, 0.02) for _ in range(120)]
    steady = samples[-1]
    assert steady.front_acceleration.lateral_m_s2 == pytest.approx(0.08, abs=0.015)
    assert steady.front_acceleration.longitudinal_m_s2 == pytest.approx(0.0, abs=0.015)
