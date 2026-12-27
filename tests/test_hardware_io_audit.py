# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mobility/audit_hardware_io_contracts_v1.py"
RUN_AUDIT = runpy.run_path(str(SCRIPT))["run_audit"]


def test_hardware_io_audit_covers_nominal_and_fail_closed_boundaries():
    result = RUN_AUDIT()
    assert result["model"] == "deterministic_fake_hal_only"
    assert result["scenario_count"] == 5
    assert result["nominal_pair_accepted"]
    assert result["missing_permit_blocked_without_writes"]
    assert result["stale_feedback_rejected"]
    assert result["rear_ack_fault_latched"]
    assert result["expired_command_blocked_without_writes"]
    assert result["physical_hardware_validation"] is False
