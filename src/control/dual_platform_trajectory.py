# SPDX-License-Identifier: Apache-2.0
"""Coordinated two-platform pose tracking with divergence fault handling."""
from __future__ import annotations

from dataclasses import dataclass
import math

from src.mobility import BodyTwist, Pose2D, WheelSpeeds
from src.coordination import (
    DualPlatformSyncStatus, DualPlatformSyncSupervisor, PlatformLinkPacket,
)
from src.navigation import (
    LocalizationReading,
    MecanumPoseController,
    LocalizationHealthMonitor,
    LocalizationHealthStatus,
    PlanarLocalizationFilter,
    PoseTrackingResult,
)
from .dual_platform_mobility import DualPlatformDriveCommand, DualPlatformMobilityController, DualPlatformOdometry


@dataclass(frozen=True, slots=True)
class TrajectoryStep:
    tracking: PoseTrackingResult
    drive: DualPlatformDriveCommand
    faulted: bool
    fault_reason: str


class DualPlatformTrajectoryController:
    """Track a shared pose target; latch faults and ramp both drives toward zero.

    This software layer is a simulation/reference controller, not a certified
    safety system. A latched fault requests a coordinated deceleration; it is
    not an instantaneous hardware emergency stop.
    """

    def __init__(self, mobility: DualPlatformMobilityController,
                 pose_controller: MecanumPoseController | None = None,
                 maximum_position_disagreement_m: float = 0.04,
                 maximum_heading_disagreement_rad: float = math.radians(4.0),
                 maximum_twist_disagreement_m_s: float = 0.06,
                 maximum_yaw_rate_disagreement_rad_s: float = 0.08,
                 localization_filter: PlanarLocalizationFilter | None = None,
                 localization_health_monitor: LocalizationHealthMonitor | None = None,
                 synchronization_supervisor: DualPlatformSyncSupervisor | None = None) -> None:
        self.mobility = mobility
        self.pose_controller = pose_controller or MecanumPoseController()
        self.localization_filter = localization_filter
        self.synchronization_supervisor = synchronization_supervisor
        self.synchronization_status: DualPlatformSyncStatus | None = (
            synchronization_supervisor.last_status if synchronization_supervisor is not None else None
        )
        self.localization_reading: LocalizationReading | None = None
        if localization_health_monitor is not None and localization_filter is None:
            raise ValueError("a localization health monitor requires a localization filter")
        self.localization_health_monitor = (
            localization_health_monitor or (LocalizationHealthMonitor() if localization_filter else None)
        )
        self.localization_health: LocalizationHealthStatus | None = (
            self.localization_health_monitor.last_status
            if self.localization_health_monitor is not None else None
        )
        self.thresholds = tuple(float(v) for v in (
            maximum_position_disagreement_m, maximum_heading_disagreement_rad,
            maximum_twist_disagreement_m_s, maximum_yaw_rate_disagreement_rad_s))
        if any(not math.isfinite(v) or v <= 0.0 for v in self.thresholds):
            raise ValueError("all disagreement thresholds must be finite and greater than zero")
        self.fault_reason = ""
        self.last_odometry: DualPlatformOdometry | None = None

    @property
    def faulted(self) -> bool:
        return bool(self.fault_reason)

    def _latch_fault(self, reason: str) -> None:
        if not self.faulted:
            self.fault_reason = reason

    def command(self, target: Pose2D, dt_s: float) -> TrajectoryStep:
        if self.faulted:
            return self.stop(dt_s)
        if self.synchronization_status is not None and self.synchronization_status.faulted:
            self._latch_fault("synchronisation plateformes: " + "; ".join(self.synchronization_status.reasons))
            return self.stop(dt_s)
        front_pose = self.mobility.front.odometry.pose
        rear_pose = self.mobility.rear.odometry.pose
        # Average the two estimates only after pair disagreement has been checked.
        wheel_average_pose = Pose2D((front_pose.x_m + rear_pose.x_m) / 2.0,
                         (front_pose.y_m + rear_pose.y_m) / 2.0,
                         front_pose.yaw_rad + 0.5 * ((rear_pose.yaw_rad - front_pose.yaw_rad + math.pi) % (2.0 * math.pi) - math.pi))
        if self.last_odometry is None:
            current_twist = BodyTwist()
        else:
            front_twist = self.last_odometry.front.estimate.twist
            rear_twist = self.last_odometry.rear.estimate.twist
            # Conservative component-wise envelope prevents opposite platform
            # velocities from cancelling and falsely satisfying the settle test.
            current_twist = BodyTwist(
                max((front_twist.vx_m_s, rear_twist.vx_m_s), key=abs),
                max((front_twist.vy_m_s, rear_twist.vy_m_s), key=abs),
                max((front_twist.yaw_rate_rad_s, rear_twist.yaw_rate_rad_s), key=abs),
            )
        current_pose = (self.localization_reading.pose
                        if self.localization_reading is not None else wheel_average_pose)
        tracking = self.pose_controller.update(current_pose, target, current_twist)
        if self.localization_health is not None and self.localization_health.degraded:
            scale = self.localization_health.speed_scale
            tracking = PoseTrackingResult(
                BodyTwist(tracking.command.vx_m_s * scale,
                          tracking.command.vy_m_s * scale,
                          tracking.command.yaw_rate_rad_s * scale),
                tracking.position_error_m, tracking.heading_error_rad, tracking.reached,
            )
        if self.synchronization_status is not None and self.synchronization_status.degraded:
            scale = self.synchronization_status.speed_scale
            tracking = PoseTrackingResult(
                BodyTwist(tracking.command.vx_m_s * scale,
                          tracking.command.vy_m_s * scale,
                          tracking.command.yaw_rate_rad_s * scale),
                tracking.position_error_m, tracking.heading_error_rad, tracking.reached,
            )
        drive = self.mobility.command(tracking.command, dt_s)
        return TrajectoryStep(tracking, drive, False, "")

    def observe(self, front_wheels: WheelSpeeds | None, rear_wheels: WheelSpeeds | None,
                dt_s: float, *, imu_yaw_rate_rad_s: float | None = None,
                external_pose: Pose2D | None = None) -> DualPlatformOdometry | None:
        if front_wheels is None or rear_wheels is None:
            self._latch_fault("retour encodeur absent sur une plateforme")
            return None
        reading = self.mobility.observe(front_wheels, rear_wheels, dt_s)
        self.last_odometry = reading
        if self.localization_filter is not None:
            front_twist = reading.front.estimate.twist
            rear_twist = reading.rear.estimate.twist
            wheel_twist = BodyTwist(
                0.5 * (front_twist.vx_m_s + rear_twist.vx_m_s),
                0.5 * (front_twist.vy_m_s + rear_twist.vy_m_s),
                0.5 * (front_twist.yaw_rate_rad_s + rear_twist.yaw_rate_rad_s),
            )
            self.localization_reading = self.localization_filter.update(
                wheel_twist, dt_s, imu_yaw_rate_rad_s, external_pose
            )
            if self.localization_health_monitor is not None:
                self.localization_health = self.localization_health_monitor.update(
                    self.localization_reading, dt_s,
                    imu_available=imu_yaw_rate_rad_s is not None,
                    external_pose_available=external_pose is not None,
                )
                if self.localization_health.faulted:
                    self._latch_fault("supervision localisation: " + "; ".join(self.localization_health.reasons))
        limits = self.thresholds
        checks = (
            (reading.displacement_disagreement_m, limits[0], "divergence de position entre plateformes"),
            (reading.heading_disagreement_rad, limits[1], "divergence de cap entre plateformes"),
            (reading.twist_disagreement_m_s, limits[2], "divergence de vitesse entre plateformes"),
            (reading.yaw_rate_disagreement_rad_s, limits[3], "divergence de vitesse angulaire entre plateformes"),
        )
        for measured, threshold, reason in checks:
            if measured > threshold:
                self._latch_fault(f"{reason}: {measured:.4f} > {threshold:.4f}")
                break
        return reading


    @property
    def synchronization_healthy(self) -> bool:
        """Whether a configured communication supervisor permits route progression."""
        return (self.synchronization_status is None
                or self.synchronization_status.healthy)

    def observe_links(self, front_packets: tuple[PlatformLinkPacket, ...] = (),
                      rear_packets: tuple[PlatformLinkPacket, ...] = (),
                      dt_s: float = 0.02) -> DualPlatformSyncStatus:
        """Update the paired-link monitor and latch a coordinated stop on fault."""
        if self.synchronization_supervisor is None:
            raise RuntimeError("aucun superviseur de synchronisation n'est configuré")
        self.synchronization_status = self.synchronization_supervisor.update(
            dt_s, front_packets=front_packets, rear_packets=rear_packets,
            odometry=self.last_odometry,
        )
        if self.synchronization_status.faulted:
            self._latch_fault("synchronisation plateformes: " +
                              "; ".join(self.synchronization_status.reasons))
        return self.synchronization_status

    def stop(self, dt_s: float) -> TrajectoryStep:
        """Request a rate-limited stop for both platforms, preserving any fault."""
        tracking = PoseTrackingResult(BodyTwist(), 0.0, 0.0, not self.faulted)
        drive = self.mobility.command(BodyTwist(), dt_s)
        return TrajectoryStep(tracking, drive, self.faulted, self.fault_reason)

    def reset_fault(self, *, feedback_verified: bool = False,
                    new_command_epoch: int | None = None) -> None:
        if not feedback_verified:
            raise RuntimeError("réarmement refusé sans vérification explicite des retours capteurs")
        if self.synchronization_supervisor is not None:
            self.synchronization_supervisor.reset_fault(
                feedback_verified=feedback_verified, new_command_epoch=new_command_epoch
            )
            self.synchronization_status = self.synchronization_supervisor.last_status
        self.fault_reason = ""
        self.last_odometry = None
        retained_pose = (
            self.localization_reading.pose if self.localization_reading is not None
            else (self.localization_filter.pose if self.localization_filter is not None else Pose2D())
        )
        self.localization_reading = None
        if self.localization_filter is not None:
            # Reset covariance and bias without teleporting the estimated world pose.
            self.localization_filter.reset(retained_pose)
        if self.localization_health_monitor is not None:
            self.localization_health_monitor.reset()
            self.localization_health = self.localization_health_monitor.last_status
        else:
            self.localization_health = None
