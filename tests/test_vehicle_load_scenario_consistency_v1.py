"""Regression checks for the legacy, explicitly unverified vehicle load scenario."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZING = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
REPORT = ROOT / "cad/reports/robot/wheel_lift_mechanism_report_v1.json"
LOAD_CASES = ROOT / "cad/reports/robot/data/wheel_lift_mechanism_load_cases_v1.csv"
ARM_GATE = ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json"


def close(actual, expected):
    assert math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-8)


def test_legacy_scenario_loads_follow_the_declared_assumptions():
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))
    a = sizing["assumptions"]
    loads = sizing["axle_loads"]
    g = 9.81

    assert math.isclose(a["front_static_load_fraction"] + a["rear_static_load_fraction"], 1.0)
    close(loads["front_static_N"], a["vehicle_mass_kg"] * g * a["front_static_load_fraction"])
    close(loads["rear_static_N"], a["vehicle_mass_kg"] * g * a["rear_static_load_fraction"])
    close(loads["front_design_N"], loads["front_static_N"] * a["dynamic_factor"])
    close(loads["rear_design_N"], loads["rear_static_N"] * a["dynamic_factor"])
    close(loads["front_design_per_wheel_N"], loads["front_design_N"] / 2)
    close(loads["rear_design_per_wheel_N"], loads["rear_design_N"] / 2)
    close(loads["front_nominal_per_arm_N"], loads["front_design_per_wheel_N"] / 2)
    close(loads["rear_nominal_per_arm_N"], loads["rear_design_per_wheel_N"] / 2)
    close(loads["front_imbalanced_per_arm_N"], loads["front_design_per_wheel_N"] * a["arm_load_imbalance_fraction"])
    close(loads["rear_imbalanced_per_arm_N"], loads["rear_design_per_wheel_N"] * a["arm_load_imbalance_fraction"])
    close(loads["controlling_design_arm_load_N"], max(loads["front_imbalanced_per_arm_N"], loads["rear_imbalanced_per_arm_N"]))


def test_load_case_csv_matches_the_sizing_report():
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    expected = sizing["axle_loads"]
    reported = report["sizing"]["axle_loads"]
    for key, value in expected.items():
        close(reported[key], value)

    with LOAD_CASES.open(newline="", encoding="utf-8") as stream:
        rows = {row["case"]: row for row in csv.DictReader(stream)}
    assert set(rows) == {"front", "rear"}
    for axle, prefix in (("front", "front"), ("rear", "rear")):
        row = rows[axle]
        for column, key in (
            ("axle_design_load_N", f"{prefix}_design_N"),
            ("wheel_design_load_N", f"{prefix}_design_per_wheel_N"),
            ("nominal_per_arm_N", f"{prefix}_nominal_per_arm_N"),
            ("imbalanced_per_arm_N", f"{prefix}_imbalanced_per_arm_N"),
        ):
            close(float(row[column]), expected[key])


def test_downstream_front_arm_gate_uses_the_same_controlling_scenario_load():
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))
    gate = json.loads(ARM_GATE.read_text(encoding="utf-8"))
    controlling = sizing["axle_loads"]["controlling_design_arm_load_N"]
    close(gate["load_basis"]["vertical_design_load_per_worst_arm_N"], controlling)
    close(gate["vertical_load_screen"]["total_vertical_design_load_N"], controlling)


def test_legacy_scenario_is_not_misrepresented_as_a_safety_release():
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))
    gate = json.loads(ARM_GATE.read_text(encoding="utf-8"))
    assert "must be verified" in sizing["assumptions"]["note"]
    assert gate["decision"]["current_v5_carriage_accepted_as_load_bearing"] is False
    assert gate["decision"]["loaded_motion_authorized"] is False
