#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Direct eccentricity sweep of NU202 minimum-load margins over friction pairs.

The solver evaluates load-share equations and signed-bevel/shaft response at
each 0.5 mm grid point for seven representative left/right thread-friction
pairs. Bearing reactions are recalculated, not interpolated.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
V4_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_nu202_loadshare_bevel_loads_v4.py"
LOADSHARE_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_twin_screw_loadshare_v1.py"
GEAR_SCREEN = ROOT / "simulation/results/tr24x5_bevel_ratio_architectures_v2/tr24x5_bevel_ratio_architectures_v2.json"
V3_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
OUT = ROOT / "simulation/results/tr24x5_nu202_friction_eccentricity_envelope_v1"
OUT.mkdir(parents=True, exist_ok=True)

FRICTION_PAIRS = [
    (0.08, 0.08), (0.08, 0.16), (0.09, 0.15), (0.12, 0.12),
    (0.15, 0.09), (0.16, 0.08), (0.16, 0.16),
]
ECCENTRICITY_STEP_MM = 0.5
TIRE_HALF_WIDTH_MM = 97.5
ECCENTRICITIES_MM = [round(i * ECCENTRICITY_STEP_MM, 3) for i in range(-195, 196)]
KTS_SCREEN = 3.0


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import required model: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


v4 = _load_module("tr24x5_loadshare_bevel_v4_for_threshold", V4_SCRIPT)
loadshare_model = _load_module("tr24x5_twin_screw_loadshare_for_threshold", LOADSHARE_SCRIPT)
shaft = v4.shaft


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _case_minimums(rows: list[dict[str, Any]]) -> dict[str, Any]:
    left = min(rows, key=lambda row: row["left_outer_nu202_reaction_N"])
    right = min(rows, key=lambda row: row["right_outer_nu202_reaction_N"])
    if left["left_outer_nu202_reaction_N"] <= right["right_outer_nu202_reaction_N"]:
        worst_reaction = left["left_outer_nu202_reaction_N"]
        worst_side = "left"
        worst_signs = left["critical_radial_signs"]
    else:
        worst_reaction = right["right_outer_nu202_reaction_N"]
        worst_side = "right"
        worst_signs = right["critical_radial_signs"]
    return {
        "left_outer_nu202_reaction_N": left["left_outer_nu202_reaction_N"],
        "left_critical_radial_signs": left["critical_radial_signs"],
        "right_outer_nu202_reaction_N": right["right_outer_nu202_reaction_N"],
        "right_critical_radial_signs": right["critical_radial_signs"],
        "minimum_outer_nu202_reaction_N": worst_reaction,
        "critical_outer_bearing_side": worst_side,
        "critical_radial_signs": worst_signs,
    }


def _evaluate_group(case: dict, payload_kg: float, eccentricity_mm: float,
                    mu_left: float, mu_right: float,
                    side_mesh: dict, centre_mesh: dict, eta_mesh: float,
                    weight_response: dict, roots: list[dict]) -> dict:
    split = loadshare_model.evaluate_split(
        payload_mass_kg=payload_kg,
        eccentricity_mm=eccentricity_mm,
        mu_left=mu_left,
        mu_right=mu_right,
        case_id=f"direct_e{eccentricity_mm:+.1f}",
    )
    left_share = float(split["left_screw_torque_share"])
    right_share = float(split["right_screw_torque_share"])
    left = v4.force_record(side_mesh, 2.0 * left_share, "pinion")
    right = v4.force_record(side_mesh, 2.0 * right_share, "pinion")
    central = v4.force_record(centre_mesh, 1.0, "gear")
    ratio = float(side_mesh["ratio"])
    left_branch_torque = float(case["per_screw_output_torque_Nm"]) * 2.0 * left_share / (ratio * eta_mesh)
    right_branch_torque = float(case["per_screw_output_torque_Nm"]) * 2.0 * right_share / (ratio * eta_mesh)

    tangential_loads = {
        v4.LEFT_GEAR_X: left["Ft_N"],
        v4.CENTRAL_GEAR_X: -central["Ft_N"],
        v4.RIGHT_GEAR_X: right["Ft_N"],
    }
    tangential_response = shaft.solve_beam(tangential_loads, include_self_weight=False)
    weight_rx = weight_response["reactions_N"]
    sign_rows = []
    axial_lateral = (
        v4.LEFT_PINION_OUTWARD_SIGN * left["Fa_on_crossshaft_member_N"]
        + v4.RIGHT_PINION_OUTWARD_SIGN * right["Fa_on_crossshaft_member_N"]
    )
    axial_options = [
        abs(axial_lateral + sign * central["Fa_on_crossshaft_member_N"])
        for sign in (-1, 1)
    ]

    for side_sign, central_sign in v4.RADIAL_SIGN_CASES:
        radial_loads = {
            v4.LEFT_GEAR_X: side_sign * left["Fr_pinion_or_gear_N"],
            v4.CENTRAL_GEAR_X: central_sign * central["Fr_pinion_or_gear_N"],
            v4.RIGHT_GEAR_X: side_sign * right["Fr_pinion_or_gear_N"],
        }
        radial_response = shaft.solve_beam(radial_loads, include_self_weight=False)
        radial_rx = radial_response["reactions_N"]
        tangential_rx = tangential_response["reactions_N"]
        support_vectors = {
            str(x): math.sqrt(radial_rx[str(x)] ** 2 + tangential_rx[str(x)] ** 2 + weight_rx[str(x)] ** 2)
            for x in v4.SUPPORTS_MM
        }
        left_reaction = support_vectors["-420.0"]
        right_reaction = support_vectors["-20.0"]
        central_pair = math.sqrt(
            sum(radial_rx[str(x)] for x in (-250.0, -236.0)) ** 2
            + sum(tangential_rx[str(x)] for x in (-250.0, -236.0)) ** 2
            + sum(weight_rx[str(x)] for x in (-250.0, -236.0)) ** 2
        )
        max_local_7204 = max(support_vectors[str(x)] for x in (-250.0, -236.0))

        root_rows = []
        for root in roots:
            x = float(root["x_mm"])
            moment = math.sqrt(
                v4.nearest_moment(radial_response["moment_samples"], x) ** 2
                + v4.nearest_moment(tangential_response["moment_samples"], x) ** 2
                + v4.nearest_moment(weight_response["moment_samples"], x) ** 2
            )
            d_local = min(float(root["D_mm"]), float(root["d_mm"]))
            kt_b = shaft.kt_bending_shoulder(root["D_mm"], root["d_mm"], root["r_mm"])
            branch_torque = left_branch_torque if x < v4.CENTRAL_GEAR_X else right_branch_torque
            sigma_nom = 32.0 * moment / (math.pi * (d_local / 1000.0) ** 3) / 1e6
            tau_nom = 16.0 * branch_torque / (math.pi * (d_local / 1000.0) ** 3) / 1e6
            vm = math.sqrt((kt_b * sigma_nom) ** 2 + 3.0 * (KTS_SCREEN * tau_nom) ** 2)
            root_rows.append({
                "side": root["side"], "step_role": root["role"], "x_root_mm": x,
                "local_resultant_bending_moment_Nm": moment,
                "Kt_bending": kt_b, "branch_torque_Nm": branch_torque,
                "von_mises_MPa_at_Kts3": vm,
            })
        critical_root = max(root_rows, key=lambda row: row["von_mises_MPa_at_Kts3"])
        minimum_outer = min(left_reaction, right_reaction)
        critical_side = "left" if left_reaction <= right_reaction else "right"
        sign_rows.append({
            "side_radial_force_sign_Y": side_sign,
            "central_radial_force_sign_Y": central_sign,
            "left_outer_nu202_reaction_N": left_reaction,
            "right_outer_nu202_reaction_N": right_reaction,
            "critical_outer_nu202_reaction_N": minimum_outer,
            "critical_outer_bearing_side": critical_side,
            "critical_radial_signs": f"side={side_sign:+d},central={central_sign:+d}",
            "maximum_support_reaction_N": max(support_vectors.values()),
            "central_7204_pair_external_radial_resultant_N": central_pair,
            "maximum_local_7204_reaction_N": max_local_7204,
            "maximum_root_von_mises_MPa_at_Kts3": critical_root["von_mises_MPa_at_Kts3"],
            "critical_root": critical_root,
        })

    minima = _case_minimums(sign_rows)
    minimum_load = v4.nu202_minimum_load_n()
    max_reaction_row = max(sign_rows, key=lambda row: row["maximum_support_reaction_N"])
    max_stress_row = max(sign_rows, key=lambda row: row["maximum_root_von_mises_MPa_at_Kts3"])
    return {
        "gear_case_id": case["case_id"],
        "payload_reference_kg": payload_kg,
        "eccentricity_mm_positive_to_right": eccentricity_mm,
        "left_thread_friction_coefficient": mu_left,
        "right_thread_friction_coefficient": mu_right,
        "left_vertical_reaction_N": split["left_vertical_reaction_N"],
        "right_vertical_reaction_N": split["right_vertical_reaction_N"],
        "left_screw_thread_torque_Nm": split["left_screw_thread_torque_Nm"],
        "right_screw_thread_torque_Nm": split["right_screw_thread_torque_Nm"],
        "left_torque_share": left_share,
        "right_torque_share": right_share,
        "left_branch_torque_Nm": left_branch_torque,
        "right_branch_torque_Nm": right_branch_torque,
        **minima,
        "NU202_minimum_load_N": minimum_load,
        "worst_nu202_minimum_load_ratio": minima["minimum_outer_nu202_reaction_N"] / minimum_load,
        "both_outer_NU202_meet_minimum_load": minima["left_outer_nu202_reaction_N"] >= minimum_load and minima["right_outer_nu202_reaction_N"] >= minimum_load,
        "maximum_support_reaction_N": max_reaction_row["maximum_support_reaction_N"],
        "maximum_central_pair_radial_resultant_N": max(row["central_7204_pair_external_radial_resultant_N"] for row in sign_rows),
        "maximum_7204_local_reaction_N": max(row["maximum_local_7204_reaction_N"] for row in sign_rows),
        "maximum_root_vm_MPa_at_Kts3": max_stress_row["maximum_root_von_mises_MPa_at_Kts3"],
        "critical_stress_root": max_stress_row["critical_root"],
        "axial_pair_load_min_over_sign_options_N": min(axial_options),
        "axial_pair_load_max_over_sign_options_N": max(axial_options),
        "radial_sign_orientation_count": len(sign_rows),
    }


def _threshold_rows(points: list[dict[str, Any]], gear_case_ids: list[str],
                    mu_left: float, mu_right: float) -> list[dict[str, Any]]:
    result = []
    for gear_case_id in gear_case_ids:
        for direction, sign in (("right_loaded", 1), ("left_loaded", -1)):
            branch = sorted(
                (row for row in points if row["gear_case_id"] == gear_case_id and row["eccentricity_mm_positive_to_right"] * sign >= 0),
                key=lambda row: abs(row["eccentricity_mm_positive_to_right"]),
            )
            first_failure = next((row for row in branch if row["worst_nu202_minimum_load_ratio"] < 1.0), None)
            prior_pass = None
            if first_failure is not None:
                prior_pass = next(
                    (row for row in reversed(branch[:branch.index(first_failure)]) if row["worst_nu202_minimum_load_ratio"] >= 1.0),
                    None,
                )
            result.append({
                "gear_case_id": gear_case_id,
                "load_direction": direction,
                "thread_friction_left": mu_left,
                "thread_friction_right": mu_right,
                "criterion_ratio_boundary": 1.0,
                "eccentricity_step_mm": ECCENTRICITY_STEP_MM,
                "status": "CROSSED_WITHIN_TIRE_HALF_WIDTH" if first_failure else "NOT_CROSSED_WITHIN_TIRE_HALF_WIDTH",
                "last_passing_eccentricity_abs_mm": (
                    abs(prior_pass["eccentricity_mm_positive_to_right"])
                    if first_failure is not None and prior_pass is not None
                    else (abs(branch[-1]["eccentricity_mm_positive_to_right"]) if first_failure is None and branch else None)
                ),
                "first_failing_eccentricity_abs_mm": abs(first_failure["eccentricity_mm_positive_to_right"]) if first_failure else None,
                "first_failing_signed_eccentricity_mm": first_failure["eccentricity_mm_positive_to_right"] if first_failure else None,
                "first_failing_minimum_load_ratio": first_failure["worst_nu202_minimum_load_ratio"] if first_failure else None,
                "critical_outer_bearing_side_at_first_failure": first_failure["critical_outer_bearing_side"] if first_failure else None,
                "critical_radial_signs_at_first_failure": first_failure["critical_radial_signs"] if first_failure else None,
            })
    return result


def build() -> dict[str, Any]:
    screen = json.loads(GEAR_SCREEN.read_text(encoding="utf-8"))
    assembly = json.loads(V3_META.read_text(encoding="utf-8"))
    architecture = next(
        row for row in screen["architectures"]
        if row["architecture_id"] == "reduction_at_two_lateral_outputs" and row["module_mm"] == 1.5
    )
    if architecture["face_width_mm"] != float(assembly["gear_architecture"]["lateral_output_pairs"]["face_width_mm"]):
        raise ValueError("V2 gear screen and V3 assembly lateral face widths do not match")
    if int(assembly["gear_integration"]["lateral_reduction_pairs"][0]["pinion_outward_sign"]) not in (-1, 1):
        raise ValueError("Unexpected axial sign metadata")
    pair_meta = {item["pair"]: item for item in assembly["gear_integration"]["lateral_reduction_pairs"]}
    v4.LEFT_PINION_OUTWARD_SIGN = int(pair_meta["left"]["pinion_outward_sign"])
    v4.RIGHT_PINION_OUTWARD_SIGN = int(pair_meta["right"]["pinion_outward_sign"])
    if (v4.LEFT_PINION_OUTWARD_SIGN, v4.RIGHT_PINION_OUTWARD_SIGN) != (-1, 1):
        raise ValueError("Unexpected V3 lateral pinion directions; re-audit axial force signs")

    eta_mesh = float(screen["assumptions"]["per_bevel_mesh_efficiency_assumption"])
    gear_cases = architecture["load_cases"]
    weight_response = shaft.solve_beam({}, include_self_weight=True)
    roots = [row for row in shaft.shaft_features() if row["feature"] == "filleted_step_root"]
    points = []
    threshold_summary = []
    for case in gear_cases:
        payload_kg = float(v4.PAYLOAD_REFERENCE_BY_GEAR_CASE_KG[case["case_id"]])
        for mu_left, mu_right in FRICTION_PAIRS:
            pair_points = []
            for eccentricity in ECCENTRICITIES_MM:
                point = _evaluate_group(
                    case, payload_kg, eccentricity, mu_left, mu_right,
                    case["reduction_mesh"], case["central_1to1_mesh"],
                    eta_mesh, weight_response, roots,
                )
                points.append(point)
                pair_points.append(point)
            threshold_summary.extend(_threshold_rows(pair_points, [case["case_id"]], mu_left, mu_right))
    return {
        "study": "tr24x5_nu202_friction_eccentricity_envelope_v1",
        "status": "DIRECT_0P5MM_ECCENTRICITY_GRID_WITH_THREAD_FRICTION_SENSITIVITY_NOT_DESIGN_RELEASE",
        "method": {
            "eccentricity_grid_mm": f"- to +{TIRE_HALF_WIDTH_MM} mm in {ECCENTRICITY_STEP_MM} mm increments, including both tire edges",
            "thread_friction": "seven selected left/right coefficient pairs spanning equal low/nominal/high friction and asymmetric friction cases; all coefficients are assumptions, not measurements",
            "load_share": "direct call to the preserved two-support eccentricity/thread-friction equations at every eccentricity grid point",
            "gear_force_model": "V4 signed straight-bevel mean-diameter force model and V3 axial pinion direction metadata",
            "shaft_model": "V4 variable-section Euler-Bernoulli beam model with 4 radial sign combinations; drive reversal changes tangential sign globally but not the scalar reaction/stress magnitudes, already checked in V4",
            "bearing_metric": "minimum of the two outer NU202 radial reactions over all radial sign combinations divided by the catalogue minimum-load estimate at 1504.893 rpm",
            "threshold_rule": "first directly evaluated grid point with minimum-load ratio < 1.0; no interpolation between eccentricity points",
        },
        "parameters": {
            "payload_reference_by_gear_case_kg": v4.PAYLOAD_REFERENCE_BY_GEAR_CASE_KG,
            "thread_friction_pairs": [{"left": left, "right": right} for left, right in FRICTION_PAIRS],
            "friction_pair_count": len(FRICTION_PAIRS),
            "eccentricity_step_mm": ECCENTRICITY_STEP_MM,
            "tire_half_width_mm": TIRE_HALF_WIDTH_MM,
            "eccentricity_point_count": len(ECCENTRICITIES_MM),
            "gear_case_count": len(gear_cases),
            "direct_load_case_count": len(points),
            "points_per_friction_pair": len(gear_cases) * len(ECCENTRICITIES_MM),
            "radial_sign_orientation_count_per_point": len(v4.RADIAL_SIGN_CASES),
            "NU202_minimum_load_N": v4.nu202_minimum_load_n(),
        },
        "inputs": {
            "gear_screen": {"path": str(GEAR_SCREEN.relative_to(ROOT)), "sha256": sha256_file(GEAR_SCREEN)},
            "V3_assembly_metadata": {"path": str(V3_META.relative_to(ROOT)), "sha256": sha256_file(V3_META)},
            "loadshare_equations": {"path": str(LOADSHARE_SCRIPT.relative_to(ROOT)), "sha256": sha256_file(LOADSHARE_SCRIPT)},
            "V4_signed_bevel_solver": {"path": str(V4_SCRIPT.relative_to(ROOT)), "sha256": sha256_file(V4_SCRIPT)},
            "variable_section_shaft_model": {"path": str(v4.SHAFT_SCRIPT.relative_to(ROOT)), "sha256": sha256_file(v4.SHAFT_SCRIPT)},
        },
        "points": points,
        "threshold_summary": threshold_summary,
        "limitations": [
            "The body remains a rigid two-support model; tire contact, frame and carriage flexibility are not measured.",
            "The seven friction pairs are selected sensitivities, not a probabilistic robustness envelope or measured friction distribution.",
            "Gear teeth and contact geometry are absent; radial force directions are enumerated, not resolved by tooth geometry.",
            "The shaft remains a 1D Euler-Bernoulli beam with theoretical shoulder Kt and a Kts=3 sensitivity, not a 3D FEA or fatigue assessment.",
            "NU202 minimum load is only one screening criterion; no ISO 281 life, ISO 76 static safety, lubrication or thermal qualification is made.",
            "No bearing is selected, no CAD geometry is changed, no hardware is tested and no vehicle lifting is authorized.",
        ],
    }


def write_outputs(data: dict[str, Any]) -> None:
    path = OUT / "tr24x5_nu202_friction_eccentricity_envelope_v1.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for filename, key in (
        ("friction_eccentricity_load_case_grid_v1.csv", "points"),
        ("friction_eccentricity_threshold_summary_v1.csv", "threshold_summary"),
    ):
        rows = data[key]
        with (OUT / filename).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    result = build()
    write_outputs(result)
    print("status:", result["status"])
    print("direct points:", result["parameters"]["direct_load_case_count"])
    for row in result["threshold_summary"]:
        print(row["gear_case_id"], f'mu={row["thread_friction_left"]:.2f}/{row["thread_friction_right"]:.2f}', row["load_direction"], row["status"],
              "last pass", row["last_passing_eccentricity_abs_mm"],
              "first fail", row["first_failing_eccentricity_abs_mm"],
              "ratio", row["first_failing_minimum_load_ratio"])
