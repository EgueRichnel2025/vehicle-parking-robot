#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Elementary load-path screen for the independent rack/pawl concept V1.

Uses the previously simulated one-pawl peak as an unverified input. These
nominal equations do not replace nonlinear contact, detailed pin/clevis
analysis, frame analysis, FEA, material selection or testing.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_pawl_architecture_load_path_screen_v1"
OUT = ROOT / "simulation/results" / CASE
SUMMARY = OUT / f"{CASE}.json"
CSV = OUT / f"{CASE}.csv"
DOC = ROOT / "docs/mechanical" / "tr24x5-pawl-architecture-load-path-screen-v1.md"

LOAD_N = 34234.805  # one-active-pawl V1 numerical peak; not rated
MOVING_MASS_KG = 720.0  # unverified historical scenario

# Inputs read from the visual architecture study, not selected component sizes.
VISUAL_TOOTH_WIDTH_MM = 32.0
VISUAL_TOOTH_HEIGHT_MM = 2.2
VISUAL_TOOTH_PROJECTION_MM = 6.0
VISUAL_PIN_DIA_MM = 8.0
VISUAL_EAR_THICKNESS_MM = 6.0
VISUAL_SHOE_WIDTH_MM = 28.0
VISUAL_SHOE_LENGTH_MM = 10.0
VISUAL_ANCHOR_COUNT = 4

PIN_DIAMETERS_MM = (8.0, 10.0, 12.0, 14.0, 16.0)
EAR_THICKNESSES_MM = (4.0, 6.0, 8.0, 10.0)
SHOE_WIDTHS_MM = (20.0, 28.0, 36.0, 44.0)
SHOE_LENGTHS_MM = (8.0, 10.0, 12.0, 16.0)


def double_shear_pin(force_n: float, diameter_mm: float) -> dict:
    """Average nominal pin shear under ideal equal double-shear planes."""
    area_one_plane = math.pi * diameter_mm**2 / 4.0
    total_area = 2.0 * area_one_plane
    return {
        "load_N": round(force_n, 3),
        "pin_diameter_mm": diameter_mm,
        "double_shear_area_mm2": round(total_area, 4),
        "nominal_average_double_shear_MPa": round(force_n / total_area, 3),
        "pin_bending_checked": False,
    }


def clevis_ear_bearing(force_n: float, diameter_mm: float, ear_thickness_mm: float) -> dict:
    """Average projected bearing across two symmetric ears."""
    projected_area = 2.0 * diameter_mm * ear_thickness_mm
    return {
        "load_N": round(force_n, 3),
        "pin_diameter_mm": diameter_mm,
        "one_ear_thickness_mm": ear_thickness_mm,
        "two_ear_projected_area_mm2": round(projected_area, 4),
        "nominal_average_projected_bearing_MPa": round(force_n / projected_area, 3),
        "load_share_assumed_equal_between_ears": True,
    }


def tooth_root_cantilever(force_n: float, width_mm: float, root_height_mm: float, overhang_mm: float) -> dict:
    moment = force_n * overhang_mm
    return {
        "load_N": round(force_n, 3),
        "tooth_width_mm": width_mm,
        "root_height_mm": root_height_mm,
        "load_overhang_mm": overhang_mm,
        "root_moment_Nmm": round(moment, 3),
        "nominal_bending_MPa": round(6.0 * moment / (width_mm * root_height_mm**2), 3),
        "nominal_max_rectangular_shear_MPa": round(1.5 * force_n / (width_mm * root_height_mm), 3),
    }


def shoe_pressure(force_n: float, width_mm: float, length_mm: float) -> dict:
    area = width_mm * length_mm
    return {
        "load_N": round(force_n, 3),
        "shoe_width_mm": width_mm,
        "shoe_length_mm": length_mm,
        "projected_area_mm2": round(area, 3),
        "nominal_average_projected_pressure_MPa": round(force_n / area, 3),
        "uniform_contact_assumed": True,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pin_rows = [double_shear_pin(LOAD_N, d) for d in PIN_DIAMETERS_MM]
    ear_rows = [
        clevis_ear_bearing(LOAD_N, d, t)
        for d in PIN_DIAMETERS_MM
        for t in EAR_THICKNESSES_MM
    ]
    shoe_rows = [
        shoe_pressure(LOAD_N, w, l)
        for w in SHOE_WIDTHS_MM
        for l in SHOE_LENGTHS_MM
    ]
    tooth = tooth_root_cantilever(
        LOAD_N,
        VISUAL_TOOTH_WIDTH_MM,
        VISUAL_TOOTH_HEIGHT_MM,
        VISUAL_TOOTH_PROJECTION_MM,
    )
    pin_current = double_shear_pin(LOAD_N, VISUAL_PIN_DIA_MM)
    ear_current = clevis_ear_bearing(
        LOAD_N, VISUAL_PIN_DIA_MM, VISUAL_EAR_THICKNESS_MM
    )
    shoe_current = shoe_pressure(
        LOAD_N, VISUAL_SHOE_WIDTH_MM, VISUAL_SHOE_LENGTH_MM
    )

    summary = {
        "study": CASE,
        "status": "NOMINAL_LOAD_PATH_SCREEN_ONLY_NO_COMPONENT_SIZES_SELECTED",
        "load_input": {
            "one_active_pawl_model_peak_N": LOAD_N,
            "source": "tr24x5_one_way_rack_pawl_tooth_profile_v1",
            "measured_or_rated": False,
            "moving_mass_scenario_kg": MOVING_MASS_KG,
            "moving_mass_scenario_verified": False,
        },
        "visual_concept_inputs_mm": {
            "tooth_width": VISUAL_TOOTH_WIDTH_MM,
            "tooth_root_height": VISUAL_TOOTH_HEIGHT_MM,
            "tooth_projection": VISUAL_TOOTH_PROJECTION_MM,
            "pivot_pin_diameter": VISUAL_PIN_DIA_MM,
            "one_clevis_ear_thickness": VISUAL_EAR_THICKNESS_MM,
            "shoe_width": VISUAL_SHOE_WIDTH_MM,
            "shoe_length": VISUAL_SHOE_LENGTH_MM,
            "anchor_placeholders": VISUAL_ANCHOR_COUNT,
        },
        "current_visual_geometry_screens": {
            "tooth_root": tooth,
            "pivot_pin": pin_current,
            "clevis_ear_bearing": ear_current,
            "shoe_projected_pressure": shoe_current,
            "uniform_four_anchor_reference_N_each": round(LOAD_N / VISUAL_ANCHOR_COUNT, 3),
        },
        "sensitivity": {
            "pin_diameter_mm": list(PIN_DIAMETERS_MM),
            "pin_double_shear": pin_rows,
            "ear_thickness_mm": list(EAR_THICKNESSES_MM),
            "clevis_ear_bearing": ear_rows,
            "shoe_width_mm": list(SHOE_WIDTHS_MM),
            "shoe_length_mm": list(SHOE_LENGTHS_MM),
            "shoe_projected_pressure": shoe_rows,
        },
        "limitations": [
            "The 34.235 kN load is a numerical peak from a simplified MuJoCo model, not a measured or rated design force.",
            "Pin shear assumes two equal shear planes and ignores pin bending, clearance, load eccentricity and fatigue.",
            "Clevis bearing assumes equal load sharing between two ears and ignores local yielding, edge tear-out, net section, prying and weld/attachment flexibility.",
            "Tooth root uses an elementary rectangular cantilever; the actual integral tooth/backbone geometry and 3D stress field are not represented.",
            "Shoe pressure assumes the entire projected rectangle carries load uniformly; real contact patch, edge pressure, tilt and local indentation are absent.",
            "The four-anchor reference divides load equally only as arithmetic; no bolt-group, tension, prying or crossmember load distribution is calculated.",
            "No material, hardness, allowable stress, bolt grade, preload, weld class or factor of safety is selected.",
            "No nonlinear contact FEA, frame analysis, fatigue, wear or physical test is performed.",
            "No manufacturing, vehicle lifting or service authorization is granted.",
        ],
        "outputs": {
            "csv": str(CSV.relative_to(ROOT)),
            "json": str(SUMMARY.relative_to(ROOT)),
            "documentation": str(DOC.relative_to(ROOT)),
        },
    }

    rows = []
    for row in pin_rows:
        rows.append({"subassembly": "pivot_pin", **row})
    for row in ear_rows:
        rows.append({"subassembly": "clevis_ear", **row})
    for row in shoe_rows:
        rows.append({"subassembly": "contact_shoe", **row})
    rows.append({"subassembly": "tooth_root", **tooth})

    with CSV.open("w", newline="", encoding="utf-8") as stream:
        fields = sorted({key for row in rows for key in row})
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "study": CASE,
        "load_N": LOAD_N,
        "visual_tooth_root": tooth,
        "visual_pivot_pin_double_shear": pin_current,
        "visual_clevis_ear_bearing": ear_current,
        "visual_shoe_projected_pressure": shoe_current,
        "pin_sweep_MPa": {
            "min": min(r["nominal_average_double_shear_MPa"] for r in pin_rows),
            "max": max(r["nominal_average_double_shear_MPa"] for r in pin_rows),
        },
        "ear_sweep_MPa": {
            "min": min(r["nominal_average_projected_bearing_MPa"] for r in ear_rows),
            "max": max(r["nominal_average_projected_bearing_MPa"] for r in ear_rows),
        },
        "shoe_sweep_MPa": {
            "min": min(r["nominal_average_projected_pressure_MPa"] for r in shoe_rows),
            "max": max(r["nominal_average_projected_pressure_MPa"] for r in shoe_rows),
        },
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
