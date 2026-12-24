import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_arm_sweep_interference_v1/compact_v2_mecanum_arm_sweep_interference_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_arm_sweep_interference_v1/compact_v2_mecanum_arm_sweep_interference_pairs_v1.csv"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_original_low_arm_path_is_blocked_by_mecanum_drive_geometry():
    data = report()
    assert data["status"] == "BLOCKED_ARM_SWEEP_INTERSECTS_MECANUM_DRIVE"
    assert data["inventory"] == {"drive_component_meshes": 176, "animated_arm_meshes": 24, "sampled_frames": 181}


def test_full_sweep_finds_intermediate_overlaps_but_folded_ends_are_clear():
    summary = report()["summary"]
    assert summary["first_frame_with_aabb_overlap"] == 4
    assert summary["last_frame_with_aabb_overlap"] == 178
    assert summary["stowed_start_and_end_aabb_clear"] is True
    assert summary["maximum_aabb_candidate_pair_count_in_a_frame"] == 244
    assert summary["total_frame_pair_candidates"] == 18220


def test_exact_saved_pose_intersections_repeat_through_swing_and_deployed_states():
    data = report()
    summary = data["summary"]
    assert summary["exact_positive_pair_count_total"] == 360
    counts = summary["exact_positive_intersection_pair_counts_by_keyframe"]
    assert counts == {"1": 0, "31": 72, "76": 72, "91": 72, "106": 72, "151": 72, "181": 0}
    assert abs(summary["maximum_exact_intersection_mm3_by_keyframe"]["91"] - 5539.13433514336) < 1e-6


def test_previous_deployment_sweep_omission_and_missing_authorizations_are_recorded():
    data = report()
    assert "not against the robot's own wheel/drive assemblies" in data["interpretation"]
    assert all(value is False for value in data["authorizations"].values())
    assert CSV.is_file()
    rows = CSV.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 361
