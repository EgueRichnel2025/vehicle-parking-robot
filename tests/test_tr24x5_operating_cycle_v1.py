# SPDX-License-Identifier: Apache-2.0
"""Tests for the kinematic-only TR24x5 cycle reference generator."""
from __future__ import annotations

import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_operating_cycle_definition_v1.json"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/build_tr24x5_operating_cycle_v1.py"
OUT = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_v1.json"
TRACE = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_kinematic_trace_v1.csv"
FREQUENCY = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_frequency_scenarios_v1.csv"
SEGMENTS = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_segment_register_v1.csv"
AUDIT_SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_operating_cycle_v1.py"
AUDIT_OUT = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-operating-cycle-definition-v1.md"


def load_module():
    spec = importlib.util.spec_from_file_location("tr24x5_operating_cycle", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def profile(result, profile_id: str):
    return next(item for item in result["profile_summary"] if item["profile_id"] == profile_id)


def test_cycle_definition_keeps_all_operating_release_gates_closed():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "KINEMATIC_REFERENCE_PROFILE_ONLY_NO_APPROVED_OPERATING_CYCLE"
    assert all(value is False for value in data["decision_gates"].values())
    assert data["geometry_and_kinematics"]["legacy_cycle_elapsed_s"] == 23.0


def test_reference_geometry_and_screw_turns_are_consistent():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    geometry = data["geometry_and_kinematics"]
    assert geometry["screws_per_cassette"] == 2
    assert geometry["nominal_lead_mm_per_revolution"] == 5.0
    assert abs(geometry["wedge_horizontal_travel_mm"] / geometry["nominal_lead_mm_per_revolution"] - 56.923) < 1e-9


def test_builder_generates_two_profiles_and_4602_kinematic_rows():
    result = load_module().build()
    assert result["profile_count"] == 2
    assert result["samples_per_profile"] == 2301
    assert result["trace_row_count"] == 4602
    assert result["segment_row_count"] == 6
    assert result["frequency_scenario_row_count"] == 14


def test_legacy_cubic_profile_reproduces_the_historical_peak_speed():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    item = profile(result, "legacy_cubic_smoothstep")
    assert abs(item["screw_peak_speed_rpm"] - 640.384) < 0.01
    assert abs(item["motor_peak_speed_rpm_at_candidate_ratio"] - 2561.535) < 0.02
    assert item["motor_speed_status"] == "BELOW_RATED_SPEED"


def test_quintic_profile_has_25_percent_higher_peak_and_exceeds_rated_speed():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    cubic = profile(result, "legacy_cubic_smoothstep")
    quintic = profile(result, "quintic_zero_endpoint_acceleration")
    assert abs(quintic["screw_peak_speed_rpm"] / cubic["screw_peak_speed_rpm"] - 1.25) < 1e-9
    assert abs(quintic["motor_peak_speed_rpm_at_candidate_ratio"] - 3201.919) < 0.02
    assert quintic["motor_speed_status"] == "ABOVE_RATED_SPEED_BELOW_MECHANICAL_MAXIMUM"
    assert quintic["motor_peak_speed_rpm_at_candidate_ratio"] < quintic["motor_maximum_mechanical_speed_rpm"]


def test_quintic_minimum_duration_for_3000rpm_is_computed():
    result = json.loads(OUT.read_text(encoding="utf-8"))
    item = profile(result, "quintic_zero_endpoint_acceleration")
    assert abs(item["minimum_motion_time_to_keep_motor_peak_at_or_below_rated_speed_s"] - 8.53845) < 0.001


def test_quintic_endpoint_acceleration_is_zero_while_legacy_cubic_is_not():
    rows = list(csv.DictReader(TRACE.open(encoding="utf-8", newline="")))
    cubic_start = next(
        row for row in rows
        if row["profile_variant"] == "legacy_cubic_smoothstep" and row["time_s"] == "0.00"
    )
    quintic_start = next(
        row for row in rows
        if row["profile_variant"] == "quintic_zero_endpoint_acceleration" and row["time_s"] == "0.00"
    )
    assert abs(float(cubic_start["screw_angular_acceleration_rad_s2_target"])) > 30
    assert abs(float(quintic_start["screw_angular_acceleration_rad_s2_target"])) < 1e-9


def test_trace_contains_lift_upper_nonmotion_and_lower_segments():
    rows = list(csv.DictReader(TRACE.open(encoding="utf-8", newline="")))
    for profile_id in ("legacy_cubic_smoothstep", "quintic_zero_endpoint_acceleration"):
        segments = {row["segment_id"] for row in rows if row["profile_variant"] == profile_id}
        assert segments == {"LIFT", "UPPER_NON_MOTION", "LOWER"}
        top = next(
            row for row in rows
            if row["profile_variant"] == profile_id and row["time_s"] == "10.00"
        )
        assert top["operating_state"] == "NON_MOTION_STATE_UNALLOCATED"
        assert float(top["position_x_mm"]) == 284.615


def test_load_current_voltage_and_thermal_channels_remain_blank():
    with TRACE.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle)
        for index, row in enumerate(rows):
            for field in (
                "motor_torque_Nm", "gearbox_output_torque_Nm",
                "left_screw_torque_Nm", "right_screw_torque_Nm",
                "motor_current_Arms", "dc_bus_voltage_V",
                "motor_temperature_C", "gearbox_temperature_C",
            ):
                assert row[field] == ""
            if index >= 20:
                break


def test_left_right_speed_equality_is_labelled_as_target_not_measured_sync():
    with TRACE.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle)
        moving = next(row for row in rows if row["segment_id"] == "LIFT" and float(row["time_s"]) > 0.1)
    assert moving["left_screw_speed_rpm_target"] == moving["right_screw_speed_rpm_target"]
    assert moving["data_kind"] == "ANALYTIC_KINEMATIC_TARGET_NOT_MEASUREMENT"
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert "UNDEFINED_ARCHITECTURE_ASSUMPTION" in data["geometry_and_kinematics"]["post_gearbox_distribution_ratio_status"]


def test_frequency_sensitivity_adds_wait_after_the_23_second_reference_cycle():
    rows = list(csv.DictReader(FREQUENCY.open(encoding="utf-8", newline="")))
    row = next(
        item for item in rows
        if item["profile_variant"] == "legacy_cubic_smoothstep" and item["cycles_per_hour"] == "40"
    )
    assert float(row["cycle_period_s"]) == 90.0
    assert float(row["additional_inter_cycle_wait_s"]) == 67.0
    assert float(row["total_non_motion_time_per_cycle_s"]) == 74.0
    assert row["schedule_status"] == "SENSITIVITY_NOT_OPERATIONAL_REQUIREMENT"


def test_segment_register_keeps_brake_lock_and_load_unknown():
    rows = list(csv.DictReader(SEGMENTS.open(encoding="utf-8", newline="")))
    assert len(rows) == 6
    assert all(row["brake_command_state"] == "UNKNOWN" for row in rows)
    assert all(row["mechanical_lock_state"] == "UNDEFINED" for row in rows)
    assert all(row["load_torque_history"] == "MISSING" for row in rows)


def test_outputs_and_document_preserve_non_ncp_ready_caveats():
    assert len(TRACE.read_text(encoding="utf-8").splitlines()) == 4603
    assert len(FREQUENCY.read_text(encoding="utf-8").splitlines()) == 15
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in (
        "cycle d'exploitation non approuvé", "3 202 tr/min",
        "8,54 s", "couple moteur dans le temps", "ncp 5.0",
        "ne doit pas être confondu", "ou chargement n'est libéré",
    ):
        assert phrase in text



def test_cycle_dataset_audit_passes_without_opening_operating_release_gates():
    subprocess.run([sys.executable, str(AUDIT_SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = json.loads(AUDIT_OUT.read_text(encoding="utf-8"))
    assert result["audit_pass"] is True
    assert result["total_trace_rows"] == 4602
    assert result["status"] == "KINEMATIC_REFERENCE_DATASET_AUDITED_NO_OPERATING_APPROVAL"
    assert all(value is False for value in result["decision_gates"].values())


def test_builder_reproduces_reference_cycle_outputs():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    result = json.loads(OUT.read_text(encoding="utf-8"))
    assert result["trace_row_count"] == 4602
    assert result["decision_gates"]["operating_cycle_approved"] is False
