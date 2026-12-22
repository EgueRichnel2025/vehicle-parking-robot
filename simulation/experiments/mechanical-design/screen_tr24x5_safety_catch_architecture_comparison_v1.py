#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Comparative first-pass screen of three independent carriage safety catches.

This is a transparent parametric engineering screen, not a component design.
It deliberately treats each catch channel as capable of carrying the entire
single-fault event; no 50/50 sharing is assumed.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_safety_catch_architecture_comparison_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
DOC = ROOT / "docs/mechanical" / f"{CASE}.md"

# Same unverified wheel-load basis as the preceding full-stroke fall screen.
VEHICLE_MASS_KG = 1600.0
FRONT_STATIC_FRACTION = 0.60
DYNAMIC_FACTOR = 1.50
GRAVITY_M_S2 = 9.81
WHEEL_MASS_KG = VEHICLE_MASS_KG * FRONT_STATIC_FRACTION / 2.0 * DYNAMIC_FACTOR
WHEEL_LOAD_N = WHEEL_MASS_KG * GRAVITY_M_S2
# Context only: not substituted for the energy-balance input above.
PRIOR_MUJOCO_ONE_PAWL_PEAK_N = 34234.805

CAPTURE_CLEARANCE_MM = 0.5
STOPPING_DEFLECTIONS_MM = (0.5, 1.0, 2.0)
RACK_PITCHES_MM = (3.0, 5.0, 8.0, 10.0, 15.0, 20.0, 25.0)
LADDER_PITCHES_MM = (12.0, 16.0, 20.0, 25.0, 30.0)
RAIL_WIDTHS_MM = (60.0, 80.0, 100.0)
RAIL_THICKNESSES_MM = (8.0, 10.0, 12.0, 16.0)
PIN_DIAMETERS_MM = (8.0, 10.0, 12.0, 16.0, 20.0, 24.0)
FRICTION_COEFFICIENTS = (0.08, 0.12, 0.16, 0.20, 0.25, 0.30, 0.35)
CLAMP_SAFETY_FACTORS = (2.0, 3.0, 4.0)

# Existing illustrative fine-tooth geometry; emphatically not a chosen size.
VISUAL_TOOTH_WIDTH_MM = 32.0
VISUAL_TOOTH_ROOT_HEIGHT_MM = 2.2
VISUAL_TOOTH_OVERHANG_MM = 6.0


def arrest_event(drop_mm: float, deflection_mm: float, load_n: float = WHEEL_LOAD_N) -> dict:
    """Work-energy average arrest force: F*delta = P*(drop+delta)."""
    drop_m = drop_mm / 1000.0
    deflection_m = deflection_mm / 1000.0
    energy_j = load_n * drop_m
    average_force_n = load_n * (1.0 + drop_m / deflection_m)
    return {
        "free_drop_mm": round(drop_mm, 4),
        "stopping_deflection_mm": deflection_mm,
        "potential_energy_J": round(energy_j, 4),
        "average_arrest_force_N": round(average_force_n, 2),
        "single_catch_fault_force_N": round(average_force_n, 2),
        "equal_two_catch_sharing_assumed": False,
    }


def tooth_root_screen(force_n: float) -> dict:
    moment_nmm = force_n * VISUAL_TOOTH_OVERHANG_MM
    area_mm2 = VISUAL_TOOTH_WIDTH_MM * VISUAL_TOOTH_ROOT_HEIGHT_MM
    return {
        "force_N": round(force_n, 2),
        "visual_width_mm": VISUAL_TOOTH_WIDTH_MM,
        "visual_root_height_mm": VISUAL_TOOTH_ROOT_HEIGHT_MM,
        "visual_overhang_mm": VISUAL_TOOTH_OVERHANG_MM,
        "nominal_bending_MPa": round(
            6.0 * moment_nmm /
            (VISUAL_TOOTH_WIDTH_MM * VISUAL_TOOTH_ROOT_HEIGHT_MM**2), 3
        ),
        "nominal_max_rectangular_shear_MPa": round(1.5 * force_n / area_mm2, 3),
    }


def pin_ladder_screen(
    force_n: float,
    pitch_mm: float,
    clearance_mm: float,
    deflection_mm: float,
    rail_width_mm: float,
    rail_thickness_mm: float,
    pin_diameter_mm: float,
    capture_mode: str,
) -> dict:
    """One perforated rail and its own pin; one channel carries the full event."""
    edge_distance_mm = 2.0 * pin_diameter_mm
    pin_area_two_planes = 2.0 * math.pi * pin_diameter_mm**2 / 4.0
    bearing_area = pin_diameter_mm * rail_thickness_mm
    net_section_area = (rail_width_mm - pin_diameter_mm) * rail_thickness_mm
    tearout_ligament_mm = edge_distance_mm - pin_diameter_mm / 2.0
    tearout_area = 2.0 * tearout_ligament_mm * rail_thickness_mm
    interhole_ligament_mm = pitch_mm - pin_diameter_mm
    event = arrest_event(
        (pitch_mm / 2.0 if capture_mode == "two_rail_stagger_best_case" else pitch_mm)
        + clearance_mm,
        deflection_mm, force_n,
    )
    force = event["single_catch_fault_force_N"]
    return {
        "architecture": "through_pin_perforated_ladder",
        "capture_mode": capture_mode,
        "rail_pitch_mm": pitch_mm,
        "clearance_mm": clearance_mm,
        "stopping_deflection_mm": deflection_mm,
        "free_drop_mm": event["free_drop_mm"],
        "potential_energy_J": event["potential_energy_J"],
        "single_channel_arrest_force_N": force,
        "rail_width_mm": rail_width_mm,
        "rail_thickness_mm": rail_thickness_mm,
        "pin_diameter_mm": pin_diameter_mm,
        "assumed_end_distance_mm": edge_distance_mm,
        "interhole_ligament_mm": round(interhole_ligament_mm, 3),
        "pin_double_shear_average_MPa": round(force / pin_area_two_planes, 3),
        "rail_hole_bearing_average_MPa": round(force / bearing_area, 3),
        "rail_net_section_average_MPa": round(force / net_section_area, 3),
        "rail_end_tearout_average_MPa": round(force / tearout_area, 3),
        "pin_bending_checked": False,
        "hole_stress_concentration_checked": False,
    }


def clamp_screen(mu: float, safety_factor: float) -> dict:
    """Static hold requirement for one fail-safe clamp; no dynamic arrest claim."""
    normal_force_n = safety_factor * WHEEL_LOAD_N / mu
    return {
        "architecture": "spring_applied_friction_rail_clamp",
        "friction_coefficient_assumed": mu,
        "static_hold_safety_factor": safety_factor,
        "assumed_design_wheel_load_N": round(WHEEL_LOAD_N, 3),
        "required_normal_force_per_independent_clamp_N": round(normal_force_n, 2),
        "friction_capacity_at_required_preload_N": round(mu * normal_force_n, 2),
        "two_clamps_share_load_assumed": False,
        "dynamic_arrest_capacity_checked": False,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rack_rows = []
    for pitch in RACK_PITCHES_MM:
        for deflection in STOPPING_DEFLECTIONS_MM:
            event = arrest_event(pitch + CAPTURE_CLEARANCE_MM, deflection)
            rack_rows.append({
                "architecture": "rack_pawl",
                "capture_mode": "single_pawl_fault_case",
                "tooth_pitch_mm": pitch,
                "clearance_mm": CAPTURE_CLEARANCE_MM,
                **event,
                **tooth_root_screen(event["single_catch_fault_force_N"]),
            })

    ladder_rows = []
    for pitch in LADDER_PITCHES_MM:
        for width in RAIL_WIDTHS_MM:
            for thickness in RAIL_THICKNESSES_MM:
                for diameter in PIN_DIAMETERS_MM:
                    # Simple geometric admissibility filters only, not design rules.
                    if width <= diameter or pitch < diameter + 3.0:
                        continue
                    for deflection in STOPPING_DEFLECTIONS_MM:
                        for mode in (
                            "two_rail_stagger_best_case",
                            "one_rail_failed_single_channel",
                        ):
                            ladder_rows.append(pin_ladder_screen(
                                WHEEL_LOAD_N, pitch, CAPTURE_CLEARANCE_MM,
                                deflection, width, thickness, diameter, mode,
                            ))

    clamp_rows = [
        clamp_screen(mu, sf)
        for mu in FRICTION_COEFFICIENTS
        for sf in CLAMP_SAFETY_FACTORS
    ]

    # A common reference point anchors comparisons without selecting a design.
    rack_reference = next(
        row for row in rack_rows
        if row["tooth_pitch_mm"] == 3.0
        and row["stopping_deflection_mm"] == 1.0
    )
    ladder_fault_reference = next(
        row for row in ladder_rows
        if row["rail_pitch_mm"] == 20.0
        and row["rail_width_mm"] == 80.0
        and row["rail_thickness_mm"] == 8.0
        and row["pin_diameter_mm"] == 12.0
        and row["stopping_deflection_mm"] == 1.0
        and row["capture_mode"] == "one_rail_failed_single_channel"
    )
    clamp_reference = next(
        row for row in clamp_rows
        if row["friction_coefficient_assumed"] == 0.12
        and row["static_hold_safety_factor"] == 3.0
    )
    ladder_stagger_reference = next(
        row for row in ladder_rows
        if row["rail_pitch_mm"] == 20.0
        and row["rail_width_mm"] == 80.0
        and row["rail_thickness_mm"] == 8.0
        and row["pin_diameter_mm"] == 12.0
        and row["stopping_deflection_mm"] == 1.0
        and row["capture_mode"] == "two_rail_stagger_best_case"
    )

    summary = {
        "study": CASE,
        "status": "COMPARATIVE_CONCEPT_SCREEN_ONLY_NO_ARCHITECTURE_OR_COMPONENT_SELECTED",
        "load_basis": {
            "vehicle_mass_assumption_kg": VEHICLE_MASS_KG,
            "front_static_fraction_assumption": FRONT_STATIC_FRACTION,
            "dynamic_factor_assumption": DYNAMIC_FACTOR,
            "wheel_mass_scenario_kg": round(WHEEL_MASS_KG, 3),
            "wheel_load_N": round(WHEEL_LOAD_N, 3),
            "verified": False,
            "prior_simplified_mujoco_one_pawl_peak_N_context_only": PRIOR_MUJOCO_ONE_PAWL_PEAK_N,
            "prior_mujoco_peak_is_measured_or_rated": False,
        },
        "model_assumptions": {
            "capture_clearance_mm": CAPTURE_CLEARANCE_MM,
            "stopping_deflections_mm": list(STOPPING_DEFLECTIONS_MM),
            "arrest_force_method": "work-energy balance: average reaction times stopping deflection equals static wheel load times (free drop plus stopping deflection)",
            "rack_pawl_free_drop": "tooth pitch plus engagement clearance",
            "staggered_ladder_free_drop": "half pitch plus clearance only in ideal two-row geometric sequence; no load sharing credited",
            "single_rail_fault_free_drop": "full pitch plus clearance",
            "friction_clamp": "static holding preload only; no emergency dynamic arrest model",
            "load_sharing": "each single active catch/clamp is screened for the full channel load; no equal sharing is credited",
        },
        "case_counts": {
            "rack_pawl": len(rack_rows),
            "through_pin_ladder": len(ladder_rows),
            "spring_applied_clamp": len(clamp_rows),
        },
        "reference_cases": {
            "rack_pawl_3mm_pitch_0_5mm_clearance_1mm_deflection": rack_reference,
            "ladder_20mm_pitch_12mm_pin_80x8_1mm_deflection_one_rail_fault": ladder_fault_reference,
            "ladder_20mm_pitch_12mm_pin_80x8_1mm_deflection_two_row_stagger_best_case": ladder_stagger_reference,
            "clamp_mu_0_12_static_sf_3": clamp_reference,
        },
        "sensitivity_ranges": {
            "rack_pawl_average_arrest_force_N": [
                min(r["single_catch_fault_force_N"] for r in rack_rows),
                max(r["single_catch_fault_force_N"] for r in rack_rows),
            ],
            "ladder_single_rail_fault_pin_shear_MPa": [
                min(r["pin_double_shear_average_MPa"] for r in ladder_rows if r["capture_mode"] == "one_rail_failed_single_channel"),
                max(r["pin_double_shear_average_MPa"] for r in ladder_rows if r["capture_mode"] == "one_rail_failed_single_channel"),
            ],
            "clamp_required_normal_force_N": [
                min(r["required_normal_force_per_independent_clamp_N"] for r in clamp_rows),
                max(r["required_normal_force_per_independent_clamp_N"] for r in clamp_rows),
            ],
        },
        "limitations": [
            "The wheel load is inherited from unverified 1600 kg, 60 percent front axle and 1.50 dynamic-factor assumptions; verify the actual vehicle and per-wheel load before design.",
            "The 34.235 kN prior MuJoCo one-pawl peak is context only and is not substituted for the 7.063 kN wheel-load basis in this energy screen.",
            "Arrest forces are average energy-balance forces, not peak impact forces; stiffness, damping, contact waveform and structural compliance are absent.",
            "The staggered two-row ladder half-pitch capture interval is a geometric best case only; alignment, pin timing and load transfer need a kinematic model. Single-rail fault reverts to full pitch.",
            "Pin stresses assume ideal double shear. Pin bending, clearance, fatigue, pin retention, local bearing distribution, hole stress concentration and wear are not calculated.",
            "Rail net-section and end-tear-out values are elementary nominal averages, not code checks; edge distance, side margins and ligament values are only screening geometry.",
            "The rack-pawl tooth screen uses the existing illustrative 32 x 2.2 mm root and 6 mm overhang; it is not a proposed tooth size.",
            "Clamp preload uses assumed Coulomb friction coefficients and static hold only. Oil, water, dust, corrosion, wear, temperature and lining behavior can reduce friction; no dynamic brake timing or heat analysis is included.",
            "No material, allowable stress, factor of safety for structural members, supplier brake, pin, rail or actuator is selected.",
            "No FEA, fatigue, tolerance stack, proof test, destructive test or independent engineering review is performed.",
            "No manufacturing, vehicle lifting, loaded movement or service authorization is granted.",
        ],
        "outputs": {
            "csv": str(CSV.relative_to(ROOT)),
            "summary": str(SUMMARY.relative_to(ROOT)),
            "documentation": str(DOC.relative_to(ROOT)),
        },
    }

    all_rows = rack_rows + ladder_rows + clamp_rows
    fields = sorted({key for row in all_rows for key in row})
    with CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(all_rows)
    SUMMARY.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "study": CASE,
        "status": summary["status"],
        "wheel_load_N": round(WHEEL_LOAD_N, 2),
        "case_counts": summary["case_counts"],
        "rack_reference": rack_reference,
        "ladder_fault_reference": ladder_fault_reference,
        "ladder_stagger_reference": ladder_stagger_reference,
        "clamp_reference": clamp_reference,
        "sensitivity_ranges": summary["sensitivity_ranges"],
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
