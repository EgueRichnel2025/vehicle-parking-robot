import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v1.json"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_front_arm_v5_y100_bshp_size20_reference_v1.py"
DOC = ROOT / "docs/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v1.md"
SVG = ROOT / "assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v1.svg"


def data():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_report_identifies_a_reference_mismatch_not_a_selected_component():
    report = data()
    assert report["status"] == "REFERENCE_ENVELOPE_MISMATCH_REQUIRES_YOKE_AND_RAIL_LENGTH_REDESIGN"
    assert report["manufacturer_reference"]["manufacturer"] == "Bosch Rexroth"
    assert report["manufacturer_reference"]["catalog"] == "R999000485/2025-11"
    assert report["authorization"]["Bosch_Rexroth_SNS_size20_selected"] is False
    assert report["authorization"]["any_rail_or_block_supplier_selected"] is False


def test_size20_block_dimensions_and_per_block_ratings_are_preserved():
    ref = data()["manufacturer_reference"]
    assert ref["block_dimensions_mm"] == {
        "A_axial": 44.0,
        "B_transverse_plus_0_5": 75.0,
        "H_normal_to_mounting_face": 30.0,
    }
    assert ref["block_mass_kg"] == 0.35
    assert ref["ratings_per_runner_block_without_ball_chain"] == {
        "dynamic_load_C_N": 23400.0,
        "static_load_C0_N": 29800.0,
        "dynamic_moment_Mt_Nm": 300.0,
        "static_moment_Mt0_Nm": 380.0,
        "dynamic_moment_ML_Nm": 200.0,
        "static_moment_ML0_Nm": 260.0,
        "dynamic_rating_life_basis_m": 100000.0,
    }


def test_yoke_pair_envelope_mismatch_is_quantified():
    c = data()["comparisons"]
    assert c["supplier_pair_outside_span_y_mm"] == 175.0
    assert abs(c["existing_yoke_width_y_mm"] - 128.0) < 0.001
    assert abs(c["yoke_width_deficit_against_full_block_envelopes_mm"] - 47.0) < 0.001
    assert abs(c["symmetric_outer_block_overhang_beyond_yoke_mm_per_side"] - 23.5) < 0.001


def test_current_rail_and_block_placement_has_lower_end_overrun_at_stow():
    c = data()["comparisons"]
    assert c["current_rail_span_mm"] == 84.0
    assert c["supplier_block_axial_length_mm"] == 44.0
    assert c["block_plus_stroke_swept_length_mm"] == 80.0
    assert c["supplier_block_bounds_at_existing_stowed_centre_z_mm"] == [52.000001, 96.000001]
    assert c["supplier_block_bounds_at_existing_full_stroke_end_z_mm"] == [88.000001, 132.000001]
    assert abs(c["existing_stowed_bottom_rail_end_margin_mm"] + 4.0) < 0.001
    assert abs(c["existing_full_stroke_top_rail_end_margin_mm"] - 8.0) < 0.001
    assert c["minimum_rail_end_margin_with_existing_block_centre_mm"] < 0


def test_vertical_reposition_is_only_a_geometric_arithmetic_sensitivity():
    c = data()["comparisons"]
    assert abs(c["simple_vertical_shift_up_to_equalize_geometric_end_margins_mm"] - 6.0) < 0.001
    # The shifted sweep would be Z58..138 on the 56..140 proxy rail.
    assert all(abs(a - b) < 0.001 for a, b in zip(c["bounds_after_arithmetic_shift_stowed_mm"], [58.0, 102.0]))
    assert all(abs(a - b) < 0.001 for a, b in zip(c["bounds_after_arithmetic_shift_full_stroke_mm"], [94.0, 138.0]))
    assert abs(c["minimum_end_margin_after_arithmetic_shift_mm"] - 2.0) < 0.001
    assert "not an approved" in " ".join(data()["interpretation"]).lower() or "not approved" in " ".join(data()["interpretation"]).lower()


def test_rail_length_formula_and_reserve_are_consistent():
    ref = data()["manufacturer_reference"]["rail"]
    c = data()["comparisons"]
    assert ref["mounting_hole_pitch_T_mm"] == 60.0
    assert ref["mounting_screw"] == "M6"
    assert c["two_hole_recommended_rail_length_mm"] == 116.0
    assert c["rail_length_formula_result_nB_2"] == "L = 2 * 60 - 4 = 116 mm"
    assert c["current_rail_length_matches_recommended_integer_hole_formula"] is False
    assert c["remaining_current_rail_length_after_block_and_stroke_mm"] == 4.0
    assert c["remaining_two_hole_rail_length_after_block_and_stroke_mm"] == 36.0
    assert c["remaining_two_hole_rail_end_margin_if_centered_mm_per_end"] == 18.0


def test_all_selection_gates_and_authorizations_remain_closed():
    report = data()
    assert all(value is False for value in report["selection_gates"].values())
    assert all(value is False for value in report["authorization"].values())
    assert "multiplied by two" in " ".join(report["interpretation"]).lower()


def test_reference_screen_has_sources_and_no_manufacturing_authority():
    report = data()
    assert report["source_document"]["document_number_revision"] == "R999000485/2025-11"
    assert report["source_document"]["relevant_catalog_pages"] == [8, 10, 12, 56, 57, 113]
    doc = DOC.read_text(encoding="utf-8")
    assert "n'est ni commandée, ni sélectionnée" in doc
    assert "FEA" in doc and "fabrication" in doc
    ET.parse(SVG)
    assert SCRIPT.is_file()
