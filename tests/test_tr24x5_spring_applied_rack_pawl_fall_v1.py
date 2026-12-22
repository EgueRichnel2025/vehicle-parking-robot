import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_spring_applied_rack_pawl_fall_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
SCRIPT = ROOT / "simulation/experiments/dynamics" / f"run_{CASE}.py"
MODEL = ROOT / "simulation/models/sensitivity" / CASE / f"{CASE}.xml"
DOC = ROOT / "docs/mechanical/tr24x5-spring-applied-rack-pawl-fall-v1.md"


def report():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_load_is_explicitly_unverified_and_model_has_no_ideal_lock():
    d = report()
    load = d["load_assumption"]
    assert load["moving_mass_kg"] == 720.0
    assert math.isclose(load["weight_N"], 7063.2, abs_tol=1e-9)
    assert load["verified"] is False
    assert d["model_parameters"]["ideal_lock_equalities"] == 0
    assert d["model_parameters"]["contact_is_explicit"] is True


def test_all_three_intermediate_heights_and_both_single_catch_faults_are_run():
    d = report()
    cases = d["cases"]
    assert len(cases) == 9
    assert {r["initial_height_mm"] for r in cases} == {21.75, 22.75, 23.4}
    assert sum(r["scenario"] == "two_catches_available" for r in cases) == 3
    assert sum(r["failed_side"] == "left" for r in cases) == 3
    assert sum(r["failed_side"] == "right" for r in cases) == 3
    with CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 9


def test_contact_catches_each_case_without_reaching_lower_travel_stop():
    cases = report()["cases"]
    assert all(r["active_catch_contact_detected"] for r in cases)
    assert all(r["remained_inside_carriage_stroke"] for r in cases)
    assert max(r["downward_travel_before_minimum_mm"] for r in cases) < 2.2
    assert max(r["downward_travel_before_minimum_mm"] for r in cases) > 2.0


def test_single_catch_fault_is_screened_for_full_event_and_has_high_peak_load():
    cases = [
        r for r in report()["cases"]
        if r["failed_side"] != "none" and r["initial_height_mm"] == 23.4
    ]
    assert len(cases) == 2
    assert all(r["active_catch_contact_detected"] for r in cases)
    peak = max(r["peak_force_on_active_catch_N"] for r in cases)
    assert peak > 160_000.0
    assert peak < 170_000.0


def test_contact_peak_has_sub_two_percent_timestep_sensitivity():
    d = report()["time_step_sensitivity"]
    assert d["coarse_time_step_s"] == 25e-6
    assert d["fine_time_step_s"] == 12.5e-6
    assert d["relative_peak_difference"] < 0.02
    assert d["fine_peak_contact_force_N"] > d["coarse_peak_contact_force_N"]


def test_scripts_model_and_documentation_are_present_and_limitations_remain():
    d = report()
    assert SCRIPT.is_file()
    assert MODEL.is_file()
    assert DOC.is_file()
    limitations = " ".join(d["limitations"]).lower()
    assert "unverified" in limitations
    assert "anchors" in limitations
    assert "physical impact test" in limitations
    text = DOC.read_text(encoding="utf-8").lower()
    assert "163,09 kn" in text
    assert "aucun composant anti-chute" in text
