#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Contact-pressure sensitivity for the TR24x5 rack/pawl retention interface.

Sphere-on-flat Hertz values are only mathematical screening values. The
current 0.75 mm tip may violate the small-contact assumptions; no material or
contact design is selected by this script.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_rack_pawl_contact_pressure_screen_v1"
OUT = ROOT / "simulation/results" / CASE
CSV_HERTZ = OUT / f"{CASE}_hertz.csv"
CSV_FLAT = OUT / f"{CASE}_flat_pad.csv"
SUMMARY = OUT / f"{CASE}.json"
DOC = ROOT / "docs/mechanical" / "tr24x5-rack-pawl-contact-pressure-screen-v1.md"

LOAD_N = 34234.805  # previous V1 one-active-pawl contact peak; not rated
CURRENT_TIP_RADIUS_MM = 0.75
TIP_RADII_MM = (0.75, 2.0, 4.0, 8.0, 12.0, 16.0, 24.0, 32.0)
EFFECTIVE_MODULI_GPA = (50.0, 80.0, 115.0, 160.0)

# Rectangular nominal projected pad areas; these do not imply full uniform contact.
FLAT_PAD_SIZES_MM = (
    (4.0, 4.0),
    (8.0, 8.0),
    (12.0, 10.0),
    (16.0, 12.0),
    (20.0, 16.0),
)


def hertz_sphere_on_flat(force_n: float, radius_mm: float, effective_modulus_gpa: float) -> dict:
    if min(force_n, radius_mm, effective_modulus_gpa) <= 0:
        raise ValueError("Load, radius and effective modulus must be positive")
    radius_m = radius_mm / 1000.0
    effective_modulus_pa = effective_modulus_gpa * 1e9
    contact_radius_m = (3.0 * force_n * radius_m / (4.0 * effective_modulus_pa)) ** (1.0 / 3.0)
    peak_pressure_pa = 3.0 * force_n / (2.0 * math.pi * contact_radius_m**2)
    approach_m = contact_radius_m**2 / radius_m
    return {
        "load_N": round(force_n, 3),
        "sphere_radius_mm": radius_mm,
        "effective_modulus_GPa": effective_modulus_gpa,
        "hertz_contact_radius_mm": round(contact_radius_m * 1000.0, 5),
        "hertz_peak_pressure_MPa": round(peak_pressure_pa / 1e6, 2),
        "hertz_approach_mm": round(approach_m * 1000.0, 6),
        "contact_radius_to_sphere_radius_ratio": round(contact_radius_m / radius_m, 5),
        "small_contact_assumption_requires_review": contact_radius_m / radius_m > 0.1,
    }


def flat_pad_pressure(force_n: float, width_mm: float, length_mm: float) -> dict:
    area_mm2 = width_mm * length_mm
    return {
        "load_N": round(force_n, 3),
        "nominal_pad_width_mm": width_mm,
        "nominal_pad_length_mm": length_mm,
        "projected_area_mm2": round(area_mm2, 3),
        "nominal_average_projected_pressure_MPa": round(force_n / area_mm2, 3),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    hertz_rows = [
        hertz_sphere_on_flat(LOAD_N, radius, modulus)
        for radius in TIP_RADII_MM
        for modulus in EFFECTIVE_MODULI_GPA
    ]
    flat_rows = [
        flat_pad_pressure(LOAD_N, width, length)
        for width, length in FLAT_PAD_SIZES_MM
    ]
    current_hertz = hertz_sphere_on_flat(LOAD_N, CURRENT_TIP_RADIUS_MM, 115.0)
    summary = {
        "study": CASE,
        "status": "CONTACT_PRESSURE_SENSITIVITY_ONLY_NO_PAD_OR_MATERIAL_SELECTED",
        "load_input": {
            "single_pawl_model_peak_N": LOAD_N,
            "source": "tr24x5_one_way_rack_pawl_tooth_profile_v1",
            "measured_or_rated": False,
            "moving_mass_scenario_kg": 720.0,
            "moving_mass_scenario_verified": False,
        },
        "hertz_sphere_on_flat": {
            "formula_contact_radius": "a = (3 F R / 4 E*)^(1/3)",
            "formula_peak_pressure": "p0 = 3 F / (2 pi a^2)",
            "formula_approach": "delta = a^2 / R",
            "current_tip_at_115_GPa": current_hertz,
            "effective_moduli_sweep_GPa": list(EFFECTIVE_MODULI_GPA),
            "tip_radii_sweep_mm": list(TIP_RADII_MM),
            "case_count": len(hertz_rows),
            "interpretation": "The a/R ratio is reported to indicate whether the small-contact Hertz assumptions need review; do not treat these values as a valid stress prediction when the ratio is large.",
        },
        "flat_pad_projected_pressure": {
            "formula": "p_avg = F / (width * length)",
            "case_count": len(flat_rows),
            "interpretation": "Uniform nominal projected pressure only; real contact area, edge loading, tilt and compliance are not modeled.",
        },
        "limitations": [
            "The 34.235 kN force is a numerical contact peak from a simplified MuJoCo model, not a measured or rated design force.",
            "The effective modulus sweep is not a material selection or material property declaration for the mechanism.",
            "The Hertz sphere-on-flat model assumes elastic half-space contact and is not reliable when contact dimensions are not small relative to the sphere radius or local body thickness.",
            "The 0.75 mm radius tip in the current prototype produces a large contact-radius-to-sphere-radius ratio; the computed peak pressure is therefore a warning indicator, not a trustworthy design stress.",
            "The flat-pad average pressure assumes the full stated rectangular area carries load uniformly; no contact mechanics or edge pressure solution is included.",
            "No plasticity, yield, brinelling, surface hardness, coating, lubrication, wear or fatigue is included.",
            "No material, heat treatment, allowable pressure, factor of safety or contact shoe geometry is selected.",
            "No FEA or physical pressure-film/contact test is included.",
            "No manufacturing, vehicle lifting or service authorization is granted.",
        ],
        "outputs": {
            "hertz_csv": str(CSV_HERTZ.relative_to(ROOT)),
            "flat_pad_csv": str(CSV_FLAT.relative_to(ROOT)),
            "summary": str(SUMMARY.relative_to(ROOT)),
            "documentation": str(DOC.relative_to(ROOT)),
        },
    }

    for path, rows in ((CSV_HERTZ, hertz_rows), (CSV_FLAT, flat_rows)):
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "study": CASE,
        "hertz_case_count": len(hertz_rows),
        "flat_pad_case_count": len(flat_rows),
        "current_0_75mm_tip_at_115GPa": current_hertz,
        "flat_pad_pressure_range_MPa": [
            min(r["nominal_average_projected_pressure_MPa"] for r in flat_rows),
            max(r["nominal_average_projected_pressure_MPa"] for r in flat_rows),
        ],
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
