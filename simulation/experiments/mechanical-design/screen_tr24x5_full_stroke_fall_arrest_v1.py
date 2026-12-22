#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Energy and stopping-force screen for an independent TR24x5 carriage fall catch.

This is a parametric sensitivity study, not a tooth/root/contact design. The
720 kg corner load is inherited from an unverified historical vehicle scenario.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "simulation/results/tr24x5_full_stroke_fall_arrest_screen_v1"
SUMMARY = OUT / "tr24x5_full_stroke_fall_arrest_screen_v1.json"
CSV = OUT / "tr24x5_full_stroke_fall_arrest_screen_v1.csv"
DOC = ROOT / "docs/mechanical/tr24x5-full-stroke-fall-arrest-screen-v1.md"

VEHICLE_MASS_KG = 1600.0
FRONT_STATIC_FRACTION = 0.60
DYNAMIC_FACTOR = 1.50
VERTICAL_STROKE_MM = 40.0
DESIGN_WHEEL_MASS_KG = VEHICLE_MASS_KG * FRONT_STATIC_FRACTION / 2.0 * DYNAMIC_FACTOR
DESIGN_WHEEL_LOAD_N = DESIGN_WHEEL_MASS_KG * 9.81
TOOTH_PITCHES_MM = (2.0, 2.5, 3.0, 4.0, 5.0)
ENGAGEMENT_CLEARANCES_MM = (0.25, 0.50, 1.00)
STOPPING_DEFLECTIONS_MM = (0.5, 1.0, 2.0, 3.0)
FALL_SLACK_SENSITIVITY_MM = (2.0, 5.0, 10.0)


def arrest_row(pitch_mm: float, clearance_mm: float, deflection_mm: float) -> dict:
    free_drop_mm = pitch_mm + clearance_mm
    drop_m = free_drop_mm / 1000.0
    deflection_m = deflection_mm / 1000.0
    energy_j = DESIGN_WHEEL_LOAD_N * drop_m
    # Work balance: F_avg * delta = P * (free_drop + delta).
    avg_arrest_force_n = DESIGN_WHEEL_LOAD_N * (1.0 + drop_m / deflection_m)
    return {
        "tooth_pitch_mm": pitch_mm,
        "engagement_clearance_mm": clearance_mm,
        "max_free_drop_mm": round(free_drop_mm, 4),
        "stopping_deflection_mm": deflection_mm,
        "potential_energy_before_catch_J": round(energy_j, 4),
        "average_total_arrest_force_N": round(avg_arrest_force_n, 2),
        "average_force_per_catch_if_two_share_N": round(avg_arrest_force_n / 2.0, 2),
        "single_catch_fault_case_force_N": round(avg_arrest_force_n, 2),
        "tooth_positions_over_40mm_stroke": math.ceil(VERTICAL_STROKE_MM / pitch_mm) + 1 if pitch_mm > 0 else None,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [
        arrest_row(pitch, clearance, deflection)
        for pitch in TOOTH_PITCHES_MM
        for clearance in ENGAGEMENT_CLEARANCES_MM
        for deflection in STOPPING_DEFLECTIONS_MM
    ]
    slack_rows = []
    for slack_mm in FALL_SLACK_SENSITIVITY_MM:
        for deflection_mm in STOPPING_DEFLECTIONS_MM:
            row = arrest_row(0.0, slack_mm, deflection_mm)
            row["tether_slack_mm"] = slack_mm
            row["stopping_deflection_mm"] = deflection_mm
            slack_rows.append(row)

    # Show a reference sensitivity point without selecting a tooth pitch.
    reference = next(
        r for r in rows
        if r["tooth_pitch_mm"] == 3.0
        and r["engagement_clearance_mm"] == 0.5
        and r["stopping_deflection_mm"] == 1.0
    )
    p3_one_catch = [
        r for r in rows
        if r["tooth_pitch_mm"] == 3.0 and r["engagement_clearance_mm"] == 0.5
    ]
    one_side_failure_case = max(
        p3_one_catch, key=lambda r: r["average_total_arrest_force_N"]
    )
    summary = {
        "study": "tr24x5_full_stroke_fall_arrest_screen_v1",
        "case_count": len(rows),
        "status": "ENERGY_AND_FORCE_SENSITIVITY_ONLY_NO_CATCH_DESIGN_SELECTED",
        "load_basis": {
            "vehicle_mass_assumption_kg": VEHICLE_MASS_KG,
            "front_static_fraction_assumption": FRONT_STATIC_FRACTION,
            "dynamic_factor_assumption": DYNAMIC_FACTOR,
            "design_wheel_mass_kg": DESIGN_WHEEL_MASS_KG,
            "design_wheel_load_N": round(DESIGN_WHEEL_LOAD_N, 3),
            "load_basis_verified": False,
            "vertical_carriage_stroke_mm": VERTICAL_STROKE_MM,
        },
        "assumptions": {
            "catch_model": "one-way positive rack/pawl catch; maximum free drop approximated by tooth pitch plus engagement clearance",
            "stopping_model": "constant average arrest force over assumed structural stopping deflection; peak force will be higher and requires dynamic analysis",
            "two_catch_share": "ideal 50/50 force split shown only as a comparison; single-catch fault column assumes one catch carries the entire arrest event",
            "tooth_pitches_mm": list(TOOTH_PITCHES_MM),
            "engagement_clearances_mm": list(ENGAGEMENT_CLEARANCES_MM),
            "stopping_deflections_mm": list(STOPPING_DEFLECTIONS_MM),
            "tether_slack_sensitivity_mm": list(FALL_SLACK_SENSITIVITY_MM),
        },
        "reference_sensitivity": reference,
        "single_catch_fault_screen_at_3mm_pitch_0_5mm_clearance": {
            "worst_assumed_stopping_deflection_mm": one_side_failure_case["stopping_deflection_mm"],
            "free_drop_mm": one_side_failure_case["max_free_drop_mm"],
            "potential_energy_J": one_side_failure_case["potential_energy_before_catch_J"],
            "average_force_if_one_catch_carries_full_event_N": one_side_failure_case["single_catch_fault_case_force_N"],
        },
        "fall_slack_sensitivity": slack_rows,
        "architecture_requirements": [
            "Two independent rack/pawl channels are preferred for the next concept iteration, one on each side of the carriage.",
            "Each channel must be screened for the full single-catch fault load, not assumed to receive half the load.",
            "Pawls must be spring-biased toward engagement; powered actuation may retract them only during a controlled, load-supported lowering sequence.",
            "Upward travel may ratchet over an approach face; downward catch must seat against a positive stop face and must not depend on friction alone.",
            "Racks and catch anchors must be structurally independent of the TR24x5 screws, wedge followers and their local bearing supports.",
            "A local secondary catch must not share an unverified common weak crossmember or fastener set with the primary load path.",
            "Catch engagement and reset need independent state monitoring, but sensors are not substitutes for geometric engagement.",
            "Service dogs remain a separate raised-position static support; they do not replace the full-stroke catch.",
        ],
        "limitations": [
            "The 720 kg load comes from unverified 1,600 kg / 60% front / 1.5 dynamic-factor assumptions; it is not a measured vehicle load.",
            "Average arrest force is an energy balance, not a peak force prediction. Contact stiffness, impact waveform, tooth geometry, damping and structural compliance are absent.",
            "No rack/pawl geometry, material, tooth depth, root thickness, pawl pivot, spring, fastener, anchor or supplier component is selected.",
            "No finite-element analysis, fatigue analysis, tolerance analysis, fault injection or multibody catch simulation is included.",
            "A full-stroke catch on the cassette cannot protect against failure of the larger support arm or vehicle chassis unless the secondary load path is independent of those components too.",
            "No manufacturing, loaded movement, vehicle lifting or service authorization is granted.",
        ],
        "outputs": {
            "csv": str(CSV.relative_to(ROOT)),
            "summary": str(SUMMARY.relative_to(ROOT)),
            "documentation": str(DOC.relative_to(ROOT)),
        },
    }
    with CSV.open("w", newline="", encoding="utf-8") as stream:
        fields = list(rows[0])
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    summary_path = SUMMARY
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "load_N": round(DESIGN_WHEEL_LOAD_N, 2),
        "case_count": len(rows),
        "reference_pitch_mm": reference["tooth_pitch_mm"],
        "reference_clearance_mm": reference["engagement_clearance_mm"],
        "reference_energy_J": reference["potential_energy_before_catch_J"],
        "reference_avg_arrest_force_N": reference["average_total_arrest_force_N"],
        "reference_single_catch_fault_force_N": reference["single_catch_fault_case_force_N"],
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()