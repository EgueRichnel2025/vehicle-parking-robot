# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_fold_bias_optimization_v1.json"
UNDERBODY_REPORT = ROOT / "cad/reports/vehicle/compact_v2_fold_bias_optimization_underbody_v1.json"
EXPECTED_85 = {
    "Front/sx-1/sy+1",
    "Rear/sx+1/sy+1",
    "Rear/sx+1/sy-1",
}


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def load_underbody_report():
    return json.loads(UNDERBODY_REPORT.read_text(encoding="utf-8"))


def test_candidate_uses_the_selected_asymmetric_75_85_degree_fold_bias_map():
    report = load_report()
    candidate = report["candidate"]
    bias = candidate["bias_by_module"]
    assert candidate["base_bias_deg"] == 75.0
    assert candidate["override_bias_deg"] == 85.0
    assert set(candidate["override_modules"]) == EXPECTED_85
    assert set(k for k, value in bias.items() if value == 85.0) == EXPECTED_85
    assert len(bias) == 8
    assert set(bias.values()) == {75.0, 85.0}


def test_inter_module_bvh_screen_covers_all_modules_and_has_no_sampled_intersections():
    report = load_report()
    inter = report["intermodule"]
    coverage = inter["coverage"]
    assert inter["status"] == "NO_INTERMODULE_SURFACE_INTERSECTIONS_DETECTED_AT_SAMPLED_FRAMES"
    assert inter["all_checks_passed"]
    assert coverage["modules"] == 8
    assert coverage["moving_meshes"]["moving_module_meshes"] == 168
    assert set(coverage["moving_meshes_per_module"].values()) == {21}
    assert coverage["cross_module_pairs_per_frame"] == 12_348
    assert coverage["integer_frames_sampled"] == [1, 241]
    assert coverage["integer_frame_count"] == 241
    assert coverage["aabb_candidate_pair_frames"] == 342
    assert coverage["bvh_surface_pair_frame_tests"] == 342
    assert coverage["unique_surface_intersection_pairs"] == 0
    assert coverage["surface_intersection_pair_frame_events"] == 0
    assert coverage["frames_with_surface_intersections"] == 0
    assert inter["surface_intersection_pairs"] == []
    # Bounds still touch/overlap at this sampled pose: zero surface intersections
    # are not evidence of a positive minimum clearance.
    assert coverage["nearest_cross_module_aabb_pair"]["gap_mm"] == 0.0


def test_underbody_interval_screen_covers_all_proxy_pairs_and_passes():
    report = load_report()
    under = report["underbody"]
    audit = load_underbody_report()
    summary = audit["summary"]
    assert under["all_checks_passed"]
    assert under["clearance_screen_passes"]
    assert under["component_count"] == 25
    assert under["robot_mesh_count"] == 516
    assert audit["all_checks_passed"]
    assert audit["clearance_screen_passes"]
    assert summary["unique_robot_underbody_pairs"] == 12_900
    assert summary["insertion_phase_pair_evaluations"] == 12_900
    assert summary["deployment_intervals"] == 2_400
    assert summary["deployment_interval_pair_evaluations"] == 11_520_000
    assert summary["unresolved_nonpositive_pair_count"] == 0
    assert summary["exact_mesh_bvh_total_refinements"] == 10_378
    assert summary["minimum_swept_clearance_lower_bound_mm"] == 1.002136
    assert audit["underbody_inventory"]["component_count"] == 25


def test_underbody_audit_applies_bias_to_all_24_paths_and_keeps_all_32_pads_on_stage2():
    audit = load_underbody_report()
    candidate = audit["asymmetric_fold_candidate"]
    assert candidate["path_handler_callback_count"] > 0
    assert candidate["path_handler_last_callback_mesh_count"] == 24
    assert audit["robot_inventory"]["independently_animated_raised_path_meshes"] == 24
    assert audit["contact_shoe_follow"]["stage2_parented_mesh_count"] == 32
    assert audit["contact_shoe_follow"]["parent_mismatches"] == []
    assert candidate["source_scene_modified"] is False
    assert candidate["builder_source_modified"] is False
    assert candidate["bias_by_module"] == load_report()["candidate"]["bias_by_module"]


def test_v6_pad_origins_return_to_the_registered_deployed_endpoint_and_stow_shift_improves():
    report = load_report()
    pads = report["pad_origin_displacement_vs_zero_fold"]
    stowed = pads["by_frame_markers"]["1"]
    deployed = pads["by_frame_markers"]["121"]
    assert stowed["contact_mesh_count"] == 32
    assert stowed["maximum_origin_shift_mm"] == 1972.033898
    assert stowed["mean_origin_shift_mm"] == 1064.36199
    assert deployed["contact_mesh_count"] == 32
    assert deployed["maximum_origin_shift_mm"] == 0.0
    assert deployed["mean_origin_shift_mm"] == 0.0
    # Compared with the previous asymmetric 75/90 candidate from PR #19.
    assert stowed["maximum_origin_shift_mm"] < 2154.000831
    assert stowed["mean_origin_shift_mm"] < 1085.744061
    assert len(pads["stowed_by_module"]) == 8
    assert all(row["contact_mesh_count"] == 4 for row in pads["stowed_by_module"].values())


def test_combined_integrity_checks_and_source_hashes_match():
    report = load_report()
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["checks"]["source_scene_unchanged_after_both_audits"]
    for key, item in report["source_files"].items():
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key
    underbody = load_underbody_report()
    for key, item in underbody["source_files"].items():
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key


def test_fold_candidate_remains_a_proxy_screen_not_a_mechanical_release():
    report = load_report()
    assert report["engineering_release"] == "NOT_RELEASED"
    for key in ("loaded_motion_authorized", "vehicle_lifting_authorized",
                "structural_design_approved", "manufacturing_release_authorized"):
        assert report["authorizations"][key] is False
    assert report["authorizations"]["production_scene_modified"] is False
    limitations = " ".join(report["limitations"]).lower()
    assert "estimated proxies" in limitations
    assert "continuous" in limitations
    assert "positive minimum intermodule surface clearance" in limitations
    assert "not a compact" in limitations
    audit = load_underbody_report()
    assert audit["engineering_release"]["status"] == "NOT_RELEASED"
    assert audit["screen_assessment"]["minimum_lower_bound_is_acceptable_design_margin"] is False
