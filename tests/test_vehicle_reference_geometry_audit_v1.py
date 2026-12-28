# SPDX-License-Identifier: Apache-2.0
import json

import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/vehicle_reference_geometry_audit_v1.json"


def test_detailed_vehicle_reference_dimensions_match_but_axes_are_inverted():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["source_blend_unchanged"]
    assert report["dimension_checks_passed"]
    assert not report["coordinate_convention_passed"]
    assert not report["all_checks_passed"]
    assert report["detected_coordinate_correction"] == "ROTATE_VEHICLE_GEOMETRY_180_DEGREES_AROUND_Z"
    assert report["measured"]["body_shell_length_m"] == pytest.approx(4.676, abs=0.002)
    assert report["measured"]["body_shell_width_m"] == pytest.approx(1.826, abs=0.002)
    assert report["measured"]["wheelbase_m"] == pytest.approx(2.720, abs=0.002)
    assert report["measured"]["front_axle_x_m"] < 0
    assert report["measured"]["rear_axle_x_m"] > 0
