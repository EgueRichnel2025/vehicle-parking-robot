# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_intermodule_self_collision_v1.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_inter_module_audit_covers_eight_modules_and_241_integer_frames():
    report = load_report()
    coverage = report["coverage"]
    meshes = coverage["moving_meshes"]
    assert report["schema_version"] == "1.0"
    assert coverage["modules"] == 8
    assert meshes["rotor_descendant_meshes"] == 120
    assert meshes["yoke_descendant_meshes"] == 48
    assert meshes["moving_module_meshes"] == 168
    assert set(coverage["moving_meshes_per_module"].values()) == {21}
    assert coverage["cross_module_pairs_per_frame"] == 12_348
    assert coverage["integer_frames_sampled"] == [1, 241]
    assert coverage["integer_frame_count"] == 241
    assert len(report["module_pair_nearest_bounds"]) == 28


def test_every_aabb_candidate_received_an_exact_bvh_surface_test():
    report = load_report()
    coverage = report["coverage"]
    assert coverage["aabb_candidate_pair_frames"] == 10_012
    assert coverage["bvh_surface_pair_frame_tests"] == 10_012
    assert coverage["aabb_candidate_pair_frames"] == coverage["bvh_surface_pair_frame_tests"]


def test_detected_intersections_are_explicit_and_include_the_stowed_pose():
    report = load_report()
    coverage = report["coverage"]
    assert report["status"] == "INTERMODULE_SURFACE_INTERSECTION_CANDIDATES_DETECTED"
    assert coverage["unique_surface_intersection_pairs"] == 190
    assert coverage["surface_intersection_pair_frame_events"] == 6_462
    assert coverage["frames_with_surface_intersections"] == 119
    assert any(1 in row["sampled_frames"] for row in report["surface_intersection_pairs"])
    assert report["all_checks_passed"]
    assert all(report["checks"].values())


def test_report_hashes_the_scene_and_builder_inputs():
    report = load_report()
    for key in ("scene", "builder_report", "builder_source"):
        item = report["source_files"][key]
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key


def test_self_collision_screen_does_not_claim_continuous_or_physical_release():
    report = load_report()
    assert report["engineering_release"] == "NOT_RELEASED"
    assert "same-frame" in report["scope"].lower()
    assert len(report["limitations"]) >= 5
    assert any("integer frames" in item and "continuous" in item for item in report["limitations"])
    assert not report["authorizations"]["loaded_motion_authorized"]
    assert not report["authorizations"]["vehicle_lifting_authorized"]
    assert not report["authorizations"]["manufacturing_release_authorized"]
