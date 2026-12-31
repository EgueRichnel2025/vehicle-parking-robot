import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_compact_v2_mecanum_roller_thrust_washer_stack_v1.py"
SPEC = importlib.util.spec_from_file_location("thrust_stack_screen", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def load_source():
    return json.loads(MODULE.SOURCE.read_text(encoding="utf-8"))


def test_report_keeps_stationary_pin_and_rotating_roller_functions_separate():
    report = MODULE.evaluate(load_source())
    assert report["baseline"]["roller_count"] == 72
    assert report["baseline"]["pin_end_overhang_beyond_support_outer_face_each_side_mm"] == 0.0
    assert report["baseline"]["sleeve_is_unflanged"] is True
    assert any("separate functions" in item for item in report["limitations"])


def test_washer_stack_tolerance_screen_is_deterministic_and_conservative():
    report = MODULE.evaluate(load_source())
    rows = report["washer_stack_scenarios"]
    assert len(rows) == 7
    for row in rows:
        assert row["worst_case_residual_total_clearance_mm"] <= row["nominal_residual_total_clearance_mm"]
        assert row["best_case_residual_total_clearance_mm"] >= row["nominal_residual_total_clearance_mm"]
        assert row["passes_illustrative_min_clearance"] == (
            row["worst_case_residual_total_clearance_mm"] >= 0.10
        )
    assert report["scenarios_passing_illustrative_clearance_screen_mm"] == [0.1, 0.125]


def test_no_hardware_or_structural_approval_is_selected():
    report = MODULE.evaluate(load_source())
    assert report["decision"]["selected_washer"] is None
    assert report["decision"]["selected_carrier"] is None
    assert report["decision"]["selected_flanged_bushing"] is None
    assert report["status"].endswith("NO_THRUST_HARDWARE_SELECTED")
    assert any("ROB-02 and MOB-01 remain BLOCKED" in item for item in report["limitations"])


def test_pressure_sensitivity_is_arithmetic_only():
    report = MODULE.evaluate(load_source())
    pressures = report["pressure_sensitivities"]
    assert [row["illustrative_axial_load_N"] for row in pressures] == [50, 100, 250, 500, 1000]
    assert pressures[0]["mean_pressure_on_one_catalog_sleeve_end_face_MPa"] > 0
    assert pressures[-1]["mean_pressure_on_one_catalog_sleeve_end_face_MPa"] > pressures[0]["mean_pressure_on_one_catalog_sleeve_end_face_MPa"]
