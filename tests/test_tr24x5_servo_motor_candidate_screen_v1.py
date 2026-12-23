# SPDX-License-Identifier: Apache-2.0
"""Tests for the documentary 48 V servo candidate screen."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_servo_motor_candidate_screen_v1.json"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_servo_motor_candidates_v1.py"
OUT = ROOT / "simulation/results/tr24x5_servo_motor_candidate_screen_v1/tr24x5_servo_motor_candidate_screen_v1.json"
CSV = ROOT / "simulation/results/tr24x5_servo_motor_candidate_screen_v1/tr24x5_servo_motor_candidate_ratio_screen_v1.csv"
DOC = ROOT / "docs/mechanical/tr24x5-servo-motor-candidate-screen-v1.md"

def load_module():
    spec = importlib.util.spec_from_file_location("servo_candidate_screen", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module

def test_candidates_are_documentary_only_and_not_selected():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "DOCUMENTARY_CANDIDATE_SCREEN_ONLY_NO_SELECTION"
    assert {m["model"] for m in data["motor_candidates"]} == {
        "SM0602GSL-KCY-BNV", "SM0803GSL-KCY-BNV"
    }
    assert all(value is False for value in data["decision_gates"].values())

def test_motor_specs_include_continuous_peak_speed_and_brake_data():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    m750 = next(m for m in data["motor_candidates"] if m["id"] == "M750")
    assert m750["rated_continuous_torque_Nm"] == 2.4
    assert m750["peak_torque_Nm"] == 7.2
    assert m750["rated_current_Arms"] == 19.2
    assert m750["maximum_mechanical_speed_rpm"] == 3900
    assert m750["continuous_stall_current_Arms"] == 21.7
    assert m750["continuous_stall_torque_Nm"] == 3.0
    assert m750["peak_current_Arms"] == 56.7
    assert m750["brake_holding_torque_Nm"] == 4.0
    assert m750["brake_source_revision_conflict"]["MBDV_hardware_manual_RevA_model_group_static_friction_torque_Nm"] == 3.2
    assert m750["brake_supply_voltage_VDC"] == 24

def test_drive_current_and_bus_limits_are_recorded():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    drive = next(d for d in data["drive_candidates"] if d["id"] == "D1")
    assert drive["input_main_bus_min_VDC"] == 24
    assert drive["input_main_bus_max_VDC"] == 60
    assert drive["continuous_output_current_Arms_per_axis"] == 20
    assert drive["motor_current_matching"]["M750_rated_current_Arms_exact_drawing"] == 19.2
    assert drive["motor_current_matching"]["M750_continuous_stall_current_Arms_exact_drawing"] == 21.7
    assert drive["peak_output_current_Arms_per_axis"] == 60

def test_ratio_screen_keeps_distinct_load_case_assumptions():
    result = load_module().build()
    assert result["screen_row_count"] == 2 * 4 * 4
    assert len({row["load_case_id"] for row in result["ratio_screen"]}) == 4
    assert all(row["service_factor_already_included"] for row in result["ratio_screen"] if row["load_case_id"].endswith("sf2"))

def test_750w_candidate_at_4_to_1_screens_within_rated_torque_for_720kg_case():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    row = next(
        row for row in result["ratio_screen"]
        if row["motor_id"] == "M750"
        and row["load_case_id"] == "mujoco_720kg_sf2"
        and row["ratio_motor_to_screw"] == 4.0
    )
    assert abs(row["motor_peak_speed_rpm"] - 2561.52) < 0.01
    assert abs(row["required_motor_torque_Nm"] - 1.65197) < 0.001
    assert row["torque_status"] == "WITHIN_RATED_CONTINUOUS_TORQUE_SCREEN"
    assert row["speed_status"] == "WITHIN_RATED_SPEED"

def test_750w_candidate_at_2_to_1_exceeds_continuous_torque_for_720kg_case():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    row = next(
        row for row in result["ratio_screen"]
        if row["motor_id"] == "M750"
        and row["load_case_id"] == "mujoco_720kg_sf2"
        and row["ratio_motor_to_screw"] == 2.0
    )
    assert row["required_motor_torque_Nm"] > row["rated_continuous_torque_Nm"]
    assert row["torque_status"] == "PEAK_TORQUE_REGION_DURATION_UNVERIFIED"

def test_400w_candidate_does_not_meet_720kg_continuous_torque_at_screened_ratios():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    rows = [
        row for row in result["ratio_screen"]
        if row["motor_id"] == "M400" and row["load_case_id"] == "mujoco_720kg_sf2"
    ]
    assert all(row["torque_status"] != "WITHIN_RATED_CONTINUOUS_TORQUE_SCREEN" for row in rows)

def test_no_brake_dynamic_stop_or_release_is_inferred():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    text = " ".join(data["limitations"]).lower()
    assert "not a validated independent mechanical lock" in text
    assert "prohibits using it for regular deceleration" in text

def test_csv_and_document_outputs_exist_and_preserve_caveats():
    rows = CSV.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 1 + 32
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("2,4 n·m", "4,0 n·m", "19,2 a rms", "21,7 a rms", "3,2 n·m", "4:1", "durée de pointe", "aucun composant n'est sélectionné"):
        assert phrase in text

def test_builder_reproduces_the_screen():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["screen_row_count"] == 32
