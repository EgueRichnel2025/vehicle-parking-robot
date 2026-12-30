# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_fold_bias_optimization_mixed_72_5_75_85_v1.json"
UNDERBODY = ROOT / "cad/reports/vehicle/compact_v2_fold_bias_optimization_mixed_72_5_75_85_underbody_v1.json"
EXPECTED = {
    "Front/sx+1/sy+1": 72.5,
    "Front/sx+1/sy-1": 75.0,
    "Front/sx-1/sy+1": 85.0,
    "Front/sx-1/sy-1": 75.0,
    "Rear/sx+1/sy+1": 85.0,
    "Rear/sx+1/sy-1": 85.0,
    "Rear/sx-1/sy+1": 72.5,
    "Rear/sx-1/sy-1": 72.5,
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_candidate_bias_map_and_pose_law_are_complete():
    report = load(REPORT)
    candidate = report["candidate"]
    assert candidate["bias_by_module"] == EXPECTED
    assert candidate["base_bias_deg"] == 72.5
    assert candidate["intermediate_bias_deg"] == 75.0
    assert candidate["override_bias_deg"] == 85.0
    assert len(candidate["bias_by_module"]) == 8
    assert "returns to zero" in candidate["pose_law"]


def test_intermodule_screen_covers_all_integer_frames_without_surface_hits():
    inter = load(REPORT)["intermodule"]
    coverage = inter["coverage"]
    assert inter["all_checks_passed"]
    assert inter["status"] == "NO_INTERMODULE_SURFACE_INTERSECTIONS_DETECTED_AT_SAMPLED_FRAMES"
    assert coverage["modules"] == 8
    assert coverage["moving_meshes"]["moving_module_meshes"] == 168
    assert coverage["cross_module_pairs_per_frame"] == 12_348
    assert coverage["integer_frame_count"] == 241
    assert coverage["integer_frames_sampled"] == [1, 241]
    assert coverage["aabb_candidate_pair_frames"] == 342
    assert coverage["bvh_surface_pair_frame_tests"] == 342
    assert coverage["unique_surface_intersection_pairs"] == 0
    assert coverage["surface_intersection_pair_frame_events"] == 0
    assert coverage["frames_with_surface_intersections"] == 0
    assert coverage["nearest_cross_module_aabb_pair"]["gap_mm"] == 0.0


def test_underbody_proxy_interval_screen_passes_with_documented_low_bound():
    report = load(REPORT)
    audit = load(UNDERBODY)
    summary = audit["summary"]
    assert report["underbody"]["all_checks_passed"]
    assert report["underbody"]["clearance_screen_passes"]
    assert audit["all_checks_passed"] and audit["clearance_screen_passes"]
    assert summary["unique_robot_underbody_pairs"] == 12_900
    assert summary["insertion_phase_pair_evaluations"] == 12_900
    assert summary["deployment_intervals"] == 2_400
    assert summary["deployment_interval_pair_evaluations"] == 11_520_000
    assert summary["exact_mesh_bvh_total_refinements"] == 10_355
    assert summary["unresolved_nonpositive_pair_count"] == 0
    assert summary["minimum_swept_clearance_lower_bound_mm"] == 1.002136
    assert audit["underbody_inventory"]["component_count"] == 25


def test_pad_registration_and_stage2_follow_are_preserved():
    report = load(REPORT)
    pads = report["pad_origin_displacement_vs_zero_fold"]
    assert pads["by_frame_markers"]["1"]["contact_mesh_count"] == 32
    assert pads["by_frame_markers"]["1"]["maximum_origin_shift_mm"] == 1915.500267
    assert pads["by_frame_markers"]["1"]["mean_origin_shift_mm"] == 1052.084899
    assert pads["by_frame_markers"]["121"]["maximum_origin_shift_mm"] == 0.0
    assert pads["by_frame_markers"]["121"]["mean_origin_shift_mm"] == 0.0
    audit = load(UNDERBODY)
    assert audit["contact_shoe_follow"]["stage2_parented_mesh_count"] == 32
    assert audit["contact_shoe_follow"]["parent_mismatches"] == []
    assert audit["asymmetric_fold_candidate"]["path_handler_last_callback_mesh_count"] == 24


def test_source_hashes_and_combined_integrity_checks_match():
    report = load(REPORT)
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    for data in (report, load(UNDERBODY)):
        for key, item in data["source_files"].items():
            path = ROOT / item["path"]
            assert path.is_file(), (key, item["path"])
            assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key


def test_candidate_is_not_a_mechanical_or_vehicle_lifting_release():
    report = load(REPORT)
    assert report["engineering_release"] == "NOT_RELEASED"
    assert report["authorizations"]["production_scene_modified"] is False
    for key in ("loaded_motion_authorized", "vehicle_lifting_authorized",
                "structural_design_approved", "manufacturing_release_authorized"):
        assert report["authorizations"][key] is False
    limitations = " ".join(report["limitations"]).lower()
    assert "estimated proxies" in limitations
    assert "integer frames" in limitations
    assert "positive minimum intermodule surface clearance" in limitations
    assert "not a compact" in limitations
    audit = load(UNDERBODY)
    assert audit["engineering_release"]["status"] == "NOT_RELEASED"
    assert audit["screen_assessment"]["minimum_lower_bound_is_acceptable_design_margin"] is False
