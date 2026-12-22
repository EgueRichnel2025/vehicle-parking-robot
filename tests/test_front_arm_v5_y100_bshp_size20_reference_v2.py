import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v2.json"
V1_REPORT = ROOT / "cad/reports/robot/front_arm_v5_y100_bshp_size20_reference_v1.json"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_front_arm_v5_y100_bshp_size20_reference_v2.py"
DOC = ROOT / "docs/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v2.md"
SVG = ROOT / "assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v2.svg"
OLD_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_front_arm_v5_y100_bshp_size20_reference_v1.py"
OLD_DOC = ROOT / "docs/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v1.md"
OLD_SVG = ROOT / "assets/diagrams/mechanical/front-arm-v5-y100-bshp-size20-reference-screen-v1.svg"


def data():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def test_v2_uses_correct_A_B_H_axis_convention():
    dims = data()["manufacturer_reference"]["dimension_convention_from_orthographic_drawing"]
    assert dims["A_mm"] == 44.0
    assert dims["B_plus_0_5_mm"] == 75.0
    assert dims["B_upper_envelope_mm"] == 75.5
    assert dims["H_mm"] == 30.0
    assert "transverse width" in dims["interpretation"]["A"]
    assert "longitudinal block length" in dims["interpretation"]["B_plus_0_5"]


def test_corrected_yoke_pair_envelope_is_144_not_175_mm():
    c = data()["comparisons"]
    assert c["supplier_pair_outer_span_y_mm"] == 144.0
    assert abs(c["current_yoke_width_shortfall_mm"] - 16.0) < 0.001
    assert abs(c["symmetric_block_pair_overhang_beyond_current_yoke_mm_per_side"] - 8.0) < 0.001


def test_corrected_axial_sweep_is_111_5_mm():
    c = data()["comparisons"]
    assert c["block_axial_envelope_B_plus_0_5_mm"] == 75.5
    assert c["lift_stroke_mm"] == 36.0
    assert c["block_plus_stroke_swept_length_mm"] == 111.5
    assert c["current_rail_length_mm"] == 84.0
    assert abs(c["current_rail_length_shortfall_vs_swept_envelope_mm"] - 27.5) < 0.001


def test_existing_rail_position_has_corrected_end_overruns():
    c = data()["comparisons"]
    assert all(abs(a-b) < 0.001 for a,b in zip(c["supplier_block_bounds_at_existing_stowed_centre_z_mm"],[36.250001,111.750001]))
    assert all(abs(a-b) < 0.001 for a,b in zip(c["supplier_block_bounds_at_existing_full_stroke_end_z_mm"],[72.250001,147.750001]))
    margins = c["existing_rail_end_margins_mm"]
    assert abs(margins["stowed_lower_mm"] + 19.75) < 0.001
    assert abs(margins["raised_upper_mm"] + 7.75) < 0.001


def test_two_hole_rail_formula_gives_only_4_5_mm_total_reserve():
    c = data()["comparisons"]
    assert c["two_hole_recommended_rail_length_mm"] == 116.0
    assert c["rail_length_formula_nB_2"] == "L = 2 * 60 - 4 = 116 mm"
    assert abs(c["remaining_rail_length_after_block_and_stroke_mm"] - 4.5) < 0.001
    assert abs(c["ideal_geometric_end_margin_if_swept_path_centred_mm"] - 2.25) < 0.001
    assert c["ideal_rail_bounds_z_mm_if_centred_on_existing_block_sweep"] == [34.000001,150.000001]


def test_horizontal_yoke_interface_is_explicitly_unverified_and_mismatched():
    c = data()["comparisons"]
    assert c["current_yoke_plane_normal_axis"] == "Z"
    assert c["provisional_supplier_block_mount_face_normal_axis"] == "X"
    assert c["mounting_face_orientation_mismatch"] is True
    assert c["block_mounting_plane_verified"] is False
    gates = data()["orientation_and_interface_gates"]
    assert all(v is False for v in gates.values())


def test_per_block_catalog_ratings_are_correct_and_not_selection_authority():
    ref = data()["manufacturer_reference"]
    assert ref["block_attachment_thread_S2"] == "M5"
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
    assert all(v is False for v in data()["authorization"].values())
    assert all(v is False for v in data()["selection_gates"].values())


def test_old_report_is_marked_superseded_and_old_script_refuses_to_regenerate():
    old = json.loads(V1_REPORT.read_text(encoding="utf-8"))
    assert old["status"] == "SUPERSEDED_DIMENSION_AXIS_MAPPING_ERROR"
    assert old["superseded_by"] == "front_arm_v5_y100_bshp_size20_reference_v2.json"
    assert old["critical_erratum"]["do_not_use_v1_comparisons_for_design"] is True
    script = OLD_SCRIPT.read_text(encoding="utf-8")
    assert "SUPERSEDED" in script
    doc = OLD_DOC.read_text(encoding="utf-8")
    assert "ERRATUM" in doc
    ET.parse(OLD_SVG)


def test_v2_sources_document_and_schema_are_present():
    report = data()
    assert report["source_document"]["document_number_revision"] == "R999000485/2025-11"
    assert report["source_document"]["relevant_catalog_pages"] == [8,10,12,56,57,111,112]
    assert report["manufacturer_reference"]["rail"]["T1_preferred_mm"] == 28.0
    assert report["manufacturer_reference"]["rail"]["T1_min_mm"] == 13.0
    assert report["manufacturer_reference"]["rail"]["T1_max_mm"] == 50.0
    doc = DOC.read_text(encoding="utf-8")
    assert "le premier écran" in doc and "inversé les cotes A et B" in doc
    assert "A = 44 mm" in doc and "B+0,5 = 75 mm" in doc
    assert "Le B-Rep n'a pas été réouvert" in doc
    assert "aucune fea" in doc.lower()
    ET.parse(SVG)
    assert SCRIPT.is_file()


def test_generic_family_step_download_is_traced_but_not_claimed_as_imported_cad():
    step = data()["source_document"]["family_step_probe"]
    assert step["http_status"] == 200
    assert step["content_disposition_filename"] == "R1622_size20.stp"
    assert step["temporary_file_size_bytes"] == 262174
    assert step["step_product_definition"] == "1622-8XX-2X"
    assert step["declared_manifold_solid_brep_count"] == 1
    assert step["geometric_brep_import_completed"] is False
    assert step["temporary_only_not_committed"] is True
    assert "not a complete configured material number" in step["interpretation"].lower()
