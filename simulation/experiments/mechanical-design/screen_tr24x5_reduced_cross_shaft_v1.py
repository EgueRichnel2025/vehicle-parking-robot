#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Re-screen the extended TR24x5 cross-shaft for two 20/47 lateral reductions.

Reuses the Euler-Bernoulli beam and SKF screening functions from bearing screen
V2. Adds a pure torsion and beam-deflection sensitivity for the V3 516.5 mm
cross shaft. Axial thrust directions at mirrored bevel meshes remain bracketed
between a symmetric cancellation case and a worst-aligned sum.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V2_BEAM = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v2.py"
GEAR_SCREEN = ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v1/tr24x5_bevel_ratio_architectures_v1.json"
V3_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
SIZING = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
OUT = ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("bearing_screen_v2_shared", V2_BEAM)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Cannot load shared beam/SKF functions from {V2_BEAM}")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

G_STEEL_PA = 79.0e9
E_STEEL_PA = 210.0e9
SHAFT_DIAMETER_MM = 18.0
BRANCH_LENGTH_MM = 220.0
TORQUE_SCREEN_FACTOR = 1.5
GEAR_MESH_EFFICIENCY = math.sqrt(0.85)


def solid_round_shaft_torsion(diameter_mm: float, torque_nm: float, length_mm: float, shear_modulus_pa: float) -> dict:
    if diameter_mm <= 0 or torque_nm < 0 or length_mm < 0 or shear_modulus_pa <= 0:
        raise ValueError("diameter and shear modulus must be positive; torque and length non-negative")
    d = diameter_mm / 1000.0
    length = length_mm / 1000.0
    polar_moment = math.pi * d**4 / 32.0
    shear_stress_pa = 16.0 * torque_nm / (math.pi * d**3)
    twist_rad = torque_nm * length / (shear_modulus_pa * polar_moment)
    return {
        "diameter_mm": diameter_mm,
        "torque_Nm": torque_nm,
        "length_mm": length_mm,
        "shear_modulus_GPa": shear_modulus_pa / 1e9,
        "polar_second_moment_m4": polar_moment,
        "nominal_max_shear_MPa": shear_stress_pa / 1e6,
        "twist_rad": twist_rad,
        "twist_deg": math.degrees(twist_rad),
        "screw_linear_phase_lag_mm_at_5mm_lead": 5.0 * twist_rad / (2.0 * math.pi),
    }


def beam_response(
    x_start_mm: float,
    x_end_mm: float,
    support_positions_mm: list[float],
    point_loads_N: dict[float, float],
    distributed_loads_N_per_m: list[tuple[float, float, float]],
    diameter_mm: float,
    E_pa: float = E_STEEL_PA,
) -> dict:
    """Euler-Bernoulli beam FEM response with translation-only radial supports."""
    points = {x_start_mm, x_end_mm, *support_positions_mm, *point_loads_N.keys()}
    for a, b, _ in distributed_loads_N_per_m:
        points.update((a, b))
    xs = sorted(points)
    if any(x < x_start_mm or x > x_end_mm for x in xs):
        raise ValueError("beam load or support lies outside the beam span")
    n = len(xs)
    dofs = 2 * n
    K = base.np.zeros((dofs, dofs), dtype=float)
    F = base.np.zeros(dofs, dtype=float)
    EI = E_pa * base.circular_I(diameter_mm)

    for i in range(n - 1):
        xa, xb = xs[i], xs[i + 1]
        length = (xb - xa) / 1000.0
        k = (EI / length**3) * base.np.array([
            [12, 6*length, -12, 6*length],
            [6*length, 4*length**2, -6*length, 2*length**2],
            [-12, -6*length, 12, -6*length],
            [6*length, 2*length**2, -6*length, 4*length**2],
        ])
        indices = [2*i, 2*i+1, 2*i+2, 2*i+3]
        for a in range(4):
            for b in range(4):
                K[indices[a], indices[b]] += k[a, b]
        q = sum(w for a, b, w in distributed_loads_N_per_m if xa >= a - 1e-9 and xb <= b + 1e-9)
        if q:
            F[indices] += base.np.array([q*length/2, q*length**2/12, q*length/2, -q*length**2/12])

    index_by_x = {x: i for i, x in enumerate(xs)}
    for x, load in point_loads_N.items():
        F[2*index_by_x[x]] += load
    fixed = [2*index_by_x[x] for x in support_positions_mm]
    free = [i for i in range(dofs) if i not in fixed]
    displacement = base.np.zeros(dofs)
    displacement[free] = base.np.linalg.solve(K[base.np.ix_(free, free)], F[free])
    residual = K @ displacement - F
    reactions = {x: float(residual[2*index_by_x[x]]) for x in support_positions_mm}

    sample_x = []
    sample_w = []
    for i in range(n - 1):
        xa, xb = xs[i], xs[i + 1]
        length = (xb - xa) / 1000.0
        v1, theta1, v2, theta2 = displacement[2*i:2*i+4]
        for fraction in (0.0, 0.25, 0.5, 0.75, 1.0):
            r = fraction
            h1 = 1 - 3*r*r + 2*r*r*r
            h2 = length * (r - 2*r*r + r*r*r)
            h3 = 3*r*r - 2*r*r*r
            h4 = length * (-r*r + r*r*r)
            sample_x.append(xa + fraction * (xb - xa))
            sample_w.append(h1*v1 + h2*theta1 + h3*v2 + h4*theta2)
    max_index = max(range(len(sample_w)), key=lambda i: abs(sample_w[i]))
    return {
        "support_reactions_N": reactions,
        "max_absolute_deflection_mm": abs(sample_w[max_index]) * 1000.0,
        "max_deflection_x_mm": sample_x[max_index],
        "sampled_deflection_mm": [value * 1000.0 for value in sample_w],
        "sampled_x_mm": sample_x,
    }


def build() -> dict:
    screen = json.loads(GEAR_SCREEN.read_text(encoding="utf-8"))
    v3 = json.loads(V3_META.read_text(encoding="utf-8"))
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))
    selected = next(
        row for row in screen["architectures"]
        if row["architecture_id"] == "reduction_at_two_lateral_outputs" and row["module_mm"] == 1.5
    )
    load_cases = selected["load_cases"]
    source_case_names = {row["case_id"]: row["name"] for row in screen["load_cases"]}

    shaft = v3["geometry_audit_v3"]
    x_bounds = shaft["cross_shaft_world_bounds_mm"]["x"]
    x_start, x_end = [float(v) for v in x_bounds]
    support_x = [float(v) for v in shaft["cross_shaft_support_stations_x_mm"]]
    gear_x = [-440.0, -220.0, 0.0]
    shaft_span = x_end - x_start
    shaft_mass = base.solid_cyl_mass_kg(SHAFT_DIAMETER_MM, shaft_span)
    weight_per_m = shaft_mass * base.G / (shaft_span / 1000.0)
    distributed_weight = [(x_start, x_end, weight_per_m)]

    records = []
    for case in load_cases:
        case_id = case["case_id"]
        per_screw_torque = float(case["per_screw_output_torque_Nm"])
        lateral = case["reduction_mesh"]
        central = case["central_1to1_mesh"]
        ratio = float(lateral["ratio"])
        branch_torque = per_screw_torque / (ratio * GEAR_MESH_EFFICIENCY)
        pair_crossshaft_torque = 2.0 * branch_torque

        # Small lateral pinions act on cross-shaft at X=-440 and X=0.
        lateral_transverse = math.hypot(
            float(lateral["tangential_tooth_force_N"]),
            float(lateral["pinion_radial_force_N"]),
        )
        # The 1:1 central mesh's large gear is mounted on cross-shaft at X=-220.
        central_transverse = math.hypot(
            float(central["tangential_tooth_force_N"]),
            float(central["gear_radial_force_N"]),
        )
        point_gear = {
            -440.0: lateral_transverse,
            -220.0: central_transverse,
            0.0: lateral_transverse,
        }

        gear_response = beam_response(
            x_start, x_end, support_x, point_gear, [], SHAFT_DIAMETER_MM,
        )
        weight_response = beam_response(
            x_start, x_end, support_x, {-440.0: 0.0, -220.0: 0.0, 0.0: 0.0}, distributed_weight, SHAFT_DIAMETER_MM,
        )
        gear_rx = gear_response["support_reactions_N"]
        weight_rx = weight_response["support_reactions_N"]
        combined_reactions = {
            str(x): base.reaction_norm(gear_rx[x], weight_rx[x]) for x in support_x
        }
        pair_supports = [-250.0, -236.0]
        pair_Fr = math.hypot(
            sum(gear_rx[x] for x in pair_supports),
            sum(weight_rx[x] for x in pair_supports),
        )
        max_local_Fr = max(combined_reactions[str(x)] for x in pair_supports)

        side_axial = abs(float(lateral["pinion_axial_force_N"]))
        central_axial = abs(float(central["gear_axial_force_N"]))
        # Unknown bevel hand/rotation signs: bracket the central bearing pair
        # between mirror-side cancellation and worst-aligned axial thrust.
        axial_cases = {
            "mirrored_side_axial_cancel_central_remains": central_axial,
            "all_mesh_axial_thrusts_worst_aligned": central_axial + 2.0 * side_axial,
        }
        bearing_results = {}
        for axial_name, axial_load in axial_cases.items():
            pair = base.angular_pair_load(pair_Fr, axial_load)
            single = base.single_angular_bearing_bound(max_local_Fr, axial_load, 1.0)
            bearing_results[axial_name] = {
                "7204_pair_external_Fr_N": pair_Fr,
                "7204_pair_external_Fa_N": axial_load,
                "7204_pair_dynamic_equivalent_P_N": pair["P_dynamic_N"],
                "7204_pair_static_equivalent_P0_N": pair["P0_static_N"],
                "7204_pair_s0_screen": pair["s0_pair"],
                "max_local_beam_reaction_on_one_7204_N": max_local_Fr,
                "one_7204_upper_bound_P_N_if_full_Fa_applied_to_local_maximum": single["P_dynamic_N"],
                "one_7204_upper_bound_P0_N": single["P0_static_N"],
                "one_7204_upper_bound_s0_screen": single["s0_single"],
            }

        speed = float(screen["assumptions"]["motor_peak_speed_rpm_at_47_20"])
        minimum_nu_load = base.nu204_minimum_load(speed)
        nu_reactions = {
            "left_NU204_x_minus420_N": combined_reactions["-420.0"],
            "right_NU204_x_minus20_N": combined_reactions["-20.0"],
        }
        torsion_cases = {}
        for G_gpa in (70.0, 79.0, 82.0):
            branch_nominal = solid_round_shaft_torsion(SHAFT_DIAMETER_MM, branch_torque, BRANCH_LENGTH_MM, G_gpa * 1e9)
            branch_screen = solid_round_shaft_torsion(SHAFT_DIAMETER_MM, branch_torque * TORQUE_SCREEN_FACTOR, BRANCH_LENGTH_MM, G_gpa * 1e9)
            central_overhang = solid_round_shaft_torsion(SHAFT_DIAMETER_MM, branch_torque, 16.0, G_gpa * 1e9)
            # The centre input mesh applies pair_crossshaft_torque to the shaft,
            # but the shaft's left and right spans each carry only one branch
            # torque. The 16 mm overhang immediately beside the central gear
            # is part of one branch, not a segment carrying the pair sum.
            relative_cross_twist_deg = 2.0 * branch_nominal["twist_deg"]
            relative_screw_twist_deg = relative_cross_twist_deg / ratio
            torsion_cases[str(int(G_gpa))] = {
                "branch_torsion_nominal": branch_nominal,
                "branch_torsion_1p5x": branch_screen,
                "central_16mm_branch_torque_overhang": central_overhang,
                "left_right_relative_crossshaft_twist_deg": relative_cross_twist_deg,
                "left_right_relative_screw_twist_deg": relative_screw_twist_deg,
                "left_right_relative_screw_linear_phase_error_mm": 5.0 * math.radians(relative_screw_twist_deg) / (2.0 * math.pi),
            }

        records.append({
            "case_id": case_id,
            "case_name": source_case_names[case_id],
            "per_screw_output_torque_Nm": per_screw_torque,
            "crossshaft_branch_torque_Nm": branch_torque,
            "crossshaft_total_at_central_input_Nm": pair_crossshaft_torque,
            "motor_input_torque_Nm": float(case["motor_input_torque_Nm_at_peak"]),
            "motor_peak_speed_rpm": float(case["motor_peak_speed_rpm_for_8s_trajectory"]),
            "motor_peak_power_W": float(case["motor_peak_power_W"]),
            "gear_loads": {
                "left_lateral_pinion_station_x_minus440": lateral,
                "central_input_large_gear_station_x_minus220": central,
                "right_lateral_pinion_station_x0": lateral,
                "left_right_lateral_transverse_resultant_N": lateral_transverse,
                "central_input_transverse_resultant_N": central_transverse,
            },
            "geometry": {
                "crossshaft_span_mm": shaft_span,
                "crossshaft_x_bounds_mm": [x_start, x_end],
                "crossshaft_supports_x_mm": support_x,
                "crossshaft_gear_stations_x_mm": gear_x,
                "crossshaft_branch_length_mm": BRANCH_LENGTH_MM,
                "crossshaft_diameter_mm": SHAFT_DIAMETER_MM,
                "lateral_pair_ratio": ratio,
                "central_pair_ratio": 1.0,
            },
            "shaft_self_weight": {
                "uniform_18mm_bar_mass_kg": shaft_mass,
                "uniform_weight_per_m_N_per_m": weight_per_m,
            },
            "reactions": {
                "gear_plane_N": {str(k): v for k, v in gear_rx.items()},
                "weight_plane_N": {str(k): v for k, v in weight_rx.items()},
                "combined_radial_N": combined_reactions,
                "central_7204_pair_external_Fr_N": pair_Fr,
                "max_local_7204_radial_reaction_N": max_local_Fr,
                "NU204_distal_radial_N": nu_reactions,
            },
            "deflection": {
                "gear_plane_max_abs_mm": gear_response["max_absolute_deflection_mm"],
                "gear_plane_at_x_mm": gear_response["max_deflection_x_mm"],
                "weight_plane_max_abs_mm": weight_response["max_absolute_deflection_mm"],
                "weight_plane_at_x_mm": weight_response["max_deflection_x_mm"],
                "vector_resultant_max_at_sampled_nodes_mm": max(
                    math.hypot(g, w) for g, w in zip(gear_response["sampled_deflection_mm"], weight_response["sampled_deflection_mm"])
                ),
                "vector_resultant_max_sampling_x_mm": gear_response["sampled_x_mm"][
                    max(range(len(gear_response["sampled_x_mm"])), key=lambda i: math.hypot(gear_response["sampled_deflection_mm"][i], weight_response["sampled_deflection_mm"][i]))
                ],
            },
            "axial_thrust_cases_for_central_7204_pair": axial_cases,
            "bearing_checks": {
                "SKF_7204_BEGA_DB_O_by_axial_case": bearing_results,
                "SKF_NU204_ECP_minimum_load_screen": {
                    "crossshaft_speed_rpm": speed,
                    "minimum_load_N": minimum_nu_load,
                    "end_bearing_radial_reactions_N": nu_reactions,
                    "left_over_minimum_ratio": nu_reactions["left_NU204_x_minus420_N"] / minimum_nu_load,
                    "right_over_minimum_ratio": nu_reactions["right_NU204_x_minus20_N"] / minimum_nu_load,
                    "meets_minimum_load_at_both_ends": all(v >= minimum_nu_load for v in nu_reactions.values()),
                },
            },
            "torsion_sensitivity_by_shear_modulus": torsion_cases,
        })

    data = {
        "study": "tr24x5_reduced_cross_shaft_v1",
        "status": "V3_BEVEL_LOAD_AND_CROSS_SHAFT_BEAM_TORSION_SCREEN_ONLY_NOT_SHAFT_OR_BEARING_VALIDATION",
        "source_inputs": {
            "V3_integrated_assembly": str(V3_META.relative_to(ROOT)),
            "bevel_ratio_architecture_screen": str(GEAR_SCREEN.relative_to(ROOT)),
            "V2_beam_and_SKF_functions": str(V2_BEAM.relative_to(ROOT)),
            "preliminary_load_basis": str(SIZING.relative_to(ROOT)),
        },
        "method": {
            "beam_model": "Euler-Bernoulli 1D multi-support beam FEM; radial translation constrained at the bearing stations, rotations free.",
            "gear_force_direction": "All three transverse mesh resultants are conservatively aligned in one bending plane; shaft self-weight is treated in an orthogonal plane.",
            "bearing_pair_radial_resultant": "Algebraic resultant of central 7204 support reactions, vector-combined across gear-force and self-weight planes.",
            "bearing_axial_signs": "Actual bevel hand/rotation direction is not fixed by this toothless envelope; mirrored side-pinion axial thrust is bracketed as cancelling or fully aligned with the central thrust.",
            "torsion": "Pure Saint-Venant torsion of solid Ø18 mm round branches, 220 mm each, with the sum torque only on the short 16 mm central input segment.",
        },
        "V3_geometry": {
            "crossshaft_length_mm": shaft_span,
            "crossshaft_bounds_x_mm": [x_start, x_end],
            "crossshaft_diameter_mm": SHAFT_DIAMETER_MM,
            "crossshaft_supports_x_mm": support_x,
            "gear_stations_x_mm": gear_x,
            "output_branch_lengths_mm": [BRANCH_LENGTH_MM, BRANCH_LENGTH_MM],
            "central_input_mesh_to_nearest_fixed_bearing_distance_mm": 16.0,
            "outer_output_mesh_overhang_from_NU204_centres_mm": [20.0, 20.0],
            "lateral_reduction_ratio": 2.35,
            "central_input_ratio": 1.0,
            "total_path_efficiency_assumption": 0.85,
        },
        "material_assumptions": {
            "nominal_shear_modulus_GPa": 79.0,
            "sensitivity_shear_modulus_GPa": [70.0, 79.0, 82.0],
            "young_modulus_GPa_for_beam": E_STEEL_PA / 1e9,
            "material_status": "generic steel constants, no grade or allowable selected",
        },
        "load_cases": records,
        "limitations": [
            "The load cases are inherited first-pass torque envelopes. The 420 kg and 720 kg MuJoCo values include service factor 2; the analytical worst-arm case does not include an extra motor service factor; damping 0.02 remains an uncalibrated MJCF sensitivity.",
            "The 18 mm shaft is represented as a uniform solid round beam; actual journals, shoulders, end retainers, gear seats and key/spline features are not included in stiffness, stress or mass.",
            "Bevel mesh forces are based on pitch-cone and Lewis screening only. Tooth-root and contact ratings, backlash, material, heat treatment, quality, mounting distance and efficiency are not validated.",
            "All transverse mesh resultants are assumed aligned in one plane. Actual mesh force vectors, bevel orientation, gear rotation hand and axial thrust directions are not established by the toothless CAD.",
            "Axial thrust direction is bracketed between side cancellation and fully aligned sum. DB/O row load sharing, preload, centre-of-pressure and housing stiffness remain unknown.",
            "The support model is ideal translation-only beam constraints. Bearings are not modeled with stiffness, clearance, preload or rolling-element contacts.",
            "Self-weight includes only a uniform Ø18 mm steel bar; journals, retained rings, hubs and gears are omitted.",
            "Pure torsion does not include combined bending/compression, stress concentrations, fatigue, buckling, critical speed, vibration, resonance or transient shock.",
            "The NU204 minimum-load screen uses the ideal cross-shaft speed from the 1:1 central input stage and does not establish life or lubrication suitability.",
            "No physical shaft, gears, bearings or carters have been manufactured or tested. No vehicle lift or manufacturing release is authorized.",
        ],
    }
    return data


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_reduced_cross_shaft_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    rows = []
    for case in data["load_cases"]:
        for position, reaction in case["reactions"]["combined_radial_N"].items():
            rows.append({
                "case_id": case["case_id"],
                "support_x_mm": float(position),
                "radial_reaction_N": reaction,
                "support_role": "central_7204_DB_O" if float(position) in (-250.0, -236.0) else "end_NU204",
            })
    with (OUT / "crossshaft_reactions_v1.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)

    summary = []
    for case in data["load_cases"]:
        torsion79 = case["torsion_sensitivity_by_shear_modulus"]["79"]
        bearing_worst = case["bearing_checks"]["SKF_7204_BEGA_DB_O_by_axial_case"]["all_mesh_axial_thrusts_worst_aligned"]
        summary.append({
            "case_id": case["case_id"],
            "per_screw_torque_Nm": case["per_screw_output_torque_Nm"],
            "crossshaft_branch_torque_Nm": case["crossshaft_branch_torque_Nm"],
            "crossshaft_total_at_centre_Nm": case["crossshaft_total_at_central_input_Nm"],
            "branch_twist_deg_at_G79": torsion79["branch_torsion_nominal"]["twist_deg"],
            "branch_shear_MPa_at_G79": torsion79["branch_torsion_nominal"]["nominal_max_shear_MPa"],
            "max_7204_local_radial_N": case["reactions"]["max_local_7204_radial_reaction_N"],
            "7204_pair_Fr_N": case["reactions"]["central_7204_pair_external_Fr_N"],
            "7204_pair_Fa_worst_N": bearing_worst["7204_pair_external_Fa_N"],
            "7204_pair_P_worst_N": bearing_worst["7204_pair_dynamic_equivalent_P_N"],
            "left_NU204_radial_N": case["reactions"]["NU204_distal_radial_N"]["left_NU204_x_minus420_N"],
            "right_NU204_radial_N": case["reactions"]["NU204_distal_radial_N"]["right_NU204_x_minus20_N"],
            "NU204_minimum_load_N": case["bearing_checks"]["SKF_NU204_ECP_minimum_load_screen"]["minimum_load_N"],
            "max_vector_deflection_mm": case["deflection"]["vector_resultant_max_at_sampled_nodes_mm"],
        })
    with (OUT / "crossshaft_torsion_bearing_summary_v1.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader(); writer.writerows(summary)


def main() -> None:
    data = build()
    write_outputs(data)
    brief = []
    for case in data["load_cases"]:
        torsion = case["torsion_sensitivity_by_shear_modulus"]["79"]
        worst = case["bearing_checks"]["SKF_7204_BEGA_DB_O_by_axial_case"]["all_mesh_axial_thrusts_worst_aligned"]
        nu = case["bearing_checks"]["SKF_NU204_ECP_minimum_load_screen"]
        brief.append({
            "case": case["case_id"],
            "branch_torque_Nm": case["crossshaft_branch_torque_Nm"],
            "pair_torque_at_centre_Nm": case["crossshaft_total_at_central_input_Nm"],
            "branch_twist_deg": torsion["branch_torsion_nominal"]["twist_deg"],
            "branch_shear_MPa": torsion["branch_torsion_nominal"]["nominal_max_shear_MPa"],
            "central_7204_pair_Fr_N": case["reactions"]["central_7204_pair_external_Fr_N"],
            "max_local_7204_radial_N": case["reactions"]["max_local_7204_radial_reaction_N"],
            "central_pair_Fa_worst_N": worst["7204_pair_external_Fa_N"],
            "central_pair_P_worst_N": worst["7204_pair_dynamic_equivalent_P_N"],
            "NU204_left_right_N": list(nu["end_bearing_radial_reactions_N"].values()),
            "NU204_minimum_N": nu["minimum_load_N"],
            "NU204_meets_minimum": nu["meets_minimum_load_at_both_ends"],
            "max_vector_deflection_mm": case["deflection"]["vector_resultant_max_at_sampled_nodes_mm"],
        })
    print(json.dumps({"geometry": data["V3_geometry"], "load_cases": brief, "outputs": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
