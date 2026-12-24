#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""V3 cross-shaft foot actions from the signed V4 gear scenarios.

Rebuilds the beam with the current 516.5 mm Ø18 bar and Ø20 x 14 mm bearing
journals. Gravity is module -Z and is superposed with the signed tangential Z
mesh forces. The central 7204 pair axial force remains a pair-level action.
"""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
V4_PATH = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v4/tr24x5_nu202_loadshare_bevel_loads_v4.json"
ASSEMBLY_PATH = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
JOINT_PATH = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
DETAIL_BUILDER = ROOT / "cad/robot/builders/build_tr24x5_shaft_bearing_detail_v1.py"
OUT = ROOT / "simulation/results/tr24x5_v3_crossshaft_foot_equivalent_actions_v2"
X_START, X_END = -478.25, 38.25
SUPPORTS = [-420.0, -250.0, -236.0, -20.0]
GEARS = [-440.0, -220.0, 0.0]
JOURNAL_D = 20.0
JOURNAL_HALF_WIDTH = 7.0
BAR_D = 18.0
E_PA = 210.0e9
RHO = 7850.0
G = 9.81


def diameter_at(x_mid: float) -> float:
    return JOURNAL_D if any(abs(x_mid - s) < JOURNAL_HALF_WIDTH + 1e-9 for s in SUPPORTS) else BAR_D


def area(d_mm: float) -> float:
    d = d_mm / 1000.0
    return math.pi * d * d / 4.0


def inertia(d_mm: float) -> float:
    d = d_mm / 1000.0
    return math.pi * d**4 / 64.0


def solve_beam(point_loads: dict[float, float], include_self_weight: bool) -> dict[str, float]:
    """Variable-section Euler-Bernoulli beam with simple radial bearing supports."""
    nodes = {X_START, X_END, *SUPPORTS, *GEARS}
    for support in SUPPORTS:
        nodes.update((support - JOURNAL_HALF_WIDTH, support + JOURNAL_HALF_WIDTH))
    xs = sorted(nodes)
    index = {x: i for i, x in enumerate(xs)}
    n = len(xs)
    K = np.zeros((2*n, 2*n), dtype=float)
    F = np.zeros(2*n, dtype=float)
    for i, (xa, xb) in enumerate(zip(xs[:-1], xs[1:])):
        L = (xb - xa) / 1000.0
        d = diameter_at((xa + xb) / 2.0)
        EI = E_PA * inertia(d)
        k = EI / L**3 * np.array([
            [12, 6*L, -12, 6*L],
            [6*L, 4*L**2, -6*L, 2*L**2],
            [-12, -6*L, 12, -6*L],
            [6*L, 2*L**2, -6*L, 4*L**2],
        ])
        ids = [2*i, 2*i+1, 2*i+2, 2*i+3]
        K[np.ix_(ids, ids)] += k
        if include_self_weight:
            q = -RHO * G * area(d)
            F[ids] += np.array([q*L/2, q*L**2/12, q*L/2, -q*L**2/12])
    for x, value in point_loads.items():
        F[2*index[float(x)]] += float(value)
    fixed = [2*index[x] for x in SUPPORTS]
    free = [i for i in range(2*n) if i not in fixed]
    u = np.zeros(2*n)
    u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    residual = K @ u - F
    return {str(x): float(residual[2*index[x]]) for x in SUPPORTS}


def reduce_central_pair(ry: dict[str, float], rz: dict[str, float], axial_x: float) -> dict:
    stations = [-250.0, -236.0]
    ref = -243.0
    fy = -sum(ry[str(x)] for x in stations)
    fz = -sum(rz[str(x)] for x in stations)
    my = sum((x-ref) * rz[str(x)] for x in stations) / 1000.0
    mz = -sum((x-ref) * ry[str(x)] for x in stations) / 1000.0
    return {
        "interface_id": "cross_shaft_central_7204_db_o",
        "foot_reference_module_xyz_mm": [-243.0, -263.0, -25.0],
        "force_on_common_foot_N": {"Fx": float(axial_x), "Fy": fy, "Fz": fz},
        "moment_about_common_foot_Nm": {"Mx": None, "My": my, "Mz": mz},
        "support_reactions_on_shaft_N": {
            str(x): {"Ry": ry[str(x)], "Rz": rz[str(x)]} for x in stations
        },
        "axial_load_status": "PAIR_RESULTANT_ONLY_CONDITIONAL_ON_CENTRAL_7204_DB_O_LOCATING_FUNCTION_ROW_SPLIT_UNKNOWN",
        "moment_scope": "COUPLE_FROM_14MM_BEARING_STATION_SPACING_ONLY; SHAFT_AXIS_TO_FOOT_CONTACT_OFFSET_OMITTED",
    }


def single_outer_foot(ry: dict[str, float], rz: dict[str, float], x: float, interface_id: str, foot_xyz: list[float]) -> dict:
    key = str(float(x))
    return {
        "interface_id": interface_id,
        "foot_reference_module_xyz_mm": foot_xyz,
        "force_on_foot_N": {"Fx": None, "Fy": -ry[key], "Fz": -rz[key]},
        "moment_about_foot_Nm": {"Mx": None, "My": None, "Mz": None},
        "support_reaction_on_shaft_N": {"Ry": ry[key], "Rz": rz[key]},
        "axial_load_status": "NU204_FLOATING_ROLE_CONCEPT_ONLY_NO_AXIAL_REACTION_ASSIGNED",
        "moment_scope": "SHAFT_AXIS_TO_FOOT_CONTACT_OFFSET_OMITTED",
    }


def build() -> tuple[dict, list[dict]]:
    v4 = json.loads(V4_PATH.read_text())
    assembly = json.loads(ASSEMBLY_PATH.read_text())
    joints = json.loads(JOINT_PATH.read_text())
    geom = assembly["geometry_audit_v3"]
    drive = assembly["updated_drive_geometry"]
    bounds = [float(x) for x in drive["cross_shaft_bounds_x_mm"]]
    if bounds != [X_START, X_END] or not math.isclose(geom["cross_shaft_dimensions_mm"][0], X_END-X_START, abs_tol=1e-8):
        raise ValueError("Cross-shaft length/bounds no longer match V3 CAD")
    if [float(x) for x in drive["cross_shaft_support_stations_x_mm"]] != SUPPORTS:
        raise ValueError("V3 bearing stations changed; re-audit support geometry")
    if [float(x) for x in drive["cross_shaft_gear_stations_x_mm"]] != GEARS:
        raise ValueError("V3 gear stations changed; re-audit mesh geometry")
    if list(geom["cross_shaft_dimensions_mm"][1:]) != [BAR_D, BAR_D]:
        raise ValueError("V3 cross-shaft main bar diameter changed")
    foot_map = {x["interface_id"]: x for x in joints["bearing_foot_joints"]}
    axial_map = {
        (r["case_id"], r["load_share_case_id"], int(r["central_gear_axial_sign_assumption"])): r
        for r in v4["axial_sign_sweep"]
    }
    cases, csv_rows = [], []
    for scenario in v4["scenarios"]:
        basis = scenario["force_component_basis"]
        loads_y = {float(k): float(v) for k,v in basis["radial_plane_loads_Y_N"].items()}
        loads_z = {float(k): float(v) for k,v in basis["tangential_plane_loads_Z_N"].items()}
        ry = solve_beam(loads_y, False)
        rz = solve_beam(loads_z, True)  # tangential mesh load and gravity share module Z
        case_variants = []
        for axial_sign in (-1, 1):
            axial = axial_map[(scenario["case_id"], scenario["load_share_case_id"], axial_sign)]
            central = reduce_central_pair(ry, rz, float(axial["total_axial_force_on_crossshaft_signed_N"]))
            left_ref = foot_map["cross_shaft_left_nu204"]["foot_centre_module_xyz_mm"]
            right_ref = foot_map["cross_shaft_right_nu204"]["foot_centre_module_xyz_mm"]
            left = single_outer_foot(ry, rz, -420.0, "cross_shaft_left_nu204", left_ref)
            right = single_outer_foot(ry, rz, -20.0, "cross_shaft_right_nu204", right_ref)
            variant_id = f"{scenario['scenario_id']}|CA{axial_sign:+d}"
            row = {
                "scenario_id": variant_id, "base_v4_scenario_id": scenario["scenario_id"],
                "case_id": scenario["case_id"], "load_share_case_id": scenario["load_share_case_id"],
                "payload_reference_kg": scenario["payload_reference_kg"],
                "drive_sense": scenario["drive_sense"],
                "side_radial_force_sign_Y": scenario["side_radial_force_sign_Y"],
                "central_radial_force_sign_Y": scenario["central_radial_force_sign_Y"],
                "central_gear_axial_sign": axial_sign,
                "cross_shaft_feet": {"left_NU204": left, "central_7204_DB_O": central, "right_NU204": right},
                "applied_signed_loads": {"radial_Y_N": loads_y, "tangential_Z_N": loads_z, "shaft_self_weight_in_Z": True},
                "support_reactions_on_shaft": {"radial_Y_N": ry, "tangential_plus_weight_Z_N": rz},
                "axial_source": axial,
                "classification": "PRELIMINARY_V4_SIGNED_GEAR_LOAD_SCENARIO_ON_CURRENT_V3_CROSSSHAFT_GEOMETRY_NOT_DESIGN_RELEASE",
            }
            case_variants.append(row)
            for foot in (left, central, right):
                f = foot.get("force_on_foot_N", foot.get("force_on_common_foot_N"))
                m = foot.get("moment_about_foot_Nm", foot.get("moment_about_common_foot_Nm"))
                csv_rows.append({
                    "scenario_id": variant_id, "case_id": scenario["case_id"],
                    "load_share_case_id": scenario["load_share_case_id"],
                    "interface_id": foot["interface_id"], "central_gear_axial_sign": axial_sign,
                    "Fx_on_foot_N": f["Fx"], "Fy_on_foot_N": f["Fy"], "Fz_on_foot_N": f["Fz"],
                    "Mx_Nm": m["Mx"], "My_Nm": m["My"], "Mz_Nm": m["Mz"],
                    "status": "PARTIAL_V3_CURRENT_GEOMETRY_RADIAL_ACTIONS_AND_CONDITIONAL_CENTRAL_AXIAL_PAIR_LOAD",
                })
            cases.append(row)
    data = {
        "schema": "tr24x5_v3_crossshaft_foot_equivalent_actions_v2",
        "status": "PARTIAL_V4_SIGNED_ACTIONS_REBUILT_ON_CURRENT_V3_CROSSSHAFT_GEOMETRY",
        "sources": {
            "V4_scenario_source": str(V4_PATH.relative_to(ROOT)),
            "V3_assembly_geometry": str(ASSEMBLY_PATH.relative_to(ROOT)),
            "foot_reference_geometry": str(JOINT_PATH.relative_to(ROOT)),
            "bearing_journal_geometry_source": str(DETAIL_BUILDER.relative_to(ROOT)),
        },
        "geometry": {
            "cross_shaft_bounds_x_mm": bounds, "cross_shaft_length_mm": X_END-X_START,
            "main_bar_diameter_mm": BAR_D, "bearing_journal_diameter_mm": JOURNAL_D,
            "bearing_journal_width_mm": 2*JOURNAL_HALF_WIDTH,
            "bearing_stations_x_mm": SUPPORTS, "gear_stations_x_mm": GEARS,
            "central_pair_foot_centre_x_mm": -243.0,
        },
        "method": {
            "beam_model": "Variable-section Euler-Bernoulli beam; Ø18 main span, Ø20 x 14 mm bearing journals, four radial support translations restrained and rotations free.",
            "coordinate_mapping": "V3 module X is cross-shaft axis; radial mesh component is Y, tangential mesh component is Z; module +Z is vertical, gravity acts -Z.",
            "weight_superposition": "Signed tangential gear forces and shaft self-weight are superposed in the same global Z bending plane.",
            "central_pair_reduction": "Two radial support reactions at X=-250/-236 are reduced to the common foot at X=-243, retaining the 14 mm spacing couple.",
            "axial_path": "The V4 signed axial force on the cross-shaft is carried only as a pair-level conditional action at the central 7204 DB/O foot; the individual row split is unknown.",
            "sign": "Beam support reaction is the bearing action on shaft; reported foot force is equal-and-opposite shaft action on bearing/foot.",
            "material": "Generic E=210 GPa and density=7850 kg/m3; no grade or certificate selected.",
        },
        "scenario_count": len(cases), "base_v4_scenario_count": len(v4["scenarios"]),
        "central_axial_alternatives_per_base_scenario": 2, "csv_row_count": len(csv_rows),
        "cases": cases,
        "limitations": [
            "Smooth toothless pitch-cone envelopes do not define final tooth hand, contact, backlash or exact force-line positions.",
            "The V4 screw torque splits remain reduced static eccentricity/friction sensitivities, not measured sharing.",
            "The beam model assumes simple radial supports and does not include bearing stiffness, clearance, housing compliance or contact distribution.",
            "Gear/coupling/retainer masses are omitted from self-weight.",
            "The 7204 pair axial load is not divided between its rows and relies on the intended central locating function.",
            "Moments from shaft-axis to foot/contact plane offsets are omitted; only the couple from the 14 mm support spacing is included.",
            "No fastener, weld, preload, contact friction or local plate model is included.",
            "The result is not a complete six-component bearing-foot wrench; connection sizing and plate FEA remain unauthorized.",
        ],
        "authorization": {"populate_complete_joint_wrenches": False, "dimension_connections": False, "run_foundation_plate_fea": False},
    }
    return data, csv_rows


if __name__ == "__main__":
    data, rows = build()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_v3_crossshaft_foot_equivalent_actions_v2.json").write_text(json.dumps(data, indent=2) + "\n")
    with (OUT / "tr24x5_v3_crossshaft_foot_equivalent_actions_v2.csv").open("w", newline="") as h:
        writer = csv.DictWriter(h, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    print(f"status={data['status']} scenarios={data['scenario_count']} csv_rows={len(rows)}")
