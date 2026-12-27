import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAGS = ("r0p5", "r1p0", "r1p5")
RADIUS = {"r0p5": 0.5, "r1p0": 1.0, "r1p5": 1.5}
SCENE_DIR = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2"
REPORT_DIR = ROOT / "cad/reports/robot"
RENDER_DIR = ROOT / "assets/renders/compact_v2_mecanum_yaw_stop_root_fillet_variants_v1"
AGGREGATE = REPORT_DIR / "compact_v2_mecanum_yaw_stop_root_fillet_variants_v1.json"
DOC = ROOT / "docs/mechanical/compact-v2-mecanum-yaw-stop-root-fillet-v1.md"


def load(tag):
    build = json.loads((REPORT_DIR / f"compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_fillet_{tag}_study_v1.json").read_text(encoding="utf-8"))
    validation = json.loads((REPORT_DIR / f"compact_v2_mecanum_yaw_positive_stops_variant_6x3_deep_root_1p5_fillet_{tag}_study_v1_validation.json").read_text(encoding="utf-8"))
    return build, validation


def test_aggregate_compares_three_radii_and_passes_all_geometry_checks():
    report = json.loads(AGGREGATE.read_text(encoding="utf-8"))
    assert report["status"] == "YAW_STOP_ROOT_FILLET_RADIUS_COMPARISON_PASS_GEOMETRY_ONLY"
    assert report["all_checks_passed"] is True
    assert report["checks"]["all_three_radius_candidates_independently_validated"] is True
    assert report["checks"]["measured_bridge_volume_increment_increases_with_requested_fillet_radius"] is True
    assert report["checks"]["all_variants_keep_all_64_flat_contact_face_areas"] is True
    assert [row["radius_mm"] for row in report["variants"]] == [0.5, 1.0, 1.5]
    assert all(row["maximum_circle_fit_residual_mm"] <= 0.003 for row in report["variants"])


def test_saved_scene_hashes_and_independent_validation_reports_are_current():
    for tag in TAGS:
        build, validation = load(tag)
        scene = SCENE_DIR / f"compact_v2_platforms_mecanum_yaw_bearing_cartridge_positive_stops_variant_6x3_deep_root_1p5_fillet_{tag}_study_v1.blend"
        digest = hashlib.sha256(scene.read_bytes()).hexdigest()
        assert build["output_scene_sha256"] == digest
        assert validation["scene_sha256"] == digest
        assert build["source_scene_sha256"] == validation["source_deep_root_scene_sha256"]
        assert validation["all_checks_passed"] is True
        assert validation["status"] == "YAW_STOP_ROOT_FILLET_PASS_SAVED_SCENE_GEOMETRY_STUDY_ONLY"
        assert build["authorizations"]["root_fillet_geometry_independently_validated"] is True
        render = RENDER_DIR / f"yaw_stop_root_fillet_{tag}.png"
        assert render.is_file() and render.stat().st_size > 0


def test_requested_radii_are_distinct_and_not_auto_clamped():
    increments = []
    for tag in TAGS:
        build, validation = load(tag)
        study = build["root_fillet_study"]
        assert study["radius_mm"] == RADIUS[tag]
        assert study["use_clamp_overlap"] is False
        assert validation["fillet_geometry"]["requested_bevel_width_automatic_clamp_disabled"] is True
        assert validation["checks"]["requested_bevel_width_is_not_automatically_clamped"] is True
        assert validation["checks"]["root_fillet_adds_positive_volume_and_report_matches_saved_meshes"] is True
        increments.append(study["total_bridge_volume_increment_mm3"])
        assert math.isclose(increments[-1], validation["fillet_geometry"]["total_bridge_volume_increment_mm3"], abs_tol=1e-6)
    assert increments[0] < increments[1] < increments[2]


def test_all_root_edges_are_fillet_weighted_and_all_bridge_meshes_remain_closed():
    for tag in TAGS:
        build, validation = load(tag)
        study = build["root_fillet_study"]
        assert study["modules"] == 8
        assert study["total_bosses"] == 16
        assert study["total_weighted_root_edges"] == 92
        assert len(study["bridge_audits"]) == 8
        assert validation["fillet_geometry"]["weighted_root_edge_count"] == 92
        assert all(
            mesh["closed_manifold"] and mesh["single_component"] and mesh["positive_volume"]
            for mesh in validation["fillet_geometry"]["bridge_mesh_quality"].values()
        )


def test_all_64_flat_contact_faces_keep_the_nominal_dog_height_area():
    for tag in TAGS:
        _, validation = load(tag)
        geometry = validation["fillet_geometry"]
        assert geometry["contact_face_side_count"] == 64
        assert geometry["dog_vertical_band_yoke_local_mm"] == [-1.5, 1.5]
        assert geometry["boss_flat_contact_band_yoke_local_mm"] == [-1.0, 1.5]
        assert geometry["fillet_tangent_plane_yoke_local_mm"] == 3.0 - RADIUS[tag]
        assert geometry["fillet_tangent_plane_yoke_local_mm"] >= 1.5
        assert all(row["area_preserved"] for row in geometry["contact_face_area_audit"])
        assert all(math.isclose(row["flat_contact_face_area_mm2_in_dog_vertical_band"], row["expected_unfilleted_face_area_mm2"], abs_tol=0.02) for row in geometry["contact_face_area_audit"])


def test_motion_proxy_clearance_is_revalidated_for_each_filleted_scene():
    for tag in TAGS:
        _, validation = load(tag)
        base = validation["saved_scene_motion_and_clearance_validation"]
        assert base["all_checks_passed"] is True
        assert base["stop_sweep"]["frame_count"] == 181
        assert base["stop_sweep"]["stop_pad_pairs_screened"] == 2896
        assert base["stop_sweep"]["exact_collision_count"] == 0
        assert all(row["matching_start_stop_blocks"] and row["matching_end_stop_blocks"] for row in base["overtravel_verification"]["per_module"])
        assert base["dynamic_clearance"]["modified_part_drive_aabb_overlap_count"] == 0
        assert base["dynamic_clearance"]["modified_part_underbody_aabb_overlap_count"] == 0
        assert base["dynamic_clearance"]["minimum_drive_aabb_gap_mm"] > 7.0
        assert base["dynamic_clearance"]["minimum_underbody_aabb_gap_mm"] > 2.9


def test_fillet_study_does_not_claim_a_physical_joint_or_structural_capacity():
    for tag in TAGS:
        build, validation = load(tag)
        for report in (build, validation):
            auth = report["authorizations"]
            assert auth.get("boss_root_capacity_verified", auth.get("boss_root_structural_capacity_verified")) is False
            assert auth["physical_boss_bridge_joint_defined"] is False
            assert auth["structural_design_approved"] is False
            assert auth["loaded_motion_authorized"] is False
            assert auth["vehicle_lifting_authorized"] is False
            assert auth["manufacturing_release_authorized"] is False


def test_documentation_records_radius_study_clamp_and_remaining_limits():
    text = DOC.read_text(encoding="utf-8")
    for phrase in (
        "0.5 mm", "1.0 mm", "1.5 mm", "92 edge segments", "64 side faces",
        "0.499802–0.522383 mm", "0.999950–1.044395 mm", "1.499730–1.566781 mm",
        "24.514980 mm³", "100.976160 mm³", "233.757952 mm³",
        "use_clamp_overlap = False", "7.323295 mm", "5 percent", "0.003 mm", "structural capacity",
        "physical joint", "manufacturing release",
    ):
        assert phrase in text
