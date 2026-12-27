"""Regression tests for the geometry-only internal-hex drive candidate."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_internal_hex_drive_candidate_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_all_144_internal_hex_head_envelopes_are_present():
    data = report()
    assert data["counts"]["fastener_heads"] == 144
    assert data["counts"]["fastener_interfaces"] == 16
    assert data["counts"]["fasteners_per_interface"] == 9


def test_internal_hex_dimensions_leave_only_a_half_millimetre_head_floor():
    dims = report()["dimensions"]
    assert dims["internal_hex_across_flats_mm"] == 3.0
    assert dims["internal_hex_depth_mm"] == 0.5
    assert dims["residual_head_floor_mm"] == 0.5
    assert dims["hypothetical_driver_bit_across_flats_mm"] == 2.8
    assert abs(dims["hypothetical_bit_to_recess_across_flats_clearance_mm"] - 0.1) < 1e-9


def test_all_head_meshes_are_watertight_single_components():
    data = report()
    assert data["counts"]["topology_failures"] == 0
    assert data["recess"]["all_bolt_meshes_watertight_single_component_positive_volume"]


def test_all_1872_recess_depth_samples_pass():
    recess = report()["recess"]
    assert recess["all_sampled_floor_depths_pass"]
    assert recess["failures"] == []
    assert recess["minimum_measured_recess_depth_mm"] >= 0.49
    assert recess["maximum_measured_recess_depth_mm"] <= 0.51


def test_half_of_the_drive_faces_point_toward_the_vehicle_interior():
    orientation = report()["drive_face_orientation"]
    assert orientation["heads_facing_vehicle_outboard"] == 72
    assert orientation["heads_facing_vehicle_inboard"] == 72
    assert sum(not row["faces_vehicle_outboard"] for row in orientation["orientation_rows"]) == 72


def test_tool_access_screen_identifies_eight_blocked_interfaces():
    data = report()
    access = data["tool_access"]
    assert data["counts"]["tool_corridor_ray_samples"] == 1872
    assert data["counts"]["tool_corridor_ray_hits"] == 798
    assert access["interfaces_with_clear_sampled_access"] == 8
    assert access["interfaces_with_blocked_sampled_access"] == 8
    assert not access["all_sampled_rays_clear"]
    assert access["minimum_obstacle_distance_from_head_face_mm"] < 0.14


def test_vehicle_base_and_raised_arms_are_the_recorded_tool_blockers():
    access = report()["tool_access"]
    assert access["base_frame_ray_hits"] == 586
    assert access["raised_arm_ray_hits"] == 212
    blockers = {row["object"] for row in access["blocker_summary"]}
    assert "Front_Compact_v2_Base_00" in blockers
    assert "Front_Compact_v2_Base_03" in blockers
    assert any("RAISED_PATH_beam" in name for name in blockers)


def test_axial_package_remains_within_limit_but_margin_is_small():
    package = report()["package"]
    assert package["resulting_maximum_axial_width_mm"] < package["axial_package_limit_mm"]
    assert 43.74 < package["resulting_maximum_axial_width_mm"] < 43.75
    assert 0.25 < package["remaining_axial_margin_mm"] < 0.27


def test_drive_candidate_is_not_authorized_as_hardware():
    assert report()["authorizations"] == {
        "fastener_standard_selected": False,
        "drive_standard_selected": False,
        "drive_tool_selected": False,
        "thread_defined": False,
        "material_selected": False,
        "preload_defined": False,
        "drive_transmission_capacity_validated": False,
        "joint_capacity_validated": False,
        "structural_release": False,
        "manufacturing_release_authorized": False,
    }


def test_status_preserves_the_tool_access_failure():
    assert report()["status"] == (
        "INTERNAL_HEX_GEOMETRY_PASSED_BUT_TOOL_ACCESS_BLOCKED_ON_INBOARD_FACING_INTERFACES"
    )
    assert not report()["checks"]["sampled_axial_tool_corridor_clear"]
    assert not report()["checks"]["head_drive_face_orientation_is_vehicle_outboard"]
