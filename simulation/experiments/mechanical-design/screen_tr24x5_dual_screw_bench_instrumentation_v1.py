#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Size preliminary sensor ranges for a synchronized TR24x5 dual-screw bench.

The envelope is calculated from the existing two-support static load-share model
at every 0.5 mm eccentricity point for 420/720 kg and seven selected friction
pairs. Outputs are metrology requirements only, not a structural design release.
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
LOADSHARE_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_twin_screw_loadshare_v1.py"
LOADSHARE_DATA = ROOT / "simulation/results/tr24x5_twin_screw_loadshare_v1/tr24x5_twin_screw_loadshare_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PAYLOAD_CASES_KG = (420.0, 720.0)
FRICTION_PAIRS = ((0.08, 0.08), (0.08, 0.16), (0.09, 0.15), (0.12, 0.12),
                  (0.15, 0.09), (0.16, 0.08), (0.16, 0.16))
ECCENTRICITY_STEP_MM = 0.5
TIRE_HALF_WIDTH_MM = 97.5

# Candidate instrument full scales, selected only after the calculated envelope.
SUPPORT_LOAD_CELL_FS_N = 10_000.0
ACTUATOR_REFERENCE_CELL_FS_N = 10_000.0
SCREW_TORQUE_TRANSDUCER_FS_NM = 5.0  # bidirectional ±5 N·m
SCREW_SPEED_RANGE_RPM = 1_000.0      # bidirectional ±1,000 rpm
RAM_ECCENTRICITY_RANGE_MM = 120.0    # at least ±120 mm
DAQ_ANALOG_SAMPLE_RATE_HZ = 1_000.0


def import_loadshare():
    spec = importlib.util.spec_from_file_location("tr24x5_loadshare_for_bench_sizing", LOADSHARE_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load load-share model at {LOADSHARE_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build() -> dict[str, Any]:
    model = import_loadshare()
    preserved = json.loads(LOADSHARE_DATA.read_text(encoding="utf-8"))
    if preserved.get("study") != "tr24x5_twin_screw_loadshare_v1":
        raise ValueError("Unexpected preserved twin-screw load-share input study")
    if preserved.get("status") != "REDUCED_STATIC_LOAD_ECCENTRICITY_AND_THREAD_FRICTION_SENSITIVITY_NOT_MEASURED_LOAD_SHARING":
        raise ValueError("Preserved load-share source is not in the expected sensitivity-only state")
    points: list[dict[str, Any]] = []
    count = int(round(2 * TIRE_HALF_WIDTH_MM / ECCENTRICITY_STEP_MM)) + 1
    eccentricities = [round(-TIRE_HALF_WIDTH_MM + i * ECCENTRICITY_STEP_MM, 6) for i in range(count)]
    for mass in PAYLOAD_CASES_KG:
        for eccentricity in eccentricities:
            for mu_left, mu_right in FRICTION_PAIRS:
                row = model.evaluate_split(
                    payload_mass_kg=mass,
                    eccentricity_mm=eccentricity,
                    mu_left=mu_left,
                    mu_right=mu_right,
                    case_id=f"bench_{mass:g}kg_e{eccentricity:+.1f}_mu{mu_left:.2f}_{mu_right:.2f}",
                )
                points.append({
                    "payload_mass_kg": mass,
                    "eccentricity_mm": eccentricity,
                    "mu_left": mu_left,
                    "mu_right": mu_right,
                    "left_support_reaction_N": row["left_vertical_reaction_N"],
                    "right_support_reaction_N": row["right_vertical_reaction_N"],
                    "total_support_reaction_N": row["total_supported_vertical_load_N"],
                    "left_screw_torque_Nm": row["left_screw_thread_torque_Nm"],
                    "right_screw_torque_Nm": row["right_screw_thread_torque_Nm"],
                    "total_screw_torque_Nm": row["total_pair_screw_torque_Nm"],
                    "left_torque_share": row["left_screw_torque_share"],
                    "right_torque_share": row["right_screw_torque_share"],
                })

    def extreme(field: str, mode: str) -> dict[str, Any]:
        return (max if mode == "max" else min)(points, key=lambda row: row[field])

    max_left = extreme("left_support_reaction_N", "max")
    max_right = extreme("right_support_reaction_N", "max")
    min_single_reaction = min(
        [(row["left_support_reaction_N"], "left", row) for row in points]
        + [(row["right_support_reaction_N"], "right", row) for row in points],
        key=lambda item: item[0],
    )
    min_single_torque = min(
        [(row["left_screw_torque_Nm"], "left", row) for row in points]
        + [(row["right_screw_torque_Nm"], "right", row) for row in points],
        key=lambda item: item[0],
    )
    max_single_torque = max(
        [(row["left_screw_torque_Nm"], "left", row) for row in points]
        + [(row["right_screw_torque_Nm"], "right", row) for row in points],
        key=lambda item: item[0],
    )
    max_total_torque = extreme("total_screw_torque_Nm", "max")
    max_total_support = extreme("total_support_reaction_N", "max")
    max_moment_case = max(
        points,
        key=lambda row: row["payload_mass_kg"] * model.GRAVITY_M_S2 * abs(row["eccentricity_mm"]) / 1000.0,
    )
    max_actuator_force_n = max(m * model.GRAVITY_M_S2 for m in PAYLOAD_CASES_KG)
    max_speed_reference = 640.38  # V3 peak screw speed in the prior motor/load studies.

    loadcell_util = max(max_left["left_support_reaction_N"], max_right["right_support_reaction_N"]) / SUPPORT_LOAD_CELL_FS_N
    totalcell_util = max_total_support["total_support_reaction_N"] / ACTUATOR_REFERENCE_CELL_FS_N
    torque_util = max_single_torque[0] / SCREW_TORQUE_TRANSDUCER_FS_NM
    speed_util = max_speed_reference / SCREW_SPEED_RANGE_RPM

    sensor_schedule = [
        {
            "id": "LC-L", "quantity": "left vertical support reaction", "channels": 1,
            "technology": "compression load cell, strain-gauge bridge", "range": "0 to 10 kN",
            "candidate_full_scale_N": SUPPORT_LOAD_CELL_FS_N, "calculated_peak_N": max_left["left_support_reaction_N"],
            "full_scale_utilization_percent": 100 * loadcell_util,
            "metrology_target": "combined expanded uncertainty target ≤1.0% of reading over the calculated working range; supplier accuracy and assembled calibration to be documented",
            "mounting": "coaxial compression stack with spherical load introduction; prevent side load and bending moment",
        },
        {
            "id": "LC-R", "quantity": "right vertical support reaction", "channels": 1,
            "technology": "compression load cell, strain-gauge bridge", "range": "0 to 10 kN",
            "candidate_full_scale_N": SUPPORT_LOAD_CELL_FS_N, "calculated_peak_N": max_right["right_support_reaction_N"],
            "full_scale_utilization_percent": 100 * loadcell_util,
            "metrology_target": "matched to LC-L; combined expanded uncertainty target ≤1.0% of reading over the calculated working range",
            "mounting": "coaxial compression stack with spherical load introduction; prevent side load and bending moment",
        },
        {
            "id": "LC-ACT", "quantity": "independent reference force at loading actuator", "channels": 1,
            "technology": "compression load cell in actuator load path", "range": "0 to 10 kN",
            "candidate_full_scale_N": ACTUATOR_REFERENCE_CELL_FS_N, "calculated_peak_N": max_actuator_force_n,
            "full_scale_utilization_percent": 100 * max_actuator_force_n / ACTUATOR_REFERENCE_CELL_FS_N,
            "metrology_target": "combined expanded uncertainty target ≤1.0% of reading; used for force-balance cross-check, not to replace both support cells",
            "mounting": "inline with the ram and spherical seat; tare the loading head and fixture mass separately",
        },
        {
            "id": "TC-L", "quantity": "left screw output torque", "channels": 1,
            "technology": "rotary inline torque transducer, bidirectional", "range": "−5 to +5 N·m",
            "candidate_full_scale_Nm": SCREW_TORQUE_TRANSDUCER_FS_NM, "calculated_peak_Nm": max_single_torque[0],
            "full_scale_utilization_percent": 100 * torque_util,
            "metrology_target": "accuracy target ≤0.05% FS, resolution ≤0.001 N·m, traceable calibration in both directions",
            "mounting": "on the screw output path after the lateral reduction, aligned coaxially; do not measure only motor-side torque",
        },
        {
            "id": "TC-R", "quantity": "right screw output torque", "channels": 1,
            "technology": "rotary inline torque transducer, bidirectional", "range": "−5 to +5 N·m",
            "candidate_full_scale_Nm": SCREW_TORQUE_TRANSDUCER_FS_NM, "calculated_peak_Nm": max_single_torque[0],
            "full_scale_utilization_percent": 100 * torque_util,
            "metrology_target": "matched to TC-L; accuracy target ≤0.05% FS, resolution ≤0.001 N·m, traceable calibration in both directions",
            "mounting": "on the screw output path after the lateral reduction, aligned coaxially",
        },
        {
            "id": "ENC-L/R", "quantity": "left/right screw speed and synchronization", "channels": 2,
            "technology": "incremental rotary encoders or validated sensor-integrated speed outputs", "range": "at least ±1,000 rpm",
            "candidate_full_scale_rpm": SCREW_SPEED_RANGE_RPM, "calculated_peak_rpm_reference": max_speed_reference,
            "full_scale_utilization_percent": 100 * speed_util,
            "metrology_target": "≥1,024 pulses/revolution per screw, direction sensing, hardware counter capture ≥100 kHz",
            "mounting": "directly referenced to each screw shaft, not motor command speed",
        },
        {
            "id": "POS-E", "quantity": "load application eccentricity", "channels": 1,
            "technology": "linear scale or calibrated position encoder on the ram carriage", "range": "at least −120 to +120 mm",
            "candidate_full_scale_mm": RAM_ECCENTRICITY_RANGE_MM,
            "calculated_working_range_mm": [-TIRE_HALF_WIDTH_MM, TIRE_HALF_WIDTH_MM],
            "metrology_target": "resolution ≤0.1 mm and verified zero at support midpoint",
            "mounting": "measure the actual force-line offset relative to the two support midpoints",
        },
        {
            "id": "POS-Z", "quantity": "wedge/carriage displacement", "channels": 1,
            "technology": "LVDT or linear encoder", "range": "0 to 50 mm minimum, subject to actual measured stroke",
            "metrology_target": "resolution ≤0.01 mm; measure the moving wedge/carriage itself, not only actuator travel",
            "mounting": "reference the stationary cassette frame and the moving wedge/carriage",
        },
        {
            "id": "TEMP", "quantity": "nut and bearing temperatures", "channels": 4,
            "technology": "4-wire Pt100 or calibrated thermocouple", "range": "0 to 100 °C minimum measurement span",
            "metrology_target": "calibrated channels; do not use a generic limit as a safe operating temperature",
            "mounting": "left/right nut and left/right outer bearing housing; add channels where the actual rig requires",
        },
    ]

    data = {
        "study": "tr24x5_dual_screw_bench_instrumentation_v1",
        "status": "PRELIMINARY_METROLOGY_RANGE_SCREEN_ONLY_NO_TEST_FRAME_OR_LIFT_RELEASE",
        "model_envelope": {
            "payload_cases_kg": list(PAYLOAD_CASES_KG),
            "mechanism_mass_assumption_kg": model.MECHANISM_MASS_KG,
            "support_span_mm": model.SUPPORT_SPAN_MM,
            "tire_half_width_mm": TIRE_HALF_WIDTH_MM,
            "eccentricity_step_mm": ECCENTRICITY_STEP_MM,
            "friction_pairs": [{"left": left, "right": right} for left, right in FRICTION_PAIRS],
            "evaluated_points": len(points),
            "minimum_single_support_reaction_N": min_single_reaction[0],
            "minimum_single_support_reaction_case": {key: min_single_reaction[2][key] for key in ("payload_mass_kg", "eccentricity_mm", "mu_left", "mu_right")},
            "maximum_left_support_reaction_N": max_left["left_support_reaction_N"],
            "maximum_left_support_case": {key: max_left[key] for key in ("payload_mass_kg", "eccentricity_mm", "mu_left", "mu_right")},
            "maximum_right_support_reaction_N": max_right["right_support_reaction_N"],
            "maximum_right_support_case": {key: max_right[key] for key in ("payload_mass_kg", "eccentricity_mm", "mu_left", "mu_right")},
            "maximum_total_support_reaction_N": max_total_support["total_support_reaction_N"],
            "minimum_single_screw_torque_Nm": min_single_torque[0],
            "minimum_single_screw_torque_case": {key: min_single_torque[2][key] for key in ("payload_mass_kg", "eccentricity_mm", "mu_left", "mu_right")},
            "maximum_single_screw_torque_Nm": max_single_torque[0],
            "maximum_single_screw_torque_side": max_single_torque[1],
            "maximum_single_screw_torque_case": {key: max_single_torque[2][key] for key in ("payload_mass_kg", "eccentricity_mm", "mu_left", "mu_right")},
            "maximum_total_pair_screw_torque_Nm": max_total_torque["total_screw_torque_Nm"],
            "maximum_external_payload_force_N": max_actuator_force_n,
            "maximum_payload_eccentricity_moment_Nm": max_moment_case["payload_mass_kg"] * model.GRAVITY_M_S2 * abs(max_moment_case["eccentricity_mm"]) / 1000.0,
            "maximum_payload_moment_case": {key: max_moment_case[key] for key in ("payload_mass_kg", "eccentricity_mm")},
            "maximum_screw_speed_reference_rpm": max_speed_reference,
        },
        "candidate_sensor_schedule": sensor_schedule,
        "acquisition_requirements": {
            "simultaneous_analog_channels_minimum": 6,
            "channels": "two support load cells + two output torque transducers + one actuator reference load cell + one displacement channel; temperature acquisition additional",
            "sampling_rate_per_analog_channel_Hz": DAQ_ANALOG_SAMPLE_RATE_HZ,
            "analog_front_end": "independent bridge inputs with appropriate excitation, anti-alias filtering, isolated/safe signal conditioning and timestamped raw data",
            "encoder_counter_channels": 2,
            "digital_linear_position_channels_minimum": 1,
            "encoder_counter_capture_minimum_Hz": 100_000,
            "temperature_channels_minimum": 4,
            "time_alignment": "all force/torque analogue channels sampled simultaneously; encoder counts and temperatures timestamped against the same clock",
            "raw_data_policy": "retain unfiltered raw samples, calibration IDs, tare, configuration, direction, speed and temperature; derive stable-window statistics separately",
        },
        "test_rig_concept": {
            "layout": "closed portal loading frame; two support stations at y=−140 and +140 mm; twin-screw drive cassette between stations; a vertically applied load through a laterally adjustable ram carriage with a spherical load seat",
            "eccentricity_control": "calibrated ram position covering at least ±120 mm, with zero at the support midpoint and a positive direction marked to the right",
            "measurement_force_path": "each support reaction cell sits directly in series with its own support compression path; each torque transducer sits in series with the corresponding screw output; actuator reference cell measures total applied load independently",
            "safety_layers": [
                "guard all rotating couplings, gears, screws and pinch points",
                "independent mechanical travel stops and load-path retention; do not rely on software or load-cell overload rating as a mechanical stop",
                "independent actuator force/pressure limit and emergency stop",
                "remote operation from outside the hazard zone and a defined exclusion area",
                "no human presence beneath or within the loaded frame; no vehicle on the first bench",
                "independent review of frame, base, anchors, actuator, contact pads, fasteners, buckling, eccentric moment and failure containment before any load is applied",
            ],
        },
        "limitations": [
            "The 420 kg and 720 kg inputs are project design cases, not measured vehicle corner loads or approved test loads.",
            "The model is a static rigid two-support calculation; it excludes impact, acceleration, backlash, misalignment, structural compliance and failure transients.",
            "Candidate sensor full scales are measurement ranges only. They do not specify the structural capacity, proof load, safe working load or safety factor of the frame or fixtures.",
            "The 10 kN load-cell candidates must be confirmed against actual fixture tare, off-axis sensitivity, overload ratings and expected transient loads before procurement.",
            "The 5 N·m torque-transducer candidates are based on the current static model envelope only; commissioning must begin unloaded and use independent torque limiting.",
            "No manufacturer or model is selected; no purchase recommendation, construction drawing or lifting authorization is issued by this screen.",
        ],
        "inputs": {
            "loadshare_model": {"path": str(LOADSHARE_SCRIPT.relative_to(ROOT)), "sha256": sha256(LOADSHARE_SCRIPT)},
            "loadshare_selected_cases": {"path": str(LOADSHARE_DATA.relative_to(ROOT)), "sha256": sha256(LOADSHARE_DATA)},
        },
    }
    return data, points


def write(data: dict[str, Any], points: list[dict[str, Any]]) -> None:
    json_path = OUT_DIR / "tr24x5_dual_screw_bench_instrumentation_v1.json"
    json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    csv_path = OUT_DIR / "bench_sensor_range_envelope_v1.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(points[0]))
        writer.writeheader()
        writer.writerows(points)
    schedule_path = OUT_DIR / "bench_instrumentation_schedule_v1.csv"
    schedule = data["candidate_sensor_schedule"]
    with schedule_path.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = sorted({key for row in schedule for key in row})
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(schedule)


if __name__ == "__main__":
    data, points = build()
    write(data, points)
    env = data["model_envelope"]
    print("status:", data["status"])
    print("evaluated points:", env["evaluated_points"])
    for key in ("maximum_left_support_reaction_N", "maximum_right_support_reaction_N",
                "maximum_total_support_reaction_N", "maximum_single_screw_torque_Nm",
                "maximum_external_payload_force_N", "maximum_payload_eccentricity_moment_Nm"):
        print(f"{key}: {env[key]:.3f}")
    print("minimum single support reaction:", f"{env['minimum_single_support_reaction_N']:.3f} N")
    print("minimum single screw torque:", f"{env['minimum_single_screw_torque_Nm']:.3f} N·m")
    print("sensor schedule rows:", len(data["candidate_sensor_schedule"]))
    print("output:", OUT_DIR)
