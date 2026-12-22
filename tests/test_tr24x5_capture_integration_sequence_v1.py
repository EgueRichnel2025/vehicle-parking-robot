import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_capture_integration_sequence_v1"
OUT = ROOT / "simulation/results" / CASE

def data():
    return json.loads((OUT / f"{CASE}.json").read_text(encoding="utf-8"))

def test_wedge_kinematics_match_existing_lift():
    d = data()
    w = d["wedge"]
    assert math.isclose(w["horizontal_travel_mm"], 284.61478889536835, rel_tol=1e-10)
    assert math.isclose(w["ideal_screw_turns_for_full_travel"], 56.92295777907367, rel_tol=1e-10)

def test_capture_envelope_includes_hydraulic_residual_energy():
    d = data()
    h = d["worst_hydraulic_input"]
    assert math.isclose(h["residual_kinetic_energy_J"], max(r["residual_kinetic_energy_J"] for r in json.loads((ROOT / "simulation/results/tr24x5_hydraulic_damper_quasisteady_v1/tr24x5_hydraulic_damper_quasisteady_v1.json").read_text())["results"]))
    assert d["safety_catch"]["illustrative_max_capture_drop_mm"] == 8.25
    assert d["safety_catch"]["absorber_stroke_mm"] == 20.0

def test_energy_balance_at_unit_plateau_factor():
    d = data()
    r = d["energy_balance_case"]
    assert math.isclose(r["ideal_stop_distance_mm"], 20.0, abs_tol=1e-8)
    assert math.isclose(r["stroke_utilization"], 1.0, abs_tol=1e-10)

def test_force_margin_reduces_stopping_travel():
    d = data()
    rows = d["worst_energy_cases_by_plateau_factor"]
    assert rows[0]["ideal_stop_distance_mm"] > rows[1]["ideal_stop_distance_mm"] > rows[2]["ideal_stop_distance_mm"]
    assert all(r["stops_within_stroke"] for r in rows)

def test_phase_sequence_separates_capture_absorption_and_static_hold():
    phases = data()["phases"]
    assert [p["name"] for p in phases] == ["retracted","full_lift","pawl_capture","absorber_bottomed","static_hold"]
    assert phases[1]["carriage_lift_mm"] == 40.0
    assert phases[2]["absorber_compression_mm"] == 0.0
    assert phases[3]["absorber_compression_mm"] == 20.0
    assert phases[3]["catch_carrier_lift_mm"] == phases[4]["catch_carrier_lift_mm"]

def test_csv_case_grid_and_safety_limits():
    d = data()
    assert d["sweep"]["case_count"] == 27
    assert d["load_verified"] is False
    assert d["equal_load_sharing_assumed"] is False
    assert any("not a contact solver" in item for item in d["limitations"])
    with (OUT / f"{CASE}.csv").open(encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == 27
