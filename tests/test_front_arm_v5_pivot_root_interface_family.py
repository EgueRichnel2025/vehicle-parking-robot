import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1.json"
VALIDATION = ROOT / "cad/reports/robot/front_arm_v5_pivot_root_interface_family_v1_validation.json"


def report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def validation():
    return json.loads(VALIDATION.read_text(encoding="utf-8"))


def variant(identifier):
    return next(x for x in report()["variants"] if x["id"] == identifier)


def test_four_local_geometry_options_clear_the_boss_in_exact_boolean_screen():
    d = report()
    assert len(d["variants"]) == 4
    assert all(x["exact_boss_bottom_plate_intersection_volume_mm3"] <= 1e-5 for x in d["variants"])
    assert validation()["all_variant_boss_bottom_plate_intersections_at_or_below_1e-5_mm3"] is True


def test_open_notch_is_one_mm_radial_clearance_and_preserves_root_datum():
    x = variant("A_OPEN_RELIEF_NOTCH")
    assert x["root_z_offset_mm"] == 0.0
    assert x["notch_diameter_mm"] == 36.0
    assert x["nominal_notch_radial_clearance_to_boss_mm"] == 1.0
    assert x["cutback_clearance_x_mm"] is None


def test_cutback_leaves_positive_axial_gap_but_shortens_only_the_bottom_plate():
    x = variant("B_SHORTENED_BOTTOM_PLATE")
    assert x["bottom_plate_length_mm"] == 167.5
    assert abs(x["cutback_clearance_x_mm"] - 1.33) < 1e-6
    assert x["root_z_offset_mm"] == 0.0


def test_raised_contact_option_is_partial_geometric_contact_only():
    x = variant("C_ROOT_RAISE_6MM_FACE_TOUCH")
    assert x["root_z_offset_mm"] == 6.0
    assert x["vertical_gap_mm"] == 0.0
    assert abs(x["nominal_top_face_contact_area_mm2_geometry_only"] - 459.740042) < 1e-4
    assert x["retention_defined"] is False and x["load_capacity_assessed"] is False


def test_raised_clearance_option_keeps_half_mm_gap():
    x = variant("D_ROOT_RAISE_6P5MM_CLEARANCE")
    assert x["root_z_offset_mm"] == 6.5
    assert x["vertical_gap_mm"] == 0.5
    assert x["nominal_top_face_contact_area_mm2_geometry_only"] == 0.0


def test_global_motion_screen_rejects_vertical_offsets_on_envelope_or_collision():
    m = report()["system_motion_screens"]
    base, six, sixfive = m["0.0"], m["6.0"], m["6.5"]
    assert base["sampled_motion_states"] == six["sampled_motion_states"] == sixfive["sampled_motion_states"] == 412
    assert base["states_with_exact_triangle_intersections"] == 0
    assert base["within_nominal_620x384x90_stored_envelope"] is True
    assert six["states_with_exact_triangle_intersections"] == 0
    assert six["within_nominal_620x384x90_stored_envelope"] is False
    assert abs(six["stored_height_overrun_mm"] - 0.5) < 1e-6
    assert sixfive["states_with_exact_triangle_intersections"] == 1
    assert sixfive["exact_triangle_intersection_pairs"] == 12
    assert abs(sixfive["stored_height_overrun_mm"] - 1.0) < 1e-6


def test_independent_validation_checks_all_sixteen_solids_and_keeps_authorizations_false():
    v = validation()
    assert v["status"] == "passed_independent_topology_and_exact_boss_clearance_recheck"
    assert v["variant_count"] == 4 and v["solid_mesh_count"] == 16
    assert v["all_solids_closed_manifold_single_component_positive"] is True
    assert v["all_variant_boss_bottom_plate_intersections_at_or_below_1e-5_mm3"] is True
    assert all(x is False for x in v["authorization"].values())


def test_no_variant_or_interface_is_selected():
    d = report()
    assert d["status"] == "geometry_family_and_independent_checks_complete_no_interface_selected"
    assert all(x is False for x in d["authorization"].values())
    assert all(x["retention_defined"] is False for x in d["variants"])
