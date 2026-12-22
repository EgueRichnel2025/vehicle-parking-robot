#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""First-pass stepped-beam screen for NU202 Ø15 mm end journals on the V3 shaft.

The current V3 radial beam loads are reused. The 15 mm journal is modelled as
an 11 mm long reduced section centred at each distal bearing station. Supports
remain ideal translation-only radial constraints. No shoulder notch Kt or
bearing/housing compliance is included.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json"
OUT = ROOT / "simulation/results/tr24x5_nu202_stepped_shaft_screen_v1"
OUT.mkdir(parents=True, exist_ok=True)

X_START_MM, X_END_MM = -478.25, 38.25
SUPPORTS_MM = [-420.0, -250.0, -236.0, -20.0]
GEAR_STATIONS_MM = [-440.0, -220.0, 0.0]
DISTAL_CENTRES_MM = [-420.0, -20.0]
BASE_D_MM = 18.0
NU202_JOURNAL_D_MM = 15.0
NU202_JOURNAL_WIDTH_MM = 11.0
E_PA = 210e9
RHO_KG_M3 = 7850.0
G_M_S2 = 9.81


def diameter_at(x_mm: float, stepped: bool) -> float:
    if stepped and any(abs(x_mm - c) <= NU202_JOURNAL_WIDTH_MM / 2.0 for c in DISTAL_CENTRES_MM):
        return NU202_JOURNAL_D_MM
    return BASE_D_MM


def circular_I_mm(diameter_mm: float) -> float:
    d = diameter_mm / 1000.0
    return math.pi * d**4 / 64.0


def area_m2(diameter_mm: float) -> float:
    d = diameter_mm / 1000.0
    return math.pi * d**2 / 4.0


def solve_beam(
    point_loads_n: dict[float, float],
    include_self_weight: bool,
    stepped: bool,
) -> dict:
    nodes = {X_START_MM, X_END_MM, *SUPPORTS_MM, *GEAR_STATIONS_MM}
    if stepped:
        for c in DISTAL_CENTRES_MM:
            nodes.update((c - NU202_JOURNAL_WIDTH_MM / 2.0, c, c + NU202_JOURNAL_WIDTH_MM / 2.0))
    xs = sorted(nodes)
    n = len(xs)
    dofs = 2 * n
    K = np.zeros((dofs, dofs), dtype=float)
    F = np.zeros(dofs, dtype=float)
    elem_data = []

    for i in range(n - 1):
        xa, xb = xs[i], xs[i + 1]
        length = (xb - xa) / 1000.0
        midpoint = (xa + xb) / 2.0
        d = diameter_at(midpoint, stepped)
        EI = E_PA * circular_I_mm(d)
        k = (EI / length**3) * np.array([
            [12, 6*length, -12, 6*length],
            [6*length, 4*length**2, -6*length, 2*length**2],
            [-12, -6*length, 12, -6*length],
            [6*length, 2*length**2, -6*length, 4*length**2],
        ])
        idx = [2*i, 2*i + 1, 2*i + 2, 2*i + 3]
        for a in range(4):
            for b in range(4):
                K[idx[a], idx[b]] += k[a, b]

        q = RHO_KG_M3 * G_M_S2 * area_m2(d) if include_self_weight else 0.0
        fe = np.array([
            q * length / 2.0,
            q * length**2 / 12.0,
            q * length / 2.0,
            -q * length**2 / 12.0,
        ])
        F[idx] += fe
        elem_data.append({
            "xa_mm": xa, "xb_mm": xb, "length_m": length,
            "diameter_mm": d, "EI_Nm2": EI, "q_N_per_m": q,
            "indices": idx, "consistent_load": fe,
        })

    index_by_x = {x: i for i, x in enumerate(xs)}
    for x, load in point_loads_n.items():
        F[2 * index_by_x[x]] += load

    constrained = [2 * index_by_x[x] for x in SUPPORTS_MM]
    free = [i for i in range(dofs) if i not in constrained]
    displacement = np.zeros(dofs)
    displacement[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    residual = K @ displacement - F
    reactions = {str(x): float(residual[2 * index_by_x[x]]) for x in SUPPORTS_MM}

    curvature_rows = []
    for elem in elem_data:
        i0, i1, i2, i3 = elem["indices"]
        v1, theta1, v2, theta2 = displacement[[i0, i1, i2, i3]]
        L = elem["length_m"]
        for r in (0.0, 0.25, 0.5, 0.75, 1.0):
            # Second derivatives of cubic Hermite beam shape functions.
            d2N1 = (-6.0 + 12.0 * r) / L**2
            d2N2 = (-4.0 + 6.0 * r) / L
            d2N3 = (6.0 - 12.0 * r) / L**2
            d2N4 = (-2.0 + 6.0 * r) / L
            curvature = d2N1*v1 + d2N2*theta1 + d2N3*v2 + d2N4*theta2
            moment = elem["EI_Nm2"] * curvature
            x = elem["xa_mm"] + r * (elem["xb_mm"] - elem["xa_mm"])
            curvature_rows.append({
                "x_mm": x, "element_mid_diameter_mm": elem["diameter_mm"],
                "moment_Nm": float(moment), "q_N_per_m": elem["q_N_per_m"],
            })

    neck_rows = []
    for row in curvature_rows:
        if any(abs(row["x_mm"] - c) <= NU202_JOURNAL_WIDTH_MM/2.0 + 1e-9 for c in DISTAL_CENTRES_MM):
            d = NU202_JOURNAL_D_MM if stepped else BASE_D_MM
            sigma = 32.0 * abs(row["moment_Nm"]) / (math.pi * (d/1000.0)**3) / 1e6
            neck_rows.append({**row, "section_diameter_mm": d, "nominal_bending_stress_MPa": sigma})

    max_row = max(neck_rows, key=lambda r: r["nominal_bending_stress_MPa"])
    return {
        "support_reactions_N": reactions,
        "neck_samples": neck_rows,
        "maximum_neck_nominal_stress_MPa": max_row["nominal_bending_stress_MPa"],
        "maximum_neck_moment_Nm": abs(max_row["moment_Nm"]),
        "maximum_neck_stress_x_mm": max_row["x_mm"],
        "maximum_absolute_moment_neck_Nm": max(abs(row["moment_Nm"]) for row in neck_rows),
    }


def build() -> dict:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    results = []
    samples = []
    for case in source["load_cases"]:
        cid = case["case_id"]
        gears = case["gear_loads"]
        lateral = float(case["gear_loads"]["left_right_lateral_transverse_resultant_N"])
        central = float(case["gear_loads"]["central_input_transverse_resultant_N"])
        point_loads = {-440.0: lateral, -220.0: central, 0.0: lateral}
        branch_torque = float(case["crossshaft_branch_torque_Nm"])

        # Two orthogonal load planes preserve the assumptions in the V3 source screen.
        base_gear = solve_beam(point_loads, False, False)
        base_weight = solve_beam({}, True, False)
        stepped_gear = solve_beam(point_loads, False, True)
        stepped_weight = solve_beam({}, True, True)

        # Merge moment samples on the same FE stations/fractions.
        merged = []
        for g_row, w_row in zip(stepped_gear["neck_samples"], stepped_weight["neck_samples"]):
            resultant_moment = math.hypot(g_row["moment_Nm"], w_row["moment_Nm"])
            sigma = 32.0 * resultant_moment / (math.pi * (NU202_JOURNAL_D_MM/1000.0)**3) / 1e6
            tau_15 = 16.0 * branch_torque / (math.pi * (NU202_JOURNAL_D_MM/1000.0)**3) / 1e6
            tau_18 = 16.0 * branch_torque / (math.pi * (BASE_D_MM/1000.0)**3) / 1e6
            vm_15 = math.sqrt(sigma**2 + 3.0*tau_15**2)
            bending_sigma_18 = 32.0 * resultant_moment / (math.pi * (BASE_D_MM/1000.0)**3) / 1e6
            vm_18 = math.sqrt(bending_sigma_18**2 + 3.0*tau_18**2)
            merged.append({
                "case_id": cid, "x_mm": g_row["x_mm"],
                "gear_plane_moment_Nm": g_row["moment_Nm"],
                "weight_plane_moment_Nm": w_row["moment_Nm"],
                "resultant_bending_moment_Nm": resultant_moment,
                "nominal_resultant_bending_stress_15mm_MPa": sigma,
                "nominal_torsional_shear_15mm_MPa": tau_15,
                "nominal_von_mises_15mm_MPa": vm_15,
                "nominal_resultant_bending_stress_18mm_MPa": bending_sigma_18,
                "nominal_torsional_shear_18mm_MPa": tau_18,
                "nominal_von_mises_18mm_MPa": vm_18,
                "branch_torque_Nm": branch_torque,
            })
        max_merged = max(merged, key=lambda r: r["nominal_von_mises_15mm_MPa"])

        # Compare the uniform 18 mm and stepped 15 mm nominal combined stresses.
        stress_at_15 = max_merged["nominal_resultant_bending_stress_15mm_MPa"]
        stress_same_moment_at_18 = max_merged["nominal_resultant_bending_stress_18mm_MPa"]
        reactions = {
            x: {
                "uniform18_mm_N": base_gear["support_reactions_N"][x] + base_weight["support_reactions_N"][x],
                "stepped15_mm_N": stepped_gear["support_reactions_N"][x] + stepped_weight["support_reactions_N"][x],
            }
            for x in base_gear["support_reactions_N"]
        }
        case_result = {
            "case_id": cid,
            "case_name": case["case_name"],
            "gear_transverse_loads_N": point_loads,
            "uniform18mm_max_neck_stress_MPa": max(
                32.0 * math.hypot(g["moment_Nm"], w["moment_Nm"]) /
                (math.pi * (BASE_D_MM/1000.0)**3) / 1e6
                for g, w in zip(base_gear["neck_samples"], base_weight["neck_samples"])
            ),
            "stepped15mm_max_neck_nominal_stress_MPa": stress_at_15,
            "same_moment_nominal_stress_at18mm_MPa": stress_same_moment_at_18,
            "stress_multiplier_15mm_vs18mm_at_same_moment": stress_at_15 / stress_same_moment_at_18 if stress_same_moment_at_18 else math.inf,
            "branch_torque_Nm": branch_torque,
            "maximum_neck_resultant_bending_moment_Nm": max_merged["resultant_bending_moment_Nm"],
            "maximum_neck_nominal_torsional_shear_15mm_MPa": max_merged["nominal_torsional_shear_15mm_MPa"],
            "maximum_neck_nominal_von_mises_15mm_MPa": max_merged["nominal_von_mises_15mm_MPa"],
            "maximum_neck_nominal_von_mises_18mm_MPa": max_merged["nominal_von_mises_18mm_MPa"],
            "maximum_neck_x_mm": max_merged["x_mm"],
            "maximum_absolute_neck_moment_gear_plane_Nm": stepped_gear["maximum_absolute_moment_neck_Nm"],
            "maximum_absolute_neck_moment_weight_plane_Nm": stepped_weight["maximum_absolute_moment_neck_Nm"],
            "reactions_by_support": reactions,
            "maximum_support_reaction_change_N": max(
                abs(v["stepped15_mm_N"] - v["uniform18_mm_N"]) for v in reactions.values()
            ),
        }
        results.append(case_result)
        samples.extend(merged)

    return {
        "study": "tr24x5_nu202_stepped_shaft_screen_v1",
        "status": "FIRST_PASS_BEAM_AND_NOMINAL_STRESS_SCREEN_NOT_SHAFT_VALIDATION",
        "geometry": {
            "shaft_span_mm": X_END_MM - X_START_MM,
            "base_shaft_diameter_mm": BASE_D_MM,
            "NU202_end_journal_diameter_mm": NU202_JOURNAL_D_MM,
            "NU202_end_journal_width_mm": NU202_JOURNAL_WIDTH_MM,
            "journal_centres_x_mm": DISTAL_CENTRES_MM,
            "support_stations_x_mm": SUPPORTS_MM,
            "gear_stations_x_mm": GEAR_STATIONS_MM,
        },
        "method": {
            "beam": "Euler-Bernoulli beam FEM with element-wise EI for 18 mm base shaft and 15 mm x 11 mm distal bearing journals",
            "supports": "radial translation constrained, rotation free, no bearing/housing compliance",
            "load_planes": "gear transverse resultants aligned in one plane; shaft self-weight solved in orthogonal plane",
            "stress": "nominal circular-section bending stress sigma=32M/(pi*d^3), Saint-Venant torsional shear tau=16T/(pi*d^3), and von Mises sqrt(sigma^2+3*tau^2); no stress concentration factor",
            "torque": "each distal shaft branch carries the per-branch cross-shaft torque from the central input gear to its lateral output pinion",
            "limits": "no shoulder notch Kt, fatigue, yielding, residual stresses, axial stress, bearing contact, housing flexibility or physical validation",
        },
        "load_cases": results,
        "neck_stress_samples": samples,
        "limitations": [
            "Gear-force vectors and signs are simplified from the existing toothless bevel-gear load screen.",
            "The point loads are idealized resultants at gear stations; true force distribution over tooth face is not modelled.",
            "The 15 mm neck is represented as a sharp constant-diameter 11 mm segment; shoulder radii and stress concentration are not modelled.",
            "The support is a point radial constraint; bearing stiffness, ring seating, fit and housing compliance are ignored.",
            "The combined nominal stress includes ideal Saint-Venant torsion through the distal journal, but not shoulder notch Kt, contact pressure, fatigue or stress concentration.",
            "The nominal stress is a first-pass elastic beam result, not a fatigue or allowable-stress assessment.",
            "No CAD is modified and no physical shaft exists for test.",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_nu202_stepped_shaft_screen_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for filename, key in (
        ("nu202_stepped_shaft_stress_summary_v1.csv", "load_cases"),
        ("nu202_stepped_shaft_stress_samples_v1.csv", "neck_stress_samples"),
    ):
        with (OUT / filename).open("w", newline="", encoding="utf-8") as f:
            rows = data[key]
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    data = build()
    write_outputs(data)
    for row in data["load_cases"]:
        print(row["case_id"], "uniform18 VM", round(row["maximum_neck_nominal_von_mises_18mm_MPa"], 4),
              "stepped15 VM", round(row["maximum_neck_nominal_von_mises_15mm_MPa"], 4),
              "tau15", round(row["maximum_neck_nominal_torsional_shear_15mm_MPa"], 4),
              "max reaction shift", round(row["maximum_support_reaction_change_N"], 6))
