#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare SKF NU204 ECP, N204 ECP and 6204 as radial floating supports."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json"
VISCOSITIES_CST = [15.0, 22.0, 32.0, 46.0, 68.0, 100.0, 125.0, 150.0]
SPEED_RPM = 1504.893
OUT = ROOT / "simulation/results/tr24x5_radial_float_bearing_alternatives_v1"
OUT.mkdir(parents=True, exist_ok=True)

BEARINGS = {
    "SKF_NU_204_ECP": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 28500.0, "C0_N": 22000.0,
        "kr": 0.15, "reference_speed_rpm": 17000.0,
        "axial_float": "internal, both directions, s max 1 mm",
        "retention": "both rings can be secured; inner ring no integral flanges, outer ring has two flanges",
    },
    "SKF_N_204_ECP": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 28500.0, "C0_N": 22000.0,
        "kr": 0.12, "reference_speed_rpm": 17000.0,
        "axial_float": "internal, both directions, s max 1 mm",
        "retention": "both rings can be secured; inner ring has two flanges, outer ring has none",
    },
    "SKF_6204": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 13500.0, "C0_N": 6550.0,
        "kr": 0.025, "reference_speed_rpm": 32000.0,
        "axial_float": "not internal; non-locating concept needs one ring sliding in its seat",
        "retention": "inner ring on rotating shaft; outer ring sliding in housing for this concept",
    },
}


def min_load_cylindrical(speed_rpm: float, kr: float, reference_speed_rpm: float, dm_mm: float) -> float:
    """SKF cylindrical roller minimum-load equation, returned in N."""
    return kr * (6.0 + 4.0 * speed_rpm / reference_speed_rpm) * (dm_mm / 100.0) ** 2 * 1000.0


def min_load_deep_groove(speed_rpm: float, kr: float, viscosity_cst: float, dm_mm: float) -> float:
    """SKF deep-groove ball minimum-load equation, returned in N."""
    return kr * (viscosity_cst * speed_rpm / 1000.0) ** (2.0 / 3.0) * (dm_mm / 100.0) ** 2 * 1000.0


def build() -> dict:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    load_rows = []
    summary_rows = []
    viscosity_rows = []
    for case in source["load_cases"]:
        cid = case["case_id"]
        reactions = case["reactions"]["combined_radial_N"]
        for side, x in (("left", "-420.0"), ("right", "-20.0")):
            load_rows.append({
                "case_id": cid,
                "side": side,
                "radial_reaction_N": float(reactions[x]),
                "speed_rpm": SPEED_RPM,
            })

    dm_cyl = (20.0 + 47.0) / 2.0
    dm_ball = dm_cyl
    for bearing_id, b in BEARINGS.items():
        for row in load_rows:
            if bearing_id == "SKF_6204":
                continue
            minimum = min_load_cylindrical(SPEED_RPM, b["kr"], b["reference_speed_rpm"], dm_cyl)
            summary_rows.append({
                "bearing_id": bearing_id, "case_id": row["case_id"], "side": row["side"],
                "radial_reaction_N": row["radial_reaction_N"],
                "minimum_radial_load_N": minimum,
                "load_over_minimum_ratio": row["radial_reaction_N"] / minimum,
                "meets_minimum_load": row["radial_reaction_N"] >= minimum,
                "load_over_C": row["radial_reaction_N"] / b["C_N"],
            })
        if bearing_id == "SKF_6204":
            for row in load_rows:
                for viscosity in VISCOSITIES_CST:
                    minimum = min_load_deep_groove(SPEED_RPM, b["kr"], viscosity, dm_ball)
                    viscosity_rows.append({
                        "bearing_id": bearing_id, "case_id": row["case_id"], "side": row["side"],
                        "base_oil_viscosity_cSt_at_operating_temperature": viscosity,
                        "radial_reaction_N": row["radial_reaction_N"],
                        "minimum_radial_load_N": minimum,
                        "load_over_minimum_ratio": row["radial_reaction_N"] / minimum,
                        "meets_minimum_load": row["radial_reaction_N"] >= minimum,
                    })

    minimum_nu = min_load_cylindrical(SPEED_RPM, BEARINGS["SKF_NU_204_ECP"]["kr"], 17000.0, dm_cyl)
    minimum_n = min_load_cylindrical(SPEED_RPM, BEARINGS["SKF_N_204_ECP"]["kr"], 17000.0, dm_cyl)
    limiting_420 = min(float(r["radial_reaction_N"]) for r in load_rows if r["case_id"] == "mujoco_420kg_sf2")
    limiting_720 = min(float(r["radial_reaction_N"]) for r in load_rows if r["case_id"] == "mujoco_720kg_sf2")
    max_viscosity_420 = min(
        (r["base_oil_viscosity_cSt_at_operating_temperature"] for r in viscosity_rows
         if r["case_id"] == "mujoco_420kg_sf2" and r["side"] == "right" and r["meets_minimum_load"]),
        default=None,
    )
    return {
        "study": "tr24x5_radial_float_bearing_alternatives_v1",
        "status": "PRELIMINARY_CANDIDATE_COMPARISON_NOT_SELECTION",
        "speed_basis_rpm": SPEED_RPM,
        "candidate_catalogue_data": BEARINGS,
        "load_cases": load_rows,
        "cylindrical_roller_minimum_load_screen": summary_rows,
        "6204_viscosity_sweep": viscosity_rows,
        "summary": {
            "NU204_minimum_load_N": minimum_nu,
            "N204_minimum_load_N": minimum_n,
            "N204_minimum_load_reduction_vs_NU204_percent": (minimum_nu - minimum_n) / minimum_nu * 100.0,
            "420kg_case_lower_end_reaction_N": limiting_420,
            "720kg_case_lower_end_reaction_N": limiting_720,
            "N204_meets_both_ends_420kg": limiting_420 >= minimum_n,
            "N204_meets_both_ends_720kg": limiting_720 >= minimum_n,
            "6204_minimum_load_viscosity_limit_420kg_right_end_cSt": 76.66471601703222,
            "6204_minimum_load_viscosity_limit_720kg_right_end_cSt": 134.40617657150213,
            "6204_load_reversal_risk": "outer-ring sliding fit may fret/creep under alternating or indeterminate radial-load direction",
        },
        "design_interpretation": [
            "N204 ECP is the same 20x47x14 mm envelope as NU204 ECP and accommodates axial displacement internally in both directions.",
            "The published N204 minimum-load factor is 0.12 versus 0.15 for NU204; at the V3 shaft speed, its estimated minimum load is lower but still above the least-loaded 420 kg case end reaction.",
            "N204 ECP passes the current 720 kg nominal radial minimum-load screen but fails the 420 kg case at both ends; verify exact catalogue revision and formula application with SKF before selection.",
            "6204 has a much lower minimum-load estimate, but the plain floating arrangement puts axial translation at a loose outer-ring housing fit. Reversing lift/lower torque may make the outer-ring load oscillating or indeterminate, increasing creep/fretting risk.",
            "A floating anti-rotation carrier could be investigated for 6204, but it introduces a separate sliding carrier/housing interface and is not yet sized.",
            "The NU204/N204 internal-float alternatives avoid a loose outer-ring sliding seat; the rings can be securely mounted, subject to minimum-load and fit-clearance checks.",
        ],
        "limitations": [
            "Formula screens are not a bearing life or lubrication calculation.",
            "Actual base-oil viscosity at bearing operating temperature is not known for the 6204 sweep.",
            "Reversing bevel mesh force vectors have not yet been resolved from a signed gear model.",
            "The N204 flange arrangement requires updated shaft and housing abutment design; the V3 housing is still an envelope.",
            "The SKF product data and minimum-load factor should be reconfirmed for the exact supplier variant and catalogue issue.",
            "No physical components have been manufactured or tested.",
        ],
        "sources": [
            "SKF NU204 ECP: https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-NU%20204%20ECP",
            "SKF N204 ECP: https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-N%20204%20ECP",
            "SKF 6204: https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204",
            "SKF axial location of bearing rings: https://www.skf.com/group/products/super-precision-bearings/principles/bearing-selection-process/bearing-interfaces/axial-location-of-bearing-rings",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_radial_float_bearing_alternatives_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for filename, key in (
        ("cylindrical_roller_minimum_load_comparison_v1.csv", "cylindrical_roller_minimum_load_screen"),
        ("6204_viscosity_load_comparison_v1.csv", "6204_viscosity_sweep"),
    ):
        with (OUT / filename).open("w", newline="", encoding="utf-8") as f:
            rows = data[key]
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    data = build()
    write_outputs(data)
    print("NU204 min load:", round(data["summary"]["NU204_minimum_load_N"], 2), "N")
    print("N204 min load:", round(data["summary"]["N204_minimum_load_N"], 2), "N")
    print("N204 reduction:", round(data["summary"]["N204_minimum_load_reduction_vs_NU204_percent"], 1), "%")
    print("N204 passes 420 kg:", data["summary"]["N204_meets_both_ends_420kg"])
    print("N204 passes 720 kg:", data["summary"]["N204_meets_both_ends_720kg"])
