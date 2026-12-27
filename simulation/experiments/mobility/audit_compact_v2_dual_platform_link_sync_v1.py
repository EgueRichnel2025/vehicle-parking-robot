#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit paired-platform command-link timing, outage and explicit re-arm."""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.control import DualPlatformMobilityController, DualPlatformTrajectoryController
from src.control.dual_platform_mobility import DualPlatformDriveCommand, PlatformDriveCommand
from src.coordination import (
    DualPlatformSyncConfig,
    DualPlatformSyncSupervisor,
    SynchronizationHealthLevel,
)
from src.mobility import BodyTwist, MecanumGeometry, Pose2D, TwistAccelerationLimits, WheelSpeeds
from src.navigation import PathState, PoseWaypoint, WaypointPathController
from src.simulation import (
    DualMecanumPlant,
    DualPlatformLinkEmulator,
    MecanumPlantConfig,
    PlatformLinkEmulatorConfig,
)

OUTPUT_CSV = ROOT / "simulation/results/compact_v2_dual_platform_link_sync_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_dual_platform_link_sync_v1.json"
DT_S = 0.02
MAX_STEPS = 900
SEED = 20261227


def _zero_pair_command() -> DualPlatformDriveCommand:
    zero = PlatformDriveCommand(BodyTwist(), BodyTwist(), BodyTwist(),
                                WheelSpeeds(0.0, 0.0, 0.0, 0.0), 1.0)
    return DualPlatformDriveCommand(zero, zero, 0.0, 0.0)


def _pair_command(front: PlatformDriveCommand, rear: PlatformDriveCommand) -> DualPlatformDriveCommand:
    twist_error = math.hypot(
        front.achieved_command_twist.vx_m_s - rear.achieved_command_twist.vx_m_s,
        front.achieved_command_twist.vy_m_s - rear.achieved_command_twist.vy_m_s,
    )
    yaw_error = abs(front.achieved_command_twist.yaw_rate_rad_s
                    - rear.achieved_command_twist.yaw_rate_rad_s)
    return DualPlatformDriveCommand(front, rear, twist_error, yaw_error)

def _build_stack(rear_latency_s: float = 0.02):
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    mobility = DualPlatformMobilityController(
        geometry, geometry, TwistAccelerationLimits(0.45, 0.65), 4.5
    )
    sync_config = DualPlatformSyncConfig(
        heartbeat_degraded_after_s=0.08,
        heartbeat_fault_after_s=0.30,
        maximum_command_sequence_skew_degraded=2,
        maximum_command_sequence_skew_fault=12,
        duplicate_packet_degraded_streak=3,
        duplicate_packet_fault_streak=8,
        position_disagreement_degraded_m=0.06,
        position_disagreement_fault_m=0.15,
        heading_disagreement_degraded_rad=0.08,
        heading_disagreement_fault_rad=0.20,
        twist_disagreement_degraded_m_s=0.10,
        twist_disagreement_fault_m_s=0.25,
        yaw_rate_disagreement_degraded_rad_s=0.12,
        yaw_rate_disagreement_fault_rad_s=0.30,
        degraded_speed_scale=0.50,
        healthy_recovery_samples=5,
    )
    supervisor = DualPlatformSyncSupervisor(config=sync_config)
    trajectory = DualPlatformTrajectoryController(
        mobility,
        maximum_position_disagreement_m=0.15,
        maximum_heading_disagreement_rad=0.20,
        maximum_twist_disagreement_m_s=0.25,
        maximum_yaw_rate_disagreement_rad_s=0.30,
        synchronization_supervisor=supervisor,
    )
    path = WaypointPathController(trajectory, [
        PoseWaypoint("approach", Pose2D(0.24, 0.0, 0.0)),
        PoseWaypoint("lateral", Pose2D(0.24, 0.12, 0.0)),
        PoseWaypoint("final_alignment", Pose2D(0.42, 0.06, 0.20)),
    ])
    plant = DualMecanumPlant(
        geometry, geometry,
        MecanumPlantConfig(0.09, 0.02, 0.001, (0.01, 0.01, 0.01, 0.01)),
        MecanumPlantConfig(0.09, 0.02, 0.001, (0.01, 0.01, 0.01, 0.01)),
        SEED,
    )
    bus = DualPlatformLinkEmulator(
        PlatformLinkEmulatorConfig(latency_s=0.02, jitter_s=0.003),
        PlatformLinkEmulatorConfig(latency_s=rear_latency_s, jitter_s=0.003),
        seed=SEED,
    )
    return path, trajectory, plant, bus


def run_case(name: str, *, rear_latency_s: float = 0.02,
             rear_outage_s: tuple[float, float] | None = None,
             allow_operator_rearm: bool = False) -> tuple[list[dict[str, object]], dict[str, object]]:
    path, trajectory, plant, bus = _build_stack(rear_latency_s)
    rows: list[dict[str, object]] = []
    transitions: list[dict[str, object]] = []
    previous_level: SynchronizationHealthLevel | None = None
    healthy_samples = 0
    degraded_samples = 0
    fault_time_s: float | None = None
    rearm_time_s: float | None = None
    last_front_packet_s: float | None = None
    last_rear_packet_s: float | None = None
    last_front_command_s: float | None = None
    last_rear_command_s: float | None = None
    command_epoch = 0
    previous_feedback_verified = False
    remained_faulted_until_operator_rearm = False
    completed_at_s: float | None = None
    maximum_sequence_skew = 0
    applied_front_sequence = 0
    applied_rear_sequence = 0
    applied_front = _zero_pair_command().front
    applied_rear = _zero_pair_command().rear
    command_history: dict[int, DualPlatformDriveCommand] = {}
    command_watchdog_timeout_s = 0.15
    blocked_waypoint_reach_samples = 0
    final_tracking_reached = False

    for sample in range(MAX_STEPS):
        now_s = sample * DT_S
        rear_available = not (
            rear_outage_s is not None
            and rear_outage_s[0] <= now_s < rear_outage_s[1]
        )
        bus.set_availability(rear=rear_available)

        # Generate one paired command, then route each platform's copy through
        # its own delayed/lossy link. The plant consumes the latest accepted
        # command per platform, not the instantaneous controller output.
        command_step = path.command(DT_S)
        final_tracking_reached = command_step.trajectory.tracking.reached
        if final_tracking_reached and not trajectory.synchronization_healthy:
            blocked_waypoint_reach_samples += 1
        sequence = sample + 1
        command_history[sequence] = command_step.trajectory.drive
        front_packets, rear_packets = bus.step(
            now_s, command_sequence=sequence, command_epoch=command_epoch,
        )

        if front_packets:
            last_front_packet_s = now_s
        if rear_packets:
            last_rear_packet_s = now_s
        for packet in front_packets:
            if packet.command_epoch == command_epoch and packet.command_sequence >= applied_front_sequence:
                command = command_history.get(packet.command_sequence)
                if command is not None:
                    applied_front_sequence = packet.command_sequence
                    applied_front = command.front
                    last_front_command_s = now_s
        for packet in rear_packets:
            if packet.command_epoch == command_epoch and packet.command_sequence >= applied_rear_sequence:
                command = command_history.get(packet.command_sequence)
                if command is not None:
                    applied_rear_sequence = packet.command_sequence
                    applied_rear = command.rear
                    last_rear_command_s = now_s

        sync = trajectory.observe_links(front_packets, rear_packets, DT_S)
        if sync.command_sequence_skew is not None:
            maximum_sequence_skew = max(maximum_sequence_skew, sync.command_sequence_skew)
        if sync.level != previous_level:
            transitions.append({
                "time_s": round(now_s, 3),
                "level": sync.level.value,
                "reasons": list(sync.reasons),
            })
            previous_level = sync.level
        if sync.level == SynchronizationHealthLevel.HEALTHY:
            healthy_samples += 1
        elif sync.level == SynchronizationHealthLevel.DEGRADED:
            degraded_samples += 1
        if sync.faulted and fault_time_s is None:
            fault_time_s = now_s

        if (allow_operator_rearm and path.state == PathState.FAULT
                and rearm_time_s is None and previous_feedback_verified
                and last_front_packet_s is not None and last_rear_packet_s is not None
                and now_s - last_front_packet_s <= 0.10
                and now_s - last_rear_packet_s <= 0.10):
            # Simulated operator action after both links and encoder feedback return.
            remained_faulted_until_operator_rearm = path.state == PathState.FAULT
            command_epoch += 1
            applied_front_sequence = 0
            applied_rear_sequence = 0
            path.reset_fault(feedback_verified=True, new_command_epoch=command_epoch)
            rearm_time_s = now_s

        # Each platform has a local command-age watchdog in this simulation.
        # A disconnected side therefore drops its last nonzero command locally
        # rather than relying on a remote stop packet it cannot receive.
        if (last_front_command_s is None
                or now_s - last_front_command_s >= command_watchdog_timeout_s):
            applied_front = _zero_pair_command().front
        if (last_rear_command_s is None
                or now_s - last_rear_command_s >= command_watchdog_timeout_s):
            applied_rear = _zero_pair_command().rear
        plant_command = _pair_command(applied_front, applied_rear)
        feedback = plant.step(plant_command, DT_S)
        path.observe(
            feedback.front_encoder_wheels,
            feedback.rear_encoder_wheels,
            DT_S,
        )
        previous_feedback_verified = (
            feedback.front_encoder_wheels is not None
            and feedback.rear_encoder_wheels is not None
        )
        rows.append({
            "case": name,
            "time_s": round(now_s, 3),
            "path_state": path.state.value,
            "sync_level": sync.level.value,
            "front_link_packet_count": len(front_packets),
            "rear_link_packet_count": len(rear_packets),
            "rear_link_available": rear_available,
            "front_command_sequence": sync.front_command_sequence,
            "rear_command_sequence": sync.rear_command_sequence,
            "command_sequence_skew": sync.command_sequence_skew,
            "front_applied_command_sequence": applied_front_sequence,
            "rear_applied_command_sequence": applied_rear_sequence,
            "applied_command_sequence_skew": abs(applied_front_sequence - applied_rear_sequence),
            "front_pose_x_m": trajectory.mobility.front.odometry.pose.x_m,
            "front_pose_y_m": trajectory.mobility.front.odometry.pose.y_m,
            "rear_pose_x_m": trajectory.mobility.rear.odometry.pose.x_m,
            "rear_pose_y_m": trajectory.mobility.rear.odometry.pose.y_m,
            "position_disagreement_m": (trajectory.last_odometry.displacement_disagreement_m
                                         if trajectory.last_odometry else ""),
            "front_heartbeat_age_s": sync.front_heartbeat_age_s,
            "rear_heartbeat_age_s": sync.rear_heartbeat_age_s,
            "front_command_age_s": sync.front_command_age_s,
            "rear_command_age_s": sync.rear_command_age_s,
            "speed_scale": sync.speed_scale,
            "faulted": trajectory.faulted,
            "fault_reason": trajectory.fault_reason,
            "command_epoch": command_epoch,
            "operator_rearmed": rearm_time_s is not None,
            "completed_waypoints": "|".join(path.completed),
        })
        if command_step.route_complete and path.state == PathState.COMPLETE:
            completed_at_s = now_s
            break

    status = trajectory.synchronization_status
    summary = {
        "case": name,
        "path_state": path.state.value,
        "completed_waypoints": list(path.completed),
        "faulted": trajectory.faulted,
        "fault_reason": trajectory.fault_reason,
        "fault_time_s": fault_time_s,
        "operator_rearm_time_s": rearm_time_s,
        "remained_faulted_until_operator_rearm": remained_faulted_until_operator_rearm,
        "route_completion_time_s": completed_at_s,
        "healthy_samples": healthy_samples,
        "degraded_samples": degraded_samples,
        "maximum_command_sequence_skew": maximum_sequence_skew,
        "final_applied_command_sequence_skew": abs(applied_front_sequence - applied_rear_sequence),
        "blocked_waypoint_reach_samples": blocked_waypoint_reach_samples,
        "final_tracking_reached": final_tracking_reached,
        "final_position_disagreement_m": (trajectory.last_odometry.displacement_disagreement_m
                                           if trajectory.last_odometry else None),
        "front_final_pose_m": ([trajectory.mobility.front.odometry.pose.x_m,
                                 trajectory.mobility.front.odometry.pose.y_m]
                                if trajectory.last_odometry else None),
        "rear_final_pose_m": ([trajectory.mobility.rear.odometry.pose.x_m,
                                trajectory.mobility.rear.odometry.pose.y_m]
                               if trajectory.last_odometry else None),
        "health_transitions": transitions,
        "final_sync_level": status.level.value if status else None,
        "expected_behavior": {
            "nominal": "both links remain healthy and the route completes",
            "rear_link_delayed": "rear motor commands lag the front; sequence skew degrades the pair and scales both requested commands",
            "rear_link_outage_rearm": "rear outage latches a coordinated stop; a local command watchdog stops the disconnected side; reconnection alone does not resume; a new command epoch is explicitly armed",
        }[name],
    }
    return rows, summary


def build() -> tuple[list[dict[str, object]], dict[str, object]]:
    cases = (
        ("nominal", {"rear_latency_s": 0.02}),
        ("rear_link_delayed", {"rear_latency_s": 0.12}),
        ("rear_link_outage_rearm", {
            "rear_latency_s": 0.02,
            "rear_outage_s": (1.0, 2.2),
            "allow_operator_rearm": True,
        }),
    )
    all_rows: list[dict[str, object]] = []
    results = []
    for name, parameters in cases:
        rows, result = run_case(name, **parameters)
        all_rows.extend(rows)
        results.append(result)
    summary = {
        "scenario": "compact_v2_dual_platform_link_sync_v1",
        "sample_period_s": DT_S,
        "random_seed": SEED,
        "results": results,
        "limitations": [
            "The link emulator injects software-level latency, bounded jitter, packet loss, duplicate delivery and persistent link availability changes; it is not calibrated to a selected radio, CAN bus, Ethernet stack or controller firmware.",
            "Per-platform delayed commands are applied to the simulated wheel plants; the 0.15 s local command watchdog is an assumed software model, not an implemented or verified hardware watchdog.",
            "A heartbeat acknowledges only a monotonically increasing command sequence and epoch; actuator execution is not independently measured by the communication emulator.",
            "The simulated operator re-arm uses available synthetic encoder feedback as its verification precondition. It does not represent a real operator checklist, safety interlock or hardware reset circuit.",
            "All stop requests pass through the software acceleration limiter. They are not certified emergency stops and do not establish a real stopping distance.",
            "The motion plant and odometry remain idealized planar Mecanum models; no physical platform, vehicle load, radio interference or real-time operating system is tested.",
        ],
    }
    return all_rows, summary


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
