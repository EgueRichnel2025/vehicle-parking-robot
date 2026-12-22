#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare floating bearing minimum-load candidates on eccentricity/friction-derived V3 reactions."""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3/tr24x5_nu202_loadshare_bevel_loads_v3.json"
OUT = ROOT / "simulation/results/tr24x5_loadshare_floating_bearing_candidates_v2"
OUT.mkdir(parents=True, exist_ok=True)

SPEED_RPM = 1504.893
VISCOSITIES_CST = [32.0, 46.0, 68.0, 100.0, 125.0, 150.0, 220.0]
BEARINGS = {
    "SKF_NU_202_ECP": {
        "d_mm": 15.0, "D_mm": 35.0, "B_mm": 11.0,
        "C_N": 12500.0, "C0_N": 10200.0, "Pu_N": 1220.0,
        "kr": 0.15, "reference_speed_rpm": 22000.0,
        "limiting_speed_rpm": 26000.0, "float_architecture": "internal axial float",
        "main_interface_risk": "Ø15 journal, Ø35 housing, shoulders and 17.4-18.4 mm spacer interface required",
    },
    "SKF_N204_ECP": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 28500.0, "C0_N": 22000.0, "Pu_N": 2750.0,
        "kr": 0.12, "reference_speed_rpm": 17000.0,
        "limiting_speed_rpm": 19000.0, "float_architecture": "internal axial float",
        "main_interface_risk": "different shaft and housing abutment geometry; housing Da 43-43.5 mm",
    },
    "SKF_NU_204_ECP": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 28500.0, "C0_N": 22000.0, "Pu_N": 2750.0,
        "kr": 0.15, "reference_speed_rpm": 17000.0,
        "limiting_speed_rpm": 19000.0, "float_architecture": "internal axial float",
        "main_interface_risk": "existing Ø20 seat envelope; minimum-load threshold comparatively high",
    },
    "SKF_6204": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 13500.0, "C0_N": 6550.0, "Pu_N": 280.0,
        "kr": 0.025, "reference_speed_rpm": 32000.0,
        "limiting_speed_rpm": 20000.0, "float_architecture": "external sliding ring required",
        "main_interface_risk": "sliding ring seat; creep/fretting and axial travel protection are unresolved",
    },
}


def minimum_load_roller(speed_rpm: float, bearing: dict) -> float:
    dm = (bearing["d_mm"] + bearing["D_mm"]) / 2.0
    return bearing["kr"] * (6.0 + 4.0 * speed_rpm / bearing["reference_speed_rpm"]) * (dm / 100.0) ** 2 * 1000.0


def minimum_load_6204(speed_rpm: float, viscosity_cst: float) -> float:
    bearing = BEARINGS["SKF_6204"]
    dm = (bearing["d_mm"] + bearing["D_mm"]) / 2.0
    return bearing["kr"] * (viscosity_cst * speed_rpm / 1000.0) ** (2.0 / 3.0) * (dm / 100.0) ** 2 * 1000.0


def max_base_oil_viscosity_for_load(speed_rpm: float, radial_load_n: float) -> float:
    if speed_rpm <= 0 or radial_load_n <= 0:
        return 0.0
    bearing = BEARINGS["SKF_6204"]
    dm = (bearing["d_mm"] + bearing["D_mm"]) / 2.0
    coefficient = bearing["kr"] * (speed_rpm / 1000.0) ** (2.0 / 3.0) * (dm / 100.0) ** 2 * 1000.0
    return (radial_load_n / coefficient) ** 1.5


def build() -> dict:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    scenarios = source["scenarios"]
    grouped = defaultdict(list)
    for scenario in scenarios:
        grouped[(
            scenario["case_id"], scenario["load_share_case_id"],
            scenario["left_torque_share"], scenario["right_torque_share"],
        )].append(scenario)

    load_case_summary = []
    roller_rows = []
    ball_rows = []
    for (case_id, load_share_case_id, left_share, right_share), rows in sorted(grouped.items()):
        left_loads = [r["support_reactions_N"]["-420.0"]["resultant_radial_N"] for r in rows]
        right_loads = [r["support_reactions_N"]["-20.0"]["resultant_radial_N"] for r in rows]
        min_left, min_right = min(left_loads), min(right_loads)
        worst_end_reaction = min(min_left, min_right)
        case_name = rows[0]["case_name"]
        split_id = f"{left_share:.2f}/{right_share:.2f}"
        summary = {
            "case_id": case_id, "case_name": case_name,
            "load_share_case_id": load_share_case_id,
            "load_share_label": rows[0]["load_share_label"],
            "payload_reference_kg": rows[0]["payload_reference_kg"],
            "load_eccentricity_mm": rows[0]["load_eccentricity_mm"],
            "left_thread_friction_coefficient": rows[0]["left_thread_friction_coefficient"],
            "right_thread_friction_coefficient": rows[0]["right_thread_friction_coefficient"],
            "left_torque_share": left_share, "right_torque_share": right_share,
            "min_left_outer_reaction_N": min_left, "min_right_outer_reaction_N": min_right,
            "worst_outer_reaction_N": worst_end_reaction,
            "max_left_outer_reaction_N": max(left_loads), "max_right_outer_reaction_N": max(right_loads),
            "scenario_count": len(rows),
            "SKF_6204_max_base_oil_viscosity_cSt": max_base_oil_viscosity_for_load(SPEED_RPM, worst_end_reaction),
        }
        for bearing_id in ("SKF_NU_202_ECP", "SKF_N204_ECP", "SKF_NU_204_ECP"):
            bearing = BEARINGS[bearing_id]
            minimum = minimum_load_roller(SPEED_RPM, bearing)
            passes = worst_end_reaction >= minimum
            summary[f"{bearing_id}_minimum_load_N"] = minimum
            summary[f"{bearing_id}_worst_load_ratio"] = worst_end_reaction / minimum
            summary[f"{bearing_id}_passes_all_orientation_cases"] = passes
            roller_rows.append({
                **summary, "bearing_id": bearing_id, "minimum_load_N": minimum,
                "worst_reaction_over_minimum_ratio": worst_end_reaction / minimum,
                "meets_minimum_load_all_orientation_cases": passes,
                "load_over_C_percent": worst_end_reaction / bearing["C_N"] * 100.0,
                "load_over_C0_percent": worst_end_reaction / bearing["C0_N"] * 100.0,
                "load_over_Pu_percent": worst_end_reaction / bearing["Pu_N"] * 100.0,
                "float_architecture": bearing["float_architecture"],
                "main_interface_risk": bearing["main_interface_risk"],
            })
        for viscosity in VISCOSITIES_CST:
            minimum = minimum_load_6204(SPEED_RPM, viscosity)
            ball_rows.append({
                **summary, "bearing_id": "SKF_6204",
                "base_oil_viscosity_at_operating_temperature_cSt": viscosity,
                "minimum_load_N": minimum,
                "worst_reaction_over_minimum_ratio": worst_end_reaction / minimum,
                "meets_minimum_load_all_orientation_cases": worst_end_reaction >= minimum,
                "load_over_C_percent": worst_end_reaction / BEARINGS["SKF_6204"]["C_N"] * 100.0,
                "load_over_C0_percent": worst_end_reaction / BEARINGS["SKF_6204"]["C0_N"] * 100.0,
                "float_architecture": BEARINGS["SKF_6204"]["float_architecture"],
                "main_interface_risk": BEARINGS["SKF_6204"]["main_interface_risk"],
            })
        load_case_summary.append(summary)

    data = {
        "study": "tr24x5_loadshare_floating_bearing_candidates_v2",
        "status": "ECCENTRICITY_FRICTION_DERIVED_REACTION_MINIMUM_LOAD_SCREEN_NO_BEARING_SELECTED",
        "source": str(SOURCE.relative_to(ROOT)),
        "loadshare_model": "simulation/results/tr24x5_twin_screw_loadshare_v1/tr24x5_twin_screw_loadshare_v1.json",
        "speed_rpm": SPEED_RPM,
        "NU202_minimum_load_reference_N": minimum_load_roller(SPEED_RPM, BEARINGS["SKF_NU_202_ECP"]),
        "catalogue_candidate_data": BEARINGS,
        "viscosity_sweep_cSt": VISCOSITIES_CST,
        "load_case_summary": load_case_summary,
        "cylindrical_roller_candidate_checks": roller_rows,
        "6204_viscosity_candidate_checks": ball_rows,
        "limitations": [
            "The reactions are taken from an eccentricity/thread-friction-derived split and a signed, mean-pitch-diameter straight-bevel force sweep; the CAO pitch-cone gears still have no teeth or contact geometry.",
            "The two-support free-body is a static reduced model. Payload eccentricity, carriage flexibility and thread friction are not measured; these torque shares are not measured cassette load splits.",
            "A minimum-load pass is not bearing selection and does not replace ISO 281 life, static safety, lubrication, contamination or thermal calculations.",
            "The 6204 calculation requires base-oil kinematic viscosity at the actual bearing operating temperature; ISO VG at 40 °C is not a direct substitute.",
            "The 6204 external sliding-ring arrangement still requires a designed axial sliding interface, anti-creep strategy, fretting/wear assessment, fit and stiffness checks.",
            "The NU202 changes the cross-shaft journals to Ø15 and the housings to Ø35; the N204 has different housing abutment geometry; these packaging changes are not designed here.",
            "Catalogue C, C0 and Pu ratios are reported as screening ratios only; they do not constitute complete fatigue or static checks.",
            "No bearing or shaft has been manufactured or tested; no vehicle has been lifted.",
        ],
    }
    return data


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_loadshare_floating_bearing_candidates_v2.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for filename, key in (
        ("loadshare_bearing_load_case_summary_v2.csv", "load_case_summary"),
        ("loadshare_cylindrical_roller_checks_v2.csv", "cylindrical_roller_candidate_checks"),
        ("loadshare_6204_viscosity_checks_v2.csv", "6204_viscosity_candidate_checks"),
    ):
        rows = data[key]
        with (OUT / filename).open("w", newline="", encoding="utf-8") as handle:
            fieldnames = list(dict.fromkeys(key for row in rows for key in row))
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    result = build()
    write_outputs(result)
    for row in result["load_case_summary"]:
        print(row["case_id"], row["load_share_case_id"], f"{row['left_torque_share']:.0%}/{row['right_torque_share']:.0%}",
              "min outer reaction", round(row["worst_outer_reaction_N"], 2),
              "NU202 ratio", round(row["SKF_NU_202_ECP_worst_load_ratio"], 3),
              "N204 ratio", round(row["SKF_N204_ECP_worst_load_ratio"], 3),
              "NU204 ratio", round(row["SKF_NU_204_ECP_worst_load_ratio"], 3),
              "6204 vmax cSt", round(row["SKF_6204_max_base_oil_viscosity_cSt"], 1))