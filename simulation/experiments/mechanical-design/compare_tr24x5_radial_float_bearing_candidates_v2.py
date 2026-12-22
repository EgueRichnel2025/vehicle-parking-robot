#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare NU202, NU204, N204 and 6204 radial-float candidates for V3."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json"
MOUNT = ROOT / "simulation/results/tr24x5_floating_bearing_mount_v1/tr24x5_floating_bearing_mount_v1.json"
OUT = ROOT / "simulation/results/tr24x5_radial_float_bearing_candidates_v2"
OUT.mkdir(parents=True, exist_ok=True)

SPEED_RPM = 1504.893
BEARINGS = {
    "SKF_NU_202_ECP": {
        "d_mm": 15.0, "D_mm": 35.0, "B_mm": 11.0,
        "C_N": 12500.0, "C0_N": 10200.0, "Pu_N": 1220.0,
        "kr": 0.15, "reference_speed_rpm": 22000.0,
        "limiting_speed_rpm": 26000.0, "axial_float_mm": 1.0,
        "spacer_diameter_range_mm": [17.4, 18.4],
        "shaft_abutment_min_mm": 21.0,
        "housing_abutment_max_mm": 31.3,
        "fit_architecture": "internal float; both rings can be positively retained in their seats",
    },
    "SKF_NU_204_ECP": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 28500.0, "C0_N": 22000.0, "Pu_N": 2750.0,
        "kr": 0.15, "reference_speed_rpm": 17000.0,
        "limiting_speed_rpm": 19000.0, "axial_float_mm": 1.0,
        "spacer_diameter_range_mm": [24.0, 25.4],
        "shaft_abutment_min_mm": 28.0,
        "housing_abutment_max_mm": 41.7,
        "fit_architecture": "internal float; both rings can be positively retained in their seats",
    },
    "SKF_N_204_ECP": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 28500.0, "C0_N": 22000.0, "Pu_N": 2750.0,
        "kr": 0.12, "reference_speed_rpm": 17000.0,
        "limiting_speed_rpm": 19000.0, "axial_float_mm": 1.0,
        "spacer_diameter_range_mm": [25.0, 40.0],
        "shaft_abutment_min_mm": 25.0,
        "housing_abutment_min_mm": 43.0,
        "housing_abutment_max_mm": 43.5,
        "fit_architecture": "internal float; inner ring has two flanges, outer ring none",
    },
    "SKF_6204": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 13500.0, "C0_N": 6550.0, "Pu_N": 280.0,
        "kr": 0.025, "reference_speed_rpm": 32000.0,
        "limiting_speed_rpm": 20000.0, "axial_float_mm": None,
        "spacer_diameter_range_mm": [25.6, 41.4],
        "shaft_abutment_min_mm": 25.6,
        "fit_architecture": "no internal float; one ring must slide in its seat",
    },
}


def minimum_load_roller(speed_rpm: float, b: dict) -> float:
    dm = (b["d_mm"] + b["D_mm"]) / 2.0
    return b["kr"] * (6.0 + 4.0 * speed_rpm / b["reference_speed_rpm"]) * (dm / 100.0) ** 2 * 1000.0


def minimum_load_6204(speed_rpm: float, viscosity_cst: float) -> float:
    b = BEARINGS["SKF_6204"]
    dm = (b["d_mm"] + b["D_mm"]) / 2.0
    return b["kr"] * (viscosity_cst * speed_rpm / 1000.0) ** (2.0 / 3.0) * (dm / 100.0) ** 2 * 1000.0


def build() -> dict:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    mount = json.loads(MOUNT.read_text(encoding="utf-8"))
    scene = json.loads((ROOT / "simulation/results/tr24x5_floating_bearing_mount_v1/v3_crossshaft_scene_geometry_v1.json").read_text(encoding="utf-8"))
    cases = []
    for case in source["load_cases"]:
        reactions = case["reactions"]["combined_radial_N"]
        for side, x in (("left", "-420.0"), ("right", "-20.0")):
            cases.append({
                "case_id": case["case_id"],
                "case_name": case["case_name"],
                "side": side,
                "radial_load_N": float(reactions[x]),
                "speed_rpm": SPEED_RPM,
            })

    roller_rows = []
    for bearing_id in ("SKF_NU_202_ECP", "SKF_NU_204_ECP", "SKF_N_204_ECP"):
        bearing = BEARINGS[bearing_id]
        minimum = minimum_load_roller(SPEED_RPM, bearing)
        for case in cases:
            load = case["radial_load_N"]
            roller_rows.append({
                **case,
                "bearing_id": bearing_id,
                "minimum_load_N": minimum,
                "load_over_minimum_ratio": load / minimum,
                "meets_minimum_load": load >= minimum,
                "load_over_C": load / bearing["C_N"],
                "load_over_C0": load / bearing["C0_N"],
                "load_over_Pu": load / bearing["Pu_N"],
            })

    viscosity_rows = []
    for viscosity in (15.0, 32.0, 46.0, 68.0, 100.0, 125.0, 150.0):
        minimum = minimum_load_6204(SPEED_RPM, viscosity)
        for case in cases:
            load = case["radial_load_N"]
            viscosity_rows.append({
                **case,
                "bearing_id": "SKF_6204",
                "base_oil_viscosity_cSt_at_operating_temperature": viscosity,
                "minimum_load_N": minimum,
                "load_over_minimum_ratio": load / minimum,
                "meets_minimum_load": load >= minimum,
                "load_over_C": load / BEARINGS["SKF_6204"]["C_N"],
                "load_over_C0": load / BEARINGS["SKF_6204"]["C0_N"],
            })

    core = scene["objects"]["Cross shaft | main bar Ø18 x 516.5 V3 extended for bevel pinions"]["bounds"]["dimensions_mm"]
    current_spacer_diameters = [
        min(scene["objects"][name]["bounds"]["dimensions_mm"][1:])
        for name in (
            "Cross shaft | NU204 spacer sleeve OD25 X-410",
            "Cross shaft | NU204 spacer sleeve OD25 X+0",
        )
    ]
    nu202 = BEARINGS["SKF_NU_202_ECP"]
    dm = (nu202["d_mm"] + nu202["D_mm"]) / 2
    nu202_min = minimum_load_roller(SPEED_RPM, nu202)
    min_reaction_420 = min(row["radial_load_N"] for row in cases if row["case_id"] == "mujoco_420kg_sf2")
    min_reaction_720 = min(row["radial_load_N"] for row in cases if row["case_id"] == "mujoco_720kg_sf2")
    max_reaction = max(row["radial_load_N"] for row in cases)

    return {
        "study": "tr24x5_radial_float_bearing_candidates_v2",
        "status": "CANDIDATE_COMPARISON_NO_SELECTION",
        "speed_rpm": SPEED_RPM,
        "catalogue_candidates": BEARINGS,
        "roller_minimum_load_comparison": roller_rows,
        "6204_viscosity_sweep": viscosity_rows,
        "NU202_geometry_impact": {
            "current_crossshaft_core_diameter_mm": min(core[1:]),
            "current_end_spacer_diameters_mm": current_spacer_diameters,
            "NU202_journal_nominal_diameter_mm": nu202["d_mm"],
            "NU202_journal_width_mm": nu202["B_mm"],
            "required_journal_diameter_reduction_from_current_core_mm": min(core[1:]) - nu202["d_mm"],
            "journal_radial_material_removal_mm_per_side_if_machined_from_18mm_core": (min(core[1:]) - nu202["d_mm"]) / 2.0,
            "local_bending_stress_multiplier_vs_18mm_bar_nominal": (min(core[1:]) / nu202["d_mm"]) ** 3,
            "local_bending_stiffness_ratio_vs_18mm_bar": (nu202["d_mm"] / min(core[1:])) ** 4,
            "local_torsional_stiffness_ratio_vs_18mm_bar": (nu202["d_mm"] / min(core[1:])) ** 4,
            "spacer_required_range_mm": nu202["spacer_diameter_range_mm"],
            "current_spacer_diameter_outside_NU202_range": any(
                not nu202["spacer_diameter_range_mm"][0] <= d <= nu202["spacer_diameter_range_mm"][1]
                for d in current_spacer_diameters
            ),
            "shaft_abutment_min_mm": nu202["shaft_abutment_min_mm"],
            "current_core_below_required_shaft_abutment_mm": nu202["shaft_abutment_min_mm"] > min(core[1:]),
            "housing_abutment_max_mm": nu202["housing_abutment_max_mm"],
            "bearing_OD_mm": nu202["D_mm"],
        },
        "summary": {
            "NU202_minimum_load_N": nu202_min,
            "NU202_margin_420kg_right_end_ratio": min_reaction_420 / nu202_min,
            "NU202_meets_420kg_both_ends": all(r["meets_minimum_load"] for r in roller_rows if r["bearing_id"] == "SKF_NU_202_ECP" and r["case_id"] == "mujoco_420kg_sf2"),
            "NU202_meets_720kg_both_ends": all(r["meets_minimum_load"] for r in roller_rows if r["bearing_id"] == "SKF_NU_202_ECP" and r["case_id"] == "mujoco_720kg_sf2"),
            "NU202_meets_all_existing_load_cases": all(r["meets_minimum_load"] for r in roller_rows if r["bearing_id"] == "SKF_NU_202_ECP"),
            "NU202_max_load_over_C_percent": max_reaction / nu202["C_N"] * 100.0,
            "NU202_max_load_over_C0_percent": max_reaction / nu202["C0_N"] * 100.0,
            "NU202_max_load_over_Pu_percent": max_reaction / nu202["Pu_N"] * 100.0,
            "NU204_minimum_load_N": minimum_load_roller(SPEED_RPM, BEARINGS["SKF_NU_204_ECP"]),
            "N204_minimum_load_N": minimum_load_roller(SPEED_RPM, BEARINGS["SKF_N_204_ECP"]),
        },
        "design_interpretation": [
            "NU202 ECP passes the current model minimum-load formula in all four load cases, but its margin at the least-loaded 420 kg right end is only about 1.13.",
            "NU202 has much lower C/C0 than NU204/N204; the current radial loads are small relative to C and C0, but no ISO 281 or static safety assessment is completed.",
            "NU202 requires a 15 mm journal, 35 mm housing bore and 11 mm bearing width; V3 currently shows 20 mm x 14 mm end journals and 47 mm bearing envelopes.",
            "Turning a local 15 mm journal from the Ø18 mm through-bar reduces local bending/torsional section properties; the simple nominal section ratio is reported but notch stress and fatigue are not calculated.",
            "The existing OD25 spacer sleeves are outside the NU202 SKF spacer range 17.4-18.4 mm; they must be redesigned.",
            "NU202 requires a shaft abutment d_b at least 21 mm, greater than the Ø18 mm core; the existing separate Ø28 shoulder mesh could be redesigned as a real collar/step, but its physical connection and contact faces are not defined.",
            "NU202 remains an internal-float bearing; outer ring and inner ring can be mounted securely rather than relying on a loose outer-ring sliding seat.",
            "The 6204 may satisfy the minimum-load criterion across a useful viscosity range but has the unresolved outer-ring sliding-fit/creep issue under load reversal.",
        ],
        "limitations": [
            "SKF NU202 ECP k_r and installation dimensions are taken from catalogue-derived SKF data; verify exact orderable variant and latest product documentation before procurement.",
            "Formula minimum-load pass is not a bearing life, reliability, lubrication or contamination validation.",
            "The 420 kg minimum-load margin is small; force-model uncertainty may remove it.",
            "NU202 local shaft notch stress, shoulder strength, fatigue and 15 mm journal load path are not calculated.",
            "No signed bevel force-vector load reversal analysis exists yet.",
            "No CAD modification, physical part manufacture or bearing test has been performed.",
        ],
        "sources": [
            "SKF NU202 ECP official catalogue row: https://cdn.skfmediahub.skf.com/api/public/09468794f5d8f85a/pdf_preview_medium/09468794f5d8f85a_pdf_preview_medium.pdf",
            "SKF NU202 ECP/C3 official product page: https://www.skf.com/us/productinfo/productid-NU%20202%20ECP%2FC3",
            "SKF cylindrical roller minimum load formula: https://cdn.skfmediahub.skf.com/api/public/0901d19680054a8a/pdf_preview_medium/0901d19680054a8a_pdf_preview_medium.pdf",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_radial_float_bearing_candidates_v2.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for filename, key in (
        ("radial_roller_minimum_loads_v2.csv", "roller_minimum_load_comparison"),
        ("6204_viscosity_minimum_loads_v2.csv", "6204_viscosity_sweep"),
    ):
        with (OUT / filename).open("w", newline="", encoding="utf-8") as f:
            rows = data[key]
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    data = build()
    write_outputs(data)
    print("NU202 min load:", round(data["summary"]["NU202_minimum_load_N"], 2), "N")
    print("NU202 passes 420 / 720 / all:", data["summary"]["NU202_meets_420kg_both_ends"],
          data["summary"]["NU202_meets_720kg_both_ends"], data["summary"]["NU202_meets_all_existing_load_cases"])
    print("NU202 420kg least-end margin:", round(data["summary"]["NU202_margin_420kg_right_end_ratio"], 3))
    print("NU202 maximum load / C:", round(data["summary"]["NU202_max_load_over_C_percent"], 3), "%")
    print("NU202 geometry impact:", json.dumps(data["NU202_geometry_impact"], ensure_ascii=False))
