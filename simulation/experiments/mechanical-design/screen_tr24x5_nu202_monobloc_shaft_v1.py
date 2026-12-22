#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""First-pass monobloc stepped cross-shaft screen for two SKF NU202 ECP seats.

Geometry is a one-piece turned shaft with Ø18 main spans, two Ø20 x 14 mm
central 7204 seats and Ø28 abutment collars, plus two Ø15 x 11 mm NU202 seats
flanked by Ø22 collars. Uses stepped Euler-Bernoulli beam FEM, shoulder-fillet
Kt equations for bending, and a torsional Kts sensitivity band outside its
published range. No CAD is modified.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json"
OUT = ROOT / "simulation/results/tr24x5_nu202_monobloc_shaft_screen_v1"
OUT.mkdir(parents=True, exist_ok=True)

X_START_MM, X_END_MM = -478.25, 38.25
SUPPORTS_MM = [-420.0, -250.0, -236.0, -20.0]
GEAR_STATIONS_MM = [-440.0, -220.0, 0.0]
BASE_D_MM = 18.0
NU202_SHOULDER_D_MM = 22.0
NU202_JOURNAL_D_MM = 15.0
NU202_JOURNAL_WIDTH_MM = 11.0
NU202_JOURNAL_CENTRES_MM = [-420.0, -20.0]
NU202_COLLAR_WIDTH_MM = 5.0
NU202_BEARING_FILLET_MM = 0.3
NU202_OUTER_FILLET_MM = 0.5
FIXED_7204_JOURNAL_D_MM = 20.0
FIXED_7204_BEARING_WIDTH_MM = 14.0
FIXED_7204_CENTRES_MM = [-250.0, -236.0]
FIXED_7204_ABUTMENT_D_MM = 28.0
FIXED_7204_COLLAR_WIDTH_MM = 3.0
FIXED_7204_BEARING_FILLET_MM = 0.5
FIXED_7204_OUTER_FILLET_MM = 0.8
E_PA = 210e9
RHO_KG_M3 = 7850.0
G_M_S2 = 9.81
TORSION_KTS_SENSITIVITY = [1.0, 1.5, 2.0, 2.5, 3.0]
FATIGUE_SE_SENSITIVITY_MPA = [100.0, 150.0, 200.0, 250.0]
YIELD_STRENGTH_SENSITIVITY_MPA = [250.0, 300.0, 340.0, 400.0]
C45E_NORMALIZED_REFERENCE = {"designation": "C45E +N (illustrative only)", "minimum_yield_for_>16_to_100mm_stock_MPa": 305.0,
                             "minimum_tensile_strength_for_>16_to_100mm_stock_MPa": 580.0,
                             "source": "Mipart C45E datasheet, September 2021; actual stock certificate required"}


def shaft_features() -> list[dict]:
    """Describe all integral bearing seats, abutments and their step roots."""
    rows: list[dict] = []
    for side, centre in (("left", -420.0), ("right", -20.0)):
        j0 = centre - NU202_JOURNAL_WIDTH_MM / 2
        j1 = centre + NU202_JOURNAL_WIDTH_MM / 2
        if side == "left":
            outboard = (j0 - NU202_COLLAR_WIDTH_MM, j0)
            inboard = (j1, j1 + NU202_COLLAR_WIDTH_MM)
            roots = [
                {"x_mm": outboard[0], "D_mm": NU202_SHOULDER_D_MM, "d_mm": BASE_D_MM,
                 "r_mm": NU202_OUTER_FILLET_MM, "role": "main18_to_left_outboard_shoulder22"},
                {"x_mm": j0, "D_mm": NU202_SHOULDER_D_MM, "d_mm": NU202_JOURNAL_D_MM,
                 "r_mm": NU202_BEARING_FILLET_MM, "role": "left_outboard_shoulder22_to_nu202_journal15"},
                {"x_mm": j1, "D_mm": NU202_SHOULDER_D_MM, "d_mm": NU202_JOURNAL_D_MM,
                 "r_mm": NU202_BEARING_FILLET_MM, "role": "nu202_journal15_to_left_inboard_shoulder22"},
                {"x_mm": inboard[1], "D_mm": NU202_SHOULDER_D_MM, "d_mm": BASE_D_MM,
                 "r_mm": NU202_OUTER_FILLET_MM, "role": "left_inboard_shoulder22_to_main18"},
            ]
        else:
            inboard = (j0 - NU202_COLLAR_WIDTH_MM, j0)
            outboard = (j1, j1 + NU202_COLLAR_WIDTH_MM)
            roots = [
                {"x_mm": inboard[0], "D_mm": NU202_SHOULDER_D_MM, "d_mm": BASE_D_MM,
                 "r_mm": NU202_OUTER_FILLET_MM, "role": "main18_to_right_inboard_shoulder22"},
                {"x_mm": j0, "D_mm": NU202_SHOULDER_D_MM, "d_mm": NU202_JOURNAL_D_MM,
                 "r_mm": NU202_BEARING_FILLET_MM, "role": "right_inboard_shoulder22_to_nu202_journal15"},
                {"x_mm": j1, "D_mm": NU202_SHOULDER_D_MM, "d_mm": NU202_JOURNAL_D_MM,
                 "r_mm": NU202_BEARING_FILLET_MM, "role": "nu202_journal15_to_right_outboard_shoulder22"},
                {"x_mm": outboard[1], "D_mm": NU202_SHOULDER_D_MM, "d_mm": BASE_D_MM,
                 "r_mm": NU202_OUTER_FILLET_MM, "role": "right_outboard_shoulder22_to_main18"},
            ]
        rows.extend([
            {"side": side, "feature": "nu202_bearing_journal",
             "x_min_mm": j0, "x_max_mm": j1, "diameter_mm": NU202_JOURNAL_D_MM},
            {"side": side, "feature": "nu202_inboard_abutment_collar",
             "x_min_mm": inboard[0], "x_max_mm": inboard[1], "diameter_mm": NU202_SHOULDER_D_MM},
            {"side": side, "feature": "nu202_outboard_abutment_collar",
             "x_min_mm": outboard[0], "x_max_mm": outboard[1], "diameter_mm": NU202_SHOULDER_D_MM},
        ])
        rows.extend({"side": side, "feature": "filleted_step_root", **root} for root in roots)

    for centre in FIXED_7204_CENTRES_MM:
        j0 = centre - FIXED_7204_BEARING_WIDTH_MM / 2
        j1 = centre + FIXED_7204_BEARING_WIDTH_MM / 2
        rows.append({
            "side": "centre", "feature": "fixed_7204_bearing_journal",
            "bearing_centre_x_mm": centre, "x_min_mm": j0, "x_max_mm": j1,
            "diameter_mm": FIXED_7204_JOURNAL_D_MM,
        })

    fixed_left = min(FIXED_7204_CENTRES_MM) - FIXED_7204_BEARING_WIDTH_MM / 2
    fixed_right = max(FIXED_7204_CENTRES_MM) + FIXED_7204_BEARING_WIDTH_MM / 2
    fixed_collars = [
        (fixed_left - FIXED_7204_COLLAR_WIDTH_MM, fixed_left, "left"),
        (fixed_right, fixed_right + FIXED_7204_COLLAR_WIDTH_MM, "right"),
    ]
    for x0, x1, side in fixed_collars:
        rows.append({
            "side": side, "feature": "fixed_7204_abutment_collar",
            "x_min_mm": x0, "x_max_mm": x1, "diameter_mm": FIXED_7204_ABUTMENT_D_MM,
        })

    fixed_roots = [
        {"x_mm": fixed_left - FIXED_7204_COLLAR_WIDTH_MM,
         "D_mm": FIXED_7204_ABUTMENT_D_MM, "d_mm": BASE_D_MM,
         "r_mm": FIXED_7204_OUTER_FILLET_MM, "role": "main18_to_left_7204_abutment28"},
        {"x_mm": fixed_left,
         "D_mm": FIXED_7204_ABUTMENT_D_MM, "d_mm": FIXED_7204_JOURNAL_D_MM,
         "r_mm": FIXED_7204_BEARING_FILLET_MM, "role": "left_7204_abutment28_to_journal20"},
        {"x_mm": fixed_right,
         "D_mm": FIXED_7204_ABUTMENT_D_MM, "d_mm": FIXED_7204_JOURNAL_D_MM,
         "r_mm": FIXED_7204_BEARING_FILLET_MM, "role": "right_7204_journal20_to_abutment28"},
        {"x_mm": fixed_right + FIXED_7204_COLLAR_WIDTH_MM,
         "D_mm": FIXED_7204_ABUTMENT_D_MM, "d_mm": BASE_D_MM,
         "r_mm": FIXED_7204_OUTER_FILLET_MM, "role": "right_7204_abutment28_to_main18"},
    ]
    rows.extend({"side": "centre", "feature": "filleted_step_root", **root} for root in fixed_roots)
    return rows


def diameter_at(x_mm: float) -> float:
    """Return the local turned-shaft diameter at a section midpoint."""
    fixed_left = min(FIXED_7204_CENTRES_MM) - FIXED_7204_BEARING_WIDTH_MM / 2
    fixed_right = max(FIXED_7204_CENTRES_MM) + FIXED_7204_BEARING_WIDTH_MM / 2
    fixed_collars = (
        (fixed_left - FIXED_7204_COLLAR_WIDTH_MM, fixed_left),
        (fixed_right, fixed_right + FIXED_7204_COLLAR_WIDTH_MM),
    )
    if any(a < x_mm < b for a, b in fixed_collars):
        return FIXED_7204_ABUTMENT_D_MM
    for centre in FIXED_7204_CENTRES_MM:
        j0 = centre - FIXED_7204_BEARING_WIDTH_MM / 2
        j1 = centre + FIXED_7204_BEARING_WIDTH_MM / 2
        if j0 < x_mm < j1:
            return FIXED_7204_JOURNAL_D_MM

    for side, centre in (("left", -420.0), ("right", -20.0)):
        j0 = centre - NU202_JOURNAL_WIDTH_MM / 2
        j1 = centre + NU202_JOURNAL_WIDTH_MM / 2
        if j0 < x_mm < j1:
            return NU202_JOURNAL_D_MM
        collars = ((j0 - NU202_COLLAR_WIDTH_MM, j0), (j1, j1 + NU202_COLLAR_WIDTH_MM))
        if any(a < x_mm < b for a, b in collars):
            return NU202_SHOULDER_D_MM
    return BASE_D_MM


def circular_I_mm(diameter_mm: float) -> float:
    d = diameter_mm / 1000.0
    return math.pi * d**4 / 64.0


def area_m2(diameter_mm: float) -> float:
    d = diameter_mm / 1000.0
    return math.pi * d**2 / 4.0


def kt_bending_shoulder(D: float, d: float, r: float) -> float:
    """Pilkey/Ames-style stepped round-shaft shoulder Kt equation, bending."""
    h_over_r = (D - d) / (2.0 * r)
    if not 2.0 <= h_over_r <= 20.0:
        raise ValueError(f"bending Kt correlation outside range h/r={h_over_r:.3f}")
    if h_over_r <= 2.0:
        q = math.sqrt(h_over_r)
        c1 = 0.947 + 1.206*q - 0.131*h_over_r
        c2 = 0.022 - 3.405*q + 0.915*h_over_r
        c3 = 0.869 + 1.777*q - 0.555*h_over_r
        c4 = -0.810 + 0.422*q - 0.260*h_over_r
    else:
        q = math.sqrt(h_over_r)
        c1 = 1.232 + 0.832*q - 0.008*h_over_r
        c2 = -3.813 + 0.968*q - 0.260*h_over_r
        c3 = 7.423 - 4.868*q + 0.869*h_over_r
        c4 = -3.839 + 3.070*q - 0.600*h_over_r
    two_h_over_D = (D - d) / D
    return c1 + c2*two_h_over_D + c3*two_h_over_D**2 + c4*two_h_over_D**3


def kt_torsion_shoulder(D: float, d: float, r: float) -> float | None:
    """Closed-form torsional Kts; returns None outside published fit range."""
    h_over_r = (D - d) / (2.0 * r)
    if not 0.25 <= h_over_r <= 4.0:
        return None
    q = math.sqrt(h_over_r)
    c1 = 0.905 + 0.783*q - 0.075*h_over_r
    c2 = -0.437 - 1.969*q + 0.553*h_over_r
    c3 = 1.557 + 1.073*q - 0.578*h_over_r
    c4 = -1.061 + 0.171*q + 0.086*h_over_r
    two_h_over_D = (D - d) / D
    return c1 + c2*two_h_over_D + c3*two_h_over_D**2 + c4*two_h_over_D**3


def solve_beam(point_loads_n: dict[float, float], include_self_weight: bool) -> dict:
    nodes = {X_START_MM, X_END_MM, *SUPPORTS_MM, *GEAR_STATIONS_MM}
    for feature in shaft_features():
        if "x_min_mm" in feature:
            nodes.update((feature["x_min_mm"], feature["x_max_mm"]))
        elif feature["feature"] == "filleted_step_root":
            nodes.add(feature["x_mm"])
    xs = sorted(nodes)
    index = {x: i for i, x in enumerate(xs)}
    n = len(xs)
    K = np.zeros((2*n, 2*n), dtype=float)
    F = np.zeros(2*n, dtype=float)
    elements = []
    for i in range(n-1):
        xa, xb = xs[i], xs[i+1]
        L = (xb-xa)/1000.0
        d = diameter_at((xa+xb)/2)
        EI = E_PA*circular_I_mm(d)
        ke = EI/L**3*np.array([
            [12,6*L,-12,6*L],[6*L,4*L**2,-6*L,2*L**2],
            [-12,-6*L,12,-6*L],[6*L,2*L**2,-6*L,4*L**2],
        ])
        ids = [2*i,2*i+1,2*i+2,2*i+3]
        K[np.ix_(ids,ids)] += ke
        q = RHO_KG_M3*G_M_S2*area_m2(d) if include_self_weight else 0.0
        fe = np.array([q*L/2,q*L**2/12,q*L/2,-q*L**2/12])
        F[ids] += fe
        elements.append((xa,xb,L,d,EI,ids))
    for x, load in point_loads_n.items():
        F[2*index[x]] += load
    constrained = [2*index[x] for x in SUPPORTS_MM]
    free = [i for i in range(2*n) if i not in constrained]
    u = np.zeros(2*n)
    u[free] = np.linalg.solve(K[np.ix_(free,free)],F[free])
    reactions = {str(x): float((K@u-F)[2*index[x]]) for x in SUPPORTS_MM}
    samples = []
    for xa,xb,L,d,EI,ids in elements:
        v1,t1,v2,t2 = u[ids]
        for f in (0.0,0.25,0.5,0.75,1.0):
            d2n1=(-6+12*f)/L**2
            d2n2=(-4+6*f)/L
            d2n3=(6-12*f)/L**2
            d2n4=(-2+6*f)/L
            curvature=d2n1*v1+d2n2*t1+d2n3*v2+d2n4*t2
            samples.append({"x_mm":xa+f*(xb-xa),"moment_Nm":float(EI*curvature),"diameter_mm":d})
    return {"reactions_N":reactions,"moment_samples":samples}


def nearest_moment(samples: list[dict], x: float) -> float:
    return sum(sorted(samples,key=lambda r:abs(r["x_mm"]-x))[:2][i]["moment_Nm"] for i in range(2))/2.0


def build() -> dict:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    features = shaft_features()
    roots = [r for r in features if r["feature"] == "filleted_step_root"]
    case_results = []
    root_results = []
    for case in source["load_cases"]:
        cid = case["case_id"]
        gear = case["gear_loads"]
        lateral = float(gear["left_right_lateral_transverse_resultant_N"])
        central = float(gear["central_input_transverse_resultant_N"])
        points = {-440.0:lateral,-220.0:central,0.0:lateral}
        branch_torque = float(case["crossshaft_branch_torque_Nm"])
        gear_result = solve_beam(points,False)
        weight_result = solve_beam({},True)
        combined_reactions = {
            x: math.hypot(gear_result["reactions_N"][x],weight_result["reactions_N"][x])
            for x in gear_result["reactions_N"]
        }
        case_roots = []
        for root in roots:
            x = float(root["x_mm"])
            M = math.hypot(nearest_moment(gear_result["moment_samples"],x),
                           nearest_moment(weight_result["moment_samples"],x))
            d = min(float(root["D_mm"]),float(root["d_mm"]))
            Ktb = kt_bending_shoulder(root["D_mm"],root["d_mm"],root["r_mm"])
            sigma_nom = 32*M/(math.pi*(d/1000.0)**3)/1e6
            tau_nom = 16*branch_torque/(math.pi*(d/1000.0)**3)/1e6
            Kts_exact = kt_torsion_shoulder(root["D_mm"],root["d_mm"],root["r_mm"])
            rows = []
            for Kts in TORSION_KTS_SENSITIVITY:
                sigma_b_peak = Ktb*sigma_nom
                tau_peak = Kts*tau_nom
                vm = math.sqrt(sigma_b_peak**2+3*tau_peak**2)
                rows.append({
                    "Kts_sensitivity":Kts,
                    "nominal_bending_MPa":sigma_nom,
                    "Ktb_bending":Ktb,
                    "peak_bending_MPa":sigma_b_peak,
                    "nominal_torsional_shear_MPa":tau_nom,
                    "peak_torsional_shear_MPa":tau_peak,
                    "von_mises_MPa":vm,
                    "fatigue_alternating_equivalent_MPa":vm,
                    "fatigue_life_interpretation":"fully reversed rotating bending and fully reversed drive torque assumed; sensitivity only, no material endurance limit selected",
                })
            case_root = {
                "case_id":cid,"side":root["side"],"step_role":root["role"],
                "x_root_mm":x,"D_mm":root["D_mm"],"d_mm":d,"fillet_r_mm":root["r_mm"],
                "local_resultant_bending_moment_Nm":M,
                "branch_torque_Nm":branch_torque,
                "Kt_bending":Ktb,"Kts_torsion_closed_form":Kts_exact,
                "torsion_formula_range_status":"WITHIN_RANGE" if Kts_exact is not None else "OUTSIDE_PUBLISHED_CORRELATION_RANGE_REQUIRE_FEA",
                "stress_sensitivity":rows,
            }
            case_roots.append(case_root)
            root_results.append(case_root)
        max_root = max(case_roots,key=lambda r:r["stress_sensitivity"][-1]["von_mises_MPa"])
        max_VM = max_root["stress_sensitivity"][-1]["von_mises_MPa"]
        case_results.append({
            "case_id":cid,"case_name":case["case_name"],
            "shaft_branch_torque_Nm":branch_torque,
            "maximum_nominal_reaction_N":max(combined_reactions.values()),
            "maximum_root_vm_MPa_at_Kts3":max_VM,
            "maximum_stress_root_role":max_root["step_role"],
            "maximum_stress_root_x_mm":max_root["x_root_mm"],
            "support_reactions_N":combined_reactions,
        })

    # Material-independent fatigue sensitivity at the worst stress root / case.
    worst = max(root_results,key=lambda r:r["stress_sensitivity"][-1]["von_mises_MPa"])
    worst_vm = worst["stress_sensitivity"][-1]["von_mises_MPa"]
    fatigue_sensitivity = []
    for Se in FATIGUE_SE_SENSITIVITY_MPA:
        fatigue_sensitivity.append({
            "assumed_corrected_endurance_limit_MPa":Se,
            "worst_case_equivalent_alternating_stress_MPa":worst_vm,
            "endurance_limit_over_stress_ratio":Se/worst_vm,
            "status":"sensitivity only; Se is not established for a selected material, surface, size, reliability, temperature or manufacturing process",
        })
    yield_sensitivity = [
        {"assumed_yield_strength_MPa":Sy,"worst_case_notch_vm_MPa":worst_vm,
         "yield_strength_over_peak_vm_ratio":Sy/worst_vm,
         "status":"sensitivity only; material condition and certified Re are not selected"}
        for Sy in YIELD_STRENGTH_SENSITIVITY_MPA
    ]

    return {
        "study":"tr24x5_nu202_monobloc_shaft_screen_v1",
        "status":"MONOBLOC_GEOMETRY_CANDIDATE_STRESS_SENSITIVITY_ONLY_NOT_RELEASED",
        "geometry":{
            "one_piece_stock_assumption":"single turned blank with initial stock diameter at least 28 mm; integral bearing seats and abutments; no separate Ø20 journal sleeves",
            "base_shaft_diameter_mm":BASE_D_MM,
            "nu202_journal_diameter_mm":NU202_JOURNAL_D_MM,
            "nu202_journal_width_mm":NU202_JOURNAL_WIDTH_MM,
            "nu202_journal_centres_x_mm":NU202_JOURNAL_CENTRES_MM,
            "nu202_journal_intervals_x_mm":[[c-NU202_JOURNAL_WIDTH_MM/2,c+NU202_JOURNAL_WIDTH_MM/2] for c in NU202_JOURNAL_CENTRES_MM],
            "nu202_abutment_shoulder_diameter_mm":NU202_SHOULDER_D_MM,
            "nu202_abutment_shoulder_width_mm":NU202_COLLAR_WIDTH_MM,
            "fixed_7204_journal_diameter_mm":FIXED_7204_JOURNAL_D_MM,
            "fixed_7204_bearing_width_mm":FIXED_7204_BEARING_WIDTH_MM,
            "fixed_7204_centres_x_mm":FIXED_7204_CENTRES_MM,
            "fixed_7204_journal_intervals_x_mm":[[c-FIXED_7204_BEARING_WIDTH_MM/2,c+FIXED_7204_BEARING_WIDTH_MM/2] for c in FIXED_7204_CENTRES_MM],
            "fixed_7204_pair_stack_interval_x_mm":[min(FIXED_7204_CENTRES_MM)-FIXED_7204_BEARING_WIDTH_MM/2,max(FIXED_7204_CENTRES_MM)+FIXED_7204_BEARING_WIDTH_MM/2],
            "fixed_7204_abutment_shoulder_diameter_mm":FIXED_7204_ABUTMENT_D_MM,
            "fixed_7204_abutment_shoulder_width_mm":FIXED_7204_COLLAR_WIDTH_MM,
            "fixed_7204_abutment_collar_intervals_x_mm":[
                [min(FIXED_7204_CENTRES_MM)-FIXED_7204_BEARING_WIDTH_MM/2-FIXED_7204_COLLAR_WIDTH_MM,min(FIXED_7204_CENTRES_MM)-FIXED_7204_BEARING_WIDTH_MM/2],
                [max(FIXED_7204_CENTRES_MM)+FIXED_7204_BEARING_WIDTH_MM/2,max(FIXED_7204_CENTRES_MM)+FIXED_7204_BEARING_WIDTH_MM/2+FIXED_7204_COLLAR_WIDTH_MM]
            ],
            "nu202_abutment_checks":{
                "journal_15mm_matches_bore":True,
                "journal_11mm_matches_bearing_width":True,
                "shoulder22_vs_db_min21_both_sides":"PASS_NOMINAL",
                "two_integral_shoulders_flank_each_inner_ring":True,
                "base_land18_vs_da_17_4_to18_4":"18_mm_within_diameter_envelope_but_spacer_function_not_modelled",
                "housing_shoulder_Da_max31_3":"must be designed in a Ø35 bearing housing",
                "bearing_s_max_mm":1.0
            },
            "fixed_7204_abutment_checks":{
                "journal20_matches_bore":True,
                "two_14mm_bearing_seats_form_28mm_pair_stack":True,
                "shoulder28_vs_shaft_abutment_min25_6":"PASS_NOMINAL",
                "pair_inner_ring_stack_between_integral_outer_shoulders":True,
                "fit_preload_and_axial_clamp":"not designed; bearing and shaft drawing confirmation required"
            },
            "fillet_radii_mm":{
                "nu202_bearing_adjacent_steps":NU202_BEARING_FILLET_MM,
                "nu202_collar_to_base18":NU202_OUTER_FILLET_MM,
                "fixed_7204_bearing_adjacent_steps":FIXED_7204_BEARING_FILLET_MM,
                "fixed_7204_collar_to_base18":FIXED_7204_OUTER_FILLET_MM
            },
            "fillet_clearance_note":"NU202 r=0.3 mm and 7204 r=0.5 mm are provisional catalogue-envelope checks only; verify the exact bearing drawing, chamfer mapping and shoulder face before release"
        },
        "feature_table":features,
        "load_cases":case_results,
        "step_root_stresses":root_results,
        "fatigue_sensitivity":fatigue_sensitivity,
        "yield_sensitivity":yield_sensitivity,
        "material_reference":C45E_NORMALIZED_REFERENCE,
        "method":{
            "beam":"Euler-Bernoulli variable-section 1D FEM; diameters 15, 18, 20, 22 and 28 mm; both fixed 7204 seats and both NU202 journals included; gear loads and self-weight in orthogonal planes",
            "notch_bending":"stepped-round-shaft shoulder-fillet Kt polynomial; D/d and h/r ranges checked",
            "notch_torsion":"published Kts polynomial only available over h/r 0.25-4; Kts sensitivity 1-3 used when out of range; do not interpret a selected factor",
            "fatigue":"rotating bending treated fully reversed; lifting/lowering torque treated fully reversed for conservative comparison; Goodman not evaluated because no mean stress/material Se",
            "material":"C45E +N datasheet values are a reference case only, not a material selection; no certified stock",
        },
        "limitations":[
            "No 3D elastic FEA of the 3D fillet, collar and bearing interface; torsion Kts at the bearing-adjacent steps is outside the cited correlation range.",
            "Kt bending polynomial is a theoretical shoulder-fillet estimate; local geometry, tool runout and bearing chamfer contact require drawing verification.",
            "No notch sensitivity q, corrected endurance limit Se, Goodman/ASME elliptic diagram, Miner damage or finite-life S-N calculation is completed.",
            "C45E +N values are an illustrative supplier datasheet reference, not a purchased/certified material lot.",
            "No axial stress from signed bevel thrust, fretting, hub fit, keyway/spline stress, gear tooth contact or bearing fit pressure is included.",
            "Load reversals are simplified; actual bevel force vectors must be resolved in both drive directions.",
            "No bearing life, lubrication, housing stiffness or physical test has been performed.",
            "The central 7204 stack is represented by two Ø20 x 14 mm journals and integral Ø28 abutment collars; fit, preload and actual ring clamping remain unresolved.",
            "The NU202 inner rings are conceptually flanked by Ø22 collars on both sides; final axial face contact, fit and tolerance stack remain unresolved.",
            "No V3 CAD is changed.",
        ],
        "sources":[
            "SKF NU202 ECP technical data and abutment dimensions: https://documents.klium.com/0e214905-ddc2-4fd9-ab03-3467b97b941e/en/technical-data-sheet-skf-nu-202-ecp-nu-202-ecp-en.pdf",
            "Shoulder-fillet Kt equations adapted from Pilkey, Formulas for Stress, Strain, and Structural Matrices, as transcribed by Amesweb: https://amesweb.info/stress-concentration-factor-calculator/shaft-shoulder-fillet.aspx",
            "C45E material data sheet (minimum Re/Rm in normalized condition): https://mipmipprocms.blob.core.windows.net/mipart-cms/assets/cms/mipart_Material_data_sheet_Steel_1_1191_C45_E_September2021_51770782a6.pdf",
            "SKF bearing rings axial location; internally floating cylindrical roller bearings can have both rings secured: https://www.skf.com/group/products/super-precision-bearings/principles/bearing-selection-process/bearing-interfaces/axial-location-of-bearing-rings",
        ],
    }


def write_outputs(data:dict)->None:
    (OUT/"tr24x5_nu202_monobloc_shaft_screen_v1.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    for filename,key in (("monobloc_shaft_case_summary_v1.csv","load_cases"),("monobloc_shaft_step_root_stress_v1.csv","step_root_stresses"),("monobloc_fatigue_sensitivity_v1.csv","fatigue_sensitivity"),("monobloc_yield_sensitivity_v1.csv","yield_sensitivity")):
        with (OUT/filename).open("w",newline="",encoding="utf-8") as f:
            rows=data[key]
            writer=csv.DictWriter(f,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__=="__main__":
    data=build()
    write_outputs(data)
    print("status:",data["status"])
    for row in data["load_cases"]:
        print(row["case_id"],"VM Kts=3",round(row["maximum_root_vm_MPa_at_Kts3"],3),
              "root",row["maximum_stress_root_role"],"x",row["maximum_stress_root_x_mm"])
    print("Kt bending roots:")
    for r in data["step_root_stresses"][:6]:
        print(r["step_role"],r["side"],"Kt_b",round(r["Kt_bending"],3),"Kts exact",r["Kts_torsion_closed_form"])
