"""Tests for the complete geometric through-fastener envelope stack."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_fastener_envelope_candidate_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_complete_stack_has_144_heads_shanks_and_inboard_nut_envelopes():
    data = report()
    counts = data["counts"]
    assert counts["caps"] == 16
    assert counts["monoblocks"] == 16
    assert counts["side_plates"] == 16
    assert counts["inboard_nut_envelopes"] == 144
    assert counts["head_and_shank_envelopes"] == 144
    assert counts["counterbores_expected"] == 144


def test_counterbore_head_and_shank_dimensions_match_the_budget_screen():
    dims = report()["dimensions"]
    assert dims["counterbore_diameter_mm"] == 8.4
    assert dims["counterbore_depth_mm"] == 0.75
    assert dims["residual_cap_floor_mm"] == 0.5
    assert dims["head_diameter_mm"] == 8.0
    assert dims["head_thickness_mm"] == 1.0
    assert dims["head_projection_per_side_mm"] == 0.25
    assert dims["shank_diameter_mm"] == 3.0


def test_clearance_budgets_are_positive_and_match_geometry():
    budgets = report()["clearance_budgets"]
    assert abs(budgets["head_to_counterbore_radial_mm"] - 0.2) < 1e-9
    assert abs(budgets["counterbore_to_lobe_edge_radial_mm"] - 0.8) < 1e-9
    assert abs(budgets["shank_to_layer_hole_radial_mm"] - 0.1) < 1e-9
    assert abs(budgets["shank_to_nut_bore_radial_mm"] - 0.3) < 1e-9
    assert budgets["shank_end_beyond_nut_inner_face_mm"] == 0.2


def test_counterbored_caps_and_head_shank_envelopes_are_watertight():
    topology = report()["topology"]
    assert topology["all_counterbored_caps_watertight_single_component"]
    assert topology["all_head_shank_envelopes_watertight_single_component"]
    assert topology["minimum_cap_signed_volume_mm3"] > 0
    assert topology["minimum_bolt_signed_volume_mm3"] > 0


def test_all_counterbore_floor_and_bore_ray_samples_pass():
    head_seat = report()["head_seat"]
    assert head_seat["cap_counterbore_samples_pass"]
    assert head_seat["cap_counterbore_sample_failures"] == []
    assert head_seat["maximum_head_bottom_to_counterbore_floor_deviation_mm"] == 0.0


def test_heads_and_shanks_match_the_measured_cylindrical_envelopes():
    checks = report()["checks"]
    assert checks["head_diameter_and_thickness_pass"]
    assert checks["shank_diameter_pass"]
    assert checks["head_to_counterbore_radial_fit_pass"]
    assert checks["head_bottoms_seat_on_counterbore_floors"]


def test_bolts_clear_inboard_nut_envelopes_and_internal_wheel_components():
    checks = report()["checks"]
    collisions = report()["collisions"]
    assert checks["bolt_shanks_clear_nut_bores"]
    assert checks["bolt_shanks_clear_internal_components"]
    assert collisions["bolt_nut_intersections"] == []
    assert collisions["bolt_internal_component_intersections"] == []


def test_bolt_envelopes_clear_monoblocks_and_sideplates():
    checks = report()["checks"]
    collisions = report()["collisions"]
    assert checks["bolt_shanks_clear_monoblocks"]
    assert checks["bolt_shanks_clear_sideplates"]
    assert collisions["bolt_monoblock_intersections"] == []
    assert collisions["bolt_sideplate_intersections"] == []


def test_neighbouring_bolt_envelopes_do_not_intersect():
    assert report()["checks"]["bolt_envelopes_do_not_intersect_each_other"]
    assert report()["collisions"]["bolt_pair_intersections"] == []


def test_raised_pivot_arms_clear_complete_fastener_stack_for_181_frames():
    data = report()
    assert data["counts"]["raised_arm_meshes"] == 32
    assert data["counts"]["animated_raised_path_objects"] == 40
    assert data["counts"]["raised_arm_frames_checked"] == 181
    assert data["counts"]["raised_arm_fastener_aabb_candidate_pairs"] == 0
    assert data["checks"]["raised_pivot_arms_clear_181_frame_sweep"]
    assert data["collisions"]["minimum_raised_arm_to_fastener_aabb_clearance_mm"] > 7.0


def test_axial_package_fits_with_only_0258mm_nominal_margin():
    package = report()["package"]
    assert package["resulting_maximum_axial_width_mm"] < package["axial_package_limit_mm"]
    assert 43.74 < package["resulting_maximum_axial_width_mm"] < 43.75
    assert 0.25 < package["remaining_axial_margin_mm"] < 0.27


def test_outer_head_radial_extent_remains_inside_the_tread_envelope():
    assert report()["package"]["maximum_radial_head_extent_mm"] < 44.2


def test_legacy_low_pivot_references_are_retained_hidden():
    assert report()["counts"]["legacy_hidden_arm_meshes"] == 24


def test_no_fastener_standard_thread_material_or_preload_is_selected():
    assert report()["authorizations"] == {
        "fastener_standard_selected": False,
        "thread_defined": False,
        "material_selected": False,
        "preload_defined": False,
        "counterbore_geometry_released": False,
        "joint_capacity_validated": False,
        "loaded_motion_authorized": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_validation_status_is_geometry_only():
    assert report()["status"] == (
        "INDEPENDENT_REOPEN_VALIDATION_PASSED_COMPLETE_THROUGH_FASTENER_ENVELOPES_GEOMETRY_ONLY"
    )
