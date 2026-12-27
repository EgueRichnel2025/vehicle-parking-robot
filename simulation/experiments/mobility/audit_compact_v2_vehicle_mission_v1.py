#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise the integrated paired-platform, localization and lift mission."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.control import (
    DualPlatformMobilityController,
    DualPlatformTrajectoryController,
    LiftSensors,
    LiftSupervisor,
    MissionFeedback,
    MissionPaths,
    MissionPhase,
    VehicleMissionSupervisor,
)
from src.control.lift_supervisor import State as LiftState, WHEELS
from src.coordination import DualPlatformSyncConfig, DualPlatformSyncSupervisor
from src.mobility import (
    BodyTwist,
    MecanumGeometry,
    Pose2D,
    TwistAccelerationLimits,
    WheelSpeeds,
)
from src.navigation import (
    LocalizationHealthMonitor,
    MecanumPoseController,
    PathState,
    PlanarLocalizationFilter,
    PoseTrackingLimits,
    PoseWaypoint,
    WaypointPathController,
)
from src.simulation import (
    DualMecanumPlant,
    DualPlatformLinkEmulator,
    ExternalPoseSensorConfig,
    ImuSensorConfig,
    MecanumPlantConfig,
    PlatformLinkEmulatorConfig,
)

OUTPUT_CSV = ROOT / "simulation/results/compact_v2_vehicle_mission_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_vehicle_mission_v1.json"
DT_S = 0.02
MAX_STEPS = 2400
SEED = 20261227


def _new_lift_sensors() -> LiftSensors:
    return LiftSensors(
        deployed={wheel: False for wheel in WHEELS},
        contact={wheel: False for wheel in WHEELS},
        height_mm={wheel: 0.0 for wheel in WHEELS},
        load_n={wheel: 0.0 for wheel in WHEELS},
        lock_engaged={wheel: False for wheel in WHEELS},
        ground_support_confirmed={wheel: False for wheel in WHEELS},
        height_valid={wheel: True for wheel in WHEELS},
        load_valid={wheel: True for wheel in WHEELS},
    )


def _build_stack():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(
        geometry, geometry, TwistAccelerationLimits(0.55, 0.75), 4.5
    )
    localization = PlanarLocalizationFilter()
    sync = DualPlatformSyncSupervisor(config=DualPlatformSyncConfig(
        heartbeat_degraded_after_s=0.12,
        heartbeat_fault_after_s=0.40,
        command_progress_degraded_after_s=0.12,
        command_progress_fault_after_s=0.40,
        maximum_command_sequence_skew_degraded=3,
        maximum_command_sequence_skew_fault=10,
        position_disagreement_degraded_m=0.035,
        position_disagreement_fault_m=0.10,
        heading_disagreement_degraded_rad=0.06,
        heading_disagreement_fault_rad=0.16,
        twist_disagreement_degraded_m_s=0.07,
        twist_disagreement_fault_m_s=0.20,
        yaw_rate_disagreement_degraded_rad_s=0.08,
        yaw_rate_disagreement_fault_rad_s=0.22,
        degraded_speed_scale=0.5,
        healthy_recovery_samples=5,
    ))
    trajectory = DualPlatformTrajectoryController(
        mobility,
        MecanumPoseController(
            PoseTrackingLimits(0.16, 0.22, 0.018, 0.025, 0.012, 0.018),
            position_gain_s=1.2,
            heading_gain_s=1.5,
        ),
        maximum_position_disagreement_m=0.12,
        maximum_heading_disagreement_rad=0.18,
        maximum_twist_disagreement_m_s=0.15,
        maximum_yaw_rate_disagreement_rad_s=0.20,
        localization_filter=localization,
        localization_health_monitor=LocalizationHealthMonitor(),
        synchronization_supervisor=sync,
    )
    paths = MissionPaths(
        approach=WaypointPathController(trajectory, [
            PoseWaypoint("approach_vehicle", Pose2D(0.18, 0.0, 0.0)),
        ]),
        insertion=WaypointPathController(trajectory, [
            PoseWaypoint("insert_underbody", Pose2D(0.18, 0.12, 0.0)),
        ]),
        transport=WaypointPathController(trajectory, [
            PoseWaypoint("parking_target", Pose2D(0.42, 0.12, 0.08)),
        ]),
        egress=WaypointPathController(trajectory, [
            PoseWaypoint("clear_vehicle", Pose2D(0.42, 0.28, 0.08)),
        ]),
    )
    mission = VehicleMissionSupervisor(trajectory, LiftSupervisor(), paths)
    plant = DualMecanumPlant(
        geometry,
        geometry,
        MecanumPlantConfig(0.09, 0.02, 0.001, (0.01, 0.01, 0.01, 0.01)),
        MecanumPlantConfig(0.09, 0.02, 0.001, (0.01, 0.01, 0.01, 0.01)),
        SEED,
        imu_config=ImuSensorConfig(0.002, 0.001, 0.0),
        external_pose_config=ExternalPoseSensorConfig(0.002, 0.001, 0.0),
    )
    links = DualPlatformLinkEmulator(
        PlatformLinkEmulatorConfig(0.02, 0.002),
        PlatformLinkEmulatorConfig(0.02, 0.002),
        seed=SEED,
    )
    return mission, plant, links


def _update_synthetic_lift_sensors(mission: VehicleMissionSupervisor,
                                  sensors: LiftSensors) -> None:
    """Advance a deliberately idealized lift sensor fixture from issued states."""
    phase = mission.phase
    state = mission.lift.state
    if phase == MissionPhase.LIFTING:
        if state in (LiftState.IDLE, LiftState.DEPLOY, LiftState.CONTACT):
            sensors.deployed = {wheel: True for wheel in WHEELS}
            sensors.contact = {wheel: True for wheel in WHEELS}
            sensors.load_n = {wheel: 1200.0 for wheel in WHEELS}
        elif state == LiftState.LIFT:
            current = min(sensors.height_mm.values())
            new_height = min(mission.lift.target_mm, current + 0.16)
            sensors.height_mm = {wheel: new_height for wheel in WHEELS}
            sensors.load_n = {wheel: 1200.0 for wheel in WHEELS}
        elif state in (LiftState.VERIFY, LiftState.LOCK, LiftState.READY):
            sensors.height_mm = {wheel: mission.lift.target_mm for wheel in WHEELS}
            sensors.load_n = {wheel: 1200.0 for wheel in WHEELS}
            if state in (LiftState.LOCK, LiftState.READY):
                sensors.lock_engaged = {wheel: True for wheel in WHEELS}
    elif phase in (MissionPhase.TRANSPORT, MissionPhase.WAIT_FOR_PARKING_SURFACE):
        sensors.height_mm = {wheel: mission.lift.target_mm for wheel in WHEELS}
        sensors.load_n = {wheel: 1200.0 for wheel in WHEELS}
        sensors.lock_engaged = {wheel: True for wheel in WHEELS}
    elif phase == MissionPhase.LOWERING:
        if state == LiftState.LOWER:
            sensors.lock_engaged = {wheel: False for wheel in WHEELS}
            current = min(sensors.height_mm.values())
            new_height = max(0.0, current - 0.16)
            sensors.height_mm = {wheel: new_height for wheel in WHEELS}
            supported = new_height <= mission.lift.height_tolerance_mm
            sensors.ground_support_confirmed = {wheel: supported for wheel in WHEELS}
            sensors.load_n = {wheel: 100.0 if supported else 1200.0 for wheel in WHEELS}
        elif state == LiftState.RETRACT:
            sensors.deployed = {wheel: False for wheel in WHEELS}
            sensors.contact = {wheel: False for wheel in WHEELS}
            # Keep the last measured near-zero height; do not synthesize a
            # discontinuous 0.96 mm sensor jump during cassette retraction.
            sensors.load_n = {wheel: 100.0 for wheel in WHEELS}
            sensors.ground_support_confirmed = {wheel: True for wheel in WHEELS}


def run_case(name: str, fault_injection: str | None = None):
    mission, plant, links = _build_stack()
    sensors = _new_lift_sensors()
    feedback = None
    rows: list[dict[str, object]] = []
    transitions: list[dict[str, object]] = []
    previous_phase: MissionPhase | None = None
    fault_time_s: float | None = None
    completed_at_s: float | None = None
    lock_loss_injected = False
    rear_link_cut_injected = False
    transport_ticks = 0
    coordinated_stop_requested = False

    # Establish fresh fused-localization and dual-link health before start.
    last_plant = None
    for sample in range(12):
        now = sample * DT_S
        front_packets, rear_packets = links.step(now, command_sequence=sample + 1)
        feedback = MissionFeedback(
            front_encoder_wheels=WheelSpeeds(0.0, 0.0, 0.0, 0.0),
            rear_encoder_wheels=WheelSpeeds(0.0, 0.0, 0.0, 0.0),
            lift_sensors=sensors,
            imu_yaw_rate_rad_s=0.0,
            external_pose=Pose2D(),
            front_link_packets=front_packets,
            rear_link_packets=rear_packets,
        )
        mission.step(DT_S, feedback)
    if not mission.motion_ready:
        raise RuntimeError("preflight health did not become healthy in the startup window")
    mission.start(preflight_verified=True)

    for sample in range(MAX_STEPS):
        now_s = (sample + 12) * DT_S
        if mission.phase == MissionPhase.TRANSPORT:
            transport_ticks += 1
        if fault_injection == "lift_lock_loss" and mission.phase == MissionPhase.TRANSPORT \
                and transport_ticks >= 8 and not lock_loss_injected:
            sensors.lock_engaged["RR"] = False
            lock_loss_injected = True
        if fault_injection == "rear_link_loss" and mission.phase == MissionPhase.TRANSPORT \
                and transport_ticks >= 8 and not rear_link_cut_injected:
            links.set_availability(rear=False)
            rear_link_cut_injected = True
        if fault_injection == "rear_link_loss" and rear_link_cut_injected and transport_ticks >= 24:
            links.set_availability(rear=True)

        front_packets, rear_packets = links.step(
            now_s, command_sequence=sample + 13, command_epoch=0,
        )
        insertion_clearance = (
            mission.phase == MissionPhase.VERIFY_INSERTION
            and mission._started
        )
        parking_surface = mission.phase == MissionPhase.WAIT_FOR_PARKING_SURFACE
        feedback = MissionFeedback(
            front_encoder_wheels=(last_plant.front_encoder_wheels if last_plant else WheelSpeeds(0, 0, 0, 0)),
            rear_encoder_wheels=(last_plant.rear_encoder_wheels if last_plant else WheelSpeeds(0, 0, 0, 0)),
            lift_sensors=sensors,
            imu_yaw_rate_rad_s=(last_plant.imu_yaw_rate_rad_s if last_plant else 0.0),
            external_pose=(last_plant.external_pose if last_plant else Pose2D()),
            front_link_packets=front_packets,
            rear_link_packets=rear_packets,
            insertion_clearance_verified=insertion_clearance,
            parking_surface_verified=parking_surface,
        )
        step = mission.step(DT_S, feedback)
        if mission.faulted:
            coordinated_stop_requested = (
                step.motion.drive.front.requested_twist == BodyTwist()
                and step.motion.drive.rear.requested_twist == BodyTwist()
            )
        last_plant = plant.step(step.motion.drive, DT_S)
        _update_synthetic_lift_sensors(mission, sensors)

        if step.phase != previous_phase:
            transitions.append({"time_s": round(now_s, 3), "phase": step.phase.value,
                                "lift_state": step.lift_state.value,
                                "drive_permit": step.drive_permit})
            previous_phase = step.phase
        if mission.faulted and fault_time_s is None:
            fault_time_s = now_s
        rows.append({
            "case": name,
            "time_s": round(now_s, 3),
            "mission_phase": step.phase.value,
            "lift_state": step.lift_state.value,
            "drive_permit": step.drive_permit,
            "sync_level": (mission.trajectory.synchronization_status.level.value
                           if mission.trajectory.synchronization_status else ""),
            "localization_level": (mission.trajectory.localization_health.level.value
                                   if mission.trajectory.localization_health else ""),
            "front_link_packets": len(front_packets),
            "rear_link_packets": len(rear_packets),
            "lift_height_min_mm": min(sensors.height_mm.values()),
            "lift_height_max_mm": max(sensors.height_mm.values()),
            "all_locks_engaged": all(sensors.lock_engaged.values()),
            "all_ground_support_confirmed": all(sensors.ground_support_confirmed.values()),
            "position_x_m": (mission.trajectory.localization_reading.pose.x_m
                             if mission.trajectory.localization_reading else 0.0),
            "position_y_m": (mission.trajectory.localization_reading.pose.y_m
                             if mission.trajectory.localization_reading else 0.0),
            "faulted": mission.faulted,
            "fault_reason": mission.fault_reason,
        })
        if mission.phase == MissionPhase.COMPLETE:
            completed_at_s = now_s
            break
        if mission.faulted:
            break

    summary = {
        "case": name,
        "mission_phase": mission.phase.value,
        "lift_state": mission.lift.state.value,
        "faulted": mission.faulted,
        "fault_reason": mission.fault_reason,
        "fault_time_s": fault_time_s,
        "route_completion_time_s": completed_at_s,
        "lift_drive_permit": mission.lift.drive_permit,
        "lock_loss_injected": lock_loss_injected,
        "rear_link_cut_injected": rear_link_cut_injected,
        "coordinated_stop_requested": coordinated_stop_requested,
        "lift_lock_hold_commands_preserved_on_fault": (
            all(mission.lift.commands[wheel]["lock"] for wheel in WHEELS)
            if mission.faulted else False
        ),
        "lift_deployment_commands_preserved_on_fault": (
            all(mission.lift.commands[wheel]["deploy"] for wheel in WHEELS)
            if mission.faulted else False
        ),
        "lift_target_commands_preserved_on_fault": (
            all(mission.lift.commands[wheel]["lift_mm"] == mission.lift.target_mm
                for wheel in WHEELS)
            if mission.faulted else False
        ),
        "phase_transitions": transitions,
        "completed_routes": {
            "approach": list(mission.paths.approach.completed),
            "insertion": list(mission.paths.insertion.completed),
            "transport": list(mission.paths.transport.completed),
            "egress": list(mission.paths.egress.completed),
        },
        "limitations": [
            "The four-cassette lift sensors are a deterministic synthetic fixture; the existing lift supervisor is not validated against physical actuators, force sensors, mechanical locks or a vehicle.",
            "Insertion clearance and parking-surface verification are supplied as explicit simulated interlock flags, not computed from a production camera, lidar or underbody model.",
            "Communication acknowledgements are simulated and the plant does not model a real motor controller, independent platform watchdog, radio or field bus.",
            "The planar Mecanum plant, IMU and external pose reference are idealized software models; no vehicle load, structural deflection, real stopping distance or lifting safety is established.",
            "The mission's preflight_verified input is an external authorization flag; it is not a substitute for a reviewed physical safety checklist or independent emergency-stop circuit.",
        ],
    }
    return rows, summary


def build():
    scenarios = (
        ("nominal_full_mission", None),
        ("lift_lock_loss_during_transport", "lift_lock_loss"),
        ("rear_link_loss_during_transport", "rear_link_loss"),
    )
    all_rows: list[dict[str, object]] = []
    results = []
    for name, injection in scenarios:
        rows, result = run_case(name, injection)
        all_rows.extend(rows)
        results.append(result)
    return all_rows, {
        "scenario": "compact_v2_vehicle_mission_v1",
        "sample_period_s": DT_S,
        "random_seed": SEED,
        "results": results,
    }


def main() -> None:
    rows, summary = build()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    OUTPUT_JSON.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
