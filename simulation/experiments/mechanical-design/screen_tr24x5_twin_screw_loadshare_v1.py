#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Bound twin-TR24 screw torque sharing from load eccentricity and thread friction scatter."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REFERENCE_420 = ROOT / "simulation/results/tr24x5_wedge_lift_physics_summary_v3.json"
REFERENCE_720 = ROOT / "simulation/results/tr24x5_front_design_load_720kg_v1/tr24x5_wedge_lift_physics_summary_v3.json"
CSV_420 = ROOT / "simulation/results/tr24x5_wedge_lift_physics_v3.csv"
CSV_720 = ROOT / "simulation/results/tr24x5_front_design_load_720kg_v1/tr24x5_wedge_lift_physics_v3.csv"
OUT = ROOT / "simulation/results/tr24x5_twin_screw_loadshare_v1"
OUT.mkdir(parents=True, exist_ok=True)

GRAVITY_M_S2 = 9.81
PAYLOAD_CASES_KG = {"mujoco_420kg_sf2": 420.0, "mujoco_720kg_sf2": 720.0}
MECHANISM_MASS_KG = 15.0 + 6 * 0.20 + 2 * 0.45
SUPPORT_Y_MM = (-140.0, 140.0)
SUPPORT_SPAN_MM = SUPPORT_Y_MM[1] - SUPPORT_Y_MM[0]
TIRE_WIDTH_MM = 195.0
ECCENTRICITIES_MM = [0.0, 14.0, 28.0, 42.0, 56.0, 70.0, 84.0, 97.5]
WEDGE_ANGLE_DEG = 8.0
SCREW_LEAD_MM = 5.0
SCREW_MEAN_DIAMETER_MM = 21.0
THREAD_HALF_ANGLE_DEG = 15.0
REFERENCE_THREAD_MU = 0.12
THREAD_MU_VALUES = [0.08, 0.09, 0.12, 0.15, 0.16]
LATERAL_BEVEL_RATIO = 47.0 / 20.0
PER_MESH_EFFICIENCY = math.sqrt(0.85)

# Selected physical sensitivity cases used by the downstream bevel-load model.
GEAR_SPLIT_CASES = [
    {"case_id": "balanced_centered_mu12", "label": "Centered payload; equal thread friction", "eccentricity_mm": 0.0, "mu_left": 0.12, "mu_right": 0.12},
    {"case_id": "right_loaded_28mm_mu12", "label": "Right side loaded; 28 mm eccentricity", "eccentricity_mm": 28.0, "mu_left": 0.12, "mu_right": 0.12},
    {"case_id": "left_loaded_28mm_mu12", "label": "Left side loaded; 28 mm eccentricity", "eccentricity_mm": -28.0, "mu_left": 0.12, "mu_right": 0.12},
    {"case_id": "right_loaded_56mm_mu12", "label": "Right side loaded; 56 mm eccentricity", "eccentricity_mm": 56.0, "mu_left": 0.12, "mu_right": 0.12},
    {"case_id": "left_loaded_56mm_mu12", "label": "Left side loaded; 56 mm eccentricity", "eccentricity_mm": -56.0, "mu_left": 0.12, "mu_right": 0.12},
    {"case_id": "right_loaded_84mm_mu12", "label": "Right side loaded; 84 mm eccentricity", "eccentricity_mm": 84.0, "mu_left": 0.12, "mu_right": 0.12},
    {"case_id": "centered_mu09_mu15", "label": "Centered payload; thread friction 0.09 left / 0.15 right", "eccentricity_mm": 0.0, "mu_left": 0.09, "mu_right": 0.15},
    {"case_id": "centered_mu08_mu16", "label": "Centered payload; thread friction 0.08 left / 0.16 right", "eccentricity_mm": 0.0, "mu_left": 0.08, "mu_right": 0.16},
    {"case_id": "right_loaded_high_mu", "label": "Right side loaded; high friction on loaded side", "eccentricity_mm": 28.0, "mu_left": 0.09, "mu_right": 0.15},
    {"case_id": "right_loaded_low_mu", "label": "Right side loaded; low friction on loaded side", "eccentricity_mm": 28.0, "mu_left": 0.15, "mu_right": 0.09},
    {"case_id": "left_loaded_high_mu", "label": "Left side loaded; high friction on loaded side", "eccentricity_mm": -28.0, "mu_left": 0.15, "mu_right": 0.09},
    {"case_id": "left_loaded_low_mu", "label": "Left side loaded; low friction on loaded side", "eccentricity_mm": -28.0, "mu_left": 0.09, "mu_right": 0.15},
]


def screw_thread_torque(vertical_reaction_n: float, thread_mu: float) -> float:
    if vertical_reaction_n < 0 or not 0 <= thread_mu < 1:
        raise ValueError("vertical reaction must be non-negative and thread friction in [0, 1)")
    alpha = math.radians(WEDGE_ANGLE_DEG)
    beta = math.radians(THREAD_HALF_ANGLE_DEG)
    dm = SCREW_MEAN_DIAMETER_MM / 1000.0
    lead = SCREW_LEAD_MM / 1000.0
    lambda_angle = math.atan(lead / (math.pi * dm))
    friction_angle = math.atan(thread_mu / math.cos(beta))
    horizontal_wedge_force = vertical_reaction_n * math.tan(alpha)
    return horizontal_wedge_force * (dm / 2.0) * math.tan(lambda_angle + friction_angle)


def support_reactions(payload_mass_kg: float, eccentricity_mm: float) -> dict:
    if payload_mass_kg <= 0 or abs(eccentricity_mm) > SUPPORT_SPAN_MM / 2:
        raise ValueError("payload must be positive and load eccentricity must keep both supports in contact")
    payload_n = payload_mass_kg * GRAVITY_M_S2
    mechanism_n = MECHANISM_MASS_KG * GRAVITY_M_S2
    e_over_span = eccentricity_mm / SUPPORT_SPAN_MM
    left_n = payload_n * (0.5 - e_over_span) + mechanism_n / 2.0
    right_n = payload_n * (0.5 + e_over_span) + mechanism_n / 2.0
    return {
        "left_vertical_reaction_N": left_n,
        "right_vertical_reaction_N": right_n,
        "total_supported_vertical_load_N": left_n + right_n,
        "left_vertical_share": left_n / (left_n + right_n),
        "right_vertical_share": right_n / (left_n + right_n),
    }


def evaluate_split(payload_mass_kg: float, eccentricity_mm: float, mu_left: float, mu_right: float, case_id: str) -> dict:
    supports = support_reactions(payload_mass_kg, eccentricity_mm)
    left_t = screw_thread_torque(supports["left_vertical_reaction_N"], mu_left)
    right_t = screw_thread_torque(supports["right_vertical_reaction_N"], mu_right)
    total = left_t + right_t
    left_share = left_t / total
    right_share = right_t / total
    return {
        "case_id": case_id, "payload_mass_kg": payload_mass_kg,
        "eccentricity_mm_positive_to_right": eccentricity_mm,
        "eccentricity_over_support_span_percent": eccentricity_mm / SUPPORT_SPAN_MM * 100.0,
        "eccentricity_over_tire_half_width_percent": eccentricity_mm / (TIRE_WIDTH_MM / 2.0) * 100.0,
        "left_thread_friction_coefficient": mu_left, "right_thread_friction_coefficient": mu_right,
        **supports,
        "left_screw_thread_torque_Nm": left_t, "right_screw_thread_torque_Nm": right_t,
        "total_pair_screw_torque_Nm": total,
        "left_screw_torque_share": left_share, "right_screw_torque_share": right_share,
        "left_to_right_screw_torque_ratio": left_t / right_t if right_t else math.inf,
        "left_crossshaft_output_branch_torque_Nm": left_t / (LATERAL_BEVEL_RATIO * PER_MESH_EFFICIENCY),
        "right_crossshaft_output_branch_torque_Nm": right_t / (LATERAL_BEVEL_RATIO * PER_MESH_EFFICIENCY),
        "equal_share_assumption_valid_for_this_case": abs(left_share - 0.5) <= 0.01,
    }


def read_dynamic_reference(path: Path) -> dict:
    summary = json.loads(path.read_text(encoding="utf-8"))
    results = summary["results"]
    return {
        "mean_dynamic_ideal_thread_torque_each_Nm": results["mean_ideal_thread_load_reaction_torque_each_Nm"],
        "dynamic_thread_friction_multiplier": results["thread_friction_torque_multiplier"],
        "mean_dynamic_friction_corrected_torque_each_Nm": results["mean_thread_friction_corrected_load_torque_each_Nm"],
        "analytical_static_thread_torque_each_Nm": results["analytical_static_thread_torque_each_screw_Nm"],
    }


def measured_symmetry(path: Path) -> dict:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    lift = [row for row in rows if row["phase"] == "SCREW_LIFT"]
    differences = []
    for row in lift:
        left = abs(float(row["screw_left_thread_reaction_torque_Nm"]))
        right = abs(float(row["screw_right_thread_reaction_torque_Nm"]))
        total = left + right
        if total > 1e-8:
            differences.append(abs(left - right) / total)
    return {
        "samples_in_screw_lift": len(lift),
        "maximum_left_right_ideal_thread_torque_imbalance_percent": max(differences, default=0.0) * 100.0,
        "model_symmetry_note": "the legacy v3 model uses two separately position-controlled screws with identical geometry and identical reference commands; it is not a mechanical common-shaft torque-sharing model",
    }


def build() -> dict:
    eccentricity_rows = []
    for payload in PAYLOAD_CASES_KG.values():
        for magnitude in ECCENTRICITIES_MM:
            signs = (0.0,) if magnitude == 0 else (-magnitude, magnitude)
            for eccentricity in signs:
                eccentricity_rows.append(evaluate_split(payload, eccentricity, 0.12, 0.12, "eccentricity_equal_friction"))

    friction_rows = []
    friction_cases = [
        (0.0, 0.12, 0.12), (0.0, 0.09, 0.15), (0.0, 0.15, 0.09),
        (0.0, 0.08, 0.16), (0.0, 0.16, 0.08),
        (28.0, 0.09, 0.15), (28.0, 0.15, 0.09),
        (-28.0, 0.15, 0.09), (-28.0, 0.09, 0.15),
    ]
    for payload in PAYLOAD_CASES_KG.values():
        for index, (eccentricity, mu_left, mu_right) in enumerate(friction_cases):
            friction_rows.append(evaluate_split(payload, eccentricity, mu_left, mu_right, f"friction_scatter_{index:02d}"))

    gear_rows = []
    for payload in PAYLOAD_CASES_KG.values():
        for item in GEAR_SPLIT_CASES:
            gear_rows.append({
                **item,
                **evaluate_split(payload, item["eccentricity_mm"], item["mu_left"], item["mu_right"], item["case_id"]),
                "label": item["label"],
            })

    reference = {
        "420kg_mujoco_symmetry": read_dynamic_reference(REFERENCE_420),
        "720kg_mujoco_symmetry": read_dynamic_reference(REFERENCE_720),
        "420kg_recorded_symmetry": measured_symmetry(CSV_420),
        "720kg_recorded_symmetry": measured_symmetry(CSV_720),
    }
    baseline_420 = evaluate_split(420.0, 0.0, 0.12, 0.12, "baseline")
    baseline_720 = evaluate_split(720.0, 0.0, 0.12, 0.12, "baseline")
    validation = {
        "420kg_static_torque_model_difference_percent_vs_existing_analytical_static": (baseline_420["left_screw_thread_torque_Nm"] / reference["420kg_mujoco_symmetry"]["analytical_static_thread_torque_each_Nm"] - 1.0) * 100.0,
        "720kg_static_torque_model_difference_percent_vs_existing_analytical_static": (baseline_720["left_screw_thread_torque_Nm"] / reference["720kg_mujoco_symmetry"]["analytical_static_thread_torque_each_Nm"] - 1.0) * 100.0,
        "420kg_static_baseline_screw_torque_Nm": baseline_420["left_screw_thread_torque_Nm"],
        "720kg_static_baseline_screw_torque_Nm": baseline_720["left_screw_thread_torque_Nm"],
    }
    return {
        "study": "tr24x5_twin_screw_loadshare_v1",
        "status": "REDUCED_STATIC_LOAD_ECCENTRICITY_AND_THREAD_FRICTION_SENSITIVITY_NOT_MEASURED_LOAD_SHARING",
        "geometry": {
            "left_support_y_mm": SUPPORT_Y_MM[0], "right_support_y_mm": SUPPORT_Y_MM[1],
            "support_span_mm": SUPPORT_SPAN_MM, "tire_width_mm": TIRE_WIDTH_MM,
            "tire_half_width_mm": TIRE_WIDTH_MM / 2.0, "eccentricity_sweep_mm": ECCENTRICITIES_MM,
            "centered_mechanism_mass_kg_included_equally": MECHANISM_MASS_KG,
        },
        "mechanism_assumptions": {
            "wedge_angle_deg": WEDGE_ANGLE_DEG, "screw_lead_mm": SCREW_LEAD_MM,
            "screw_mean_diameter_mm": SCREW_MEAN_DIAMETER_MM,
            "thread_half_angle_deg": THREAD_HALF_ANGLE_DEG,
            "reference_thread_friction_coefficient": REFERENCE_THREAD_MU,
            "thread_friction_sensitivity_values": THREAD_MU_VALUES,
            "lateral_bevel_ratio": LATERAL_BEVEL_RATIO,
            "per_mesh_efficiency_assumption": PER_MESH_EFFICIENCY,
            "load_path": "vertical eccentric payload -> two wedge/follower support reactions -> horizontal wedge force by tan(8deg) assuming rolling follower/no sliding ramp friction -> TR24x5 thread torque using the standard raising-torque relation",
        },
        "equations": {
            "support_reactions": "R_left = g*m_payload*(0.5 - e/b) + g*m_mechanism/2; R_right = g*m_payload*(0.5 + e/b) + g*m_mechanism/2",
            "wedge_horizontal_force": "F_h = R_vertical*tan(8deg)",
            "thread_lead_angle": "lambda = atan(lead/(pi*dm))",
            "thread_friction_angle": "phi = atan(mu_thread/cos(thread_half_angle))",
            "screw_torque": "T = F_h*(dm/2)*tan(lambda + phi)",
            "torque_share": "s_i = T_i/(T_left + T_right)",
        },
        "dynamic_model_reference": reference,
        "baseline_validation": validation,
        "eccentricity_sweep": eccentricity_rows,
        "thread_friction_scatter_sweep": friction_rows,
        "selected_gear_load_split_cases": gear_rows,
        "limitations": [
            "This is a statics-based two-support free-body bound, not a flexible carriage/frame model or an observed test.",
            "The two idealized load supports are placed at y=±140 mm from the V3 wedge/follower geometry; both are assumed to remain in compression.",
            "Payload eccentricity e is the vertical-load resultant offset from the support-span midpoint. The sweep up to 97.5 mm is an envelope bounded by the 195 mm tire width, not a statement that such an offset occurs on the vehicle.",
            "The 17.1 kg carriage/roller/follower mass from the legacy analytical static check is assumed centered and split equally between supports.",
            "The wedge/follower interface is treated as rolling and the horizontal wedge force is calculated with tan(8deg); sliding friction, guide frictionloss, contact compliance and contact losses are not added to this static torque equation.",
            "Thread friction coefficients 0.08-0.16 are sensitivity values around the existing assumed 0.12; no lubricated thread friction has been measured.",
            "The existing MuJoCo V3 model independently position-controls both screws with equal references; it has no common physical shaft, no compliance and no imposed eccentric vertical load. Its exact 50/50 output cannot validate the real load split.",
            "The integrated cross-shaft bevel model assumes equal left/right ratio and mesh efficiency; unequal tooth contact, backlash and manufacturing errors are not included.",
            "The bevel gears in CAD remain toothless pitch-cone envelopes. This static split model does not provide actual tooth contact loads or a measured transmission ratio under load.",
            "The bearing and shaft checks that consume these shares remain screening calculations, not ISO bearing life or 3D structural validation.",
        ],
    }


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_twin_screw_loadshare_v1.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, key in (
        ("eccentricity_load_share_sweep_v1.csv", "eccentricity_sweep"),
        ("thread_friction_scatter_sweep_v1.csv", "thread_friction_scatter_sweep"),
        ("selected_gear_load_split_cases_v1.csv", "selected_gear_load_split_cases"),
    ):
        rows = data[key]
        with (OUT / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    result = build()
    write_outputs(result)
    for row in result["selected_gear_load_split_cases"]:
        if row["payload_mass_kg"] == 420.0:
            print(row["case_id"], f"L/R={row['left_screw_torque_share']:.1%}/{row['right_screw_torque_share']:.1%}",
                  f"T={row['left_screw_thread_torque_Nm']:.3f}/{row['right_screw_thread_torque_Nm']:.3f} Nm")