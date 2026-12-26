import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1_validation.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v1.blend"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v1/beam_root_fastener_interface.png"


def build_report():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_root_interface_study_artifacts_and_source_hash_are_reproducible():
    build = build_report()
    validation = validation_report()
    assert SCENE.is_file() and RENDER.is_file()
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == build["output_scene_sha256"]
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == validation["source_scene_sha256"]
    assert build["system"]["arms"] == 8
    assert build["system"]["constant_section_beams"] == 8
    assert build["system"]["root_adapter_pads"] == 8


def test_constant_beam_and_four_hole_interface_are_recorded():
    scenario = build_report()["design_scenario"]
    assert scenario["beam_length_width_height_mm"] == [146.0, 54.0, 16.0]
    assert scenario["fastener_clearance_hole_diameter_mm"] == 5.5
    assert scenario["fastener_pattern_pitch_x_y_mm"] == [32.0, 30.0]
    assert scenario["fastener_type_selected"] is False
    assert scenario["fastener_length_and_nut_stack_defined"] is False


def test_underbody_conflict_keeps_this_variant_blocked():
    data = validation_report()
    assert data["status"] == "BEAM_ROOT_INTERFACE_SCREEN_BLOCKED"
    assert data["all_checks_passed"] is False
    dynamic = data["dynamic_summary"]
    assert dynamic["sampled_frames"] == 181
    assert dynamic["drive_aabb_collision_pairs_all_frames"] == 0
    assert dynamic["underbody_aabb_collision_pairs_all_frames"] > 0
    assert dynamic["minimum_underbody_aabb_gap_mm"] == 0.0


def test_no_mechanical_release_gate_is_open():
    build = build_report()
    validation = validation_report()
    assert all(value is False for value in build["authorizations"].values())
    assert all(value is False for value in validation["authorizations"].values())
    assert RENDER.stat().st_size > 10000
