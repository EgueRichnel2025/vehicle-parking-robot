import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_shaft_bearing_detail_v1"
OUT = ROOT / "cad/assemblies/vehicle-robot" / CASE
META = OUT / f"{CASE}.json"
BOM = OUT / "bearing_bom.csv"
BUILDER = ROOT / "cad/robot/builders/build_tr24x5_shaft_bearing_detail_v1.py"
REPORT = ROOT / "docs/mechanical/tr24x5-shaft-bearing-detail-v1.md"


def metadata():
    return json.loads(META.read_text(encoding="utf-8"))


def test_builder_and_all_cad_exports_exist():
    assert BUILDER.is_file()
    assert (OUT / f"{CASE}.blend").is_file()
    assert (OUT / f"{CASE}.glb").is_file()
    assert META.is_file()
    assert BOM.is_file()
    for name in ("isometric.png", "top.png", "drive_end_detail.png", "central_input_detail.png"):
        assert (OUT / "renders" / name).is_file()


def test_scene_contains_both_tr24x5_screw_support_layouts():
    d = metadata()
    screws = d["screw_shafts"]
    assert screws["count"] == 2
    assert screws["bearing_support_centres_y_mm"] == [-326, -312, 240]
    assert screws["fixed_pair"]["designation"] == "SKF 7204 BEGAP"
    assert screws["fixed_pair"]["arrangement"] == "DB/O back-to-back"
    assert screws["floating_bearing"]["designation"] == "SKF NU 204 ECP"
    assert screws["floating_bearing"]["permissible_axial_displacement_mm"] == 1.0
    assert screws["thread_major_diameter_mm_assumed"] == 24.0
    assert screws["thread_root_diameter_mm_assumed"] == 18.5


def test_cross_shaft_physical_span_and_fixed_floating_topology():
    d = metadata()["cross_shaft"]
    assert d["physical_span_mm"] == 496.0
    assert d["total_torque_path_mm"] == 440.0
    assert d["torque_path_branch_length_each_mm"] == 220.0
    assert d["physical_end_overhang_each_mm"] == 28.0
    assert d["bearing_stations_x_mm"] == [-420, -250, -236, -20]
    assert "NU 204 ECP" in d["bearing_roles"]["left_output_station"]
    assert "DB/O" in d["bearing_roles"]["central_input_station"]
    assert "NU 204 ECP" in d["bearing_roles"]["right_output_station"]


def test_selected_catalogue_references_have_exact_principal_envelope_and_ratings():
    selection = metadata()["bearing_selection"]
    assert selection["manufacturer"] == "SKF"
    assert selection["status"] == "PRELIMINARY_CATALOGUE_CANDIDATES_NOT_PURCHASE_OR_MANUFACTURING_RELEASE"
    items = {item["designation"]: item for item in selection["items"]}
    assert set(items) == {"7204 BEGAP", "NU 204 ECP", "6204"}
    for item in items.values():
        assert (item["bore_mm"], item["outer_diameter_mm"], item["width_mm"]) == (20, 47, 14)
    assert items["7204 BEGAP"]["quantity"] == 6
    assert items["7204 BEGAP"]["contact_angle_deg"] == 40
    assert items["7204 BEGAP"]["basic_dynamic_load_rating_kN"] == 14.3
    assert items["7204 BEGAP"]["basic_static_load_rating_kN"] == 8.15
    assert items["NU 204 ECP"]["quantity"] == 5
    assert items["NU 204 ECP"]["basic_dynamic_load_rating_kN"] == 28.5
    assert items["NU 204 ECP"]["basic_static_load_rating_kN"] == 22.0
    assert items["NU 204 ECP"]["permissible_internal_axial_displacement_mm"] == 1.0
    assert items["6204"]["quantity"] == 1
    assert items["6204"]["basic_dynamic_load_rating_kN"] == 13.5
    assert items["6204"]["basic_static_load_rating_kN"] == 6.55
    assert selection["provisional_axial_load_per_screw_kN"] > 1.4


def test_bearing_bom_quantities_sum_to_twelve():
    with BOM.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    quantities = {row["designation"]: int(row["quantity"]) for row in rows}
    assert quantities == {"7204 BEGAP": 6, "NU 204 ECP": 5, "6204": 1}
    assert sum(quantities.values()) == 12


def test_installation_abutments_are_explicit_and_floating_end_is_bounded():
    limits = metadata()["bearing_selection"]["installation_envelopes_mm"]
    assert limits["7204_BEGAP"]["shaft_abutment_diameter_min"] == 25.6
    assert limits["NU_204_ECP"]["shaft_abutment_diameter_min"] == 28.0
    assert limits["NU_204_ECP"]["spacer_sleeve_diameter_max"] == 25.4
    assert limits["NU_204_ECP"]["housing_abutment_Da_max"] == 41.7
    assert limits["6204"]["shaft_abutment_diameter_min"] == 25.6


def test_pairings_and_motor_input_are_marked_provisional():
    selection = metadata()["bearing_selection"]
    assert "DB/O" in selection["positions"]["screw_shafts"]
    assert "6204 locating" in selection["positions"]["motor_input"]
    items = {item["designation"]: item for item in selection["items"]}
    assert "confirm at procurement" in items["7204 BEGAP"]["notes"]
    assert selection["status"].startswith("PRELIMINARY_")


def test_bevel_gear_blanks_and_foundation_have_clear_limits():
    d = metadata()
    assert "no production tooth geometry" in d["bevel_gears"]["status"]
    assert d["foundation"]["plate_dimensions_mm"] == [680, 650, 20]
    assert "not structurally sized" in d["foundation"]["status"]


def test_report_documents_load_limitations_and_non_release():
    text = REPORT.read_text(encoding="utf-8").lower()
    assert "aucune durée de vie l10" in text
    assert "1 403,865 n" in text
    assert "db/o" in text
    assert "nu 204 ecp" in text
    assert "aucun levage réel" in text


def test_cross_shaft_length_reconciliation_is_preserved():
    d = metadata()
    note = " ".join(d["known_geometry_conflicts"])
    assert "496 mm physical shaft length and 440 mm total torque path are reconciled" in note
    assert "must be rerun with 496 mm" not in note
