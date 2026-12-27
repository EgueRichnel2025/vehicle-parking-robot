# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import runpy

import pytest

from src.control import MissionPhase
from src.control.lift_supervisor import State as LiftState

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mobility/audit_compact_v2_vehicle_mission_v1.py"
RUN_CASE = runpy.run_path(str(SCRIPT))["run_case"]


def test_nominal_mission_completes_each_route_and_retracts_all_lift_modules():
    rows, result = RUN_CASE("nominal_full_mission")
    assert rows
    assert result["mission_phase"] == MissionPhase.COMPLETE.value
    assert result["lift_state"] == LiftState.RETRACTED.value
    assert not result["faulted"]
    assert result["route_completion_time_s"] == pytest.approx(18.6, abs=1e-9)
    assert result["completed_routes"] == {
        "approach": ["approach_vehicle"],
        "insertion": ["insert_underbody"],
        "transport": ["parking_target"],
        "egress": ["clear_vehicle"],
    }
    phases = [item["phase"] for item in result["phase_transitions"]]
    assert phases == [
        "APPROACH", "INSERT", "VERIFY_INSERTION", "LIFTING", "TRANSPORT",
        "WAIT_FOR_PARKING_SURFACE", "LOWERING", "EGRESS", "COMPLETE",
    ]


def test_loss_of_a_mechanical_lift_lock_faults_mission_and_preserves_locks():
    rows, result = RUN_CASE("lift_lock_loss_during_transport", "lift_lock_loss")
    assert rows
    assert result["mission_phase"] == MissionPhase.FAULT.value
    assert result["lift_state"] == LiftState.FAULT.value
    assert result["lock_loss_injected"]
    assert result["fault_time_s"] == pytest.approx(9.32, abs=1e-9)
    assert result["coordinated_stop_requested"]
    assert result["lift_lock_hold_commands_preserved_on_fault"]
    assert result["lift_deployment_commands_preserved_on_fault"]
    assert result["lift_target_commands_preserved_on_fault"]
    assert not result["lift_drive_permit"]
    assert result["completed_routes"]["egress"] == []


def test_loss_of_rear_platform_link_during_loaded_transport_faults_mission():
    rows, result = RUN_CASE("rear_link_loss_during_transport", "rear_link_loss")
    assert rows
    assert result["mission_phase"] == MissionPhase.FAULT.value
    assert result["lift_state"] == LiftState.FAULT.value
    assert result["rear_link_cut_injected"]
    assert result["fault_time_s"] == pytest.approx(9.54, abs=1e-9)
    assert "désalignement des commandes" in result["fault_reason"]
    assert result["coordinated_stop_requested"]
    assert result["lift_lock_hold_commands_preserved_on_fault"]
    assert result["lift_deployment_commands_preserved_on_fault"]
    assert result["lift_target_commands_preserved_on_fault"]
    assert not result["lift_drive_permit"]
