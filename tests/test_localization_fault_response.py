# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import runpy
import pytest

from src.navigation import LocalizationHealthLevel, PathState

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mobility/audit_compact_v2_localization_fault_response_v1.py"


def test_imu_only_outage_enters_degraded_mode_then_recovers_without_stopping():
    run_case = runpy.run_path(str(SCRIPT))["run_case"]
    rows, result = run_case("imu_only_outage", (1.0, 2.0), None)
    assert result["path_state"] == PathState.COMPLETE.value
    assert result["faulted"] is False
    assert result["route_completion_time_s"] is not None
    levels = [item["level"] for item in result["health_transitions"]]
    assert levels == [LocalizationHealthLevel.HEALTHY.value,
                      LocalizationHealthLevel.DEGRADED.value,
                      LocalizationHealthLevel.HEALTHY.value]
    assert result["degraded_samples"] > 0
    degraded_rows = [row for row in rows if row["health_level"] == "DEGRADED"]
    assert degraded_rows
    assert all(row["speed_scale"] == 0.5 for row in degraded_rows)


def test_external_pose_outage_escalates_to_latched_coordinated_stop():
    run_case = runpy.run_path(str(SCRIPT))["run_case"]
    rows, result = run_case("external_pose_outage", None, (1.0, 4.0))
    assert result["path_state"] == PathState.FAULT.value
    assert result["faulted"] is True
    assert result["fault_time_s"] == pytest.approx(1.78, abs=0.04)
    assert result["route_completion_time_s"] is None
    assert result["final_health_level"] == LocalizationHealthLevel.FAULT.value
    assert any("perte prolongée" in reason for reason in result["final_health_reasons"])
    fault_rows = [row for row in rows if row["faulted"]]
    assert fault_rows
