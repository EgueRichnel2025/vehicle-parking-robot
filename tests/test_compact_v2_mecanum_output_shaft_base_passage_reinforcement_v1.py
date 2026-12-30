"""Regression checks for the geometry-only output-shaft passage screen."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_output_shaft_base_passage_reinforcement_v1_validation.json"
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_split_wheel_module_outboard_extension_candidate_v1.blend"
CANDIDATE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_base_passage_bottom_doubler_candidate_v1.blend"
THRESHOLD_MM3 = 1e-4


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def test_eight_baseline_shaft_intersections_are_removed_by_candidate():
    report = load_report()
    rows = report["shaft_base_pairs"]
    assert len(rows) == 8
    assert all(row["baseline_intersection_volume_mm3"] > THRESHOLD_MM3 for row in rows)
    assert all(row["baseline_intersection_classification"] == "POSITIVE_CLOSED_SOLID_INTERSECTION" for row in rows)
    assert all(row["baseline_intersection_closed_manifold"] is True for row in rows)
    assert all(row["candidate_intersection_volume_mm3"] <= THRESHOLD_MM3 for row in rows)
    assert len({row["shaft"] for row in rows}) == 8


def test_four_candidate_rails_reopen_as_single_component_closed_manifold_solids():
    report = load_report()
    rows = report["candidate_rails"]
    assert len(rows) == 4
    for row in rows:
        topology = row["candidate_topology"]
        assert topology["closed_manifold"] is True
        assert topology["connected_components"] == 1
        assert topology["nonmanifold_edges"] == 0
        assert topology["boundary_edges"] == 0
        assert all(item["intersection_volume_mm3"] <= THRESHOLD_MM3 for item in row["shaft_intersection_checks"])
        assert row["doubler_dimensions_mm"][0] == 50.0
        assert row["doubler_dimensions_mm"][2] == 6.0
        assert row["doubler_overlap_mm"] == 1.0
        assert row["doubler_projection_below_rail_mm"] == 5.0


def test_passage_and_doubler_geometry_are_documented_as_screening_only():
    report = load_report()
    geometry = report["geometry"]
    assert geometry["shaft_nominal_diameter_mm"] == 22.0
    assert geometry["bore_diameter_mm"] == 24.0
    assert geometry["nominal_radial_clearance_mm"] == 1.0
    assert 20.9 < geometry["notch_depth_below_original_top_mm"] < 21.1
    assert 20.9 < geometry["remaining_bottom_ligament_mm"] < 21.1
    assert 15.8 < geometry["top_opening_chord_width_mm"] < 16.0
    assert report["source_scene_unchanged"] is True
    assert report["decision"]["no_new_global_bvh_surface_overlap_object_pairs"] is True


def test_closed_bore_cap_alternative_is_rejected_for_thin_roof():
    report = load_report()
    rows = report["closed_bore_cap_alternative"]
    assert len(rows) == 4
    for row in rows:
        assert row["candidate_topology"]["closed_manifold"] is True
        assert row["candidate_topology"]["connected_components"] == 1
        assert row["roof_thickness_mm"] <= 0.51
        assert row["minimum_raised_arm_gap_mm"] <= 0.51
        assert row["raised_arm_exact_intersections"] == []
        assert row["decision"] == "REJECT_AS_STRUCTURAL_CONCEPT_SCREEN_ONLY_ROOF_TOO_THIN"
    assert report["decision"]["closed_bore_cap_retained"] is False


def test_reopened_candidate_validation_confirms_geometry_and_source_hashes():
    report = load_report()
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    assert SOURCE.is_file() and CANDIDATE.is_file()
    assert file_sha256(SOURCE) == report["source_scene_sha256_before"] == report["source_scene_sha256_after"]
    assert file_sha256(CANDIDATE) == report["candidate_scene_sha256"] == validation["candidate_scene_sha256"]
    assert validation["candidate_scene_reopened_in_blender"] is True
    assert validation["all_four_rails_single_component_closed_manifold"] is True
    assert validation["all_eight_shaft_intersections_removed"] is True
    assert validation["source_scene_unchanged"] is True


def test_no_structural_or_manufacturing_release_is_authorized():
    report = load_report()
    assert report["decision"]["ROB-02"] == "BLOCKED"
    assert report["decision"]["MOB-01"] == "BLOCKED"
    assert report["decision"]["structural_release"] is False
    assert report["decision"]["manufacturing_release"] is False
    assert report["decision"]["loaded_operation"] is False
