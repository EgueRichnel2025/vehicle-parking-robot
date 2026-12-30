# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUTE = ROOT / "cad/reports/robot/compact_v2_staged_stow_route_candidate_v2.json"
INTERMODULE = ROOT / "cad/reports/robot/compact_v2_full_staged_stow_transition_v1.json"
UNDERBODY = ROOT / "cad/reports/vehicle/compact_v2_stow_transition_underbody_v1.json"
LOW_ANGLE = ROOT / "cad/reports/robot/compact_v2_low_angle_stow_pack_v1.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def assert_source_hashes(data):
    for key, item in data["source_files"].items():
        path = ROOT / item["path"]
        assert path.is_file(), (key, item["path"])
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == item["sha256"], key


def test_staged_route_has_four_complete_module_pairs():
    report = load(ROUTE)
    assert report["status"] == "STAGED_STOW_ROUTES_EDGE_CHECKED_V2"
    pairs = {row["pair"]: row for row in report["pair_paths"]}
    assert set(pairs) == {"Front sy-1", "Front sy+1", "Rear sy+1", "Rear sy-1"}
    assert all(row["path"] for row in pairs.values())
    assert len(pairs["Front sy-1"]["path"]) == 47
    assert len(pairs["Front sy+1"]["path"]) == 82
    assert report["route_validation"]["front_pair_edge_safe_search"]["edge_validation_step_deg"] == 0.5


def test_full_staged_transition_is_sampled_and_intermodule_clear():
    report = load(INTERMODULE)
    assert report["all_sampled_transitions_surface_clear"] is True
    assert report["sample_count"] == 1_065
    assert len(report["transition_samples"]) == 1_065
    assert all(row["surface_intersection_pairs"] == 0 for row in report["transition_samples"])
    assert all(row["bvh_tests"] == row["aabb_candidate_pairs"] for row in report["transition_samples"])
    assert [row["pair"] for row in report["segment_summaries"]] == [
        "Front sy-1", "Front sy+1", "Rear sy+1", "Rear sy-1"
    ]
    assert all(row["colliding_samples"] == 0 for row in report["segment_summaries"])


def test_final_map_and_v6_pad_displacement_improve_stow_pack():
    report = load(INTERMODULE)
    expected = {
        "Front/sx-1/sy-1": 60.0,
        "Front/sx-1/sy+1": 60.0,
        "Front/sx+1/sy-1": 0.0,
        "Front/sx+1/sy+1": 0.0,
        "Rear/sx-1/sy-1": 10.0,
        "Rear/sx-1/sy+1": 10.0,
        "Rear/sx+1/sy-1": 40.0,
        "Rear/sx+1/sy+1": 40.0,
    }
    assert report["final_bias_by_module"] == expected
    shift = report["final_pad_origin_shift_vs_zero_fold"]
    assert shift["count"] == 32
    assert shift["maximum_mm"] == 1_221.449915
    assert shift["mean_mm"] == 360.83458
    assert shift["maximum_mm"] < 1_915.500267
    assert shift["mean_mm"] < 1_052.084899


def test_underbody_transition_screen_replays_all_samples_and_pairs():
    report = load(UNDERBODY)
    assert report["status"] == "STOW_TRANSITION_UNDERBODY_PROXY_INTERVAL_SCREEN_PASSES"
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["clearance_screen_passes"]
    assert report["transition_sample_count"] == 1_065
    assert report["robot_mesh_count"] == 516
    assert report["underbody_component_count"] == 25
    assert report["unique_robot_underbody_pairs"] == 12_900
    assert report["affected_mesh_interval_evaluations"] == 479_250
    assert report["unresolved_nonpositive_pair_count"] == 0
    assert report["unresolved_transition_samples"] == []


def test_transition_specific_underbody_bound_is_positive_and_recorded_separately():
    report = load(UNDERBODY)
    transition_bounds = [
        row["minimum_proxy_lower_bound_mm"]
        for row in report["transition_sample_summaries"]
    ]
    assert len(transition_bounds) == 1_065
    assert min(transition_bounds) == 34.134867
    assert min(transition_bounds) > 0.0
    # The global minimum is at the starting endpoint, not during the transition.
    assert report["minimum_swept_clearance_lower_bound_mm"] == 16.000001
    assert report["minimum_pair"]["phase"] == "STOW_TRANSITION_START_SAFE_MAP"


def test_both_audits_keep_vehicle_lifting_and_release_unauthorized():
    inter = load(INTERMODULE)
    under = load(UNDERBODY)
    assert inter["engineering_release"] == "NOT_RELEASED"
    assert under["engineering_release"] == "NOT_RELEASED"
    assert under["screen_assessment"]["minimum_lower_bound_is_acceptable_design_margin"] is False
    assert "estimated proxies" in " ".join(under["limitations"]).lower()
    assert "continuous" in " ".join(under["limitations"]).lower()


def test_source_hashes_match_all_reported_inputs():
    assert_source_hashes(load(ROUTE))
    assert_source_hashes(load(ROUTE))
    assert_source_hashes(load(LOW_ANGLE))
    assert_source_hashes(load(INTERMODULE))
    assert_source_hashes(load(UNDERBODY))
