"""Regression tests for the V2 Mecanum shear-key root-fillet geometry candidate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v2.json"
VALIDATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_root_fillet_candidate_v2_validation.json"
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
SOURCE_VALIDATION = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v2.blend"


def build():
    return json.loads(BUILD_REPORT.read_text(encoding="utf-8"))


def validation():
    return json.loads(VALIDATION_REPORT.read_text(encoding="utf-8"))


def test_v2_is_derived_from_independently_validated_v1_and_saved_as_separate_scene():
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    source_validation = json.loads(SOURCE_VALIDATION.read_text(encoding="utf-8"))
    data = build()
    assert source["status"] == "INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_BUILT_NOT_STRUCTURAL"
    assert source_validation["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY"
    assert data["source_v1_report"].endswith("compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json")
    assert data["source_v1_independent_validation"].endswith("compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json")
    assert SCENE.exists() and SCENE.stat().st_size > 0
    assert data["status"] == "MECANUM_SHEAR_KEY_ROOT_FILLET_V2_GEOMETRY_BUILT_NOT_STRUCTURAL"


def test_root_fillet_and_matching_entry_relief_dimensions_are_consistent():
    geometry = build()["geometry"]
    assert geometry["root_fillet_radius_mm"] == 0.25
    assert geometry["root_fillet_segments"] == 4
    assert geometry["main_mortise_radial_length_mm"] == 5.3
    assert geometry["main_mortise_tangential_width_mm"] == 3.3
    assert geometry["main_mortise_side_clearance_per_side_mm"] == 0.15
    assert geometry["mortise_entry_relief_radial_length_mm"] == 5.8
    assert geometry["mortise_entry_relief_tangential_width_mm"] == 3.8
    assert geometry["mortise_entry_relief_extra_clearance_per_side_mm"] == 0.25
    assert geometry["mortise_entry_relief_depth_mm"] == 0.25
    assert geometry["main_mortise_depth_mm"] == 1.2
    assert geometry["side_plate_residual_floor_below_main_mortise_mm"] == 1.8
    assert geometry["side_plate_residual_floor_below_entry_relief_mm"] == 2.75


def test_all_interfaces_have_nine_fillet_roots_and_nine_mouth_reliefs():
    data = build()
    assert data["counts"] == {
        "interfaces": 16,
        "keys_per_interface": 9,
        "total_root_fillets": 144,
        "mortise_entry_reliefs_per_interface": 9,
        "total_mortise_entry_reliefs": 144,
    }
    assert len(data["interfaces"]) == 16
    for row in data["interfaces"]:
        assert row["root_fillet_radius_mm"] == 0.25
        assert row["root_fillet_segments"] == 4
        assert row["root_perimeter_edges_beveled"] == 72
        assert len(row["root_perimeter_edges_by_site"]) == 9
        assert all(site["root_perimeter_edges"] == 8 for site in row["root_perimeter_edges_by_site"])
        assert row["mortise_entry_reliefs_cut"] == 9
        assert row["mortise_entry_relief_ring_face_samples_passed"] == 360
        assert row["monoblock_volume_delta_mm3"] > 0
        assert row["monoblock_topology_after"]["connected_components"] == 1
        assert row["monoblock_topology_after"]["nonmanifold_edges"] == 0
        assert row["monoblock_topology_after"]["boundary_edges"] == 0
        assert row["side_plate_topology_after"]["connected_components"] == 1
        assert row["side_plate_topology_after"]["nonmanifold_edges"] == 0
        assert row["side_plate_topology_after"]["boundary_edges"] == 0


def test_enlarged_entry_relief_preserves_counterbore_and_radial_ligament_screens():
    data = build()
    minima = {
        "counterbore": min(row["minimum_counterbore_edge_gap_mm"] for row in data["interfaces"]),
        "outer": min(row["minimum_outer_radial_ligament_mm"] for row in data["interfaces"]),
        "inner": min(row["minimum_inner_radial_ligament_mm"] for row in data["interfaces"]),
    }
    assert abs(minima["counterbore"] - 2.6017787186529633) < 1e-9
    assert abs(minima["outer"] - 5.233012835328061) < 1e-9
    assert abs(minima["inner"] - 12.433012835328057) < 1e-9
    assert all(row["mortise_entry_relief_ring_face_samples_passed"] == 360 for row in data["interfaces"])
    auth = data["authorizations"]
    assert auth["entry_relief_face_support_screen_passed"] is True
    assert auth["counterbore_clearance_screen_passed"] is True
    assert auth["radial_ligament_screen_passed"] is True
    assert auth["all_modified_meshes_closed_manifold_single_component"] is True


def test_independent_reopen_verifies_every_root_tip_and_mortise_depth_ray():
    data = validation()
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_MECANUM_SHEAR_KEY_ROOT_FILLET_V2_GEOMETRY_ONLY"
    counts = data["counts"]
    assert counts["interfaces"] == 16
    assert counts["fastener_envelopes_preserved"] == 144
    assert counts["captive_nut_envelopes_preserved"] == 144
    assert counts["root_fillet_rays_checked"] == 144
    assert counts["tongue_tip_rays_checked"] == 144
    assert counts["main_mortise_floor_rays_checked"] == 144
    assert counts["entry_relief_floor_rays_checked"] == 144
    assert data["failures"] == []
    for row in data["interfaces"]:
        assert row["closed_single_component_meshes"] is True
        assert row["metadata_verified"] is True
        assert row["root_fillet_rays_verified"] == 9
        assert row["tongue_tip_rays_verified"] == 9
        assert row["main_mortise_floor_rays_verified"] == 9
        assert row["entry_relief_floor_rays_verified"] == 9
        for site in row["sites"]:
            assert abs(site["root_fillet_probe_distance_mm"] - 0.40) <= 0.06
            assert abs(site["tongue_tip_ray_distance_mm"] - 0.10) <= 0.03
            assert abs(site["main_mortise_floor_ray_distance_mm"] - 1.25) <= 0.03
            assert abs(site["entry_relief_floor_ray_distance_mm"] - 0.30) <= 0.03


def test_candidate_remains_geometry_only_and_does_not_authorize_structural_use():
    build_auth = build()["authorizations"]
    validation_auth = validation()["authorizations"]
    for auth in (build_auth, validation_auth):
        assert auth["structural_release"] is False
        assert auth["manufacturing_release"] is False
        assert auth["loaded_operation_authorized"] is False
    assert build_auth["root_stress_concentration_validated"] is False
    assert build_auth["root_stress_capacity_validated"] is False
    assert build_auth["joint_strength_validated"] is False
    assert validation_auth["root_stress_concentration_validated"] is False
    assert validation_auth["joint_strength_validated"] is False
    assert validation_auth["fatigue_validated"] is False
