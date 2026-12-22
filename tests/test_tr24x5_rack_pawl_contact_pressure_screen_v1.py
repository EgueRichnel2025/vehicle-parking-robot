import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_rack_pawl_contact_pressure_screen_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
HERTZ_CSV = OUT / f"{CASE}_hertz.csv"
FLAT_CSV = OUT / f"{CASE}_flat_pad.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_rack_pawl_contact_pressure_v1.py"
DOC = ROOT / "docs/mechanical/tr24x5-rack-pawl-contact-pressure-screen-v1.md"


def report():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_load_source_is_the_unverified_one_pawl_simulation_peak():
    d = report()["load_input"]
    assert math.isclose(d["single_pawl_model_peak_N"], 34234.805, abs_tol=1e-9)
    assert d["measured_or_rated"] is False
    assert d["moving_mass_scenario_verified"] is False


def test_hertz_sweep_has_all_radii_and_effective_moduli():
    h = report()["hertz_sphere_on_flat"]
    assert h["case_count"] == 32
    assert h["tip_radii_sweep_mm"] == [0.75, 2.0, 4.0, 8.0, 12.0, 16.0, 24.0, 32.0]
    assert h["effective_moduli_sweep_GPa"] == [50.0, 80.0, 115.0, 160.0]
    with HERTZ_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 32


def test_current_small_tip_is_outside_hertz_small_contact_assumption():
    r = report()["hertz_sphere_on_flat"]["current_tip_at_115_GPa"]
    assert r["sphere_radius_mm"] == 0.75
    assert math.isclose(r["contact_radius_to_sphere_radius_ratio"], 0.73491, abs_tol=1e-5)
    assert r["small_contact_assumption_requires_review"] is True
    assert 53_000.0 < r["hertz_peak_pressure_MPa"] < 54_500.0


def test_projected_flat_pad_sweep_has_five_areas_and_correct_pressure_order():
    d = report()["flat_pad_projected_pressure"]
    assert d["case_count"] == 5
    with FLAT_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 5
    pressures = [float(r["nominal_average_projected_pressure_MPa"]) for r in rows]
    assert pressures == sorted(pressures, reverse=True)
    assert math.isclose(pressures[0], 2139.675, abs_tol=0.001)
    assert math.isclose(pressures[-1], 106.984, abs_tol=0.001)


def test_no_material_allowable_or_contact_qualification_is_claimed():
    d = report()
    limitations = " ".join(d["limitations"]).lower()
    assert "not reliable" in limitations
    assert "no material" in limitations
    assert "no fea" in limitations
    assert "not a measured" in limitations
    assert "no manufacturing" in limitations
    assert d["status"] == "CONTACT_PRESSURE_SENSITIVITY_ONLY_NO_PAD_OR_MATERIAL_SELECTED"


def test_script_data_and_documentation_are_present():
    d = report()
    assert SCRIPT.is_file()
    assert DOC.is_file()
    assert HERTZ_CSV.is_file()
    assert FLAT_CSV.is_file()
    text = DOC.read_text(encoding="utf-8")
    assert "53 804 MPa" in text
    assert "107,0 MPa" in text
    assert "aucune géométrie" in text
