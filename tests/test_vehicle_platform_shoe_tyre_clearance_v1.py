# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/vehicle/vehicle_platform_shoe_tyre_clearance_v1.json"


def test_eight_integrated_contact_shoes_retain_expected_tyre_standoff_profile():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    assert report["status"] == "GEOMETRIC_STANDOFF_SCREEN_PASSES_IN_CANDIDATE_FRAME_NOT_MECHANICAL_FITMENT"
    assert report["all_checks_passed"]
    assert report["module_count"] == 8
    assert len(report["modules"]) == 8
    assert report["candidate_mapping"]["shared_origin_assumption"] is True
    assert report["mechanical_release"]["status"] == "NOT_RELEASED"

    assert all(report["checks"].values())
    for row in report["modules"]:
        assert all(component["exists"] for component in row["component_inventory"].values())
        assert all(component["parent"] == row["module"]["expected_rotor_parent"]
                   for component in row["component_inventory"].values())
        assert max(abs(value) for value in row["seat_reference"]["residual_mm"]) <= 0.02
        assert row["seat_reference"]["stem_world_axis_z"] == pytest.approx([0.0, 0.0, 1.0], abs=1e-6)
        assert row["component_inventory"]["contact_seat"]["dimensions_mm"] == pytest.approx(
            [20.0, 20.0, 20.0], abs=0.02
        )
        assert row["component_inventory"]["contact_stem"]["dimensions_mm"] == pytest.approx(
            [16.0, 16.0, 26.0], abs=0.02
        )

        rubber_dimensions = row["component_inventory"]["contact_rubber"]["dimensions_mm"]
        backing_dimensions = row["component_inventory"]["contact_backing"]["dimensions_mm"]
        assert rubber_dimensions[1] < rubber_dimensions[0]
        assert rubber_dimensions[1] < rubber_dimensions[2]
        assert backing_dimensions[1] < backing_dimensions[0]
        assert backing_dimensions[1] < backing_dimensions[2]

        face = row["rubber_front_face_to_tyre_surface_vertex_distance_mm"]
        assert face["min_mm"] == pytest.approx(2.0, abs=0.01)
        assert face["p95_mm"] == pytest.approx(5.74, abs=0.01)
        assert face["max_mm"] == pytest.approx(6.0, abs=0.01)
        assert row["backing_full_mesh_to_tyre_surface_vertex_distance_mm"]["min_mm"] == pytest.approx(
            6.0, abs=0.01
        )
        assert row["bvh_triangle_overlap_pair_count"] == {
            "rubber_to_tyre": 0,
            "backing_to_tyre": 0,
        }

        normals = row["rubber_front_face_polygon_normal_to_expected_tyre_side_axis"]
        expected_y = 1.0 if row["module"]["wheel_side"] == "left" else -1.0
        assert normals["expected_axis_vehicle_frame"] == [0.0, expected_y, 0.0]
        assert normals["front_face_quad_count"] == 10560
        assert normals["median_dot"] >= 0.97


def test_contact_shoe_audit_keeps_non_release_limitations_explicit():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    release = report["mechanical_release"]
    assert release["continuous_surface_clearance"] == "NOT_PROVED_BY_VERTEX_SAMPLING"
    assert release["contact_patch_under_load"] == "NOT_VALIDATED"
    assert release["robot_platform_base_poses"] == "UNRESOLVED_NOT_DERIVED_FROM_SHOE_CENTRES"
    assert release["underbody_insertion_corridors"] == "NOT_VALIDATED"
    assert any("presumed common origin" in item for item in report["limitations"])
