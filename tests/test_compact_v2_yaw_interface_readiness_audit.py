import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/compact_v2_yaw_interface_readiness_audit_v1.json"
CSV = ROOT / "simulation/results/compact_v2_yaw_interface_readiness_audit_v1/yoke_beam_overlap_keyframes_v1.csv"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_audit_covers_all_eight_arm_yoke_pairs_at_nine_keyframes():
    data = report()
    assert data["status"] == "KINEMATIC_ROOT_OVERLAP_CONFIRMED_ROTARY_INTERFACE_MISSING"
    assert data["scope"]["robot_count"] == 2
    assert data["scope"]["arm_yoke_pairs"] == 8
    assert data["scope"]["sampled_frames"] == [1, 11, 51, 96, 111, 126, 166, 176, 181]
    assert data["scope"]["exact_boolean_pairs"] == 72
    assert CSV.is_file()
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 72
    assert all(row["positive_intersection"] == "True" for row in rows)


def test_root_intersection_is_positive_before_and_during_yaw():
    data = report()
    by_frame = {row["frame"]: row for row in data["measured_keyframe_summary"]}
    assert by_frame[11]["pairs_with_positive_exact_overlap"] == 8
    assert 923.9 <= by_frame[11]["mean_overlap_mm3"] <= 924.1
    assert by_frame[51]["pairs_with_positive_exact_overlap"] == 8
    assert 1637.9 <= by_frame[51]["mean_overlap_mm3"] <= 1638.1
    assert data["comparison"]["overlap_growth_factor"] > 1.7


def test_yaw_section_morph_is_recorded_and_joint_is_not_authorized():
    data = report()
    comparison = data["comparison"]
    assert comparison["frame_11_beam_width_mm"] == [41.999999, 41.999999]
    assert comparison["frame_51_beam_width_mm"] == [54.000001, 54.000001]
    assert comparison["frame_11_beam_height_mm"] == [10.0, 10.0]
    assert comparison["frame_51_beam_height_mm"] == [16.000001, 16.000001]
    assert all(value is False for value in data["authorizations"].values())
    interpretation = " ".join(data["interpretation"]).lower()
    assert "kinematic proxy" in interpretation
    assert "rotary bearing" in interpretation
    assert "retained structural joint" not in interpretation
