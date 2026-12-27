# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.mobility import BodyTwist, MecanumGeometry, MecanumKinematics, MecanumOdometry, Pose2D
from src.navigation import LocalizationConfig, PlanarLocalizationFilter


def test_wheel_only_prediction_integrates_straight_motion():
    estimator = PlanarLocalizationFilter(Pose2D())
    reading = None
    for _ in range(100):
        reading = estimator.update(BodyTwist(0.2, 0.0, 0.0), 0.02)
    assert reading is not None
    assert reading.pose.x_m == pytest.approx(0.4)
    assert reading.pose.y_m == pytest.approx(0.0, abs=1e-12)
    assert reading.pose.yaw_rad == pytest.approx(0.0, abs=1e-12)
    assert not reading.imu_used
    assert not reading.external_pose_used


def test_imu_yaw_rate_replaces_wheel_yaw_prediction():
    estimator = PlanarLocalizationFilter()
    for _ in range(100):
        reading = estimator.update(BodyTwist(0.0, 0.0, 0.5), 0.01, imu_yaw_rate_rad_s=0.1)
    assert reading.pose.yaw_rad == pytest.approx(0.1, abs=1e-9)
    assert reading.estimated_yaw_rate_rad_s == pytest.approx(0.1)


def test_external_pose_measurement_corrects_accumulated_slip_drift():
    estimator = PlanarLocalizationFilter()
    true_pose = Pose2D()
    dt = 0.02
    for _ in range(500):
        # Shaft encoders report 0.20 m/s while the ground moves at 0.16 m/s.
        true_pose = Pose2D(true_pose.x_m + 0.16 * dt, true_pose.y_m, true_pose.yaw_rad)
        reading = estimator.update(BodyTwist(0.20, 0.0, 0.0), dt,
                                   imu_yaw_rate_rad_s=0.0, external_pose=true_pose)
    wheel_only_x = 0.20 * 500 * dt
    assert abs(reading.pose.x_m - true_pose.x_m) < 0.01
    assert abs(wheel_only_x - true_pose.x_m) == pytest.approx(0.4)
    assert reading.external_pose_used
    assert reading.position_std_m < 0.03


def test_gyro_bias_is_estimated_from_absolute_heading_corrections():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    kinematics = MecanumKinematics(geometry)
    truth = MecanumOdometry(kinematics)
    estimator = PlanarLocalizationFilter()
    wheel_twist = BodyTwist(0.3, 0.0, 0.2)
    for _ in range(600):
        truth.update(kinematics.inverse(wheel_twist), 0.01)
        reading = estimator.update(wheel_twist, 0.01,
                                   imu_yaw_rate_rad_s=0.24,
                                   external_pose=truth.pose)
    assert reading.estimated_gyro_bias_rad_s == pytest.approx(0.04, abs=0.008)
    assert reading.pose.yaw_rad == pytest.approx(truth.pose.yaw_rad, abs=0.01)
    assert reading.gyro_bias_std_rad_s < 0.015


def test_heading_correction_wraps_at_pi_boundary():
    estimator = PlanarLocalizationFilter(Pose2D(yaw_rad=math.pi - 0.03))
    for _ in range(10):
        reading = estimator.update(BodyTwist(), 0.01, imu_yaw_rate_rad_s=0.0,
                                   external_pose=Pose2D(yaw_rad=-math.pi + 0.02))
    assert abs(reading.pose.yaw_rad) > 3.0
    assert abs((reading.pose.yaw_rad - (-math.pi + 0.02) + math.pi) % (2 * math.pi) - math.pi) < 0.01


def test_external_pose_outlier_is_rejected_and_does_not_jump_estimate():
    estimator = PlanarLocalizationFilter(Pose2D())
    estimator.update(BodyTwist(0.1, 0.0, 0.0), 0.1, imu_yaw_rate_rad_s=0.0,
                     external_pose=Pose2D(0.01, 0.0, 0.0))
    before = estimator.pose
    reading = estimator.update(BodyTwist(), 0.1, imu_yaw_rate_rad_s=0.0,
                               external_pose=Pose2D(50.0, -40.0, 2.0))
    assert reading.external_pose_rejected
    assert not reading.external_pose_used
    assert reading.external_innovation_squared > estimator.config.maximum_external_innovation_squared
    assert abs(reading.pose.x_m - before.x_m) < 0.01


def test_filter_remains_finite_through_imu_and_external_reference_dropout():
    estimator = PlanarLocalizationFilter()
    for index in range(500):
        reading = estimator.update(
            BodyTwist(0.1, 0.02, 0.03), 0.01,
            imu_yaw_rate_rad_s=0.03 if index % 7 else None,
            external_pose=Pose2D(0.1 * index * 0.01, 0.02 * index * 0.01, 0.03 * index * 0.01)
            if index % 13 else None,
        )
    assert all(math.isfinite(value) for value in (reading.pose.x_m, reading.pose.y_m,
                                                    reading.pose.yaw_rad,
                                                    reading.estimated_gyro_bias_rad_s))
    assert all(math.isfinite(value) for row in estimator.covariance for value in row)
    assert all(estimator.covariance[i][i] > 0 for i in range(4))


def test_invalid_dt_and_nonfinite_imu_are_rejected():
    estimator = PlanarLocalizationFilter()
    with pytest.raises(ValueError):
        estimator.update(BodyTwist(), 0.0)
    with pytest.raises(ValueError):
        estimator.update(BodyTwist(), 0.1, imu_yaw_rate_rad_s=float("nan"))


def test_external_measurement_gate_must_be_positive():
    with pytest.raises(ValueError):
        LocalizationConfig(maximum_external_innovation_squared=0.0)


def test_covariance_remains_symmetric_and_positive_after_repeated_fusion():
    estimator = PlanarLocalizationFilter()
    for index in range(300):
        pose = Pose2D(0.001 * index, 0.0002 * index, 0.002 * index)
        estimator.update(BodyTwist(0.1, 0.02, 0.2), 0.01,
                         imu_yaw_rate_rad_s=0.21, external_pose=pose)
    covariance = estimator.covariance
    for row in range(4):
        for column in range(4):
            assert covariance[row][column] == pytest.approx(covariance[column][row], abs=1e-12)
    # Positive leading principal minors are a small dependency-free SPD check.
    assert covariance[0][0] > 0.0
    assert covariance[0][0] * covariance[1][1] - covariance[0][1] ** 2 > 0.0
    determinant3 = (
        covariance[0][0] * (covariance[1][1] * covariance[2][2] - covariance[1][2] ** 2)
        - covariance[0][1] * (covariance[0][1] * covariance[2][2] - covariance[1][2] * covariance[0][2])
        + covariance[0][2] * (covariance[0][1] * covariance[1][2] - covariance[1][1] * covariance[0][2])
    )
    assert determinant3 > 0.0
    assert covariance[3][3] > 0.0
