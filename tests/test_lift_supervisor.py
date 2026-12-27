# SPDX-License-Identifier: Apache-2.0
import pytest

from src.control.lift_supervisor import LiftSupervisor, Sensors, State, WHEELS


def _sensors(**overrides):
    values = {
        "deployed": {w: True for w in WHEELS},
        "contact": {w: True for w in WHEELS},
        "height_mm": {w: 0.0 for w in WHEELS},
        "load_n": {w: 1200.0 for w in WHEELS},
        "lock_engaged": {w: False for w in WHEELS},
        "ground_support_confirmed": {w: False for w in WHEELS},
        "height_valid": {w: True for w in WHEELS},
        "load_valid": {w: True for w in WHEELS},
        "brakes_applied": True,
        "emergency_stop": False,
    }
    values.update(overrides)
    return Sensors(**values)


def _reach_ready(supervisor):
    sensors = _sensors()
    assert supervisor.update(sensors, 0.02) == State.CONTACT
    assert supervisor.update(sensors, 0.02) == State.LIFT
    for step in range(250):
        height = min(40.0, (step + 1) * 0.16)
        sensors.height_mm = {w: height for w in WHEELS}
        assert supervisor.update(sensors, 0.02) in (State.LIFT, State.VERIFY)
    assert supervisor.update(sensors, 0.02) == State.LOCK
    sensors.lock_engaged = {w: True for w in WHEELS}
    assert supervisor.update(sensors, 0.02) == State.READY
    assert supervisor.drive_permit
    return sensors


def test_lift_cycle_requires_four_cassettes_and_confirms_mechanical_locks():
    supervisor = LiftSupervisor()
    sensors = _sensors(deployed={w: (w != "RR") for w in WHEELS})
    assert supervisor.update(sensors, 0.02) == State.DEPLOY
    assert not supervisor.drive_permit
    sensors.deployed = {w: True for w in WHEELS}
    assert supervisor.update(sensors, 0.02) == State.CONTACT
    sensors.contact = {w: False for w in WHEELS}
    assert supervisor.update(sensors, 0.02) == State.CONTACT
    sensors.contact = {w: True for w in WHEELS}
    assert supervisor.update(sensors, 0.02) == State.LIFT
    assert all(supervisor.commands[w]["lift_mm"] == 0.0 for w in WHEELS)


def test_lowering_waits_for_unlock_ground_support_and_load_transfer_then_retracts():
    supervisor = LiftSupervisor()
    sensors = _reach_ready(supervisor)
    supervisor.request_lower()
    assert supervisor.state == State.LOWER
    assert not supervisor.drive_permit
    # A still-engaged mechanical lock blocks downward movement.
    supervisor.update(sensors, 0.02)
    assert supervisor.state == State.LOWER
    # A lower target must not be issued while any mechanical lock is still engaged.
    assert all(supervisor.commands[w]["lift_mm"] == supervisor.target_mm for w in WHEELS)

    sensors.lock_engaged = {w: False for w in WHEELS}
    supervisor.update(sensors, 0.02)
    assert all(supervisor.commands[w]["lift_mm"] == 0.0 for w in WHEELS)
    for step in range(250):
        height = max(0.0, 40.0 - (step + 1) * 0.16)
        sensors.height_mm = {w: height for w in WHEELS}
        supervisor.update(sensors, 0.02)
        assert supervisor.state == State.LOWER
    sensors.load_n = {w: 100.0 for w in WHEELS}
    sensors.ground_support_confirmed = {w: True for w in WHEELS}
    assert supervisor.update(sensors, 0.02) == State.RETRACT
    assert not supervisor.drive_permit

    sensors.deployed = {w: False for w in WHEELS}
    sensors.contact = {w: False for w in WHEELS}
    assert supervisor.update(sensors, 0.02) == State.RETRACTED
    assert not supervisor.drive_permit
    assert all(not supervisor.commands[w]["deploy"] for w in WHEELS)


def test_lowering_cannot_start_without_ready_and_retraction_needs_all_four():
    supervisor = LiftSupervisor()
    with pytest.raises(RuntimeError):
        supervisor.request_lower()
    sensors = _reach_ready(supervisor)
    supervisor.request_lower()
    sensors.lock_engaged = {w: False for w in WHEELS}
    for step in range(250):
        height = max(0.0, 40.0 - (step + 1) * 0.16)
        for w in WHEELS:
            sensors.height_mm[w] = height
            sensors.load_n[w] = 100.0 if height <= 1.0 else 1200.0
            sensors.ground_support_confirmed[w] = height <= 1.0
        state = supervisor.update(sensors, 0.02)
    assert state == State.RETRACT
    sensors.deployed["RR"] = True
    sensors.contact = {w: False for w in WHEELS}
    assert supervisor.update(sensors, 0.02) == State.RETRACT


def test_emergency_stop_and_invalid_height_latch_fault_and_revoke_drive_permit():
    supervisor = LiftSupervisor()
    sensors = _reach_ready(supervisor)
    sensors.emergency_stop = True
    assert supervisor.update(sensors, 0.02) == State.FAULT
    assert not supervisor.drive_permit
    assert all(supervisor.commands[w]["stop"] for w in WHEELS)

    other = LiftSupervisor()
    bad = _sensors(height_mm={w: 50.0 for w in WHEELS})
    other.update(bad, 0.02)
    other.update(bad, 0.02)
    other.update(bad, 0.02)
    bad.height_mm["FL"] = float("nan")
    other._last_height = {w: 0.0 for w in WHEELS}
    other.state = State.LIFT
    assert other.update(bad, 0.02) == State.FAULT


def test_release_load_threshold_and_timing_validation():
    with pytest.raises(ValueError):
        LiftSupervisor(load_min_n=500.0, load_release_max_n=700.0)
    supervisor = LiftSupervisor()
    with pytest.raises(ValueError):
        supervisor.update(_sensors(), 0.0)


def test_lowering_stall_and_lock_release_timeout_latch_fault():
    supervisor = LiftSupervisor(lower_stall_timeout_s=0.08)
    sensors = _reach_ready(supervisor)
    supervisor.request_lower()
    sensors.lock_engaged = {w: False for w in WHEELS}
    for _ in range(6):
        state = supervisor.update(sensors, 0.02)
    assert state == State.FAULT
    assert "absence de progression" in supervisor.fault_reason

    blocked = LiftSupervisor(lower_lock_release_timeout_s=0.04)
    locked = _reach_ready(blocked)
    blocked.request_lower()
    for _ in range(3):
        state = blocked.update(locked, 0.02)
    assert state == State.FAULT
    assert "verrou mécanique bloqué" in blocked.fault_reason


def test_one_stalled_cassette_is_detected_even_if_other_three_are_descending():
    supervisor = LiftSupervisor(lower_stall_timeout_s=0.08)
    sensors = _reach_ready(supervisor)
    supervisor.request_lower()
    sensors.lock_engaged = {w: False for w in WHEELS}
    for step in range(6):
        height = 40.0 - (step + 1) * 0.16
        for wheel in WHEELS:
            sensors.height_mm[wheel] = 40.0 if wheel == "RR" else height
        state = supervisor.update(sensors, 0.02)
    assert state == State.FAULT
    assert "descente: RR" in supervisor.fault_reason


def test_ready_state_monitors_brakes_contact_and_loads_continuously():
    supervisor = LiftSupervisor()
    sensors = _reach_ready(supervisor)
    sensors.brakes_applied = False
    assert supervisor.update(sensors, 0.02) == State.FAULT
    assert "frein de maintien absent" in supervisor.fault_reason

    other = LiftSupervisor()
    sensors = _reach_ready(other)
    sensors.contact["FL"] = False
    assert other.update(sensors, 0.02) == State.FAULT
    assert "perte de contact" in other.fault_reason

    third = LiftSupervisor()
    sensors = _reach_ready(third)
    sensors.load_n["RR"] = 100.0
    assert third.update(sensors, 0.02) == State.FAULT
    assert "charge hors seuil" in third.fault_reason


def test_fault_during_ready_preserves_locks_deployment_and_lift_hold_target():
    supervisor = LiftSupervisor()
    sensors = _reach_ready(supervisor)
    assert all(supervisor.commands[w]["lock"] for w in WHEELS)
    assert all(supervisor.commands[w]["deploy"] for w in WHEELS)
    assert all(supervisor.commands[w]["lift_mm"] == 40.0 for w in WHEELS)
    sensors.emergency_stop = True
    assert supervisor.update(sensors, 0.02) == State.FAULT
    for wheel in WHEELS:
        assert supervisor.commands[wheel]["lock"] is True
        assert supervisor.commands[wheel]["deploy"] is True
        assert supervisor.commands[wheel]["lift_mm"] == 40.0
        assert supervisor.commands[wheel]["hold_brake"] is True
        assert supervisor.commands[wheel]["stop"] is True


def test_retraction_is_blocked_if_ground_support_or_unloaded_state_is_lost():
    supervisor = LiftSupervisor()
    sensors = _reach_ready(supervisor)
    supervisor.request_lower()
    sensors.lock_engaged = {w: False for w in WHEELS}
    for step in range(250):
        height = max(0.0, 40.0 - (step + 1) * 0.16)
        sensors.height_mm = {w: height for w in WHEELS}
        sensors.load_n = {w: 100.0 if height <= 1.0 else 1200.0 for w in WHEELS}
        sensors.ground_support_confirmed = {w: height <= 1.0 for w in WHEELS}
        state = supervisor.update(sensors, 0.02)
    assert state == State.RETRACT
    sensors.ground_support_confirmed["RR"] = False
    assert supervisor.update(sensors, 0.02) == State.FAULT
    assert "appui au sol" in supervisor.fault_reason


def test_deployment_and_contact_have_bounded_timeouts():
    deploy = LiftSupervisor(deploy_timeout_s=0.04)
    sensors = _sensors(deployed={w: False for w in WHEELS})
    assert deploy.update(sensors, 0.02) == State.DEPLOY
    assert deploy.update(sensors, 0.02) == State.FAULT
    assert "délai de déploiement" in deploy.fault_reason

    contact = LiftSupervisor(contact_timeout_s=0.04)
    sensors = _sensors(contact={w: False for w in WHEELS})
    assert contact.update(sensors, 0.02) == State.CONTACT
    assert contact.update(sensors, 0.02) == State.CONTACT
    assert contact.update(sensors, 0.02) == State.FAULT
    assert "délai de confirmation de contact" in contact.fault_reason


def test_lock_engagement_timeout_preserves_lock_request_and_faults():
    supervisor = LiftSupervisor(lock_timeout_s=0.04)
    sensors = _sensors()
    supervisor.update(sensors, 0.02)
    supervisor.update(sensors, 0.02)
    for step in range(250):
        height = min(40.0, (step + 1) * 0.16)
        sensors.height_mm = {w: height for w in WHEELS}
        supervisor.update(sensors, 0.02)
    assert supervisor.state == State.VERIFY
    assert supervisor.update(sensors, 0.02) == State.LOCK
    assert supervisor.update(sensors, 0.02) == State.LOCK
    assert all(supervisor.commands[w]["lock"] for w in WHEELS)
    assert supervisor.update(sensors, 0.02) == State.FAULT
    assert "délai de confirmation des quatre verrous" in supervisor.fault_reason
