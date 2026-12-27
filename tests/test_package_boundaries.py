# SPDX-License-Identifier: Apache-2.0
"""Smoke tests for the optional-dependency boundary around core control."""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_core_control_imports_without_optional_stacks():
    code = r'''
import sys
from src.control.lift_supervisor import LiftSupervisor
from src.hardware import DualPlatformDriveGateway, TimedReading
assert LiftSupervisor is not None
assert DualPlatformDriveGateway is not None and TimedReading is not None
for forbidden in ("mujoco", "vtk", "cv2", "numpy", "PIL"):
    assert forbidden not in sys.modules, f"optional dependency imported: {forbidden}"
print("core dependency boundary: PASS")
'''
    result = subprocess.run(
        [sys.executable, "-S", "-c", code],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "core dependency boundary: PASS" in result.stdout
