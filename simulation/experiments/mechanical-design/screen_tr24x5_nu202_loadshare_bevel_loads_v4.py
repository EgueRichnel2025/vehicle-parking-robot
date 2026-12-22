#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Recomputed V4 signed-bevel and cross-shaft screen using physical load splits.

This executable solver rebuilds the V3 result family from the preserved
load-share source, corrected V2 bevel model and variable-section shaft beam.
It is a deterministic engineering screen, not a final gear-contact solution:
the CAD retains toothless pitch-cone envelopes and force-sign uncertainty.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GEAR_SCREEN = ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v2/tr24x5_bevel_ratio_architectures_v2.json"
V3_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
LOADSHARE_SOURCE = ROOT / "simulation/results/tr24x5_twin_screw_loadshare_v1/tr24x5_twin_screw_loadshare_v1.json"
SHAFT_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_monobloc_shaft_v1.py"
OUT = ROOT / "simulation/results/tr24x5_nu202_loadshare_bevel_loads_v4"
PAYLOAD_REFERENCE_BY_GEAR_CASE_KG = {
    "mujoco_420kg_sf2": 420.0,
    "mujoco_720kg_sf2": 720.0,
    "analytical_worst_arm": 720.0,
    "mujoco_720kg_damping002_sf2": 720.0,
}
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("nu202_monobloc_shared", SHAFT_SCRIPT)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Cannot import shaft beam model: {SHAFT_SCRIPT}")
shaft = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shaft)

SUPPORTS_MM = [-420.0, -250.0, -236.0, -20.0]
GEAR_STATIONS_MM = [-440.0, -220.0, 0.0]
LEFT_GEAR_X, CENTRAL_GEAR_X, RIGHT_GEAR_X = GEAR_STATIONS_MM
NU202_SPEED_RPM = 1504.893
NU202_NR_RPM = 22000.0
NU202_KR = 0.15
NU202_DM_MM = 25.0
DRIVE_SENSES = [-1, 1]
RADIAL_SIGN_CASES = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
KTS_SENSITIVITY = [1.0, 1.5, 2.0, 2.5, 3.0]


def sha256_file(path: Path) -> str:
    """Return a streaming SHA-256 digest for a reproducible input manifest."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def nu202_minimum_load_n(speed_rpm: float = NU202_SPEED_RPM) -> float:
    """SKF cylindrical-roller minimum-load estimate, returned in N."""
    return NU202_KR * (6.0 + 4.0 * speed_rpm / NU202_NR_RPM) * (NU202_DM_MM / 100.0) ** 2 * 1000.0


def nearest_moment(samples: list[dict], x_mm: float) -> float:
    nearest = sorted(samples, key=lambda row: abs(row["x_mm"] - x_mm))[:2]
    return sum(row["moment_Nm"] for row in nearest) / len(nearest)


def force_record(mesh: dict, factor: float, member: str) -> dict:
    """Scale force magnitudes on the cross-shaft's actual member in the mesh."""
    if member not in ("pinion", "gear"):
        raise ValueError("member must be 'pinion' or 'gear'")
    return {
        "Ft_N": float(mesh["tangential_tooth_force_N"]) * factor,
        "Fr_pinion_or_gear_N": float(mesh[f"{member}_radial_force_N"]) * factor,
        "Fa_on_crossshaft_member_N": float(mesh[f"{member}_axial_force_N"]) * factor,
        "crossshaft_member": member,
    }


def build() -> dict:
    screen = json.loads(GEAR_SCREEN.read_text(encoding="utf-8"))
    v3 = json.loads(V3_META.read_text(encoding="utf-8"))
    loadshare = json.loads(LOADSHARE_SOURCE.read_text(encoding="utf-8"))
    if loadshare.get("study") != "tr24x5_twin_screw_loadshare_v1":
        raise ValueError("Unexpected twin-screw load-share source study")
    if loadshare.get("status") != "REDUCED_STATIC_LOAD_ECCENTRICITY_AND_THREAD_FRICTION_SENSITIVITY_NOT_MEASURED_LOAD_SHARING":
        raise ValueError("Unexpected load-share source status; review its model before propagation")
    split_rows = loadshare.get("selected_gear_load_split_cases")
    expected_split_ids = 12
    if not isinstance(split_rows, list) or len(split_rows) != 2 * expected_split_ids:
        raise ValueError("Expected 12 selected split cases for both 420 kg and 720 kg references")
    if set(PAYLOAD_REFERENCE_BY_GEAR_CASE_KG.values()) != {420.0, 720.0}:
        raise ValueError("Gear-case payload reference mapping is incomplete")
    architecture = next(
        row for row in screen["architectures"]
        if row["architecture_id"] == "reduction_at_two_lateral_outputs" and row["module_mm"] == 1.5
    )
    if architecture["face_width_mm"] != float(v3["gear_architecture"]["lateral_output_pairs"]["face_width_mm"]):
        raise ValueError("V2 gear screen face width does not match the integrated V3 assembly")
    if float(architecture["load_cases"][0]["central_1to1_mesh"]["face_width_mm"]) != float(v3["gear_architecture"]["central_input_pair"]["face_width_mm"]):
        raise ValueError("V2 central gear face width does not match the integrated V3 assembly")
    pair_meta = {item["pair"]: item for item in v3["gear_integration"]["lateral_reduction_pairs"]}
    left_outward = int(pair_meta["left"]["pinion_outward_sign"])
    right_outward = int(pair_meta["right"]["pinion_outward_sign"])
    if (left_outward, right_outward) != (-1, 1):
        raise ValueError("Unexpected V3 pinion outward directions; re-audit axial force signs.")

    weight = shaft.solve_beam({}, include_self_weight=True)
    scenarios: list[dict] = []
    axial_cases: list[dict] = []
    case_names = {row["case_id"]: row["name"] for row in screen["load_cases"]}

    for case in architecture["load_cases"]:
        side_mesh = case["reduction_mesh"]
        centre_mesh = case["central_1to1_mesh"]
        try:
            payload_reference_kg = PAYLOAD_REFERENCE_BY_GEAR_CASE_KG[case["case_id"]]
        except KeyError as exc:
            raise ValueError(f"No payload reference configured for gear case {case['case_id']}") from exc
        case_split_rows = [
            row for row in split_rows
            if abs(float(row["payload_mass_kg"]) - payload_reference_kg) < 1e-9
        ]
        if len(case_split_rows) != expected_split_ids:
            raise ValueError(f"Expected 12 load-share rows for {case['case_id']}, got {len(case_split_rows)}")
        for split in case_split_rows:
            load_share_case_id = str(split["case_id"])
            load_share_label = str(split["label"])
            eccentricity_mm = float(split["eccentricity_mm_positive_to_right"])
            mu_left = float(split["left_thread_friction_coefficient"])
            mu_right = float(split["right_thread_friction_coefficient"])
            left_share = float(split["left_screw_torque_share"])
            right_share = float(split["right_screw_torque_share"])
            if abs(left_share + right_share - 1.0) > 1e-9 or min(left_share, right_share) <= 0.0:
                raise ValueError(f"Invalid torque split in load-share case {load_share_case_id}")
            left = force_record(side_mesh, 2.0 * left_share, "pinion")
            right = force_record(side_mesh, 2.0 * right_share, "pinion")
            central = force_record(centre_mesh, 1.0, "gear")
            eta_mesh = float(screen["assumptions"]["per_bevel_mesh_efficiency_assumption"])
            ratio = float(side_mesh["ratio"])
            left_branch_torque = float(case["per_screw_output_torque_Nm"]) * 2.0 * left_share / (ratio * eta_mesh)
            right_branch_torque = float(case["per_screw_output_torque_Nm"]) * 2.0 * right_share / (ratio * eta_mesh)

            # For straight bevel gears, the thrust/separating directions do
            # not reverse with rotation, while Ft changes sign (Timken Fig.59).
            # Lateral pinion axial thrust follows each pinion's outward axis.
            lateral_axial_signed = left_outward * left["Fa_on_crossshaft_member_N"] + right_outward * right["Fa_on_crossshaft_member_N"]
            axial_options = []
            for central_axial_sign in (-1, 1):
                total_signed = lateral_axial_signed + central_axial_sign * central["Fa_on_crossshaft_member_N"]
                axial_options.append({
                    "central_gear_axial_sign_assumption": central_axial_sign,
                    "left_pinion_axial_force_signed_X_N": left_outward * left["Fa_on_crossshaft_member_N"],
                    "right_pinion_axial_force_signed_X_N": right_outward * right["Fa_on_crossshaft_member_N"],
                    "central_gear_axial_force_signed_X_N": central_axial_sign * central["Fa_on_crossshaft_member_N"],
                    "total_axial_force_on_crossshaft_signed_N": total_signed,
                    "absolute_axial_load_on_7204_pair_N": abs(total_signed),
                })
                axial_cases.append({
                    "case_id": case["case_id"],
                    "load_share_case_id": load_share_case_id,
                    "payload_reference_kg": payload_reference_kg,
                    "eccentricity_mm": eccentricity_mm,
                    "left_thread_friction_coefficient": mu_left,
                    "right_thread_friction_coefficient": mu_right,
                    "left_torque_share": left_share,
                    "right_torque_share": right_share,
                    **axial_options[-1],
                })

            for side_radial_sign, central_radial_sign in RADIAL_SIGN_CASES:
                radial_loads = {
                    LEFT_GEAR_X: side_radial_sign * left["Fr_pinion_or_gear_N"],
                    CENTRAL_GEAR_X: central_radial_sign * central["Fr_pinion_or_gear_N"],
                    RIGHT_GEAR_X: side_radial_sign * right["Fr_pinion_or_gear_N"],
                }
                for drive_sense in DRIVE_SENSES:
                    # Torque balance convention: the two output meshes oppose
                    # shaft rotation; the central input mesh drives the shaft.
                    # Absolute sign is reversed for the opposite motor sense.
                    tangential_loads = {
                        LEFT_GEAR_X: drive_sense * left["Ft_N"],
                        CENTRAL_GEAR_X: -drive_sense * central["Ft_N"],
                        RIGHT_GEAR_X: drive_sense * right["Ft_N"],
                    }
                    radial_response = shaft.solve_beam(radial_loads, include_self_weight=False)
                    tangential_response = shaft.solve_beam(tangential_loads, include_self_weight=False)
                    radial_rx = radial_response["reactions_N"]
                    tangential_rx = tangential_response["reactions_N"]
                    weight_rx = weight["reactions_N"]
                    support_vectors = {
                        str(x): {
                            "radial_plane_reaction_N": radial_rx[str(x)],
                            "tangential_plane_reaction_N": tangential_rx[str(x)],
                            "self_weight_plane_reaction_N": weight_rx[str(x)],
                            "resultant_radial_N": math.sqrt(radial_rx[str(x)] ** 2 + tangential_rx[str(x)] ** 2 + weight_rx[str(x)] ** 2),
                        }
                        for x in SUPPORTS_MM
                    }
                    left_nu = support_vectors[str(-420.0)]["resultant_radial_N"]
                    right_nu = support_vectors[str(-20.0)]["resultant_radial_N"]
                    central_pair_fr = math.sqrt(
                        sum(radial_rx[str(x)] for x in (-250.0, -236.0)) ** 2
                        + sum(tangential_rx[str(x)] for x in (-250.0, -236.0)) ** 2
                        + sum(weight_rx[str(x)] for x in (-250.0, -236.0)) ** 2
                    )
                    max_local_7204 = max(
                        support_vectors[str(x)]["resultant_radial_N"] for x in (-250.0, -236.0)
                    )

                    root_rows = []
                    for root in (r for r in shaft.shaft_features() if r["feature"] == "filleted_step_root"):
                        x = float(root["x_mm"])
                        moment = math.sqrt(
                            nearest_moment(radial_response["moment_samples"], x) ** 2
                            + nearest_moment(tangential_response["moment_samples"], x) ** 2
                            + nearest_moment(weight["moment_samples"], x) ** 2
                        )
                        d_local = min(float(root["D_mm"]), float(root["d_mm"]))
                        kt_b = shaft.kt_bending_shoulder(root["D_mm"], root["d_mm"], root["r_mm"])
                        branch_torque = left_branch_torque if x < CENTRAL_GEAR_X else right_branch_torque
                        sigma_nom = 32.0 * moment / (math.pi * (d_local / 1000.0) ** 3) / 1e6
                        tau_nom = 16.0 * branch_torque / (math.pi * (d_local / 1000.0) ** 3) / 1e6
                        stress_sweep = []
                        for kts in KTS_SENSITIVITY:
                            sigma_peak = kt_b * sigma_nom
                            tau_peak = kts * tau_nom
                            vm = math.sqrt(sigma_peak ** 2 + 3.0 * tau_peak ** 2)
                            stress_sweep.append({"Kts": kts, "von_mises_MPa": vm})
                        root_rows.append({
                            "side": root["side"],
                            "step_role": root["role"],
                            "x_root_mm": x,
                            "local_diameter_mm": d_local,
                            "local_resultant_bending_moment_Nm": moment,
                            "Kt_bending": kt_b,
                            "branch_torque_Nm": branch_torque,
                            "nominal_bending_MPa": sigma_nom,
                            "nominal_torsional_shear_MPa": tau_nom,
                            "stress_sensitivity": stress_sweep,
                            "von_mises_MPa_at_Kts3": stress_sweep[-1]["von_mises_MPa"],
                        })
                    worst_root = max(root_rows, key=lambda row: row["von_mises_MPa_at_Kts3"])
                    axial_min = min(option["absolute_axial_load_on_7204_pair_N"] for option in axial_options)
                    axial_max = max(option["absolute_axial_load_on_7204_pair_N"] for option in axial_options)
                    min_load = nu202_minimum_load_n()
                    scenario_id = f'{case["case_id"]}|{load_share_case_id}|RS{side_radial_sign:+d}|RC{central_radial_sign:+d}|D{drive_sense:+d}'
                    scenarios.append({
                        "scenario_id": scenario_id,
                        "case_id": case["case_id"],
                        "case_name": case_names[case["case_id"]],
                        "load_share_case_id": load_share_case_id,
                        "load_share_label": load_share_label,
                        "payload_reference_kg": payload_reference_kg,
                        "load_eccentricity_mm": eccentricity_mm,
                        "left_thread_friction_coefficient": mu_left,
                        "right_thread_friction_coefficient": mu_right,
                        "left_screw_torque_share": left_share,
                        "right_screw_torque_share": right_share,
                        "left_torque_share": left_share,
                        "right_torque_share": right_share,
                        "left_branch_torque_Nm": left_branch_torque,
                        "right_branch_torque_Nm": right_branch_torque,
                        "drive_sense": drive_sense,
                        "side_radial_force_sign_Y": side_radial_sign,
                        "central_radial_force_sign_Y": central_radial_sign,
                        "force_component_basis": {
                            "left_lateral_mesh": left,
                            "central_input_mesh": central,
                            "right_lateral_mesh": right,
                            "radial_plane_loads_Y_N": {str(k): v for k, v in radial_loads.items()},
                            "tangential_plane_loads_Z_N": {str(k): v for k, v in tangential_loads.items()},
                            "lateral_axial_signed_sum_N": lateral_axial_signed,
                            "central_axial_absolute_N": central["Fa_on_crossshaft_member_N"],
                        },
                        "support_reactions_N": support_vectors,
                        "central_7204_pair_external_radial_resultant_N": central_pair_fr,
                        "maximum_local_7204_reaction_N": max_local_7204,
                        "nu202_minimum_load_N": min_load,
                        "nu202_left_reaction_over_minimum": left_nu / min_load,
                        "nu202_right_reaction_over_minimum": right_nu / min_load,
                        "nu202_both_ends_meet_minimum_load": left_nu >= min_load and right_nu >= min_load,
                        "central_7204_axial_load_min_over_sign_options_N": axial_min,
                        "central_7204_axial_load_max_over_sign_options_N": axial_max,
                        "maximum_root_von_mises_MPa_at_Kts3": worst_root["von_mises_MPa_at_Kts3"],
                        "critical_root": worst_root,
                    })

    grouped = defaultdict(list)
    for row in scenarios:
        grouped[(row["case_id"], row["load_share_case_id"], row["left_torque_share"], row["right_torque_share"])].append(row)

    summary = []
    for (case_id, load_share_case_id, left_share, right_share), rows in grouped.items():
        max_reaction_scenario = max(rows, key=lambda row: max(s["resultant_radial_N"] for s in row["support_reactions_N"].values()))
        max_stress_scenario = max(rows, key=lambda row: row["maximum_root_von_mises_MPa_at_Kts3"])
        minimum_case = min(rows, key=lambda row: min(row["support_reactions_N"][str(x)]["resultant_radial_N"] for x in (-420.0, -20.0)))
        first = rows[0]
        summary.append({
            "case_id": case_id,
            "load_share_case_id": load_share_case_id,
            "load_share_label": first["load_share_label"],
            "payload_reference_kg": first["payload_reference_kg"],
            "load_eccentricity_mm": first["load_eccentricity_mm"],
            "left_thread_friction_coefficient": first["left_thread_friction_coefficient"],
            "right_thread_friction_coefficient": first["right_thread_friction_coefficient"],
            "left_torque_share": left_share,
            "right_torque_share": right_share,
            "maximum_support_reaction_N": max(s["resultant_radial_N"] for s in max_reaction_scenario["support_reactions_N"].values()),
            "maximum_support_reaction_scenario_id": max_reaction_scenario["scenario_id"],
            "minimum_outer_nu202_reaction_N": min(minimum_case["support_reactions_N"][str(-420.0)]["resultant_radial_N"], minimum_case["support_reactions_N"][str(-20.0)]["resultant_radial_N"]),
            "maximum_outer_nu202_reaction_N": max(max(s["support_reactions_N"][str(x)]["resultant_radial_N"] for x in (-420.0, -20.0)) for s in rows),
            "worst_nu202_minimum_load_ratio": min(
                min(row["nu202_left_reaction_over_minimum"], row["nu202_right_reaction_over_minimum"])
                for row in rows
            ),
            "all_orientation_cases_meet_nu202_minimum": all(row["nu202_both_ends_meet_minimum_load"] for row in rows),
            "maximum_central_pair_radial_resultant_N": max(row["central_7204_pair_external_radial_resultant_N"] for row in rows),
            "maximum_7204_local_reaction_N": max(row["maximum_local_7204_reaction_N"] for row in rows),
            "maximum_root_vm_MPa_at_Kts3": max_stress_scenario["maximum_root_von_mises_MPa_at_Kts3"],
            "critical_scenario_id": max_stress_scenario["scenario_id"],
            "critical_root_role": max_stress_scenario["critical_root"]["step_role"],
            "critical_root_x_mm": max_stress_scenario["critical_root"]["x_root_mm"],
            "axial_pair_load_min_over_all_signs_N": min(row["central_7204_axial_load_min_over_sign_options_N"] for row in rows),
            "axial_pair_load_max_over_all_signs_N": max(row["central_7204_axial_load_max_over_sign_options_N"] for row in rows),
        })

    data = {
        "study": "tr24x5_nu202_loadshare_bevel_loads_v4",
        "status": "ECCENTRICITY_AND_THREAD_FRICTION_DERIVED_LOAD_SPLITS_WITH_SIGNED_BEVEL_FORCE_ENVELOPE_RECALCULATED_NOT_DESIGN_RELEASE",
        "inputs": {
            "mean_diameter_bevel_architecture_screen": {
                "path": str(GEAR_SCREEN.relative_to(ROOT)), "sha256": sha256_file(GEAR_SCREEN),
            },
            "V3_assembly_metadata": {
                "path": str(V3_META.relative_to(ROOT)), "sha256": sha256_file(V3_META),
            },
            "twin_screw_loadshare_model_and_cases": {
                "path": str(LOADSHARE_SOURCE.relative_to(ROOT)), "sha256": sha256_file(LOADSHARE_SOURCE),
            },
            "variable_section_shaft_model": {
                "path": str(SHAFT_SCRIPT.relative_to(ROOT)), "sha256": sha256_file(SHAFT_SCRIPT),
            },
            "V4_solver": str(Path(__file__).resolve().relative_to(ROOT)),
        },
        "method": {
            "gear_type_assumption": "straight bevel gears with zero spiral angle, as represented by the toothless pitch-cone geometry; actual tooth geometry is not modelled",
            "manufacturer_direction_rule": "Timken states that straight-bevel separating and thrust directions do not change with rotation direction, while tangential force reverses",
            "tangential_sign_convention": "The two output meshes resist shaft rotation and act with a common global tangential sign; the central input mesh acts with the opposite sign to drive the shaft. Global sign is reversed for the opposite motor direction. Confirm against final gear hand and contact orientation.",
            "lateral_pinion_axial_signs": "Signed by V3 pinion_outward_sign metadata: left -X, right +X; this follows the straight-bevel positive thrust-away-from-apex convention",
            "remaining_sign_uncertainty": "The lateral radial force direction in Y, central gear radial direction in Y and central gear axial direction in X are enumerated rather than selected because toothless CAD does not encode the final contact side/tooth hand",
            "load_split": "Each output branch is scaled by the torque share computed by the reduced static two-support eccentricity model, including independent left/right TR24 thread-friction coefficients; all 12 selected cases are evaluated at 420 kg and 720 kg references.",
            "beam_model": "Three independent Euler-Bernoulli variable-section beam planes (radial Y, tangential Z and shaft self-weight), vector-combined at supports and step roots",
            "shaft_profile": "Same monobloc NU202/7204 turned-shaft concept as the preceding screening study; no CAD edit",
            "axial_bearing_model": "Signed external axial thrust is reported as a two-sign bracket for the central bevel gear thrust; not an internal DB/O row-load or preload calculation",
            "notch_stress": "Bending shoulder Kt plus Kts=1..3 torsion sensitivity; Kts=3 used only as the comparative envelope",
        },
        "parameters": {
            "support_positions_x_mm": SUPPORTS_MM,
            "gear_stations_x_mm": GEAR_STATIONS_MM,
            "left_pinion_outward_sign": left_outward,
            "right_pinion_outward_sign": right_outward,
            "load_share_case_ids": [row["case_id"] for row in split_rows],
            "payload_reference_by_gear_case_kg": PAYLOAD_REFERENCE_BY_GEAR_CASE_KG,
            "drive_senses": DRIVE_SENSES,
            "radial_force_sign_options": RADIAL_SIGN_CASES,
            "NU202_minimum_load_N_at_1504_893rpm": nu202_minimum_load_n(),
            "scenario_count": len(scenarios),
            "load_case_summary_count": len(summary),
            "axial_sign_sweep_count": len(axial_cases),
            "orientation_cases_per_load_split": len(DRIVE_SENSES) * len(RADIAL_SIGN_CASES),
        },
        "load_case_summary": summary,
        "axial_sign_sweep": axial_cases,
        "scenarios": scenarios,
        "limitations": [
            "CAD gears are smooth toothless pitch-cone envelopes; tooth hand, tooth contact, backlash, exact force line and assembly phase remain unspecified.",
            "The component sign cases are engineering envelopes, not a unique solution of the final bevel geometry.",
            "The tangential sign convention is based on shaft torque balance and must be confirmed after the real gear hand/contact sides are defined.",
            "The radial load sign sweep spans both possible Y directions independently for the lateral pair and central gear.",
            "Straight-bevel force directions are assumed; a spiral or hypoid tooth form would change the thrust/separating equations and direction rules.",
            "Torque shares are derived from a reduced static two-support body model and assumed independent thread friction coefficients; they are not measured cassette loads or calibrated friction values.",
            "No dynamic mesh stiffness, backlash impact, gear tooth flexibility, shaft gyroscopic effect, bearing clearance, housing stiffness or transient shock is included.",
            "This solver is not a bearing selection; the NU202 minimum-load formula is a catalogue screening check only, and bearing life, static safety, lubrication and operating temperature are not validated.",
            "The local notch stress is a beam/SCF sensitivity, not a 3D elastic FEA. Root radii, surface finish, notch sensitivity, fatigue mean stress and residual stress remain open.",
            "No physical shaft or bearing assembly has been manufactured or tested. No vehicle has been lifted.",
        ],
        "sources": [
            "Mean-diameter load source: corrected V2 architecture screen, using the straight-bevel dm formula from Timken/KHK.",
            "Timken Engineering Manual, straight bevel and zerol gearing, printed pages 34-35: https://engineering.timken.com/wp-content/uploads/2024/08/Timken-Engineering-Manual.pdf",
            "KHK Gear Technical Reference, section 12.2 intersecting-axis gear meshes and straight bevel force directions: https://d2t1xqejof9utc.cloudfront.net/files/227482/gear_guide1.pdf",
        ],
    }
    return data


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_nu202_loadshare_bevel_loads_v4.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for filename, key in (
        ("loadshare_bevel_load_case_summary_v4.csv", "load_case_summary"),
        ("loadshare_bevel_axial_sign_sweep_v4.csv", "axial_sign_sweep"),
        ("loadshare_bevel_orientation_scenarios_v4.csv", "scenarios"),
    ):
        with (OUT / filename).open("w", newline="", encoding="utf-8") as handle:
            rows = data[key]
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                flat = dict(row)
                for field in ("support_reactions_N", "force_component_basis", "critical_root"):
                    if field in flat:
                        flat[field] = json.dumps(flat[field], ensure_ascii=False)
                writer.writerow(flat)


if __name__ == "__main__":
    result = build()
    write_outputs(result)
    print("status:", result["status"], "scenarios:", result["parameters"]["scenario_count"])
    for row in result["load_case_summary"]:
        print(
            row["case_id"], f'{row["left_torque_share"]:.0%}/{row["right_torque_share"]:.0%}',
            "max reaction", round(row["maximum_support_reaction_N"], 2),
            "min NU202 ratio", round(row["worst_nu202_minimum_load_ratio"], 3),
            "max VM Kts3", round(row["maximum_root_vm_MPa_at_Kts3"], 2),
            "Fa pair", round(row["axial_pair_load_min_over_all_signs_N"], 2),
            "..", round(row["axial_pair_load_max_over_all_signs_N"], 2),
        )
