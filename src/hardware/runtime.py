# SPDX-License-Identifier: Apache-2.0
"""Synchronous runtime joining telemetry, mission control and actuator gateways."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Mapping

from src.control.mission_supervisor import MissionStep, VehicleMissionSupervisor

from .gateway import (
    CassetteDispatchResult,
    DriveDispatchResult,
    DualPlatformDriveGateway,
    FourCassetteActuatorGateway,
)
from .telemetry import MissionTelemetryCollector, TelemetryCollectionResult


class RuntimeStatus(str, Enum):
    RUNNING = "RUNNING"
    FAULT = "FAULT"


@dataclass(frozen=True, slots=True)
class RuntimeStep:
    cycle_sequence: int
    status: RuntimeStatus
    telemetry: TelemetryCollectionResult | None
    mission: MissionStep | None
    cassette_dispatch: CassetteDispatchResult | None
    drive_dispatch: DriveDispatchResult | None
    fault_reason: str
    drive_stop_dispatch: DriveDispatchResult | None = None

    @property
    def faulted(self) -> bool:
        return self.status == RuntimeStatus.FAULT


class VehicleMissionRuntime:
    """Run exactly one collect -> supervise -> actuate cycle per ``step`` call.

    The runtime is synchronous and deliberately has no background thread,
    scheduler or automatic restart. A fault latches this runtime instance.
    Callers are responsible for invoking ``step`` at a measured, bounded rate
    and for independently implementing hardware watchdogs and E-stop behavior.
    """

    def __init__(
        self,
        mission: VehicleMissionSupervisor,
        telemetry: MissionTelemetryCollector,
        cassette_gateway: FourCassetteActuatorGateway,
        drive_gateway: DualPlatformDriveGateway,
        *,
        command_epoch: int = 0,
        max_cycle_gap_s: float = 0.1,
    ) -> None:
        if telemetry.ports.clock is not drive_gateway.clock:
            raise ValueError("telemetry collector and drive gateway must share one monotonic clock")
        if telemetry.ports.clock is not cassette_gateway.clock:
            raise ValueError("telemetry collector and cassette gateway must share one monotonic clock")
        for gateway in (cassette_gateway, drive_gateway):
            if gateway.command_epoch != command_epoch:
                raise ValueError("runtime command epoch must match both actuator gateways")
        self.mission = mission
        self.telemetry = telemetry
        self.cassette_gateway = cassette_gateway
        self.drive_gateway = drive_gateway
        self.command_epoch = command_epoch
        self.max_cycle_gap_s = float(max_cycle_gap_s)
        if not math.isfinite(self.max_cycle_gap_s) or self.max_cycle_gap_s <= 0.0:
            raise ValueError("max_cycle_gap_s must be finite and greater than zero")
        self._last_cycle_at_s: float | None = None
        self.status = RuntimeStatus.RUNNING
        self.fault_reason = ""
        self._cycle_sequence = 0
        self._last_lift_outputs = self._snapshot_lift_outputs()
        self._last_step: RuntimeStep | None = None

    def _snapshot_lift_outputs(self) -> dict[str, dict[str, object]]:
        return {
            wheel: {
                "deploy": bool(self.mission.lift.commands[wheel]["deploy"]),
                "lift_mm": float(self.mission.lift.commands[wheel]["lift_mm"]),
                "lock": bool(self.mission.lift.commands[wheel]["lock"]),
                "hold_brake": bool(self.mission.lift.commands[wheel]["hold_brake"]),
                "stop": bool(self.mission.lift.commands[wheel]["stop"]),
            }
            for wheel in ("FL", "FR", "RL", "RR")
        }

    @staticmethod
    def _stop_lift_outputs(
        outputs: Mapping[str, Mapping[str, object]],
    ) -> dict[str, dict[str, object]]:
        return {
            wheel: {
                "deploy": bool(values["deploy"]),
                "lift_mm": float(values["lift_mm"]),
                "lock": bool(values["lock"]),
                "hold_brake": True,
                "stop": True,
            }
            for wheel, values in outputs.items()
        }

    def start(self, *, preflight_verified: bool = False) -> None:
        if self.status == RuntimeStatus.FAULT:
            raise RuntimeError("runtime is fault-latched and cannot be started")
        if not self.mission.motion_ready:
            raise RuntimeError("runtime start refused: localization or paired-link health is not ready")
        self.mission.start(preflight_verified=preflight_verified)

    def _next_sequence(self) -> int:
        self._cycle_sequence += 1
        return self._cycle_sequence

    def _latch_fault(self, reason: str) -> None:
        if self.status != RuntimeStatus.FAULT:
            self.status = RuntimeStatus.FAULT
            self.fault_reason = reason

    def _best_effort_stop(
        self, sequence: int
    ) -> tuple[CassetteDispatchResult | None, DriveDispatchResult]:
        cassette_result: CassetteDispatchResult | None = None
        try:
            current_outputs = self._snapshot_lift_outputs()
            self._last_lift_outputs = current_outputs
        except Exception:
            current_outputs = self._last_lift_outputs
        if not self.cassette_gateway.faulted:
            cassette_result = self.cassette_gateway.dispatch(
                self._stop_lift_outputs(current_outputs),
                sequence=sequence,
                epoch=self.command_epoch,
            )
        drive_result = self.drive_gateway.dispatch_stop(
            sequence=sequence, epoch=self.command_epoch
        )
        return cassette_result, drive_result

    def step(
        self,
        dt_s: float,
        *,
        insertion_clearance_verified: bool = False,
        parking_surface_verified: bool = False,
    ) -> RuntimeStep:
        dt = float(dt_s)
        if not math.isfinite(dt) or dt <= 0.0:
            raise ValueError("dt_s must be finite and greater than zero")
        if self.status == RuntimeStatus.FAULT:
            assert self._last_step is not None
            return self._last_step
        sequence = self._next_sequence()
        try:
            cycle_at_s = float(self.telemetry.ports.clock.now_s())
        except Exception as exc:
            cycle_at_s = float("nan")
            clock_reason = f"runtime clock read failed: {type(exc).__name__}: {exc}"
        else:
            clock_reason = ""
        if not math.isfinite(cycle_at_s) or cycle_at_s < 0.0:
            clock_reason = clock_reason or "runtime clock returned an invalid timestamp"
        if self._last_cycle_at_s is not None and not clock_reason:
            gap_s = cycle_at_s - self._last_cycle_at_s
            if gap_s <= 0.0:
                clock_reason = "runtime monotonic clock did not advance between cycles"
            elif gap_s > self.max_cycle_gap_s:
                clock_reason = (
                    f"runtime cycle deadline missed: {gap_s:.3f} s > "
                    f"{self.max_cycle_gap_s:.3f} s"
                )
        if clock_reason:
            cassette_result, drive_result = self._best_effort_stop(sequence)
            self._latch_fault(clock_reason)
            result = RuntimeStep(
                sequence, self.status, None, None,
                cassette_result, drive_result, self.fault_reason,
                drive_stop_dispatch=drive_result,
            )
            self._last_step = result
            return result
        self._last_cycle_at_s = cycle_at_s
        try:
            telemetry = self.telemetry.collect(
                insertion_clearance_verified=insertion_clearance_verified,
                parking_surface_verified=parking_surface_verified,
            )
        except Exception as exc:
            telemetry = TelemetryCollectionResult(
                False, None, None,
                (f"telemetry collector exception: {type(exc).__name__}: {exc}",),
                0,
            )
        if not telemetry.healthy or telemetry.feedback is None:
            cassette_result, drive_result = self._best_effort_stop(sequence)
            details = "; ".join(telemetry.reasons) or "telemetry snapshot unavailable"
            if cassette_result is not None and not cassette_result.accepted:
                details += "; cassette stop/hold dispatch failed: " + cassette_result.reason
            if not drive_result.accepted:
                details += "; paired wheel zero-speed dispatch failed: " + drive_result.reason
            self._latch_fault("invalid telemetry: " + details)
            result = RuntimeStep(
                sequence, self.status, telemetry, None,
                cassette_result, drive_result, self.fault_reason,
                drive_stop_dispatch=drive_result,
            )
            self._last_step = result
            return result

        try:
            mission_step = self.mission.step(dt, telemetry.feedback)
        except Exception as exc:
            cassette_result, drive_result = self._best_effort_stop(sequence)
            self._latch_fault(f"mission supervisor exception: {type(exc).__name__}: {exc}")
            if cassette_result is not None and not cassette_result.accepted:
                self.fault_reason += "; cassette stop/hold dispatch failed: " + cassette_result.reason
            if not drive_result.accepted:
                self.fault_reason += "; paired wheel zero-speed dispatch failed: " + drive_result.reason
            result = RuntimeStep(
                sequence, self.status, telemetry, None,
                cassette_result, drive_result, self.fault_reason,
                drive_stop_dispatch=drive_result,
            )
            self._last_step = result
            return result

        lift_outputs = self._snapshot_lift_outputs()
        cassette_result = self.cassette_gateway.dispatch(
            lift_outputs, sequence=sequence, epoch=self.command_epoch
        )
        if not cassette_result.accepted:
            drive_result = self.drive_gateway.dispatch_stop(
                sequence=sequence, epoch=self.command_epoch
            )
            reason = "cassette output dispatch failed: " + cassette_result.reason
            if not drive_result.accepted:
                reason += "; paired wheel zero-speed dispatch failed: " + drive_result.reason
            self._latch_fault(reason)
            result = RuntimeStep(
                sequence, self.status, telemetry, mission_step,
                cassette_result, drive_result, self.fault_reason,
                drive_stop_dispatch=drive_result,
            )
            self._last_step = result
            return result
        self._last_lift_outputs = lift_outputs

        if mission_step.drive_permit and not mission_step.fault_reason:
            drive_result = self.drive_gateway.dispatch(
                mission_step.motion.drive,
                sequence=sequence,
                epoch=self.command_epoch,
                drive_permit=True,
            )
        else:
            drive_result = self.drive_gateway.dispatch_stop(
                sequence=sequence, epoch=self.command_epoch
            )

        stop_result: DriveDispatchResult | None = None
        if not drive_result.accepted or drive_result.faulted:
            stop_result = self.drive_gateway.dispatch_stop(
                sequence=sequence + 1, epoch=self.command_epoch
            )
            reason = "paired drive dispatch failed: " + drive_result.reason
            if not stop_result.accepted:
                reason += "; best-effort zero-speed retry failed: " + stop_result.reason
            self._latch_fault(reason)
        elif self.mission.faulted:
            self._latch_fault(
                "mission supervisor fault: " + (mission_step.fault_reason or self.mission.fault_reason)
            )
        result = RuntimeStep(
            sequence, self.status, telemetry, mission_step,
            cassette_result, drive_result, self.fault_reason,
            drive_stop_dispatch=stop_result,
        )
        self._last_step = result
        return result
