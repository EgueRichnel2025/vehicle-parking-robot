import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "simulation/results/tr24x5_front_design_load_720kg_v1/tr24x5_wedge_lift_physics_summary_v3.json"
BASELINE = ROOT / "simulation/results/tr24x5_wedge_lift_physics_summary_v3.json"


def test_sensitivity_payload_matches_historical_front_design_load():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    expected_mass = 1600.0 * 0.60 / 2.0 * 1.50
    expected_load = expected_mass * 9.81
    assert d["simulation"]["rigid_supported_corner_mass_kg"] == expected_mass
    assert abs(d["simulation"]["corner_load_N"] - expected_load) < 1e-8
    assert d["simulation"]["corner_payload_matches_reference_design_load"] is True
    assert d["simulation"]["reference_front_design_wheel_load_N"] == round(expected_load, 3)


def test_720kg_run_passes_model_checks_but_retains_idealized_boundaries():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert d["all_checks_passed"] is True
    assert len(d["checks"]) == 10
    assert all(d["checks"].values())
    assert d["mechanism"]["mechanically_coupled_by_common_shaft"] is False
    limitations = " ".join(d["limitations"]).lower()
    assert "placeholder" in limitations
    assert "suspension" in limitations
    assert "not meshed" in limitations


def test_design_load_sensitivity_is_heavier_than_historical_v3_case():
    d = json.loads(SUMMARY.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    assert baseline["simulation"]["rigid_supported_corner_mass_kg"] == 420.0
    assert d["simulation"]["rigid_supported_corner_mass_kg"] == 720.0
    assert d["results"]["mean_thread_friction_corrected_load_torque_each_Nm"] > baseline["results"]["mean_thread_friction_corrected_load_torque_each_Nm"]
    assert d["results"]["peak_thread_friction_corrected_load_torque_each_Nm"] > baseline["results"]["peak_thread_friction_corrected_load_torque_each_Nm"]
    assert d["results"]["max_carriage_lift_mm"] >= 38.0
