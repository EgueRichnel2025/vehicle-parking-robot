import json
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1] / "cad/reports/robot/front_arm_v5_y100_bshp_size20_step_topology_v1.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_source_is_generic_family_step_not_configured_order_code():
    report = load_report()
    assert report["source"]["product_definition"] == "1622-8XX-2X"
    assert report["source"]["is_complete_order_code"] is False
    assert report["source"]["is_variant_specific"] is False
    assert report["source"]["sha256"] == "a6873ebb7c57633ba944ea45e6bab0622d2370743557a72363db9622bdad6197"


def test_step_native_envelope_recovers_catalog_width_and_axial_length():
    report = load_report()
    dims = report["native_step_frame"]["bounding_dimensions_mm"]
    assert dims == {"X": 44.0, "Y": 25.35, "Z": 75.0}
    assert report["catalog_cross_check"]["catalog_A_width_mm"] == dims["X"]
    assert report["catalog_cross_check"]["catalog_B_plus_05_axial_mm"] == dims["Z"]
    assert "Resolved" in report["catalog_cross_check"]["H_datum_reconciliation"]
    assert report["catalog_cross_check"]["catalog_H1_mm"] == dims["Y"]
    assert report["catalog_cross_check"]["catalog_H_mm"] == 30.0
    assert report["catalog_cross_check"]["catalog_rail_H2_without_cover_mm"] == 20.55


def test_mount_face_has_four_circular_holes_and_32_by_36_pitch():
    face = load_report()["mounting_face"]
    assert face["advanced_face_entity"] == 3143
    assert face["normal_native"] == [0.0, 1.0, 0.0]
    assert face["plane_origin_native_mm"][1] == 0.0
    assert face["outer_boundary_dimensions_native_mm"] == {"X": 42.4, "Z": 49.6}
    assert face["hole_pitch_native_mm"] == {"X": 32.0, "Z": 36.0}
    holes = {tuple(item["center_native_mm"]) for item in face["hole_boundaries"]}
    assert holes == {(-16.0, 0.0, -18.0), (-16.0, 0.0, 18.0), (16.0, 0.0, -18.0), (16.0, 0.0, 18.0)}
    assert {item["boundary_radius_mm"] for item in face["hole_boundaries"]} == {2.0}


def test_coordinate_transform_is_right_handed_and_requires_a_90_degree_adapter():
    mapping = load_report()["robot_coordinate_mapping_proposal"]
    assert mapping["transform_equation"] == "(X_robot,Y_robot,Z_robot)=(-Y_native,X_native,Z_native)"
    assert mapping["mount_face_plane_robot"] == "YZ"
    assert mapping["current_yoke_plane_robot"] == "XY (normal Z)"
    assert mapping["relative_plane_angle_deg"] == 90.0
    assert mapping["direct_face_to_yoke_contact_verified"] is False


def test_step_topology_does_not_authorize_structural_or_lift_use():
    gates = load_report()["validation_gates"]
    assert gates["generic_family_geometry_parsed"] is True
    assert gates["BRep_kernel_validity_check"] is False
    assert gates["exact_order_code_selected"] is False
    assert gates["adapter_geometry_created"] is False
    assert gates["adapter_structural_capacity_verified"] is False
    assert gates["vehicle_lift_authorized"] is False
