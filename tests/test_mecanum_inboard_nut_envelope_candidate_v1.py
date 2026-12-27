"""Tests for the 144 inboard hexagonal retention-envelope proxies."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_nut_envelope_candidate_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_144_inboard_nut_envelopes_are_present():
    data = report()
    assert data["counts"]["nut_envelopes"] == 144
    assert data["counts"]["side_plates"] == 16
    assert data["counts"]["interfaces"] == 16
    assert data["counts"]["nut_envelopes_per_interface"] == 9


def test_hexagonal_envelope_dimensions_match_the_screened_candidate():
    data = report()
    assert data["dimensions"]["outer_circumdiameter_mm"] == 7.0
    assert abs(data["dimensions"]["across_flats_mm"] - 6.062177826491071) < 1e-9
    assert data["dimensions"]["central_bore_diameter_mm"] == 3.6
    assert data["dimensions"]["axial_thickness_mm"] == 2.5


def test_all_nut_meshes_are_watertight_single_component_and_positive_volume():
    topology = report()["topology"]
    assert topology["all_watertight"]
    assert topology["all_single_component"]
    assert topology["minimum_signed_volume_mm3"] > 0
    assert topology["maximum_signed_volume_mm3"] > 0


def test_all_144_nuts_contact_their_inboard_plate_plane():
    data = report()
    assert data["interfaces"]["maximum_nut_to_plate_contact_plane_deviation_mm"] == 0.0


def test_all_144_central_bores_are_open_with_surrounding_material():
    counts = report()["counts"]
    assert counts["bore_centre_rays_clear"] == 144
    assert counts["bore_clear_radius_rays_clear"] == 144
    assert counts["bore_wall_rays_hit"] == 144


def test_every_nut_fits_inside_the_seven_millimetre_circumdiameter():
    assert report()["checks"]["all_nuts_within_7mm_circumdiameter"]
    assert report()["interfaces"]["maximum_nut_circumradius_mm"] <= 3.50001


def test_seven_millimetre_inboard_seat_is_fully_supported_at_all_sites():
    data = report()["seat_support_cross_check"]
    assert data["seven_mm_seats_with_full_sampled_support"] == 144
    assert data["seven_mm_interfaces_with_all_nine_seats"] == 16
    assert data["minimum_seat_supported_fraction"] == 1.0
    assert data["minimum_seat_supported_area_mm2"] >= 15.0


def test_internal_wheel_clearance_cross_check_passes_for_all_sites():
    data = report()["internal_clearance_cross_check"]
    assert data["seven_by_two_point_five_sites_clear"] == 144
    assert data["seven_by_two_point_five_interfaces_with_all_nine_clear"] == 16
    assert data["minimum_first_obstacle_distance_mm"] >= 5.0
    assert data["required_free_depth_with_safety_gap_mm"] == 2.7


def test_no_nut_envelopes_intersect_internal_wheel_components():
    assert report()["counts"]["internal_surface_intersection_nut_pairs"] == 0
    assert report()["checks"]["no_intersections_with_internal_wheel_components"]


def test_nut_envelopes_do_not_intersect_each_other():
    assert report()["counts"]["pairwise_nut_aabb_candidate_pairs"] == 0
    assert report()["counts"]["pairwise_nut_surface_intersections"] == 0
    assert report()["checks"]["no_nut_to_nut_intersections"]


def test_raised_pivot_arm_path_clears_all_nut_envelopes_for_181_frames():
    data = report()
    assert data["counts"]["raised_arm_meshes"] == 32
    assert data["counts"]["animated_raised_path_objects"] == 40
    assert data["counts"]["raised_arm_frames_checked"] == 181
    assert data["counts"]["raised_arm_nut_aabb_candidate_pairs"] == 0
    assert data["collision_screen"]["minimum_raised_arm_to_nut_aabb_clearance_mm"] > 13.6


def test_legacy_low_pivot_references_remain_hidden_comparison_only():
    assert report()["counts"]["legacy_hidden_arm_meshes"] == 24
    assert report()["collision_screen"]["legacy_low_pivot_references_hidden"]


def test_no_fastener_standard_or_structural_release_is_authorized():
    assert report()["authorizations"] == {
        "fastener_standard_selected": False,
        "thread_defined": False,
        "material_selected": False,
        "joint_capacity_validated": False,
        "loaded_motion_authorized": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_independent_validation_status_is_geometry_only():
    assert report()["status"] == "INDEPENDENT_REOPEN_VALIDATION_PASSED_INBOARD_NUT_ENVELOPES_GEOMETRY_ONLY"
