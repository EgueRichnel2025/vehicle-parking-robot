# SPDX-License-Identifier: Apache-2.0
"""Tests for the documentary TR24x5 planetary gearbox candidate screen."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_gearbox_candidate_screen_v1.json"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_gearbox_candidates_v1.py"
OUT = ROOT / "simulation/results/tr24x5_gearbox_candidate_screen_v1/tr24x5_gearbox_candidate_screen_v1.json"
CSV = ROOT / "simulation/results/tr24x5_gearbox_candidate_screen_v1/tr24x5_gearbox_candidate_ratio_screen_v1.csv"
DOC = ROOT / "docs/mechanical/tr24x5-gearbox-candidate-screen-v1.md"


def load_module():
    spec = importlib.util.spec_from_file_location("gearbox_candidate_screen", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def find_row(result, gearbox_id: str, case_id: str):
    return next(
        row for row in result["ratio_screen"]
        if row["gearbox_id"] == gearbox_id and row["load_case_id"] == case_id
    )


def test_candidates_are_documentary_and_all_release_gates_remain_closed():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "DOCUMENTARY_GEARBOX_CANDIDATE_SCREEN_ONLY_NO_SELECTION"
    assert {item["id"] for item in data["gearbox_candidates"]} == {
        "PLE040", "PLE060", "PLE080", "AB090"
    }
    assert all(value is False for value in data["decision_gates"].values())


def test_screen_contains_four_independent_historical_load_cases_per_candidate():
    result = load_module().build()
    assert result["candidate_count"] == 4
    assert result["load_case_count"] == 4
    assert result["screen_row_count"] == 16
    assert len({row["load_case_id"] for row in result["ratio_screen"]}) == 4
    assert all(
        row["service_factor_already_included"]
        for row in result["ratio_screen"]
        if row["load_case_id"].endswith("_sf2")
    )


def test_ratio_and_speeds_are_computed_from_existing_4_to_1_candidate():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["overall_reduction_ratio_motor_to_screw"] == 4.0
    assert abs(result["screw_output_peak_speed_rpm"] - 640.38) < 0.001
    assert abs(result["gearbox_input_peak_speed_rpm"] - 2561.52) < 0.001
    row = find_row(result, "PLE060", "mujoco_720kg_sf2")
    assert row["gearbox_input_peak_speed_rpm"] == 2561.52
    assert row["speed_status"] == "WITHIN_PUBLISHED_CONTINUOUS_OR_NOMINAL_INPUT_SPEED"


def test_neugart_ple_continuous_and_cyclic_torque_are_not_confused():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    candidates = {item["id"]: item for item in data["gearbox_candidates"]}
    assert candidates["PLE040"]["continuous_output_torque_Nm"] == 12.5
    assert candidates["PLE040"]["cyclic_output_torque_Nm"] == 15.0
    assert candidates["PLE060"]["continuous_output_torque_Nm"] == 23.0
    assert candidates["PLE060"]["cyclic_output_torque_Nm"] == 38.0
    assert candidates["PLE080"]["continuous_output_torque_Nm"] == 82.0
    assert candidates["PLE080"]["cyclic_output_torque_Nm"] == 115.0



def test_neugart_catalogue_application_data_is_preserved_for_ple060():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    ple060 = next(item for item in data["gearbox_candidates"] if item["id"] == "PLE060")
    assert ple060["maximum_output_torque_Nm"] == 60.0
    assert ple060["emergency_stop_output_torque_Nm"] == 80.0
    assert ple060["emergency_stop_torque_permitted_count_catalogue"] == 1000
    assert ple060["catalog_efficiency_one_stage_percent"] == 98.0
    assert ple060["catalog_service_life_h"] == 20000
    assert ple060["service_life_basis"].startswith("NCP application-specific")
    assert ple060["input_inertia_one_stage_kg_cm2_reference_clamp_min"] == 0.085
    assert ple060["input_inertia_one_stage_kg_cm2_reference_clamp_max"] == 0.149
    assert ple060["maximum_input_bending_moment_Nm"] == 12.0
    assert ple060["output_shaft_key_DIN6885_1"] == "5x5x25"


def test_emergency_stop_torque_is_a_separate_rating_from_continuous_and_cyclic():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    ple060 = next(item for item in data["gearbox_candidates"] if item["id"] == "PLE060")
    assert ple060["continuous_output_torque_Nm"] == 23.0
    assert ple060["cyclic_output_torque_Nm"] == 38.0
    assert ple060["maximum_output_torque_Nm"] == 60.0
    assert ple060["emergency_stop_output_torque_Nm"] == 80.0
    assert len({ple060[key] for key in ("continuous_output_torque_Nm", "cyclic_output_torque_Nm", "maximum_output_torque_Nm", "emergency_stop_output_torque_Nm")}) == 4


def test_ple060_has_19mm_nominal_clamp_option_but_no_flange_approval():
    row = find_row(json.loads(OUT.read_text(encoding="utf-8")), "PLE060", "mujoco_720kg_sf2")
    assert "NOMINAL_19MM_CLAMP_OPTION" in row["motor_shaft_interface_status"]
    assert row["flange_compatibility"] == "NOT_VERIFIED"
    assert row["catalog_continuous_output_torque_Nm"] == 23.0
    assert row["published_continuous_input_speed_rpm"] == 4500.0


def test_ple040_diameter_mismatch_is_explicit():
    row = find_row(json.loads(OUT.read_text(encoding="utf-8")), "PLE040", "mujoco_720kg_sf2")
    assert row["motor_shaft_interface_status"] == "NOMINAL_SHAFT_DIAMETER_MISMATCH_ADAPTER_REQUIRED"
    assert row["catalog_continuous_output_torque_Nm"] == 12.5


def test_ple080_input_speed_is_below_catalog_continuous_limit():
    row = find_row(json.loads(OUT.read_text(encoding="utf-8")), "PLE080", "mujoco_720kg_sf2")
    assert row["published_continuous_input_speed_rpm"] == 3750.0
    assert row["gearbox_input_peak_speed_rpm"] < row["published_continuous_input_speed_rpm"]
    assert row["standard_backlash_arcmin_max"] == 7.0


def test_ple040_uncalibrated_damping_case_is_close_to_continuous_rating():
    row = find_row(
        json.loads(OUT.read_text(encoding="utf-8")),
        "PLE040",
        "mujoco_720kg_damping002_sf2",
    )
    assert abs(row["required_to_catalog_rating_percent"] - 87.8528) < 0.01
    assert row["torque_status"] == "BELOW_CONTINUOUS_CATALOG_RATING_MINIMUM_PROXY_ONLY"


def test_apex_nominal_torque_is_not_promoted_to_continuous_rating():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    apex = next(item for item in data["gearbox_candidates"] if item["id"] == "AB090")
    assert apex["nominal_output_torque_Nm"] == 140.0
    assert apex["continuous_output_torque_Nm"] is None
    assert apex["maximum_output_radial_load_N_at_center_100rpm"] == 3250.0
    row = find_row(json.loads(OUT.read_text(encoding="utf-8")), "AB090", "mujoco_720kg_sf2")
    assert row["torque_status"] == "BELOW_NOMINAL_RATING_CONTINUOUS_DUTY_NOT_ESTABLISHED"
    assert "DESIGN_TOOL_MATCH_REQUIRED" in row["motor_shaft_interface_status"]


def test_aggregate_screw_torque_is_never_described_as_half_per_branch():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    limitations = " ".join(data["limitations"]).lower()
    assert "do not assume 50/50 torque sharing" in limitations
    assert "aggregate at the screws" in limitations
    assert "minimum comparison proxy" in limitations


def test_outputs_exist_and_document_keeps_non_selection_caveats():
    lines = CSV.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1 + 16
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in (
        "12,5 n·m", "23 n·m", "82 n·m", "38 n·m",
        "couple cyclique", "couple continu", "aucun réducteur n'est sélectionné",
        "19 h6", "50/50",
    ):
        assert phrase in text


def test_builder_reproduces_screen():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["screen_row_count"] == 16
