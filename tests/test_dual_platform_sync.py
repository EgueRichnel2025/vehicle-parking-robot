# SPDX-License-Identifier: Apache-2.0
import pytest

from src.coordination import (
    DualPlatformSyncConfig,
    DualPlatformSyncSupervisor,
    PlatformLinkPacket,
    SynchronizationHealthLevel,
)
from src.control.dual_platform_mobility import DualPlatformOdometry
from src.mobility import BodyTwist, MecanumGeometry, MecanumKinematics, MecanumOdometry


def packet(side: str, heartbeat: int, command: int, epoch: int = 0, sent: float = 0.0):
    return PlatformLinkPacket(side, heartbeat, command, epoch, sent)


def test_fresh_matched_links_recover_to_healthy_after_stability_window():
    supervisor = DualPlatformSyncSupervisor(config=DualPlatformSyncConfig(healthy_recovery_samples=3))
    for sequence in range(1, 5):
        status = supervisor.update(
            0.02,
            front_packets=[packet("front", sequence, sequence, sent=sequence * 0.02)],
            rear_packets=[packet("rear", sequence, sequence, sent=sequence * 0.02)],
        )
    assert status.level == SynchronizationHealthLevel.HEALTHY
    assert status.front_heartbeat_age_s == pytest.approx(0.0)
    assert status.command_sequence_skew == 0
    assert status.speed_scale == 1.0


def test_missing_heartbeat_degrades_then_latches_pair_fault():
    supervisor = DualPlatformSyncSupervisor(config=DualPlatformSyncConfig(
        heartbeat_degraded_after_s=0.06, heartbeat_fault_after_s=0.14,
    ))
    for sequence in range(1, 5):
        supervisor.update(0.02,
            front_packets=[packet("front", sequence, sequence)],
            rear_packets=[packet("rear", sequence, sequence)])
    degraded = supervisor.update(0.08,
        front_packets=[packet("front", 5, 5)])
    assert degraded.degraded
    assert degraded.speed_scale == pytest.approx(0.5)
    fault = supervisor.update(0.08, front_packets=[packet("front", 6, 6)])
    assert fault.faulted
    assert "rear" in fault.reasons[0]
    assert fault.speed_scale == 0.0


def test_command_sequence_skew_degrades_and_large_skew_faults():
    supervisor = DualPlatformSyncSupervisor(config=DualPlatformSyncConfig(
        maximum_command_sequence_skew_degraded=1,
        maximum_command_sequence_skew_fault=4,
    ))
    supervisor.update(0.02,
        front_packets=[packet("front", 1, 1)], rear_packets=[packet("rear", 1, 1)])
    status = supervisor.update(0.02,
        front_packets=[packet("front", 2, 5)], rear_packets=[packet("rear", 2, 3)])
    assert status.degraded
    assert status.command_sequence_skew == 2
    fault = supervisor.update(0.02,
        front_packets=[packet("front", 3, 8)], rear_packets=[packet("rear", 3, 3)])
    assert fault.faulted


def test_duplicate_or_reordered_packets_do_not_refresh_heartbeat():
    supervisor = DualPlatformSyncSupervisor(config=DualPlatformSyncConfig(
        duplicate_packet_degraded_streak=2,
        duplicate_packet_fault_streak=4,
    ))
    supervisor.update(0.02,
        front_packets=[packet("front", 5, 5)], rear_packets=[packet("rear", 5, 5)])
    for _ in range(2):
        status = supervisor.update(0.02,
            front_packets=[packet("front", 5, 5)], rear_packets=[packet("rear", 6, 6)])
    assert status.degraded
    assert status.duplicate_packet_streak == 2
    assert status.front_heartbeat_age_s > 0.0
    for index in range(2):
        status = supervisor.update(0.02,
            front_packets=[packet("front", 5, 5)], rear_packets=[packet("rear", 7 + index, 7 + index)])
    assert status.faulted


def test_epoch_mismatch_faults_and_reset_requires_new_epoch_and_feedback():
    supervisor = DualPlatformSyncSupervisor(expected_command_epoch=3)
    status = supervisor.update(0.02,
        front_packets=[packet("front", 1, 1, epoch=4)],
        rear_packets=[packet("rear", 1, 1, epoch=3)])
    assert status.faulted
    with pytest.raises(RuntimeError):
        supervisor.reset_fault(new_command_epoch=4)
    with pytest.raises(RuntimeError):
        supervisor.reset_fault(feedback_verified=True, new_command_epoch=3)
    supervisor.reset_fault(feedback_verified=True, new_command_epoch=4)
    assert supervisor.expected_command_epoch == 4
    assert supervisor.last_status.degraded
    status = supervisor.update(0.02,
        front_packets=[packet("front", 1, 1, epoch=4)],
        rear_packets=[packet("rear", 1, 1, epoch=4)])
    assert not status.faulted


def test_relative_motion_disagreement_degrades_and_faults():
    geometry = MecanumGeometry(0.0442, 0.18, 0.17)
    kinematics = MecanumKinematics(geometry)
    front = MecanumOdometry(kinematics).update(kinematics.inverse(BodyTwist(vx_m_s=0.1)), 0.1)
    rear_odom = MecanumOdometry(kinematics)
    rear = rear_odom.update(kinematics.inverse(BodyTwist(vx_m_s=0.0)), 0.1)
    reading = DualPlatformOdometry(front, rear, 0.03, 0.0, 0.1, 0.0)
    supervisor = DualPlatformSyncSupervisor()
    status = supervisor.update(0.02,
        front_packets=[packet("front", 1, 1)], rear_packets=[packet("rear", 1, 1)],
        odometry=reading)
    assert status.degraded
    assert status.position_disagreement_m == pytest.approx(0.03)
    severe = DualPlatformOdometry(front, rear, 0.09, 0.0, 0.1, 0.0)
    status = supervisor.update(0.02,
        front_packets=[packet("front", 2, 2)], rear_packets=[packet("rear", 2, 2)],
        odometry=severe)
    assert status.faulted


def test_configuration_rejects_inconsistent_thresholds_and_invalid_packets():
    with pytest.raises(ValueError):
        DualPlatformSyncConfig(heartbeat_degraded_after_s=0.2, heartbeat_fault_after_s=0.1)
    with pytest.raises(ValueError):
        packet("front", -1, 0)
    with pytest.raises(ValueError):
        packet("left", 1, 1)


def test_initial_startup_allows_configured_heartbeat_timeout_grace_period():
    supervisor = DualPlatformSyncSupervisor(config=DualPlatformSyncConfig(
        heartbeat_degraded_after_s=0.05, heartbeat_fault_after_s=0.20,
    ))
    status = supervisor.update(0.02)
    assert status.degraded
    assert not status.faulted
    assert status.front_heartbeat_age_s == pytest.approx(0.02)
    status = supervisor.update(0.20)
    assert status.faulted


def test_in_flight_previous_epoch_packets_are_discarded_after_verified_rearm():
    supervisor = DualPlatformSyncSupervisor(expected_command_epoch=0)
    supervisor.update(0.02,
        front_packets=[packet("front", 1, 1, epoch=0)],
        rear_packets=[packet("rear", 1, 1, epoch=0)])
    supervisor.reset_fault(feedback_verified=True, new_command_epoch=1)
    status = supervisor.update(0.02,
        front_packets=[packet("front", 2, 2, epoch=0), packet("front", 3, 3, epoch=1)],
        rear_packets=[packet("rear", 2, 2, epoch=0), packet("rear", 3, 3, epoch=1)])
    assert not status.faulted
    assert status.front_command_sequence == status.rear_command_sequence == 3


def test_fresh_heartbeats_do_not_hide_stalled_command_acknowledgements():
    supervisor = DualPlatformSyncSupervisor(config=DualPlatformSyncConfig(
        heartbeat_degraded_after_s=0.10,
        heartbeat_fault_after_s=0.25,
        command_progress_degraded_after_s=0.04,
        command_progress_fault_after_s=0.10,
    ))
    supervisor.update(0.02,
        front_packets=[packet("front", 1, 1)], rear_packets=[packet("rear", 1, 1)])
    for heartbeat in (2, 3):
        status = supervisor.update(0.03,
            front_packets=[packet("front", heartbeat, 1)],
            rear_packets=[packet("rear", heartbeat, 1)])
    assert status.degraded
    assert status.front_heartbeat_age_s == pytest.approx(0.0)
    assert status.front_command_age_s == pytest.approx(0.06)
    status = supervisor.update(0.05,
        front_packets=[packet("front", 4, 1)], rear_packets=[packet("rear", 4, 1)])
    assert status.faulted
    assert "commande front non renouvelée" in status.reasons[0]
