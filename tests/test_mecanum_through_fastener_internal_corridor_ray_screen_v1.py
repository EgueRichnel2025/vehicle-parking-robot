"""Tests for sampled internal through-fastener corridors on all Mecanum wheel sides."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_fastener_internal_corridor_ray_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_sixteen_interfaces_and_144_holes_are_screened():
    data = report()
    assert data["counts"]["interfaces"] == 16
    assert data["counts"]["candidate_holes"] == 144
    assert len(data["interfaces"]) == 16
    assert all(len(interface["candidate_holes"]) == 9 for interface in data["interfaces"])


def test_internal_obstacle_inventory_is_complete_for_every_wheel_side():
    data = report()
    assert data["counts"]["internal_obstacle_meshes_screened"] == 880
    for interface in data["interfaces"]:
        assert interface["internal_obstacle_counts"] == {
            "standoffs": 18,
            "cartridges": 18,
            "rollers": 9,
            "pins": 9,
            "hub_sleeves": 1,
        }


def test_every_reference_hole_has_forty_nine_radial_samples():
    data = report()
    assert data["ray_sampling"]["rays_per_hole"] == 49
    for interface in data["interfaces"]:
        for hole in interface["candidate_holes"]:
            assert len(hole["ray_samples"]) == 49
            assert hole["all_samples_clear"]


def test_all_7056_world_space_rays_are_clear_of_internal_components():
    data = report()
    assert data["counts"]["rays_total"] == 7056
    assert data["counts"]["rays_clear"] == 7056
    assert data["counts"]["rays_with_obstacle_hits"] == 0
    assert data["obstacle_hits"] == []


def test_ray_samples_cover_the_nominal_hole_and_radial_clearance():
    data = report()
    sampling = data["ray_sampling"]
    assert sampling["hole_clearance_diameter_mm"] == 3.2
    assert sampling["radial_sample_limit_mm"] == 2.1
    assert sampling["sample_radii_mm"] == [0.0, 0.7, 1.4, 2.1]
    assert sampling["samples_per_noncentral_ring"] == 16


def test_rays_start_beyond_plate_inner_face_and_check_inboard_path():
    data = report()
    assert data["path_scope"] == (
        "internal clearance only, starting just inboard of the side plate; "
        "cap, monoblock and side-plate material bores are not cut or validated by this audit"
    )
    assert data["ray_sampling"]["start_inboard_offset_mm"] == 0.2
    assert data["ray_sampling"]["maximum_ray_distance_mm"] == 500.0


def test_report_does_not_claim_the_three_outer_layers_are_drilled():
    assert report()["authorizations"] == {
        "through_bore_geometry_created": False,
        "continuous_cylindrical_clearance_proven": False,
        "fastener_selected": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_all_candidate_interfaces_have_clear_samples():
    assert all(interface["all_candidate_samples_clear"] for interface in report()["interfaces"])


def test_result_status_is_geometry_only():
    assert report()["status"] == "INTERNAL_FASTENER_CORRIDOR_RAY_SCREEN_PASSED_GEOMETRY_ONLY"
