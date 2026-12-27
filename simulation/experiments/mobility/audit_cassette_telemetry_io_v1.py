#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Deterministic fake-HAL audit for cassette outputs and mission telemetry."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.hardware import (
    ActuatorCommand,
    CassetteId,
    CommandAcknowledgement,
    ExternalPoseSample,
    FourCassetteActuatorGateway,
    ImuSample,
    MissionTelemetryCollector,
    MissionTelemetryPorts,
    PlatformId,
    TimedReading,
)
from src.mobility import WheelSpeeds

OUTPUT_CSV = ROOT / "simulation/results/cassette_telemetry_io_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/cassette_telemetry_io_v1.json"


class FakeClock:
    def __init__(self, now_s: float = 8.0) -> None:
        self.now = now_s

    def now_s(self) -> float:
        return self.now


class FakeCassetteOutputs:
    def __init__(self, clock: FakeClock) -> None:
        self.clock = clock
        self.calls: list[tuple[str, CassetteId, object, ActuatorCommand]] = []
        self.reject: tuple[CassetteId, str] | None = None

    def _write(self, field: str, cassette: CassetteId, command: ActuatorCommand):
        self.calls.append((field, cassette, command.payload, command))
        return CommandAcknowledgement(
            command.header.sequence, command.header.epoch,
            self.reject != (cassette, field), self.clock.now,
        )

    def set_deployed(self, cassette, command):
        return self._write("deploy", cassette, command)

    def set_height_mm(self, cassette, command):
        return self._write("lift_mm", cassette, command)

    def set_engaged(self, cassette, command):
        return self._write("lock", cassette, command)

    def set_applied(self, cassette, command):
        return self._write("hold_brake", cassette, command)

    def set_motion_stop(self, cassette, command):
        return self._write("stop", cassette, command)


class FakeSensorBank:
    def __init__(self, clock: FakeClock) -> None:
        self.clock = clock
        self.estop = False
        self.stale_height = False

    def _reading(self, value, captured_at_s: float | None = None):
        return TimedReading(value, 1, self.clock.now if captured_at_s is None else captured_at_s)

    def read_wheel_speeds(self, platform: PlatformId):
        return self._reading(WheelSpeeds(0.0, 0.0, 0.0, 0.0))

    def read_imu(self):
        return self._reading(ImuSample(0.0, 0.0, 0.0))

    def read_pose(self):
        return self._reading(ExternalPoseSample(0.0, 0.0, 0.0))

    def _states(self, value, *, stale=False):
        return {
            cassette: self._reading(
                value, self.clock.now - 0.5 if stale else None
            )
            for cassette in CassetteId
        }

    def read_loads_n(self):
        return self._states(0.0)

    def read_heights_mm(self):
        return self._states(0.0, stale=self.stale_height)

    def read_deployment_states(self):
        return self._states(False)

    def read_contact_states(self):
        return self._states(False)

    def read_lock_states(self):
        return self._states(False)

    def read_brake_states(self):
        return self._states(True)

    def read_ground_support(self):
        return self._states(False)

    def read_emergency_stop(self):
        return self._reading(self.estop)

    def send_packet(self, packet):
        raise NotImplementedError

    def receive_packets(self, platform: PlatformId):
        return ()


def _commands():
    return {
        cassette.value: {
            "deploy": False,
            "lift_mm": 0.0,
            "lock": False,
            "hold_brake": True,
            "stop": False,
        }
        for cassette in CassetteId
    }


def _cassette_gateway(clock, outputs):
    return FourCassetteActuatorGateway(
        deployment=outputs, lift=outputs, locks=outputs, brakes=outputs,
        motion_stop=outputs, clock=clock,
    )


def _telemetry_collector(clock, sensors):
    return MissionTelemetryCollector(MissionTelemetryPorts(
        clock=clock,
        wheel_encoders=sensors,
        imu=sensors,
        external_pose=sensors,
        loads=sensors,
        heights=sensors,
        deployment=sensors,
        contacts=sensors,
        locks=sensors,
        brakes=sensors,
        emergency_stop=sensors,
        ground_support=sensors,
        platform_links=sensors,
    ))


def _row(scenario: str, passed: bool, detail: str) -> dict[str, object]:
    return {"scenario": scenario, "passed": passed, "detail": detail}


def run_audit() -> dict[str, object]:
    rows: list[dict[str, object]] = []

    clock = FakeClock()
    outputs = FakeCassetteOutputs(clock)
    cassette_gateway = _cassette_gateway(clock, outputs)
    nominal_dispatch = cassette_gateway.dispatch(_commands(), sequence=10, epoch=0)
    cassette_nominal = nominal_dispatch.accepted and len(outputs.calls) == 20
    rows.append(_row("cassette_nominal_all_20_outputs_acknowledged", cassette_nominal,
                     nominal_dispatch.reason))

    clock = FakeClock()
    outputs = FakeCassetteOutputs(clock)
    outputs.reject = (CassetteId.RR, "lock")
    cassette_gateway = _cassette_gateway(clock, outputs)
    failed_dispatch = cassette_gateway.dispatch(_commands(), sequence=10, epoch=0)
    compensated = (
        failed_dispatch.faulted
        and len(outputs.calls) == 24
        and all(field == "stop" and value is True for field, _, value, _ in outputs.calls[-4:])
        and {call[3].header.sequence for call in outputs.calls[-4:]} == {11}
    )
    rows.append(_row("cassette_fault_requests_four_axis_software_stop", compensated,
                     failed_dispatch.reason))

    clock = FakeClock()
    sensors = FakeSensorBank(clock)
    nominal_telemetry = _telemetry_collector(clock, sensors).collect()
    telemetry_nominal = (
        nominal_telemetry.healthy
        and nominal_telemetry.feedback is not None
        and nominal_telemetry.channels_checked == 33
    )
    rows.append(_row("telemetry_all_33_channels_fresh", telemetry_nominal,
                     "complete mission feedback assembled" if telemetry_nominal
                     else "; ".join(nominal_telemetry.reasons)))

    clock = FakeClock()
    sensors = FakeSensorBank(clock)
    sensors.stale_height = True
    stale_telemetry = _telemetry_collector(clock, sensors).collect()
    stale_rejected = not stale_telemetry.healthy and stale_telemetry.feedback is None
    rows.append(_row("telemetry_stale_height_blocks_mission_feedback", stale_rejected,
                     "; ".join(stale_telemetry.reasons)))

    clock = FakeClock()
    sensors = FakeSensorBank(clock)
    sensors.estop = True
    estop_telemetry = _telemetry_collector(clock, sensors).collect()
    estop_preserved = (
        estop_telemetry.healthy
        and estop_telemetry.feedback is not None
        and estop_telemetry.feedback.lift_sensors.emergency_stop is True
    )
    rows.append(_row("telemetry_preserves_active_emergency_stop", estop_preserved,
                     "valid active E-stop is carried to MissionFeedback"))

    return {
        "audit": "cassette_telemetry_io_v1",
        "model": "deterministic_fake_hal_only",
        "scenario_count": len(rows),
        "cassette_nominal": cassette_nominal,
        "cassette_failure_requests_all_axis_stops": compensated,
        "telemetry_nominal": telemetry_nominal,
        "stale_sensor_blocks_feedback": stale_rejected,
        "active_estop_preserved": estop_preserved,
        "physical_hardware_validation": False,
        "rows": rows,
    }


def main() -> None:
    result = run_audit()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=list(result["rows"][0].keys()), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["rows"])
    OUTPUT_JSON.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps({key: value for key, value in result.items() if key != "rows"},
                     indent=2, ensure_ascii=False))
    print(f"CSV: {OUTPUT_CSV.relative_to(ROOT)}")
    print(f"JSON: {OUTPUT_JSON.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
