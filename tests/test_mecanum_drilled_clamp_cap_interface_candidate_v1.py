"""Tests for the independently validated three-layer drilled clamp-cap interface."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_drilled_clamp_cap_interface_candidate_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_sixteen_interfaces_have_three_aligned_outer_layers():
    data = report()
    assert data["counts"]["interfaces"] == 16
    assert data["counts"]["caps"] == 16
    assert data["counts"]["monoblocks"] == 16
    assert data["counts"]["side_plates"] == 16


def test_all_432_outer_layer_openings_are_checked():
    assert report()["counts"]["aligned_openings_total"] == 432
    assert report()["counts"]["clearance_holes_per_interface"] == 9


def test_all_hole_centre_rays_are_clear():
    data = report()
    assert data["counts"]["centre_rays_expected"] == 432
    assert data["counts"]["centre_rays_clear"] == 432


def test_all_clearance_ring_samples_at_155mm_are_open():
    data = report()
    assert data["counts"]["clear_ring_rays_expected"] == 6912
    assert data["counts"]["clear_ring_rays_clear"] == 6912


def test_all_wall_samples_at_170mm_hit_material():
    data = report()
    assert data["counts"]["wall_ring_rays_expected"] == 6912
    assert data["counts"]["wall_ring_rays_hit"] == 6912


def test_all_48_outer_layer_meshes_remain_closed_and_connected():
    data = report()
    assert data["topology"]["objects_checked"] == 48
    assert data["topology"]["all_outer_layer_meshes_watertight"]
    assert data["topology"]["all_outer_layer_meshes_single_component"]
    assert data["topology"]["minimum_signed_volume_mm3"] > 0
    assert data["topology"]["maximum_signed_volume_mm3"] > 0


def test_layer_contact_planes_remain_coincident():
    assert report()["interfaces"]["maximum_contact_plane_deviation_mm"] == 0.0


def test_axial_package_margin_is_preserved():
    package = report()["packaging"]
    assert package["maximum_axial_width_mm"] < package["axial_limit_mm"]
    assert 0.75 < package["remaining_axial_margin_mm"] < 0.77


def test_hole_geometry_uses_the_inherited_32mm_clearance_pattern():
    data = report()
    assert data["hole_geometry"]["nominal_diameter_mm"] == 3.2
    assert data["hole_geometry"]["nominal_radius_mm"] == 1.6
    assert data["hole_geometry"]["clear_ring_sample_radius_mm"] == 1.55
    assert data["hole_geometry"]["wall_ring_sample_radius_mm"] == 1.7


def test_no_hole_verification_failures_are_reported():
    assert report()["hole_failures"] == []


def test_ray_samples_do_not_overclaim_continuous_cylindrical_clearance():
    data = report()
    assert data["hole_geometry"]["continuous_cylindrical_clearance_proven"] is False
    assert data["authorizations"]["continuous_cylindrical_clearance_proven"] is False


def test_no_fastener_or_structural_release_is_authorized():
    assert report()["authorizations"] == {
        "fastener_selected": False,
        "continuous_cylindrical_clearance_proven": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_validation_status_is_geometry_only():
    assert report()["status"] == (
        "INDEPENDENT_REOPEN_VALIDATION_PASSED_COORDINATED_3_LAYER_CLEARANCE_BORES_GEOMETRY_ONLY"
    )
