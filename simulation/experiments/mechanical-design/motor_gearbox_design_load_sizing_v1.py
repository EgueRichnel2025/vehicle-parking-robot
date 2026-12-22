#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconcile the two-screw drive estimate at the 720 kg front-wheel scenario.

Inputs are read from the dedicated 720 kg MuJoCo sensitivity run. The result is
an engineering screening envelope only; no commercial motor is selected.
"""
from __future__ import annotations

import csv
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_front_design_load_720kg_v1"
SUMMARY = ROOT / "simulation/results" / CASE / "tr24x5_wedge_lift_physics_summary_v3.json"
MODEL = ROOT / "simulation/models/sensitivity" / CASE / "tr24x5_wedge_lift_mujoco_v3.xml"
LEGACY = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
OUT = ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.json"
CSV = ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.csv"

VEHICLE_MASS_KG = 1600.0
FRONT_FRACTION = 0.60
DYNAMIC_FACTOR = 1.50
SCREWS_PER_CASSETTE = 2
SERVICE_FACTOR = 2.0
TRANSMISSION_EFFICIENCY = 0.85
REDUCTION_RATIO = 2.0
REFERENCE_MOTOR_POWER_W = 500.0
REFERENCE_MOTOR_SPEED_RPM = 1500.0
DAMPING_CASES = (0.0, 0.002, 0.005, 0.010, 0.020)


def main() -> None:
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    legacy = json.loads(LEGACY.read_text(encoding="utf-8"))
    model_xml = ET.parse(MODEL).getroot()
    inertial = model_xml.find(".//body[@name='screw_left']/inertial")
    joint = model_xml.find(".//body[@name='screw_left']/joint[@name='screw_left_theta']")
    if inertial is None or joint is None:
        raise RuntimeError("Could not read screw inertia and damping from sensitivity MJCF")

    expected_corner_mass = VEHICLE_MASS_KG * FRONT_FRACTION / 2 * DYNAMIC_FACTOR
    expected_corner_load = expected_corner_mass * 9.81
    sim_mass = float(summary["simulation"]["rigid_supported_corner_mass_kg"])
    sim_load = float(summary["simulation"]["corner_load_N"])
    if not math.isclose(sim_mass, expected_corner_mass, abs_tol=1e-9):
        raise ValueError(f"Sensitivity mass {sim_mass} kg does not match {expected_corner_mass} kg")
    if not math.isclose(sim_load, expected_corner_load, abs_tol=1e-6):
        raise ValueError(f"Sensitivity load {sim_load} N does not match {expected_corner_load} N")
    if not summary.get("all_checks_passed", False):
        raise ValueError("The 720 kg sensitivity simulation did not pass all checks")

    mechanism = summary["mechanism"]
    results = summary["results"]
    speed_mean_rpm = float(mechanism["average_screw_speed_rpm"])
    speed_peak_rpm = speed_mean_rpm * 1.5
    omega_mean = speed_mean_rpm * 2 * math.pi / 60
    omega_peak = speed_peak_rpm * 2 * math.pi / 60
    peak_thread_torque = float(results["peak_thread_friction_corrected_load_torque_each_Nm"])
    mean_thread_torque = float(results["mean_thread_friction_corrected_load_torque_each_Nm"])
    screw_inertia = float(inertial.attrib["diaginertia"].split()[0])
    damping = float(joint.attrib.get("damping", "0"))
    travel_m = float(mechanism["wedge_horizontal_stroke_mm"]) / 1000
    lead_m = float(mechanism["lead_mm_per_revolution"]) / 1000
    turns = travel_m / lead_m
    theta_total = turns * 2 * math.pi
    lift_time = float(summary["simulation"]["lift_time_s"])
    alpha_peak = 6 * theta_total / lift_time**2
    inertia_torque = screw_inertia * alpha_peak
    motor_nominal_torque = REFERENCE_MOTOR_POWER_W / (REFERENCE_MOTOR_SPEED_RPM * 2 * math.pi / 60)

    def drive_row(damping_coefficient: float) -> dict:
        viscous_peak = damping_coefficient * omega_peak
        peak_each_total = peak_thread_torque + inertia_torque + viscous_peak
        design_pair_torque = SCREWS_PER_CASSETTE * peak_each_total * SERVICE_FACTOR
        motor_required_torque = design_pair_torque / (REDUCTION_RATIO * TRANSMISSION_EFFICIENCY)
        peak_power = design_pair_torque * omega_peak / TRANSMISSION_EFFICIENCY
        return {
            "assumed_screw_damping_Nm_s_rad": damping_coefficient,
            "viscous_peak_torque_each_Nm": round(viscous_peak, 4),
            "thread_peak_torque_each_Nm": round(peak_thread_torque, 4),
            "screw_inertia_torque_each_Nm": round(inertia_torque, 4),
            "combined_peak_torque_each_Nm": round(peak_each_total, 4),
            "design_output_torque_pair_Nm_after_service_factor": round(design_pair_torque, 4),
            "motor_peak_speed_rpm_at_2_to_1": round(speed_peak_rpm * REDUCTION_RATIO, 2),
            "motor_required_peak_torque_Nm_at_2_to_1": round(motor_required_torque, 4),
            "conservative_peak_motor_power_W": round(peak_power, 1),
            "reference_500W_1500rpm_motor_nominal_torque_Nm": round(motor_nominal_torque, 4),
            "nominal_torque_margin_percent": round((motor_nominal_torque / motor_required_torque - 1) * 100, 2),
        }

    sensitivity = [drive_row(c) for c in DAMPING_CASES]
    baseline = sensitivity[0]
    damping_design = sensitivity[-1]
    legacy_actuation = legacy["wedge_actuator"]
    legacy_ratio = 20.0
    legacy_motor = {
        "legacy_reported_pair_screw_torque_Nm": legacy_actuation["two_wedge_screw_torque_Nm"],
        "legacy_reported_motor_torque_before_gearbox_Nm": legacy_actuation["motor_torque_before_gearbox_Nm"],
        "legacy_reported_motor_nominal_torque_Nm": legacy_actuation["selected_motor_nominal_torque_Nm"],
        "legacy_reduction_ratio": legacy_ratio,
        "implied_motor_mean_speed_rpm": round(speed_mean_rpm * legacy_ratio, 2),
        "implied_motor_peak_speed_rpm": round(speed_peak_rpm * legacy_ratio, 2),
        "implied_gearbox_output_torque_from_0_75Nm_at_80pct_Nm": round(
            legacy_actuation["selected_motor_nominal_torque_Nm"] * legacy_ratio * 0.80, 3
        ),
        "status": "legacy analytical estimate; not reconciled with the later 2:1 / 500 W target",
    }

    data = {
        "study": "motor_gearbox_design_load_sizing_v1",
        "status": "PRELIMINARY_SCREEN_ONLY_NO_COMMERCIAL_MOTOR_SELECTED",
        "basis": {
            "vehicle_mass_assumption_kg": VEHICLE_MASS_KG,
            "front_static_fraction_assumption": FRONT_FRACTION,
            "dynamic_factor_assumption": DYNAMIC_FACTOR,
            "design_front_wheel_mass_kg": expected_corner_mass,
            "design_front_wheel_load_N": round(expected_corner_load, 3),
            "sensitivity_simulation_mass_kg": sim_mass,
            "sensitivity_simulation_load_N": round(sim_load, 3),
            "simulation_checks_passed": summary["all_checks_passed"],
            "single_corner_rigid_load_only": True,
        },
        "kinematics": {
            "screw_mean_speed_rpm": round(speed_mean_rpm, 2),
            "screw_peak_speed_rpm": round(speed_peak_rpm, 2),
            "motor_mean_speed_rpm_at_2_to_1": round(speed_mean_rpm * REDUCTION_RATIO, 2),
            "motor_peak_speed_rpm_at_2_to_1": round(speed_peak_rpm * REDUCTION_RATIO, 2),
            "screw_angular_acceleration_peak_rad_s2": round(alpha_peak, 4),
            "screw_rotational_inertia_kg_m2_from_mjcf": screw_inertia,
            "screw_inertia_torque_each_Nm": round(inertia_torque, 4),
        },
        "load_only_design_case": {
            **baseline,
            "mean_thread_torque_each_Nm": round(mean_thread_torque, 4),
            "mean_thread_power_pair_W": round(SCREWS_PER_CASSETTE * mean_thread_torque * omega_mean, 1),
            "service_factor": SERVICE_FACTOR,
            "transmission_efficiency_assumption": TRANSMISSION_EFFICIENCY,
            "reduction_ratio": REDUCTION_RATIO,
        },
        "uncalibrated_damping_sensitivity": {
            "mjcf_damping_Nm_s_rad": damping,
            "warning": "The damping coefficient is uncalibrated simulation input, not measured bearing loss. The screw inertia term is included consistently in every row.",
            "rows": sensitivity,
        },
        "legacy_v1_analytical_architecture": legacy_motor,
        "model_discrepancies_to_close": [
            "The legacy analytical builder applies wedge friction coefficient 0.12 and actuator allowance 1.25, and evaluates both screws at the 60% worst-arm load; the MuJoCo model uses an ideal prismatic wedge joint with 5 N frictionloss and a rolling follower. They are not the same friction/load model.",
            "The legacy builder uses a 20:1 / 80% motor-side conversion; the later motor sizing note uses a 2:1 / 85% common-drive target. Motor speed requirements differ materially.",
            "The v3 MuJoCo model controls two screws independently at equal references; a common mechanical shaft or timing belt is not modelled.",
            "The 225 mm lock pin activates ideal constraints; actual pin geometry, shear, bending, bearing and engagement tolerance remain unverified.",
            "The 500 W / 1500 rpm motor target does not have a checked supplier torque-speed curve, peak-current rating, thermal cycle or braking analysis.",
        ],
        "limitations": [
            "Vehicle mass, axle split and dynamic factor remain unverified historical assumptions.",
            "The 720 kg simulation is a single rigid corner payload, not a full vehicle with suspension, compliant tyre, pitch/roll or four-module load redistribution.",
            "Thread friction coefficient and lead geometry are analytical assumptions; actual screw/nut, lubrication and wear are not qualified.",
            "The result excludes measured guide, bearing, belt, coupling and gearbox losses and all drive inertias other than the screw.",
            "The service factor 2.0 and efficiency 85% are provisional, not standards-based or measured.",
            "No FEA, fatigue, weld, pin, roller, tyre contact pressure, stability or fabrication release is established by this analysis.",
        ],
        "source_files": {
            "sensitivity_summary": str(SUMMARY.relative_to(ROOT)),
            "sensitivity_mjcf": str(MODEL.relative_to(ROOT)),
            "legacy_analytical_sizing": str(LEGACY.relative_to(ROOT)),
        },
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(sensitivity[0]))
        writer.writeheader()
        writer.writerows(sensitivity)
    print(json.dumps({
        "design_front_wheel_load_N": round(expected_corner_load, 3),
        "720kg_peak_thread_torque_each_Nm": round(peak_thread_torque, 4),
        "screw_inertia_torque_each_Nm": round(inertia_torque, 4),
        "baseline_pair_output_torque_Nm": baseline["design_output_torque_pair_Nm_after_service_factor"],
        "required_motor_torque_at_2_to_1_Nm": baseline["motor_required_peak_torque_Nm_at_2_to_1"],
        "reference_500W_motor_nominal_torque_Nm": round(motor_nominal_torque, 4),
        "damping_0_02_pair_output_torque_Nm": damping_design["design_output_torque_pair_Nm_after_service_factor"],
        "damping_0_02_peak_power_W": damping_design["conservative_peak_motor_power_W"],
        "legacy_20_to_1_peak_motor_speed_rpm": legacy_motor["implied_motor_peak_speed_rpm"],
        "outputs": [str(OUT.relative_to(ROOT)), str(CSV.relative_to(ROOT))],
    }, indent=2))


if __name__ == "__main__":
    main()
