"""Tests for inboard annular retention-envelope clearance."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_retention_envelope_screen_v1.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def scenario(diameter, thickness):
    return next(
        row for row in report()["aggregate_scenarios"]
        if row["illustrative_outer_envelope_diameter_mm"] == diameter
        and row["illustrative_axial_thickness_mm"] == thickness
    )


def test_all_sixteen_interfaces_and_144_sites_are_screened():
    data = report()
    assert data["counts"]["interfaces"] == 16
    assert data["counts"]["candidate_sites"] == 144
    assert data["counts"]["wheel_internal_bvhs"] == 8
    assert data["counts"]["internal_meshes_per_wheel"] == 55


def test_every_wheel_bvh_contains_the_complete_internal_inventory():
    assert report()["counts"]["internal_mesh_inventory_per_wheel"] == {
        "standoffs": 18,
        "cartridges": 18,
        "rollers": 9,
        "pins": 9,
        "hub_sleeves": 1,
    }


def test_radial_annulus_sampling_is_excluded_from_the_central_bolt_passage():
    data = report()
    envelope = data["envelope_definition"]
    assert envelope["inner_radius_mm"] == 1.8
    assert envelope["radial_sample_step_mm"] == 0.25
    assert envelope["angular_samples_per_ring"] == 32


def test_all_144_sites_clear_a_7mm_by_25mm_retention_envelope():
    row = scenario(7.0, 2.5)
    assert row["candidate_sites_with_clear_envelope"] == 144
    assert row["interfaces_with_all_nine_clear"] == 16
    assert row["minimum_first_obstacle_distance_mm"] == 5.0


def test_all_144_sites_clear_a_10mm_by_25mm_retention_envelope():
    row = scenario(10.0, 2.5)
    assert row["candidate_sites_with_clear_envelope"] == 144
    assert row["interfaces_with_all_nine_clear"] == 16
    assert row["minimum_first_obstacle_distance_mm"] >= 3.9


def test_all_tested_thicknesses_pass_for_the_7mm_envelope():
    for thickness in report()["envelope_definition"]["axial_thicknesses_mm"]:
        row = scenario(7.0, thickness)
        assert row["candidate_sites_with_clear_envelope"] == 144
        assert row["interfaces_with_all_nine_clear"] == 16


def test_all_tested_thicknesses_pass_for_the_10mm_envelope():
    for thickness in report()["envelope_definition"]["axial_thicknesses_mm"]:
        row = scenario(10.0, thickness)
        assert row["candidate_sites_with_clear_envelope"] == 144
        assert row["interfaces_with_all_nine_clear"] == 16


def test_largest_envelope_has_less_clearance_but_keeps_required_margin():
    small = scenario(8.0, 2.5)
    large = scenario(10.0, 2.5)
    assert large["minimum_first_obstacle_distance_mm"] < small["minimum_first_obstacle_distance_mm"]
    assert large["minimum_first_obstacle_distance_mm"] >= 2.5 + 0.2 + 1.0


def test_every_interface_site_has_all_sampled_rays_data():
    data = report()
    for interface in data["interfaces"]:
        assert len(interface["candidate_sites"]) == 9
        for site in interface["candidate_sites"]:
            assert len(site["per_diameter_screen"]) == 7
            assert all(row["minimum_first_obstacle_distance_mm"] >= 0 for row in site["per_diameter_screen"])


def test_no_hardware_or_continuous_clearance_is_authorized():
    assert report()["authorizations"] == {
        "inboard_washer_or_nut_selected": False,
        "continuous_retention_envelope_clearance_proven": False,
        "through_fastener_architecture_selected": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_screen_status_is_geometry_only():
    assert report()["status"] == "INBOARD_RETENTION_ENVELOPE_GEOMETRY_SCREEN_COMPLETED_NO_HARDWARE_SELECTED"
