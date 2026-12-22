import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = ROOT / "simulation/results/tr24x5_full_stroke_fall_arrest_screen_v1"
SUMMARY = CASE_DIR / "tr24x5_full_stroke_fall_arrest_screen_v1.json"
CSV = CASE_DIR / "tr24x5_full_stroke_fall_arrest_screen_v1.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_full_stroke_fall_arrest_v1.py"
DOC = ROOT / "docs/mechanical/tr24x5-full-stroke-fall-arrest-screen-v1.md"


def report():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_load_basis_is_explicitly_unverified_historical_scenario():
    d = report()["load_basis"]
    expected_mass = 1600.0 * 0.60 / 2.0 * 1.50
    assert d["design_wheel_mass_kg"] == expected_mass == 720.0
    assert math.isclose(d["design_wheel_load_N"], 7063.2, abs_tol=1e-8)
    assert d["load_basis_verified"] is False
    assert d["vertical_carriage_stroke_mm"] == 40.0


def test_sensitivity_grid_has_all_pitch_clearance_and_deflection_combinations():
    d = report()
    assert d["case_count"] == 60
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 60
    assert {float(r["tooth_pitch_mm"]) for r in rows} == {2.0, 2.5, 3.0, 4.0, 5.0}
    assert {float(r["engagement_clearance_mm"]) for r in rows} == {0.25, 0.5, 1.0}
    assert {float(r["stopping_deflection_mm"]) for r in rows} == {0.5, 1.0, 2.0, 3.0}


def test_energy_and_average_arrest_force_match_work_balance():
    d = report()
    r = d["reference_sensitivity"]
    assert r["max_free_drop_mm"] == 3.5
    expected_energy = 7063.2 * 0.0035
    expected_force = 7063.2 * (1.0 + 3.5 / 1.0)
    assert math.isclose(r["potential_energy_before_catch_J"], expected_energy, rel_tol=1e-9)
    assert math.isclose(r["average_total_arrest_force_N"], expected_force, rel_tol=1e-9)
    assert r["average_force_per_catch_if_two_share_N"] == r["average_total_arrest_force_N"] / 2
    assert r["single_catch_fault_case_force_N"] == r["average_total_arrest_force_N"]


def test_short_stopping_deflection_increases_arrest_force_and_slack_is_worse():
    d = report()
    rows = [r for r in d["fall_slack_sensitivity"] if r["tether_slack_mm"] == 10.0]
    by_deflection = {r["stopping_deflection_mm"]: r for r in rows}
    assert by_deflection[0.5]["average_total_arrest_force_N"] > by_deflection[1.0]["average_total_arrest_force_N"]
    assert by_deflection[0.5]["average_total_arrest_force_N"] > 140000.0
    assert by_deflection[0.5]["potential_energy_before_catch_J"] > 70.0


def test_screen_keeps_hardware_and_peak_impact_validation_open():
    d = report()
    assert d["status"] == "ENERGY_AND_FORCE_SENSITIVITY_ONLY_NO_CATCH_DESIGN_SELECTED"
    limitations = " ".join(d["limitations"]).lower()
    assert "peak force prediction" in limitations
    assert "no rack/pawl geometry" in limitations
    assert "no finite-element analysis" in limitations
    requirements = " ".join(d["architecture_requirements"]).lower()
    assert "single-catch fault" in requirements
    assert "spring-biased" in requirements


def test_script_documentation_and_results_are_present():
    assert SCRIPT.is_file()
    assert DOC.is_file()
    d = report()
    assert CSV.is_file()
    assert Path(d["outputs"]["documentation"]).is_file()
    text = DOC.read_text(encoding="utf-8")
    assert "31,78 kN" in text
    assert "aucun dispositif anti-chute n'est sélectionné" in text.lower()