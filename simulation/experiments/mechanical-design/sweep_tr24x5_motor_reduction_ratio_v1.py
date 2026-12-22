#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare motor speed/torque envelopes across distinct TR24x5 load cases."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MOTOR_420 = ROOT / "simulation/results/motor_gearbox_sizing_v1.json"
MOTOR_720 = ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.json"
MECHANISM = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
OUT = ROOT / "simulation/results/tr24x5_motor_reduction_ratio_v1"
OUT.mkdir(parents=True, exist_ok=True)
RATIOS = (1.0, 1.5, 2.0, 2.2, 2.342, 2.5, 3.0, 4.0, 5.0, 8.0, 10.0, 20.0)
EFFICIENCY = 0.85
REFERENCE_POWER_W = 500.0
REFERENCE_SPEED_RPM = 1500.0


def motor_nominal_torque_nm(power_w: float, speed_rpm: float) -> float:
    if power_w <= 0 or speed_rpm <= 0:
        raise ValueError("rated power and speed must be positive")
    return power_w / (speed_rpm * 2.0 * math.pi / 60.0)


def build() -> dict:
    m420 = json.loads(MOTOR_420.read_text(encoding="utf-8"))
    m720 = json.loads(MOTOR_720.read_text(encoding="utf-8"))
    mechanism = json.loads(MECHANISM.read_text(encoding="utf-8"))

    screw_mean_rpm = float(m420["kinematics"]["screw_mean_speed_rpm"])
    screw_peak_rpm = float(m420["kinematics"]["screw_peak_speed_rpm"])
    omega_peak = screw_peak_rpm * 2.0 * math.pi / 60.0
    ref_torque = motor_nominal_torque_nm(REFERENCE_POWER_W, REFERENCE_SPEED_RPM)
    legacy_pair = float(mechanism["wedge_actuator"]["two_wedge_screw_torque_Nm"])
    design_720 = float(m720["load_only_design_case"]["design_output_torque_pair_Nm_after_service_factor"])
    damping_002 = next(
        row for row in m720["uncalibrated_damping_sensitivity"]["rows"]
        if math.isclose(float(row["assumed_screw_damping_Nm_s_rad"]), 0.02)
    )
    damping_002_pair = float(damping_002["design_output_torque_pair_Nm_after_service_factor"])
    cases = [
        {
            "case_id": "mujoco_420kg_sf2",
            "name": "MuJoCo 420 kg/roue — SF 2 inclus",
            "pair_output_torque_Nm": float(m420["load_only_case"]["design_output_torque_Nm_pair_after_service_factor"]),
            "service_factor_status": "service factor 2 already included in reported pair torque",
            "source": str(MOTOR_420.relative_to(ROOT)),
            "comparability": "simulation nominal load case; not the 720 kg design-front sensitivity",
        },
        {
            "case_id": "mujoco_720kg_sf2",
            "name": "MuJoCo 720 kg/roue — SF 2 inclus",
            "pair_output_torque_Nm": design_720,
            "service_factor_status": "service factor 2 already included in reported pair torque",
            "source": str(MOTOR_720.relative_to(ROOT)),
            "comparability": "single rigid wheel-corner design-load sensitivity; not a measured vehicle load",
        },
        {
            "case_id": "mujoco_720kg_damping002_sf2",
            "name": "MuJoCo 720 kg + damping 0,02 — SF 2 inclus",
            "pair_output_torque_Nm": damping_002_pair,
            "service_factor_status": "service factor 2 already included in reported pair torque",
            "source": str(MOTOR_720.relative_to(ROOT)),
            "comparability": "uncalibrated MJCF damping sensitivity; not a measured loss or design input",
        },
        {
            "case_id": "analytical_worst_arm_pair_no_motor_sf",
            "name": "Analytique bras à 60 % sur les deux vis — sans SF moteur additionnel",
            "pair_output_torque_Nm": legacy_pair,
            "service_factor_status": "wedge actuator factor 1,25 is in the analytical model; no additional motor service factor applied here",
            "source": str(MECHANISM.relative_to(ROOT)),
            "comparability": "conservative analytical envelope, friction and worst-arm load; not the same friction model as MuJoCo",
        },
    ]

    rows = []
    for case in cases:
        output_torque = float(case["pair_output_torque_Nm"])
        motor_peak_power = output_torque * omega_peak / EFFICIENCY
        for ratio in RATIOS:
            motor_mean = screw_mean_rpm * ratio
            motor_peak = screw_peak_rpm * ratio
            motor_torque = output_torque / (ratio * EFFICIENCY)
            speed_ok = motor_peak <= REFERENCE_SPEED_RPM + 1e-9
            rows.append({
                "case_id": case["case_id"],
                "case_name": case["name"],
                "reduction_ratio": ratio,
                "motor_mean_speed_rpm": motor_mean,
                "motor_peak_speed_rpm": motor_peak,
                "motor_required_peak_torque_Nm": motor_torque,
                "motor_peak_power_W": motor_peak_power,
                "reference_500W_1500rpm_speed_ok": speed_ok,
                "reference_motor_nominal_torque_Nm": ref_torque,
                "reference_motor_torque_margin_percent_if_speed_ok": (ref_torque / motor_torque - 1.0) * 100.0 if speed_ok else None,
                "reference_motor_power_margin_percent": (REFERENCE_POWER_W / motor_peak_power - 1.0) * 100.0,
            })

    ratio_for_nominal_peak = REFERENCE_SPEED_RPM / screw_peak_rpm
    ratio_for_nominal_mean = REFERENCE_SPEED_RPM / screw_mean_rpm
    ratio2_rows = [row for row in rows if row["reduction_ratio"] == 2.0]
    data = {
        "study": "tr24x5_motor_reduction_ratio_v1",
        "status": "RATIO_AND_MOTOR_ENVELOPE_SENSITIVITY_NOT_MOTOR_OR_REDUCER_SELECTION",
        "reference": {
            "screw_mean_speed_rpm": screw_mean_rpm,
            "screw_peak_speed_rpm": screw_peak_rpm,
            "screw_peak_angular_speed_rad_s": omega_peak,
            "assumed_combined_transmission_efficiency": EFFICIENCY,
            "reference_motor_power_W": REFERENCE_POWER_W,
            "reference_motor_speed_rpm": REFERENCE_SPEED_RPM,
            "reference_motor_nominal_torque_Nm": ref_torque,
            "ratio_to_place_motor_at_1500rpm_at_screw_peak": ratio_for_nominal_peak,
            "ratio_to_place_motor_at_1500rpm_at_screw_mean": ratio_for_nominal_mean,
            "ratios_swept": list(RATIOS),
        },
        "load_cases": cases,
        "ratio_sweep": rows,
        "ratio_2_to_1_comparison": ratio2_rows,
        "interpretation": [
            "The reduction ratio exchanges motor speed and motor torque; for a fixed screw-side torque and efficiency it does not change required peak mechanical power.",
            "A 2:1 ratio keeps the 8 s trajectory peak at about 1281 rpm, below the 1500 rpm reference motor speed.",
            "Ratios above about 2.342 place the motor above 1500 rpm at the screw speed peak; the reference motor torque margin is not extrapolated above rated speed because no torque-speed curve is available.",
            "The 420 kg MuJoCo case, 720 kg MuJoCo sensitivity, uncalibrated damping case and analytical worst-arm case are separate model envelopes and must not be blended into one nominal load.",
            "The analytical pair torque of 6.846 Nm has the actuator allowance already included but no extra motor service factor applied in this comparison; the two MuJoCo design torques already include service factor 2.",
        ],
        "limitations": [
            "Transmission efficiency 85% is a preliminary assumption, not a measured value; actual bevel, right-angle, reducer, belt and bearing losses are unknown.",
            "The 500 W / 1500 rpm motor is only a reference class; no commercial motor curve, peak overload, current, thermal cycle, inertia or brake data are checked.",
            "No motor rotor, gearbox, belt, coupling or common-shaft inertia is included.",
            "The 1:1 straight-bevel stages in the current CAD are architectural placeholders; the total reduction stage and tooth counts are not selected.",
            "The damping 0.02 case is an uncalibrated numerical sensitivity, not a measured friction loss.",
            "The 720 kg load scenario remains based on historical vehicle-mass/front-axle/dynamic-factor assumptions and a single rigid wheel-corner model.",
            "No supplier selection, thermal validation, safety brake, physical prototype or real vehicle lift is validated by this analysis.",
        ],
        "source_files": {
            "mujoco_420kg_motor_envelope": str(MOTOR_420.relative_to(ROOT)),
            "mujoco_720kg_motor_envelope": str(MOTOR_720.relative_to(ROOT)),
            "analytical_worst_arm_torque": str(MECHANISM.relative_to(ROOT)),
        },
    }
    return data


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_motor_reduction_ratio_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (OUT / "motor_ratio_sweep.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(data["ratio_sweep"][0]))
        writer.writeheader(); writer.writerows(data["ratio_sweep"])


def main() -> None:
    data = build()
    write_outputs(data)
    brief = []
    for case in data["load_cases"]:
        row = next(x for x in data["ratio_sweep"] if x["case_id"] == case["case_id"] and x["reduction_ratio"] == 2.0)
        brief.append({
            "case": case["case_id"],
            "pair_output_torque_Nm": case["pair_output_torque_Nm"],
            "motor_peak_torque_at_2_to_1_Nm": row["motor_required_peak_torque_Nm"],
            "motor_peak_power_W": row["motor_peak_power_W"],
            "500W_torque_margin_percent": row["reference_motor_torque_margin_percent_if_speed_ok"],
            "500W_power_margin_percent": row["reference_motor_power_margin_percent"],
            "motor_peak_speed_rpm": row["motor_peak_speed_rpm"],
        })
    print(json.dumps({
        "reference": data["reference"],
        "at_2_to_1": brief,
        "outputs": str(OUT),
    }, indent=2))


if __name__ == "__main__":
    main()
