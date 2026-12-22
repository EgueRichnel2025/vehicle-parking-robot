#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric capture-geometry screen for a through-pin ladder catch.

The model separates hole pitch from the engagement lost-motion stack. It
screens the single-rail-fault case without load-sharing credit.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_pin_ladder_capture_optimization_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
DOC = ROOT / "docs/mechanical" / f"{CASE}.md"

# Historical design scenario only; not verified against the real vehicle.
VEHICLE_MASS_KG = 1600.0
FRONT_STATIC_FRACTION = 0.60
DYNAMIC_FACTOR = 1.50
G_M_S2 = 9.81
WHEEL_MASS_KG = VEHICLE_MASS_KG * FRONT_STATIC_FRACTION / 2.0 * DYNAMIC_FACTOR
WHEEL_LOAD_N = WHEEL_MASS_KG * G_M_S2
PRIOR_MUJOCO_PEAK_N_CONTEXT_ONLY = 34234.805

PITCHES_MM = (6.0, 8.0, 10.0, 12.0, 16.0, 20.0)
ENGAGEMENT_LOST_MOTION_MM = (0.10, 0.25, 0.50, 1.00)
STOPPING_DEFLECTIONS_MM = (0.5, 1.0, 2.0, 5.0)
PIN_DIAMETERS_MM = (4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 16.0)
RAIL_THICKNESSES_MM = (6.0, 8.0, 10.0, 12.0, 16.0)
RAIL_WIDTHS_MM = (40.0, 60.0, 80.0)
CLEVIS_SIDE_GAP_MM = 0.5

MODES = (
    ("two_row_stagger_best_case", 0.5),
    ("one_rail_failed_single_channel", 1.0),
)


def arrest_event(pitch_mm: float, mode_pitch_factor: float,
                 lost_motion_mm: float, deflection_mm: float) -> dict:
    """One catch carries full event; the output force is an average."""
    free_drop_mm = pitch_mm * mode_pitch_factor + lost_motion_mm
    drop_m = free_drop_mm / 1000.0
    deflection_m = deflection_mm / 1000.0
    energy_j = WHEEL_LOAD_N * drop_m
    average_force_n = WHEEL_LOAD_N * (1.0 + drop_m / deflection_m)
    return {
        "free_drop_mm": round(free_drop_mm, 4),
        "potential_energy_J": round(energy_j, 4),
        "average_arrest_force_N": round(average_force_n, 2),
    }


def screen_geometry(
    pitch_mm: float,
    lost_motion_mm: float,
    deflection_mm: float,
    pitch_factor: float,
    mode: str,
    pin_diameter_mm: float,
    rail_thickness_mm: float,
    rail_width_mm: float,
) -> dict:
    event = arrest_event(pitch_mm, pitch_factor, lost_motion_mm, deflection_mm)
    force_n = event["average_arrest_force_N"]

    # Simple idealized double-shear pin between two clevis support planes.
    pin_double_shear_area_mm2 = math.pi * pin_diameter_mm**2 / 2.0
    pin_shear_mpa = force_n / pin_double_shear_area_mm2

    # Nominal hole bearing and net-section averages in the single surviving rail.
    bearing_area_mm2 = pin_diameter_mm * rail_thickness_mm
    net_area_mm2 = (rail_width_mm - pin_diameter_mm) * rail_thickness_mm
    bearing_mpa = force_n / bearing_area_mm2
    net_section_mpa = force_n / net_area_mm2

    # Inter-hole shear-out screen: two nominal shear ligaments between holes.
    interhole_ligament_mm = pitch_mm - pin_diameter_mm
    tearout_area_mm2 = 2.0 * interhole_ligament_mm * rail_thickness_mm
    interhole_tearout_mpa = force_n / tearout_area_mm2

    # Approximate pin bending: distributed central plate bearing over t, with
    # each side gap g to the clevis support. Not a detailed pin-contact model.
    pin_moment_nmm = force_n * (rail_thickness_mm + 4.0 * CLEVIS_SIDE_GAP_MM) / 8.0
    pin_section_modulus_mm3 = math.pi * pin_diameter_mm**3 / 32.0
    pin_bending_mpa = pin_moment_nmm / pin_section_modulus_mm3

    side_ligament_mm = (rail_width_mm - pin_diameter_mm) / 2.0
    longitudinal_ligament_ratio = interhole_ligament_mm / pin_diameter_mm
    side_ligament_ratio = side_ligament_mm / pin_diameter_mm
    geometry_gate = (
        interhole_ligament_mm >= 0.5 * pin_diameter_mm
        and side_ligament_mm >= 1.0 * pin_diameter_mm
    )

    stresses = {
        "pin_double_shear_average_MPa": pin_shear_mpa,
        "pin_bending_nominal_MPa": pin_bending_mpa,
        "rail_hole_bearing_average_MPa": bearing_mpa,
        "rail_net_section_average_MPa": net_section_mpa,
        "rail_interhole_tearout_average_MPa": interhole_tearout_mpa,
    }
    governing_nominal = max(stresses.values())
    return {
        "architecture": "through_pin_perforated_ladder",
        "capture_mode": mode,
        "pitch_mm": pitch_mm,
        "pitch_factor": pitch_factor,
        "engagement_lost_motion_mm": lost_motion_mm,
        "stopping_deflection_mm": deflection_mm,
        **event,
        "single_channel_force_N": round(force_n, 2),
        "pin_diameter_mm": pin_diameter_mm,
        "rail_thickness_mm": rail_thickness_mm,
        "rail_width_mm": rail_width_mm,
        "clevis_side_gap_mm": CLEVIS_SIDE_GAP_MM,
        "interhole_ligament_mm": round(interhole_ligament_mm, 3),
        "side_ligament_mm": round(side_ligament_mm, 3),
        "interhole_ligament_to_pin_diameter": round(longitudinal_ligament_ratio, 3),
        "side_ligament_to_pin_diameter": round(side_ligament_ratio, 3),
        "simple_geometry_gate": geometry_gate,
        **{k: round(v, 3) for k, v in stresses.items()},
        "governing_nominal_screen_MPa": round(governing_nominal, 3),
        "pin_double_shear_assumed": True,
        "pin_bending_model": "simplified central distributed bearing between two clevis supports",
        "load_sharing_between_two_rails_assumed": False,
    }


def pareto_front(rows: list[dict]) -> list[dict]:
    """Non-dominated on lost drop and maximum nominal stress only."""
    candidates = []
    for row in rows:
        if not row["simple_geometry_gate"]:
            continue
        metrics = (row["free_drop_mm"], row["governing_nominal_screen_MPa"])
        dominated = any(
            other["free_drop_mm"] <= metrics[0]
            and other["governing_nominal_screen_MPa"] <= metrics[1]
            and (
                other["free_drop_mm"] < metrics[0]
                or other["governing_nominal_screen_MPa"] < metrics[1]
            )
            for other in rows
            if other is not row and other["simple_geometry_gate"]
        )
        if not dominated:
            candidates.append(row)
    candidates.sort(key=lambda r: (
        r["free_drop_mm"], r["governing_nominal_screen_MPa"]
    ))
    return candidates[:30]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    # Exclude geometries where the pin would overlap adjacent holes or the
    # rail side margin would be negative. Other geometric ratios remain flags.
    geometry_count = 0
    for pitch in PITCHES_MM:
        for pin_d in PIN_DIAMETERS_MM:
            if pitch <= pin_d:
                continue
            for width in RAIL_WIDTHS_MM:
                if width <= pin_d:
                    continue
                for thickness in RAIL_THICKNESSES_MM:
                    geometry_count += 1
                    for lost_motion in ENGAGEMENT_LOST_MOTION_MM:
                        for deflection in STOPPING_DEFLECTIONS_MM:
                            for mode, pitch_factor in MODES:
                                rows.append(screen_geometry(
                                    pitch, lost_motion, deflection,
                                    pitch_factor, mode, pin_d, thickness, width,
                                ))

    fault_rows = [
        r for r in rows
        if r["capture_mode"] == "one_rail_failed_single_channel"
    ]
    selected_comparison = [
        r for r in fault_rows
        if r["engagement_lost_motion_mm"] == 0.25
        and r["stopping_deflection_mm"] == 1.0
        and r["simple_geometry_gate"]
    ]
    pareto = pareto_front(selected_comparison)

    # Existing concept reference: 20 mm pitch, 12 mm pin, 8 mm rail,
    # 80 mm width, 0.5 mm lost motion, 1 mm stopping deflection.
    reference = next(
        r for r in rows
        if r["pitch_mm"] == 20.0
        and r["pin_diameter_mm"] == 12.0
        and r["rail_thickness_mm"] == 8.0
        and r["rail_width_mm"] == 80.0
        and r["engagement_lost_motion_mm"] == 0.5
        and r["stopping_deflection_mm"] == 1.0
        and r["capture_mode"] == "one_rail_failed_single_channel"
    )

    compact_reference = next(
        r for r in rows
        if r["pitch_mm"] == 8.0
        and r["pin_diameter_mm"] == 5.0
        and r["rail_thickness_mm"] == 12.0
        and r["rail_width_mm"] == 60.0
        and r["engagement_lost_motion_mm"] == 0.25
        and r["stopping_deflection_mm"] == 1.0
        and r["capture_mode"] == "one_rail_failed_single_channel"
    )

    summary = {
        "study": CASE,
        "status": "PARAMETRIC_GEOMETRY_SCREEN_ONLY_NO_PIN_OR_RAIL_SELECTED",
        "load_basis": {
            "vehicle_mass_assumption_kg": VEHICLE_MASS_KG,
            "front_static_fraction_assumption": FRONT_STATIC_FRACTION,
            "dynamic_factor_assumption": DYNAMIC_FACTOR,
            "wheel_mass_scenario_kg": round(WHEEL_MASS_KG, 3),
            "wheel_load_N": round(WHEEL_LOAD_N, 3),
            "verified": False,
            "prior_mujoco_peak_N_context_only": PRIOR_MUJOCO_PEAK_N_CONTEXT_ONLY,
            "mujoco_peak_used_in_energy_balance": False,
        },
        "sweeps": {
            "pitch_mm": list(PITCHES_MM),
            "engagement_lost_motion_mm": list(ENGAGEMENT_LOST_MOTION_MM),
            "stopping_deflection_mm": list(STOPPING_DEFLECTIONS_MM),
            "pin_diameter_mm": list(PIN_DIAMETERS_MM),
            "rail_thickness_mm": list(RAIL_THICKNESSES_MM),
            "rail_width_mm": list(RAIL_WIDTHS_MM),
            "modes": [m[0] for m in MODES],
            "clevis_side_gap_mm": CLEVIS_SIDE_GAP_MM,
        },
        "case_count": len(rows),
        "unique_geometries_before_clearance_and_stop_sweeps": geometry_count,
        "reference_existing_20mm_pitch_geometry": reference,
        "compact_8mm_pitch_screen_example": compact_reference,
        "single_rail_fault_pareto_at_0_25mm_lost_motion_1mm_deflection": pareto,
        "summary_ranges": {
            "single_rail_fault_free_drop_mm": [
                min(r["free_drop_mm"] for r in fault_rows),
                max(r["free_drop_mm"] for r in fault_rows),
            ],
            "single_rail_fault_average_arrest_force_N": [
                min(r["single_channel_force_N"] for r in fault_rows),
                max(r["single_channel_force_N"] for r in fault_rows),
            ],
            "geometry_gate_cases": sum(1 for r in fault_rows if r["simple_geometry_gate"]),
            "all_single_rail_fault_cases": len(fault_rows),
        },
        "method": {
            "free_drop": "full hole pitch plus engagement lost-motion stack for the one-rail-failed case; half pitch only for ideal two-row stagger with both rails available",
            "lost_motion_definition": "aggregate engagement lost motion / alignment stack; it is not the pin-to-hole diametral fit",
            "arrest_force": "average work-energy reaction: P*(drop+stopping_deflection)/stopping_deflection",
            "pin_shear": "ideal double shear across two planes",
            "pin_bending": "first-order simply-supported pin approximation with distributed bearing across rail thickness",
            "bearing": "single surviving rail carries the full channel force",
            "net_section": "average force divided by (rail width minus hole diameter) times rail thickness",
            "interhole_tearout": "average force divided by two shear ligaments of length (pitch minus hole diameter) times rail thickness",
            "pareto": "minimize free drop and the largest of the five nominal stress screens; no allowable stress or material strength is assumed",
        },
        "limitations": [
            "The 7.063 kN wheel load is derived from unverified 1600 kg vehicle, 60 percent front axle and 1.50 dynamic-factor assumptions.",
            "Arrest force is an average energy-balance force, not a peak impact force. Contact stiffness, compliance, damping and impact waveform are absent.",
            "The engagement lost-motion stack is an input sensitivity, not a tolerance design and not the pin-to-hole diametral clearance.",
            "The half-pitch stagger is only a best-case geometric interval when both rails are present and phased; the fault case uses full pitch.",
            "No load sharing between rails is credited. One surviving pin and rail carry the entire event.",
            "Pin shear assumes ideal double shear. The pin bending equation is a rough beam idealization; actual contact distribution, clevis compliance and pin support geometry require detailed analysis.",
            "Bearing, net-section and inter-hole tear-out are nominal averages; local plasticity, stress concentrations, edge distances, fatigue, wear and fracture are not analyzed.",
            "The simple geometry gate (inter-hole ligament at least 0.5 pin diameter and side ligament at least one pin diameter) is an exploratory geometry filter, not a design standard or strength criterion.",
            "No material, allowable stress, heat treatment, safety factor, pin retention feature, supplier component or actuator is selected.",
            "No FEA, fatigue, tolerance stack, proof test, destructive test or independent design review is performed.",
            "No manufacturing, vehicle lifting, loaded movement or service authorization is granted.",
        ],
        "outputs": {
            "csv": str(CSV.relative_to(ROOT)),
            "summary": str(SUMMARY.relative_to(ROOT)),
            "documentation": str(DOC.relative_to(ROOT)),
        },
    }

    fields = sorted({key for row in rows for key in row})
    with CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    SUMMARY.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "study": CASE,
        "status": summary["status"],
        "case_count": len(rows),
        "summary_ranges": summary["summary_ranges"],
        "reference_existing_20mm_pitch_geometry": reference,
        "compact_8mm_pitch_screen_example": compact_reference,
        "pareto_count": len(pareto),
        "pareto_first_10": pareto[:10],
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
