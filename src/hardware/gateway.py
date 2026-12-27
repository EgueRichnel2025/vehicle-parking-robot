# SPDX-License-Identifier: Apache-2.0
"""Fail-closed command boundary for the paired wheel-drive actuators."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Callable, Mapping

if TYPE_CHECKING:
    from src.control.dual_platform_mobility import DualPlatformDriveCommand

from .contracts import (
    ActuatorCommand,
    CommandAcknowledgement,
    CommandHeader,
    PlatformId,
    TimedReading,
)
from .ports import (
    CassetteDeploymentPort,
    CassetteMotionStopPort,
    HoldingBrakeActuatorPort,
    LiftActuatorPort,
    MechanicalLockActuatorPort,
    MonotonicClockPort,
    WheelActuatorPort,
)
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

    def __init__(
        self,
        required_channels: tuple[str, ...],
        max_age_s: float = 0.1,
        *,
        channel_max_age_s: Mapping[str, float] | None = None,
    ) -> None:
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
        overrides = dict(channel_max_age_s or {})
        unknown = set(overrides) - set(channels)
        if unknown:
            raise ValueError(f"unknown channel-specific age limits: {sorted(unknown)}")
        self._age_limits: dict[str, float] = {}
        for channel, limit in overrides.items():
            value = float(limit)
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(f"age limit for {channel} must be finite and positive")
            self._age_limits[channel] = value
        self._last_sequences: dict[str, int] = {}
        self._last_timestamps: dict[str, float] = {}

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
            elif age > self._age_limits.get(channel, self.max_age_s):
                limit = self._age_limits.get(channel, self.max_age_s)
                reasons.append(f"stale feedback: {channel} ({age:.3f} s > {limit:.3f} s)")
            previous = self._last_sequences.get(channel)
            previous_timestamp = self._last_timestamps.get(channel)
            if previous is not None and reading.sequence < previous:
                reasons.append(f"sequence rollback: {channel}")
            else:
                self._last_sequences[channel] = reading.sequence
            if previous_timestamp is not None and reading.captured_at_s < previous_timestamp:
                reasons.append(f"timestamp rollback: {channel}")
            elif previous_timestamp is None or reading.captured_at_s >= previous_timestamp:
                self._last_timestamps[channel] = reading.captured_at_s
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
        if command.commands_match is not True:
            return DriveDispatchResult(False, False, "front/rear body-twist commands disagree")
        front_speeds = getattr(getattr(command, "front", None), "wheel_speeds", None)
        rear_speeds = getattr(getattr(command, "rear", None), "wheel_speeds", None)
        if (not isinstance(front_speeds, WheelSpeeds)
                or not isinstance(rear_speeds, WheelSpeeds)):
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
                PlatformId.FRONT, ActuatorCommand(header, front_speeds)
            )
        except Exception as exc:  # Adapter failures must close this gateway.
            errors.append(f"front actuator I/O error: {type(exc).__name__}: {exc}")
        try:
            rear_ack = self.actuator.write_wheel_speeds(
                PlatformId.REAR, ActuatorCommand(header, rear_speeds)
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


    def dispatch_stop(
        self,
        *,
        sequence: int,
        epoch: int,
        issued_at_s: float | None = None,
    ) -> DriveDispatchResult:
        """Best-effort zero-wheel-speed request, including after a latched fault.

        This path deliberately bypasses the normal motion-permit and gateway
        fault checks. It does not bypass command identity, expiry or ack checks,
        and it is not a hardware emergency-stop function.
        """
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
            return DriveDispatchResult(False, self.faulted, "invalid stop sequence")
        if (isinstance(epoch, bool) or not isinstance(epoch, int)
                or epoch != self.command_epoch):
            return DriveDispatchResult(False, self.faulted, "stop command epoch mismatch")
        if sequence <= self._last_sequence:
            return DriveDispatchResult(
                False, self.faulted, "stop sequence is duplicate or out of order"
            )
        try:
            now = float(self.clock.now_s())
            issued = now if issued_at_s is None else float(issued_at_s)
        except Exception as exc:
            return self._fault(f"stop clock read failed: {type(exc).__name__}: {exc}")
        if (not math.isfinite(now) or now < 0.0 or not math.isfinite(issued)
                or issued < 0.0 or issued > now + 1e-9):
            return self._fault("stop command timestamp is invalid")
        if now - issued > self.max_issue_age_s:
            return DriveDispatchResult(False, self.faulted, "stop command is too old")
        header = CommandHeader(sequence, epoch, issued, issued + self.command_ttl_s)
        if now >= header.expires_at_s:
            return DriveDispatchResult(False, self.faulted, "stop command expired before dispatch")
        self._last_sequence = sequence
        zero = WheelSpeeds(0.0, 0.0, 0.0, 0.0)
        acknowledgements: dict[PlatformId, CommandAcknowledgement | None] = {
            PlatformId.FRONT: None,
            PlatformId.REAR: None,
        }
        errors: list[str] = []
        for platform in (PlatformId.FRONT, PlatformId.REAR):
            try:
                acknowledgements[platform] = self.actuator.write_wheel_speeds(
                    platform, ActuatorCommand(header, zero)
                )
            except Exception as exc:
                errors.append(f"{platform.value} zero-speed I/O error: {type(exc).__name__}: {exc}")
        try:
            completed_at = float(self.clock.now_s())
        except Exception as exc:
            completed_at = float("nan")
            errors.append(f"stop clock read after I/O failed: {type(exc).__name__}: {exc}")
        if not math.isfinite(completed_at) or completed_at < now:
            errors.append("stop clock moved backwards or became invalid")
        for platform, ack in acknowledgements.items():
            if not self._ack_is_valid(ack, header, completed_at):
                errors.append(f"{platform.value} zero-speed acknowledgement missing or rejected")
        if errors:
            result = self._fault("; ".join(errors))
            return DriveDispatchResult(
                False, True, result.reason,
                acknowledgements[PlatformId.FRONT], acknowledgements[PlatformId.REAR],
            )
        reason = "zero-speed request acknowledged"
        if self.faulted:
            reason += "; gateway fault remains latched"
        return DriveDispatchResult(
            True, self.faulted, reason,
            acknowledgements[PlatformId.FRONT], acknowledgements[PlatformId.REAR],
        )


@dataclass(frozen=True, slots=True)
class CassetteDispatchResult:
    accepted: bool
    faulted: bool
    reason: str
    acknowledgement_count: int
    failed_outputs: tuple[str, ...]


class FourCassetteActuatorGateway:
    """Translate four LiftSupervisor output maps into typed cassette writes.

    The stop output is a normal software motion-stop request. It is not the
    physical emergency-stop circuit and has no safety-rated behavior implied.
    """

    def __init__(
        self,
        deployment: CassetteDeploymentPort,
        lift: LiftActuatorPort,
        locks: MechanicalLockActuatorPort,
        brakes: HoldingBrakeActuatorPort,
        motion_stop: CassetteMotionStopPort,
        clock: MonotonicClockPort,
        *,
        command_ttl_s: float = 0.1,
        command_epoch: int = 0,
        max_issue_age_s: float = 0.05,
    ) -> None:
        expected = (
            (deployment, CassetteDeploymentPort, "deployment"),
            (lift, LiftActuatorPort, "lift"),
            (locks, MechanicalLockActuatorPort, "mechanical locks"),
            (brakes, HoldingBrakeActuatorPort, "holding brakes"),
            (motion_stop, CassetteMotionStopPort, "motion stop"),
        )
        for adapter, protocol, name in expected:
            if not isinstance(adapter, protocol):
                raise TypeError(f"{name} adapter does not implement {protocol.__name__}")
        ttl = float(command_ttl_s)
        max_age = float(max_issue_age_s)
        if not math.isfinite(ttl) or ttl <= 0.0:
            raise ValueError("command_ttl_s must be finite and greater than zero")
        if not math.isfinite(max_age) or max_age <= 0.0:
            raise ValueError("max_issue_age_s must be finite and greater than zero")
        if (isinstance(command_epoch, bool) or not isinstance(command_epoch, int)
                or command_epoch < 0):
            raise ValueError("command_epoch must be a nonnegative integer")
        self.deployment = deployment
        self.lift = lift
        self.locks = locks
        self.brakes = brakes
        self.motion_stop = motion_stop
        self.clock = clock
        self.command_ttl_s = ttl
        self.max_issue_age_s = max_age
        self.command_epoch = command_epoch
        self._last_sequence = -1
        self._fault_reason = ""

    @property
    def faulted(self) -> bool:
        return bool(self._fault_reason)

    @property
    def fault_reason(self) -> str:
        return self._fault_reason

    def dispatch(
        self,
        commands: Mapping[str, Mapping[str, object]],
        *,
        sequence: int,
        epoch: int,
        issued_at_s: float | None = None,
    ) -> CassetteDispatchResult:
        from .contracts import CassetteId

        if self.faulted:
            return CassetteDispatchResult(False, True, self._fault_reason, 0, ())
        if not isinstance(commands, Mapping):
            return CassetteDispatchResult(False, False, "cassette commands must be a mapping", 0, ())
        required_wheels = tuple(cassette.value for cassette in CassetteId)
        required_fields = ("deploy", "lift_mm", "lock", "hold_brake", "stop")
        normalized: dict[CassetteId, dict[str, object]] = {}
        for wheel in required_wheels:
            value = commands.get(wheel)
            if (not isinstance(value, Mapping) or set(value) != set(required_fields)):
                return CassetteDispatchResult(
                    False, False, f"incomplete cassette command: {wheel}", 0, ()
                )
            deploy = value["deploy"]
            lock = value["lock"]
            brake = value["hold_brake"]
            stop = value["stop"]
            try:
                if isinstance(value["lift_mm"], bool) or isinstance(value["lift_mm"], str):
                    raise ValueError("height must be numeric")
                height = float(value["lift_mm"])
            except (TypeError, ValueError, OverflowError):
                return CassetteDispatchResult(
                    False, False, f"invalid lift height command: {wheel}", 0, ()
                )
            if any(type(flag) is not bool for flag in (deploy, lock, brake, stop)):
                return CassetteDispatchResult(
                    False, False, f"non-boolean cassette output: {wheel}", 0, ()
                )
            if not math.isfinite(height) or height < 0.0:
                return CassetteDispatchResult(
                    False, False, f"invalid lift height command: {wheel}", 0, ()
                )
            normalized[CassetteId(wheel)] = {
                "deploy": deploy, "lift_mm": height, "lock": lock,
                "hold_brake": brake, "stop": stop,
            }
        if set(commands) != set(required_wheels):
            return CassetteDispatchResult(
                False, False, "unexpected or missing cassette command keys", 0, ()
            )
        if isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 0:
            return CassetteDispatchResult(False, False, "invalid command sequence", 0, ())
        if (isinstance(epoch, bool) or not isinstance(epoch, int)
                or epoch != self.command_epoch):
            return CassetteDispatchResult(False, False, "command epoch mismatch", 0, ())
        if sequence <= self._last_sequence:
            return CassetteDispatchResult(
                False, False, "command sequence is duplicate or out of order", 0, ()
            )
        try:
            now = float(self.clock.now_s())
            issued = now if issued_at_s is None else float(issued_at_s)
        except Exception as exc:
            self._fault_reason = f"clock or issue-time failure: {type(exc).__name__}: {exc}"
            return CassetteDispatchResult(False, True, self._fault_reason, 0, ())
        if (not math.isfinite(now) or now < 0.0 or not math.isfinite(issued)
                or issued < 0.0 or issued > now + 1e-9):
            return CassetteDispatchResult(False, False, "invalid command timestamp", 0, ())
        if now - issued > self.max_issue_age_s:
            return CassetteDispatchResult(False, False, "command too old to dispatch", 0, ())
        header = CommandHeader(sequence, epoch, issued, issued + self.command_ttl_s)
        if now >= header.expires_at_s:
            return CassetteDispatchResult(False, False, "command expired before dispatch", 0, ())

        # A failed write may have been accepted by the device; never replay its sequence.
        self._last_sequence = sequence
        acknowledgements: list[tuple[str, CommandAcknowledgement | None]] = []
        failures: list[str] = []
        adapters: tuple[tuple[str, Callable], ...] = (
            ("deploy", self.deployment.set_deployed),
            ("lift_mm", self.lift.set_height_mm),
            ("lock", self.locks.set_engaged),
            ("hold_brake", self.brakes.set_applied),
            ("stop", self.motion_stop.set_motion_stop),
        )
        for cassette, values in normalized.items():
            for field, writer in adapters:
                label = f"{cassette.value}.{field}"
                try:
                    ack = writer(cassette, ActuatorCommand(header, values[field]))
                except Exception as exc:
                    ack = None
                    failures.append(f"{label} I/O error: {type(exc).__name__}: {exc}")
                acknowledgements.append((label, ack))

        try:
            now_after_io = float(self.clock.now_s())
        except Exception as exc:
            now_after_io = float("nan")
            failures.append(f"clock read after I/O failed: {type(exc).__name__}: {exc}")
        for label, ack in acknowledgements:
            valid_ack = (
                isinstance(ack, CommandAcknowledgement)
                and ack.accepted
                and ack.sequence == header.sequence
                and ack.epoch == header.epoch
                and header.issued_at_s <= ack.acknowledged_at_s <= now_after_io + 1e-9
                and ack.acknowledged_at_s < header.expires_at_s
            )
            if not valid_ack:
                failures.append(f"{label} acknowledgement missing, rejected or mismatched")
        if not math.isfinite(now_after_io) or now_after_io < now:
            failures.append("monotonic clock moved backwards or became invalid")
        if failures:
            # Best-effort controlled stop for all four cassette axes. This is
            # not a physical emergency stop and cannot undo accepted commands.
            stop_acknowledgements = 0
            stop_sequence = sequence + 1
            self._last_sequence = stop_sequence
            try:
                stop_issued_at = float(self.clock.now_s())
                stop_header = CommandHeader(
                    stop_sequence, epoch, stop_issued_at,
                    stop_issued_at + self.command_ttl_s,
                )
                stop_acks: list[tuple[str, CommandAcknowledgement | None]] = []
                for cassette in normalized:
                    label = f"{cassette.value}.fault_motion_stop"
                    try:
                        ack = self.motion_stop.set_motion_stop(
                            cassette, ActuatorCommand(stop_header, True)
                        )
                    except Exception as exc:
                        ack = None
                        failures.append(
                            f"{label} I/O error: {type(exc).__name__}: {exc}"
                        )
                    stop_acknowledgements += 1
                    stop_acks.append((label, ack))
                stop_completed_at = float(self.clock.now_s())
                for label, ack in stop_acks:
                    valid_stop_ack = (
                        isinstance(ack, CommandAcknowledgement)
                        and ack.accepted
                        and ack.sequence == stop_header.sequence
                        and ack.epoch == stop_header.epoch
                        and stop_header.issued_at_s <= ack.acknowledged_at_s
                        <= stop_completed_at + 1e-9
                        and ack.acknowledged_at_s < stop_header.expires_at_s
                    )
                    if not valid_stop_ack:
                        failures.append(f"{label} acknowledgement missing or rejected")
            except Exception as exc:
                failures.append(
                    f"best-effort cassette stop could not be issued: {type(exc).__name__}: {exc}"
                )
            self._fault_reason = "; ".join(failures)
            return CassetteDispatchResult(
                False, True, self._fault_reason,
                len(acknowledgements) + stop_acknowledgements, tuple(failures)
            )
        return CassetteDispatchResult(
            True, False, "all cassette outputs acknowledged", len(acknowledgements), ()
        )
