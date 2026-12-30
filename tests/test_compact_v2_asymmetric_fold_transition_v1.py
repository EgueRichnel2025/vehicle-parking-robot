# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_asymmetric_fold_transition_v1.json"
EXPECTED_OVERRIDES = {
    "Front/sx+1/sy+1",
    "Rear/sx+1/sy+1",
    "Rear/sx+1/sy-1",
}


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_asymmetric_candidate_covers_eight_modules_and_the_full_integer_frame_sweep():
    report = load_report()
    coverage = report["coverage"]
    assert report["schema_version"] == "1.0"
    assert coverage["modules"] == 8
    assert coverage["moving_meshes"]["moving_module_meshes"] == 168
    assert set(coverage["moving_meshes_per_module"].values()) == {21}
    assert coverage["cross_module_pairs_per_frame"] == 12_348
    assert coverage["integer_frames_sampled"] == [1, 241]
    assert coverage["integer_frame_count"] == 241


def test_asymmetric_fold_bias_removes_sampled_inter_module_surface_intersections():
    report = load_report()
    coverage = report["coverage"]
    assert report["status"] == "NO_INTERMODULE_SURFACE_INTERSECTIONS_DETECTED_AT_SAMPLED_FRAMES"
    assert coverage["unique_surface_intersection_pairs"] == 0
    assert coverage["surface_intersection_pair_frame_events"] == 0
    assert coverage["frames_with_surface_intersections"] == 0
    assert report["surface_intersection_pairs"] == []
    assert coverage["aabb_candidate_pair_frames"] == 342
    assert coverage["bvh_surface_pair_frame_tests"] == 342
    assert coverage["aabb_candidate_pair_frames"] == coverage["bvh_surface_pair_frame_tests"]
    assert report["all_checks_passed"]
    assert all(report["checks"].values())


def test_candidate_changes_only_three_fold_biases_and_preserves_the_deployed_v6_endpoint():
    report = load_report()
    candidate = report["candidate"]
    biases = candidate["fold_bias_by_module"]
    assert candidate["base_fold_bias_deg"] == 75.0
    assert candidate["override_fold_bias_deg"] == 90.0
    assert set(candidate["override_modules"]) == EXPECTED_OVERRIDES
    assert set(k for k, value in biases.items() if value == 90.0) == EXPECTED_OVERRIDES
    assert len(biases) == 8
    assert set(value for value in biases.values()) == {75.0, 90.0}
    shift = report["pad_origin_displacement_vs_zero_fold_bias"]
    assert shift["by_frame_markers"]["61"]["maximum_origin_shift_mm"] == 0.0
    assert shift["by_frame_markers"]["121"]["maximum_origin_shift_mm"] == 0.0
    assert shift["deployed_frame_121_maximum_shift_mm"] == 0.0
    assert shift["by_frame_markers"]["121"]["contact_mesh_count"] == 32


def test_stowed_pad_displacement_is_recorded_as_a_remaining_packaging_problem():
    report = load_report()
    shift = report["pad_origin_displacement_vs_zero_fold_bias"]
    stowed = shift["by_frame_markers"]["1"]
    assert stowed["contact_mesh_count"] == 32
    assert stowed["maximum_origin_shift_mm"] == 2154.000831
    assert stowed["mean_origin_shift_mm"] == 1085.744061
    detail = shift["stowed_detail"]
    assert len(detail["at_stow_frame_1"]) == 32
    assert len(detail["by_module_at_stow_frame_1"]) == 8
    assert all(row["contact_mesh_count"] == 4
               for row in detail["by_module_at_stow_frame_1"].values())


def test_report_hashes_all_inputs_and_the_candidate_controller():
    report = load_report()
    for key in (
        "scene", "builder_report", "builder_source", "baseline_collision_report",
        "fold_candidate_report", "baseline_audit_core", "candidate_controller",
    ):
        item = report["source_files"][key]
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key


def test_candidate_is_not_a_clearance_proof_or_mechanical_release():
    report = load_report()
    assert report["engineering_release"] == "NOT_RELEASED"
    assert report["authorizations"]["production_scene_modified"] is False
    assert not report["authorizations"]["loaded_motion_authorized"]
    assert not report["authorizations"]["vehicle_lifting_authorized"]
    assert not report["authorizations"]["structural_design_approved"]
    assert not report["authorizations"]["manufacturing_release_authorized"]
    limitations = " ".join(report["limitations"]).lower()
    assert "integer frames" in limitations and "continuous" in limitations
    assert "static chassis" in limitations
    assert "positive clearance is not certified" in limitations
    assert "not a compact-stow solution" in limitations
