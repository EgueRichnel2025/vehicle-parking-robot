"""Regression tests for the outboard-drive / inboard captive-nut CAD candidate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_complete_captive_fastener_stack_contains_all_144_sites():
    data = report()
    counts = data["counts"]
    assert counts["caps"] == 16
    assert counts["monoblocks"] == 16
    assert counts["side_plates"] == 16
    assert counts["captive_nut_envelopes"] == 144
    assert counts["outboard_head_and_shank_envelopes"] == 144
    assert counts["counterbores_expected"] == 144


def test_captive_nut_pocket_is_smaller_than_insert_with_positive_clearance():
    dims = report()["dimensions"]
    budgets = report()["clearance_budgets"]
    assert dims["monoblock_hex_pocket_across_flats_mm"] == 5.5
    assert dims["monoblock_hex_pocket_depth_mm"] == 2.0
    assert dims["cap_hex_seat_depth_mm"] == 0.5
    assert dims["total_captive_nut_pocket_depth_mm"] == 2.5
    assert dims["captive_nut_across_flats_mm"] == 5.3
    assert abs(dims["captive_nut_bore_diameter_mm"] - 3.2) < 1e-9
    assert abs(budgets["nut_to_pocket_across_flats_clearance_mm"] - 0.1) < 1e-9


def test_all_modified_outer_layers_and_fastener_meshes_remain_manifold():
    topology = report()["topology"]
    assert topology["all_caps_watertight_single_component"]
    assert topology["all_monoblocks_watertight_single_component"]
    assert topology["all_sideplates_watertight_single_component"]
    assert topology["all_captive_nuts_watertight_single_component"]
    assert topology["all_outboard_fasteners_watertight_single_component"]
    assert min(
        topology["minimum_cap_signed_volume_mm3"],
        topology["minimum_monoblock_signed_volume_mm3"],
        topology["minimum_sideplate_signed_volume_mm3"],
        topology["minimum_nut_signed_volume_mm3"],
        topology["minimum_bolt_signed_volume_mm3"],
    ) > 0


def test_counterbores_and_both_captive_nut_pocket_stages_pass_ray_samples():
    data = report()
    counts = data["counts"]
    seats = data["pocket_seats"]
    assert counts["counterbore_sample_failures"] == 0
    assert counts["cap_nut_seat_sample_failures"] == 0
    assert counts["monoblock_pocket_sample_failures"] == 0
    assert counts["head_hex_drive_sample_failures"] == 0
    assert seats["all_counterbore_samples_pass"]
    assert seats["all_cap_nut_seat_samples_pass"]
    assert seats["all_monoblock_pocket_samples_pass"]
    assert seats["all_head_hex_drive_depth_samples_pass"]


def test_captive_nut_axial_extent_and_cap_seat_contact_are_aligned():
    nut = report()["captive_nut"]
    assert nut["nut_axially_captured_between_monoblock_and_cap"]
    assert nut["maximum_nut_thickness_deviation_mm"] <= 0.02
    assert nut["maximum_nut_axial_extent_deviation_mm"] < 1e-5
    assert nut["maximum_nut_to_cap_seat_contact_deviation_mm"] < 1e-5
    assert nut["all_nut_cap_contacts_are_intended_seat_planes"]


def test_coplanar_nut_and_head_seat_contacts_are_not_misreported_as_interference():
    data = report()
    contacts = data["intended_contacts"]
    assert len(contacts["nut_to_cap_seat_contacts"]) == 144
    assert len(contacts["bolt_head_to_sideplate_seat_contacts"]) == 144
    assert contacts["interpretation"].startswith("BVHTree overlap pairs at these interfaces are expected coplanar")
    collisions = data["collisions"]
    assert collisions["nut_cap_intersections"] == []
    assert collisions["bolt_sideplate_intersections"] == []
    assert collisions["bolt_nut_intersections"] == []
    assert collisions["nut_monoblock_intersections"] == []


def test_fasteners_clear_all_other_surfaces_and_each_other():
    collisions = report()["collisions"]
    assert collisions["bolt_monoblock_intersections"] == []
    assert collisions["bolt_cap_intersections"] == []
    assert collisions["bolt_internal_component_intersections"] == []
    assert collisions["bolt_pair_intersections"] == []
    assert collisions["head_roller_intersections"] == []


def test_outboard_drive_bit_corridor_is_clear_at_every_fastener():
    access = report()["tool_access"]
    assert access["total_rays"] == 144 * 13
    assert access["obstacle_hits"] == 0
    assert access["all_sampled_rays_clear"]
    assert access["corridor_length_mm"] == 15.0


def test_raised_pivot_arm_sweep_clears_fastener_stack_for_181_frames():
    sweep = report()["raised_arm_sweep"]
    assert sweep["frames_checked"] == 181
    assert sweep["arm_meshes"] == 32
    assert sweep["animated_raised_path_objects"] == 40
    assert sweep["aabb_candidate_pairs"] == 0
    assert sweep["all_fastener_bounds_clear"]
    assert sweep["minimum_nonoverlap_aabb_clearance_mm"] > 7.0


def test_complete_axial_package_and_radial_head_envelope_fit():
    package = report()["package"]
    assert package["resulting_maximum_axial_width_mm"] < package["axial_package_limit_mm"]
    assert 43.2 < package["resulting_maximum_axial_width_mm"] < 43.3
    assert 0.7 < package["remaining_axial_margin_mm"] < 0.8
    assert package["maximum_radial_head_extent_mm"] < 44.2
    assert package["head_radial_extent_inside_44p2mm_tread_radius"]


def test_geometry_validation_does_not_authorize_hardware_or_structure():
    data = report()
    assert data["status"] == (
        "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_AND_CAPTIVE_NUT_GEOMETRY_ONLY"
    )
    assert data["authorizations"] == {
        "fastener_standard_selected": False,
        "thread_defined": False,
        "material_selected": False,
        "preload_defined": False,
        "drive_tool_selected": False,
        "nut_retention_method_release_authorized": False,
        "joint_capacity_validated": False,
        "loaded_motion_authorized": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }
