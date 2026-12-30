# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGGREGATE = ROOT / "cad/reports/vehicle/compact_v2_static_obstacle_fold_candidates_v1.json"
CONTROLLER = ROOT / "cad/vehicle/tools/audit_dual_platform_underbody_fold_candidates_v1.py"
ANGLES = [30.0, 45.0, 75.0, 90.0]
EXPECTED = {
    30.0: {"minimum_mm": 0.105049, "intermodule_pairs": 113, "intermodule_events": 3320, "pad_shift_mm": 838.423754, "refinements": 9835},
    45.0: {"minimum_mm": 1.000017, "intermodule_pairs": 103, "intermodule_events": 2706, "pad_shift_mm": 1239.672427, "refinements": 9920},
    75.0: {"minimum_mm": 1.014345, "intermodule_pairs": 11, "intermodule_events": 831, "pad_shift_mm": 1972.033898, "refinements": 10390},
    90.0: {"minimum_mm": 1.030010, "intermodule_pairs": 0, "intermodule_events": 0, "pad_shift_mm": 2290.615718, "refinements": 9627},
}


def load_aggregate():
    return json.loads(AGGREGATE.read_text(encoding="utf-8"))


def load_candidate(angle: float):
    return json.loads((ROOT / f"cad/reports/vehicle/dual_platform_underbody_fold_candidate_{int(angle):02d}deg_v1.json").read_text(encoding="utf-8"))


def test_aggregate_covers_all_selected_angles_and_passes_integrity_checks():
    report = load_aggregate()
    assert report["schema_version"] == "1.0"
    assert report["status"] == "STATIC_OBSTACLE_FOLD_CANDIDATES_SCREENED"
    assert report["candidate_angles_deg"] == ANGLES
    assert [row["fold_angle_deg"] for row in report["candidates"]] == ANGLES
    assert all(report["checks"].values())
    assert all(row["all_checks_passed"] for row in report["candidates"])
    assert all(row["engineering_release_status"] == "NOT_RELEASED" for row in report["candidates"])


def test_each_candidate_replays_the_full_v3_interval_screen():
    report = load_aggregate()
    for row in report["candidates"]:
        assert row["underbody_component_count"] == 25
        assert row["robot_mesh_count"] == 516
        assert row["unique_robot_underbody_pairs"] == 12_900
        assert row["insertion_phase_pair_evaluations"] == 12_900
        assert row["deployment_intervals"] == 2_400
        assert row["deployment_interval_pair_evaluations"] == 11_520_000
        assert row["unresolved_nonpositive_pair_count"] == 0
        assert row["clearance_screen_passes"]
        assert row["independent_path_mesh_count"] == 24
        assert row["candidate_path_mesh_count_per_frame_callback"] == 24
        assert row["frame_handler_callback_count"] > 0
        assert row["contact_shoe_stage2_parented_count"] == 32


def test_cross_constraint_results_match_the_four_candidate_reports():
    report = load_aggregate()
    for row in report["candidates"]:
        expected = EXPECTED[row["fold_angle_deg"]]
        assert row["minimum_swept_clearance_lower_bound_mm"] == expected["minimum_mm"]
        assert row["intermodule_unique_intersection_pairs"] == expected["intermodule_pairs"]
        assert row["intermodule_pair_frame_events"] == expected["intermodule_events"]
        assert row["contact_pad_origin_max_shift_stowed_mm"] == expected["pad_shift_mm"]
        assert row["exact_mesh_bvh_total_refinements"] == expected["refinements"]


def test_no_candidate_is_marked_as_a_mechanical_solution():
    report = load_aggregate()
    assert report["engineering_release"] == "NOT_RELEASED"
    assert not report["authorizations"]["loaded_motion_authorized"]
    assert not report["authorizations"]["vehicle_lifting_authorized"]
    assert not report["authorizations"]["structural_design_approved"]
    assert not report["authorizations"]["manufacturing_release_authorized"]
    assert report["authorizations"]["production_scene_modified"] is False
    # Even the zero-intersection 90-degree candidate displaces the pad origins
    # by over two metres and has no proof of wheel-target contact.
    ninety = next(row for row in report["candidates"] if row["fold_angle_deg"] == 90.0)
    assert ninety["intermodule_unique_intersection_pairs"] == 0
    assert ninety["contact_pad_origin_max_shift_stowed_mm"] > 2_000.0
    for angle in ANGLES:
        candidate = load_candidate(angle)
        assert candidate["engineering_release"]["status"] == "NOT_RELEASED"
        assert candidate["engineering_release"]["static_obstacle_candidate_validated"] is False
        assert not any(candidate["authorizations"].values())
        assert candidate["screen_assessment"]["minimum_lower_bound_is_acceptable_design_margin"] is False


def test_source_hashes_match_and_underbody_proxy_scope_is_explicit():
    report = load_aggregate()
    for key in ("underbody_auditor_v3", "intra_platform_fold_candidates", "controller"):
        item = report["source_files"][key]
        path = ROOT / item["path"]
        assert path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
    assert "proxies" in " ".join(report["limitations"]).lower()
    assert "OEM CAD" in " ".join(report["limitations"])
    for angle in ANGLES:
        candidate = load_candidate(angle)
        controller = candidate["candidate_controller_source"]
        assert controller["path"] == "cad/vehicle/tools/audit_dual_platform_underbody_fold_candidates_v1.py"
        assert hashlib.sha256((ROOT / controller["path"]).read_bytes()).hexdigest() == controller["sha256"]
        for key in ("two_stage_scene", "two_stage_report", "underbody_components", "underbody_alignment"):
            source = candidate["source_files"][key]
            path = ROOT / source["path"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() == source["sha256"], (angle, key)
