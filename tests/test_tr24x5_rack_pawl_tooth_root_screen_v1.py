import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_rack_pawl_tooth_root_screen_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design" / "screen_tr24x5_rack_pawl_tooth_root_v1.py"
DOC = ROOT / "docs/mechanical/tr24x5-rack-pawl-tooth-root-screen-v1.md"


def report():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_load_is_the_unverified_single_pawl_contact_peak():
    d = report()["load_input"]
    assert math.isclose(d["single_pawl_model_peak_N"], 34234.805, abs_tol=1e-9)
    assert d["load_is_measured_or_rated"] is False
    assert d["moving_mass_assumption_kg"] == 720.0
    assert d["moving_mass_assumption_verified"] is False


def test_rectangular_cantilever_root_formulas_match_current_geometry():
    d = report()
    r = d["current_concept_geometry_screen"]
    assert r["rail_width_mm"] == 8.0
    assert r["tooth_root_thickness_mm"] == 3.0
    assert r["load_overhang_mm"] == 2.0
    expected_bending = 6*34234.805*2/(8*3**2)
    expected_shear = 1.5*34234.805/(8*3)
    assert math.isclose(r["nominal_root_bending_stress_MPa"], expected_bending, abs_tol=0.001)
    assert math.isclose(r["nominal_max_rectangular_section_shear_MPa"], expected_shear, abs_tol=0.001)
    assert r["nominal_root_bending_stress_MPa"] > 5000.0
    assert r["nominal_max_rectangular_section_shear_MPa"] > 2000.0


def test_sensitivity_grid_contains_all_width_thickness_and_overhang_combinations():
    d = report()["sensitivity_grid"]
    assert d["case_count"] == 108
    assert d["rail_widths_mm"] == [8.0, 12.0, 16.0, 20.0, 24.0, 32.0]
    assert d["root_thicknesses_mm"] == [3.0, 4.0, 5.0, 6.0, 8.0, 10.0]
    assert d["load_overhangs_mm"] == [2.0, 4.0, 6.0]
    with CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 108


def test_grid_extremes_are_correct_and_not_marked_as_material_qualified():
    d = report()
    low = d["grid_extremes"]["lowest_nominal_bending_stress_case"]
    high = d["grid_extremes"]["highest_nominal_bending_stress_case"]
    assert low["rail_width_mm"] == 32.0
    assert low["tooth_root_thickness_mm"] == 10.0
    assert low["load_overhang_mm"] == 2.0
    assert math.isclose(low["nominal_root_bending_stress_MPa"], 128.381, abs_tol=0.001)
    assert high["rail_width_mm"] == 8.0
    assert high["tooth_root_thickness_mm"] == 3.0
    assert high["load_overhang_mm"] == 6.0
    assert high["nominal_root_bending_stress_MPa"] > 17000.0
    assert low["elastic_or_yield_check_performed"] is False


def test_material_and_fea_gates_remain_explicit():
    d = report()
    method = d["method"]
    assert method["material_properties_used"] is False
    assert method["allowable_stress_or_factor_of_safety_used"] is False
    limitations = " ".join(d["limitations"]).lower()
    assert "no finite-element analysis" in limitations
    assert "no material" in limitations
    assert "not a measured load" in limitations
    text = DOC.read_text(encoding="utf-8").lower()
    assert "5 705,8 mpa" in text
    assert "aucune dimension" in text


def test_deliverables_are_present():
    d = report()
    assert SCRIPT.is_file()
    assert DOC.is_file()
    assert CSV.is_file()
    assert Path(d["outputs"]["documentation"]).is_file()
