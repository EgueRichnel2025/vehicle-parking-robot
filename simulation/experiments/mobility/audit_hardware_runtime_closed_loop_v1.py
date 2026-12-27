#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Closed-loop fake-HAL audit of the complete vehicle mission runtime."""
from __future__ import annotations

import csv
import json
import math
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
from src.mobility import WheelSpeeds, compact_v2_mecanum_contact_geometry_audit
from src.simulation import (
    MecanumDriveConfig,
    MecanumDriveDutyAccumulator,
    MecanumTractionConfig,
    VehicleAcceleration,
    VehicleLoadCase,
    calculate_mecanum_drive_envelope,
    calculate_mecanum_traction,
    calculate_vehicle_support,
    four_corner_supports,
)

MISSION_AUDIT = runpy.run_path(str(ROOT / "simulation/experiments/mobility/audit_compact_v2_vehicle_mission_v1.py"))
_build_stack = MISSION_AUDIT["_build_stack"]
_new_lift_sensors = MISSION_AUDIT["_new_lift_sensors"]
_update_lift_sensors = MISSION_AUDIT["_update_synthetic_lift_sensors"]
DT_S = MISSION_AUDIT["DT_S"]
MAX_STEPS = MISSION_AUDIT["MAX_STEPS"]
OUTPUT_CSV = ROOT / "simulation/results/hardware_runtime_closed_loop_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/hardware_runtime_closed_loop_v1.json"
OUTPUT_DUTY_CSV = ROOT / "simulation/results/mecanum_motor_duty_v1.csv"
SUPPORT_LOAD_CASE_MASS_KG = 1268.5  # midpoint of the provisional candidate curb-mass range
SUPPORT_LOAD_CASE_CG_X_M = (0.60 - 0.5) * 2.720  # historical 60% front-share assumption
SUPPORT_LOAD_CASE_CG_HEIGHT_M = 0.55  # sensitivity-only, not measured
SUPPORT_LOAD_CASE = VehicleLoadCase(
    mass_kg=SUPPORT_LOAD_CASE_MASS_KG,
    cg_x_m=SUPPORT_LOAD_CASE_CG_X_M,
    cg_y_m=0.0,
    cg_height_m=SUPPORT_LOAD_CASE_CG_HEIGHT_M,
    supports=four_corner_supports(
        wheelbase_m=2.720, front_track_m=1.593, rear_track_m=1.603,
        stiffness_n_m=1_000_000.0, capacity_n=9_000.0,
    ),
)
SUPPORT_LOAD_RESULT = calculate_vehicle_support(SUPPORT_LOAD_CASE)
if not SUPPORT_LOAD_RESULT.equilibrium_found:
    raise RuntimeError("closed-loop audit support load case has no compressive equilibrium")
SUPPORT_LOADS_N = {item.name: item.normal_force_n for item in SUPPORT_LOAD_RESULT.reactions}
TRACTION_CONFIG = MecanumTractionConfig(
    effective_mu_longitudinal=0.55,
    effective_mu_lateral=0.35,
)
DRIVE_REDUCTION_RATIOS = (6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0)
DRIVE_GEARBOX_EFFICIENCIES = (0.75, 0.85, 0.92)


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
        self.vehicle_acceleration = VehicleAcceleration()
        self.support_result = None
        self.traction_result = None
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
    max_abs_longitudinal_acceleration = 0.0
    max_abs_lateral_acceleration = 0.0
    max_traction_utilization = 0.0
    min_traction_margin = float("inf")
    traction_screen_violation_count = 0
    support_equilibrium_loss_count = 0
    peak_wheel_utilization = {
        f"{platform}_platform_W{index}": 0.0
        for platform in ("front", "rear") for index in range(1, 5)
    }
    peak_wheel_output_torque_nm = {
        f"{platform}_platform_W{index}": 0.0
        for platform in ("front", "rear") for index in range(1, 5)
    }
    drive_envelope_peaks = {
        f"ratio_{ratio:g}_eff_{efficiency:.2f}": {
            "reduction_ratio": ratio,
            "gearbox_efficiency": efficiency,
            "maximum_required_motor_torque_nm": 0.0,
            "maximum_motor_speed_rpm": 0.0,
            "maximum_required_motor_mechanical_power_w": 0.0,
            "torque_limiting_wheel": "",
            "speed_limiting_wheel": "",
            "power_limiting_wheel": "",
        }
        for ratio in DRIVE_REDUCTION_RATIOS
        for efficiency in DRIVE_GEARBOX_EFFICIENCIES
    }
    drive_duty_accumulators = {
        f"ratio_{ratio:g}_eff_{efficiency:.2f}": MecanumDriveDutyAccumulator()
        for ratio in DRIVE_REDUCTION_RATIOS
        for efficiency in DRIVE_GEARBOX_EFFICIENCIES
    }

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
        if result.mission is not None and not runtime.mission.faulted:
            _update_lift_sensors(runtime.mission, lift_sensors)
        if result.mission is not None:
            vehicle_acceleration = VehicleAcceleration(
                longitudinal_m_s2=0.5 * (
                    last_plant.front_acceleration.longitudinal_m_s2
                    + last_plant.rear_acceleration.longitudinal_m_s2
                ),
                lateral_m_s2=0.5 * (
                    last_plant.front_acceleration.lateral_m_s2
                    + last_plant.rear_acceleration.lateral_m_s2
                ),
            )
            support_result = calculate_vehicle_support(
                SUPPORT_LOAD_CASE, vehicle_acceleration,
            )
            # The vehicle is only carried by the robot during transport and
            # the parking-surface wait. Do not count approach/egress motion as
            # wheel traction demand for a load that is not on the platforms.
            traction_phase_active = runtime.mission.phase in (
                MissionPhase.TRANSPORT,
                MissionPhase.WAIT_FOR_PARKING_SURFACE,
            )
            traction_result = (
                calculate_mecanum_traction(
                    SUPPORT_LOAD_CASE, support_result, vehicle_acceleration,
                    TRACTION_CONFIG, yaw_moment_nm=0.0,
                )
                if traction_phase_active else None
            )
            io.vehicle_acceleration = vehicle_acceleration
            io.support_result = support_result
            io.traction_result = traction_result
            max_abs_longitudinal_acceleration = max(
                max_abs_longitudinal_acceleration,
                abs(vehicle_acceleration.longitudinal_m_s2),
            )
            max_abs_lateral_acceleration = max(
                max_abs_lateral_acceleration,
                abs(vehicle_acceleration.lateral_m_s2),
            )
            support_load_phase_active = runtime.mission.phase in (
                MissionPhase.LIFTING, MissionPhase.TRANSPORT,
                MissionPhase.WAIT_FOR_PARKING_SURFACE,
            )
            if support_load_phase_active:
                if not support_result.equilibrium_found:
                    support_equilibrium_loss_count += 1
                if support_result.equilibrium_found:
                    lift_sensors.load_n = {
                        item.name: item.normal_force_n for item in support_result.reactions
                    }
                else:
                    lift_sensors.load_n = {wheel: 0.0 for wheel in WHEELS}
            if traction_result is not None:
                max_traction_utilization = max(
                    max_traction_utilization, traction_result.maximum_utilization,
                )
                min_traction_margin = min(
                    min_traction_margin, traction_result.minimum_traction_margin,
                )
                if not traction_result.feasible:
                    traction_screen_violation_count += 1
                for wheel in traction_result.wheels:
                    peak_wheel_utilization[wheel.wheel_name] = max(
                        peak_wheel_utilization[wheel.wheel_name],
                        wheel.friction_ellipse_utilization,
                    )
                    peak_wheel_output_torque_nm[wheel.wheel_name] = max(
                        peak_wheel_output_torque_nm[wheel.wheel_name],
                        wheel.wheel_output_torque_nm,
                    )
                for ratio in DRIVE_REDUCTION_RATIOS:
                    for efficiency in DRIVE_GEARBOX_EFFICIENCIES:
                        envelope = calculate_mecanum_drive_envelope(
                            traction_result,
                            last_plant.front_body_twist,
                            last_plant.rear_body_twist,
                            TRACTION_CONFIG.platform_geometry,
                            MecanumDriveConfig(ratio, efficiency),
                        )
                        key = f"ratio_{ratio:g}_eff_{efficiency:.2f}"
                        drive_duty_accumulators[key].add(envelope, DT_S)
                        peak = drive_envelope_peaks[key]
                        if (
                            envelope.maximum_required_motor_torque_nm
                            > peak["maximum_required_motor_torque_nm"]
                        ):
                            peak["maximum_required_motor_torque_nm"] = (
                                envelope.maximum_required_motor_torque_nm
                            )
                            peak["torque_limiting_wheel"] = envelope.torque_limiting_wheel
                        if envelope.maximum_motor_speed_rpm > peak["maximum_motor_speed_rpm"]:
                            peak["maximum_motor_speed_rpm"] = envelope.maximum_motor_speed_rpm
                            peak["speed_limiting_wheel"] = envelope.speed_limiting_wheel
                        if (
                            envelope.maximum_required_motor_mechanical_power_w
                            > peak["maximum_required_motor_mechanical_power_w"]
                        ):
                            peak["maximum_required_motor_mechanical_power_w"] = (
                                envelope.maximum_required_motor_mechanical_power_w
                            )
                            peak["power_limiting_wheel"] = envelope.power_limiting_wheel
        row = {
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
            "FL_load_n": lift_sensors.load_n["FL"],
            "FR_load_n": lift_sensors.load_n["FR"],
            "RL_load_n": lift_sensors.load_n["RL"],
            "RR_load_n": lift_sensors.load_n["RR"],
            "total_cassette_load_n": sum(lift_sensors.load_n.values()),
            "vehicle_ax_m_s2": io.vehicle_acceleration.longitudinal_m_s2,
            "vehicle_ay_m_s2": io.vehicle_acceleration.lateral_m_s2,
            "support_equilibrium": bool(io.support_result and io.support_result.equilibrium_found),
            "support_margin_m": io.support_result.support_margin_m if io.support_result else 0.0,
            "traction_feasible": (
                io.traction_result.feasible if io.traction_result is not None else None
            ),
            "traction_max_utilization": (
                io.traction_result.maximum_utilization if io.traction_result is not None else None
            ),
            "traction_min_margin": (
                io.traction_result.minimum_traction_margin if io.traction_result is not None else None
            ),
            "traction_limiting_wheel": (
                io.traction_result.limiting_wheel if io.traction_result is not None else ""
            ),
            "traction_yaw_moment_demand_nm": (
                io.traction_result.total_yaw_moment_demand_nm
                if io.traction_result is not None else None
            ),
            "traction_allocated_yaw_moment_nm": (
                io.traction_result.allocated_yaw_moment_nm
                if io.traction_result is not None else None
            ),
            "traction_allocation_residual_fx_n": (
                io.traction_result.allocation_residual_longitudinal_n
                if io.traction_result is not None else None
            ),
            "traction_allocation_residual_fy_n": (
                io.traction_result.allocation_residual_lateral_n
                if io.traction_result is not None else None
            ),
            "traction_allocation_residual_mz_nm": (
                io.traction_result.allocation_residual_yaw_moment_nm
                if io.traction_result is not None else None
            ),
            "traction_max_wheel_output_torque_nm": (
                io.traction_result.maximum_wheel_output_torque_nm
                if io.traction_result is not None else None
            ),
            "wheel_torque_limit_configured": (
                io.traction_result.torque_limit_configured
                if io.traction_result is not None else None
            ),
            "wheel_torque_feasible": (
                io.traction_result.torque_feasible
                if io.traction_result is not None else None
            ),
            "fault_reason": result.fault_reason,
        }
        if io.traction_result is not None:
            for wheel in io.traction_result.wheels:
                row[f"{wheel.wheel_name}_position"] = wheel.wheel_position
                row[f"{wheel.wheel_name}_normal_n"] = wheel.normal_force_n
                row[f"{wheel.wheel_name}_drive_effort_n"] = wheel.generalized_drive_effort_n
                row[f"{wheel.wheel_name}_utilization"] = wheel.friction_ellipse_utilization
                row[f"{wheel.wheel_name}_traction_margin"] = wheel.traction_margin
                row[f"{wheel.wheel_name}_output_torque_nm"] = wheel.wheel_output_torque_nm
        rows.append(row)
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
        and traction_screen_violation_count == 0
        and support_equilibrium_loss_count == 0
    )
    drive_envelope_sensitivity = []
    for key, peak in drive_envelope_peaks.items():
        duty = drive_duty_accumulators[key].summary()
        drive_envelope_sensitivity.append({
            **peak,
            "duty_sample_count": duty.sample_count,
            "duty_duration_s": duty.duration_s,
            "wheel_duty": [
                {
                    "wheel_name": wheel.wheel_name,
                    "peak_motor_torque_nm": wheel.peak_motor_torque_nm,
                    "rms_motor_torque_nm": wheel.rms_motor_torque_nm,
                    "mean_absolute_motor_torque_nm": wheel.mean_absolute_motor_torque_nm,
                    "peak_motor_speed_rpm": wheel.peak_motor_speed_rpm,
                    "mean_absolute_motor_speed_rpm": wheel.mean_absolute_motor_speed_rpm,
                    "peak_motor_mechanical_power_w": wheel.peak_motor_mechanical_power_w,
                    "mechanical_energy_j": wheel.mechanical_energy_j,
                }
                for wheel in duty.wheels
            ],
        })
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
        "load_case_mass_kg": SUPPORT_LOAD_CASE_MASS_KG,
        "load_case_front_share_assumption": 0.60,
        "load_case_cg_height_m_assumption": SUPPORT_LOAD_CASE_CG_HEIGHT_M,
        "static_corner_loads_n": dict(SUPPORT_LOADS_N),
        "static_total_load_n": sum(SUPPORT_LOADS_N.values()),
        "max_abs_longitudinal_acceleration_m_s2": max_abs_longitudinal_acceleration,
        "max_abs_lateral_acceleration_m_s2": max_abs_lateral_acceleration,
        "max_traction_utilization": max_traction_utilization,
        "minimum_traction_margin": min_traction_margin if math.isfinite(min_traction_margin) else None,
        "traction_screen_violation_count": traction_screen_violation_count,
        "support_equilibrium_loss_count": support_equilibrium_loss_count,
        "peak_wheel_utilization": peak_wheel_utilization,
        "peak_wheel_output_torque_nm": peak_wheel_output_torque_nm,
        "max_wheel_output_torque_nm": max(peak_wheel_output_torque_nm.values()),
        "wheel_output_torque_limit_configured": TRACTION_CONFIG.max_wheel_output_torque_nm is not None,
        "drive_envelope_sensitivity": drive_envelope_sensitivity,
        "drive_motor_limits_configured": False,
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
        "load_and_traction_model": {
            "mass_kg": SUPPORT_LOAD_CASE_MASS_KG,
            "mass_status": "midpoint of the 1,236-1,301 kg provisional candidate range; not a confirmed curb mass",
            "front_static_share_assumption": 0.60,
            "cg_height_m_assumption": SUPPORT_LOAD_CASE_CG_HEIGHT_M,
            "static_corner_reactions_n": dict(SUPPORT_LOADS_N),
            "dynamic_acceleration_source": "average body-frame acceleration estimated from front and rear ground-effective Mecanum wheel speeds after modeled actuator lag and fixed slip",
            "wheel_force_allocation": "minimum-norm solution dual to the 45-degree Mecanum kinematic matrix over all eight wheel rows; front/rear platform origins use the candidate support axle coordinates",
            "yaw_moment_demand_nm": 0.0,
            "yaw_moment_status": "set to zero because a confirmed vehicle yaw inertia and angular-acceleration load case are not available",
            "wheel_output_torque": "equivalent wheel output torque uses the conditional 44.2 mm roller-tread scenario radius; the 47 mm annular side-plate rim currently protrudes 2.8 mm, so effective rolling contact is not established and no motor-shaft torque limit is configured",
            "wheel_radius_m_assumption": TRACTION_CONFIG.platform_geometry.wheel_radius_m,
            "mecanum_contact_geometry_audit": compact_v2_mecanum_contact_geometry_audit(),
            "platform_half_length_m_assumption": TRACTION_CONFIG.platform_geometry.half_length_m,
            "platform_half_width_m_assumption": TRACTION_CONFIG.platform_geometry.half_width_m,
            "max_wheel_output_torque_nm": TRACTION_CONFIG.max_wheel_output_torque_nm,
            "effective_mu_longitudinal": TRACTION_CONFIG.effective_mu_longitudinal,
            "effective_mu_lateral": TRACTION_CONFIG.effective_mu_lateral,
            "friction_coefficients_status": "illustrative screening assumptions; not measured floor/roller/tire data",
            "screening_status": "quasi-static vertical reactions are recalculated each plant cycle; eight-wheel friction-ellipse screening is recorded only while the vehicle is carried in TRANSPORT or WAIT_FOR_PARKING_SURFACE; no motor torque limiter or mission interlock is connected",
            "traction_screen_phases": ["TRANSPORT", "WAIT_FOR_PARKING_SURFACE"],
            "drive_envelope_sensitivity": {
                "reduction_ratios": list(DRIVE_REDUCTION_RATIOS),
                "gearbox_efficiencies": list(DRIVE_GEARBOX_EFFICIENCIES),
                "motor_limits_configured": False,
                "status": "parametric sensitivity only; not a selected gearbox, motor rating or duty-cycle qualification",
                "calculation": "motor speed = wheel speed × ratio; motor torque = wheel output torque / (ratio × efficiency); motor mechanical power = wheel mechanical power / efficiency",
            },
        },
        "limitations": [
            "All sensor and actuator ports are deterministic fake-HAL adapters; no physical electronics, motors, sensors, locks, brakes or lift actuators are connected.",
            "The planar Mecanum plant still applies a fixed configured slip ratio; it does not solve wheel-floor contact forces from the friction-ellipse results or model motor torque limits.",
            "The eight-wheel allocation is the minimum-norm solution dual to an ideal 45-degree Mecanum kinematic matrix; generalized force projections are not a resolved roller-contact force solution.",
            "Vehicle yaw moment is set to zero in this audit because candidate vehicle yaw inertia and a validated yaw-acceleration load case are unavailable.",
            "Robot self-mass, resolved roller contact geometry, measured drivetrain torque-speed curves and transient normal-load dynamics remain unmodeled.",
            "The current Mecanum CAD side-plate rims protrude 2.8 mm beyond the roller tread envelope; the 44.2 mm rolling-radius input is conditional and effective floor contact is not geometrically established.",
            "The motor-side envelope is an ideal ratio/efficiency conversion only; motor current, voltage, thermal duty, acceleration torque, regenerative behavior and gearbox ratings are not modeled.",
            "Cassette deployment, height, contact and ground support remain synthetic idealized signals; load channels are updated from quasi-static support reactions during LIFTING, TRANSPORT and WAIT_FOR_PARKING_SURFACE.",
            "The four-point support model applies its full vehicle load during the LIFTING phase; it does not model progressive contact, lift height or transient load transfer through the lifting stroke.",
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
        "all_ground_support_confirmed", "FL_load_n", "FR_load_n", "RL_load_n",
        "RR_load_n", "total_cassette_load_n", "vehicle_ax_m_s2", "vehicle_ay_m_s2",
        "support_equilibrium", "support_margin_m", "traction_feasible",
        "traction_max_utilization", "traction_min_margin", "traction_limiting_wheel",
        "traction_yaw_moment_demand_nm", "traction_allocated_yaw_moment_nm",
        "traction_allocation_residual_fx_n", "traction_allocation_residual_fy_n",
        "traction_allocation_residual_mz_nm", "traction_max_wheel_output_torque_nm",
        "wheel_torque_limit_configured", "wheel_torque_feasible",
    ]
    for platform in ("front", "rear"):
        for index in range(1, 5):
            wheel = f"{platform}_platform_W{index}"
            fields.extend((
                f"{wheel}_position", f"{wheel}_normal_n", f"{wheel}_drive_effort_n",
                f"{wheel}_utilization", f"{wheel}_traction_margin",
                f"{wheel}_output_torque_nm",
            ))
    fields.append("fault_reason")
    # One row preserves all eight individual floor-wheel assessments.
    with OUTPUT_CSV.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result.pop("rows"))
    OUTPUT_JSON.write_text(json.dumps(result, indent=2) + "\n")
    duty_fields = [
        "case", "reduction_ratio", "gearbox_efficiency", "sample_count", "duration_s",
        "wheel_name", "peak_motor_torque_nm", "rms_motor_torque_nm",
        "mean_absolute_motor_torque_nm", "peak_motor_speed_rpm",
        "mean_absolute_motor_speed_rpm", "peak_motor_mechanical_power_w",
        "mechanical_energy_j",
    ]
    with OUTPUT_DUTY_CSV.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=duty_fields, lineterminator="\n")
        writer.writeheader()
        for case_summary in result["summaries"]:
            for sensitivity in case_summary["drive_envelope_sensitivity"]:
                for wheel in sensitivity["wheel_duty"]:
                    writer.writerow({
                        "case": case_summary["case"],
                        "reduction_ratio": sensitivity["reduction_ratio"],
                        "gearbox_efficiency": sensitivity["gearbox_efficiency"],
                        "sample_count": sensitivity["duty_sample_count"],
                        "duration_s": sensitivity["duty_duration_s"],
                        **wheel,
                    })
    print(json.dumps(result, indent=2))
    if not result["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
