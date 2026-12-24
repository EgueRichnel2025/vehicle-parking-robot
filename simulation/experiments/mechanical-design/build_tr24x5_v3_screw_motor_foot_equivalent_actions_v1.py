#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build partial, sign-preserving actions for V3 screw and motor-input feet.

Uses the 384 V4 signed bevel/load-share scenarios and current V3 CAD stations.
The output is not a complete six-component joint wrench and cannot authorize
connection sizing or foundation-plate FEA.
"""
from __future__ import annotations
import csv
import json
import math
from pathlib import Path
from typing import Any
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
V4_PATH = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v4/tr24x5_nu202_loadshare_bevel_loads_v4.json"
LOADSHARE_PATH = ROOT / "simulation/results/tr24x5_twin_screw_loadshare_v1/tr24x5_twin_screw_loadshare_v1.json"
ASSEMBLY_PATH = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
JOINT_PATH = ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
OUT = ROOT / "simulation/results/tr24x5_v3_screw_motor_foot_equivalent_actions_v1"
E_PA = 210.0e9
RHO_KG_M3 = 7850.0
G_M_S2 = 9.81


def section_area_m2(d_mm: float) -> float:
    d = d_mm / 1000.0
    return math.pi * d * d / 4.0


def second_moment_m4(d_mm: float) -> float:
    d = d_mm / 1000.0
    return math.pi * d**4 / 64.0


def solve_beam(
    start_mm: float,
    end_mm: float,
    supports_mm: list[float],
    point_loads_n: dict[float, float],
    distributed_loads_n_per_m: list[tuple[float, float, float]],
    stiffness_diameter_mm: float,
) -> dict[str, float]:
    """Euler-Bernoulli beam; translation restrained and rotation free at supports."""
    nodes = {float(start_mm), float(end_mm), *(float(x) for x in supports_mm), *(float(x) for x in point_loads_n)}
    for a, b, _ in distributed_loads_n_per_m:
        nodes.update((float(a), float(b)))
    xs = sorted(nodes)
    if any(x < start_mm - 1e-9 or x > end_mm + 1e-9 for x in xs):
        raise ValueError("load/support lies outside beam domain")
    index = {x: i for i, x in enumerate(xs)}
    n = len(xs)
    K = np.zeros((2*n, 2*n), dtype=float)
    F = np.zeros(2*n, dtype=float)
    EI = E_PA * second_moment_m4(stiffness_diameter_mm)
    for i, (xa, xb) in enumerate(zip(xs[:-1], xs[1:])):
        L = (xb - xa) / 1000.0
        ke = EI / L**3 * np.array([
            [12, 6*L, -12, 6*L],
            [6*L, 4*L**2, -6*L, 2*L**2],
            [-12, -6*L, 12, -6*L],
            [6*L, 2*L**2, -6*L, 4*L**2],
        ])
        ids = [2*i, 2*i+1, 2*i+2, 2*i+3]
        K[np.ix_(ids, ids)] += ke
        q = sum(float(w) for a, b, w in distributed_loads_n_per_m if xa >= a - 1e-8 and xb <= b + 1e-8)
        if q:
            F[ids] += np.array([q*L/2, q*L**2/12, q*L/2, -q*L**2/12])
    for x, load in point_loads_n.items():
        F[2*index[float(x)]] += float(load)
    constrained = [2*index[float(x)] for x in supports_mm]
    free = [i for i in range(2*n) if i not in constrained]
    u = np.zeros(2*n)
    u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    residual = K @ u - F
    return {str(float(x)): float(residual[2*index[float(x)]]) for x in supports_mm}


def screw_weight_segments(bounds: list[float], thread_bounds: list[float]) -> list[tuple[float, float, float]]:
    a, b = bounds
    t0, t1 = thread_bounds
    d_core, d_major = 18.5, 24.0
    segments = []
    for x0, x1, d in ((a, t0, d_core), (t0, t1, d_major), (t1, b, d_core)):
        q = RHO_KG_M3 * G_M_S2 * section_area_m2(d)
        segments.append((x0, x1, -q))  # gravity acts in module -Z
    return segments


def opposite(value: float) -> float:
    return -float(value)


def vector_action(force_x: float, force_y: float | None, force_z: float) -> dict[str, float | None]:
    return {"Fx_N": float(force_x), "Fy_N": None if force_y is None else float(force_y), "Fz_N": float(force_z)}


def reduce_two_bearing_foot(
    reactions_x: dict[str, float], reactions_z: dict[str, float], supports: list[float], reference_y: float,
) -> dict:
    """Reduce shaft-on-bearing actions, including the couple from bearing spacing."""
    fx = -sum(reactions_x[str(float(y))] for y in supports)
    fz = -sum(reactions_z[str(float(y))] for y in supports)
    mx = -sum((float(y)-reference_y) * reactions_z[str(float(y))] for y in supports) / 1000.0
    mz = sum((float(y)-reference_y) * reactions_x[str(float(y))] for y in supports) / 1000.0
    return {
        "force_on_common_foot_N": {"Fx": fx, "Fy": None, "Fz": fz},
        "moment_about_common_foot_Nm": {"Mx": mx, "My": None, "Mz": mz},
        "reference_y_module_mm": reference_y,
        "support_reactions_on_shaft_N": {
            str(float(y)): {"Rx": reactions_x[str(float(y))], "Rz": reactions_z[str(float(y))]}
            for y in supports
        },
        "moment_scope": "COUPLE_FROM_14MM_BEARING_STATION_SPACING_ONLY; FORCE_LINE_OFFSET_TO_FOOT_CONTACT_OMITTED",
    }


def single_bearing_foot(reactions_x: dict[str, float], reactions_z: dict[str, float], y: float) -> dict:
    key = str(float(y))
    return {
        "force_on_foot_N": {"Fx": opposite(reactions_x[key]), "Fy": None, "Fz": opposite(reactions_z[key])},
        "moment_about_foot_Nm": {"Mx": None, "My": None, "Mz": None},
        "support_reaction_on_shaft_N": {"Rx": reactions_x[key], "Rz": reactions_z[key]},
        "moment_scope": "BEARING_AXIS_TO_FOOT_CONTACT_OFFSET_OMITTED",
    }


def build() -> dict:
    v4 = json.loads(V4_PATH.read_text())
    loadshare = json.loads(LOADSHARE_PATH.read_text())
    assembly = json.loads(ASSEMBLY_PATH.read_text())
    joints = json.loads(JOINT_PATH.read_text())
    if len(v4["scenarios"]) != 384:
        raise ValueError(f"Expected 384 signed V4 scenarios, got {len(v4['scenarios'])}")
    drive = assembly["updated_drive_geometry"]
    if abs(float(drive["screw_root_diameter_assumed_mm"]) - 18.5) > 1e-8:
        raise ValueError("Unexpected screw root diameter assumption; re-audit beam stiffness")
    screw_bounds = [-349.0, 271.0]
    screw_supports = [-326.0, -312.0, 240.0]
    gear_y = float(drive["gear_plane_y_mm"])
    thread_bounds = [float(x) for x in drive["threaded_section_y_mm"]]
    screw_weight = screw_weight_segments(screw_bounds, thread_bounds)
    screw_foot_refs = {
        item["interface_id"]: item for item in joints["bearing_foot_joints"]
        if item["interface_id"].startswith("screw_")
    }
    motor_foot_refs = {
        item["interface_id"]: item for item in joints["bearing_foot_joints"]
        if item["interface_id"].startswith("motor_input_")
    }
    side_pair = {row["pair"]: row for row in assembly["gear_integration"]["lateral_reduction_pairs"]}
    outward = {key: int(value["pinion_outward_sign"]) for key, value in side_pair.items()}
    if outward != {"left": -1, "right": 1}:
        raise ValueError(f"Unexpected V3 side-pinion outward signs: {outward}")
    loadshare_by_id = {
        (float(row["payload_mass_kg"]), row["case_id"]): row
        for row in loadshare["selected_gear_load_split_cases"]
    }
    axial_sweep = {
        (row["case_id"], row["load_share_case_id"], int(row["central_gear_axial_sign_assumption"])): row
        for row in v4["axial_sign_sweep"]
    }
    motor_bounds = [float(x) for x in drive["input_shaft_envelope_y_bounds_mm"]]
    motor_supports = [float(x) for x in drive["input_shaft_bearing_centres_y_mm"]]
    motor_gear_y = gear_y
    motor_d = 20.0  # Ø20 shaft stub recorded by the bearing-detail builder
    motor_q = -RHO_KG_M3 * G_M_S2 * section_area_m2(motor_d)

    cases = []
    for scenario in v4["scenarios"]:
        case_id = scenario["case_id"]
        share_id = scenario["load_share_case_id"]
        payload = float(scenario["payload_reference_kg"])
        split = loadshare_by_id[(payload, share_id)]
        drive_sense = int(scenario["drive_sense"])
        radial_sign = int(scenario["side_radial_force_sign_Y"])
        basis = scenario["force_component_basis"]
        screw_entries = {}
        for side, name in (("left", "screw_1"), ("right", "screw_2")):
            mesh = basis[f"{side}_lateral_mesh"]
            fx_gear = -outward[side] * float(mesh["Fa_on_crossshaft_member_N"])
            fz_gear = -drive_sense * float(mesh["Ft_N"])
            fy_gear = -radial_sign * float(mesh["Fr_pinion_or_gear_N"])
            rx_x = solve_beam(*screw_bounds, screw_supports, {gear_y: fx_gear}, [], 18.5)
            rx_z = solve_beam(*screw_bounds, screw_supports, {gear_y: fz_gear}, screw_weight, 18.5)
            fixed_id = f"{name}_fixed_7204_db_o_pair"
            float_id = f"{name}_floating_nu204"
            fixed = reduce_two_bearing_foot(rx_x, rx_z, [-326.0, -312.0], -319.0)
            floating = single_bearing_foot(rx_x, rx_z, 240.0)
            fixed["foot_reference_module_xyz_mm"] = screw_foot_refs[fixed_id]["foot_centre_module_xyz_mm"]
            floating["foot_reference_module_xyz_mm"] = screw_foot_refs[float_id]["foot_centre_module_xyz_mm"]
            thread_thrust = float(split[f"{side}_vertical_reaction_N"]) * math.tan(math.radians(float(loadshare["mechanism_assumptions"]["wedge_angle_deg"])))
            screw_entries[side] = {
                "fixed_7204_common_foot": {
                    "interface_id": fixed_id,
                    **fixed,
                    "gear_mesh_axial_force_on_screw_axis_Y_N": fy_gear,
                    "static_wedge_thread_axial_thrust_reference_N": thread_thrust,
                    "thread_thrust_status": "STATIC_REDUCED_WEDGE_REFERENCE_NO_DYNAMIC_FACTOR_NO_DIRECTION_ASSIGNMENT",
                    "axial_load_combination": "NOT_COMBINED; gear-mesh axial component and thread thrust remain separate until direction, dynamic factor and service-factor policy are resolved",
                },
                "floating_nu204_foot": {"interface_id": float_id, **floating},
                "gear_load_on_screw_xyz_N": {"Fx": fx_gear, "Fy": fy_gear, "Fz": fz_gear},
                "support_reactions_on_shaft_x_plane_N": rx_x,
                "support_reactions_on_shaft_z_plane_including_self_weight_N": rx_z,
            }

        motor_mesh = basis["central_input_mesh"]
        motor_entries = {}
        for central_axial_sign in (-1, 1):
            sweep = axial_sweep[(case_id, share_id, central_axial_sign)]
            fx_motor = -central_axial_sign * float(motor_mesh["Fa_on_crossshaft_member_N"])
            fz_motor = drive_sense * float(motor_mesh["Ft_N"])
            fy_motor = -int(scenario["central_radial_force_sign_Y"]) * float(motor_mesh["Fr_pinion_or_gear_N"])
            rx_x = solve_beam(*motor_bounds, motor_supports, {motor_gear_y: fx_motor}, [], motor_d)
            rx_z = solve_beam(*motor_bounds, motor_supports, {motor_gear_y: fz_motor}, [(motor_bounds[0], motor_bounds[1], motor_q)], motor_d)
            motor_key = f"{scenario['scenario_id']}|CA{central_axial_sign:+d}"
            motor_entries[str(central_axial_sign)] = {
                "scenario_id": motor_key,
                "central_gear_axial_sign_on_crossshaft": central_axial_sign,
                "motor_pinion_gear_load_xyz_N": {"Fx": fx_motor, "Fy": fy_motor, "Fz": fz_motor},
                "6204_locating_foot": {
                    "interface_id": "motor_input_6204_locating_support",
                    **single_bearing_foot(rx_x, rx_z, motor_supports[0]),
                    "foot_reference_module_xyz_mm": motor_foot_refs["motor_input_6204_locating_support"]["foot_centre_module_xyz_mm"],
                    "conditional_axial_locator_action_Fy_N": fy_motor,
                    "axial_path_status": "CONDITIONAL_ON_6204_LOCATOR_FUNCTION; SHAFT_SHOULDERS_RETAINERS_AND_FIT_NOT_DEFINED",
                },
                "NU204_floating_foot": {
                    "interface_id": "motor_input_nu204_floating_support",
                    **single_bearing_foot(rx_x, rx_z, motor_supports[1]),
                    "foot_reference_module_xyz_mm": motor_foot_refs["motor_input_nu204_floating_support"]["foot_centre_module_xyz_mm"],
                    "axial_path_status": "FLOATING_ROLE_CONCEPT_ONLY; NO_AXIAL_REACTION_ASSIGNED",
                },
                "support_reactions_on_shaft_x_plane_N": rx_x,
                "support_reactions_on_shaft_z_plane_including_self_weight_N": rx_z,
                "axial_sign_source": sweep,
            }

        cases.append({
            "source_scenario_id": scenario["scenario_id"], "case_id": case_id,
            "load_share_case_id": share_id, "payload_reference_kg": payload,
            "classification": "PRELIMINARY_V4_LOAD_SHARE_AND_BEVEL_ORIENTATION_SCENARIO_NOT_DESIGN_RELEASE",
            "drive_sense": drive_sense,
            "side_radial_force_sign_Y": radial_sign,
            "central_radial_force_sign_Y": int(scenario["central_radial_force_sign_Y"]),
            "screws": screw_entries,
            "motor_input": {"central_axial_sign_alternatives": motor_entries},
        })

    return {
        "schema": "tr24x5_v3_screw_motor_foot_equivalent_actions_v1",
        "status": "PARTIAL_RADIAL_FOOT_ACTIONS_FROM_V4_SCENARIOS_AXIAL_PATHS_AND_FORCE_LINE_OFFSETS_INCOMPLETE",
        "sources": {
            "signed_bevel_and_crossshaft_scenarios": str(V4_PATH.relative_to(ROOT)),
            "static_load_share_and_wedge_reference": str(LOADSHARE_PATH.relative_to(ROOT)),
            "integrated_v3_geometry": str(ASSEMBLY_PATH.relative_to(ROOT)),
            "foot_reference_geometry": str(JOINT_PATH.relative_to(ROOT)),
            "motor_input_shaft_diameter_reference": "cad/robot/builders/build_tr24x5_shaft_bearing_detail_v1.py (Ø20 stepped stub)",
        },
        "geometry": {
            "mechanical_frame": "V3 module XYZ; X cross-shaft direction, Y screw/motor shaft direction, Z vertical in the beam model",
            "screw_axes_x_mm": drive["screw_axes_x_mm"],
            "screw_y_bounds_mm": screw_bounds,
            "screw_supports_y_mm": screw_supports,
            "screw_gear_station_y_mm": gear_y,
            "screw_root_stiffness_diameter_mm": 18.5,
            "thread_major_diameter_for_weight_upper_envelope_mm": 24.0,
            "screw_threaded_section_y_mm": thread_bounds,
            "screw_fixed_pair_spacing_mm": 14.0,
            "screw_fixed_pair_foot_reference_y_mm": -319.0,
            "motor_input_shaft_y_bounds_mm": motor_bounds,
            "motor_input_supports_y_mm": motor_supports,
            "motor_input_gear_station_y_mm": motor_gear_y,
            "motor_input_shaft_diameter_mm": motor_d,
        },
        "method": {
            "beam_model": "Euler-Bernoulli multi-support beam in each radial module axis; support translations constrained and rotations free. Generic E=210 GPa, steel density=7850 kg/m3; no material grade selected.",
            "mesh_force_transfer": "Cross-shaft and mating gear forces are equal-and-opposite at each idealized mesh. V4 sign choices are retained. Lateral pinion axial component becomes screw radial X; lateral pinion radial component becomes screw axial Y; Ft is transverse Z.",
            "motor_mesh_force_transfer": "Central cross-shaft gear and motor pinion forces are equal-and-opposite. The central gear axial sign alternatives are expanded explicitly; motor-side radial actions resolve into X/Z and radial gear force becomes motor-shaft axial Y.",
            "shaft_weight": "Screw stiffness uses the 18.5 mm root-core diameter; its weight is a 18.5/24 mm stepped solid upper envelope. Motor shaft weight uses the Ø20 mm envelope. Gear/coupling/housing masses are omitted.",
            "foot_reduction": "Screw locating-pair radial reactions are reduced to the common foot centre with the 14 mm bearing spacing couple. Other feet are reported at their bearing stations. Foot/housing force-line offsets are not included.",
            "thread_thrust": "Static wedge axial thrust is separately estimated as vertical follower reaction × tan(8°), matching the source's reduced model. It is not combined with the gear-mesh axial component; no extra dynamic factor is applied.",
            "reaction_sign": "The beam returns bearing reaction on shaft; reported foot force is equal-and-opposite shaft action on the bearing/foot.",
        },
        "scenario_count": len(cases),
        "motor_input_central_axial_alternative_count": len(cases) * 2,
        "csv_row_count": len(cases) * 8,
        "cases": cases,
        "limitations": [
            "V4 bevel teeth are toothless pitch-cone envelopes; final tooth contact side, tooth hand, backlash and exact force-line position are not validated.",
            "The 12 torque splits per load case come from a reduced static eccentricity/thread-friction model, not measurements.",
            "The four V4 radial/rotation sign families remain alternatives; no unique physical mesh orientation has been selected.",
            "Gear-mesh axial components and thread-generated axial thrust are not combined because direction and dynamic/service-factor policy are unresolved.",
            "Thread-thrust references are static reduced wedge estimates; they are not a rated or approved load case.",
            "The 6204 motor locating-foot axial component is conditional on the locating-bearing load path; shaft shoulders, retainers, fits and axial retention are not defined.",
            "No bearing-row axial split is established for the screw DB/O pair.",
            "Moments from bearing-axis to foot/contact-plane offsets, housing compliance and contact distribution are omitted. Only the screw 14 mm paired-bearing spacing couple is included.",
            "No bolts, welds, preload, friction, material certificates or mounting-plate contact model are included.",
            "These are partial beam support actions, not complete six-component interface wrenches; connection design and plate FEA remain unauthorized.",
        ],
        "authorization": {"populate_complete_joint_wrenches": False, "dimension_connections": False, "run_foundation_plate_fea": False},
    }



if __name__ == "__main__":
    # build() returns CSV rows separately to keep the JSON schema focused.
    # This small wrapper writes both deterministic artefacts.
    data = build()
    data_csv_rows = []
    for c in data["cases"]:
        sid = c["source_scenario_id"]
        for side, s in c["screws"].items():
            for entry in (s["fixed_7204_common_foot"], s["floating_nu204_foot"]):
                f = entry.get("force_on_common_foot_N", entry.get("force_on_foot_N")); m = entry.get("moment_about_common_foot_Nm", entry.get("moment_about_foot_Nm"))
                data_csv_rows.append({"scenario_id": sid, "case_id": c["case_id"], "load_share_case_id": c["load_share_case_id"], "interface_id": entry["interface_id"], "central_gear_axial_sign": "NA", "Fx_on_foot_N": f["Fx"], "Fy_on_foot_N": f["Fy"], "Fz_on_foot_N": f["Fz"], "Mx_Nm": m["Mx"], "My_Nm": m["My"], "Mz_Nm": m["Mz"], "status": "PARTIAL"})
        for axial_sign, motor in c["motor_input"]["central_axial_sign_alternatives"].items():
            for key in ("6204_locating_foot", "NU204_floating_foot"):
                e = motor[key]; f = e["force_on_foot_N"]
                data_csv_rows.append({"scenario_id": motor["scenario_id"], "case_id": c["case_id"], "load_share_case_id": c["load_share_case_id"], "interface_id": e["interface_id"], "central_gear_axial_sign": axial_sign, "Fx_on_foot_N": f["Fx"], "Fy_on_foot_N": e.get("conditional_axial_locator_action_Fy_N"), "Fz_on_foot_N": f["Fz"], "Mx_Nm": None, "My_Nm": None, "Mz_Nm": None, "status": "PARTIAL"})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_v3_screw_motor_foot_equivalent_actions_v1.json").write_text(json.dumps(data, indent=2) + "\n")
    with (OUT / "tr24x5_v3_screw_motor_foot_equivalent_actions_v1.csv").open("w", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(data_csv_rows[0])); w.writeheader(); w.writerows(data_csv_rows)
    print(f"status={data['status']} scenarios={data['scenario_count']} motor_axial_alternatives={data['motor_input_central_axial_alternative_count']} csv_rows={len(data_csv_rows)}")
