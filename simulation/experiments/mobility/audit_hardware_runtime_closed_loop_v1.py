#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Closed-loop fake-HAL audit of the complete vehicle mission runtime."""
from __future__ import annotations

import csv
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.control import LiftSensors, MissionPhase
from src.control.lift_supervisor import State as LiftState, WHEELS
from src.coordination import PlatformLinkPacket
from src.hardware import (
    ActuatorCommand,
    CassetteId,
    CommandAcknowledgement,
    DualPlatformDriveGateway,
    ExternalPoseSample,
    FourCassetteActuatorGateway,
    ImuSample,
    MissionTelemetryCollector,
    MissionTelemetryPorts,
    PlatformId,
    RuntimeStatus,
    TimedReading,
    VehicleMissionRuntime,
)
from src.mobility import WheelSpeeds

MISSION_AUDIT = runpy.run_path(str(ROOT / "simulation/experiments/mobility/audit_compact_v2_vehicle_mission_v1.py"))
_build_stack = MISSION_AUDIT["_build_stack"]
_new_lift_sensors = MISSION_AUDIT["_new_lift_sensors"]
_update_lift_sensors = MISSION_AUDIT["_update_synthetic_lift_sensors"]
DT_S = MISSION_AUDIT["DT_S"]
MAX_STEPS = MISSION_AUDIT["MAX_STEPS"]
OUTPUT_CSV = ROOT / "simulation/results/hardware_runtime_closed_loop_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/hardware_runtime_closed_loop_v1.json"


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def now_s(self) -> float:
        return self.now

    def advance(self, dt_s: float) -> None:
        self.now += dt_s


class FakeVehicleIO:
    """One fake adapter implementing the sensor and actuator ports."""

    def __init__(self, clock: FakeClock, links, lift_sensors: LiftSensors) -> None:
        self.clock = clock
        self.links = links
        self.lift_sensors = lift_sensors
        self.last_plant = None
        self.link_packets = {PlatformId.FRONT: (), PlatformId.REAR: ()}
        self.estop = False
        self.stale_height_cassette: CassetteId | None = None
        self.reject_rear_motion = False
        self.reject_cassette: tuple[CassetteId, str] | None = None
        self.sequence: dict[str, int] = {}
        self.cassette_calls: list[tuple[str, CassetteId, object, ActuatorCommand]] = []
        self.wheel_calls: list[tuple[PlatformId, WheelSpeeds, ActuatorCommand]] = []

    def _reading(self, channel: str, value: object, *, stale: bool = False):
        sequence = self.sequence.get(channel, 0) + 1
        self.sequence[channel] = sequence
        timestamp = self.clock.now - 0.5 if stale else self.clock.now
        return TimedReading(value, sequence, timestamp)

    def _ack(self, command: ActuatorCommand, accepted: bool = True):
        return CommandAcknowledgement(
            command.header.sequence, command.header.epoch, accepted, self.clock.now
        )

    # Sensor ports
    def read_wheel_speeds(self, platform: PlatformId):
        wheels = WheelSpeeds(0.0, 0.0, 0.0, 0.0)
        if self.last_plant is not None:
            wheels = (self.last_plant.front_encoder_wheels if platform == PlatformId.FRONT
                      else self.last_plant.rear_encoder_wheels)
        return self._reading(f"encoder:{platform.value}", wheels)

    def read_imu(self):
        rate = self.last_plant.imu_yaw_rate_rad_s if self.last_plant is not None else 0.0
        return self._reading("imu", ImuSample(rate, 0.0, 0.0))

    def read_pose(self):
        pose = self.last_plant.external_pose if self.last_plant is not None else None
        if pose is None:
            sample = ExternalPoseSample(0.0, 0.0, 0.0)
        else:
            sample = ExternalPoseSample(pose.x_m, pose.y_m, pose.yaw_rad)
        return self._reading("external_pose", sample)

    def _cassette_map(self, signal: str, values: dict[str, object]):
        return {
            cassette: self._reading(
                f"{signal}:{cassette.value}", values[cassette.value],
                stale=(signal == "height" and cassette == self.stale_height_cassette),
            )
            for cassette in CassetteId
        }

    def read_loads_n(self):
        return self._cassette_map("load", self.lift_sensors.load_n)

    def read_heights_mm(self):
        return self._cassette_map("height", self.lift_sensors.height_mm)

    def read_deployment_states(self):
        return self._cassette_map("deployed", self.lift_sensors.deployed)

    def read_contact_states(self):
        return self._cassette_map("contact", self.lift_sensors.contact)

    def read_lock_states(self):
        return self._cassette_map("lock", self.lift_sensors.lock_engaged)

    def read_brake_states(self):
        values = {wheel: True for wheel in WHEELS}
        return self._cassette_map("brake", values)

    def read_ground_support(self):
        return self._cassette_map("ground_support", self.lift_sensors.ground_support_confirmed)

    def read_emergency_stop(self):
        return self._reading("emergency_stop", self.estop)

    def receive_packets(self, platform: PlatformId):
        return self.link_packets[platform]

    def send_packet(self, packet):
        return None

    # Cassette actuator ports
    def _cassette_write(self, field: str, cassette: CassetteId, command: ActuatorCommand):
        self.cassette_calls.append((field, cassette, command.payload, command))
        accepted = self.reject_cassette != (cassette, field)
        return self._ack(command, accepted)

    def set_deployed(self, cassette, command):
        return self._cassette_write("deploy", cassette, command)

    def set_height_mm(self, cassette, command):
        return self._cassette_write("lift_mm", cassette, command)

    def set_engaged(self, cassette, command):
        return self._cassette_write("lock", cassette, command)

    def set_applied(self, cassette, command):
        return self._cassette_write("hold_brake", cassette, command)

    def set_motion_stop(self, cassette, command):
        return self._cassette_write("stop", cassette, command)

    # Paired wheel actuator port
    def write_wheel_speeds(self, platform: PlatformId, command: ActuatorCommand):
        speeds = command.payload
        self.wheel_calls.append((platform, speeds, command))
        moving = any(abs(value) > 1e-12 for value in speeds.as_dict().values())
        accepted = not (moving and platform == PlatformId.REAR and self.reject_rear_motion)
        return self._ack(command, accepted)

    def publish_links(self, now_s: float, command_sequence: int) -> None:
        front, rear = self.links.step(
            now_s, command_sequence=command_sequence, command_epoch=0
        )
        self.link_packets = {PlatformId.FRONT: front, PlatformId.REAR: rear}


def _build_runtime():
    mission, plant, links = _build_stack()
    clock = FakeClock()
    lift_sensors = _new_lift_sensors()
    io = FakeVehicleIO(clock, links, lift_sensors)
    ports = MissionTelemetryPorts(
        clock=clock, wheel_encoders=io, imu=io, external_pose=io,
        loads=io, heights=io, deployment=io, contacts=io, locks=io,
        brakes=io, emergency_stop=io, ground_support=io, platform_links=io,
    )
    collector = MissionTelemetryCollector(ports, max_sensor_age_s=0.1)
    cassette_gateway = FourCassetteActuatorGateway(
        deployment=io, lift=io, locks=io, brakes=io, motion_stop=io, clock=clock,
    )
    drive_gateway = DualPlatformDriveGateway(io, clock)
    runtime = VehicleMissionRuntime(
        mission, collector, cassette_gateway, drive_gateway, max_cycle_gap_s=0.05,
    )
    return runtime, plant, io, clock, lift_sensors


def run_case(name: str, fault: str | None = None) -> tuple[dict[str, object], list[dict[str, object]]]:
    runtime, plant, io, clock, lift_sensors = _build_runtime()
    transitions: list[dict[str, object]] = []
    rows: list[dict[str, object]] = []
    previous_phase = None
    transport_ticks = 0
    injected = False
    fault_time_s = None
    completed_at_s = None
    last_mission_step = None

    # Warm localization and both simulated communication links through the runtime itself.
    for _ in range(12):
        io.publish_links(clock.now, runtime._cycle_sequence + 1)
        warm = runtime.step(DT_S)
        if warm.faulted:
            raise RuntimeError(f"warm-up runtime fault: {warm.fault_reason}")
        clock.advance(DT_S)
    if not runtime.mission.motion_ready:
        raise RuntimeError("runtime preflight localization/link health did not become healthy")
    runtime.start(preflight_verified=True)

    for _ in range(MAX_STEPS):
        phase = runtime.mission.phase
        if phase == MissionPhase.TRANSPORT:
            transport_ticks += 1
        if phase == MissionPhase.TRANSPORT and not injected:
            if fault == "lift_lock_loss" and transport_ticks >= 8:
                lift_sensors.lock_engaged["RR"] = False
                injected = True
            elif fault == "rear_link_loss" and transport_ticks >= 8:
                io.links.set_availability(rear=False)
                injected = True
            elif fault == "stale_height" and transport_ticks >= 8:
                io.stale_height_cassette = CassetteId.RR
                injected = True
            elif fault == "rear_drive_rejection" and transport_ticks >= 8:
                io.reject_rear_motion = True
                injected = True
            elif fault == "emergency_stop" and transport_ticks >= 8:
                io.estop = True
                injected = True

        io.publish_links(clock.now, runtime._cycle_sequence + 1)
        insertion_clearance = phase == MissionPhase.VERIFY_INSERTION
        parking_surface = phase == MissionPhase.WAIT_FOR_PARKING_SURFACE
        result = runtime.step(
            DT_S,
            insertion_clearance_verified=insertion_clearance,
            parking_surface_verified=parking_surface,
        )
        last_mission_step = result.mission or last_mission_step
        if result.mission is not None:
            if result.mission.phase != previous_phase:
                transitions.append({
                    "time_s": round(clock.now, 3),
                    "phase": result.mission.phase.value,
                    "lift_state": result.mission.lift_state.value,
                    "drive_permit": result.mission.drive_permit,
                })
                previous_phase = result.mission.phase
            if result.mission.phase == MissionPhase.COMPLETE:
                completed_at_s = clock.now
            if result.mission.phase == MissionPhase.FAULT and fault_time_s is None:
                fault_time_s = clock.now
        if result.faulted and fault_time_s is None:
            fault_time_s = clock.now

        if result.mission is not None:
            last_plant = plant.step(result.mission.motion.drive, DT_S)
            io.last_plant = last_plant
        if not runtime.mission.faulted:
            _update_lift_sensors(runtime.mission, lift_sensors)
        rows.append({
            "case": name,
            "time_s": round(clock.now, 3),
            "mission_phase": runtime.mission.phase.value,
            "lift_state": runtime.mission.lift.state.value,
            "runtime_status": runtime.status.value,
            "drive_permit": bool(result.mission.drive_permit) if result.mission else False,
            "telemetry_healthy": bool(result.telemetry and result.telemetry.healthy),
            "cassette_ack_count": (result.cassette_dispatch.acknowledgement_count
                                    if result.cassette_dispatch else 0),
            "drive_acknowledged": bool(result.drive_dispatch and result.drive_dispatch.accepted),
            "position_x_m": (runtime.mission.trajectory.localization_reading.pose.x_m
                             if runtime.mission.trajectory.localization_reading else 0.0),
            "position_y_m": (runtime.mission.trajectory.localization_reading.pose.y_m
                             if runtime.mission.trajectory.localization_reading else 0.0),
            "all_locks_engaged": all(lift_sensors.lock_engaged.values()),
            "all_ground_support_confirmed": all(lift_sensors.ground_support_confirmed.values()),
            "fault_reason": result.fault_reason,
        })
        clock.advance(DT_S)
        if result.faulted or runtime.mission.phase == MissionPhase.COMPLETE:
            break

    expected_fault = fault is not None
    runtime_only_fault = fault in ("stale_height", "rear_drive_rejection")
    expected_phase = "TRANSPORT" if runtime_only_fault else ("FAULT" if expected_fault else "COMPLETE")
    final_step = runtime._last_step
    stop_result = (
        final_step.drive_stop_dispatch if final_step and final_step.drive_stop_dispatch
        else final_step.drive_dispatch if final_step else None
    )
    stop_acknowledged = bool(stop_result and stop_result.accepted)
    passed = (
        runtime.mission.phase.value == expected_phase
        and (runtime.status == RuntimeStatus.FAULT if expected_fault else runtime.status == RuntimeStatus.RUNNING)
        and (stop_acknowledged if expected_fault else completed_at_s is not None)
    )
    summary = {
        "case": name,
        "injected_fault": fault or "none",
        "passed": passed,
        "mission_phase": runtime.mission.phase.value,
        "runtime_status": runtime.status.value,
        "lift_state": runtime.mission.lift.state.value,
        "fault_reason": runtime.fault_reason or runtime.mission.fault_reason,
        "fault_time_s": fault_time_s,
        "completion_time_s": completed_at_s,
        "cycle_count": runtime._cycle_sequence,
        "telemetry_channels": 33,
        "cassette_command_count": len(io.cassette_calls),
        "wheel_command_count": len(io.wheel_calls),
        "drive_stop_acknowledged_on_fault": stop_acknowledged if expected_fault else None,
        "mission_phase_held_when_runtime_rejects_feedback_or_io": runtime_only_fault,
        "lift_lock_commands_preserved": (
            all(runtime.mission.lift.commands[w]["lock"] for w in WHEELS)
            if runtime.mission.faulted and runtime.mission.phase == MissionPhase.FAULT else None
        ),
        "phase_transitions": transitions,
        "physical_hardware_validation": False,
    }
    return summary, rows


def run_audit() -> dict[str, object]:
    scenarios = [
        ("nominal_full_closed_loop_mission", None),
        ("lock_feedback_loss_during_transport", "lift_lock_loss"),
        ("rear_link_loss_during_transport", "rear_link_loss"),
        ("stale_height_during_transport", "stale_height"),
        ("rear_drive_rejection_during_transport", "rear_drive_rejection"),
        ("emergency_stop_during_transport", "emergency_stop"),
    ]
    summaries: list[dict[str, object]] = []
    rows: list[dict[str, object]] = []
    for name, fault in scenarios:
        summary, case_rows = run_case(name, fault)
        summaries.append(summary)
        rows.extend(case_rows)
    return {
        "audit": "hardware_runtime_closed_loop_v1",
        "model": "closed_loop_deterministic_fake_hal_and_planar_mecanum_plant",
        "scenario_count": len(summaries),
        "passed_scenarios": sum(bool(item["passed"]) for item in summaries),
        "all_passed": all(bool(item["passed"]) for item in summaries),
        "summaries": summaries,
        "rows": rows,
        "limitations": [
            "All sensor and actuator ports are deterministic fake-HAL adapters; no physical electronics, motors, sensors, locks, brakes or lift actuators are connected.",
            "The planar Mecanum plant is unloaded and does not model the supported vehicle, structural compliance, traction limits under load or safe stopping distance.",
            "Cassette deployment, height, contact, loads and support are synthetic idealized signals, not a physical lift model or evidence of vehicle support.",
            "Clearance and parking-surface verification remain externally supplied simulated interlock flags.",
            "Software stop requests and acknowledgement checks do not constitute an independent emergency-stop circuit, safety-rated controller or hardware watchdog.",
        ],
    }


def main() -> None:
    result = run_audit()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "case", "time_s", "mission_phase", "lift_state", "runtime_status",
        "drive_permit", "telemetry_healthy", "cassette_ack_count",
        "drive_acknowledged", "position_x_m", "position_y_m", "all_locks_engaged",
        "all_ground_support_confirmed", "fault_reason",
    ]
    with OUTPUT_CSV.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result.pop("rows"))
    OUTPUT_JSON.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if not result["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
