#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reproducible preliminary multi-support shaft and SKF bearing load screen."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "simulation/results/tr24x5_bearing_load_screen_v2"
OUT.mkdir(parents=True, exist_ok=True)

SIZING = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
GEOMETRY = ROOT / "cad/reports/robot/wheel_lift_drive_train_geometry_audit_v1.json"
BEVEL = ROOT / "simulation/results/tr24x5_bevel_gear_stage_v1/tr24x5_bevel_gear_stage_v1.json"

E_STEEL_PA = 210e9
RHO_STEEL = 7850.0
G = 9.81

SKF = {
    "7204 BEGAP": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 14300.0, "C0_N": 8150.0, "Pu_N": 345.0,
        "e_pair": 1.1, "X_pair": 0.57, "Y1_pair": 0.55,
        "Y2_pair": 0.93, "Y0_pair": 0.52,
        "X_single": 0.35, "Y2_single": 0.57, "Y0_single": 0.26,
        "C_pair_factor": 1.62, "C0_pair_factor": 2.0,
    },
    "NU 204 ECP": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 28500.0, "C0_N": 22000.0, "Pu_N": 2750.0,
        "kr": 0.15, "reference_speed_rpm": 17000.0, "axial_travel_mm": 1.0,
    },
    "6204": {
        "d_mm": 20.0, "D_mm": 47.0, "B_mm": 14.0,
        "C_N": 13500.0, "C0_N": 6550.0, "Pu_N": 280.0,
        "kr": 0.025, "f0": 13.0, "e": 0.19, "X": 0.56, "Y": 2.30, "Y0": 0.5,
        "first_table_f0Fa_over_C0": 0.172,
    },
}


def circular_I(diameter_mm: float) -> float:
    d = diameter_mm / 1000.0
    return math.pi * d**4 / 64.0


def beam_reactions(
    x_start_mm: float,
    x_end_mm: float,
    support_positions_mm: list[float],
    point_loads_N: dict[float, float],
    distributed_loads_N_per_m: list[tuple[float, float, float]],
    diameter_mm: float,
    E_pa: float = E_STEEL_PA,
) -> dict[float, float]:
    """Euler-Bernoulli 1D beam FEM. Positive point/distributed loads act downward.

    Each support constrains vertical displacement only; beam rotation is free.
    Distributed loads are tuples (start_mm, end_mm, downward_N_per_m).
    """
    points = {x_start_mm, x_end_mm, *support_positions_mm, *point_loads_N.keys()}
    for a, b, _ in distributed_loads_N_per_m:
        points.add(a)
        points.add(b)
    xs = sorted(points)
    if any(x < x_start_mm or x > x_end_mm for x in xs):
        raise ValueError("beam load or support lies outside the beam span")
    n = len(xs)
    dofs = 2 * n
    K = np.zeros((dofs, dofs), dtype=float)
    F = np.zeros(dofs, dtype=float)
    EI = E_pa * circular_I(diameter_mm)

    for i in range(n - 1):
        xa, xb = xs[i], xs[i + 1]
        L = (xb - xa) / 1000.0
        k = (EI / L**3) * np.array([
            [12, 6*L, -12, 6*L],
            [6*L, 4*L**2, -6*L, 2*L**2],
            [-12, -6*L, 12, -6*L],
            [6*L, 2*L**2, -6*L, 4*L**2],
        ])
        idx = [2*i, 2*i+1, 2*i+2, 2*i+3]
        for a in range(4):
            for b in range(4):
                K[idx[a], idx[b]] += k[a, b]
        q = sum(w for a, b, w in distributed_loads_N_per_m
                if xa >= a - 1e-9 and xb <= b + 1e-9)
        if q:
            # Consistent nodal loads for uniformly distributed transverse load.
            fe = np.array([q*L/2, q*L**2/12, q*L/2, -q*L**2/12])
            F[idx] += fe

    x_to_i = {x: i for i, x in enumerate(xs)}
    for x, load in point_loads_N.items():
        F[2*x_to_i[x]] += load

    fixed = [2*x_to_i[x] for x in support_positions_mm]
    free = [i for i in range(dofs) if i not in fixed]
    displacement = np.zeros(dofs)
    displacement[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    residual = K @ displacement - F
    return {x: float(residual[2*x_to_i[x]]) for x in support_positions_mm}


def solid_cyl_mass_kg(diameter_mm: float, length_mm: float) -> float:
    d = diameter_mm / 1000.0
    length = length_mm / 1000.0
    return RHO_STEEL * math.pi * d*d/4.0 * length


def screw_mass_upper_envelope_kg(total_length_mm: float, threaded_length_mm: float,
                                 core_diameter_mm: float, major_diameter_mm: float) -> float:
    plain_length = total_length_mm - threaded_length_mm
    return (
        solid_cyl_mass_kg(core_diameter_mm, plain_length)
        + solid_cyl_mass_kg(major_diameter_mm, threaded_length_mm)
    )


def reaction_norm(gear_reaction: float, weight_reaction: float) -> float:
    return math.hypot(gear_reaction, weight_reaction)


def angular_pair_load(Fr_N: float, Fa_N: float, multiplier: float = 1.0) -> dict:
    b = SKF["7204 BEGAP"]
    fr, fa = Fr_N * multiplier, Fa_N * multiplier
    ratio = fa / fr if fr else math.inf
    if ratio <= b["e_pair"]:
        P = fr + b["Y1_pair"] * fa
    else:
        P = b["X_pair"] * fr + b["Y2_pair"] * fa
    P0 = max(fr, fr + b["Y0_pair"] * fa)
    Cpair = b["C_N"] * b["C_pair_factor"]
    C0pair = b["C0_N"] * b["C0_pair_factor"]
    return {
        "Fr_N": fr, "Fa_N": fa, "Fa_over_Fr": ratio,
        "P_dynamic_N": P, "P0_static_N": P0,
        "C_pair_N": Cpair, "C0_pair_N": C0pair,
        "s0_pair": C0pair / P0 if P0 else math.inf,
        "L10_basic_million_rev": (Cpair / P)**3 if P else math.inf,
    }


def single_angular_bearing_bound(Fr_N: float, Fa_N: float, multiplier: float = 1.0) -> dict:
    b = SKF["7204 BEGAP"]
    fr, fa = Fr_N * multiplier, Fa_N * multiplier
    ratio = fa / fr if fr else math.inf
    P = fr if ratio <= b["e_pair"] else b["X_single"]*fr + b["Y2_single"]*fa
    P0 = max(fr, 0.5*fr + b["Y0_single"]*fa)
    return {
        "Fr_N": fr, "Fa_N": fa, "P_dynamic_N": P, "P0_static_N": P0,
        "s0_single": b["C0_N"]/P0 if P0 else math.inf,
        "L10_basic_million_rev": (b["C_N"]/P)**3 if P else math.inf,
    }


def deep_groove_6204(Fr_N: float, Fa_N: float) -> dict:
    b = SKF["6204"]
    ratio = Fa_N / Fr_N if Fr_N else math.inf
    P = Fr_N if ratio <= b["e"] else b["X"]*Fr_N + b["Y"]*Fa_N
    P0 = max(Fr_N, 0.6*Fr_N + b["Y0"]*Fa_N)
    return {
        "Fr_N": Fr_N, "Fa_N": Fa_N, "Fa_over_Fr": ratio,
        "Fa_over_C0": Fa_N/b["C0_N"],
        "f0_Fa_over_C0": b["f0"]*Fa_N/b["C0_N"],
        "P_dynamic_N": P, "P0_static_N": P0,
        "s0": b["C0_N"]/P0 if P0 else math.inf,
        "L10_basic_million_rev": (b["C_N"]/P)**3 if P else math.inf,
        "factor_note": "first published SKF normal-clearance factor row f0*Fa/C0=0.172 used as screen; actual ratio is slightly below that row",
    }


def nu204_minimum_load(speed_rpm: float) -> float:
    """SKF cylindrical roller bearing estimate; output in N.

    Frm = kr * (6 + 4 n/nr) * (dm/100)^2 [kN].
    """
    b = SKF["NU 204 ECP"]
    dm = (b["d_mm"] + b["D_mm"]) / 2.0
    frm_kn = b["kr"] * (6.0 + 4.0*speed_rpm/b["reference_speed_rpm"]) * (dm/100.0)**2
    return frm_kn * 1000.0


def build() -> dict:
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))
    bevel = json.loads(BEVEL.read_text(encoding="utf-8"))
    geometry = json.loads(GEOMETRY.read_text(encoding="utf-8"))
    screw_thrust = float(sizing["wedge_actuator"]["horizontal_force_per_wedge_N"])
    screw_torque = float(sizing["wedge_actuator"]["two_wedge_screw_torque_Nm"]) / 2.0
    gear = bevel["illustrative_candidate_2p5mm_20teeth"]
    Ft_out = float(gear["tangential_tooth_force_N"])
    Fr_out = float(gear["radial_force_N"])
    Fa_out = float(gear["axial_force_N"])
    Fout = math.hypot(Ft_out, Fr_out)
    Ft_center, Fr_center, Fa_center = 2*Ft_out, 2*Fr_out, 2*Fa_out
    Fcenter = math.hypot(Ft_center, Fr_center)

    # Screw: upper mass envelope, core section controls bending stiffness.
    screw_total = 620.0
    screw_threaded = 460.0
    screw_mass = screw_mass_upper_envelope_kg(
        screw_total, screw_threaded, 18.5, 24.0
    )
    screw_weight = screw_mass * G
    y0, y1 = -340.0, 280.0
    supports_screw = [-326.0, -312.0, 240.0]
    gear_station_screw = -290.0
    q_plain = RHO_STEEL * math.pi*(0.0185**2)/4 * G
    q_thread = RHO_STEEL * math.pi*(0.024**2)/4 * G
    screw_gear_rx = beam_reactions(
        y0, y1, supports_screw, {gear_station_screw: Fout},
        [], 18.5
    )
    screw_weight_rx = beam_reactions(
        y0, y1, supports_screw, {},
        [(y0, -235.0, q_plain), (-235.0, 225.0, q_thread), (225.0, y1, q_plain)],
        18.5
    )
    screw_individual = {
        str(x): reaction_norm(screw_gear_rx[x], screw_weight_rx[x]) for x in supports_screw
    }
    screw_pair_Fr = math.hypot(
        screw_gear_rx[-326.0] + screw_gear_rx[-312.0],
        screw_weight_rx[-326.0] + screw_weight_rx[-312.0],
    )
    screw_pair_Fa = screw_thrust + Fa_out
    screw_max_7204_Fr = max(screw_individual[str(x)] for x in (-326.0, -312.0))

    # Cross shaft: audited physical length 496 mm, gear torque path 2 x 220 mm.
    x_start = float(geometry["cross_shaft"]["x_limits_mm_relative_to_axle"][0]) - 220.0
    # Use the CAD's relative endpoints shifted to match the scene's support/gear stations.
    x_start, x_end = -468.0, 28.0
    supports_cross = [-420.0, -250.0, -236.0, -20.0]
    point_cross = {-440.0: Fout, -220.0: Fcenter, 0.0: Fout}
    cross_mass = solid_cyl_mass_kg(18.0, 496.0)
    cross_weight = cross_mass * G
    q_cross = cross_weight / ((x_end-x_start)/1000.0)
    cross_gear_rx = beam_reactions(
        x_start, x_end, supports_cross, point_cross, [], 18.0
    )
    cross_weight_rx = beam_reactions(
        x_start, x_end, supports_cross, {},
        [(x_start, x_end, q_cross)], 18.0
    )
    cross_individual = {
        str(x): reaction_norm(cross_gear_rx[x], cross_weight_rx[x]) for x in supports_cross
    }
    cross_pair_Fr = math.hypot(
        cross_gear_rx[-250.0] + cross_gear_rx[-236.0],
        cross_weight_rx[-250.0] + cross_weight_rx[-236.0],
    )
    cross_pair_Fa = 2*Fa_out + Fa_center
    cross_max_7204_Fr = max(cross_individual[str(x)] for x in (-250.0, -236.0))

    # Motor input beam: short shaft and outboard central gear mesh.
    motor_start, motor_end = -410.0, -270.0
    supports_motor = [-366.0, -312.0]
    gear_station_motor = -290.0
    motor_mass = solid_cyl_mass_kg(20.0, 140.0)
    motor_weight = motor_mass * G
    q_motor = motor_weight / ((motor_end-motor_start)/1000.0)
    motor_gear_rx = beam_reactions(
        motor_start, motor_end, supports_motor, {gear_station_motor:Fcenter}, [], 20.0
    )
    motor_weight_rx = beam_reactions(
        motor_start, motor_end, supports_motor, {},
        [(motor_start, motor_end, q_motor)], 20.0
    )
    motor_individual = {
        str(x): reaction_norm(motor_gear_rx[x], motor_weight_rx[x]) for x in supports_motor
    }
    motor_6204_Fr = motor_individual[str(-366.0)]
    motor_6204_Fa = Fa_center

    screw_pair = angular_pair_load(screw_pair_Fr, screw_pair_Fa)
    cross_pair = angular_pair_load(cross_pair_Fr, cross_pair_Fa)
    screw_local = [single_angular_bearing_bound(screw_max_7204_Fr, screw_pair_Fa, m)
                   for m in (1.0, 1.5, 2.0)]
    cross_local = [single_angular_bearing_bound(cross_max_7204_Fr, cross_pair_Fa, m)
                   for m in (1.0, 1.5, 2.0)]
    motor_6204 = deep_groove_6204(motor_6204_Fr, motor_6204_Fa)

    nu_loads = {
        "screw_far_end": screw_individual[str(240.0)],
        "cross_left": cross_individual[str(-420.0)],
        "cross_right": cross_individual[str(-20.0)],
        "motor_input": motor_individual[str(-312.0)],
    }
    nu_minimum_loads = {str(n): nu204_minimum_load(float(n)) for n in (0, 50, 100, 300, 600, 1000)}

    data = {
        "study": "tr24x5_bearing_load_screen_v2",
        "status": "REPRODUCIBLE_PRELIMINARY_BEAM_AND_SKF_LOAD_SCREEN_NOT_ISO281_APPROVAL",
        "method": {
            "shaft_model": "Euler-Bernoulli beam FEM with multiple radial supports; vertical translation constrained at bearing stations; rotations free.",
            "self_weight": "separate orthogonal load plane; distributed loads over screw core/thread envelope and cylindrical shaft lengths.",
            "pair_radial_load": "algebraic resultant of the two reactions in the bearing-pair support set, vector-combined across orthogonal gear/self-weight planes; maximum individual bearing reaction is reported separately.",
            "SKF_7204_DB_O_dynamic": "Fa/Fr <= e: P=Fr+Y1*Fa; Fa/Fr > e: P=X*Fr+Y2*Fa.",
            "SKF_7204_DB_O_static": "P0=max(Fr,Fr+Y0*Fa).",
            "SKF_6204": "deep-groove table factors; first published Fa/C0 row used because actual ratio is below 0.025.",
            "L10": "basic theoretical million revolutions only; no L10h or modified SKF life without speed, duty, lubrication and contamination.",
        },
        "inputs": {
            "screw_thrust_each_N": screw_thrust,
            "screw_torque_each_Nm": screw_torque,
            "screw_axial_worst_case_N": screw_pair_Fa,
            "screw_bevel_mesh": {"Ft_N":Ft_out,"Fr_N":Fr_out,"Fa_N":Fa_out,"transverse_resultant_N":Fout},
            "cross_shaft_gear_meshes": {
                "two_output_meshes_Ft_total_N":2*Ft_out,
                "central_input_mesh_Ft_N":Ft_center,
                "transverse_resultant_assumed_aligned_N":2*Fout+Fcenter,
                "axial_worst_aligned_N":cross_pair_Fa,
            },
            "geometry": {
                "screw_total_length_mm":screw_total,
                "screw_threaded_length_mm":screw_threaded,
                "screw_supports_y_mm":supports_screw,
                "screw_gear_station_y_mm":gear_station_screw,
                "cross_shaft_physical_length_mm":496.0,
                "cross_shaft_torque_branches_mm":[220.0,220.0],
                "cross_shaft_supports_x_mm":supports_cross,
                "cross_shaft_gear_stations_x_mm":[-440.0,-220.0,0.0],
                "motor_input_span_mm":motor_end-motor_start,
                "motor_input_supports_y_mm":supports_motor,
                "motor_input_gear_station_y_mm":gear_station_motor,
            },
        },
        "shaft_self_weight": {
            "screw_upper_envelope_mass_kg":screw_mass,
            "screw_weight_N":screw_weight,
            "cross_shaft_mass_kg":cross_mass,
            "cross_shaft_weight_N":cross_weight,
            "motor_input_mass_kg":motor_mass,
            "motor_input_weight_N":motor_weight,
        },
        "reactions": {
            "screw": {
                "gear_plane_N":{str(k):v for k,v in screw_gear_rx.items()},
                "weight_plane_N":{str(k):v for k,v in screw_weight_rx.items()},
                "combined_radial_N":screw_individual,
                "7204_pair_external_Fr_N":screw_pair_Fr,
                "7204_pair_axial_Fa_N":screw_pair_Fa,
                "max_individual_7204_Fr_N":screw_max_7204_Fr,
            },
            "cross_shaft": {
                "gear_plane_N":{str(k):v for k,v in cross_gear_rx.items()},
                "weight_plane_N":{str(k):v for k,v in cross_weight_rx.items()},
                "combined_radial_N":cross_individual,
                "7204_pair_external_Fr_N":cross_pair_Fr,
                "7204_pair_axial_Fa_N":cross_pair_Fa,
                "max_individual_7204_Fr_N":cross_max_7204_Fr,
            },
            "motor_input": {
                "gear_plane_N":{str(k):v for k,v in motor_gear_rx.items()},
                "weight_plane_N":{str(k):v for k,v in motor_weight_rx.items()},
                "combined_radial_N":motor_individual,
            },
        },
        "bearing_checks": {
            "7204_BEGA_DB_O": {
                "catalogue":SKF["7204 BEGAP"],
                "screw_pair":screw_pair,
                "cross_pair":cross_pair,
                "individual_bearing_conservative_sensitivity_screw":screw_local,
                "individual_bearing_conservative_sensitivity_cross":cross_local,
                "note":"The local upper-bound applies all external axial load to the bearing carrying the largest beam radial reaction. Actual sharing depends on DB/O orientation, mounted preload, internal geometry and housing stiffness.",
            },
            "6204_motor_input": {
                "catalogue":SKF["6204"],
                "load_case":motor_6204,
            },
            "NU204_ECP": {
                "catalogue":SKF["NU 204 ECP"],
                "radial_loads_N":nu_loads,
                "minimum_load_sensitivity_N_by_speed":nu_minimum_loads,
            },
        },
        "limitations": [
            "The beam model is prismatic and linear-elastic. Thread runout, stepped journals, keyways, shoulders, gear-hub flexibility and local stress concentrations are not included.",
            "Support stiffness, bearing internal clearance, 7204 mounted preload, pressure-centre geometry and housing flexibility are not included.",
            "The screw mass uses a solid Ø24 mm major-diameter envelope on the thread length and is an upper-envelope estimate, not manufacturer mass.",
            "Gear force directions are aligned in the assumed worst direction on the cross shaft; the real vector directions must be taken from the completed gear geometry.",
            "The NU204 minimum-load estimates use the SKF formula and depend on actual rpm; no operating speed has been confirmed.",
            "The input-shaft support arrangement must be reconciled with the motor-reducer's own internal bearings before retaining the extra 6204/NU204 pair.",
            "No ISO 281 modified life, L10h, lubrication-life, contamination, temperature, fatigue, shock or manufacturer SimPro calculation is completed.",
            "No bearing approval, procurement release, manufacturing release or permission to lift a real vehicle.",
        ],
    }
    return data


def write_outputs(data: dict) -> None:
    (OUT/"tr24x5_bearing_load_screen_v2_results.json").write_text(
        json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    rows = []
    for shaft in ("screw","cross_shaft","motor_input"):
        for pos, fr in data["reactions"][shaft]["combined_radial_N"].items():
            rows.append({"shaft":shaft,"bearing_station":pos,"combined_radial_reaction_N":fr})
    with (OUT/"bearing_reactions.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary = []
    for shaft, pair in (("screw",data["bearing_checks"]["7204_BEGA_DB_O"]["screw_pair"]),
                        ("cross_shaft",data["bearing_checks"]["7204_BEGA_DB_O"]["cross_pair"])):
        summary.append({"location":shaft+" 7204 DB/O","Fr_pair_N":pair["Fr_N"],"Fa_pair_N":pair["Fa_N"],
                        "P_N":pair["P_dynamic_N"],"P0_N":pair["P0_static_N"],"s0_pair":pair["s0_pair"],
                        "L10_basic_million_rev":pair["L10_basic_million_rev"]})
    with (OUT/"bearing_pair_checks.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)


def main() -> None:
    data=build();write_outputs(data)
    s=data["reactions"]["screw"];x=data["reactions"]["cross_shaft"]
    sp=data["bearing_checks"]["7204_BEGA_DB_O"]["screw_pair"]
    xp=data["bearing_checks"]["7204_BEGA_DB_O"]["cross_pair"]
    print(json.dumps({
        "screw_reactions_N":s["combined_radial_N"],
        "screw_pair":{"Fr_N":sp["Fr_N"],"Fa_N":sp["Fa_N"],"P_N":sp["P_dynamic_N"],"P0_N":sp["P0_static_N"],"s0":sp["s0_pair"]},
        "cross_reactions_N":x["combined_radial_N"],
        "cross_pair":{"Fr_N":xp["Fr_N"],"Fa_N":xp["Fa_N"],"P_N":xp["P_dynamic_N"],"P0_N":xp["P0_static_N"],"s0":xp["s0_pair"]},
        "NU204_min_load_N_300rpm":data["bearing_checks"]["NU204_ECP"]["minimum_load_sensitivity_N_by_speed"]["300"],
        "result":"reproducible screen generated"
    },indent=2))


if __name__=="__main__":
    main()
