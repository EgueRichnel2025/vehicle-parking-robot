import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_pin_ladder_capture_optimization_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
SCREEN = ROOT / "simulation/experiments/mechanical-design" / f"screen_{CASE}.py"
DOC = ROOT / "docs/mechanical" / f"{CASE}.md"


def result():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_screen_outputs_and_documentation_exist():
    assert SCREEN.is_file()
    assert SUMMARY.is_file()
    assert CSV.is_file()
    assert DOC.is_file()
    assert CSV.stat().st_size > 100_000


def test_sweep_count_and_unverified_load_basis_are_explicit():
    d = result()
    assert d["case_count"] == 12960
    assert d["summary_ranges"]["all_single_rail_fault_cases"] == 6480
    assert d["summary_ranges"]["geometry_gate_cases"] == 5040
    basis = d["load_basis"]
    assert math.isclose(basis["wheel_load_N"], 7063.2, abs_tol=1e-9)
    assert basis["verified"] is False
    assert basis["mujoco_peak_used_in_energy_balance"] is False
    assert math.isclose(basis["prior_mujoco_peak_N_context_only"], 34234.805, abs_tol=1e-9)


def test_existing_20mm_pitch_reference_reproduces_previous_screen_and_adds_pin_bending():
    r = result()["reference_existing_20mm_pitch_geometry"]
    assert math.isclose(r["free_drop_mm"], 20.5, abs_tol=1e-9)
    assert math.isclose(r["average_arrest_force_N"], 151858.8, abs_tol=1e-2)
    assert math.isclose(r["pin_double_shear_average_MPa"], 671.363, abs_tol=1e-3)
    assert math.isclose(r["pin_bending_nominal_MPa"], 1118.939, abs_tol=1e-3)
    assert math.isclose(r["rail_hole_bearing_average_MPa"], 1581.862, abs_tol=1e-3)
    assert r["load_sharing_between_two_rails_assumed"] is False


def test_compact_pitch_case_reduces_drop_but_increases_pin_bending_screen():
    r = result()["compact_8mm_pitch_screen_example"]
    assert math.isclose(r["free_drop_mm"], 8.25, abs_tol=1e-9)
    assert math.isclose(r["average_arrest_force_N"], 65334.6, abs_tol=1e-2)
    assert math.isclose(r["pin_double_shear_average_MPa"], 1663.732, abs_tol=1e-3)
    assert math.isclose(r["pin_bending_nominal_MPa"], 9316.899, abs_tol=1e-3)
    assert math.isclose(r["rail_net_section_average_MPa"], 98.992, abs_tol=1e-3)


def test_single_rail_fault_uses_full_pitch_and_stagger_uses_half_pitch_only():
    d = result()
    assumptions = d["method"]["free_drop"]
    assert "full hole pitch" in assumptions
    assert "half pitch only" in assumptions
    assert d["sweeps"]["modes"] == [
        "two_row_stagger_best_case",
        "one_rail_failed_single_channel",
    ]


def test_pareto_candidates_use_geometric_filter_but_not_strength_allowables():
    d = result()
    candidates = d["single_rail_fault_pareto_at_0_25mm_lost_motion_1mm_deflection"]
    assert len(candidates) == 18
    assert all(r["simple_geometry_gate"] for r in candidates)
    assert min(r["free_drop_mm"] for r in candidates) == 6.25
    assert max(r["governing_nominal_screen_MPa"] for r in candidates) > 1000
    limits = " ".join(d["limitations"]).lower()
    assert "not a design standard" in limits
    assert "no material" in limits


def test_csv_contains_both_fault_modes_and_all_screen_metrics():
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 12960
    assert {r["capture_mode"] for r in rows} == {
        "two_row_stagger_best_case",
        "one_rail_failed_single_channel",
    }
    required = {
        "pin_double_shear_average_MPa",
        "pin_bending_nominal_MPa",
        "rail_hole_bearing_average_MPa",
        "rail_net_section_average_MPa",
        "rail_interhole_tearout_average_MPa",
        "simple_geometry_gate",
    }
    assert required.issubset(rows[0].keys())


def test_document_keeps_clearance_definition_and_release_limits():
    text = DOC.read_text(encoding="utf-8").lower()
    assert "ce n'est pas le jeu diamétral" in text
    assert "aucun matériau" in text
    assert "aucun composant" in text
    assert "aucune broche" in text
