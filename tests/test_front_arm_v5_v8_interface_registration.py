import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_v8_interface_registration_v1.json"


def data():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_v5_pivot_support_and_u_channel_geometry_are_registered():
    d = data()
    boss = d["v5_pivot_support"]
    root = d["v5_arm_root"]
    assert abs(boss["derived_diameter_mm"] - 34.0) < 1e-4
    assert abs(boss["axial_thickness_z_mm"] - 12.0) < 1e-4
    assert root["outer_envelope_width_height_mm"] == [54.0, 16.0]
    assert root["length_mm"] == 186.0
    assert root["wall_thickness_mm"] == 2.0
    assert root["section"] == "open U-channel, not a closed RHS"
    assert root["lift_stroke_mm"] == 36.0


def test_v8_to_v5_frame_registration_covers_stowed_raised_and_yawed_poses():
    d = data()["registered_frames"]
    assert abs(d["1"]["v8_local_to_v5_world_registration_matrix"][2][3] - 70.0) < 1e-5
    assert abs(d["16"]["v8_local_to_v5_world_registration_matrix"][2][3] - 106.0) < 1e-5
    yawed = d["34"]["v8_local_to_v5_world_registration_matrix"]
    assert abs(yawed[0][0]) < 1e-5 and abs(yawed[0][1] - 1.0) < 1e-5
    assert abs(yawed[1][0] + 1.0) < 1e-5 and abs(yawed[1][1]) < 1e-5


def test_v8_section_is_not_a_direct_substitute_for_v5_u_channel():
    c = data()["section_comparison"]
    assert c["v8_rhs_envelope_mm"] == [76.0, 88.0]
    assert c["v5_u_channel_envelope_mm"] == [54.0, 16.0]
    assert c["direct_section_substitution_possible"] is False
    i = data()["registration_interpretation"]
    assert i["nominal_sidewall_to_v8_ear_inner_face_offset_mm"] == 11.0
    assert i["ear_mount_height_above_v5_pivot_axis_mm"] == 33.0


def test_existing_boss_to_bottom_plate_interpenetration_is_explicitly_blocking():
    x = data()["existing_v5_geometry_overlap_diagnostic"]
    assert abs(x["exact_boolean_intersection_volume_mm3"] - 890.542257) < 1e-3
    assert x["source_bottom_plate_has_pivot_bore"] is False
    e = data()["engineering_assessment"]
    assert e["v8_saddle_or_ear_directly_compatible_with_v5"] is False
    assert e["new_adapter_design_started"] is False


def test_no_physical_or_design_authorizations_are_granted():
    d = data()
    assert d["status"] == "measured_from_existing_cad_coordinate_registration_only_no_physical_metrology"
    assert all(v is False for v in d["authorization"].values())


def test_transformed_ear_hole_centres_are_not_the_v5_pivot_axis():
    i = data()["registration_interpretation"]
    pts = i["v8_ear_M5_hole_centres_world_stowed_mm"]
    assert len(pts) == 2
    assert all(abs(p[0] + 1170.16995) < 1e-3 for p in pts)
    assert all(abs(p[2] - 95.0) < 1e-3 for p in pts)
    assert abs(pts[0][1] + pts[1][1] + 240.0) < 1e-3
    assert i["ear_mount_height_above_v5_pivot_axis_mm"] == 33.0
