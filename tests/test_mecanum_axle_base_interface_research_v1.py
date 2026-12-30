"""Regression tests for the Compact V2 Mecanum axle/base interface research."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GEOMETRY = ROOT / "simulation/results/compact_v2_mecanum_axle_base_interference_geometry_v1.json"
SHIFT = ROOT / "simulation/results/compact_v2_mecanum_outboard_module_shift_screen_v1.json"
GLOBAL = ROOT / "simulation/results/compact_v2_mecanum_outboard_module_global_clearance_v1.json"
AUX = ROOT / "simulation/results/compact_v2_mecanum_auxiliary_shaft_base_intersections_v1.json"
REGISTER = ROOT / "docs/project/project-task-register-v1.csv"


def load(path: Path) -> dict:
    assert path.is_file(), f"Missing evidence report: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def task_row(task_id: str) -> dict[str, str]:
    with REGISTER.open("r", encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    matches = [row for row in rows if row["id"] == task_id]
    assert len(matches) == 1
    return matches[0]


def test_exact_pin_intersection_locations_reconcile_with_pr39() -> None:
    data = load(GEOMETRY)
    assert data["audit"] == "compact_v2_mecanum_axle_base_interference_geometry_v1"
    assert data["counts"]["shafts_audited"] == 72
    assert data["counts"]["positive_closed_solid_intersections"] == 32
    assert data["counts"]["no_positive_intersection"] == 40
    assert data["prior_exact_screen_matches"] is True
    assert data["prior_exact_volume_delta_mm3"] == pytest.approx(-0.006658729, abs=1e-9)
    assert data["positive_intersection_counts_by_base"] == {
        "Front_Compact_v2_Base_00": 8,
        "Front_Compact_v2_Base_03": 8,
        "Rear_Compact_v2_Base_00": 8,
        "Rear_Compact_v2_Base_03": 8,
    }
    assert data["positive_intersection_pin_indices_by_platform_wheel"] == {
        "Front | front_left": [0, 1, 5, 6],
        "Front | front_right": [0, 1, 5, 6],
        "Front | rear_left": [4, 5, 7, 8],
        "Front | rear_right": [4, 5, 7, 8],
        "Rear | front_left": [0, 1, 5, 6],
        "Rear | front_right": [0, 1, 5, 6],
        "Rear | rear_left": [4, 5, 7, 8],
        "Rear | rear_right": [4, 5, 7, 8],
    }
    positive = [r for r in data["records"] if r["classification"] == "POSITIVE_CLOSED_SOLID_INTERSECTION"]
    assert len(positive) == 32
    for row in positive:
        assert row["intersection_volume_mm3"] > 0
        assert row["intersection_bbox_world_mm"]["dimensions"][1] > 5.8
        assert row["intersection_axial_span_mm"] > 0


def test_outboard_shift_clears_only_the_matched_pin_and_rejected_seat_sites() -> None:
    data = load(SHIFT)
    assert data["source_scene_unchanged"] is True
    assert data["shift_definition"]["not_saved_to_blend"] is True
    assert data["shift_definition"]["shift_mm_per_side"] == pytest.approx(6.5)
    counts = data["counts"]
    assert counts["shafts_audited"] == 72
    assert counts["shaft_base_positive_intersections_after_shift"] == 0
    assert counts["shaft_base_boolean_errors"] == 0
    assert counts["seat_sites_audited"] == 144
    assert counts["seat_base_positive_intersections_after_shift"] == 0
    assert counts["seat_base_boolean_errors"] == 0
    assert len(data["root_records"]) == 8
    assert {abs(r["shift_mm"]) for r in data["root_records"]} == {6.5}
    assert data["decision"]["global_module_obstacle_screen_complete"] is False
    assert data["decision"]["wheel_track_and_contact_targets_revalidated"] is False


def test_whole_module_global_screen_finds_new_gearbox_interferences() -> None:
    data = load(GLOBAL)
    assert data["source_scene_unchanged"] is True
    assert data["moving_visible_meshes"] == 640
    assert data["static_visible_meshes"] == 106
    baseline = data["baseline_vs_static"]
    shifted = data["shifted_vs_static"]
    assert baseline["surface_overlap_pairs"] == 40
    assert shifted["surface_overlap_pairs"] == 16
    assert len(data["new_surface_overlap_pairs_vs_static"]) == 8
    assert all("GEARBOX_ENVELOPE" in r["moving_object"] for r in data["new_surface_overlap_pairs_vs_static"])
    assert len(data["removed_surface_overlap_pairs_vs_static"]) == 32
    assert len(data["new_cross_module_surface_overlap_pairs"]) == 0
    assert data["decision"]["full_module_surface_screen_has_no_new_pairs"] is False
    assert data["decision"]["wheel_track_or_contact_target_registration_revalidated"] is False


def test_continuous_output_shaft_path_rejects_whole_module_translation() -> None:
    data = load(AUX)
    assert data["source_scene_unchanged"] is True
    baseline = data["summaries"]["baseline"]
    shifted = data["summaries"]["after_shift"]
    assert baseline["CONTINUOUS_OUTPUT_SHAFT"]["positive_intersections"] == 8
    assert shifted["CONTINUOUS_OUTPUT_SHAFT"]["positive_intersections"] == 8
    assert baseline["CONTINUOUS_OUTPUT_SHAFT"]["total_intersection_volume_mm3"] == pytest.approx(115981.929107223, abs=1e-6)
    assert shifted["CONTINUOUS_OUTPUT_SHAFT"]["total_intersection_volume_mm3"] == pytest.approx(115981.929107223, abs=1e-6)
    assert baseline["GEARBOX_ENVELOPE"]["positive_intersections"] == 0
    assert shifted["GEARBOX_ENVELOPE"]["positive_intersections"] == 8
    assert shifted["GEARBOX_ENVELOPE"]["total_intersection_volume_mm3"] == pytest.approx(38760.059148935, abs=1e-6)
    assert data["decision"]["whole_module_outboard_shift_rejected"] is True
    assert data["decision"]["structural_or_manufacturing_release"] is False


@pytest.mark.parametrize("task_id", ["ROB-02", "MOB-01"])
def test_mechanical_mobility_gates_remain_blocked(task_id: str) -> None:
    row = task_row(task_id)
    assert row["statut"] == "BLOCKED"
    assert "compact-v2-mecanum-axle-base-interference-geometry-v1.md" in row["preuves_et_limites"]
    assert "compact-v2-mecanum-auxiliary-shaft-base-intersections-v1.md" in row["preuves_et_limites"]
