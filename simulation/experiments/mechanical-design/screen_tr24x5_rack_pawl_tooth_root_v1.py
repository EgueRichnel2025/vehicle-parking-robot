#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric cantilever-root stress screen for the TR24x5 rack tooth.

This is an elementary beam-theory sensitivity, not a material selection,
allowable-stress check, FEA result, or manufacturing design.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CASE = "tr24x5_rack_pawl_tooth_root_screen_v1"
OUT = ROOT / "simulation/results" / CASE
DOC = ROOT / "docs/mechanical" / "tr24x5-rack-pawl-tooth-root-screen-v1.md"
CSV = OUT / f"{CASE}.csv"
SUMMARY = OUT / f"{CASE}.json"

# Input is the worst one-pawl contact peak from the current V1 MuJoCo study.
# It is a simulation output, not a measured or rated load.
SINGLE_PAWL_MODEL_PEAK_N = 34234.805
UNVERIFIED_MOVING_MASS_KG = 720.0

# Independent parameter ranges; none is selected as a final component size.
RAIL_WIDTHS_MM = (8.0, 12.0, 16.0, 20.0, 24.0, 32.0)
TOOTH_ROOT_THICKNESSES_MM = (3.0, 4.0, 5.0, 6.0, 8.0, 10.0)
LOAD_OVERHANGS_MM = (2.0, 4.0, 6.0)

# Current concept geometry, inferred from the simplified tooth mesh.
CURRENT_WIDTH_MM = 8.0
CURRENT_ROOT_THICKNESS_MM = 3.0
CURRENT_LOAD_OVERHANG_MM = 2.0


def cantilever_root_row(
    force_n: float, width_mm: float, thickness_mm: float, overhang_mm: float
) -> dict:
    """Rectangular cantilever section, transverse width b and vertical depth h.

    sigma_b = 6 F e / (b h^2)
    tau_max = 1.5 F / (b h)

    With N and mm, results are N/mm² = MPa.
    """
    if min(force_n, width_mm, thickness_mm, overhang_mm) <= 0:
        raise ValueError("Force and geometric dimensions must be positive")
    moment_n_mm = force_n * overhang_mm
    bending_mpa = 6.0 * moment_n_mm / (width_mm * thickness_mm**2)
    max_shear_mpa = 1.5 * force_n / (width_mm * thickness_mm)
    return {
        "load_N": round(force_n, 3),
        "rail_width_mm": width_mm,
        "tooth_root_thickness_mm": thickness_mm,
        "load_overhang_mm": overhang_mm,
        "root_bending_moment_Nmm": round(moment_n_mm, 3),
        "nominal_root_bending_stress_MPa": round(bending_mpa, 3),
        "nominal_max_rectangular_section_shear_MPa": round(max_shear_mpa, 3),
        "elastic_or_yield_check_performed": False,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [
        cantilever_root_row(SINGLE_PAWL_MODEL_PEAK_N, b, h, e)
        for b in RAIL_WIDTHS_MM
        for h in TOOTH_ROOT_THICKNESSES_MM
        for e in LOAD_OVERHANGS_MM
    ]
    baseline = cantilever_root_row(
        SINGLE_PAWL_MODEL_PEAK_N,
        CURRENT_WIDTH_MM,
        CURRENT_ROOT_THICKNESS_MM,
        CURRENT_LOAD_OVERHANG_MM,
    )
    lowest_bending = min(rows, key=lambda r: r["nominal_root_bending_stress_MPa"])
    highest_bending = max(rows, key=lambda r: r["nominal_root_bending_stress_MPa"])

    summary = {
        "study": CASE,
        "status": "ELEMENTARY_BEAM_STRESS_SENSITIVITY_ONLY_NO_TOOTH_SIZE_SELECTED",
        "load_input": {
            "single_pawl_model_peak_N": SINGLE_PAWL_MODEL_PEAK_N,
            "source": "tr24x5_one_way_rack_pawl_tooth_profile_v1, highest single-pawl-fault contact peak",
            "load_is_measured_or_rated": False,
            "moving_mass_assumption_kg": UNVERIFIED_MOVING_MASS_KG,
            "moving_mass_assumption_verified": False,
        },
        "method": {
            "idealization": "rectangular cantilever tooth root, vertical point resultant at horizontal overhang e",
            "bending_stress_formula": "sigma_b = 6 F e / (b h^2)",
            "maximum_rectangular_beam_shear_formula": "tau_max = 1.5 F / (b h)",
            "units": "N and mm give MPa (N/mm^2)",
            "width_b": "effective tooth width across rack transverse direction",
            "thickness_h": "effective root depth in the vertical bending plane",
            "overhang_e": "horizontal distance from effective root section to the pawl resultant",
            "material_properties_used": False,
            "allowable_stress_or_factor_of_safety_used": False,
        },
        "current_concept_geometry_screen": baseline,
        "sensitivity_grid": {
            "rail_widths_mm": list(RAIL_WIDTHS_MM),
            "root_thicknesses_mm": list(TOOTH_ROOT_THICKNESSES_MM),
            "load_overhangs_mm": list(LOAD_OVERHANGS_MM),
            "case_count": len(rows),
        },
        "grid_extremes": {
            "lowest_nominal_bending_stress_case": lowest_bending,
            "highest_nominal_bending_stress_case": highest_bending,
        },
        "limitations": [
            "The 34.235 kN input is a numerical contact peak from a simplified model, not a measured load or rated design force.",
            "A rectangular cantilever is only a screening idealization; the actual tooth-to-spine joint and three-dimensional stress field are not represented.",
            "Local stress concentration at the tooth root, contact indentation, plasticity, fracture and fatigue are absent.",
            "No material, heat treatment, allowable stress, weld class, fastener grade or factor of safety is selected.",
            "The pawl pivot, spring, slider, rack anchor, rail bending and surrounding chassis load path are not analyzed.",
            "No finite-element analysis, independent engineering review or physical test is included.",
            "No manufacturing, vehicle lifting or service authorization is granted.",
        ],
        "outputs": {
            "csv": str(CSV.relative_to(ROOT)),
            "json": str(SUMMARY.relative_to(ROOT)),
            "documentation": str(DOC.relative_to(ROOT)),
        },
    }

    with CSV.open("w", newline="", encoding="utf-8") as stream:
        fields = list(rows[0])
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "study": CASE,
        "case_count": len(rows),
        "load_N": SINGLE_PAWL_MODEL_PEAK_N,
        "current_concept_bending_stress_MPa": baseline["nominal_root_bending_stress_MPa"],
        "current_concept_shear_stress_MPa": baseline["nominal_max_rectangular_section_shear_MPa"],
        "lowest_bending_case": lowest_bending,
        "highest_bending_case": highest_bending,
        "outputs": summary["outputs"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
