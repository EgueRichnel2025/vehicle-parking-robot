import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "cad/reports/robot/front_arm_v5_y100_r1607_reverse_face_adapter_v1_build.json"
VALIDATION = ROOT / "cad/reports/robot/front_arm_v5_y100_r1607_reverse_face_adapter_v1_validation.json"


def reports():
    return (
        json.loads(BUILD.read_text(encoding="utf-8")),
        json.loads(VALIDATION.read_text(encoding="utf-8")),
    )


def test_r1607_below_mount_candidate_dimensions_and_hole_pattern():
    build, _ = reports()
    rail = build["rail_candidate"]
    assert rail["family"] == "R1607 .0 SNS size20 — mounting from below"
    assert rail["A2_width_mm"] == 20.0
    assert rail["H2_without_cover_mm"] == 20.55
    assert rail["threaded_mounting_hole"] == "M6"
    assert rail["hole_pitch_T_mm"] == 60.0
    assert rail["two_hole_length_mm"] == 116.0
    assert rail["nominal_world_mount_hole_z_mm"] == [82.0, 142.0]


def test_runner_block_proxy_has_reversed_mounting_face_in_correct_world_position():
    build, validation = reports()
    block = build["runner_block_candidate"]
    assert block["mounting_face_world_x_mm"] == -1079.275
    assert block["mounting_face_normal_world"] == "+X"
    assert block["orientation_change_degrees_about_rail_axis"] == 180
    assert validation["rail_z_bounds_ok"] is True
    assert validation["block_mount_face_reversed_ok"] is True
    for bounds in validation["block_envelope_bounds_mm"].values():
        assert abs(bounds[0][0] - (-1104.625)) < 0.02
        assert abs(bounds[0][1] - (-1079.275)) < 0.02


def test_reverse_face_interface_has_clearance_from_fixed_support_and_rail():
    build, validation = reports()
    clearance = validation["nominal_clearances_mm"]
    assert clearance["rail_to_mobile_adapter_face_mm"] == 9.45
    assert clearance["fixed_support_to_mobile_adapter_face_mm"] == 30.0
    assert clearance["rail_to_support_face_gap_mm"] == 0.0
    assert build["moving_interface"]["rail_passage_window_required"] is False


def test_independent_412_pose_screen_has_no_intersections():
    _, validation = reports()
    assert validation["status"] == "INDEPENDENT_REOPEN_412_STATE_PACKAGING_SCREEN_PASSED"
    sweep = validation["motion_sweep"]
    assert sweep["states"] == 412
    assert sweep["mobile_vs_fixed_intersections"] == 0
    assert sweep["mobile_vs_boom_intersections"] == 0
    assert sweep["frame_vs_boom_intersections"] == 0
    assert sweep["mobile_fixed_colliding_states"] == 0
    assert sweep["mobile_boom_colliding_states"] == 0
    assert sweep["frame_boom_colliding_states"] == 0
    assert sweep["all_expected_states_checked"] is True


def test_mobile_and_support_meshes_are_closed_connected():
    _, validation = reports()
    assert validation["all_mobile_meshes_closed_connected"] is True
    assert validation["all_support_meshes_closed_connected"] is True
    assert len(validation["mobile_mesh_topology"]) == 3
    assert len(validation["support_mesh_topology"]) == 3


def test_no_manufacturer_or_structural_or_lifting_approval_is_claimed():
    build, validation = reports()
    assert build["runner_block_candidate"]["manufacturer_approval_for_this_orientation_verified"] is False
    assert build["fixed_support_packaging"]["support_section_material_joint_strength_sized"] is False
    gates = validation["engineering_gates"]
    assert gates["exact_R1607_order_code_selected"] is False
    assert gates["manufacturer_approval_for_reversed_block_orientation"] is False
    assert gates["physical_chassis_verified"] is False
    assert gates["FEA_completed"] is False
    assert gates["vertical_fall_protection_designed"] is False
    assert gates["vehicle_lifting_authorized"] is False
