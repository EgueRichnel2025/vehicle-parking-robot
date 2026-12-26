import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_study_v1.blend"
BUILD = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1.json"
VALIDATION = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_study_v1_validation.json"
RENDER = ROOT / "assets/renders/compact_v2_mecanum_yaw_positive_stops_variants_v1/positive_yaw_stops_6x3_deep_root_1p5.png"


def load():
    build = json.loads(BUILD.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION.read_text(encoding="utf-8"))
    return build, validation


def test_deep_root_scene_hash_and_independent_validation_are_current():
    build, validation = load()
    digest = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert build["output_scene_sha256"] == digest
    assert validation["scene_sha256"] == digest
    assert validation["all_checks_passed"] is True
    assert validation["status"] == "POSITIVE_YAW_STOPS_PASS_SAVED_SCENE_GEOMETRY_SCREEN_STUDY_ONLY"
    assert build["authorizations"]["variant_geometry_independently_validated"] is True


def test_deep_embed_preserves_stop_contact_face_datum_and_flag_section():
    build, validation = load()
    arch = build["stop_architecture"]
    root = validation["deep_root_geometry"]
    assert arch["flag_width_mm"] == 6.0
    assert arch["flag_thickness_mm"] == 3.0
    assert arch["fixed_stop_boss_dimensions_mm"] == [6.0, 8.0, 5.5]
    assert root["boss_lower_contact_datum_mm"] == -1.0
    assert root["boss_upper_datum_mm"] == 4.5
    assert root["vertical_embed_depth_into_bridge_mm"] == 1.5
    assert root["baseline_vertical_embed_depth_mm"] == 0.1
    assert root["embed_depth_increase_factor"] == 15.0
    assert root["stop_contact_face_lower_datum_preserved"] is True
    assert arch["stop_block_upper_z_datum_mm"] == 4.5
    assert arch["stop_feature_vertical_overlap_into_bridge_mm"] == 1.5
    assert arch["stop_boss_embed_depth_into_bridge_mm"] == 1.5
    assert arch["boss_exposed_height_below_bridge_mm"] == 4.0
    assert all(module["stop_boss_union_overlap_mm"] == 1.5 for module in arch["module_positions"])
    assert all(module["stop_boss_exposed_height_below_bridge_mm"] == 4.0 for module in arch["module_positions"])


def test_all_modules_keep_valid_meshes_stop_engagement_and_proxy_clearance():
    _, validation = load()
    assert validation["module_count"] == 8
    assert validation["modified_bridge_count"] == 8
    assert validation["modified_spindle_count"] == 8
    assert len(validation["mesh_quality"]) == 16
    assert all(
        item["closed_manifold"] and item["single_component"] and item["positive_volume"]
        for item in validation["mesh_quality"].values()
    )
    assert validation["stop_sweep"]["frame_count"] == 181
    assert validation["stop_sweep"]["stop_pad_pairs_screened"] == 2896
    assert validation["stop_sweep"]["exact_collision_count"] == 0
    assert all(row["matching_start_stop_blocks"] and row["matching_end_stop_blocks"]
               for row in validation["overtravel_verification"]["per_module"])
    assert validation["dynamic_clearance"]["modified_part_drive_aabb_overlap_count"] == 0
    assert validation["dynamic_clearance"]["modified_part_underbody_aabb_overlap_count"] == 0
    assert math.isclose(validation["dynamic_clearance"]["minimum_drive_aabb_gap_mm"], 7.823303, abs_tol=1e-6)
    assert math.isclose(validation["dynamic_clearance"]["minimum_underbody_aabb_gap_mm"], 3.000005, abs_tol=1e-6)


def test_deep_root_is_geometry_only_and_not_authorized_as_a_physical_joint():
    build, validation = load()
    for report in (build, validation):
        auth = report["authorizations"]
        assert auth["structural_design_approved"] is False
        assert auth["loaded_motion_authorized"] is False
        assert auth["vehicle_lifting_authorized"] is False
        assert auth["manufacturing_release_authorized"] is False
    assert validation["authorizations"]["boss_bridge_joint_structurally_qualified"] is False
    assert validation["authorizations"]["boss_root_capacity_verified"] is False
    assert RENDER.is_file() and RENDER.stat().st_size > 0
