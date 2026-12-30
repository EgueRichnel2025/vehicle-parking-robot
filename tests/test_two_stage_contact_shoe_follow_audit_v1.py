# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/two_stage_contact_shoe_follow_audit_v1.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_v6_contact_meshes_are_parented_to_the_matching_stage2():
    report = load_report()
    assert report["coverage"]["modules"] == 8
    assert report["coverage"]["contact_meshes"] == 32
    assert report["coverage"]["meshes_per_module"] == 4
    assert len({row["object"] for row in report["parentage"]}) == 32
    assert all(row["stage2_parent"].startswith("TELESCOPE_STAGE2_INNER | ") for row in report["parentage"])


def test_stage1_and_stage2_follow_the_sequential_keyframe_schedule():
    report = load_report()
    expected = {1: (0.0, 0.0), 61: (96.0, 0.0), 121: (96.0, 286.0), 181: (96.0, 0.0), 241: (0.0, 0.0)}
    rows = {row["frame"]: row for row in report["frame_results"]}
    assert set(rows) == set(expected)
    for frame, (stage1, stage2) in expected.items():
        assert rows[frame]["expected_stage1_x_mm"] == stage1
        assert rows[frame]["expected_stage2_x_mm"] == stage2
        assert rows[frame]["max_stage1_position_error_mm"] <= 0.02
        assert rows[frame]["max_stage2_position_error_mm"] <= 0.02
        assert rows[frame]["passed"]


def test_contact_shoes_retract_286mm_and_return_to_the_original_datum_at_full_extension():
    report = load_report()
    assert report["coverage"]["retraction_offset_mm"] == 286.0
    assert report["coverage"]["keyframes_checked"] == [1, 61, 121, 181, 241]
    assert report["maximum_contact_transform_residual_m"] <= 1e-6
    assert report["maximum_stage_position_error_mm"] <= 0.02
    assert report["checks"]["full_extension_restores_original_wheel_side_datum"]
    assert report["checks"]["stowed_and_retracted_frames_hold_contact_meshes_back_by_286mm"]


def test_audit_does_not_promote_mechanical_or_physical_release():
    report = load_report()
    assert report["status"] == "TWO_STAGE_CONTACT_SHOE_FOLLOW_AUDIT_PASSES_KINEMATIC_TRANSFORMS"
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["engineering_release"] == "NOT_RELEASED"
    assert not report["authorizations"]["loaded_motion_authorized"]
    assert not report["authorizations"]["vehicle_lifting_authorized"]
    assert not report["authorizations"]["manufacturing_release_authorized"]
