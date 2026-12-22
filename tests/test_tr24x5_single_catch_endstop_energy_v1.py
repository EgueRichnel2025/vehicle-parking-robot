import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_single_catch_endstop_energy_v1"
OUT = ROOT / "simulation/results" / CASE

def data():
    return json.loads((OUT / f"{CASE}.json").read_text(encoding="utf-8"))

def test_grid_and_single_catch_fault_case():
    d = data()
    assert d["case_count"] == 324
    assert d["load_verified"] is False
    assert d["single_catch_fault_case"] is True
    assert d["equal_load_sharing_assumed"] is False
    with (OUT / f"{CASE}.csv").open(encoding="utf-8") as stream:
        assert len(list(csv.DictReader(stream))) == 324

def test_clearance_adds_gravitational_energy():
    d = data()
    subset = [r for r in d["results"] if r["hydraulic_piston_area_mm2"] == 700.0
              and r["hydraulic_orifice_diameter_mm"] == 0.6
              and r["absorber_available_stroke_mm"] == 10.0
              and r["plateau_factor"] == 1.0]
    subset.sort(key=lambda r: r["latch_clearance_mm"])
    assert len(subset) == 3
    assert subset[0]["energy_at_absorber_engagement_J"] < subset[1]["energy_at_absorber_engagement_J"] < subset[2]["energy_at_absorber_engagement_J"]
    assert subset[0]["required_mean_resistance_kN"] < subset[1]["required_mean_resistance_kN"] < subset[2]["required_mean_resistance_kN"]

def test_exact_energy_balance_at_unit_plateau_factor():
    d = data()
    for r in d["results"]:
        if r["plateau_factor"] == 1.0:
            assert abs(r["ideal_constant_force_stop_distance_mm"] - r["absorber_available_stroke_mm"]) < 1e-8
            assert abs(r["stroke_utilization"] - 1.0) < 1e-8

def test_more_force_reduces_ideal_stopping_distance():
    d = data()
    grouped = {}
    for r in d["results"]:
        key = (r["hydraulic_piston_area_mm2"], r["hydraulic_orifice_diameter_mm"],
               r["latch_clearance_mm"], r["absorber_available_stroke_mm"])
        grouped.setdefault(key, []).append(r)
    for rows in grouped.values():
        rows.sort(key=lambda r: r["plateau_factor"])
        assert rows[0]["ideal_constant_force_stop_distance_mm"] > rows[1]["ideal_constant_force_stop_distance_mm"] > rows[2]["ideal_constant_force_stop_distance_mm"]

def test_spring_peak_is_twice_energy_balance_mean_resistance():
    d = data()
    for r in d["results"]:
        assert abs(r["linear_spring_end_force_kN"] - 2.0 * r["required_mean_resistance_kN"]) < 1e-9
        assert "rebound not controlled" in r["linear_spring_end_force_note"]

def test_report_has_model_and_safety_limits():
    report = (ROOT / "docs/mechanical" / f"{CASE}.md").read_text(encoding="utf-8").lower()
    assert "verrou mécanique" in report
    assert "anti-rebond" in report
    assert "non vérifiée" in report
    assert "aucun levage" in report
