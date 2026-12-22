#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare radial-only SKF 6204 and NU204 end-support minimum-load screens.

The 6204 is an investigation candidate only. This is not a bearing selection:
the sliding-ring fit, creep/fretting prevention, lubrication and life remain open.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json"
OUT = ROOT / "simulation/results/tr24x5_crossshaft_floating_bearings_v1"
OUT.mkdir(parents=True, exist_ok=True)

VISCOSITIES_CST = [10, 15, 22, 32, 46, 68, 100, 125, 150, 220]
SKF_6204 = {"d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
            "C_N": 13500.0, "C0_N": 6550.0, "kr": 0.025,
            "f0": 13.0, "reference_speed_rpm": 32000.0,
            "limiting_speed_rpm": 20000.0}
SKF_NU204 = {"d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
             "kr": 0.15, "reference_speed_rpm": 17000.0}


def minimum_load_6204(speed_rpm: float, base_oil_viscosity_cst: float) -> float:
    """SKF deep-groove ball bearing estimate, returned in N."""
    if speed_rpm < 0 or base_oil_viscosity_cst <= 0:
        raise ValueError("speed must be non-negative and viscosity positive")
    dm = (SKF_6204["d_mm"] + SKF_6204["D_mm"]) / 2.0
    return 0.025 * (base_oil_viscosity_cst * speed_rpm / 1000.0) ** (2.0 / 3.0) * (dm / 100.0) ** 2 * 1000.0


def minimum_load_nu204(speed_rpm: float) -> float:
    dm = (SKF_NU204["d_mm"] + SKF_NU204["D_mm"]) / 2.0
    return SKF_NU204["kr"] * (6.0 + 4.0 * speed_rpm / SKF_NU204["reference_speed_rpm"]) * (dm / 100.0) ** 2 * 1000.0


def max_viscosity_for_load(speed_rpm: float, radial_load_n: float) -> float:
    """Invert the 6204 minimum-load equation for a given radial reaction."""
    if radial_load_n <= 0 or speed_rpm <= 0:
        return 0.0
    dm = (SKF_6204["d_mm"] + SKF_6204["D_mm"]) / 2.0
    k = 0.025 * (speed_rpm / 1000.0) ** (2.0 / 3.0) * (dm / 100.0) ** 2 * 1000.0
    return (radial_load_n / k) ** 1.5


def build() -> dict:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    cases = []
    viscosity_rows = []
    for case in source["load_cases"]:
        cid = case["case_id"]
        reactions = case["reactions"]["combined_radial_N"]
        left, right = float(reactions["-420.0"]), float(reactions["-20.0"])
        speed = float(case["motor_peak_speed_rpm"])
        nu_min = minimum_load_nu204(speed)
        limits = {side: max_viscosity_for_load(speed, load)
                  for side, load in (("left", left), ("right", right))}
        case_row = {
            "case_id": cid, "case_name": case["case_name"],
            "shaft_speed_rpm": speed,
            "left_radial_reaction_N": left, "right_radial_reaction_N": right,
            "SKF_NU204_minimum_load_N": nu_min,
            "NU204_meets_minimum_load_both_ends": left >= nu_min and right >= nu_min,
            "6204_max_base_oil_viscosity_cSt_left": limits["left"],
            "6204_max_base_oil_viscosity_cSt_right": limits["right"],
            "6204_limiting_max_base_oil_viscosity_cSt": min(limits.values()),
            "6204_radial_only_catalogue_C_N": SKF_6204["C_N"],
            "6204_radial_only_catalogue_C0_N": SKF_6204["C0_N"],
            "6204_minimum_load_formula_basis": "SKF deep-groove ball bearing; base-oil kinematic viscosity at operating temperature",
            "6204_arrangement": "radial-only floating support; one ring must slide axially",
        }
        cases.append(case_row)
        for viscosity in VISCOSITIES_CST:
            minimum = minimum_load_6204(speed, viscosity)
            viscosity_rows.append({
                "case_id": cid, "shaft_speed_rpm": speed,
                "base_oil_viscosity_cSt": viscosity,
                "6204_minimum_radial_load_N": minimum,
                "left_radial_reaction_N": left, "left_ratio_load_over_minimum": left / minimum,
                "left_meets_minimum": left >= minimum,
                "right_radial_reaction_N": right, "right_ratio_load_over_minimum": right / minimum,
                "right_meets_minimum": right >= minimum,
            })
    return {
        "study": "tr24x5_crossshaft_floating_bearings_v1",
        "status": "PRELIMINARY_CANDIDATE_SCREEN_NOT_BEARING_SELECTION",
        "source": str(SOURCE.relative_to(ROOT)),
        "speed_basis": "cross-shaft speed equals motor peak speed because central bevel stage is 1:1",
        "catalogue_candidates": {"SKF_6204": SKF_6204, "SKF_NU204_ECP": SKF_NU204},
        "load_cases": cases,
        "viscosity_sweep": viscosity_rows,
        "limitations": [
            "6204 minimum load uses base-oil kinematic viscosity at actual operating temperature, not nominal ISO VG alone.",
            "The 6204 radial-only comparison assumes zero axial load at the end bearing; the central 7204 DB/O pair remains the locating set.",
            "A floating 6204 requires a designed sliding ring fit; loose-fit creep, fretting, wear, housing damage and radial stiffness are unresolved.",
            "No fit class, thermal growth, ring retention, anti-creep feature, lubricant, temperature or contamination assessment is included.",
            "Catalogue C and C0 are reported only; no ISO 281 life, reliability, lubrication or contamination calculation is performed.",
            "The beam reactions are preliminary idealized model outputs, not measured loads.",
            "No physical shaft or bearing assembly has been manufactured or tested."
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_crossshaft_floating_bearings_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (OUT / "bearing_candidate_comparison_v1.csv").open("w", newline="", encoding="utf-8") as f:
        rows = data["load_cases"]
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (OUT / "6204_minimum_load_viscosity_sweep_v1.csv").open("w", newline="", encoding="utf-8") as f:
        rows = data["viscosity_sweep"]
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    result = build()
    write_outputs(result)
    for case in result["load_cases"]:
        print(case["case_id"], "speed", round(case["shaft_speed_rpm"], 2),
              "NU204 min", round(case["SKF_NU204_minimum_load_N"], 2),
              "6204 viscosity limit", round(case["6204_limiting_max_base_oil_viscosity_cSt"], 1))
