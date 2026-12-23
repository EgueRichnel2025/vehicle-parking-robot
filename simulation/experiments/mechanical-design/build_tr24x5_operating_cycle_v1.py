#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate a kinematic-only TR24x5 reference cycle and duty-frequency sensitivities."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_operating_cycle_definition_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_operating_cycle_v1"
TRACE_CSV = OUT_DIR / "tr24x5_operating_cycle_kinematic_trace_v1.csv"
FREQUENCY_CSV = OUT_DIR / "tr24x5_operating_cycle_frequency_scenarios_v1.csv"
SEGMENTS_CSV = OUT_DIR / "tr24x5_operating_cycle_segment_register_v1.csv"
OUT_JSON = OUT_DIR / "tr24x5_operating_cycle_v1.json"

PROFILE_FUNCTIONS = {
    "legacy_cubic_smoothstep": {
        "f": lambda u: 3.0 * u**2 - 2.0 * u**3,
        "fp": lambda u: 6.0 * u * (1.0 - u),
        "fpp": lambda u: 6.0 - 12.0 * u,
        "fppp": lambda u: -12.0,
        "peak_fp": 1.5,
        "peak_abs_fpp": 6.0,
        "peak_abs_fppp": 12.0,
    },
    "quintic_zero_endpoint_acceleration": {
        "f": lambda u: 10.0 * u**3 - 15.0 * u**4 + 6.0 * u**5,
        "fp": lambda u: 30.0 * u**2 * (1.0 - u) ** 2,
        "fpp": lambda u: 60.0 * u - 180.0 * u**2 + 120.0 * u**3,
        "fppp": lambda u: 60.0 - 360.0 * u + 360.0 * u**2,
        "peak_fp": 1.875,
        "peak_abs_fpp": 10.0 / math.sqrt(3.0),
        "peak_abs_fppp": 60.0,
    },
}

TRACE_FIELDS = [
    "profile_variant", "time_s", "segment_id", "operating_state", "direction",
    "position_x_mm", "vertical_lift_mm", "screw_angle_rad",
    "left_screw_speed_rpm_target", "right_screw_speed_rpm_target",
    "gearbox_output_speed_rpm_target", "motor_speed_rpm_target",
    "screw_angular_acceleration_rad_s2_target",
    "motor_angular_acceleration_rad_s2_target",
    "screw_angular_jerk_rad_s3_target", "motor_angular_jerk_rad_s3_target",
    "motor_torque_Nm", "gearbox_output_torque_Nm",
    "left_screw_torque_Nm", "right_screw_torque_Nm",
    "motor_current_Arms", "dc_bus_voltage_V",
    "motor_temperature_C", "gearbox_temperature_C",
    "brake_command_state", "mechanical_lock_state",
    "data_kind", "notes",
]


def _segment(t: float, lift_s: float, dwell_s: float, lower_s: float) -> str:
    lower_start = lift_s + dwell_s
    if t <= lift_s + 1e-10:
        return "LIFT"
    if t < lower_start - 1e-10:
        return "UPPER_NON_MOTION"
    return "LOWER"


def _write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    geom = data["geometry_and_kinematics"]
    drive = data["candidate_drive_reference"]
    config = data["trace_generation"]

    travel_mm = float(geom["wedge_horizontal_travel_mm"])
    lead_mm = float(geom["nominal_lead_mm_per_revolution"])
    lift_s = float(geom["legacy_lift_duration_s"])
    lower_s = float(geom["legacy_lower_duration_s"])
    dwell_s = float(geom["legacy_non_motion_duration_s"])
    cycle_s = float(geom["legacy_cycle_elapsed_s"])
    ratio = float(drive["candidate_gearbox_ratio_motor_to_output"])
    dt = float(config["sample_period_s"])
    angle_total = (travel_mm / lead_mm) * 2.0 * math.pi
    if not (travel_mm > 0 and lead_mm > 0 and lift_s > 0 and lower_s > 0 and dt > 0):
        raise ValueError("Travel, lead, segment durations and sample period must be positive.")
    if abs(cycle_s - (lift_s + dwell_s + lower_s)) > 1e-9:
        raise ValueError("Reference cycle duration must equal lift + non-motion + lower.")
    if abs(cycle_s / dt - round(cycle_s / dt)) > 1e-9:
        raise ValueError("Sample period must divide the reference cycle duration exactly.")

    sample_count = int(round(cycle_s / dt)) + 1
    time_values = [round(i * dt, 10) for i in range(sample_count)]
    trace_rows: list[dict] = []
    segment_rows: list[dict] = []
    profile_summaries: list[dict] = []

    for profile in data["motion_profiles"]:
        profile_id = profile["id"]
        funcs = PROFILE_FUNCTIONS[profile_id]
        lift_peak_screw_rpm = funcs["peak_fp"] * (travel_mm / lead_mm) * 60.0 / lift_s
        lower_peak_screw_rpm = funcs["peak_fp"] * (travel_mm / lead_mm) * 60.0 / lower_s
        peak_screw_accel = funcs["peak_abs_fpp"] * angle_total / lift_s**2
        peak_motor_rpm = max(lift_peak_screw_rpm, lower_peak_screw_rpm) * ratio
        peak_screw_rpm = max(lift_peak_screw_rpm, lower_peak_screw_rpm)
        peak_screw_jerk = funcs["peak_abs_fppp"] * angle_total / lift_s**3
        rated_speed = float(drive["motor_rated_speed_rpm"])
        max_speed = float(drive["motor_maximum_mechanical_speed_rpm"])
        min_lift_time_rated = (
            ratio * funcs["peak_fp"] * (travel_mm / lead_mm) * 60.0 / rated_speed
        )
        min_lift_time_max = (
            ratio * funcs["peak_fp"] * (travel_mm / lead_mm) * 60.0 / max_speed
        )

        segment_rows.extend([
            {
                "profile_variant": profile_id, "segment_id": "LIFT",
                "start_s": 0.0, "end_s": lift_s, "duration_s": lift_s,
                "direction": "UP", "position_start_mm": 0.0,
                "position_end_mm": travel_mm,
                "brake_command_state": "UNKNOWN",
                "mechanical_lock_state": "UNDEFINED",
                "load_torque_history": "MISSING",
                "status": "HISTORICAL_MOTION_ASSUMPTION",
            },
            {
                "profile_variant": profile_id, "segment_id": "UPPER_NON_MOTION",
                "start_s": lift_s, "end_s": lift_s + dwell_s, "duration_s": dwell_s,
                "direction": "HOLD_OR_WAIT_UNALLOCATED",
                "position_start_mm": travel_mm, "position_end_mm": travel_mm,
                "brake_command_state": "UNKNOWN",
                "mechanical_lock_state": "UNDEFINED",
                "load_torque_history": "MISSING",
                "status": "REFERENCE_PLACEMENT_ONLY_NOT_CONFIRMED",
            },
            {
                "profile_variant": profile_id, "segment_id": "LOWER",
                "start_s": lift_s + dwell_s, "end_s": cycle_s, "duration_s": lower_s,
                "direction": "DOWN", "position_start_mm": travel_mm,
                "position_end_mm": 0.0,
                "brake_command_state": "UNKNOWN",
                "mechanical_lock_state": "UNDEFINED",
                "load_torque_history": "MISSING",
                "status": "HISTORICAL_MOTION_ASSUMPTION",
            },
        ])

        for t in time_values:
            segment = _segment(t, lift_s, dwell_s, lower_s)
            if segment == "LIFT":
                u = min(1.0, max(0.0, t / lift_s))
                direction_sign = 1.0
                duration = lift_s
                x = travel_mm * funcs["f"](u)
                dx_dt = travel_mm / duration * funcs["fp"](u)
                d2x_dt2 = travel_mm / duration**2 * funcs["fpp"](u)
                d3x_dt3 = travel_mm / duration**3 * funcs["fppp"](u)
                state = "MOVING_LIFT"
                direction = "UP"
            elif segment == "UPPER_NON_MOTION":
                direction_sign = 0.0
                x = travel_mm
                dx_dt = 0.0
                d2x_dt2 = 0.0
                d3x_dt3 = 0.0
                state = "NON_MOTION_STATE_UNALLOCATED"
                direction = "HOLD_OR_WAIT_UNALLOCATED"
            else:
                duration = lower_s
                u = min(1.0, max(0.0, (t - lift_s - dwell_s) / duration))
                direction_sign = -1.0
                x = travel_mm * (1.0 - funcs["f"](u))
                dx_dt = -travel_mm / duration * funcs["fp"](u)
                d2x_dt2 = -travel_mm / duration**2 * funcs["fpp"](u)
                d3x_dt3 = -travel_mm / duration**3 * funcs["fppp"](u)
                state = "MOVING_LOWER"
                direction = "DOWN"

            screw_turns = x / lead_mm
            screw_angle = screw_turns * 2.0 * math.pi
            screw_speed_rpm = (dx_dt / lead_mm) * 60.0
            screw_accel_rad_s2 = (d2x_dt2 / lead_mm) * 2.0 * math.pi
            screw_jerk_rad_s3 = (d3x_dt3 / lead_mm) * 2.0 * math.pi
            motor_speed_rpm = screw_speed_rpm * ratio
            motor_accel_rad_s2 = screw_accel_rad_s2 * ratio
            motor_jerk_rad_s3 = screw_jerk_rad_s3 * ratio
            vertical_position = x * math.tan(math.radians(float(geom["wedge_ramp_angle_deg"])))
            trace_rows.append({
                "profile_variant": profile_id,
                "time_s": f"{t:.2f}",
                "segment_id": segment,
                "operating_state": state,
                "direction": direction,
                "position_x_mm": f"{x:.6f}",
                "vertical_lift_mm": f"{vertical_position:.6f}",
                "screw_angle_rad": f"{screw_angle:.8f}",
                "left_screw_speed_rpm_target": f"{screw_speed_rpm:.6f}",
                "right_screw_speed_rpm_target": f"{screw_speed_rpm:.6f}",
                "gearbox_output_speed_rpm_target": f"{screw_speed_rpm:.6f}",
                "motor_speed_rpm_target": f"{motor_speed_rpm:.6f}",
                "screw_angular_acceleration_rad_s2_target": f"{screw_accel_rad_s2:.6f}",
                "motor_angular_acceleration_rad_s2_target": f"{motor_accel_rad_s2:.6f}",
                "screw_angular_jerk_rad_s3_target": f"{screw_jerk_rad_s3:.6f}",
                "motor_angular_jerk_rad_s3_target": f"{motor_jerk_rad_s3:.6f}",
                "motor_torque_Nm": "",
                "gearbox_output_torque_Nm": "",
                "left_screw_torque_Nm": "",
                "right_screw_torque_Nm": "",
                "motor_current_Arms": "",
                "dc_bus_voltage_V": "",
                "motor_temperature_C": "",
                "gearbox_temperature_C": "",
                "brake_command_state": "UNKNOWN",
                "mechanical_lock_state": "UNDEFINED",
                "data_kind": "ANALYTIC_KINEMATIC_TARGET_NOT_MEASUREMENT",
                "notes": "Signed positive lift/negative lower is a project coordinate convention; actual drivetrain rotation sign and synchronization remain unverified.",
            })

        # Include a 23 s reference profile plus extra inter-cycle idle at each hourly frequency.
        frequency_rows = []
        for cycles_per_hour in data["cycle_frequency_sensitivity"]["cycles_per_hour"]:
            period = 3600.0 / float(cycles_per_hour)
            extra_wait = period - cycle_s
            if extra_wait < -1e-9:
                raise ValueError("Cycle frequency exceeds the reference cycle duration.")
            active = lift_s + lower_s
            frequency_rows.append({
                "profile_variant": profile_id,
                "cycles_per_hour": cycles_per_hour,
                "cycle_period_s": period,
                "movement_time_per_cycle_s": active,
                "reference_non_motion_phase_s": dwell_s,
                "additional_inter_cycle_wait_s": max(0.0, extra_wait),
                "total_non_motion_time_per_cycle_s": period - active,
                "movement_fraction_percent": 100.0 * active / period,
                "reference_23s_cycle_fraction_percent": 100.0 * cycle_s / period,
                "schedule_status": "SENSITIVITY_NOT_OPERATIONAL_REQUIREMENT",
            })
        frequency_rows_for_profile = frequency_rows

        profile_summaries.append({
            "profile_id": profile_id,
            "profile_status": profile["status"],
            "sample_count": sample_count,
            "sample_period_s": dt,
            "reference_cycle_elapsed_s": cycle_s,
            "screw_total_revolutions_per_stroke": travel_mm / lead_mm,
            "screw_peak_speed_rpm": peak_screw_rpm,
            "motor_peak_speed_rpm_at_candidate_ratio": peak_motor_rpm,
            "motor_rated_speed_rpm": rated_speed,
            "motor_maximum_mechanical_speed_rpm": max_speed,
            "motor_peak_speed_as_percent_rated": 100.0 * peak_motor_rpm / rated_speed,
            "motor_speed_status": (
                "BELOW_RATED_SPEED" if peak_motor_rpm <= rated_speed
                else "ABOVE_RATED_SPEED_BELOW_MECHANICAL_MAXIMUM" if peak_motor_rpm <= max_speed
                else "ABOVE_MECHANICAL_MAXIMUM"
            ),
            "screw_peak_angular_acceleration_rad_s2": peak_screw_accel,
            "motor_peak_angular_acceleration_rad_s2": peak_screw_accel * ratio,
            "screw_peak_angular_jerk_rad_s3": peak_screw_jerk,
            "motor_peak_angular_jerk_rad_s3": peak_screw_jerk * ratio,
            "minimum_motion_time_to_keep_motor_peak_at_or_below_rated_speed_s": min_lift_time_rated,
            "minimum_motion_time_to_keep_motor_peak_at_or_below_mechanical_maximum_s": min_lift_time_max,
            "torque_current_and_temperature_trace": "NOT_AVAILABLE_NOT_SYNTHESIZED",
            "frequency_sensitivity": frequency_rows_for_profile,
        })

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _write_csv(TRACE_CSV, trace_rows, TRACE_FIELDS)
    _write_csv(FREQUENCY_CSV, [r for p in profile_summaries for r in p["frequency_sensitivity"]], [
        "profile_variant", "cycles_per_hour", "cycle_period_s",
        "movement_time_per_cycle_s", "reference_non_motion_phase_s",
        "additional_inter_cycle_wait_s", "total_non_motion_time_per_cycle_s",
        "movement_fraction_percent", "reference_23s_cycle_fraction_percent",
        "schedule_status",
    ])
    _write_csv(SEGMENTS_CSV, segment_rows, [
        "profile_variant", "segment_id", "start_s", "end_s", "duration_s",
        "direction", "position_start_mm", "position_end_mm",
        "brake_command_state", "mechanical_lock_state",
        "load_torque_history", "status",
    ])

    result = {
        "schema": "tr24x5_operating_cycle_result_v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "status": "KINEMATIC_REFERENCE_PROFILE_ONLY_NO_APPROVED_OPERATING_CYCLE",
        "profile_count": len(profile_summaries),
        "sample_period_s": dt,
        "samples_per_profile": sample_count,
        "trace_row_count": len(trace_rows),
        "segment_row_count": len(segment_rows),
        "frequency_scenario_row_count": len(data["cycle_frequency_sensitivity"]["cycles_per_hour"]) * len(profile_summaries),
        "geometry": {
            "wedge_horizontal_travel_mm": travel_mm,
            "vertical_lift_mm": float(geom["vertical_lift_mm"]),
            "screw_lead_mm_per_revolution": lead_mm,
            "screw_revolutions_per_stroke": travel_mm / lead_mm,
            "screw_angle_per_stroke_rad": angle_total,
            "legacy_lift_time_s": lift_s,
            "legacy_lower_time_s": lower_s,
            "reference_non_motion_time_s": dwell_s,
            "reference_cycle_elapsed_s": cycle_s,
        },
        "profile_summary": profile_summaries,
        "critical_interpretation": [
            "The trace contains kinematic targets only. Load torque, current, bus voltage, temperatures, brake state and mechanical lock state are not fabricated.",
            "The upper 7 s dwell location is a reproducible reference placement, not an established operating sequence.",
            "The quintic comparison raises the speed peak by 25 percent for the same duration; with the candidate 4:1 ratio it exceeds the motor 3000 rpm rated speed but remains below the 3900 rpm mechanical maximum. This does not establish available torque above rated speed.",
            "The cubic historical profile has non-zero acceleration at movement boundaries; it is not a jerk-limited production motion law.",
            "The 1–40 cycles/hour scenarios add additional inter-cycle idle after the 23 s reference cycle and are sensitivity schedules, not requirements.",
            "NCP 5.0 supports importing recorded practical cycles, but Neugart's exact import schema must be confirmed. This generated analytical kinematic CSV is not a recorded NCP load cycle.",
            "No motor/gearbox thermal RMS torque calculation is possible without a justified torque-versus-time trace and hold/brake states."
        ],
        "decision_gates": data["decision_gates"],
        "limitations": data["limitations"],
        "outputs": {
            "trace_csv": str(TRACE_CSV.relative_to(ROOT)),
            "frequency_scenarios_csv": str(FREQUENCY_CSV.relative_to(ROOT)),
            "segment_register_csv": str(SEGMENTS_CSV.relative_to(ROOT)),
            "summary_json": str(OUT_JSON.relative_to(ROOT)),
        },
    }
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['status']}: {len(profile_summaries)} profiles, "
        f"{len(trace_rows)} kinematic samples, {len(result['outputs'])} outputs"
    )
    for item in profile_summaries:
        print(
            item["profile_id"],
            f"screw peak={item['screw_peak_speed_rpm']:.3f} rpm",
            f"motor peak={item['motor_peak_speed_rpm_at_candidate_ratio']:.3f} rpm",
            item["motor_speed_status"],
            f"min time @ rated={item['minimum_motion_time_to_keep_motor_peak_at_or_below_rated_speed_s']:.3f} s",
        )
    return result


if __name__ == "__main__":
    build()
