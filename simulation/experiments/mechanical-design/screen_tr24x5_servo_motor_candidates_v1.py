#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen published 48 V servo motor/drive candidates against TR24x5 model envelopes."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_servo_motor_candidate_screen_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_servo_motor_candidate_screen_v1"
OUT_JSON = OUT_DIR / "tr24x5_servo_motor_candidate_screen_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_servo_motor_candidate_ratio_screen_v1.csv"

def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    basis = data["historical_model_basis"]
    screw_speed = float(basis["screw_peak_speed_rpm"])
    efficiency = float(basis["combined_transmission_efficiency"])
    if not 0 < efficiency <= 1:
        raise ValueError("Combined transmission efficiency must be within (0, 1].")
    rows = []
    for motor in data["motor_candidates"]:
        for ratio in basis["reduction_ratios_to_screen"]:
            motor_speed = screw_speed * float(ratio)
            for case in basis["load_cases"]:
                pair_torque = float(case["pair_screw_torque_Nm"])
                motor_torque = pair_torque / (float(ratio) * efficiency)
                motor_power = pair_torque * (2 * math.pi * screw_speed / 60) / efficiency
                rated_torque = float(motor["rated_continuous_torque_Nm"])
                peak_torque = float(motor["peak_torque_Nm"])
                max_speed = float(motor["maximum_mechanical_speed_rpm"])
                rated_speed = float(motor["rated_speed_rpm"])
                peak_curve_end = (
                    motor.get("torque_curve_48V", {}).get("peak_torque_plateau_endpoint_approx_rpm")
                )
                if motor_speed > max_speed:
                    speed_status = "ABOVE_MAXIMUM_MECHANICAL_SPEED"
                elif motor_speed > rated_speed:
                    speed_status = "ABOVE_RATED_SPEED_WITHIN_MAXIMUM_ONLY"
                else:
                    speed_status = "WITHIN_RATED_SPEED"
                if motor_torque <= rated_torque:
                    torque_status = "WITHIN_RATED_CONTINUOUS_TORQUE_SCREEN"
                elif motor_torque <= peak_torque:
                    torque_status = "PEAK_TORQUE_REGION_DURATION_UNVERIFIED"
                else:
                    torque_status = "ABOVE_PUBLISHED_PEAK_TORQUE"
                if peak_curve_end is not None and motor_speed > peak_curve_end and torque_status.startswith("PEAK_"):
                    torque_status = "PEAK_CURVE_AND_DURATION_REVIEW_REQUIRED"
                rows.append({
                    "motor_id": motor["id"],
                    "motor_model": motor["model"],
                    "load_case_id": case["id"],
                    "ratio_motor_to_screw": float(ratio),
                    "screw_peak_speed_rpm": screw_speed,
                    "motor_peak_speed_rpm": motor_speed,
                    "pair_screw_torque_Nm": pair_torque,
                    "assumed_efficiency": efficiency,
                    "required_motor_torque_Nm": motor_torque,
                    "required_motor_power_W": motor_power,
                    "rated_continuous_torque_Nm": rated_torque,
                    "peak_torque_Nm": peak_torque,
                    "continuous_torque_headroom_percent": 100 * (rated_torque - motor_torque) / rated_torque,
                    "speed_status": speed_status,
                    "torque_status": torque_status,
                    "service_factor_already_included": case["service_factor_already_included"],
                    "case_classification": case["classification"],
                })
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    # Store derived rows plus an explicit top-level non-selection statement.
    result = {
        "schema": "tr24x5_servo_motor_candidate_screen_result_v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "status": "DOCUMENTARY_CANDIDATE_SCREEN_ONLY_NO_SELECTION",
        "motor_count": len(data["motor_candidates"]),
        "drive_count": len(data["drive_candidates"]),
        "ratio_count": len(basis["reduction_ratios_to_screen"]),
        "load_case_count": len(basis["load_cases"]),
        "screen_row_count": len(rows),
        "motor_candidate_summary": [],
        "ratio_screen": rows,
        "decision_gates": data["decision_gates"],
        "limitations": data["limitations"],
        "outputs": {
            "csv": str(OUT_CSV.relative_to(ROOT)),
            "json": str(OUT_JSON.relative_to(ROOT))
        }
    }
    for motor in data["motor_candidates"]:
        motor_rows = [row for row in rows if row["motor_id"] == motor["id"]]
        design_rows = [
            row for row in motor_rows
            if row["load_case_id"] == "mujoco_720kg_sf2"
        ]
        result["motor_candidate_summary"].append({
            "motor_id": motor["id"],
            "model": motor["model"],
            "rated_power_W": motor["rated_power_W"],
            "rated_continuous_torque_Nm": motor["rated_continuous_torque_Nm"],
            "peak_torque_Nm": motor["peak_torque_Nm"],
            "720kg_case_ratios_within_continuous_torque_and_rated_speed": [
                row["ratio_motor_to_screw"] for row in design_rows
                if row["torque_status"] == "WITHIN_RATED_CONTINUOUS_TORQUE_SCREEN"
                and row["speed_status"] == "WITHIN_RATED_SPEED"
            ],
            "summary_status": "CANDIDATE_ONLY_NOT_SELECTED"
        })
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['status']}: {result['motor_count']} motors, {result['drive_count']} drives, "
        f"{result['screen_row_count']} case/range rows"
    )
    for item in result["motor_candidate_summary"]:
        print(item["model"], "720kg continuous ratios:",
              item["720kg_case_ratios_within_continuous_torque_and_rated_speed"])
    return result

if __name__ == "__main__":
    build()
