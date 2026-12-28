import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE_SOURCE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_integral_positive_shear_key_candidate_v1.blend"
SCENE_CANDIDATE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
SWEEP = ROOT / "simulation/results/compact_v2_mecanum_root_radius_local_wall_thickness_sweep_v1.json"
BUILD = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3.json"
VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v3_validation.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_radius_depth_sweep_passes_nominal_wall_and_face_support_screens():
    report = read(SWEEP)
    assert report["status"] == "R0_15_TO_R0_20_LOCAL_WALL_THICKNESS_SWEEP_GEOMETRY_ONLY_NOT_STRUCTURAL"
    assert report["source_scene_unchanged"] is True
    assert report["source_scene_sha256_before"] == report["source_scene_sha256_after"] == sha256(SCENE_SOURCE)
    assert report["method"]["sample_pitch_mm"] == 0.025
    assert [row["root_fillet_radius_mm"] for row in report["radii"]] == [0.15, 0.175, 0.2]
    assert all(row["sites"] == 144 for row in report["radii"])
    assert all(row["local_wall_thickness_pass"] for row in report["radii"])
    assert all(row["all_face_support_samples_pass"] for row in report["radii"])


def test_r0175_retains_positive_exploratory_floor_with_first_order_clearance():
    report = read(SWEEP)
    row = next(row for row in report["radii"] if row["root_fillet_radius_mm"] == 0.175)
    assert abs(row["mouth_radial_length_mm"] - 5.65) < 1e-9
    assert abs(row["mouth_tangential_width_mm"] - 3.65) < 1e-9
    assert abs(row["relief_depth_mm"] - 0.175) < 1e-9
    assert abs(row["minimum_local_plate_thickness_mm"] - 0.4106524605304003) < 1e-9
    assert abs(row["minimum_residual_floor_after_relief_mm"] - 0.2356524605304003) < 1e-9
    assert row["reliefs_with_sampled_breakthrough_risk"] == 0
    assert row["reliefs_below_0_15mm_exploratory_residual_floor"] == 0
    assert row["minimum_counterbore_edge_gap_mm"] > 1.0
    assert row["minimum_outer_radial_ligament_mm"] > 2.0
    assert row["minimum_inner_radial_ligament_mm"] > 2.0


def test_v3_build_contains_144_root_fillets_and_mouth_reliefs():
    report = read(BUILD)
    assert report["status"] == "MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_BUILT_NOT_STRUCTURAL"
    assert report["counts"] == {
        "interfaces": 16,
        "keys_per_interface": 9,
        "total_root_fillets": 144,
        "mortise_entry_reliefs_per_interface": 9,
        "total_mortise_entry_reliefs": 144,
    }
    assert report["geometry"]["root_fillet_radius_mm"] == 0.175
    assert report["geometry"]["root_fillet_segments"] == 4
    assert report["geometry"]["mortise_entry_relief_radial_length_mm"] == 5.65
    assert report["geometry"]["mortise_entry_relief_tangential_width_mm"] == 3.65
    assert report["geometry"]["mortise_entry_relief_depth_mm"] == 0.175
    assert report["authorizations"]["all_modified_meshes_closed_manifold_single_component"] is True
    assert report["authorizations"]["structural_release"] is False
    assert report["authorizations"]["manufacturing_release"] is False
    assert report["authorizations"]["loaded_operation_authorized"] is False
    assert SCENE_CANDIDATE.is_file() and SCENE_CANDIDATE.stat().st_size > 1_000_000


def test_source_scene_hash_is_bound_to_build_and_reopen_validation():
    build = read(BUILD)
    validation = read(VALIDATION)
    live_hash = sha256(SCENE_SOURCE)
    assert build["source_scene_sha256"] == live_hash
    assert build["source_scene_unchanged"] is True
    assert validation["source_scene_sha256"] == live_hash
    assert validation["source_scene_unchanged_from_build_input"] is True


def test_reopen_validation_checks_all_144_key_interfaces_and_wall_samples():
    report = read(VALIDATION)
    assert report["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V3_GEOMETRY_ONLY"
    counts = report["counts"]
    assert counts["interfaces"] == 16
    assert counts["monoblocks"] == 16
    assert counts["side_plates"] == 16
    assert counts["fastener_envelopes_preserved"] == 144
    assert counts["captive_nut_envelopes_preserved"] == 144
    assert counts["root_fillet_rays_checked"] == 144
    assert counts["tongue_tip_rays_checked"] == 144
    assert counts["main_mortise_floor_rays_checked"] == 144
    assert counts["entry_relief_floor_rays_checked"] == 144
    assert counts["residual_wall_sites_checked"] == 144
    assert counts["residual_wall_samples_checked"] == 721728
    assert counts["residual_wall_samples_at_or_below_zero"] == 0
    assert counts["residual_wall_samples_below_0_15mm"] == 0
    assert report["geometry"]["minimum_observed_residual_wall_mm"] >= 0.15
    assert report["failures"] == []


def test_four_repeated_boolean_templates_have_only_coplanar_contact():
    report = read(VALIDATION)
    assert report["counts"]["unique_local_mesh_pair_templates"] == 4
    assert report["counts"]["exact_boolean_templates_checked"] == 4
    assert len(report["mesh_pair_templates"]) == 4
    assert all(group["repeat_count"] == 4 for group in report["mesh_pair_templates"])
    checks = report["exact_boolean_contact_checks"]
    assert len(checks) == 4
    assert all(row["classification"] == "COPLANAR_INTERFACE_CONTACT_ONLY" for row in checks)
    assert all(row["intersection_y_extent_mm"] <= 1e-4 for row in checks)
    assert all(row["max_intersection_plane_deviation_mm"] <= 1e-4 for row in checks)
    assert all(row["relative_transform_max_identity_error"] <= 1e-7 for row in checks)
    assert report["authorizations"]["no_volumetric_male_female_interference_in_four_repeated_templates"] is True


def test_candidate_is_not_released_for_strength_fabrication_or_loaded_operation():
    build = read(BUILD)
    validation = read(VALIDATION)
    for report in (build, validation):
        assert report["authorizations"]["structural_release"] is False
        assert report["authorizations"]["manufacturing_release"] is False
        assert report["authorizations"]["loaded_operation_authorized"] is False
    assert validation["authorizations"]["root_fillet_geometry_independently_ray_verified"] is True
    assert validation["authorizations"]["entry_relief_depth_independently_ray_verified"] is True
    assert validation["authorizations"]["residual_wall_screen_passed"] is True
