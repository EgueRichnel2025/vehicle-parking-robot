#!/usr/bin/env python3
"""Single-catch end-of-stroke energy screen; idealized envelopes, not a component design."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE_CASE = "tr24x5_hydraulic_damper_quasisteady_v1"
CASE = "tr24x5_single_catch_endstop_energy_v1"
SOURCE = ROOT / "simulation/results" / SOURCE_CASE / f"{SOURCE_CASE}.json"
OUT = ROOT / "simulation/results" / CASE
G = 9.81
LOAD_N = 7063.2
LOAD_VERIFIED = False
CLEARANCES_MM = [0.5, 1.0, 2.0]
ABSORBER_STROKES_MM = [5.0, 10.0, 15.0, 20.0]
PLATEAU_FACTORS = [1.0, 1.25, 1.5]

def calculate_case(hydraulic, clearance_mm, stroke_mm, plateau_factor):
    mass = LOAD_N / G
    clearance_m = clearance_mm / 1000.0
    stroke_m = stroke_mm / 1000.0
    residual_v = hydraulic["residual_velocity_m_s"]
    residual_ke = hydraulic["residual_kinetic_energy_J"]
    # The latch is assumed to engage after the specified free clearance.
    # Gravity adds work during this clearance before the absorber begins.
    energy_at_engagement = residual_ke + LOAD_N * clearance_m
    engagement_v = math.sqrt(residual_v**2 + 2.0 * G * clearance_m)
    required_mean_resistance = LOAD_N + energy_at_engagement / stroke_m
    plateau_force = plateau_factor * required_mean_resistance
    net_deceleration = (plateau_force - LOAD_N) / mass
    stop_distance_m = energy_at_engagement / (plateau_force - LOAD_N)
    stop_time_s = engagement_v / net_deceleration
    spring_peak_force = 2.0 * required_mean_resistance
    return {
        "hydraulic_piston_area_mm2": hydraulic["piston_area_mm2"],
        "hydraulic_orifice_diameter_mm": hydraulic["orifice_diameter_mm"],
        "hydraulic_residual_velocity_m_s": residual_v,
        "hydraulic_residual_kinetic_energy_J": residual_ke,
        "latch_clearance_mm": clearance_mm,
        "absorber_available_stroke_mm": stroke_mm,
        "plateau_factor": plateau_factor,
        "load_N": LOAD_N,
        "load_verified": LOAD_VERIFIED,
        "single_catch_carries_full_load": True,
        "energy_at_absorber_engagement_J": energy_at_engagement,
        "absorber_entry_velocity_m_s": engagement_v,
        "required_mean_resistance_kN": required_mean_resistance / 1000.0,
        "ideal_constant_force_plateau_kN": plateau_force / 1000.0,
        "ideal_constant_force_stop_distance_mm": stop_distance_m * 1000.0,
        "ideal_constant_force_stop_time_ms": stop_time_s * 1000.0,
        "stroke_utilization": stop_distance_m / stroke_m,
        "linear_spring_end_force_kN": spring_peak_force / 1000.0,
        "linear_spring_end_force_note": "energy-storage comparison only; rebound not controlled",
        "stops_within_available_stroke": stop_distance_m <= stroke_m * (1.0 + 1e-10),
    }

def main():
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert source["load_verified"] is False
    assert source["case_count"] == 9
    rows = []
    for hydraulic in source["results"]:
        for clearance in CLEARANCES_MM:
            for stroke in ABSORBER_STROKES_MM:
                for factor in PLATEAU_FACTORS:
                    rows.append(calculate_case(hydraulic, clearance, stroke, factor))
    OUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUT / f"{CASE}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    worst_force = max(rows, key=lambda row: row["ideal_constant_force_plateau_kN"])
    worst_energy = max(rows, key=lambda row: row["energy_at_absorber_engagement_J"])
    max_spring = max(rows, key=lambda row: row["linear_spring_end_force_kN"])
    summary = {
        "case_count": len(rows),
        "source_hydraulic_case": SOURCE_CASE,
        "load_N": LOAD_N,
        "load_verified": LOAD_VERIFIED,
        "equivalent_mass_kg": LOAD_N / G,
        "equal_load_sharing_assumed": False,
        "single_catch_fault_case": True,
        "clearance_scenarios_mm": CLEARANCES_MM,
        "absorber_strokes_mm": ABSORBER_STROKES_MM,
        "plateau_factors": PLATEAU_FACTORS,
        "plateau_factor_definition": "exploratory force multiplier relative to the energy-balance mean resistance; not a code safety factor",
        "constant_force_model": "ideal instantaneous dissipative plateau; constant downward load during stopping",
        "spring_model": "linear elastic energy-storage comparison; rebound not modeled or controlled",
        "worst_ideal_plateau_case": worst_force,
        "worst_engagement_energy_case": worst_energy,
        "worst_linear_spring_case": max_spring,
        "results": rows,
        "limitations": [
            "Hydraulic input is a quasi-steady screening model with illustrative, unverified parameters.",
            "The 7,063.2 N load and equivalent mass P/g are hypothetical and not validated vehicle or axle loads.",
            "One catch carries the entire load; no equal sharing or redundancy credit is taken.",
            "The absorber force is an ideal rectangular plateau with instantaneous engagement; no real force-time or force-stroke curve is represented.",
            "Latch tooth/pin contact, frame compliance, local stress, buckling, welds, fasteners, fatigue, thermal effects and rebound dynamics are not modeled.",
            "The spring comparison stores rather than dissipates energy; independent damping and anti-rebound retention remain necessary.",
            "No material, component, geometry, safety factor or architecture is selected; no physical test, safety qualification or vehicle lifting is authorized."
        ]
    }
    (OUT / f"{CASE}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"cases={len(rows)}; source_cases={source['case_count']}; load={LOAD_N:.1f}N unverified; single catch carries full load")
    print("worst plateau:", json.dumps(worst_force, sort_keys=True))
    print("worst spring:", json.dumps(max_spring, sort_keys=True))
    print("stops within stroke:", sum(row["stops_within_available_stroke"] for row in rows), "/", len(rows))

if __name__ == "__main__":
    main()
