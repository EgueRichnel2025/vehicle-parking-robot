# SPDX-License-Identifier: Apache-2.0
"""High-level mission sequencing for a paired-platform vehicle mover."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Mapping

from src.coordination import PlatformLinkPacket
from src.mobility import Pose2D, WheelSpeeds
from src.navigation import PathState, WaypointPathController, WaypointPathStep

from .dual_platform_trajectory import DualPlatformTrajectoryController, TrajectoryStep
from .lift_supervisor import LiftSupervisor, Sensors as LiftSensors, State as LiftState, WHEELS


class MissionPhase(str, Enum):
    STANDBY = "STANDBY"
    APPROACH = "APPROACH"
    INSERT = "INSERT"
    VERIFY_INSERTION = "VERIFY_INSERTION"
    LIFTING = "LIFTING"
    TRANSPORT = "TRANSPORT"
    WAIT_FOR_PARKING_SURFACE = "WAIT_FOR_PARKING_SURFACE"
    LOWERING = "LOWERING"
    EGRESS = "EGRESS"
    COMPLETE = "COMPLETE"
    FAULT = "FAULT"


@dataclass(frozen=True, slots=True)
class MissionPaths:
    approach: WaypointPathController
    insertion: WaypointPathController
    transport: WaypointPathController
    egress: WaypointPathController

    def as_mapping(self) -> Mapping[MissionPhase, WaypointPathController]:
        return {
            MissionPhase.APPROACH: self.approach,
            MissionPhase.INSERT: self.insertion,
            MissionPhase.TRANSPORT: self.transport,
            MissionPhase.EGRESS: self.egress,
        }


@dataclass(frozen=True, slots=True)
class MissionFeedback:
    front_encoder_wheels: WheelSpeeds | None
    rear_encoder_wheels: WheelSpeeds | None
    lift_sensors: LiftSensors = field(default_factory=LiftSensors)
    imu_yaw_rate_rad_s: float | None = None
    external_pose: Pose2D | None = None
    front_link_packets: tuple[PlatformLinkPacket, ...] = ()
    rear_link_packets: tuple[PlatformLinkPacket, ...] = ()
    insertion_clearance_verified: bool = False
    parking_surface_verified: bool = False


@dataclass(frozen=True, slots=True)
class LiftAxisCommandSnapshot:
    deploy: bool
    lift_mm: float
    lock: bool
    hold_brake: bool
    stop: bool


@dataclass(frozen=True, slots=True)
class MissionStep:
    phase: MissionPhase
    motion: TrajectoryStep
    path_step: WaypointPathStep | None
    lift_state: LiftState
    lift_commands: tuple[tuple[str, LiftAxisCommandSnapshot], ...]
    drive_permit: bool
    fault_reason: str
    phase_changed: bool


class VehicleMissionSupervisor:
    """Sequence approach, insertion, lift, transport, lower and egress.

    The mission layer is deliberately a permission/state coordinator. Motion,
    localization, communication synchronization and the four-cassette lift
    remain owned by their existing subsystem controllers.
    """

    _PATH_PHASES = {
        MissionPhase.APPROACH,
        MissionPhase.INSERT,
        MissionPhase.TRANSPORT,
        MissionPhase.EGRESS,
    }

    def __init__(self, trajectory: DualPlatformTrajectoryController,
                 lift: LiftSupervisor, paths: MissionPaths) -> None:
        self.trajectory = trajectory
        self.lift = lift
        self.paths = paths
        if trajectory.synchronization_supervisor is None:
            raise ValueError("mission requires a dual-platform communication supervisor")
        if trajectory.localization_filter is None or trajectory.localization_health_monitor is None:
            raise ValueError("mission requires fused localization and localization health supervision")
        path_objects = tuple(paths.as_mapping().values())
        if len({id(path) for path in path_objects}) != len(path_objects):
            raise ValueError("each mission phase requires a distinct waypoint path controller")
        for phase, path in paths.as_mapping().items():
            if path.trajectory is not trajectory:
                raise ValueError(f"the {phase.value} path must share the mission trajectory controller")
            if path.state not in (PathState.READY,):
                raise ValueError(f"the {phase.value} path must be unused when the mission is created")
        self.phase = MissionPhase.STANDBY
        self.fault_reason = ""
        self._started = False

    @property
    def faulted(self) -> bool:
        return self.phase == MissionPhase.FAULT

    @property
    def motion_ready(self) -> bool:
        sync = self.trajectory.synchronization_status
        localization = self.trajectory.localization_health
        return bool(
            not self.trajectory.faulted
            and sync is not None and sync.healthy
            and localization is not None and localization.healthy
        )

    def start(self, *, preflight_verified: bool = False) -> None:
        if self.phase != MissionPhase.STANDBY or self._started:
            raise RuntimeError("mission can only be started once from STANDBY")
        if preflight_verified is not True:
            raise RuntimeError("mission start refused without explicit preflight verification")
        if self.lift.state not in (LiftState.IDLE, LiftState.RETRACTED):
            raise RuntimeError("mission start refused: lift cassettes are not retracted/idle")
        self._started = True
        self.phase = MissionPhase.APPROACH

    def _snapshot_lift_commands(self) -> tuple[tuple[str, LiftAxisCommandSnapshot], ...]:
        return tuple(
            (wheel, LiftAxisCommandSnapshot(
                deploy=bool(self.lift.commands[wheel]["deploy"]),
                lift_mm=float(self.lift.commands[wheel]["lift_mm"]),
                lock=bool(self.lift.commands[wheel]["lock"]),
                hold_brake=bool(self.lift.commands[wheel]["hold_brake"]),
                stop=bool(self.lift.commands[wheel]["stop"]),
            ))
            for wheel in WHEELS
        )

    def _finish_step(self, motion: TrajectoryStep, path_step: WaypointPathStep | None,
                     phase_before: MissionPhase) -> MissionStep:
        return MissionStep(
            phase=self.phase,
            motion=motion,
            path_step=path_step,
            lift_state=self.lift.state,
            lift_commands=self._snapshot_lift_commands(),
            drive_permit=self._drive_permitted(),
            fault_reason=self.fault_reason,
            phase_changed=self.phase != phase_before,
        )

    def _drive_permitted(self) -> bool:
        if self.faulted or not self.motion_ready:
            return False
        if self.phase in (MissionPhase.APPROACH, MissionPhase.INSERT):
            return self.lift.state in (LiftState.IDLE, LiftState.RETRACTED)
        if self.phase == MissionPhase.TRANSPORT:
            return self.lift.state == LiftState.READY and self.lift.drive_permit
        if self.phase == MissionPhase.EGRESS:
            return self.lift.state == LiftState.RETRACTED
        return False

    def _lift_is_retracted(self, sensors: LiftSensors) -> bool:
        required = (
            sensors.deployed, sensors.contact, sensors.height_mm, sensors.load_n,
            sensors.lock_engaged, sensors.height_valid, sensors.load_valid,
        )
        if any(not isinstance(mapping, dict)
               or any(wheel not in mapping for wheel in WHEELS)
               for mapping in required):
            return False
        if not sensors.brakes_applied:
            return False
        if not all(sensors.height_valid[wheel] and sensors.load_valid[wheel]
                   for wheel in WHEELS):
            return False
        try:
            heights = {wheel: float(sensors.height_mm[wheel]) for wheel in WHEELS}
            loads = {wheel: float(sensors.load_n[wheel]) for wheel in WHEELS}
        except (TypeError, ValueError):
            return False
        return bool(
            self.lift.state in (LiftState.IDLE, LiftState.RETRACTED)
            and all(math.isfinite(heights[wheel])
                    and heights[wheel] <= self.lift.height_tolerance_mm
                    for wheel in WHEELS)
            and all(math.isfinite(loads[wheel]) and 0.0 <= loads[wheel]
                    <= self.lift.load_release_max_n for wheel in WHEELS)
            and all(sensors.deployed[wheel] is False for wheel in WHEELS)
            and all(sensors.contact[wheel] is False for wheel in WHEELS)
            and all(sensors.lock_engaged[wheel] is False for wheel in WHEELS)
        )

    def _latch_fault(self, reason: str) -> None:
        if self.faulted:
            return
        self.fault_reason = reason
        self.phase = MissionPhase.FAULT
        self.lift.fault("mission: " + reason)

    def _active_path(self) -> WaypointPathController:
        try:
            return self.paths.as_mapping()[self.phase]
        except KeyError as exc:
            raise RuntimeError(f"no navigation path configured for {self.phase.value}") from exc

    def step(self, dt_s: float, feedback: MissionFeedback) -> MissionStep:
        dt = float(dt_s)
        if not math.isfinite(dt) or dt <= 0.0:
            raise ValueError("dt_s must be finite and greater than zero")
        if not isinstance(feedback, MissionFeedback):
            raise TypeError("feedback must be a MissionFeedback instance")
        phase_before = self.phase

        self.trajectory.observe(
            feedback.front_encoder_wheels,
            feedback.rear_encoder_wheels,
            dt,
            imu_yaw_rate_rad_s=feedback.imu_yaw_rate_rad_s,
            external_pose=feedback.external_pose,
        )
        self.trajectory.observe_links(
            feedback.front_link_packets, feedback.rear_link_packets, dt,
        )
        if feedback.lift_sensors.emergency_stop:
            self._latch_fault("arrêt d'urgence actif")
        if self.trajectory.faulted:
            self._latch_fault(self.trajectory.fault_reason)
        if self.lift.state == LiftState.FAULT:
            self._latch_fault(self.lift.fault_reason or "défaut du sous-système de levage")

        if self.faulted:
            return self._finish_step(self.trajectory.stop(dt), None, phase_before)
        if self.phase in (MissionPhase.STANDBY, MissionPhase.COMPLETE):
            return self._finish_step(self.trajectory.stop(dt), None, phase_before)

        if self.phase in self._PATH_PHASES:
            if self.phase in (MissionPhase.APPROACH, MissionPhase.INSERT) and not self._lift_is_retracted(feedback.lift_sensors):
                self._latch_fault("déplacement initial interdit: les cassettes ne sont pas rétractées")
                return self._finish_step(self.trajectory.stop(dt), None, phase_before)
            if self.phase == MissionPhase.TRANSPORT:
                self.lift.update(feedback.lift_sensors, dt)
                if self.lift.state == LiftState.FAULT:
                    self._latch_fault(self.lift.fault_reason or "perte de sécurité du levage pendant le transport")
                    return self._finish_step(self.trajectory.stop(dt), None, phase_before)
            if self.phase == MissionPhase.TRANSPORT and (
                    self.lift.state != LiftState.READY or not self.lift.drive_permit):
                self._latch_fault("transport interdit: levage non verrouillé en READY")
                return self._finish_step(self.trajectory.stop(dt), None, phase_before)
            if self.phase == MissionPhase.EGRESS and not self._lift_is_retracted(feedback.lift_sensors):
                self._latch_fault("sortie interdite: les cassettes ne sont pas rétractées et vérifiées")
                return self._finish_step(self.trajectory.stop(dt), None, phase_before)
            if not self.motion_ready:
                return self._finish_step(self.trajectory.stop(dt), None, phase_before)
            path_step = self._active_path().command(dt)
            if path_step.path_state == PathState.FAULT:
                self._latch_fault(self.trajectory.fault_reason or "défaut sur le parcours actif")
                return self._finish_step(self.trajectory.stop(dt), path_step, phase_before)
            if path_step.route_complete:
                next_phase = {
                    MissionPhase.APPROACH: MissionPhase.INSERT,
                    MissionPhase.INSERT: MissionPhase.VERIFY_INSERTION,
                    MissionPhase.TRANSPORT: MissionPhase.WAIT_FOR_PARKING_SURFACE,
                    MissionPhase.EGRESS: MissionPhase.COMPLETE,
                }[self.phase]
                self.phase = next_phase
            return self._finish_step(path_step.trajectory, path_step, phase_before)

        if self.phase == MissionPhase.VERIFY_INSERTION:
            if feedback.insertion_clearance_verified:
                self.phase = MissionPhase.LIFTING
            return self._finish_step(self.trajectory.stop(dt), None, phase_before)

        if self.phase == MissionPhase.LIFTING:
            self.lift.update(feedback.lift_sensors, dt)
            if self.lift.state == LiftState.FAULT:
                self._latch_fault(self.lift.fault_reason or "défaut pendant le levage")
            elif self.lift.state == LiftState.READY and self.lift.drive_permit:
                if not self.motion_ready:
                    return self._finish_step(self.trajectory.stop(dt), None, phase_before)
                self.phase = MissionPhase.TRANSPORT
            return self._finish_step(self.trajectory.stop(dt), None, phase_before)

        if self.phase == MissionPhase.WAIT_FOR_PARKING_SURFACE:
            self.lift.update(feedback.lift_sensors, dt)
            if self.lift.state == LiftState.FAULT:
                self._latch_fault(self.lift.fault_reason or "perte de sécurité du levage avant descente")
                return self._finish_step(self.trajectory.stop(dt), None, phase_before)
            if feedback.parking_surface_verified:
                try:
                    self.lift.request_lower()
                except RuntimeError as exc:
                    self._latch_fault(str(exc))
                else:
                    self.phase = MissionPhase.LOWERING
            return self._finish_step(self.trajectory.stop(dt), None, phase_before)

        if self.phase == MissionPhase.LOWERING:
            self.lift.update(feedback.lift_sensors, dt)
            if self.lift.state == LiftState.FAULT:
                self._latch_fault(self.lift.fault_reason or "défaut pendant la descente")
            elif self.lift.state == LiftState.RETRACTED:
                self.phase = MissionPhase.EGRESS
            return self._finish_step(self.trajectory.stop(dt), None, phase_before)

        self._latch_fault(f"état de mission non géré: {self.phase.value}")
        return self._finish_step(self.trajectory.stop(dt), None, phase_before)

    def reset_fault(self, *, feedback_verified: bool = False) -> None:
        """Mission-level automatic recovery is intentionally not implemented."""
        if not self.faulted:
            raise RuntimeError("mission is not faulted")
        if not feedback_verified:
            raise RuntimeError("mission reset requires explicit physical feedback verification")
        raise RuntimeError(
            "mission remains latched: inspect the vehicle, lift locks and both platforms, "
            "then construct a new mission controller after subsystem recovery"
        )
