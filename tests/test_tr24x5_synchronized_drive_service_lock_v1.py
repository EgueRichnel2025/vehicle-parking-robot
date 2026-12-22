import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_synchronized_drive_service_lock_v1"
SUMMARY = ROOT / "simulation/results" / CASE / f"{CASE}.json"
MODEL = ROOT / "simulation/models/sensitivity" / CASE / f"{CASE}.xml"
CSV = ROOT / "simulation/results" / CASE / f"{CASE}.csv"
RENDER = ROOT / "assets/renders" / CASE / "service_dogs_locked_concept_v1.png"
DOC = ROOT / "docs/mechanical/tr24x5-synchronized-drive-service-lock-screen-v1.md"


def report():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_coupled_drive_and_service_dog_screen_passes_all_model_checks():
    d = report()
    assert d["status"] == "SIMULATION_SCREEN_ONLY_NOT_A_HARDWARE_QUALIFICATION"
    assert d["all_checks_passed"] is True
    assert len(d["checks"]) == 14
    assert all(d["checks"].values())


def test_single_active_motor_synchronizes_both_screws_under_asymmetric_resistance():
    d = report()["synchronization"]
    assert d["single_motor_count_per_wheel_cassette"] == 1
    assert "zero-gain monitor only" in d["right_motor_actuator"]
    assert d["one_sided_wedge_resistance_N"] == 150.0
    assert d["max_shaft_to_screw_phase_error_deg"] < 0.15
    assert d["max_screw_wedge_mismatch_mm"] < 0.1
    assert any("backlash" in s for s in d["limitations"])


def test_scenario_load_is_explicitly_historical_and_unverified():
    basis = report()["load_basis"]
    expected_mass = 1600.0 * 0.60 / 2.0 * 1.50
    assert basis["corner_mass_kg"] == expected_mass == 720.0
    assert math.isclose(basis["corner_load_N"], 7063.2, abs_tol=1e-8)
    limitations = " ".join(report()["limitations"]).lower()
    assert "unverified historical assumptions" in limitations


def test_service_dogs_establish_independent_contact_support_with_motor_off():
    lock = report()["service_lock"]
    assert lock["dog_stroke_mm"] == 73.5
    assert lock["dog_spacing_centres_mm"] == 383.0
    assert lock["dog_contact_min_left_N"] > 4000.0
    assert lock["dog_contact_min_right_N"] > 4000.0
    assert lock["motor_torque_during_locked_service_max_Nm"] < 0.002
    assert lock["extra_downward_force_on_carriage_N"] == 1000.0
    assert lock["locked_carriage_drop_under_extra_load_mm"] < 1.0
    assert lock["unloaded_follower_contact_peak_settled_sum_N"] < 1000.0
    assert "ideal dog-position constraints" in lock["capture"]


def test_nominal_packaging_gap_is_reported_but_not_treated_as_a_closed_tolerance_stack():
    p = report()["packaging_screen"]
    assert p["tire_half_width_mm"] == 97.5
    assert p["dog_pad_inner_edge_mm"] == 179.5
    assert p["wedge_track_outer_edge_mm"] == 175.0
    assert p["nominal_dog_to_wedge_lateral_gap_mm"] == 4.5
    assert p["nominal_dog_to_tire_sidewall_gap_mm"] == 82.0
    assert "tolerance stack" in p["status"]


def test_full_stroke_fall_arrest_and_hardware_strength_remain_open():
    limitations = " ".join(report()["limitations"]).lower()
    lock_limitations = " ".join(report()["service_lock"]["limitations"]).lower()
    assert "no independent full-stroke fall-arrest catch" in limitations
    assert "ideal equality constraint" in lock_limitations
    assert "fatigue" in lock_limitations


def test_reproducible_model_data_render_and_documentation_exist():
    d = report()
    assert MODEL.is_file()
    assert CSV.is_file()
    assert RENDER.is_file()
    assert Path(d["outputs"]["render"]).is_file()
    with CSV.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert rows
    assert {row["phase"] for row in rows}.issuperset({"SYNCHRONIZED_LIFT", "LOCKED_SERVICE", "CONTROLLED_LOWERING"})
    assert DOC.is_file()
    assert "aucune pièce matérielle qualifiée" in DOC.read_text(encoding="utf-8").lower()