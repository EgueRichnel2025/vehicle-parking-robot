# SPDX-License-Identifier: Apache-2.0
import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/dual_platform_base_frames_v1.json"


def test_two_platform_base_frames_map_to_vehicle_axle_datums():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["status"] == (
        "CANDIDATE_ABSOLUTE_BASE_FRAMES_RECOVERED_FROM_CAD_OBJECT_ORIGINS_NOT_PHYSICAL_DATUM_CERTIFICATION"
    )
    assert report["all_checks_passed"]
    assert len(report["platforms"]) == 2
    assert len(report["all_drive_corner_roots"]) == 8
    assert len(report["checks"]) == 17
    assert all(report["checks"].values())

    expected_origins = {
        "front": [1359.9999, 0.0, 0.0],
        "rear": [-1359.9999, 0.0, 0.0],
    }
    for platform in report["platforms"]:
        station = platform["station"]
        native = platform["native_base_frame"]
        candidate = platform["candidate_vehicle_base_frame"]
        assert native["object_count"] == 8
        assert len(native["objects"]) == 8
        assert native["origin_mm"] == pytest.approx(
            [-1359.9999, 0.0, 0.0] if station == "front" else [1359.9999, 0.0, 0.0],
            abs=0.001,
        )
        assert native["max_origin_residual_mm"] <= 0.001
        assert native["max_shared_import_basis_residual"] <= 1e-9

        assert candidate["origin_mm"] == pytest.approx(expected_origins[station], abs=0.001)
        assert candidate["orientation_yaw_rad"] == pytest.approx(math.pi, abs=1e-6)
        assert candidate["origin_residual_to_vehicle_axle_datum_mm"] == pytest.approx(
            [-0.170112, 0.0, 0.0] if station == "front" else [0.170112, 0.0, 0.0],
            abs=0.002,
        )
        assert candidate["basis_axes_vehicle"] == {
            "local_plus_x_in_vehicle": [-1.0, 0.0, 0.0],
            "local_plus_y_in_vehicle": [0.0, -1.0, 0.0],
            "local_plus_z_in_vehicle": [0.0, 0.0, 1.0],
        }

        matrix = candidate["matrix_world"]
        expected_matrix = [
            [-1.0, 0.0, 0.0, expected_origins[station][0] / 1000.0],
            [0.0, -1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ]
        for actual_row, expected_row in zip(matrix, expected_matrix):
            assert actual_row == pytest.approx(expected_row, abs=1e-8)

        corners = platform["drive_corner_local_offsets_mm"]
        assert len(corners) == 4
        assert sorted(tuple(round(value, 2) for value in row) for row in corners) == [
            (-180.0, -170.0, 45.0),
            (-180.0, 170.0, 45.0),
            (180.0, -170.0, 45.0),
            (180.0, 170.0, 45.0),
        ]
        assert platform["max_drive_corner_root_basis_residual"] <= 1e-6


def test_base_frame_audit_does_not_treat_mesh_import_basis_as_platform_pose():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    for platform in report["platforms"]:
        native = platform["native_base_frame"]
        basis = native["shared_mesh_object_import_basis_3x3"]
        assert basis != [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
        assert "not treated as the platform frame" in native["interpretation"]

    assert report["candidate_robot_native_to_vehicle_transform"]["rotation_determinant"] == pytest.approx(1.0)
    assert report["interpretation"]["engineering_status"]["ROB-02"] == "BLOCKED"
    assert report["interpretation"]["engineering_status"]["MOB-01"] == "BLOCKED"
    assert report["interpretation"]["engineering_status"]["VEH-04"] == "BLOCKED"
    assert report["interpretation"]["not_demonstrated"]
