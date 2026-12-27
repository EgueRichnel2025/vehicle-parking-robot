# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mobility/audit_cassette_telemetry_io_v1.py"
RUN_AUDIT = runpy.run_path(str(SCRIPT))["run_audit"]


def test_cassette_telemetry_audit_covers_nominal_and_fail_closed_cases():
    result = RUN_AUDIT()
    assert result["scenario_count"] == 5
    assert result["model"] == "deterministic_fake_hal_only"
    assert result["cassette_nominal"]
    assert result["cassette_failure_requests_all_axis_stops"]
    assert result["telemetry_nominal"]
    assert result["stale_sensor_blocks_feedback"]
    assert result["active_estop_preserved"]
    assert result["physical_hardware_validation"] is False
