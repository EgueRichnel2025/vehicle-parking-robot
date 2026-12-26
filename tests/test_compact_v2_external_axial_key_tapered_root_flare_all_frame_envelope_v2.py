import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json"
REPORT = ROOT / "cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_all_frame_envelope_v2.json"


def read():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_is_tied_to_the_current_sharp_flare_scene_and_builder():
    report = read()
    scene_hash = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    builder = json.loads(BUILD.read_text(encoding="utf-8"))
    assert scene_hash == builder["output_scene_sha256"]
    assert scene_hash == report["scene_sha256"]


def test_every_integer_frame_of_the_saved_telescope_animation_is_screened():
    report = read()
    assert report["frame_range"] == [1, 241]
    assert report["frame_count"] == 241
    assert [row["frame"] for row in report["frame_summary"]] == list(range(1, 242))
    assert all(row["pairs_screened"] == 256 for row in report["frame_summary"])
    assert report["clamp_component_count"] == 16
    assert report["telescope_stage_count"] == 16
    assert report["total_pairs_screened"] == 61_696
    assert sum(row["pairs_screened"] for row in report["frame_summary"]) == 61_696


def test_aabb_candidates_are_all_checked_with_exact_boolean_intersections():
    report = read()
    assert report["total_aabb_candidates"] == 377
    assert report["total_exact_tests"] == 377
    assert report["aabb_disjoint_pairs"] + report["total_aabb_candidates"] == report["total_pairs_screened"]
    assert sum(row["exact_tests"] for row in report["frame_summary"]) == report["total_exact_tests"]
    assert report["checks"]["every_aabb_candidate_received_exact_boolean_test"] is True


def test_no_exact_telescope_collision_is_reported_and_minimum_aabb_gap_is_positive():
    report = read()
    assert report["collision_count"] == 0
    assert report["collisions"] == []
    assert all(row["collisions"] == 0 for row in report["frame_summary"])
    assert report["global_minimum_positive_aabb_distance_mm"] is not None
    assert math.isclose(report["global_minimum_positive_aabb_distance_mm"], 1.199991, abs_tol=1e-6)
    assert report["all_checks_passed"] is True
    assert all(report["checks"].values())


def test_report_keeps_subframe_yaw_and_structural_release_out_of_scope():
    report = read()
    authorizations = report["authorizations"]
    assert authorizations["all_integer_animation_frames_screened"] is True
    assert authorizations["subframe_continuous_collision_detection_verified"] is False
    assert authorizations["dynamic_yaw_verified"] is False
    assert authorizations["loaded_deflection_verified"] is False
    assert authorizations["structural_release"] is False
    assert authorizations["loaded_motion_authorized"] is False
    assert authorizations["vehicle_lifting_authorized"] is False
    assert any("sub-frame continuous collision detection is not performed" in item for item in report["limitations"])
