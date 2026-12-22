import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONCEPT = "tr24x5_independent_rack_pawl_architecture_concept_v1"
CONCEPT_DIR = ROOT / "cad/exports/robot" / CONCEPT
META = CONCEPT_DIR / f"{CONCEPT}.json"
BLEND = CONCEPT_DIR / f"{CONCEPT}.blend"
OBJ = CONCEPT_DIR / f"{CONCEPT}_assembly.obj"
STL = CONCEPT_DIR / f"{CONCEPT}_assembly.stl"
RENDER = ROOT / "assets/renders" / f"{CONCEPT}.png"
BUILDER = ROOT / "cad/robot/builders" / f"build_{CONCEPT}.py"
DOC = ROOT / "docs/mechanical/tr24x5-independent-rack-pawl-architecture-concept-v1.md"

CASE = "tr24x5_pawl_architecture_load_path_screen_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
SCREEN = ROOT / "simulation/experiments/mechanical-design" / f"screen_{CASE}.py"


def concept():
    return json.loads(META.read_text(encoding="utf-8"))


def screen():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_blender_concept_exports_and_render_exist():
    assert BUILDER.is_file()
    assert BLEND.is_file() and BLEND.stat().st_size > 100_000
    assert OBJ.is_file() and OBJ.stat().st_size > 100_000
    assert STL.is_file() and STL.stat().st_size > 100_000
    assert RENDER.is_file() and RENDER.stat().st_size > 100_000
    assert DOC.is_file()


def test_architecture_separates_fixed_rack_from_tr24x5_drive():
    d = concept()
    assert d["status"] == "VISUAL_ARCHITECTURE_STUDY_NOT_A_MANUFACTURING_OR_STRENGTH_DESIGN"
    assert d["object_count_mesh"] == 48
    assert "not part of the safety catch reaction path" in d["architecture"]["drive_separation"]
    assert "dedicated safety crossmember" in d["architecture"]["fixed_side"]
    names = d["objects"]
    assert "Rack | continuous machined backbone" in names
    assert "Rack | structural backing flange" in names
    assert "Pawl | pivoted lever arm" in names
    assert "Pawl | broad replaceable flat contact shoe" in names
    assert "Pawl pivot | generic double-shear pin" in names
    assert "TR24x5 drive reference | not the safety catch" in names


def test_visual_geometry_is_explicitly_not_a_released_design():
    d = concept()
    p = d["study_parameters_mm"]
    assert p["tooth_visual_pitch"] == 3.0
    assert p["tooth_visual_height"] == 2.2
    assert p["tooth_visual_projection"] == 6.0
    assert p["tooth_visual_width"] == 32.0
    assert p["pawl_shoe_size"] == [28.0, 10.0, 5.0]
    assert p["pivot_pin_diameter"] == 8.0
    limits = " ".join(d["limitations"]).lower()
    assert "not boolean-fused" in limits
    assert "no material" in limits
    assert "no manufacturing" in limits
    assert "no stiffness" in limits


def test_load_path_screen_uses_the_prior_unverified_model_peak():
    d = screen()["load_input"]
    assert math.isclose(d["one_active_pawl_model_peak_N"], 34234.805, abs_tol=1e-9)
    assert d["measured_or_rated"] is False
    assert d["moving_mass_scenario_verified"] is False


def test_visual_tooth_root_and_pivot_screen_show_unresolved_hotspots():
    d = screen()["current_visual_geometry_screens"]
    tooth = d["tooth_root"]
    pin = d["pivot_pin"]
    ear = d["clevis_ear_bearing"]
    assert math.isclose(tooth["nominal_bending_MPa"], 7957.47, abs_tol=0.01)
    assert math.isclose(tooth["nominal_max_rectangular_shear_MPa"], 729.435, abs_tol=0.01)
    assert math.isclose(pin["nominal_average_double_shear_MPa"], 340.54, abs_tol=0.01)
    assert math.isclose(ear["nominal_average_projected_bearing_MPa"], 356.613, abs_tol=0.01)
    assert d["shoe_projected_pressure"]["nominal_average_projected_pressure_MPa"] < 130.0


def test_sensitivity_tables_have_expected_combinations():
    d = screen()["sensitivity"]
    assert len(d["pin_double_shear"]) == 5
    assert len(d["clevis_ear_bearing"]) == 20
    assert len(d["shoe_projected_pressure"]) == 16
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 42
    assert {r["subassembly"] for r in rows} == {"pivot_pin", "clevis_ear", "contact_shoe", "tooth_root"}


def test_material_and_allowable_stress_gates_remain_open():
    d = screen()
    limitations = " ".join(d["limitations"]).lower()
    assert "no material" in limitations
    assert "no nonlinear contact fea" in limitations
    assert "no manufacturing" in limitations
    assert d["status"] == "NOMINAL_LOAD_PATH_SCREEN_ONLY_NO_COMPONENT_SIZES_SELECTED"
    text = DOC.read_text(encoding="utf-8").lower()
    assert "7 957 mpa" in text
    assert "341 mpa" in text
    assert "357 mpa" in text
    assert "aucun composant" in text
