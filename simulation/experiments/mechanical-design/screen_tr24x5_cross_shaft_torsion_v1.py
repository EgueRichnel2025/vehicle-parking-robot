#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Preliminary torsional screen for the TR24x5 paired-wheel cross shaft.

A solid round shaft is screened in pure torsion. The centre drive splits torque
into two equal-length branches; each branch drives one screw through an
illustrative 1:1 bevel stage. This is an analytical stiffness screen only.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_cross_shaft_torsion_v1"
OUT = ROOT / "simulation/results" / CASE
OUT.mkdir(parents=True, exist_ok=True)

SIZING_PATH = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
LEGACY_PATH = ROOT / "simulation/results/tr24x5_wedge_lift_physics_summary_v3.json"
SYNC_PATH = ROOT / "simulation/results/tr24x5_synchronized_drive_service_lock_v1/tr24x5_synchronized_drive_service_lock_v1.json"
GEOMETRY_PATH = ROOT / "cad/reports/robot/wheel_lift_drive_train_geometry_audit_v1.json"

G_STEEL_PA = 79.0e9  # generic steel shear modulus assumption; not a material selection
LEAD_M = 0.005
MEAN_THREAD_D_M = 0.021
THREAD_MU = 0.12
THREAD_HALF_ANGLE_RAD = math.radians(15.0)
WEDGE_ANGLE_RAD = math.radians(8.0)
WEDGE_MU = 0.12
ACTUATOR_ALLOWANCE = 1.25
BEARING_ALLOWANCE = 1.15
ARM_LOAD_FRACTION = 0.60
DIAMETERS_MM = [12, 14, 16, 18, 20, 22, 25, 30]
TORQUE_SCREEN_MULTIPLIER = 1.50


def solid_shaft(diameter_m: float, torque_nm: float, length_m: float) -> dict:
    if diameter_m <= 0 or length_m < 0 or torque_nm < 0:
        raise ValueError("Diameter must be positive and torque/length non-negative")
    polar_moment = math.pi * diameter_m**4 / 32.0
    shear_pa = 16.0 * torque_nm / (math.pi * diameter_m**3)
    twist_rad = torque_nm * length_m / (G_STEEL_PA * polar_moment)
    return {
        "diameter_mm": diameter_m * 1000.0,
        "torque_Nm": torque_nm,
        "length_mm": length_m * 1000.0,
        "polar_second_moment_mm4": polar_moment * 1e12,
        "max_nominal_shear_MPa": shear_pa / 1e6,
        "twist_deg": math.degrees(twist_rad),
        "twist_rad": twist_rad,
        "linear_screw_phase_mismatch_mm": LEAD_M * twist_rad / (2.0 * math.pi) * 1000.0,
    }


def build_report_data() -> dict:
    sizing = json.loads(SIZING_PATH.read_text(encoding="utf-8"))
    legacy = json.loads(LEGACY_PATH.read_text(encoding="utf-8"))
    sync = json.loads(SYNC_PATH.read_text(encoding="utf-8"))
    geometry = json.loads(GEOMETRY_PATH.read_text(encoding="utf-8"))

    a = sizing["assumptions"]
    axle = sizing["axle_loads"]
    wedge = sizing["wedge_actuator"]
    screw = sizing["screw"]

    lead_angle = math.atan(LEAD_M / (math.pi * MEAN_THREAD_D_M))
    thread_friction_angle = math.atan(THREAD_MU / math.cos(THREAD_HALF_ANGLE_RAD))
    wedge_friction_angle = math.atan(WEDGE_MU)
    thread_factor = math.tan(lead_angle + thread_friction_angle)
    wedge_factor = math.tan(WEDGE_ANGLE_RAD + wedge_friction_angle)

    worst_arm_load = axle["front_design_per_wheel_N"] * ARM_LOAD_FRACTION
    wedge_force = worst_arm_load * wedge_factor * ACTUATOR_ALLOWANCE
    torque_per_screw = (
        wedge_force * (MEAN_THREAD_D_M / 2.0) * thread_factor * BEARING_ALLOWANCE
    )

    # Validate the re-derived formula against the previously stored sizing output.
    if not math.isclose(torque_per_screw, wedge["two_wedge_screw_torque_Nm"] / 2.0,
                        rel_tol=1e-9, abs_tol=1e-9):
        raise AssertionError("Analytical screw torque no longer matches source sizing JSON")

    old_420kg = legacy["results"]
    old_corner_mass = legacy["simulation"]["rigid_supported_corner_mass_kg"]
    old_static_supported_mass = old_420kg["analytical_static_supported_mass_kg"]
    current_design_corner_mass = 720.0
    current_supported_mass = current_design_corner_mass + 15.0 + 6*0.20 + 2*0.45
    old_equal_share_torque = old_420kg["analytical_static_thread_torque_each_screw_Nm"]
    scaled_720kg_equal_share = old_equal_share_torque * current_supported_mass / old_static_supported_mass

    sync_case = sync["synchronization"]
    extra_wedge_resistance_N = sync_case["one_sided_wedge_resistance_N"]
    extra_torque_Nm = (
        extra_wedge_resistance_N * LEAD_M / (2.0 * math.pi)
        * thread_factor / math.tan(lead_angle)
    )

    shaft_audit = geometry["cross_shaft"]
    cross_shaft_physical_span_mm = float(shaft_audit["length_mm"])
    cross_shaft_branch_length_mm = 220.0  # centre input mesh to each screw output mesh station
    cross_shaft_end_overhang_each_mm = (cross_shaft_physical_span_mm / 2.0
                                        - cross_shaft_branch_length_mm)
    current_module = {
        "cross_shaft_total_span_mm": cross_shaft_physical_span_mm,
        "cross_shaft_branch_length_mm": cross_shaft_branch_length_mm,
        "cross_shaft_torque_path_total_mm": 2.0 * cross_shaft_branch_length_mm,
        "cross_shaft_end_overhang_each_mm": cross_shaft_end_overhang_each_mm,
        "input_shaft_length_mm": 181.38521110463165,
        "input_shaft_length_source": "wheel_lift_drive_train_geometry_audit_v1",
        "assumed_cross_shaft_diameter_mm": 18.0,
        "assumed_input_shaft_diameter_mm": 18.0,
        "gear_ratio_assumed": 1.0,
    }

    branch_torque = torque_per_screw
    input_torque = 2.0 * branch_torque
    branch_torque_screen = branch_torque * TORQUE_SCREEN_MULTIPLIER
    input_torque_screen = input_torque * TORQUE_SCREEN_MULTIPLIER

    sweep = []
    for d_mm in DIAMETERS_MM:
        d_m = d_mm / 1000.0
        branch_nominal = solid_shaft(d_m, branch_torque, 0.220)
        branch_screen = solid_shaft(d_m, branch_torque_screen, 0.220)
        input_nominal = solid_shaft(d_m, input_torque, current_module["input_shaft_length_mm"] / 1000.0)
        input_screen = solid_shaft(d_m, input_torque_screen, current_module["input_shaft_length_mm"] / 1000.0)
        differential_full = solid_shaft(d_m, branch_torque, 0.220)
        differential_disturbance = solid_shaft(d_m, extra_torque_Nm, 0.220)
        sweep.append({
            "diameter_mm": d_mm,
            "cross_branch_nominal": branch_nominal,
            "cross_branch_1p5x_screen": branch_screen,
            "longitudinal_input_nominal": input_nominal,
            "longitudinal_input_1p5x_screen": input_screen,
            "full_one_side_load_mismatch_mm": differential_full["linear_screw_phase_mismatch_mm"],
            "150N_one_side_resistance_mismatch_mm": differential_disturbance["linear_screw_phase_mismatch_mm"],
        })

    selected = next(x for x in sweep if x["diameter_mm"] == 18)
    return {
        "study": CASE,
        "status": "ANALYTICAL_PURE_TORSION_SCREEN_ONLY_NOT_A_SHAFT_OR_GEARBOX_RELEASE",
        "inputs": {
            "shear_modulus_GPa_assumed": G_STEEL_PA / 1e9,
            "material_status": "generic isotropic steel modulus assumption; no grade or allowable selected",
            "cross_shaft_total_span_mm": current_module["cross_shaft_total_span_mm"],
            "cross_shaft_branch_length_mm": current_module["cross_shaft_branch_length_mm"],
            "cross_shaft_torque_path_total_mm": current_module["cross_shaft_torque_path_total_mm"],
            "cross_shaft_end_overhang_each_mm": current_module["cross_shaft_end_overhang_each_mm"],
            "input_shaft_length_mm": current_module["input_shaft_length_mm"],
            "shaft_diameter_assumed_mm": current_module["assumed_cross_shaft_diameter_mm"],
            "gear_ratio_assumed": current_module["gear_ratio_assumed"],
            "screw_lead_mm": LEAD_M * 1000.0,
            "screw_mean_thread_diameter_mm_assumed": MEAN_THREAD_D_M * 1000.0,
            "thread_friction_coefficient_assumed": THREAD_MU,
            "wedge_friction_coefficient_assumed": WEDGE_MU,
            "actuator_allowance": ACTUATOR_ALLOWANCE,
            "bearing_allowance": BEARING_ALLOWANCE,
            "front_axle_design_load_N": axle["front_design_N"],
            "worst_arm_load_fraction": ARM_LOAD_FRACTION,
            "worst_arm_vertical_load_N": worst_arm_load,
        },
        "torque_reconciliation": {
            "old_420kg_mujoco_v3": {
                "corner_supported_mass_kg": old_corner_mass,
                "supported_mass_for_static_estimate_kg": old_static_supported_mass,
                "mean_thread_friction_corrected_screw_torque_Nm": old_420kg["mean_thread_friction_corrected_load_torque_each_Nm"],
                "analytical_static_screw_torque_Nm": old_420kg["analytical_static_thread_torque_each_screw_Nm"],
                "scope": "420 kg corner, nominal equal two-wedge sharing, no 0.12 wedge sliding-friction term in the static ramp estimate, no 1.25 actuator or 1.15 bearing allowances",
            },
            "same_old_formula_scaled_to_720kg": {
                "corner_design_mass_kg": current_design_corner_mass,
                "supported_mass_for_static_estimate_kg": current_supported_mass,
                "equal_share_screw_torque_Nm": scaled_720kg_equal_share,
                "scope": "old static equal-share estimate scaled by its full supported mass (including the same illustrative mechanism masses); not the current worst-case design",
            },
            "current_worst_arm_analytical": {
                "design_corner_wheel_load_N": axle["front_design_per_wheel_N"],
                "worst_arm_load_fraction": ARM_LOAD_FRACTION,
                "worst_arm_vertical_load_N": worst_arm_load,
                "wedge_force_N_including_allowance": wedge_force,
                "screw_torque_Nm_including_thread_and_bearing_allowance": torque_per_screw,
                "pair_screw_torque_Nm": input_torque,
                "scope": "60 percent of design wheel load on one arm; wedge friction, thread friction, 1.25 actuator allowance and 1.15 bearing allowance included",
            },
            "reconciliation_note": "The 0.699 N m mean result and 3.423 N m analytical result are not measurements of the same load case. Their payload, support sharing, wedge-friction treatment and allowances differ. The position controller effort in the newer synchronization CSV is not pure screw load torque and is not substituted here.",
        },
        "transmission_loads": {
            "one_screw_branch_design_torque_Nm": branch_torque,
            "pair_total_at_central_input_design_torque_Nm": input_torque,
            "one_screw_branch_1p5x_screen_torque_Nm": branch_torque_screen,
            "pair_total_at_central_input_1p5x_screen_torque_Nm": input_torque_screen,
            "one_side_150N_wedge_resistance_extra_screw_torque_Nm": extra_torque_Nm,
            "cross_shaft_branch_length_mm": current_module["cross_shaft_branch_length_mm"],
            "cross_shaft_total_physical_length_mm": current_module["cross_shaft_total_span_mm"],
            "cross_shaft_torque_path_total_mm": current_module["cross_shaft_torque_path_total_mm"],
            "cross_shaft_end_overhang_each_mm": current_module["cross_shaft_end_overhang_each_mm"],
            "longitudinal_input_shaft_length_mm": current_module["input_shaft_length_mm"],
            "assumed_ratio_each_bevel_stage": 1.0,
        },
        "assumed_18mm_shaft_results": {
            "cross_shaft_one_branch": selected["cross_branch_nominal"],
            "cross_shaft_one_branch_1p5x": selected["cross_branch_1p5x_screen"],
            "cross_shaft_full_one_side_design_imbalance": {
                "differential_torque_Nm": branch_torque,
                "screw_wedge_mismatch_mm": selected["full_one_side_load_mismatch_mm"],
            },
            "cross_shaft_150N_disturbance": {
                "differential_torque_Nm": extra_torque_Nm,
                "screw_wedge_mismatch_mm": selected["150N_one_side_resistance_mismatch_mm"],
            },
            "longitudinal_input_shaft": selected["longitudinal_input_nominal"],
            "longitudinal_input_shaft_1p5x": selected["longitudinal_input_1p5x_screen"],
        },
        "diameter_sweep": sweep,
        "interpretation": [
            "The 18 mm diameter remains an illustrative CAD assumption; the calculation does not select or qualify it.",
            "The physical cross-shaft span is read as 496 mm from the latest geometry audit; torque is carried over two 220 mm branches between the central and output bevel mesh stations, leaving 28 mm of physical shaft overhang beyond each output mesh station.",
            "The longitudinal input segment carries the sum of both screw branch torques in this ideal 1:1 architecture.",
            "Equal branch torques create common elastic twist but no first-order differential screw phase error in the symmetric model.",
            "The differential mismatch is calculated from the difference between branch torques, not from their sum.",
            "A 1.5 multiplier is an exploration scenario only, not a code-derived safety factor.",
        ],
        "limitations": [
            "Pure Saint-Venant torsion of a solid, uniform, circular shaft only.",
            "No bending, combined stress, keyway/spline stress concentration, shoulders, press fits, welds or local contact.",
            "No fatigue, buckling, critical speed, vibration, resonance, thermal effects, corrosion or manufacturing tolerance.",
            "No real bevel gear tooth geometry, ratio selection, efficiency, backlash, contact stress, lubrication or bearing life.",
            "No flexible shaft simulation or test; no validation of dynamic phase lag under impacts or seizure.",
            "The input torque calculation assumes an ideal 1:1 gear ratio and equal torque split.",
            "The generic shear modulus is not a material or allowable-stress selection.",
            "The 3.423 N m per-screw load is an unverified analytical sizing scenario, not a measured value.",
            "No motor or gearbox has been selected by this screen.",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / f"{CASE}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    csv_path = OUT / f"{CASE}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        fields = [
            "diameter_mm",
            "branch_torque_Nm",
            "branch_nominal_shear_MPa",
            "branch_nominal_twist_deg",
            "branch_nominal_mismatch_mm",
            "branch_1p5x_shear_MPa",
            "branch_1p5x_twist_deg",
            "input_pair_torque_Nm",
            "input_nominal_shear_MPa",
            "input_nominal_twist_deg",
            "input_1p5x_shear_MPa",
            "input_1p5x_twist_deg",
            "full_one_side_mismatch_mm",
            "150N_disturbance_mismatch_mm",
        ]
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        for row in data["diameter_sweep"]:
            b = row["cross_branch_nominal"]
            bs = row["cross_branch_1p5x_screen"]
            inp = row["longitudinal_input_nominal"]
            inps = row["longitudinal_input_1p5x_screen"]
            wr.writerow({
                "diameter_mm": row["diameter_mm"],
                "branch_torque_Nm": b["torque_Nm"],
                "branch_nominal_shear_MPa": b["max_nominal_shear_MPa"],
                "branch_nominal_twist_deg": b["twist_deg"],
                "branch_nominal_mismatch_mm": b["linear_screw_phase_mismatch_mm"],
                "branch_1p5x_shear_MPa": bs["max_nominal_shear_MPa"],
                "branch_1p5x_twist_deg": bs["twist_deg"],
                "input_pair_torque_Nm": inp["torque_Nm"],
                "input_nominal_shear_MPa": inp["max_nominal_shear_MPa"],
                "input_nominal_twist_deg": inp["twist_deg"],
                "input_1p5x_shear_MPa": inps["max_nominal_shear_MPa"],
                "input_1p5x_twist_deg": inps["twist_deg"],
                "full_one_side_mismatch_mm": row["full_one_side_load_mismatch_mm"],
                "150N_disturbance_mismatch_mm": row["150N_one_side_resistance_mismatch_mm"],
            })


def main() -> None:
    data = build_report_data()
    write_outputs(data)
    print(json.dumps({
        "status": data["status"],
        "screw_torque_Nm": data["transmission_loads"]["one_screw_branch_design_torque_Nm"],
        "pair_input_torque_Nm": data["transmission_loads"]["pair_total_at_central_input_design_torque_Nm"],
        "shaft18": data["assumed_18mm_shaft_results"],
        "outputs": {
            "json": str((OUT / f"{CASE}.json").relative_to(ROOT)),
            "csv": str((OUT / f"{CASE}.csv").relative_to(ROOT)),
        },
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
