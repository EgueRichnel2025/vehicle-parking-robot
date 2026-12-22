import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = "tr24x5_one_way_rack_pawl_tooth_profile_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
SCRIPT = ROOT / "simulation/experiments/dynamics" / f"run_{CASE}.py"
MODEL = ROOT / "simulation/models/sensitivity" / CASE / f"{CASE}.xml"
DOC = ROOT / "docs/mechanical/tr24x5-one-way-rack-pawl-tooth-profile-v1.md"


def report():
    return json.loads(SUMMARY.read_text(encoding="utf-8"))


def test_load_and_contact_model_are_explicit_and_unqualified():
    d = report()
    load = d["load_assumption"]
    assert load["moving_mass_kg"] == 720.0
    assert math.isclose(load["weight_N"], 7063.2, abs_tol=1e-9)
    assert load["verified"] is False
    assert d["status"] == "ONE_WAY_TOOTH_CONTACT_PROTOTYPE_NOT_HARDWARE_QUALIFICATION"
    g = d["geometry"]
    assert g["rack_pitch_mm"] == 3.0
    assert g["ideal_lock_equalities"] == 0
    assert g["contact_mesh"] is True
    assert "horizontal retention shelf" in g["profile"]


def test_power_loss_is_triggered_at_three_measured_ramp_retraction_levels():
    trigger = report()["fault_injection"]
    assert trigger["retraction_thresholds_mm"] == [0.5, 1.5, 2.5]
    assert trigger["powered_ascent_rate_mm_s"] == 5.0
    cases = report()["fall_cases"]
    assert len(cases) == 9
    assert {r["cut_retraction_threshold_mm"] for r in cases} == {0.5, 1.5, 2.5}
    assert all(r["fault_trigger_time_ms"] > 0 for r in cases)
    assert all(abs(r["speed_at_power_cut_mm_s"]) < 10.0 for r in cases)


def test_both_sides_and_each_single_side_fault_retain_the_load():
    cases = report()["fall_cases"]
    assert sum(r["failed_side"] == "none" for r in cases) == 3
    assert sum(r["failed_side"] == "left" for r in cases) == 3
    assert sum(r["failed_side"] == "right" for r in cases) == 3
    assert all(r["active_pawl_contact_detected"] for r in cases)
    assert all(r["active_pawl_holds_load_at_end"] for r in cases)
    assert all(r["final_load_support_ratio"] >= 0.90 for r in cases)
    assert all(r["stayed_in_stroke"] for r in cases)


def test_maximum_descent_and_single_pawl_fault_peak_are_recorded():
    cases = report()["fall_cases"]
    worst_drop = max(r["net_drop_from_cut_mm"] for r in cases)
    worst_peak = max(
        r["peak_active_retention_force_N"] for r in cases
        if r["failed_side"] != "none"
    )
    assert worst_drop < 1.0
    assert worst_drop > 0.9
    assert 33_000.0 < worst_peak < 35_000.0
    assert all(r["first_retention_face_contact_ms"] for r in cases)


def test_upward_ratchet_is_followed_by_power_loss_and_static_support():
    r = report()["upward_ratchet"]
    assert r["advanced_at_least_4mm"] is True
    assert r["both_pawls_carry_after_drive_loss"] is True
    assert r["drop_after_drive_loss_mm"] < 0.15
    assert r["peak_to_trough_after_drive_loss_mm"] < 0.15
    assert r["final_retention_face_force_N"]["left"] > 3000.0
    assert r["final_retention_face_force_N"]["right"] > 3000.0
    assert r["maximum_pawl_retraction_during_ascent_mm"]["left"] > 2.0
    assert max(r["peak_pawl_normal_contact_force_during_ascent_N"].values()) < 11_000.0


def test_contact_force_is_stable_under_time_step_refinement():
    d = report()["time_step_sensitivity"]
    assert d["coarse_dt_s"] == 25e-6
    assert d["fine_dt_s"] == 12.5e-6
    assert d["relative_difference"] < 0.01


def test_csv_documentation_and_model_files_are_present_and_limitations_remain():
    d = report()
    assert SCRIPT.is_file()
    assert MODEL.is_file()
    assert DOC.is_file()
    assert CSV.is_file()
    with CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 9
    assert all(r["active_pawl_holds_load_at_end"] == "True" for r in rows)
    limitations = " ".join(d["limitations"]).lower()
    assert "not a pinned rotating pawl" in limitations
    assert "fixed to world" in limitations
    assert "no fea" in limitations
    text = DOC.read_text(encoding="utf-8").lower()
    assert "34,23 kn" in text
    assert "aucun cliquet" in text
