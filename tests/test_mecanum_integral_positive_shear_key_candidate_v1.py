"""Regression tests for the integral Mecanum positive-shear-key geometry candidate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
VALIDATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"


def build_report():
    return json.loads(BUILD_REPORT.read_text(encoding="utf-8"))


def validation_report():
    return json.loads(VALIDATION_REPORT.read_text(encoding="utf-8"))


def test_candidate_build_covers_all_16_interfaces_and_144_keys():
    data = build_report()
    assert data["status"] == "INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_BUILT_NOT_STRUCTURAL"
    assert data["counts"] == {
        "interfaces": 16,
        "keys_per_interface": 9,
        "total_integral_keys": 144,
        "mortises_per_interface": 9,
        "total_mortises": 144,
    }
    assert len(data["interfaces"]) == 16
    for interface in data["interfaces"]:
        assert interface["tongues_added"] == 9
        assert interface["mortises_cut"] == 9
        assert len(interface["sites"]) == 9


def test_key_and_mortise_geometry_keeps_a_positive_residual_plate_floor():
    geometry = build_report()["geometry"]
    assert geometry["key_pitch_radius_mm"] == 35.0
    assert geometry["key_radial_length_mm"] == 5.0
    assert geometry["key_tangential_width_mm"] == 3.0
    assert geometry["key_projection_into_side_plate_mm"] == 1.0
    assert geometry["root_overlap_into_monoblock_mm"] == 0.1
    assert geometry["mortise_radial_length_mm"] == 5.3
    assert geometry["mortise_tangential_width_mm"] == 3.3
    assert geometry["mortise_side_clearance_per_side_mm"] == 0.15
    assert geometry["mortise_depth_mm"] == 1.2
    assert geometry["nominal_axial_clearance_at_mortise_floor_mm"] == 0.2
    assert geometry["side_plate_residual_floor_mm"] == 1.8
    assert geometry["key_bearing_flank_area_per_key_mm2"] == 5.0
    assert geometry["total_nominal_bearing_flank_area_per_interface_mm2"] == 45.0


def test_all_key_roots_and_mortise_footprints_are_backed_by_actual_contact_faces():
    data = build_report()
    auth = data["authorizations"]
    assert auth["all_key_roots_backed_by_mating_face_samples"] is True
    assert auth["all_mortises_backed_by_mating_face_samples"] is True
    for interface in data["interfaces"]:
        for site in interface["sites"]:
            assert site["monoblock_face_samples_passed"] == 77
            assert site["side_plate_mortise_face_samples_passed"] == 96


def test_key_slots_clear_fasteners_and_keep_radial_ligaments():
    data = build_report()
    auth = data["authorizations"]
    assert auth["fastener_counterbore_clearance_screen_passed"] is True
    assert auth["radial_ligament_screen_passed"] is True
    assert min(row["minimum_counterbore_edge_gap_mm"] for row in data["interfaces"]) > 2.8
    assert min(row["minimum_outer_ligament_mm"] for row in data["interfaces"]) > 5.5
    assert min(row["minimum_inner_ligament_mm"] for row in data["interfaces"]) > 12.7


def test_builder_topology_is_closed_and_single_component_for_every_pair():
    data = build_report()
    assert data["authorizations"]["all_modified_meshes_closed_manifold_single_component"] is True
    for interface in data["interfaces"]:
        for mesh_key in ("monoblock_topology_after", "side_plate_topology_after"):
            topology = interface[mesh_key]
            assert topology["connected_components"] == 1
            assert topology["nonmanifold_edges"] == 0
            assert topology["boundary_edges"] == 0
            assert topology["signed_volume_mm3"] > 0


def test_independent_reopen_validates_all_144_tongues_and_mortises():
    data = validation_report()
    assert data["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY"
    assert data["counts"]["interfaces"] == 16
    assert data["counts"]["fastener_envelopes_preserved"] == 144
    assert data["counts"]["captive_nut_envelopes_preserved"] == 144
    assert data["counts"]["tongue_tip_rays_checked"] == 144
    assert data["counts"]["mortise_floor_rays_checked"] == 144
    assert data["failures"] == []
    assert all(row["connected_closed_meshes"] for row in data["interfaces"])
    assert all(row["tongue_tip_rays_verified"] == 9 for row in data["interfaces"])
    assert all(row["mortise_floor_rays_verified"] == 9 for row in data["interfaces"])


def test_candidate_does_not_authorize_structural_or_loaded_use():
    build_auth = build_report()["authorizations"]
    validation_auth = validation_report()["authorizations"]
    for auth in (build_auth, validation_auth):
        assert auth["key_bearing_capacity_validated"] is False
        assert auth["joint_strength_validated"] is False
        assert auth["structural_release"] is False
        assert auth["manufacturing_release"] is False
        assert auth["loaded_operation_authorized"] is False
