# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import runpy

import pytest

from src.navigation import PathState


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mobility/audit_compact_v2_dual_platform_link_sync_v1.py"
RUN_CASE = runpy.run_path(str(SCRIPT))["run_case"]


def test_nominal_dual_link_case_completes_all_waypoints():
    rows, result = RUN_CASE("nominal", rear_latency_s=0.02)
    assert rows
    assert result["path_state"] == PathState.COMPLETE.value
    assert result["completed_waypoints"] == ["approach", "lateral", "final_alignment"]
    assert result["faulted"] is False
    assert result["maximum_command_sequence_skew"] <= 1
    assert result["route_completion_time_s"] == pytest.approx(6.74, abs=0.2)


def test_persistent_command_lag_keeps_route_at_reached_waypoint_in_degraded_mode():
    rows, result = RUN_CASE("rear_link_delayed", rear_latency_s=0.12)
    assert rows
    assert result["path_state"] == PathState.RUNNING.value
    assert result["faulted"] is False
    assert result["final_sync_level"] == "DEGRADED"
    assert result["maximum_command_sequence_skew"] >= 5
    assert result["blocked_waypoint_reach_samples"] > 0
    assert result["final_tracking_reached"] is True
    assert result["final_position_disagreement_m"] < 0.01


def test_rear_link_outage_stays_latched_until_new_epoch_then_route_resumes():
    rows, result = RUN_CASE(
        "rear_link_outage_rearm", rear_latency_s=0.02,
        rear_outage_s=(1.0, 2.2), allow_operator_rearm=True,
    )
    assert rows
    assert result["fault_time_s"] == pytest.approx(1.26, abs=0.04)
    assert result["operator_rearm_time_s"] == pytest.approx(2.22, abs=0.04)
    assert result["remained_faulted_until_operator_rearm"] is True
    assert result["path_state"] == PathState.COMPLETE.value
    assert result["faulted"] is False
    assert result["final_sync_level"] == "HEALTHY"
    assert result["completed_waypoints"] == ["approach", "lateral", "final_alignment"]
    assert result["final_applied_command_sequence_skew"] == 0
