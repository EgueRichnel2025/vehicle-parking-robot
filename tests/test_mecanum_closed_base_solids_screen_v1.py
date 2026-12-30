"""Regression checks for welded Compact V2 base cuboids and closed-solid intersections."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_closed_base_solids_screen_v1.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_welded_base_solids_candidate_v1.blend"
PRESENTATION_SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_presentation_platforms_only_v1.blend"
THROUGH_PIN_SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend"
REGISTER = ROOT / "docs/project/project-task-register-v1.csv"


def load_report() -> dict:
    return json.loads(REPORT.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def task_row(task_id: str) -> dict[str, str]:
    with REGISTER.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    matches = [row for row in rows if row["id"] == task_id]
    assert len(matches) == 1
    return matches[0]


def test_report_identity_and_both_source_scenes_are_preserved() -> None:
    data = load_report()
    assert data["audit"] == "compact_v2_mecanum_closed_base_solids_screen_v1"
    assert data["source_presentation_scene_unchanged"] is True
    assert data["source_through_pin_scene_unchanged"] is True
    assert data["source_presentation_scene_sha256"] == sha256(PRESENTATION_SOURCE)
    assert data["source_through_pin_scene_sha256_before"] == data["source_through_pin_scene_sha256_after"] == sha256(THROUGH_PIN_SOURCE)
    assert len(data["pin_source_report_sha256"]) == 64
    assert len(data["prior_global_report_sha256"]) == 64
    assert len(data["prior_seat_report_sha256"]) == 64
    assert SCENE.exists()


def test_six_triangulated_faces_are_welded_without_changing_geometry() -> None:
    data = load_report()
    records = data["per_base_cuboid_records"]
    assert len(records) == 16
    assert data["counts"]["base_cuboids_repaired"] == 16
    assert data["counts"]["base_cuboids_reopened_and_verified"] == 16
    expected_names = {f"{robot}_Compact_v2_Base_{index:02d}" for robot in ("Front", "Rear") for index in range(8)}
    assert {row["object"] for row in records} == expected_names
    for row in records:
        before = row["pre_repair"]
        after = row["post_repair"]
        assert (before["vertices"], before["edges"], before["faces"]) == (24, 30, 12)
        assert before["connected_components"] == 6
        assert before["nonmanifold_edges"] == 24
        assert before["boundary_edges"] == 24
        assert (after["vertices"], after["edges"], after["faces"]) == (8, 18, 12)
        assert after["connected_components"] == 1
        assert after["nonmanifold_edges"] == 0
        assert after["boundary_edges"] == 0
        assert after["closed_manifold"] is True
        assert row["world_matrix_unchanged"] is True
        assert row["world_surface_geometry_unchanged"] is True
        assert row["local_coordinate_set_unchanged"] is True
        assert row["matches_presentation_source_geometry"] is True
        assert row["volume_error_mm3"] == pytest.approx(0.0, abs=1e-6)
        assert row["signed_mesh_volume_mm3"] > 0


def test_reopened_candidate_contains_16_closed_base_members() -> None:
    data = load_report()
    summary = data["topology_summary"]
    assert summary["all_16_base_members_closed_manifold"] is True
    assert summary["all_16_world_surface_geometries_preserved"] is True
    assert summary["all_16_volumes_equal_local_axis_aligned_bbox_volume"] is True
    reopened = data["reopened_candidate_records"]
    assert len(reopened) == 16
    assert all(row["topology"]["closed_manifold"] for row in reopened)


def test_vehicle_global_surface_screen_still_identifies_32_shafts() -> None:
    data = load_report()["vehicle_global_shaft_surface_screen"]
    assert data["visible_mesh_obstacles"] == 746
    assert data["shafts_total"] == 72
    assert data["shafts_with_surface_overlaps"] == 32
    assert data["total_triangle_pair_hits"] == 3928
    assert set(data["obstacle_pair_totals"]) == {
        "Front_Compact_v2_Base_00", "Front_Compact_v2_Base_03",
        "Rear_Compact_v2_Base_00", "Rear_Compact_v2_Base_03",
    }


def test_32_shaft_intersections_are_closed_solid_boolean_results() -> None:
    data = load_report()["shaft_to_closed_base_exact_intersections"]
    assert data["shafts_total"] == 72
    assert data["positive_closed_solid_intersections"] == 32
    assert data["no_positive_intersection"] == 40
    assert data["boolean_errors"] == 0
    assert data["all_positive_intersections_closed_manifold"] is True
    summary = data["positive_intersection_volume_summary_mm3"]
    assert summary["minimum"] == pytest.approx(95.2332901350, abs=1e-6)
    assert summary["median"] == pytest.approx(213.8355239140, abs=1e-6)
    assert summary["maximum"] == pytest.approx(217.7984808304, abs=1e-6)
    assert summary["total"] == pytest.approx(5835.3097084170, abs=1e-6)
    assert len(data["records"]) == 72
    for row in data["records"]:
        assert row["result"]["classification"] in {"POSITIVE_CLOSED_SOLID_INTERSECTION", "NO_POSITIVE_INTERSECTION"}
        if row["result"]["classification"] == "POSITIVE_CLOSED_SOLID_INTERSECTION":
            assert row["result"]["closed_manifold"] is True
            assert row["result"]["intersection_volume_mm3"] > 0


def test_rejected_seat_v1_has_40_exact_closed_solid_intersections() -> None:
    data = load_report()["rejected_v1_seat_to_closed_base_exact_intersections"]
    assert data["seat_pads_total"] == 144
    assert data["positive_closed_solid_intersections"] == 40
    assert data["no_positive_intersection"] == 104
    assert data["boolean_errors"] == 0
    assert data["all_positive_intersections_closed_manifold"] is True
    summary = data["positive_intersection_volume_summary_mm3"]
    assert summary["minimum"] == pytest.approx(0.038908842964, abs=1e-8)
    assert summary["median"] == pytest.approx(99.7301337059, abs=1e-6)
    assert summary["maximum"] == pytest.approx(111.6434461403, abs=1e-6)
    assert summary["total"] == pytest.approx(3121.5340638707, abs=1e-6)
    assert len(data["records"]) == 144
    for row in data["records"]:
        if row["result"]["classification"] == "POSITIVE_CLOSED_SOLID_INTERSECTION":
            assert row["result"]["closed_manifold"] is True
            assert row["result"]["intersection_volume_mm3"] > 0


def test_no_retainer_or_vehicle_clearance_release_is_authorized() -> None:
    data = load_report()
    assert data["decision"]["base_mesh_topology_repaired_without_geometry_change"] is True
    assert data["decision"]["all_16_selected_base_members_are_closed_solids"] is True
    assert data["decision"]["through_pin_global_clearance_proven"] is False
    assert data["decision"]["prior_coaxial_seat_candidate_released"] is False
    assert all(value is False for key, value in data["authorizations"].items() if key != "base_geometry_topology_repaired" and key != "base_geometry_position_or_dimensions_changed")


@pytest.mark.parametrize("task_id", ["ROB-02", "MOB-01"])
def test_project_gates_remain_blocked(task_id: str) -> None:
    row = task_row(task_id)
    assert row["statut"] == "BLOCKED"
    assert "compact-v2-mecanum-closed-base-solids-screen-v1.md" in row["preuves_et_limites"]
