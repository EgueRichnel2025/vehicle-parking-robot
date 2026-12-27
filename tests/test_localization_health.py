# SPDX-License-Identifier: Apache-2.0
import pytest

from src.mobility import BodyTwist, Pose2D
from src.navigation import (
    LocalizationConfig,
    LocalizationHealthConfig,
    LocalizationHealthLevel,
    LocalizationHealthMonitor,
    PlanarLocalizationFilter,
)


def test_monitor_reports_healthy_when_imu_and_external_pose_are_fresh():
    estimator = PlanarLocalizationFilter(config=LocalizationConfig(
        initial_position_variance_m2=0.0001,
        initial_heading_variance_rad2=0.0001,
    ))
    monitor = LocalizationHealthMonitor()
    reading = estimator.update(BodyTwist(), 0.02, 0.0, Pose2D())
    status = monitor.update(reading, 0.02, imu_available=True, external_pose_available=True)
    assert status.level == LocalizationHealthLevel.HEALTHY
    assert status.speed_scale == 1.0
    assert status.imu_age_s == 0.0
    assert status.external_pose_age_s == 0.0


def test_stale_imu_enters_recoverable_degraded_mode_and_recovers():
    estimator = PlanarLocalizationFilter(config=LocalizationConfig(
        initial_position_variance_m2=0.0001,
        initial_heading_variance_rad2=0.0001,
    ))
    monitor = LocalizationHealthMonitor(LocalizationHealthConfig(
        imu_degraded_after_s=0.04,
    ))
    reading = estimator.update(BodyTwist(), 0.02, 0.0, Pose2D())
    monitor.update(reading, 0.02, imu_available=True, external_pose_available=True)
    for _ in range(3):
        reading = estimator.update(BodyTwist(), 0.02, None, Pose2D())
        status = monitor.update(reading, 0.02, imu_available=False, external_pose_available=True)
    assert status.level == LocalizationHealthLevel.DEGRADED
    assert status.speed_scale == pytest.approx(0.5)
    assert any("IMU" in reason for reason in status.reasons)

    reading = estimator.update(BodyTwist(), 0.02, 0.0, Pose2D())
    recovered = monitor.update(reading, 0.02, imu_available=True, external_pose_available=True)
    assert recovered.level == LocalizationHealthLevel.HEALTHY
    assert recovered.speed_scale == 1.0


def test_prolonged_external_reference_loss_escalates_to_fault():
    estimator = PlanarLocalizationFilter(config=LocalizationConfig(
        initial_position_variance_m2=0.0001,
        initial_heading_variance_rad2=0.0001,
        position_process_variance_m2_s=0.001,
    ))
    monitor = LocalizationHealthMonitor(LocalizationHealthConfig(
        external_degraded_after_s=0.06,
        external_fault_after_s=0.16,
        imu_degraded_after_s=0.2,
        position_std_degraded_m=0.2,
        position_std_fault_m=0.5,
        heading_std_degraded_rad=0.2,
        heading_std_fault_rad=0.5,
    ))
    reading = estimator.update(BodyTwist(), 0.02, 0.0, None)
    status = monitor.update(reading, 0.02, imu_available=True, external_pose_available=False)
    assert status.level == LocalizationHealthLevel.HEALTHY
    for _ in range(4):
        reading = estimator.update(BodyTwist(), 0.02, 0.0, None)
        status = monitor.update(reading, 0.02, imu_available=True, external_pose_available=False)
    assert status.level == LocalizationHealthLevel.DEGRADED
    for _ in range(6):
        reading = estimator.update(BodyTwist(), 0.02, 0.0, None)
        status = monitor.update(reading, 0.02, imu_available=True, external_pose_available=False)
    assert status.level == LocalizationHealthLevel.FAULT
    assert status.speed_scale == 0.0
    assert any("perte prolongée" in reason for reason in status.reasons)


def test_repeated_external_pose_outliers_escalate_and_counter_resets_on_acceptance():
    estimator = PlanarLocalizationFilter(config=LocalizationConfig(
        initial_position_variance_m2=0.0001,
        initial_heading_variance_rad2=0.0001,
    ))
    monitor = LocalizationHealthMonitor(LocalizationHealthConfig(
        imu_degraded_after_s=0.2,
        external_degraded_after_s=0.06,
        external_fault_after_s=0.5,
        maximum_external_rejection_streak=2,
        external_rejection_fault_streak=4,
        position_std_degraded_m=0.2,
        position_std_fault_m=0.5,
        heading_std_degraded_rad=0.2,
        heading_std_fault_rad=0.5,
    ))
    reading = estimator.update(BodyTwist(), 0.02, 0.0, None)
    monitor.update(reading, 0.02, imu_available=True, external_pose_available=False)
    for _ in range(4):
        reading = estimator.update(BodyTwist(), 0.02, 0.0, None)
        reading = estimator.update(BodyTwist(), 0.02, 0.0,
                                  # A large innovation is intentionally rejected.
                                  Pose2D(50.0, -50.0, 1.0))
        status = monitor.update(reading, 0.02, imu_available=True, external_pose_available=True)
    assert reading.external_pose_rejected
    assert status.level == LocalizationHealthLevel.FAULT
    assert status.external_rejection_streak == 4


def test_high_covariance_forces_fault_even_when_sensor_samples_are_present():
    estimator = PlanarLocalizationFilter(config=LocalizationConfig(
        initial_position_variance_m2=0.0001,
        initial_heading_variance_rad2=0.0001,
    ))
    monitor = LocalizationHealthMonitor(LocalizationHealthConfig(
        position_std_degraded_m=0.02,
        position_std_fault_m=0.03,
        heading_std_degraded_rad=0.02,
        heading_std_fault_rad=0.03,
        external_degraded_after_s=1.0,
        external_fault_after_s=2.0,
        imu_degraded_after_s=1.0,
    ))
    reading = estimator.update(BodyTwist(), 0.02, 0.0)
    # Inflate uncertainty without external corrections.
    for _ in range(80):
        reading = estimator.update(BodyTwist(), 0.02, 0.0)
    status = monitor.update(reading, 0.02, imu_available=True, external_pose_available=True)
    assert status.level == LocalizationHealthLevel.FAULT
    assert any("incertitude" in reason for reason in status.reasons)


def test_invalid_health_monitor_configuration_is_rejected():
    with pytest.raises(ValueError):
        LocalizationHealthConfig(degraded_speed_scale=0.0)
    with pytest.raises(ValueError):
        LocalizationHealthConfig(external_fault_after_s=0.1, external_degraded_after_s=0.2)
