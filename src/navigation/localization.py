# SPDX-License-Identifier: Apache-2.0
"""Planar EKF-style fusion of Mecanum odometry, IMU yaw rate and absolute pose.

The estimator is intended for deterministic simulation and software integration.
It is not a substitute for a calibrated, time-synchronized localization stack.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from src.mobility import BodyTwist, Pose2D, wrap_angle


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _nonnegative(value: float, name: str) -> float:
    result = _finite(value, name)
    if result < 0.0:
        raise ValueError(f"{name} must be nonnegative")
    return result


def _positive(value: float, name: str) -> float:
    result = _finite(value, name)
    if result <= 0.0:
        raise ValueError(f"{name} must be greater than zero")
    return result


@dataclass(frozen=True, slots=True)
class LocalizationConfig:
    initial_position_variance_m2: float = 0.0025
    initial_heading_variance_rad2: float = math.radians(5.0) ** 2
    initial_gyro_bias_variance_rad2_s2: float = 0.0025
    position_process_variance_m2_s: float = 2.5e-3
    heading_process_variance_rad2_s: float = 1.0e-4
    gyro_rate_process_variance_rad2_s2: float = 2.5e-5
    gyro_bias_random_walk_variance_rad2_s3: float = 1.0e-6
    external_position_variance_m2: float = 0.0004
    external_heading_variance_rad2: float = math.radians(1.5) ** 2
    maximum_external_innovation_squared: float = 16.27

    def __post_init__(self) -> None:
        nonnegative_fields = (
            "position_process_variance_m2_s",
            "heading_process_variance_rad2_s",
            "gyro_rate_process_variance_rad2_s2",
            "gyro_bias_random_walk_variance_rad2_s3",
        )
        positive_fields = (
            "initial_position_variance_m2",
            "initial_heading_variance_rad2",
            "initial_gyro_bias_variance_rad2_s2",
            "external_position_variance_m2",
            "external_heading_variance_rad2",
            "maximum_external_innovation_squared",
        )
        for name in nonnegative_fields:
            object.__setattr__(self, name, _nonnegative(getattr(self, name), name))
        for name in positive_fields:
            object.__setattr__(self, name, _positive(getattr(self, name), name))


@dataclass(frozen=True, slots=True)
class LocalizationReading:
    pose: Pose2D
    estimated_yaw_rate_rad_s: float
    estimated_gyro_bias_rad_s: float
    position_std_m: float
    heading_std_rad: float
    gyro_bias_std_rad_s: float
    imu_used: bool
    external_pose_used: bool
    external_pose_rejected: bool
    external_innovation_squared: float | None


class PlanarLocalizationFilter:
    """Four-state EKF-like filter: world x/y/yaw and z-gyro bias.

    Wheel kinematics provide body-frame translation and a fallback yaw rate.
    When available, the IMU replaces the wheel yaw-rate input after subtracting
    the estimated gyro bias. An absolute planar pose measurement corrects
    accumulated drift and makes gyro bias observable over time.
    """

    def __init__(self, initial_pose: Pose2D | None = None,
                 config: LocalizationConfig = LocalizationConfig()) -> None:
        self.config = config
        pose = initial_pose or Pose2D()
        self._state = [pose.x_m, pose.y_m, pose.yaw_rad, 0.0]
        self._covariance = [
            [config.initial_position_variance_m2, 0.0, 0.0, 0.0],
            [0.0, config.initial_position_variance_m2, 0.0, 0.0],
            [0.0, 0.0, config.initial_heading_variance_rad2, 0.0],
            [0.0, 0.0, 0.0, config.initial_gyro_bias_variance_rad2_s2],
        ]
        self._last_reading = LocalizationReading(
            pose, 0.0, 0.0,
            math.sqrt(config.initial_position_variance_m2),
            math.sqrt(config.initial_heading_variance_rad2),
            math.sqrt(config.initial_gyro_bias_variance_rad2_s2),
            False, False, False, None,
        )

    @property
    def pose(self) -> Pose2D:
        return Pose2D(self._state[0], self._state[1], self._state[2])

    @property
    def covariance(self) -> tuple[tuple[float, ...], ...]:
        return tuple(tuple(row) for row in self._covariance)

    @property
    def last_reading(self) -> LocalizationReading:
        return self._last_reading

    def reset(self, pose: Pose2D | None = None) -> None:
        fresh = PlanarLocalizationFilter(pose, self.config)
        self._state = fresh._state
        self._covariance = fresh._covariance
        self._last_reading = fresh._last_reading

    def update(self, wheel_twist: BodyTwist, dt_s: float,
               imu_yaw_rate_rad_s: float | None = None,
               external_pose: Pose2D | None = None) -> LocalizationReading:
        dt = _positive(dt_s, "dt_s")
        imu_used = imu_yaw_rate_rad_s is not None
        gyro_measurement = (
            _finite(imu_yaw_rate_rad_s, "imu_yaw_rate_rad_s")
            if imu_used else wheel_twist.yaw_rate_rad_s
        )
        self._predict(wheel_twist, gyro_measurement, dt, imu_used)

        innovation_squared: float | None = None
        external_used = False
        external_rejected = False
        if external_pose is not None:
            innovation_squared = self._external_update(external_pose)
            external_rejected = innovation_squared > self.config.maximum_external_innovation_squared
            external_used = not external_rejected

        self._state[2] = wrap_angle(self._state[2])
        self._stabilize_covariance()
        covariance = self._covariance
        reading = LocalizationReading(
            pose=self.pose,
            estimated_yaw_rate_rad_s=gyro_measurement - self._state[3] if imu_used else wheel_twist.yaw_rate_rad_s,
            estimated_gyro_bias_rad_s=self._state[3],
            position_std_m=math.sqrt(max(covariance[0][0], covariance[1][1])),
            heading_std_rad=math.sqrt(covariance[2][2]),
            gyro_bias_std_rad_s=math.sqrt(covariance[3][3]),
            imu_used=imu_used,
            external_pose_used=external_used,
            external_pose_rejected=external_rejected,
            external_innovation_squared=innovation_squared,
        )
        self._last_reading = reading
        return reading

    def _predict(self, wheel_twist: BodyTwist, gyro_measurement: float,
                 dt: float, imu_used: bool) -> None:
        x, y, yaw, bias = self._state
        omega = gyro_measurement - bias if imu_used else wheel_twist.yaw_rate_rad_s
        mid_yaw = yaw + 0.5 * omega * dt
        cos_yaw, sin_yaw = math.cos(mid_yaw), math.sin(mid_yaw)
        world_vx = cos_yaw * wheel_twist.vx_m_s - sin_yaw * wheel_twist.vy_m_s
        world_vy = sin_yaw * wheel_twist.vx_m_s + cos_yaw * wheel_twist.vy_m_s
        self._state = [x + world_vx * dt, y + world_vy * dt,
                       wrap_angle(yaw + omega * dt), bias]

        d_vx_d_yaw = -sin_yaw * wheel_twist.vx_m_s - cos_yaw * wheel_twist.vy_m_s
        d_vy_d_yaw = cos_yaw * wheel_twist.vx_m_s - sin_yaw * wheel_twist.vy_m_s
        f = [
            [1.0, 0.0, d_vx_d_yaw * dt, -0.5 * d_vx_d_yaw * dt * dt if imu_used else 0.0],
            [0.0, 1.0, d_vy_d_yaw * dt, -0.5 * d_vy_d_yaw * dt * dt if imu_used else 0.0],
            [0.0, 0.0, 1.0, -dt if imu_used else 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ]
        fp = _matmul(f, self._covariance)
        predicted = _matmul(fp, _transpose(f))
        q = self.config
        predicted[0][0] += q.position_process_variance_m2_s * dt
        predicted[1][1] += q.position_process_variance_m2_s * dt
        predicted[2][2] += (
            q.heading_process_variance_rad2_s +
            (q.gyro_rate_process_variance_rad2_s2 * dt if imu_used else 0.0)
        ) * dt
        predicted[3][3] += q.gyro_bias_random_walk_variance_rad2_s3 * dt
        self._covariance = predicted

    def _external_update(self, measured_pose: Pose2D) -> float:
        innovation = [
            measured_pose.x_m - self._state[0],
            measured_pose.y_m - self._state[1],
            wrap_angle(measured_pose.yaw_rad - self._state[2]),
        ]
        r = (
            self.config.external_position_variance_m2,
            self.config.external_position_variance_m2,
            self.config.external_heading_variance_rad2,
        )
        s = [[self._covariance[row][column] + (r[row] if row == column else 0.0)
              for column in range(3)] for row in range(3)]
        inverse_s = _inverse_3x3(s)
        nis = sum(innovation[i] * inverse_s[i][j] * innovation[j]
                  for i in range(3) for j in range(3))
        if nis > self.config.maximum_external_innovation_squared:
            return nis

        # K = P H^T (H P H^T + R)^-1, with H selecting x/y/yaw.
        gain = [[sum(self._covariance[row][k] * inverse_s[k][column]
                     for k in range(3)) for column in range(3)] for row in range(4)]
        prior = [row[:] for row in self._covariance]
        for row in range(4):
            self._state[row] += sum(gain[row][column] * innovation[column] for column in range(3))

        # Joseph-form covariance update is more numerically robust than P-KHP.
        identity_minus_kh = [
            [1.0 if row == column else 0.0 for column in range(4)]
            for row in range(4)
        ]
        for row in range(4):
            for column in range(3):
                identity_minus_kh[row][column] -= gain[row][column]
        first = _matmul(identity_minus_kh, prior)
        updated = _matmul(first, _transpose(identity_minus_kh))
        for row in range(4):
            for column in range(4):
                updated[row][column] += sum(
                    gain[row][axis] * r[axis] * gain[column][axis]
                    for axis in range(3)
                )
        self._covariance = updated
        return nis

    def _stabilize_covariance(self) -> None:
        for row in range(4):
            for column in range(row, 4):
                average = 0.5 * (self._covariance[row][column] + self._covariance[column][row])
                self._covariance[row][column] = average
                self._covariance[column][row] = average
        for index in range(4):
            self._covariance[index][index] = max(self._covariance[index][index], 1e-12)


def _transpose(matrix: list[list[float]]) -> list[list[float]]:
    return [list(row) for row in zip(*matrix, strict=True)]


def _matmul(left: list[list[float]], right: list[list[float]]) -> list[list[float]]:
    return [[sum(left[i][k] * right[k][j] for k in range(len(right)))
             for j in range(len(right[0]))] for i in range(len(left))]


def _inverse_3x3(matrix: list[list[float]]) -> list[list[float]]:
    a, b, c = matrix[0]
    d, e, f = matrix[1]
    g, h, i = matrix[2]
    cofactors = [
        [e * i - f * h, c * h - b * i, b * f - c * e],
        [f * g - d * i, a * i - c * g, c * d - a * f],
        [d * h - e * g, b * g - a * h, a * e - b * d],
    ]
    determinant = a * cofactors[0][0] + b * cofactors[1][0] + c * cofactors[2][0]
    if not math.isfinite(determinant) or abs(determinant) < 1e-18:
        raise ValueError("external pose innovation covariance is singular")
    return [[value / determinant for value in row] for row in cofactors]
