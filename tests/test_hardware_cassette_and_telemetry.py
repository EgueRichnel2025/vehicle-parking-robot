# SPDX-License-Identifier: Apache-2.0
"""Tests for four-cassette actuator routing and mission telemetry collection."""
from __future__ import annotations

import pytest

from src.hardware import (
    ActuatorCommand,
    CassetteId,
    CommandAcknowledgement,
    FourCassetteActuatorGateway,
    MissionTelemetryCollector,
    MissionTelemetryPorts,
    PlatformId,
    TimedReading,
)
from src.mobility import WheelSpeeds


class FakeClock:
    def __init__(self, now_s: float = 100.0) -> None:
        self.now = now_s

    def now_s(self) -> float:
        return self.now


class FakeCassetteActuators:
    def __init__(self, clock: FakeClock) -> None:
        self.clock = clock
        self.calls: list[tuple[str, CassetteId, object, ActuatorCommand]] = []
        self.reject: tuple[CassetteId, str] | None = None
        self.raise_on: tuple[CassetteId, str] | None = None

    def _ack(self, name: str, cassette: CassetteId, command: ActuatorCommand):
        self.calls.append((name, cassette, command.payload, command))
        if self.raise_on == (cassette, name):
            raise OSError("simulated cassette adapter failure")
        return CommandAcknowledgement(
            command.header.sequence,
            command.header.epoch,
            self.reject != (cassette, name),
            self.clock.now,
        )

    def set_deployed(self, cassette, command):
        return self._ack("deploy", cassette, command)

    def set_height_mm(self, cassette, command):
        return self._ack("lift_mm", cassette, command)

    def set_engaged(self, cassette, command):
        return self._ack("lock", cassette, command)

    def set_applied(self, cassette, command):
        return self._ack("hold_brake", cassette, command)

    def set_motion_stop(self, cassette, command):
        return self._ack("stop", cassette, command)


class FakeWheelEncoder:
    def __init__(self, sensors):
        self.sensors = sensors

    def read_wheel_speeds(self, platform):
        self.sensors._maybe_fail("wheel_encoders")
        return self.sensors._reading(
            "front_encoder" if platform == PlatformId.FRONT else "rear_encoder",
            WheelSpeeds(1.0, 1.0, 1.0, 1.0),
        )


class FakeImu:
    def __init__(self, sensors):
        self.sensors = sensors

    def read_imu(self):
        self.sensors._maybe_fail("imu")
        from src.hardware import ImuSample
        return self.sensors._reading("imu", ImuSample(0.02, 0.1, -0.1))


class FakeExternalPose:
    def __init__(self, sensors):
        self.sensors = sensors

    def read_pose(self):
        self.sensors._maybe_fail("external_pose")
        from src.hardware import ExternalPoseSample
        return self.sensors._reading("external_pose", ExternalPoseSample(1.2, -0.4, 0.3))


class FakeMapSensor:
    def __init__(self, sensors, signal, values):
        self.sensors = sensors
        self.signal = signal
        self.values = values

    def _read(self):
        self.sensors._maybe_fail(self.signal)
        return {
            cassette: self.sensors._reading(
                f"{self.signal}:{cassette.value}", self.values[cassette]
            )
            for cassette in CassetteId
        }

    def read_loads_n(self):
        return self._read()

    def read_heights_mm(self):
        return self._read()

    def read_deployment_states(self):
        return self._read()

    def read_contact_states(self):
        return self._read()

    def read_lock_states(self):
        return self._read()

    def read_brake_states(self):
        return self._read()

    def read_ground_support(self):
        return self._read()


class FakeEmergencyStop:
    def __init__(self, sensors):
        self.sensors = sensors

    def read_emergency_stop(self):
        self.sensors._maybe_fail("emergency_stop")
        return self.sensors._reading("emergency_stop", self.sensors.estop)


class FakeLinks:
    def __init__(self, sensors):
        self.sensors = sensors

    def send_packet(self, packet):
        raise NotImplementedError

    def receive_packets(self, platform):
        self.sensors._maybe_fail(f"{platform.value}_link")
        return ()


class FakeSensorBank:
    def __init__(self, clock: FakeClock):
        self.clock = clock
        self.sequence = 10
        self.estop = False
        self.fail_channel: str | None = None
        self.overrides: dict[str, TimedReading] = {}
        self.values = {
            "load": {cassette: 0.0 for cassette in CassetteId},
            "height": {cassette: 0.0 for cassette in CassetteId},
            "deployed": {cassette: False for cassette in CassetteId},
            "contact": {cassette: False for cassette in CassetteId},
            "lock": {cassette: False for cassette in CassetteId},
            "brake": {cassette: True for cassette in CassetteId},
            "ground_support": {cassette: False for cassette in CassetteId},
        }

    def _maybe_fail(self, channel):
        if self.fail_channel == channel:
            raise OSError(f"simulated {channel} sensor failure")

    def _reading(self, channel, value):
        if channel in self.overrides:
            return self.overrides[channel]
        return TimedReading(value, self.sequence, self.clock.now)


def build_sensor_bank(clock):
    bank = FakeSensorBank(clock)
    links = FakeLinks(bank)
    ports = MissionTelemetryPorts(
        clock=clock,
        wheel_encoders=FakeWheelEncoder(bank),
        imu=FakeImu(bank),
        external_pose=FakeExternalPose(bank),
        loads=FakeMapSensor(bank, "load", bank.values["load"]),
        heights=FakeMapSensor(bank, "height", bank.values["height"]),
        deployment=FakeMapSensor(bank, "deployed", bank.values["deployed"]),
        contacts=FakeMapSensor(bank, "contact", bank.values["contact"]),
        locks=FakeMapSensor(bank, "lock", bank.values["lock"]),
        brakes=FakeMapSensor(bank, "brake", bank.values["brake"]),
        emergency_stop=FakeEmergencyStop(bank),
        ground_support=FakeMapSensor(bank, "ground_support", bank.values["ground_support"]),
        platform_links=links,
    )
    return bank, MissionTelemetryCollector(ports, max_sensor_age_s=0.1)


def cassette_commands():
    return {
        cassette.value: {
            "deploy": True,
            "lift_mm": 40.0 + index,
            "lock": True,
            "hold_brake": True,
            "stop": False,
        }
        for index, cassette in enumerate(CassetteId)
    }


def build_cassette_gateway(clock, fake):
    return FourCassetteActuatorGateway(
        deployment=fake,
        lift=fake,
        locks=fake,
        brakes=fake,
        motion_stop=fake,
        clock=clock,
    )


def test_cassette_gateway_routes_all_twenty_outputs_with_same_identity():
    clock = FakeClock()
    fake = FakeCassetteActuators(clock)
    gateway = build_cassette_gateway(clock, fake)
    result = gateway.dispatch(cassette_commands(), sequence=12, epoch=0)
    assert result.accepted and not result.faulted
    assert result.acknowledgement_count == 20
    assert len(fake.calls) == 20
    assert {call[1] for call in fake.calls} == set(CassetteId)
    assert {call[3].header.sequence for call in fake.calls} == {12}
    assert {call[3].header.epoch for call in fake.calls} == {0}
    assert next(call[2] for call in fake.calls if call[0] == "lift_mm" and call[1] == CassetteId.RR) == 43.0


def test_cassette_gateway_rejects_incomplete_or_unsafe_commands_without_io():
    clock = FakeClock()
    fake = FakeCassetteActuators(clock)
    gateway = build_cassette_gateway(clock, fake)
    incomplete = cassette_commands()
    incomplete.pop("RR")
    result = gateway.dispatch(incomplete, sequence=1, epoch=0)
    assert not result.accepted and not result.faulted
    assert not fake.calls

    negative = cassette_commands()
    negative["FL"]["lift_mm"] = -1.0
    result = gateway.dispatch(negative, sequence=1, epoch=0)
    assert not result.accepted
    assert not fake.calls

    bad_bool = cassette_commands()
    bad_bool["FR"]["stop"] = 1
    result = gateway.dispatch(bad_bool, sequence=1, epoch=0)
    assert not result.accepted
    assert not fake.calls


def test_cassette_gateway_faults_and_latches_on_one_rejected_output():
    clock = FakeClock()
    fake = FakeCassetteActuators(clock)
    fake.reject = (CassetteId.RR, "lock")
    gateway = build_cassette_gateway(clock, fake)
    result = gateway.dispatch(cassette_commands(), sequence=2, epoch=0)
    assert not result.accepted and result.faulted
    assert result.acknowledgement_count == 24
    assert any("RR.lock" in name for name in result.failed_outputs)
    assert len(fake.calls) == 24
    assert all(name == "stop" and payload is True
               for name, _, payload, _ in fake.calls[-4:])
    assert {call[3].header.sequence for call in fake.calls[-4:]} == {3}
    again = gateway.dispatch(cassette_commands(), sequence=4, epoch=0)
    assert again.faulted
    assert len(fake.calls) == 24


def test_cassette_gateway_faults_on_adapter_exception_but_attempts_other_outputs():
    clock = FakeClock()
    fake = FakeCassetteActuators(clock)
    fake.raise_on = (CassetteId.FL, "lift_mm")
    gateway = build_cassette_gateway(clock, fake)
    result = gateway.dispatch(cassette_commands(), sequence=4, epoch=0)
    assert result.faulted
    assert len(fake.calls) == 24
    assert any("FL.lift_mm I/O error" in name for name in result.failed_outputs)
    assert all(name == "stop" and payload is True
               for name, _, payload, _ in fake.calls[-4:])


def test_telemetry_collector_creates_complete_mission_feedback_snapshot():
    clock = FakeClock()
    bank, collector = build_sensor_bank(clock)
    result = collector.collect(insertion_clearance_verified=True, parking_surface_verified=True)
    assert result.healthy and result.feedback is not None
    assert result.channels_checked == 33
    assert result.feedback.front_encoder_wheels.front_left_rad_s == 1.0
    assert result.feedback.imu_yaw_rate_rad_s == pytest.approx(0.02)
    assert result.feedback.external_pose.x_m == pytest.approx(1.2)
    assert result.feedback.lift_sensors.brakes_applied
    assert result.feedback.insertion_clearance_verified
    assert result.feedback.parking_surface_verified
    assert not result.feedback.lift_sensors.emergency_stop


def test_telemetry_collector_fails_closed_for_missing_or_stale_cassette_data():
    clock = FakeClock()
    bank, collector = build_sensor_bank(clock)
    bank.overrides["height:RR"] = TimedReading(12.0, 2, 99.0)
    result = collector.collect()
    assert not result.healthy
    assert result.feedback is None
    assert any("stale feedback: height:RR" in reason for reason in result.reasons)

    bank, collector = build_sensor_bank(clock)
    bank.fail_channel = "load"
    result = collector.collect()
    assert not result.healthy and result.feedback is None
    assert any("load: read failed" in reason for reason in result.reasons)


def test_telemetry_collector_rejects_nonfinite_and_wrongly_typed_sensor_values():
    clock = FakeClock()
    bank, collector = build_sensor_bank(clock)
    bank.values["height"][CassetteId.FL] = float("nan")
    result = collector.collect()
    assert not result.healthy and result.feedback is None
    assert any("height:FL: measurement out of range" in reason for reason in result.reasons)

    bank, collector = build_sensor_bank(clock)
    bank.values["contact"][CassetteId.FR] = 1
    result = collector.collect()
    assert not result.healthy and result.feedback is None
    assert any("contact:FR: expected bool" in reason for reason in result.reasons)


def test_telemetry_collector_detects_sequence_rollback_and_port_failure():
    clock = FakeClock()
    bank, collector = build_sensor_bank(clock)
    assert collector.collect().healthy
    bank.sequence -= 1
    result = collector.collect()
    assert not result.healthy and result.feedback is None
    assert any("sequence rollback" in reason for reason in result.reasons)

    bank, collector = build_sensor_bank(clock)
    bank.fail_channel = "imu"
    result = collector.collect()
    assert not result.healthy and result.feedback is None
    assert any("imu: read failed" in reason for reason in result.reasons)


def test_telemetry_collector_supports_per_channel_freshness_limits():
    clock = FakeClock()
    bank, collector = build_sensor_bank(clock)
    bank.overrides["external_pose"] = TimedReading(
        __import__("src.hardware", fromlist=["ExternalPoseSample"]).ExternalPoseSample(1.2, -0.4, 0.3),
        10, 99.8,
    )
    ports = collector.ports
    collector = MissionTelemetryCollector(
        ports, max_sensor_age_s=0.1, channel_max_age_s={"external_pose": 0.5}
    )
    result = collector.collect()
    assert result.healthy and result.feedback is not None


def test_telemetry_collector_preserves_emergency_stop_as_a_valid_active_signal():
    clock = FakeClock()
    bank, collector = build_sensor_bank(clock)
    bank.estop = True
    result = collector.collect()
    assert result.healthy and result.feedback is not None
    assert result.feedback.lift_sensors.emergency_stop is True
