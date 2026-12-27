# SPDX-License-Identifier: Apache-2.0
"""Fail-closed command boundary for the paired wheel-drive actuators."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Mapping

if TYPE_CHECKING:
    from src.control.dual_platform_mobility import DualPlatformDriveCommand

from .contracts import (
    ActuatorCommand,
    CommandAcknowledgement,
    CommandHeader,
    PlatformId,
    TimedReading,
)
from .ports import MonotonicClockPort, WheelActuatorPort
from src.mobility.mecanum_kinematics import WheelSpeeds


@dataclass(frozen=True, slots=True)
class FeedbackStatus:
    healthy: bool
    reasons: tuple[str, ...]


class FeedbackFreshnessGate:
    """Require every named input to be valid, current and sequence-monotonic.

    Re-reading the same sample is allowed while it remains within the age
    limit. A lower sequence than previously observed is rejected as rollback.
    """

    def __init__(self, required_channels: tuple[str, ...], max_age_s: float = 0.1) -> None:
        channels = tuple(required_channels)
        if not channels or any(not isinstance(name, str) or not name for name in channels):
            raise ValueError("required_channels must contain non-empty names")
        if len(set(channels)) != len(channels):
            raise ValueError("required_channels must be unique")
        age = float(max_age_s)
        if not math.isfinite(age) or age <= 0.0:
            raise ValueError("max_age_s must be finite and greater than zero")
        self.required_channels = channels
        self.max_age_s = age
        self._last_sequences: dict[str, int] = {}

    def assess(
        self, readings: Mapping[str, TimedReading[object]], *, now_s: float
    ) -> FeedbackStatus:
        now = float(now_s)
        if not math.isfinite(now) or now < 0.0:
            raise ValueError("now_s must be finite and nonnegative")
        reasons: list[str] = []
        for channel in self.required_channels:
            reading = readings.get(channel)
            if reading is None:
                reasons.append(f"missing feedback: {channel}")
                continue
            if not isinstance(reading, TimedReading):
                reasons.append(f"invalid feedback contract: {channel}")
                continue
            if not reading.valid:
                reasons.append(f"sensor reports invalid: {channel}")
            age = now - reading.captured_at_s
            if age < -1e-9:
                reasons.append(f"future-dated feedback: {channel}")
            elif age > self.max_age_s:
                reasons.append(f"stale feedback: {channel} ({age:.3f} s)")
            previous = self._last_sequences.get(channel)
            if previous is not None and reading.sequence < previous:
                reasons.append(f"sequence rollback: {channel}")
            else:
                self._last_sequences[channel] = reading.sequence
        return FeedbackStatus(not reasons, tuple(reasons))


@dataclass(frozen=True, slots=True)
class DriveDispatchResult:
    accepted: bool
    faulted: bool
    reason: str
    front_ack: CommandAcknowledgement | None = None
    rear_ack: CommandAcknowledgement | None = None


class DualPlatformDriveGateway:
    """Map one synchronized control result to two actuator port commands.

    This gateway checks command freshness, epoch/sequence ordering and both
    actuator acknowledgements. It cannot make two independent drivers atomic,
    prove wheel motion, or replace local watchdogs and physical safety circuits.
    """

    def __init__(
        self,
        actuator: WheelActuatorPort,
        clock: MonotonicClockPort,
        *,
        command_ttl_s: float = 0.1,
        max_issue_age_s: float = 0.05,
        command_epoch: int = 0,
    ) -> None:
        self.actuator = actuator
        self.clock = clock
        self.command_ttl_s = float(command_ttl_s)
        self.max_issue_age_s = float(max_issue_age_s)
        if any(not math.isfinite(value) or value <= 0.0 for value in (
            self.command_ttl_s, self.max_issue_age_s
        )):
            raise ValueError("command timing limits must be finite and positive")
        if (isinstance(command_epoch, bool) or not isinstance(command_epoch, int)
                or command_epoch < 0):
            raise ValueError("command_epoch must be a nonnegative integer")
        self.command_epoch = command_epoch
        self._last_sequence = -1
        self._fault_reason = ""

    @property
    def faulted(self) -> bool:
        return bool(self._fault_reason)

    @property
    def fault_reason(self) -> str:
        return self._fault_reason

    def _fault(self, reason: str) -> DriveDispatchResult:
        if not self._fault_reason:
            self._fault_reason = reason
        return DriveDispatchResult(False, True, self._fault_reason)

    @staticmethod
    def _ack_is_valid(
        ack: object, header: CommandHeader, now_s: float
    ) -> bool:
        return (
            isinstance(ack, CommandAcknowledgement)
            and ack.accepted
            and ack.sequence == header.sequence
            and ack.epoch == header.epoch
            and header.issued_at_s <= ack.acknowledged_at_s <= now_s + 1e-9
            and ack.acknowledged_at_s < header.expires_at_s
        )

    def dispatch(
        self,
        command: DualPlatformDriveCommand,
        *,
        sequence: int,
        epoch: int,
        drive_permit: bool,
        issued_at_s: float | None = None,
    ) -> DriveDispatchResult:
        """Dispatch both wheel sets only when the caller explicitly grants motion."""
        if self.faulted:
            return DriveDispatchResult(False, True, self._fault_reason)
        if drive_permit is not True:
            return DriveDispatchResult(False, False, "drive permit is not asserted")
        has_drive_fields = all(
            hasattr(command, name) for name in ("commands_match", "front", "rear")
        )
        if not has_drive_fields:
            return DriveDispatchResult(False, False, "unsupported drive command contract")
        if not command.commands_match:
            return DriveDispatchResult(False, False, "front/rear body-twist commands disagree")
        if (not isinstance(command.front.wheel_speeds, WheelSpeeds)
                or not isinstance(command.rear.wheel_speeds, WheelSpeeds)):
            return DriveDispatchResult(False, False, "wheel command payload is not WheelSpeeds")
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
            return DriveDispatchResult(False, False, "sequence must be a nonnegative integer")
        if isinstance(epoch, bool) or not isinstance(epoch, int) or epoch != self.command_epoch:
            return DriveDispatchResult(False, False, "command epoch does not match armed epoch")
        if sequence <= self._last_sequence:
            return DriveDispatchResult(
                False, False, "command sequence is duplicate or out of order"
            )
        try:
            now = float(self.clock.now_s())
        except Exception as exc:
            return self._fault(f"monotonic clock read failed: {type(exc).__name__}: {exc}")
        if not math.isfinite(now) or now < 0.0:
            return self._fault("monotonic clock returned an invalid timestamp")
        try:
            issued = now if issued_at_s is None else float(issued_at_s)
        except (TypeError, ValueError, OverflowError):
            return DriveDispatchResult(False, False, "command issue time is invalid")
        if not math.isfinite(issued) or issued < 0.0 or issued > now + 1e-9:
            return DriveDispatchResult(
                False, False, "command issue time is invalid or in the future"
            )
        if now - issued > self.max_issue_age_s:
            return DriveDispatchResult(False, False, "command is too old to dispatch")
        header = CommandHeader(
            sequence=sequence,
            epoch=epoch,
            issued_at_s=issued,
            expires_at_s=issued + self.command_ttl_s,
        )
        if now >= header.expires_at_s:
            return DriveDispatchResult(False, False, "command expired before dispatch")

        # Consume the sequence before I/O so a failed/ambiguous write cannot be replayed.
        self._last_sequence = sequence
        front_ack: CommandAcknowledgement | None = None
        rear_ack: CommandAcknowledgement | None = None
        errors: list[str] = []
        try:
            front_ack = self.actuator.write_wheel_speeds(
                PlatformId.FRONT, ActuatorCommand(header, command.front.wheel_speeds)
            )
        except Exception as exc:  # Adapter failures must close this gateway.
            errors.append(f"front actuator I/O error: {type(exc).__name__}: {exc}")
        try:
            rear_ack = self.actuator.write_wheel_speeds(
                PlatformId.REAR, ActuatorCommand(header, command.rear.wheel_speeds)
            )
        except Exception as exc:
            errors.append(f"rear actuator I/O error: {type(exc).__name__}: {exc}")

        try:
            now_after_io = float(self.clock.now_s())
        except Exception as exc:
            now_after_io = float("nan")
            errors.append(f"monotonic clock read failed after I/O: {type(exc).__name__}: {exc}")
        if not math.isfinite(now_after_io) or now_after_io < now:
            errors.append("monotonic clock moved backwards or became invalid")
        if not self._ack_is_valid(front_ack, header, now_after_io):
            errors.append("front actuator acknowledgement missing, rejected or mismatched")
        if not self._ack_is_valid(rear_ack, header, now_after_io):
            errors.append("rear actuator acknowledgement missing, rejected or mismatched")
        if errors:
            result = self._fault("; ".join(errors))
            return DriveDispatchResult(
                result.accepted, result.faulted, result.reason, front_ack, rear_ack
            )
        return DriveDispatchResult(
            True, False, "both actuator commands acknowledged", front_ack, rear_ack
        )
