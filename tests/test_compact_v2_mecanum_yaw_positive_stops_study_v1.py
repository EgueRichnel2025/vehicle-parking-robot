import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_study_v1.blend"
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json"
SOURCE_BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-yaw-positive-stops-study-v1.md"


def read_build():
    return json.loads(BUILD.read_text(encoding="utf-8"))


def read_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_positive_stop_scene_and_source_provenance_match_build_reports():
    build = read_build()
    source = json.loads(SOURCE_BUILD.read_text(encoding="utf-8"))
    assert hashlib.sha256(SCENE.read_bytes()).hexdigest() == build["output_scene_sha256"]
    assert hashlib.sha256(SOURCE_SCENE.read_bytes()).hexdigest() == build["source_scene_sha256"]
    assert build["source_scene_sha256"] == source["output_scene_sha256"]
    report = read_report()
    assert report["scene_sha256"] == build["output_scene_sha256"]


def test_two_positive_stops_and_one_integral_flag_are_added_to_all_eight_modules():
    build = read_build()
    architecture = build["stop_architecture"]
    assert architecture["modules"] == 8
    assert architecture["fixed_stop_bosses_per_module"] == 2
    assert architecture["total_fixed_stop_bosses"] == 16
    assert architecture["integral_rotating_flags"] == 8
    assert len(architecture["module_positions"]) == 8
    assert architecture["fixed_stops_integrated_by_exact_boolean_union"] is True
    assert architecture["rotating_stop_flag_integrated_into_spindle_by_exact_boolean_union"] is True


def test_modified_stop_and_spindle_meshes_pass_independent_topology_checks():
    report = read_report()
    assert report["modified_bridge_count"] == 8
    assert report["modified_spindle_count"] == 8
    assert len(report["mesh_quality"]) == 16
    assert all(item["closed_manifold"] for item in report["mesh_quality"].values())
    assert all(item["single_component"] for item in report["mesh_quality"].values())
    assert all(item["positive_volume"] for item in report["mesh_quality"].values())


def test_every_integer_animation_frame_is_clear_of_both_stop_pads():
    sweep = read_report()["stop_sweep"]
    assert sweep["frame_count"] == 181
    assert sweep["stop_pad_pairs_screened"] == 2896
    assert sweep["aabb_candidates"] == sweep["exact_boolean_tests"] == 0
    assert sweep["exact_collision_count"] == 0
    assert math.isclose(sweep["minimum_positive_aabb_gap_mm"], 0.249982, abs_tol=1e-6)
    assert len(sweep["frame_summary"]) == 181
    assert all(row["collisions"] == 0 for row in sweep["frame_summary"])


def test_all_eight_start_and_end_stops_block_one_degree_of_prohibited_overtravel():
    overtravel = read_report()["overtravel_verification"]
    assert overtravel["prohibited_overtravel_test_deg"] == 1.0
    assert len(overtravel["per_module"]) == 8
    for row in overtravel["per_module"]:
        assert row["start_inboard_intersection_mm3"] <= 0.001
        assert row["start_overtravel_matching_stop_intersection_mm3"] > 0.001
        assert row["start_overtravel_opposite_stop_intersection_mm3"] <= 0.001
        assert row["end_inboard_intersection_mm3"] <= 0.001
        assert row["end_overtravel_matching_stop_intersection_mm3"] > 0.001
        assert row["end_overtravel_opposite_stop_intersection_mm3"] <= 0.001
        assert row["matching_start_stop_blocks"] is True
        assert row["matching_end_stop_blocks"] is True
    assert 0.8 < overtravel["representative_first_contact_start_overtravel_deg"] < 1.0
    assert 0.8 < overtravel["representative_first_contact_end_overtravel_deg"] < 1.0


def test_modified_bridge_and_spindle_envelopes_remain_clear_of_selected_vehicle_proxies():
    dynamic = read_report()["dynamic_clearance"]
    assert dynamic["sampled_frames"] == 181
    assert dynamic["modified_part_drive_aabb_overlap_count"] == 0
    assert dynamic["modified_part_underbody_aabb_overlap_count"] == 0
    assert math.isclose(dynamic["minimum_drive_aabb_gap_mm"], 7.823303, abs_tol=1e-6)
    assert math.isclose(dynamic["minimum_underbody_aabb_gap_mm"], 3.000005, abs_tol=1e-6)


def test_validation_passes_without_selecting_operating_range_or_releasing_mechanism():
    report = read_report()
    assert report["status"] == "POSITIVE_YAW_STOPS_PASS_SAVED_SCENE_GEOMETRY_SCREEN_STUDY_ONLY"
    assert report["all_checks_passed"] is True
    assert all(report["checks"].values())
    authorizations = report["authorizations"]
    assert authorizations["sampled_stop_hard_contact_demonstrated"] is True
    assert authorizations["operating_yaw_range_established"] is False
    assert authorizations["subframe_continuous_clearance_verified"] is False
    assert authorizations["impact_load_capacity_verified"] is False
    assert authorizations["spindle_torsional_capacity_verified"] is False
    assert authorizations["structural_design_approved"] is False
    assert authorizations["loaded_motion_authorized"] is False
    assert authorizations["vehicle_lifting_authorized"] is False
    assert authorizations["manufacturing_release_authorized"] is False


def test_documentation_keeps_the_yaw_range_as_a_scenario_not_a_requirement():
    content = DOC.read_text(encoding="utf-8")
    assert "not an established operating range" in content
    assert "0.911°" in content
    assert "0.908°" in content
    assert "stopping torque" in content
