import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_rail_support_study_v1.blend"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_pivot_lift_arm_path_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_lift_arm_path_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_pivot_lift_arm_path_study_v1_validation.json"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_pivot_lift_arm_path_study_v1/pivot_lift_and_sidewall_pad.png"


def build_report():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_raised_arm_path_is_a_separate_alternative_scene():
    data = build_report()
    assert data["status"] == "ALTERNATIVE_ARM_PATH_SCENE_BUILT_PENDING_REOPEN_VALIDATION"
    assert data["inventory"] == {"robots": 2, "arms": 8, "animated_components_per_arm": 4, "new_arm_meshes": 32, "pivot_lift_datums": 8}
    assert SCENE.is_file() and SOURCE.is_file()
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == data["source_scene_sha256"]
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == data["output_scene_sha256"]


def test_revised_sequence_lifts_before_swing_and_lowers_pad_only_when_extended():
    data = build_report()
    poses = {item["frame"]: item for item in data["keyframes"]}
    assert poses[1]["pivot_lift_mm"] == 0.0
    assert poses[11]["pivot_lift_mm"] == 47.0
    assert poses[51]["theta_deg"] == 90.0 and poses[51]["pad_centre_z_mm"] == 113.0
    assert poses[96]["reach_mm"] == 584.0 and poses[96]["pad_centre_z_mm"] == 113.0
    assert poses[111]["pad_centre_z_mm"] == 80.0 and poses[111]["pad_height_mm"] == 40.0
    assert poses[176]["theta_deg"] == 0.0 and poses[176]["pivot_lift_mm"] == 47.0
    assert poses[181]["pivot_lift_mm"] == 0.0


def test_reopened_full_181_frame_sweep_has_no_drive_or_underbody_aabb_intersections():
    data = validation_report()
    assert data["status"] == "REOPENED_181_FRAME_AABB_SCREEN_PASSED_STUDY_ONLY"
    assert data["all_checks_passed"] is True
    assert data["inventory"]["sampled_frames"] == 181
    summary = data["summary"]
    assert summary["total_drive_aabb_pairs_over_all_frames"] == 0
    assert summary["total_underbody_aabb_pairs_over_all_frames"] == 0
    assert summary["minimum_drive_aabb_gap_mm"] >= 1.99
    assert summary["minimum_underbody_aabb_gap_mm"] >= 15.99


def test_pivot_stroke_is_47mm_for_all_eight_arm_datums():
    data = validation_report()
    assert len(data["pivot_strokes"]) == 8
    assert all(abs(item["stroke_mm"] - 47.0) < 0.02 for item in data["pivot_strokes"])


def test_clearance_variant_remains_unapproved_for_loaded_motion_or_fabrication():
    limitations = " ".join(build_report()["limitations"] + validation_report()["limitations"]).lower()
    assert "guide rods" in limitations or "guide" in limitations
    assert "actuator" in limitations
    assert all(value is False for value in build_report()["authorizations"].values())
    assert all(value is False for value in validation_report()["authorizations"].values())
    assert RENDER.is_file() and RENDER.stat().st_size > 10000
