#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Interpolate NU202 minimum-load screening thresholds from discrete V2 cases.

This is a post-processor only: it does not rerun the signed gear/shaft model.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/results/tr24x5_loadshare_floating_bearing_candidates_v2/tr24x5_loadshare_floating_bearing_candidates_v2.json"
OUT = ROOT / "simulation/results/tr24x5_nu202_eccentricity_threshold_v1"

POINTS = {
    "mujoco_420kg_sf2": {
        "right": [
            (0.0, "balanced_centered_mu12"),
            (28.0, "right_loaded_28mm_mu12"),
            (56.0, "right_loaded_56mm_mu12"),
            (84.0, "right_loaded_84mm_mu12"),
        ],
        "left": [
            (0.0, "balanced_centered_mu12"),
            (28.0, "left_loaded_28mm_mu12"),
            (56.0, "left_loaded_56mm_mu12"),
        ],
    },
    "mujoco_720kg_sf2": {
        "right": [
            (0.0, "balanced_centered_mu12"),
            (28.0, "right_loaded_28mm_mu12"),
            (56.0, "right_loaded_56mm_mu12"),
            (84.0, "right_loaded_84mm_mu12"),
        ],
        "left": [
            (0.0, "balanced_centered_mu12"),
            (28.0, "left_loaded_28mm_mu12"),
            (56.0, "left_loaded_56mm_mu12"),
        ],
    },
}

FRICTION_SENSITIVITY_CASES = (
    "centered_mu09_mu15",
    "centered_mu08_mu16",
    "right_loaded_high_mu",
    "right_loaded_low_mu",
)


def interpolate_crossing(points: list[tuple[float, float]], threshold: float = 1.0) -> float | None:
    """Return the first linearly interpolated x where y crosses threshold."""
    ordered = sorted(points)
    for (x0, y0), (x1, y1) in zip(ordered, ordered[1:]):
        if y0 == threshold:
            return x0
        if (y0 - threshold) * (y1 - threshold) <= 0 and y1 != y0:
            return x0 + (threshold - y0) * (x1 - x0) / (y1 - y0)
    if ordered and ordered[-1][1] == threshold:
        return ordered[-1][0]
    return None


def build() -> dict:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    summary = source["load_case_summary"]
    index = {(r["case_id"], r["load_share_case_id"]): r for r in summary}

    threshold_rows = []
    for case_id, sides in POINTS.items():
        payload = 420.0 if "420kg" in case_id else 720.0
        for side, cases in sides.items():
            points = []
            for eccentricity, split_id in cases:
                row = index[(case_id, split_id)]
                points.append({
                    "eccentricity_mm": eccentricity,
                    "load_share_case_id": split_id,
                    "nu202_minimum_load_ratio": row["SKF_NU_202_ECP_worst_load_ratio"],
                    "minimum_outer_reaction_N": row["worst_outer_reaction_N"],
                })
            xy = [(p["eccentricity_mm"], p["nu202_minimum_load_ratio"]) for p in points]
            crossing = interpolate_crossing(xy)
            threshold_rows.append({
                "case_id": case_id,
                "payload_reference_kg": payload,
                "loaded_side": side,
                "mu_left": 0.12,
                "mu_right": 0.12,
                "interpolated_eccentricity_at_ratio_1_mm": crossing,
                "largest_evaluated_eccentricity_mm": max(x for x, _ in xy),
                "ratio_at_largest_evaluated_eccentricity": xy[-1][1],
                "crossing_bracketed": crossing is not None,
                "evaluated_points": points,
                "interpretation": (
                    "Linear interpolation between discrete signed-beam screening points; not a validated limit."
                    if crossing is not None else
                    "The ratio remains at or above 1 through the largest evaluated offset; the crossing is not bracketed."
                ),
            })

    friction_rows = []
    case_name = "mujoco_420kg_sf2"
    for split_id in FRICTION_SENSITIVITY_CASES:
        row = index[(case_name, split_id)]
        friction_rows.append({
            "case_id": case_name,
            "load_share_case_id": split_id,
            "load_eccentricity_mm": row["load_eccentricity_mm"],
            "mu_left": row["left_thread_friction_coefficient"],
            "mu_right": row["right_thread_friction_coefficient"],
            "left_torque_share": row["left_torque_share"],
            "right_torque_share": row["right_torque_share"],
            "minimum_outer_reaction_N": row["worst_outer_reaction_N"],
            "nu202_minimum_load_ratio": row["SKF_NU_202_ECP_worst_load_ratio"],
            "nu202_meets_minimum_load": row["SKF_NU_202_ECP_worst_load_ratio"] >= 1.0,
        })

    return {
        "study": "tr24x5_nu202_eccentricity_threshold_v1",
        "status": "INTERPOLATED_SCREENING_ESTIMATES_NOT_VALIDATED_LIMITS",
        "source": str(SOURCE.relative_to(ROOT)),
        "bearing": "SKF_NU_202_ECP",
        "speed_rpm": source["speed_rpm"],
        "threshold_rows": threshold_rows,
        "thread_friction_sensitivity": friction_rows,
        "method": (
            "Linear interpolation of the minimum-load ratio P_r,min/P_min between adjacent discrete "
            "eccentricity cases from the V2 signed gear/shaft screen, with nominal equal thread friction mu=0.12."
        ),
        "limitations": [
            "This post-processor does not rerun the gear/shaft beam model at intermediate eccentricities.",
            "Interpolated crossings are estimates between discrete cases, not validated safe operating limits.",
            "The two-support rigid-body model, payload eccentricity and thread friction are assumptions, not measurements.",
            "The left-loaded 720 kg sweep is only evaluated through 56 mm; no crossing is inferred beyond that point.",
            "Friction scatter can change pass/fail at the same nominal 28 mm offset; thresholds cannot be generalized across friction values.",
            "A minimum-load pass is not bearing selection and does not replace ISO 281 life, ISO 76 static safety, lubrication, fit, thermal or fatigue checks.",
        ],
    }


def write_outputs(data: dict) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tr24x5_nu202_eccentricity_threshold_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    for filename, key in (
        ("nu202_eccentricity_threshold_estimates_v1.csv", "threshold_rows"),
        ("nu202_thread_friction_sensitivity_v1.csv", "thread_friction_sensitivity"),
    ):
        rows = data[key]
        flattened = []
        for row in rows:
            copy = {k: v for k, v in row.items() if k != "evaluated_points"}
            if "evaluated_points" in row:
                copy["evaluated_points"] = ";".join(
                    f'{p["eccentricity_mm"]:.0f}mm:{p["nu202_minimum_load_ratio"]:.4f}'
                    for p in row["evaluated_points"]
                )
            flattened.append(copy)
        with (OUT / filename).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(flattened[0]))
            writer.writeheader()
            writer.writerows(flattened)


if __name__ == "__main__":
    result = build()
    write_outputs(result)
    for row in result["threshold_rows"]:
        value = row["interpolated_eccentricity_at_ratio_1_mm"]
        print(row["case_id"], row["loaded_side"], "threshold_mm", round(value, 2) if value is not None else "not bracketed")
