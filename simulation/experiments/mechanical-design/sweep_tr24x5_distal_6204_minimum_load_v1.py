#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sweep SKF distal-bearing minimum-load feasibility over lift time and oil viscosity."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCHITECTURE_JSON = ROOT / "simulation/results/tr24x5_screw_support_architectures_v1/tr24x5_screw_support_architectures_v1.json"
MOTOR_JSON = ROOT / "simulation/results/motor_gearbox_sizing_v1.json"
SIZING_JSON = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
OUT = ROOT / "simulation/results/tr24x5_distal_6204_minimum_load_v1"
OUT.mkdir(parents=True, exist_ok=True)

LIFT_TIMES_S = (5.0, 6.0, 8.0, 10.0, 12.0, 15.0, 16.0, 18.0, 20.0, 24.0, 30.0)
VISCOSITIES_MM2_S = (5.0, 7.5, 10.0, 12.0, 15.0, 20.0, 22.0, 32.0, 46.0, 68.0, 100.0, 150.0)
SMOOTHSTEP_PEAK_FACTOR = 1.5


def deep_groove_minimum_load_n(speed_rpm: float, viscosity_mm2_s: float, *, kr: float, mean_diameter_mm: float) -> float:
    """SKF deep-groove minimum radial load, returned in N."""
    if speed_rpm < 0 or viscosity_mm2_s <= 0 or kr <= 0 or mean_diameter_mm <= 0:
        raise ValueError("speed must be non-negative; viscosity, kr and diameter must be positive")
    load_kn = kr * ((viscosity_mm2_s * speed_rpm / 1000.0) ** (2.0 / 3.0)) * ((mean_diameter_mm / 100.0) ** 2)
    return load_kn * 1000.0


def maximum_allowable_viscosity_mm2_s(speed_rpm: float, actual_radial_load_n: float, *, kr: float, mean_diameter_mm: float) -> float:
    """Invert the SKF minimum-load equation for the limiting base-oil viscosity."""
    if speed_rpm <= 0 or actual_radial_load_n < 0 or kr <= 0 or mean_diameter_mm <= 0:
        raise ValueError("speed and bearing factors must be positive; radial load must be non-negative")
    if actual_radial_load_n == 0:
        return 0.0
    geometric = kr * (mean_diameter_mm / 100.0) ** 2
    return (1000.0 / speed_rpm) * ((actual_radial_load_n / 1000.0) / geometric) ** 1.5


def maximum_allowable_speed_rpm(viscosity_mm2_s: float, actual_radial_load_n: float, *, kr: float, mean_diameter_mm: float) -> float:
    """Invert the SKF minimum-load equation for the limiting shaft speed."""
    if viscosity_mm2_s <= 0 or actual_radial_load_n < 0 or kr <= 0 or mean_diameter_mm <= 0:
        raise ValueError("viscosity and bearing factors must be positive; radial load must be non-negative")
    if actual_radial_load_n == 0:
        return 0.0
    geometric = kr * (mean_diameter_mm / 100.0) ** 2
    return (1000.0 / viscosity_mm2_s) * ((actual_radial_load_n / 1000.0) / geometric) ** 1.5


def nu204_minimum_load_n(speed_rpm: float, *, kr: float, reference_speed_rpm: float, mean_diameter_mm: float) -> float:
    """SKF cylindrical-roller minimum radial load, returned in N."""
    load_kn = kr * (6.0 + 4.0 * speed_rpm / reference_speed_rpm) * (mean_diameter_mm / 100.0) ** 2
    return load_kn * 1000.0


def build() -> dict:
    architecture_data = json.loads(ARCHITECTURE_JSON.read_text(encoding="utf-8"))
    motor_data = json.loads(MOTOR_JSON.read_text(encoding="utf-8"))
    sizing_data = json.loads(SIZING_JSON.read_text(encoding="utf-8"))

    architecture = next(a for a in architecture_data["architectures"] if a["id"] == "C_double_row_3204A_plus_floating_6204")
    bearing = architecture_data["bearing_reference_data"]["SKF_6204"]
    nu204 = architecture_data["bearing_reference_data"]["SKF_NU_204_ECP"]
    actual_load = float(architecture["far_support_radial_load_N"])
    mean_diameter = (float(bearing["d_mm"]) + float(bearing["D_mm"])) / 2.0

    travel_mm = float(sizing_data["wedge_actuator"]["stroke_mm"])
    lead_mm_rev = float(sizing_data["screw"]["lead_mm"])
    turns = travel_mm / lead_mm_rev
    baseline = motor_data["kinematics"]
    baseline_mean = float(baseline["screw_mean_speed_rpm"])
    baseline_peak = float(baseline["screw_peak_speed_rpm"])
    baseline_time = turns * 60.0 / baseline_mean
    derived_peak_factor = baseline_peak / baseline_mean

    duration_rows = []
    matrix_rows = []
    for duration in LIFT_TIMES_S:
        mean_rpm = turns * 60.0 / duration
        peak_rpm = mean_rpm * SMOOTHSTEP_PEAK_FACTOR
        limit_viscosity_mean = maximum_allowable_viscosity_mm2_s(mean_rpm, actual_load, kr=float(bearing["kr"]), mean_diameter_mm=mean_diameter)
        limit_viscosity_peak = maximum_allowable_viscosity_mm2_s(peak_rpm, actual_load, kr=float(bearing["kr"]), mean_diameter_mm=mean_diameter)
        duration_rows.append({
            "lift_time_s": duration,
            "screw_turns": turns,
            "mean_screw_speed_rpm": mean_rpm,
            "peak_screw_speed_rpm": peak_rpm,
            "max_viscosity_at_mean_speed_mm2_s": limit_viscosity_mean,
            "max_viscosity_at_peak_speed_mm2_s": limit_viscosity_peak,
            "limiting_speed_basis": "smoothstep peak = 1.5 x mean",
        })
        for viscosity in VISCOSITIES_MM2_S:
            min_load_mean = deep_groove_minimum_load_n(mean_rpm, viscosity, kr=float(bearing["kr"]), mean_diameter_mm=mean_diameter)
            min_load_peak = deep_groove_minimum_load_n(peak_rpm, viscosity, kr=float(bearing["kr"]), mean_diameter_mm=mean_diameter)
            ratio = actual_load / min_load_peak if min_load_peak else math.inf
            matrix_rows.append({
                "lift_time_s": duration,
                "viscosity_mm2_s": viscosity,
                "mean_speed_rpm": mean_rpm,
                "peak_speed_rpm": peak_rpm,
                "actual_distal_radial_load_N": actual_load,
                "minimum_load_at_mean_speed_N": min_load_mean,
                "minimum_load_at_peak_speed_N": min_load_peak,
                "actual_over_minimum_at_peak": ratio,
                "meets_minimum_at_peak": actual_load >= min_load_peak,
            })

    current_mean = baseline_mean
    current_peak = baseline_peak
    current_limit_mean = maximum_allowable_viscosity_mm2_s(current_mean, actual_load, kr=float(bearing["kr"]), mean_diameter_mm=mean_diameter)
    current_limit_peak = maximum_allowable_viscosity_mm2_s(current_peak, actual_load, kr=float(bearing["kr"]), mean_diameter_mm=mean_diameter)
    nu_min_mean = nu204_minimum_load_n(current_mean, kr=float(nu204["kr"]), reference_speed_rpm=float(nu204["reference_speed_rpm"]), mean_diameter_mm=mean_diameter)
    nu_min_peak = nu204_minimum_load_n(current_peak, kr=float(nu204["kr"]), reference_speed_rpm=float(nu204["reference_speed_rpm"]), mean_diameter_mm=mean_diameter)

    return {
        "study": "tr24x5_distal_6204_minimum_load_v1",
        "status": "PARAMETRIC_MINIMUM_LOAD_SCREEN_NOT_BEARING_VALIDATION",
        "source_inputs": {
            "architecture_study": str(ARCHITECTURE_JSON.relative_to(ROOT)),
            "motor_gearbox_study": str(MOTOR_JSON.relative_to(ROOT)),
            "mechanism_sizing": str(SIZING_JSON.relative_to(ROOT)),
        },
        "kinematics": {
            "wedge_horizontal_travel_mm": travel_mm,
            "screw_lead_mm_per_rev": lead_mm_rev,
            "screw_turns_per_lift": turns,
            "baseline_lift_time_s_from_motor_json": baseline_time,
            "baseline_mean_speed_rpm_from_motor_json": baseline_mean,
            "baseline_peak_speed_rpm_from_motor_json": baseline_peak,
            "baseline_peak_to_mean_factor": derived_peak_factor,
            "sweep_peak_to_mean_factor": SMOOTHSTEP_PEAK_FACTOR,
        },
        "distal_support": {
            "candidate": "SKF 6204, outer ring proposed to slide axially in an extended housing seat",
            "actual_radial_reaction_N": actual_load,
            "bearing_reference": bearing,
            "mean_diameter_mm": mean_diameter,
            "viscosity_interpretation": "Use the lubricant base-oil kinematic viscosity at the actual bearing operating temperature; nominal ISO VG grade alone is not the input.",
        },
        "baseline_8s_screen": {
            "mean_speed_rpm": current_mean,
            "peak_speed_rpm": current_peak,
            "max_viscosity_at_mean_speed_mm2_s": current_limit_mean,
            "max_viscosity_at_peak_speed_mm2_s": current_limit_peak,
            "6204_minimum_load_at_10cSt_peak_N": deep_groove_minimum_load_n(current_peak, 10.0, kr=float(bearing["kr"]), mean_diameter_mm=mean_diameter),
            "6204_minimum_load_at_15cSt_peak_N": deep_groove_minimum_load_n(current_peak, 15.0, kr=float(bearing["kr"]), mean_diameter_mm=mean_diameter),
            "NU204_minimum_load_at_mean_speed_N": nu_min_mean,
            "NU204_minimum_load_at_peak_speed_N": nu_min_peak,
            "NU204_actual_over_minimum_at_peak": actual_load / nu_min_peak,
        },
        "duration_sweep": duration_rows,
        "viscosity_speed_matrix": matrix_rows,
        "limitations": [
            "The distal radial reaction is inherited from a linear Euler-Bernoulli beam model with idealized radial supports.",
            "The SKF minimum-load equation is only a screening condition; it does not establish bearing life, lubrication sufficiency or suitability of a sliding outer-ring fit.",
            "Use the base-oil viscosity at operating temperature for grease-lubricated bearings; actual lubricant, operating temperature and duty cycle are unknown.",
            "The 1.5 peak/mean factor is inherited from the existing smoothstep motion profile, not measured motion.",
            "The motor sizing baseline itself remains preliminary and does not resolve all mechanical loss or torque-model discrepancies.",
            "No bearing internal contact analysis, ISO 281 modified life, SKF SimPro calculation, housing stiffness, anti-creep design or physical test is included.",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_distal_6204_minimum_load_v1.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (OUT / "lift_time_sensitivity.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(data["duration_sweep"][0]))
        writer.writeheader(); writer.writerows(data["duration_sweep"])
    with (OUT / "viscosity_speed_matrix.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(data["viscosity_speed_matrix"][0]))
        writer.writeheader(); writer.writerows(data["viscosity_speed_matrix"])


def main() -> None:
    data = build()
    write_outputs(data)
    print(json.dumps({"baseline_8s_screen": data["baseline_8s_screen"], "outputs": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
