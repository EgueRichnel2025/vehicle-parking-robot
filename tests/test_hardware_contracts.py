# SPDX-License-Identifier: Apache-2.0
"""Contract and fail-closed tests for the hardware abstraction boundary."""
from __future__ import annotations

import pytest

from src.control.dual_platform_mobility import (
    DualPlatformDriveCommand,
    PlatformDriveCommand,
)
from src.hardware import (
    ActuatorCommand,
    CommandAcknowledgement,
    CommandHeader,
    DualPlatformDriveGateway,
    FeedbackFreshnessGate,
    ImuSample,
    PlatformId,
    TimedReading,
)
from src.hardware.ports import MonotonicClockPort, WheelActuatorPort
from src.mobility.mecanum_kinematics import BodyTwist, WheelSpeeds


class FakeClock:
    def __init__(self, now_s: float = 10.0) -> None:
        self.value = now_s

    def now_s(self) -> float:
        return self.value


class FakeWheelActuator:
    def __init__(self, clock: FakeClock) -> None:
        self.clock = clock
        self.calls: list[tuple[PlatformId, ActuatorCommand[WheelSpeeds]]] = []
        self.reject_platform: PlatformId | None = None
        self.raise_platform: PlatformId | None = None
        self.ack_sequence_offset = 0

    def write_wheel_speeds(
        self, platform: PlatformId, command: ActuatorCommand[WheelSpeeds]
    ) -> CommandAcknowledgement:
        self.calls.append((platform, command))
        if platform == self.raise_platform:
            raise OSError("simulated adapter disconnect")
        return CommandAcknowledgement(
            sequence=command.header.sequence + self.ack_sequence_offset,
            epoch=command.header.epoch,
            accepted=platform != self.reject_platform,
            acknowledged_at_s=self.clock.value,
            detail="fake acknowledgement",
        )


def make_drive_command(*, rear_vx: float = 0.2) -> DualPlatformDriveCommand:
    speeds_front = WheelSpeeds(1.0, 2.0, 3.0, 4.0)
    speeds_rear = WheelSpeeds(1.1, 2.1, 3.1, 4.1)
    front_twist = BodyTwist(0.2, 0.0, 0.0)
    rear_twist = BodyTwist(rear_vx, 0.0, 0.0)
    front = PlatformDriveCommand(front_twist, front_twist, front_twist, speeds_front, 1.0)
    rear = PlatformDriveCommand(rear_twist, rear_twist, rear_twist, speeds_rear, 1.0)
    return DualPlatformDriveCommand(front, rear, abs(0.2 - rear_vx), 0.0)


def make_gateway(clock: FakeClock | None = None, actuator: FakeWheelActuator | None = None):
    active_clock = clock or FakeClock()
    active_actuator = actuator or FakeWheelActuator(active_clock)
    return DualPlatformDriveGateway(active_actuator, active_clock), active_clock, active_actuator


def test_timed_reading_and_command_contracts_validate_metadata():
    assert TimedReading(4.2, sequence=1, captured_at_s=2.0).valid
    assert CommandHeader(3, 2, 1.0, 1.1).expires_at_s == pytest.approx(1.1)
    assert ImuSample(0.1, 0.2, -0.3).gyro_z_rad_s == pytest.approx(0.1)
    with pytest.raises(ValueError):
        TimedReading(1.0, sequence=-1, captured_at_s=2.0)
    with pytest.raises(ValueError):
        TimedReading(1.0, sequence=1, captured_at_s=float("nan"))
    with pytest.raises(ValueError):
        CommandHeader(1, 0, 3.0, 2.0)


def test_hardware_ports_are_structural_protocols():
    clock = FakeClock()
    actuator = FakeWheelActuator(clock)
    assert isinstance(clock, MonotonicClockPort)
    assert isinstance(actuator, WheelActuatorPort)


def test_freshness_gate_requires_all_valid_recent_monotonic_channels():
    gate = FeedbackFreshnessGate(("estop", "brake", "height"), max_age_s=0.2)
    readings = {
        "estop": TimedReading(False, 4, 9.9),
        "brake": TimedReading(True, 8, 9.95),
        "height": TimedReading(12.0, 2, 9.96),
    }
    assert gate.assess(readings, now_s=10.0).healthy
    assert gate.assess(readings, now_s=10.05).healthy  # repeated polling is legal

    stale = dict(readings)
    stale["height"] = TimedReading(12.0, 3, 9.0)
    status = gate.assess(stale, now_s=10.0)
    assert not status.healthy
    assert any("stale feedback: height" in reason for reason in status.reasons)


def test_freshness_gate_fails_closed_for_missing_invalid_future_and_rollback():
    gate = FeedbackFreshnessGate(("sensor",), max_age_s=0.1)
    good = TimedReading(1, 5, 1.0)
    assert gate.assess({"sensor": good}, now_s=1.0).healthy
    assert not gate.assess({}, now_s=1.01).healthy
    assert not gate.assess({"sensor": TimedReading(1, 5, 1.01, valid=False)}, now_s=1.02).healthy
    assert not gate.assess({"sensor": TimedReading(1, 6, 1.2)}, now_s=1.0).healthy
    rollback = gate.assess({"sensor": TimedReading(1, 4, 1.03)}, now_s=1.04)
    assert not rollback.healthy
    assert any("sequence rollback" in reason for reason in rollback.reasons)


def test_gateway_dispatches_both_platforms_with_identical_command_identity():
    gateway, _, actuator = make_gateway()
    result = gateway.dispatch(make_drive_command(), sequence=1, epoch=0, drive_permit=True)
    assert result.accepted and not result.faulted
    assert [platform for platform, _ in actuator.calls] == [PlatformId.FRONT, PlatformId.REAR]
    front_command, rear_command = actuator.calls[0][1], actuator.calls[1][1]
    assert front_command.header == rear_command.header
    assert front_command.header.sequence == 1
    assert front_command.header.epoch == 0
    assert front_command.header.expires_at_s == pytest.approx(10.1)
    assert front_command.payload == make_drive_command().front.wheel_speeds
    assert rear_command.payload == make_drive_command().rear.wheel_speeds


def test_gateway_never_writes_without_explicit_drive_permit():
    gateway, _, actuator = make_gateway()
    result = gateway.dispatch(make_drive_command(), sequence=1, epoch=0, drive_permit=False)
    assert not result.accepted and not result.faulted
    assert not actuator.calls


@pytest.mark.parametrize(
    "kwargs,expected",
    [
        ({"sequence": 1, "epoch": 4, "drive_permit": True}, "epoch"),
        ({"sequence": 1, "epoch": 0, "drive_permit": True, "issued_at_s": 9.0}, "old"),
        ({"sequence": 1, "epoch": 0, "drive_permit": True, "issued_at_s": 10.2}, "future"),
    ],
)
def test_gateway_rejects_unarmed_or_invalid_command_metadata(kwargs, expected):
    gateway, _, actuator = make_gateway()
    result = gateway.dispatch(make_drive_command(), **kwargs)
    assert not result.accepted
    assert expected in result.reason
    assert not actuator.calls


def test_gateway_rejects_twist_disagreement_without_actuator_io():
    gateway, _, actuator = make_gateway()
    result = gateway.dispatch(
        make_drive_command(rear_vx=0.3), sequence=1, epoch=0, drive_permit=True
    )
    assert not result.accepted
    assert "disagree" in result.reason
    assert not actuator.calls


def test_gateway_rejects_expired_command_before_actuator_io():
    clock = FakeClock(10.2)
    actuator = FakeWheelActuator(clock)
    gateway = DualPlatformDriveGateway(actuator, clock, command_ttl_s=0.1, max_issue_age_s=1.0)
    result = gateway.dispatch(
        make_drive_command(), sequence=1, epoch=0, drive_permit=True, issued_at_s=10.0
    )
    assert not result.accepted
    assert "expired" in result.reason
    assert not actuator.calls


def test_gateway_latches_fault_on_rejected_ack_and_refuses_replay():
    clock = FakeClock()
    actuator = FakeWheelActuator(clock)
    actuator.reject_platform = PlatformId.REAR
    gateway = DualPlatformDriveGateway(actuator, clock)
    first = gateway.dispatch(make_drive_command(), sequence=7, epoch=0, drive_permit=True)
    second = gateway.dispatch(make_drive_command(), sequence=8, epoch=0, drive_permit=True)
    assert first.faulted and not first.accepted
    assert "rear actuator acknowledgement" in first.reason
    assert second.faulted and second.reason == first.reason
    assert len(actuator.calls) == 2  # no I/O after the latched fault


def test_gateway_latches_fault_on_adapter_exception_and_ack_sequence_mismatch():
    clock = FakeClock()
    actuator = FakeWheelActuator(clock)
    actuator.raise_platform = PlatformId.FRONT
    gateway = DualPlatformDriveGateway(actuator, clock)
    result = gateway.dispatch(make_drive_command(), sequence=1, epoch=0, drive_permit=True)
    assert result.faulted
    assert "front actuator I/O error" in result.reason
    assert len(actuator.calls) == 2

    clock2 = FakeClock()
    actuator2 = FakeWheelActuator(clock2)
    actuator2.ack_sequence_offset = 1
    gateway2 = DualPlatformDriveGateway(actuator2, clock2)
    result2 = gateway2.dispatch(make_drive_command(), sequence=1, epoch=0, drive_permit=True)
    assert result2.faulted
    assert "acknowledgement" in result2.reason


def test_failed_dispatch_consumes_sequence_to_prevent_ambiguous_replay():
    clock = FakeClock()
    actuator = FakeWheelActuator(clock)
    actuator.reject_platform = PlatformId.REAR
    gateway = DualPlatformDriveGateway(actuator, clock)
    gateway.dispatch(make_drive_command(), sequence=4, epoch=0, drive_permit=True)
    # The latched fault blocks all later commands, including a replay of sequence 4.
    replay = gateway.dispatch(make_drive_command(), sequence=4, epoch=0, drive_permit=True)
    assert replay.faulted
    assert len(actuator.calls) == 2


def test_gateway_accepts_new_instance_only_for_explicit_new_epoch():
    clock = FakeClock()
    actuator = FakeWheelActuator(clock)
    gateway = DualPlatformDriveGateway(actuator, clock, command_epoch=3)
    wrong = gateway.dispatch(make_drive_command(), sequence=1, epoch=2, drive_permit=True)
    assert not wrong.accepted and not actuator.calls
    good = gateway.dispatch(make_drive_command(), sequence=1, epoch=3, drive_permit=True)
    assert good.accepted


def test_freshness_gate_rejects_timestamp_rollback_even_when_sequence_advances():
    gate = FeedbackFreshnessGate(("sensor",), max_age_s=2.0)
    assert gate.assess({"sensor": TimedReading("ok", 4, 10.0)}, now_s=10.0).healthy
    status = gate.assess({"sensor": TimedReading("ok", 5, 9.9)}, now_s=10.1)
    assert not status.healthy
    assert any("timestamp rollback" in reason for reason in status.reasons)


def test_freshness_gate_supports_channel_specific_age_limits():
    gate = FeedbackFreshnessGate(
        ("fast", "slow"), max_age_s=0.1, channel_max_age_s={"slow": 0.5}
    )
    readings = {
        "fast": TimedReading(1, 1, 9.95),
        "slow": TimedReading(1, 1, 9.7),
    }
    assert gate.assess(readings, now_s=10.0).healthy
    with pytest.raises(ValueError):
        FeedbackFreshnessGate(("sensor",), channel_max_age_s={"other": 0.2})
