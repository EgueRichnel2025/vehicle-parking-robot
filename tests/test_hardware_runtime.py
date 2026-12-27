# SPDX-License-Identifier: Apache-2.0
"""End-to-end runtime tests using fake sensor and actuator adapters."""
from __future__ import annotations

import runpy
from pathlib import Path

import pytest

from src.coordination import PlatformLinkPacket
from src.hardware import (
    ActuatorCommand,
    CassetteId,
    CommandAcknowledgement,
    DualPlatformDriveGateway,
    FourCassetteActuatorGateway,
    ExternalPoseSample,
    ImuSample,
    MissionTelemetryCollector,
    MissionTelemetryPorts,
    PlatformId,
    RuntimeStatus,
    TimedReading,
    VehicleMissionRuntime,
)
from src.mobility import WheelSpeeds

ROOT = Path(__file__).resolve().parents[1]
MISSION_SCRIPT = ROOT / "simulation/experiments/mobility/audit_compact_v2_vehicle_mission_v1.py"
BUILD_STACK = runpy.run_path(str(MISSION_SCRIPT))["_build_stack"]


class FakeHardware:
    def __init__(self, now_s: float = 1.0) -> None:
        self.now = now_s
        self.counters: dict[str, int] = {}
        self.heartbeat = {PlatformId.FRONT: 0, PlatformId.REAR: 0}
        self.estop = False
        self.stale_channel: str | None = None
        self.fail_sensor: str | None = None
        self.reject_cassette: tuple[CassetteId, str] | None = None
        self.reject_moving_platform: PlatformId | None = None
        self.cassette_calls: list[tuple[str, CassetteId, object, ActuatorCommand]] = []
        self.wheel_calls: list[tuple[PlatformId, WheelSpeeds, ActuatorCommand]] = []

    def now_s(self) -> float:
        return self.now

    def advance(self, dt_s: float = 0.02) -> None:
        self.now += dt_s

    def _sample(self, name: str, value: object) -> TimedReading:
        self.counters[name] = self.counters.get(name, 0) + 1
        timestamp = self.now - 1.0 if self.stale_channel == name else self.now
        return TimedReading(value, self.counters[name], timestamp)

    def _sensor_ok(self, name: str) -> None:
        if self.fail_sensor == name:
            raise OSError(f"fake {name} read failure")

    def read_wheel_speeds(self, platform: PlatformId):
        name = f"encoder:{platform.value}"
        self._sensor_ok(name)
        return self._sample(name, WheelSpeeds(0.0, 0.0, 0.0, 0.0))

    def read_imu(self):
        self._sensor_ok("imu")
        return self._sample("imu", ImuSample(0.0, 0.0, 0.0))

    def read_pose(self):
        self._sensor_ok("external_pose")
        return self._sample("external_pose", ExternalPoseSample(0.0, 0.0, 0.0))

    def _map(self, signal: str, value: object):
        self._sensor_ok(signal)
        return {
            cassette: self._sample(f"{signal}:{cassette.value}", value)
            for cassette in CassetteId
        }

    def read_loads_n(self):
        return self._map("load", 0.0)

    def read_heights_mm(self):
        return self._map("height", 0.0)

    def read_deployment_states(self):
        return self._map("deployed", False)

    def read_contact_states(self):
        return self._map("contact", False)

    def read_lock_states(self):
        return self._map("lock", False)

    def read_brake_states(self):
        return self._map("brake", True)

    def read_ground_support(self):
        return self._map("ground_support", False)

    def read_emergency_stop(self):
        self._sensor_ok("emergency_stop")
        return self._sample("emergency_stop", self.estop)

    def send_packet(self, packet):
        raise NotImplementedError

    def receive_packets(self, platform: PlatformId):
        self.heartbeat[platform] += 1
        return (PlatformLinkPacket(
            platform.value, self.heartbeat[platform], self.heartbeat[platform],
            0, self.now,
        ),)

    def _actuator_ack(self, command: ActuatorCommand, accepted: bool = True):
        return CommandAcknowledgement(
            command.header.sequence, command.header.epoch, accepted, self.now
        )

    def set_deployed(self, cassette, command):
        self.cassette_calls.append(("deploy", cassette, command.payload, command))
        return self._actuator_ack(command)

    def set_height_mm(self, cassette, command):
        self.cassette_calls.append(("lift_mm", cassette, command.payload, command))
        return self._actuator_ack(command)

    def set_engaged(self, cassette, command):
        self.cassette_calls.append(("lock", cassette, command.payload, command))
        return self._actuator_ack(command, self.reject_cassette != (cassette, "lock"))

    def set_applied(self, cassette, command):
        self.cassette_calls.append(("hold_brake", cassette, command.payload, command))
        return self._actuator_ack(command)

    def set_motion_stop(self, cassette, command):
        self.cassette_calls.append(("stop", cassette, command.payload, command))
        return self._actuator_ack(command)

    def write_wheel_speeds(self, platform: PlatformId, command: ActuatorCommand):
        speeds = command.payload
        self.wheel_calls.append((platform, speeds, command))
        moving = any(abs(value) > 1e-12 for value in speeds.as_dict().values())
        accepted = not (moving and platform == self.reject_moving_platform)
        return self._actuator_ack(command, accepted)


def build_runtime(hardware: FakeHardware | None = None):
    active = hardware or FakeHardware()
    mission, _plant, _links = BUILD_STACK()
    ports = MissionTelemetryPorts(
        clock=active,
        wheel_encoders=active,
        imu=active,
        external_pose=active,
        loads=active,
        heights=active,
        deployment=active,
        contacts=active,
        locks=active,
        brakes=active,
        emergency_stop=active,
        ground_support=active,
        platform_links=active,
    )
    collector = MissionTelemetryCollector(ports, max_sensor_age_s=0.1)
    cassette_gateway = FourCassetteActuatorGateway(
        deployment=active, lift=active, locks=active, brakes=active,
        motion_stop=active, clock=active,
    )
    drive_gateway = DualPlatformDriveGateway(active, active)
    runtime = VehicleMissionRuntime(mission, collector, cassette_gateway, drive_gateway)
    return runtime, active


def warm_runtime(runtime, hardware, count: int = 12):
    steps = []
    for _ in range(count):
        steps.append(runtime.step(0.02))
        hardware.advance()
    return steps


def test_runtime_collects_supervises_and_dispatches_zero_drive_in_standby():
    runtime, hardware = build_runtime()
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.RUNNING
    assert result.telemetry is not None and result.telemetry.healthy
    assert result.mission is not None
    assert result.mission.phase.value == "STANDBY"
    assert result.cassette_dispatch is not None and result.cassette_dispatch.accepted
    assert result.cassette_dispatch.acknowledgement_count == 20
    assert result.drive_dispatch is not None and result.drive_dispatch.accepted
    assert len(hardware.cassette_calls) == 20
    assert len(hardware.wheel_calls) == 2
    assert all(all(value == 0.0 for value in speeds.as_dict().values())
               for _, speeds, _ in hardware.wheel_calls)


def test_runtime_requires_healthy_preflight_before_start_and_then_dispatches_motion():
    runtime, hardware = build_runtime()
    with pytest.raises(RuntimeError, match="not ready"):
        runtime.start(preflight_verified=True)
    warm_runtime(runtime, hardware)
    assert runtime.mission.motion_ready
    runtime.start(preflight_verified=True)
    hardware.advance()
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.RUNNING
    assert result.mission is not None and result.mission.phase.value == "APPROACH"
    assert result.mission.drive_permit
    assert result.drive_dispatch is not None and result.drive_dispatch.accepted
    assert len(hardware.wheel_calls) >= 2
    assert any(abs(value) > 1e-12 for value in hardware.wheel_calls[-1][1].as_dict().values())


def test_runtime_does_not_advance_mission_on_stale_telemetry_and_latches():
    hardware = FakeHardware()
    runtime, hardware = build_runtime(hardware)
    hardware.stale_channel = "height:RR"
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.FAULT
    assert result.mission is None
    assert result.telemetry is not None and not result.telemetry.healthy
    assert runtime.mission.phase.value == "STANDBY"
    assert result.cassette_dispatch is not None and result.cassette_dispatch.accepted
    assert all(call[2] is True for call in hardware.cassette_calls if call[0] == "stop")
    assert result.drive_dispatch is not None and result.drive_dispatch.accepted
    assert result.drive_stop_dispatch is not None and result.drive_stop_dispatch.accepted
    assert len(hardware.wheel_calls) == 2
    before = (len(hardware.wheel_calls), len(hardware.cassette_calls))
    repeated = runtime.step(0.02)
    assert repeated is result
    assert (len(hardware.wheel_calls), len(hardware.cassette_calls)) == before


def test_runtime_dispatch_failure_on_cassette_requests_all_axis_stop_and_zero_drive():
    hardware = FakeHardware()
    hardware.reject_cassette = (CassetteId.RR, "lock")
    runtime, hardware = build_runtime(hardware)
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.FAULT
    assert result.cassette_dispatch is not None and result.cassette_dispatch.faulted
    assert len(hardware.cassette_calls) == 24
    stop_calls = [call for call in hardware.cassette_calls if call[0] == "stop"]
    assert len(stop_calls) == 8  # 4 normal outputs + 4 compensating stop requests
    assert all(value is True for _, _, value, _ in stop_calls[-4:])
    assert len(hardware.wheel_calls) == 2
    assert all(all(value == 0.0 for value in speeds.as_dict().values())
               for _, speeds, _ in hardware.wheel_calls)


def test_runtime_drive_failure_attempts_zero_speed_retry_and_latches():
    hardware = FakeHardware()
    runtime, hardware = build_runtime(hardware)
    warm_runtime(runtime, hardware)
    runtime.start(preflight_verified=True)
    hardware.reject_moving_platform = PlatformId.REAR
    hardware.advance()
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.FAULT
    assert result.drive_dispatch is not None and result.drive_dispatch.faulted
    assert len(hardware.wheel_calls) == 28  # 12 warm-up cycles + failed pair + stop retry
    assert all(all(value == 0.0 for value in speeds.as_dict().values())
               for _, speeds, _ in hardware.wheel_calls[-2:])
    assert result.drive_stop_dispatch is not None
    assert result.drive_stop_dispatch.accepted
    assert result.drive_stop_dispatch.front_ack is not None
    assert result.drive_stop_dispatch.rear_ack is not None
    assert "paired drive dispatch failed" in result.fault_reason


def test_runtime_active_estop_is_forwarded_to_mission_and_latched():
    hardware = FakeHardware()
    runtime, hardware = build_runtime(hardware)
    warm_runtime(runtime, hardware)
    runtime.start(preflight_verified=True)
    hardware.estop = True
    hardware.advance()
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.FAULT
    assert result.mission is not None and result.mission.phase.value == "FAULT"
    assert result.telemetry is not None and result.telemetry.healthy
    assert result.drive_dispatch is not None and result.drive_dispatch.accepted
    stop_calls = [call for call in hardware.cassette_calls if call[0] == "stop"]
    assert len(stop_calls) >= 4
    assert all(call[2] is True for call in stop_calls[-4:])


def test_runtime_rejects_mismatched_clock_instances_and_epoch():
    runtime, hardware = build_runtime()
    mission, _plant, _links = BUILD_STACK()
    ports = runtime.telemetry.ports
    collector = MissionTelemetryCollector(ports)
    other_clock = FakeHardware()
    cassette = FourCassetteActuatorGateway(
        deployment=other_clock, lift=other_clock, locks=other_clock,
        brakes=other_clock, motion_stop=other_clock, clock=other_clock,
    )
    drive = DualPlatformDriveGateway(other_clock, other_clock)
    with pytest.raises(ValueError, match="share one monotonic clock"):
        VehicleMissionRuntime(mission, collector, cassette, drive)


def test_runtime_rejects_gateway_command_epoch_mismatch():
    hardware = FakeHardware()
    mission, _plant, _links = BUILD_STACK()
    ports = MissionTelemetryPorts(
        clock=hardware, wheel_encoders=hardware, imu=hardware,
        external_pose=hardware, loads=hardware, heights=hardware,
        deployment=hardware, contacts=hardware, locks=hardware,
        brakes=hardware, emergency_stop=hardware, ground_support=hardware,
        platform_links=hardware,
    )
    collector = MissionTelemetryCollector(ports)
    cassette = FourCassetteActuatorGateway(
        deployment=hardware, lift=hardware, locks=hardware, brakes=hardware,
        motion_stop=hardware, clock=hardware, command_epoch=1,
    )
    drive = DualPlatformDriveGateway(hardware, hardware, command_epoch=0)
    with pytest.raises(ValueError, match="must match both actuator gateways"):
        VehicleMissionRuntime(mission, collector, cassette, drive, command_epoch=0)


def test_runtime_unexpected_telemetry_exception_still_attempts_stop():
    runtime, hardware = build_runtime()

    def fail_collection(**kwargs):
        raise RuntimeError("simulated collector defect")

    runtime.telemetry.collect = fail_collection
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.FAULT
    assert result.telemetry is not None and not result.telemetry.healthy
    assert "telemetry collector exception" in result.fault_reason
    assert len(hardware.wheel_calls) == 2
    assert all(all(value == 0.0 for value in speeds.as_dict().values())
               for _, speeds, _ in hardware.wheel_calls)
    assert result.cassette_dispatch is not None and result.cassette_dispatch.accepted


def test_runtime_preserves_latest_lock_command_when_mission_raises():
    runtime, hardware = build_runtime()

    def fail_after_lock_update(dt_s, feedback):
        runtime.mission.lift.commands["RR"]["lock"] = True
        runtime.mission.lift.commands["RR"]["lift_mm"] = 40.0
        raise RuntimeError("simulated mission supervisor defect")

    runtime.mission.step = fail_after_lock_update
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.FAULT
    rr_outputs = [call for call in hardware.cassette_calls if call[1] == CassetteId.RR]
    assert any(name == "lock" and value is True for name, _, value, _ in rr_outputs)
    assert any(name == "lift_mm" and value == 40.0 for name, _, value, _ in rr_outputs)
    stop_calls = [call for call in hardware.cassette_calls if call[0] == "stop"]
    assert len(stop_calls) == 4
    assert all(value is True for _, _, value, _ in stop_calls)


def test_runtime_latches_and_requests_stops_when_cycle_deadline_is_missed():
    runtime, hardware = build_runtime()
    first = runtime.step(0.02)
    assert first.status == RuntimeStatus.RUNNING
    before_mission_phase = runtime.mission.phase
    hardware.advance(0.101)
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.FAULT
    assert result.telemetry is None
    assert result.mission is None
    assert runtime.mission.phase == before_mission_phase
    assert "cycle deadline missed" in result.fault_reason
    assert result.cassette_dispatch is not None and result.cassette_dispatch.accepted
    assert result.drive_dispatch is not None and result.drive_dispatch.accepted
    stop_calls = [call for call in hardware.cassette_calls if call[0] == "stop"]
    assert len(stop_calls) >= 4
    assert all(call[2] is True for call in stop_calls[-4:])
    assert all(all(value == 0.0 for value in speeds.as_dict().values())
               for _, speeds, _ in hardware.wheel_calls[-2:])


def test_runtime_rejects_non_advancing_monotonic_cycle_clock():
    runtime, hardware = build_runtime()
    assert runtime.step(0.02).status == RuntimeStatus.RUNNING
    result = runtime.step(0.02)
    assert result.status == RuntimeStatus.FAULT
    assert "did not advance" in result.fault_reason


def test_runtime_requires_positive_cycle_gap_limit():
    runtime, _hardware = build_runtime()
    with pytest.raises(ValueError, match="max_cycle_gap_s"):
        VehicleMissionRuntime(
            runtime.mission, runtime.telemetry, runtime.cassette_gateway,
            runtime.drive_gateway, max_cycle_gap_s=0.0,
        )
