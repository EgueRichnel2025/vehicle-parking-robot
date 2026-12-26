import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1_validation.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_study_v1.blend"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_yaw_bearing_cartridge_study_v1/yaw_bearing_cartridge.png"


def build_report():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def test_rotary_study_is_separate_and_source_hashes_match():
    data = build_report()
    assert data["study"] == "compact_v2_mecanum_yaw_bearing_cartridge_study_v1"
    assert data["status"] == "TWO_ROW_ROTARY_CARTRIDGE_GEOMETRY_STUDY_ONLY_NOT_RELEASED"
    assert SCENE.is_file() and RENDER.is_file()
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == data["output_scene_sha256"]
    assert hashlib.sha256((ROOT / data["source_scene"]).read_bytes()).hexdigest() == data["source_scene_sha256"]
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == validation_report()["source_scene_sha256"]


def test_eight_modules_have_separate_fixed_and_rotating_components():
    data = build_report()
    assert data["system"]["robots"] == 2
    assert data["system"]["yaw_modules"] == 8
    assert data["system"]["fixed_component_count"] == 40
    assert data["system"]["rotating_component_count"] == 64
    assert all(len(module["fixed_components"]) == 5 for module in data["system"]["modules"])
    assert all(len(module["rotor_components"]) == 8 for module in data["system"]["modules"])


def test_cartridge_has_two_spaced_bearing_rows_and_screw_clearance():
    arch = build_report()["architecture"]
    assert arch["bearing_housing_od_id_height_mm"] == [18.0, 16.2, 14.0]
    assert arch["outer_race_od_id_width_mm"] == [16.0, 14.0, 4.0]
    assert arch["bearing_row_center_spacing_mm"] == 10.0
    assert arch["inner_race_od_id_width_mm"] == [11.5, 10.2, 4.0]
    assert arch["spindle_diameter_length_mm"] == [10.0, 33.0]
    assert arch["spindle_passage_diameter_mm"] == 12.4
    assert arch["housing_to_lead_screw_clearance_at_14.4mm_bridge_bore_mm"] > 2.2


def test_independent_reopened_validation_passes_topology_exact_interfaces_and_sweep():
    data = validation_report()
    assert data["status"] == "REOPENED_TWO_ROW_YAW_CARTRIDGE_GEOMETRY_SCREEN_PASSED_STUDY_ONLY"
    assert data["all_checks_passed"] is True
    assert all(data["checks"].values())
    assert len(data["exact_interface_pairs"]) == 144
    assert all(pair["clear"] for pair in data["exact_interface_pairs"])
    dynamic = data["dynamic_summary"]
    assert dynamic["sampled_frames"] == 181
    assert dynamic["mecanum_drive_meshes"] == 176
    assert dynamic["new_part_drive_aabb_pairs_all_frames"] == 0
    assert dynamic["new_part_underbody_aabb_pairs_all_frames"] == 0
    assert dynamic["minimum_new_part_drive_aabb_gap_mm"] > 0.0
    assert dynamic["minimum_new_part_underbody_aabb_gap_mm"] >= 3.0


def test_all_mechanical_approval_gates_remain_closed():
    build = build_report()
    validation = validation_report()
    assert all(value is False for value in build["authorizations"].values())
    assert all(value is False for value in validation["authorizations"].values())
    limits = " ".join(build["limitations"] + validation["limitations"]).lower()
    assert "catalogue bearing" in limits
    assert "axial" in limits
    assert "fea" in limits
    assert "beam section" in limits
    assert RENDER.stat().st_size > 10000
