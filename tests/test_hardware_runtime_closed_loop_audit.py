# SPDX-License-Identifier: Apache-2.0
"""End-to-end fake-HAL audit of the complete vehicle mission runtime."""
from __future__ import annotations

import runpy

import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = runpy.run_path(
    str(ROOT / "simulation/experiments/mobility/audit_hardware_runtime_closed_loop_v1.py")
)
AUDIT_RESULT = AUDIT["run_audit"]()


def test_closed_loop_runtime_audit_passes_all_six_scenarios():
    result = AUDIT_RESULT
    assert result["all_passed"] is True
    assert result["scenario_count"] == 6
    assert result["passed_scenarios"] == 6


def test_closed_loop_nominal_mission_reaches_complete_through_runtime():
    result = AUDIT_RESULT
    nominal = result["summaries"][0]
    assert nominal["mission_phase"] == "COMPLETE"
    assert nominal["runtime_status"] == "RUNNING"
    assert nominal["lift_state"] == "RETRACTED"
    assert abs(nominal["completion_time_s"] - 18.6) < 1e-9
    assert nominal["telemetry_channels"] == 33
    assert nominal["cassette_command_count"] > 0
    assert nominal["wheel_command_count"] > 0


def test_closed_loop_runtime_latches_faults_and_reports_zero_speed_acknowledgement():
    result = AUDIT_RESULT
    fault_cases = result["summaries"][1:]
    assert all(case["passed"] for case in fault_cases)
    assert all(case["runtime_status"] == "FAULT" for case in fault_cases)
    assert all(case["drive_stop_acknowledged_on_fault"] for case in fault_cases)


def test_closed_loop_lock_link_and_estop_faults_reach_mission_fault_state():
    result = AUDIT_RESULT
    for case in (result["summaries"][1], result["summaries"][2], result["summaries"][5]):
        assert case["mission_phase"] == "FAULT"
        assert case["lift_state"] == "FAULT"
        assert case["lift_lock_commands_preserved"] is True


def test_closed_loop_runtime_only_faults_hold_mission_without_advancing_stale_feedback():
    result = AUDIT_RESULT
    for case in (result["summaries"][3], result["summaries"][4]):
        assert case["mission_phase"] == "TRANSPORT"
        assert case["mission_phase_held_when_runtime_rejects_feedback_or_io"] is True
        assert case["runtime_status"] == "FAULT"
        assert case["drive_stop_acknowledged_on_fault"] is True


def test_closed_loop_load_channels_are_dynamically_coupled_to_mecanum_acceleration():
    nominal = AUDIT_RESULT["summaries"][0]
    loads = nominal["static_corner_loads_n"]
    assert nominal["load_case_mass_kg"] == 1268.5
    assert sum(loads.values()) == pytest.approx(nominal["static_total_load_n"], abs=1e-6)
    assert nominal["static_total_load_n"] == pytest.approx(1268.5 * 9.80665, abs=1e-6)
    assert loads["FL"] == pytest.approx(loads["FR"], abs=1e-6)
    assert loads["RL"] == pytest.approx(loads["RR"], abs=1e-6)
    assert loads["FL"] > loads["RL"]
    assert nominal["max_abs_longitudinal_acceleration_m_s2"] > 0.1
    assert nominal["max_abs_lateral_acceleration_m_s2"] > 0.1
    assert nominal["support_equilibrium_loss_count"] == 0
    loaded_rows = [row for row in AUDIT_RESULT["rows"]
                   if row["case"] == "nominal_full_closed_loop_mission"
                   and row["mission_phase"] in ("LIFTING", "TRANSPORT", "WAIT_FOR_PARKING_SURFACE")]
    assert loaded_rows
    assert any(abs(row["FL_load_n"] - loads["FL"]) > 1.0 for row in loaded_rows)
    assert any(abs(row["FL_load_n"] - row["FR_load_n"]) > 1.0 for row in loaded_rows)


def test_closed_loop_per_wheel_traction_screen_is_feasible_with_documented_sensitivity_coefficients():
    nominal = AUDIT_RESULT["summaries"][0]
    assert nominal["traction_screen_violation_count"] == 0
    assert 0.0 < nominal["max_traction_utilization"] < 1.0
    assert nominal["minimum_traction_margin"] > 0.0
    assert len(nominal["peak_wheel_utilization"]) == 8
    assert all(0.0 <= value < 1.0
               for value in nominal["peak_wheel_utilization"].values())
    loaded_rows = [row for row in AUDIT_RESULT["rows"]
                   if row["case"] == "nominal_full_closed_loop_mission"
                   and row["mission_phase"] in ("TRANSPORT", "WAIT_FOR_PARKING_SURFACE")
                   and row["traction_feasible"]]
    assert loaded_rows
    assert all(
        row["traction_feasible"] is None
        for row in AUDIT_RESULT["rows"]
        if row["case"] == "nominal_full_closed_loop_mission"
        and row["mission_phase"] not in ("TRANSPORT", "WAIT_FOR_PARKING_SURFACE")
    )
    for platform in ("front", "rear"):
        for index in range(1, 5):
            wheel = f"{platform}_platform_W{index}"
            assert any(row[f"{wheel}_normal_n"] > 0.0 for row in loaded_rows)
            assert all(row[f"{wheel}_utilization"] < 1.0 for row in loaded_rows)
            assert all(row[f"{wheel}_output_torque_nm"] >= 0.0 for row in loaded_rows)
    assert nominal["max_wheel_output_torque_nm"] > 0.0
    assert nominal["wheel_output_torque_limit_configured"] is False
    assert all(
        abs(row["traction_allocation_residual_fx_n"]) < 1e-7
        and abs(row["traction_allocation_residual_fy_n"]) < 1e-7
        and abs(row["traction_allocation_residual_mz_nm"]) < 1e-7
        for row in loaded_rows
    )


def test_closed_loop_drive_envelope_sweeps_ratio_and_efficiency_without_claiming_motor_selection():
    summaries = AUDIT_RESULT["summaries"]
    assert all(case["drive_motor_limits_configured"] is False for case in summaries)
    for case in summaries:
        assert len(case["drive_envelope_sensitivity"]) == 24
        assert {item["reduction_ratio"] for item in case["drive_envelope_sensitivity"]} == {
            6.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0,
        }
        assert {item["gearbox_efficiency"] for item in case["drive_envelope_sensitivity"]} == {
            0.75, 0.85, 0.92,
        }

    nominal = summaries[0]["drive_envelope_sensitivity"]
    def point(ratio: float, efficiency: float):
        return next(
            item for item in nominal
            if item["reduction_ratio"] == ratio
            and item["gearbox_efficiency"] == efficiency
        )

    ratio_10 = point(10.0, 0.85)
    ratio_20 = point(20.0, 0.85)
    assert ratio_20["maximum_required_motor_torque_nm"] == pytest.approx(
        ratio_10["maximum_required_motor_torque_nm"] / 2.0
    )
    assert ratio_20["maximum_motor_speed_rpm"] == pytest.approx(
        ratio_10["maximum_motor_speed_rpm"] * 2.0
    )
    assert ratio_20["maximum_required_motor_mechanical_power_w"] == pytest.approx(
        ratio_10["maximum_required_motor_mechanical_power_w"]
    )
    lower_efficiency = point(10.0, 0.75)
    higher_efficiency = point(10.0, 0.92)
    assert lower_efficiency["maximum_required_motor_torque_nm"] > higher_efficiency[
        "maximum_required_motor_torque_nm"
    ]
    assert lower_efficiency["maximum_required_motor_mechanical_power_w"] > higher_efficiency[
        "maximum_required_motor_mechanical_power_w"
    ]
    assert lower_efficiency["maximum_motor_speed_rpm"] == higher_efficiency[
        "maximum_motor_speed_rpm"
    ]


def test_closed_loop_drive_duty_reports_rms_torque_and_energy_per_wheel():
    nominal = AUDIT_RESULT["summaries"][0]
    for sensitivity in nominal["drive_envelope_sensitivity"]:
        assert sensitivity["duty_sample_count"] > 0
        assert sensitivity["duty_duration_s"] == pytest.approx(
            sensitivity["duty_sample_count"] * AUDIT["DT_S"]
        )
        assert len(sensitivity["wheel_duty"]) == 8
        for wheel in sensitivity["wheel_duty"]:
            assert wheel["peak_motor_torque_nm"] >= wheel["rms_motor_torque_nm"]
            assert wheel["rms_motor_torque_nm"] >= 0.0
            assert wheel["mean_absolute_motor_torque_nm"] >= 0.0
            assert wheel["peak_motor_speed_rpm"] >= wheel["mean_absolute_motor_speed_rpm"]
            assert wheel["peak_motor_mechanical_power_w"] >= 0.0
            assert wheel["mechanical_energy_j"] >= 0.0

    baseline = next(
        item for item in nominal["drive_envelope_sensitivity"]
        if item["reduction_ratio"] == 10.0 and item["gearbox_efficiency"] == 0.85
    )
    assert any(
        wheel["rms_motor_torque_nm"] > 0.0
        and wheel["mechanical_energy_j"] > 0.0
        for wheel in baseline["wheel_duty"]
    )


def test_closed_loop_traction_results_carry_the_unresolved_mecanum_contact_geometry_gate():
    audit = AUDIT_RESULT["load_and_traction_model"]["mecanum_contact_geometry_audit"]
    assert audit["status"] == "BLOCKED_SIDE_PLATE_RIM_EXCEEDS_ROLLER_TREAD_ENVELOPE"
    assert audit["side_plate_radial_protrusion_mm"] == pytest.approx(2.8)
    assert audit["effective_rolling_radius_confirmed"] is False
