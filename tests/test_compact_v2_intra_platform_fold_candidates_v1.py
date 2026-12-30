# SPDX-License-Identifier: Apache-2.0
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_intra_platform_fold_candidates_v1.json"
EXPECTED_ANGLES = [30.0, 45.0, 60.0, 75.0, 90.0]


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_candidate_study_covers_the_expected_angle_family_and_all_241_frames():
    report = load_report()
    assert report["schema_version"] == "1.0"
    assert report["status"] == "FOLD_ANGLE_CANDIDATES_SCREENED"
    assert report["candidate_angles_deg"] == EXPECTED_ANGLES
    assert [row["stow_fold_angle_deg"] for row in report["candidates"]] == EXPECTED_ANGLES
    for candidate in report["candidates"]:
        coverage = candidate["coverage"]
        assert coverage["integer_frames_sampled"] == [1, 241]
        assert coverage["integer_frame_count"] == 241
        assert coverage["moving_meshes"] == 168
        assert coverage["cross_module_pairs_per_frame"] == 12_348
        assert candidate["all_checks_passed"]
        assert all(candidate["checks"].values())


def test_baseline_and_candidate_intersection_counts_are_reconciled():
    report = load_report()
    assert report["baseline"] == {
        "unique_surface_intersection_pairs": 190,
        "surface_intersection_pair_frame_events": 6462,
        "frames_with_surface_intersections": 119,
    }
    by_angle = {row["stow_fold_angle_deg"]: row["coverage"] for row in report["candidates"]}
    assert (by_angle[30.0]["unique_surface_intersection_pairs"],
            by_angle[30.0]["surface_intersection_pair_frame_events"]) == (113, 3320)
    assert (by_angle[45.0]["unique_surface_intersection_pairs"],
            by_angle[45.0]["surface_intersection_pair_frame_events"]) == (103, 2706)
    assert (by_angle[60.0]["unique_surface_intersection_pairs"],
            by_angle[60.0]["surface_intersection_pair_frame_events"]) == (89, 3286)
    assert (by_angle[75.0]["unique_surface_intersection_pairs"],
            by_angle[75.0]["surface_intersection_pair_frame_events"]) == (11, 831)
    assert (by_angle[90.0]["unique_surface_intersection_pairs"],
            by_angle[90.0]["surface_intersection_pair_frame_events"]) == (0, 0)


def test_contact_mesh_origin_shift_is_reported_and_zero_at_deployed_yaw():
    report = load_report()
    maxima = []
    for candidate in report["candidates"]:
        shifts = candidate["contact_mesh_origin_shift_vs_baseline"]
        assert shifts["1"]["contact_mesh_count"] == 32
        assert shifts["51"]["maximum_origin_shift_mm"] == 0.0
        assert shifts["121"]["maximum_origin_shift_mm"] == 0.0
        maxima.append(shifts["1"]["maximum_origin_shift_mm"])
    assert maxima == sorted(maxima)
    assert maxima[0] > 800.0
    assert maxima[-1] > 2200.0


def test_candidate_screen_is_not_a_mechanical_release_or_static_clearance_claim():
    report = load_report()
    assert report["engineering_release"] == "NOT_RELEASED"
    assert report["authorizations"]["production_scene_modified"] is False
    assert not report["authorizations"]["loaded_motion_authorized"]
    assert not report["authorizations"]["vehicle_lifting_authorized"]
    assert not report["authorizations"]["structural_design_approved"]
    assert not report["authorizations"]["manufacturing_release_authorized"]
    assert any("static" in item.lower() for item in report["limitations"])
    assert any("wheel-contact" in item.lower() for item in report["limitations"])
    assert all(row["engineering_release"] == "NOT_RELEASED" for row in report["candidates"])


def test_report_source_hashes_match_the_exact_inputs():
    report = load_report()
    for key in ("scene", "builder_report", "builder_source", "baseline_collision_report",
                "baseline_audit_core", "candidate_controller"):
        item = report["source_files"][key]
        path = ROOT / item["path"]
        assert path.is_file(), item["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"], key
