# SPDX-License-Identifier: Apache-2.0
"""Mecanum wheel plant with command latency, actuator lag, slip and encoder noise.

The model is deliberately compact and deterministic under a fixed seed. It is
an integration-test plant, not a validated tire/vehicle dynamics model.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import random

from src.control.dual_platform_mobility import DualPlatformDriveCommand
from src.mobility import BodyTwist, MecanumGeometry, MecanumKinematics, MecanumOdometry, Pose2D, WheelSpeeds


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


@dataclass(frozen=True, slots=True)
class MecanumPlantConfig:
    actuator_time_constant_s: float = 0.08
    command_delay_s: float = 0.0
    encoder_noise_std_rad_s: float = 0.0
    wheel_slip_ratios: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)

    def __post_init__(self) -> None:
        tau = _finite(self.actuator_time_constant_s, "actuator_time_constant_s")
        delay = _finite(self.command_delay_s, "command_delay_s")
        noise = _finite(self.encoder_noise_std_rad_s, "encoder_noise_std_rad_s")
        if tau <= 0.0 or delay < 0.0 or noise < 0.0:
            raise ValueError("time constant must be positive; delay and encoder noise must be nonnegative")
        slips = tuple(_finite(value, "wheel_slip_ratio") for value in self.wheel_slip_ratios)
        if len(slips) != 4 or any(value < 0.0 or value >= 1.0 for value in slips):
            raise ValueError("wheel_slip_ratios must contain four values in [0, 1)")
        object.__setattr__(self, "actuator_time_constant_s", tau)
        object.__setattr__(self, "command_delay_s", delay)
        object.__setattr__(self, "encoder_noise_std_rad_s", noise)
        object.__setattr__(self, "wheel_slip_ratios", slips)


@dataclass(frozen=True, slots=True)
class ImuSensorConfig:
    gyro_bias_rad_s: float = 0.0
    gyro_noise_std_rad_s: float = 0.0
    dropout_probability: float = 0.0

    def __post_init__(self) -> None:
        bias = _finite(self.gyro_bias_rad_s, "gyro_bias_rad_s")
        noise = _finite(self.gyro_noise_std_rad_s, "gyro_noise_std_rad_s")
        dropout = _finite(self.dropout_probability, "dropout_probability")
        if noise < 0.0 or not 0.0 <= dropout < 1.0:
            raise ValueError("IMU noise must be nonnegative and dropout probability in [0, 1)")
        object.__setattr__(self, "gyro_bias_rad_s", bias)
        object.__setattr__(self, "gyro_noise_std_rad_s", noise)
        object.__setattr__(self, "dropout_probability", dropout)


@dataclass(frozen=True, slots=True)
class ExternalPoseSensorConfig:
    position_noise_std_m: float = 0.0
    heading_noise_std_rad: float = 0.0
    dropout_probability: float = 0.0

    def __post_init__(self) -> None:
        position_noise = _finite(self.position_noise_std_m, "position_noise_std_m")
        heading_noise = _finite(self.heading_noise_std_rad, "heading_noise_std_rad")
        dropout = _finite(self.dropout_probability, "dropout_probability")
        if position_noise < 0.0 or heading_noise < 0.0 or not 0.0 <= dropout < 1.0:
            raise ValueError("reference noise must be nonnegative and dropout probability in [0, 1)")
        object.__setattr__(self, "position_noise_std_m", position_noise)
        object.__setattr__(self, "heading_noise_std_rad", heading_noise)
        object.__setattr__(self, "dropout_probability", dropout)


@dataclass(frozen=True, slots=True)
class PlanarBodyAcceleration:
    """Planar inertial acceleration resolved in the moving body frame."""

    longitudinal_m_s2: float = 0.0
    lateral_m_s2: float = 0.0
    yaw_acceleration_rad_s2: float = 0.0

    def __post_init__(self) -> None:
        for name in ("longitudinal_m_s2", "lateral_m_s2", "yaw_acceleration_rad_s2"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))


@dataclass(frozen=True, slots=True)
class PlantFeedback:
    front_encoder_wheels: WheelSpeeds
    rear_encoder_wheels: WheelSpeeds
    front_true_pose: Pose2D
    rear_true_pose: Pose2D
    front_actual_wheels: WheelSpeeds
    rear_actual_wheels: WheelSpeeds
    imu_yaw_rate_rad_s: float | None
    external_pose: Pose2D | None
    front_body_twist: BodyTwist = BodyTwist()
    rear_body_twist: BodyTwist = BodyTwist()
    front_acceleration: PlanarBodyAcceleration = PlanarBodyAcceleration()
    rear_acceleration: PlanarBodyAcceleration = PlanarBodyAcceleration()


class _SingleMecanumPlant:
    def __init__(self, geometry: MecanumGeometry, config: MecanumPlantConfig,
                 rng: random.Random) -> None:
        self.kinematics = MecanumKinematics(geometry)
        self.truth = MecanumOdometry(self.kinematics)
        self.config = config
        self.rng = rng
        self.actual = WheelSpeeds(0.0, 0.0, 0.0, 0.0)
        self._delay_steps: int | None = None
        self._delay_queue: deque[WheelSpeeds] = deque()
        self._previous_ground_twist: BodyTwist | None = None

    @staticmethod
    def _zero() -> WheelSpeeds:
        return WheelSpeeds(0.0, 0.0, 0.0, 0.0)

    def step(
        self, command: WheelSpeeds, dt_s: float
    ) -> tuple[WheelSpeeds, WheelSpeeds, Pose2D, float, BodyTwist, PlanarBodyAcceleration]:
        dt = _finite(dt_s, "dt_s")
        if dt <= 0.0:
            raise ValueError("dt_s must be greater than zero")
        delay_steps = int(math.ceil(self.config.command_delay_s / dt - 1e-12))
        if delay_steps != self._delay_steps:
            self._delay_steps = delay_steps
            self._delay_queue = deque(self._zero() for _ in range(delay_steps))
        if delay_steps:
            delayed = self._delay_queue.popleft()
            self._delay_queue.append(command)
        else:
            delayed = command

        alpha = 1.0 - math.exp(-dt / self.config.actuator_time_constant_s)
        old_values = self.actual.as_dict()
        requested = delayed.as_dict()
        new_values = {
            name: old_values[name] + alpha * (requested[name] - old_values[name])
            for name in old_values
        }
        self.actual = WheelSpeeds.from_mapping(new_values)

        # Slip reduces ground-effective rolling speed but does not reduce the
        # motor-shaft encoder rate, exposing the wheel-odometry blind spot.
        ground_values = {
            name: self.actual.as_dict()[name] * (1.0 - slip)
            for name, slip in zip(self.actual.as_dict(), self.config.wheel_slip_ratios, strict=True)
        }
        ground_wheels = WheelSpeeds.from_mapping(ground_values)
        ground_estimate = self.kinematics.forward(ground_wheels)
        twist = ground_estimate.twist
        previous = self._previous_ground_twist
        if previous is None:
            acceleration = PlanarBodyAcceleration()
        else:
            mean_vx = 0.5 * (twist.vx_m_s + previous.vx_m_s)
            mean_vy = 0.5 * (twist.vy_m_s + previous.vy_m_s)
            mean_yaw_rate = 0.5 * (twist.yaw_rate_rad_s + previous.yaw_rate_rad_s)
            # Convert body-component derivatives to inertial acceleration
            # components in the rotating body frame: a_x = u_dot - r*v,
            # a_y = v_dot + r*u.
            acceleration = PlanarBodyAcceleration(
                (twist.vx_m_s - previous.vx_m_s) / dt - mean_yaw_rate * mean_vy,
                (twist.vy_m_s - previous.vy_m_s) / dt + mean_yaw_rate * mean_vx,
                (twist.yaw_rate_rad_s - previous.yaw_rate_rad_s) / dt,
            )
        self._previous_ground_twist = twist
        self.truth.update(ground_wheels, dt)
        sigma = self.config.encoder_noise_std_rad_s
        measured = WheelSpeeds.from_mapping({
            name: value + (self.rng.gauss(0.0, sigma) if sigma else 0.0)
            for name, value in self.actual.as_dict().items()
        })
        return measured, self.actual, self.truth.pose, twist.yaw_rate_rad_s, twist, acceleration


class DualMecanumPlant:
    """Two independent wheel plants driven by the paired mobility controller."""

    def __init__(self, front_geometry: MecanumGeometry, rear_geometry: MecanumGeometry,
                 front_config: MecanumPlantConfig = MecanumPlantConfig(),
                 rear_config: MecanumPlantConfig = MecanumPlantConfig(),
                 seed: int = 20261227,
                 imu_config: ImuSensorConfig = ImuSensorConfig(),
                 external_pose_config: ExternalPoseSensorConfig = ExternalPoseSensorConfig()) -> None:
        randomizer = random.Random(seed)
        self.front = _SingleMecanumPlant(front_geometry, front_config, randomizer)
        self.rear = _SingleMecanumPlant(rear_geometry, rear_config, randomizer)
        self.randomizer = randomizer
        self.imu_config = imu_config
        self.external_pose_config = external_pose_config
        self._imu_enabled = True
        self._external_pose_enabled = True

    def set_sensor_availability(self, *, imu: bool | None = None,
                                external_pose: bool | None = None) -> None:
        """Inject a persistent sensor outage/recovery for fault simulations."""
        if imu is not None:
            self._imu_enabled = bool(imu)
        if external_pose is not None:
            self._external_pose_enabled = bool(external_pose)

    def step(self, command: DualPlatformDriveCommand, dt_s: float) -> PlantFeedback:
        (front_encoder, front_actual, front_truth, front_yaw_rate,
         front_twist, front_acceleration) = self.front.step(command.front.wheel_speeds, dt_s)
        (rear_encoder, rear_actual, rear_truth, rear_yaw_rate,
         rear_twist, rear_acceleration) = self.rear.step(command.rear.wheel_speeds, dt_s)
        imu = None
        if self._imu_enabled and self.randomizer.random() >= self.imu_config.dropout_probability:
            imu = 0.5 * (front_yaw_rate + rear_yaw_rate) + self.imu_config.gyro_bias_rad_s
            if self.imu_config.gyro_noise_std_rad_s:
                imu += self.randomizer.gauss(0.0, self.imu_config.gyro_noise_std_rad_s)

        external = None
        if self._external_pose_enabled and self.randomizer.random() >= self.external_pose_config.dropout_probability:
            external = Pose2D(
                0.5 * (front_truth.x_m + rear_truth.x_m),
                0.5 * (front_truth.y_m + rear_truth.y_m),
                front_truth.yaw_rad + 0.5 * (
                    (rear_truth.yaw_rad - front_truth.yaw_rad + math.pi) % (2.0 * math.pi) - math.pi
                ),
            )
            if self.external_pose_config.position_noise_std_m:
                external = Pose2D(
                    external.x_m + self.randomizer.gauss(0.0, self.external_pose_config.position_noise_std_m),
                    external.y_m + self.randomizer.gauss(0.0, self.external_pose_config.position_noise_std_m),
                    external.yaw_rad,
                )
            if self.external_pose_config.heading_noise_std_rad:
                external = Pose2D(
                    external.x_m, external.y_m,
                    external.yaw_rad + self.randomizer.gauss(0.0, self.external_pose_config.heading_noise_std_rad),
                )
        return PlantFeedback(
            front_encoder, rear_encoder, front_truth, rear_truth,
            front_actual, rear_actual, imu, external,
            front_twist, rear_twist, front_acceleration, rear_acceleration,
        )
