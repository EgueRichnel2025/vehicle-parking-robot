# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/vehicle_dual_platform_reference_frame_mapping_v1.json"


def test_two_platform_shoe_seat_reference_coordinates_map_to_vehicle_axes():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["all_coordinate_mapping_checks_passed"]
    assert len(report["platform_module_seat_centres"]) == 8
    assert report["candidate_robot_native_to_vehicle_map_transform"]["homogeneous_matrix"] == [
        [-1.0, 0.0, 0.0, 0.0],
        [0.0, -1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    assert all(r["candidate_vehicle_map_shoe_seat_centre_mm"][0] > 0
               for r in report["platform_module_seat_centres"] if r["platform_station"] == "front")
    assert all(r["candidate_vehicle_map_shoe_seat_centre_mm"][0] < 0
               for r in report["platform_module_seat_centres"] if r["platform_station"] == "rear")
    assert report["mechanical_release"]["status"] == "NOT_RELEASED"
    assert report["mechanical_release"]["robot_platform_base_poses"] == "UNRESOLVED_NOT_DERIVED_FROM_SHOE_CENTRES"
