#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the generated kinematic-only TR24x5 operating-cycle dataset."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_operating_cycle_definition_v1.json"
RESULT = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_v1.json"
TRACE = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_kinematic_trace_v1.csv"
FREQUENCY = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_frequency_scenarios_v1.csv"
SEGMENTS = ROOT / "simulation/results/tr24x5_operating_cycle_v1/tr24x5_operating_cycle_segment_register_v1.csv"
DOC = ROOT / "docs/mechanical/tr24x5-operating-cycle-definition-v1.md"
OUT_DIR = ROOT / "simulation/results/tr24x5_operating_cycle_v1"
OUT = OUT_DIR / "tr24x5_operating_cycle_audit_v1.json"

LOAD_FIELDS = [
    "motor_torque_Nm", "gearbox_output_torque_Nm",
    "left_screw_torque_Nm", "right_screw_torque_Nm",
    "motor_current_Arms", "dc_bus_voltage_V",
    "motor_temperature_C", "gearbox_temperature_C",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    summary = json.loads(RESULT.read_text(encoding="utf-8"))
    trace = read_csv(TRACE)
    frequency = read_csv(FREQUENCY)
    segments = read_csv(SEGMENTS)

    expected_profiles = {item["id"] for item in data["motion_profiles"]}
    actual_profiles = {row["profile_variant"] for row in trace}
    per_profile_counts = {
        profile_id: sum(row["profile_variant"] == profile_id for row in trace)
        for profile_id in expected_profiles
    }
    sample_period = float(data["trace_generation"]["sample_period_s"])
    reference_duration = float(data["geometry_and_kinematics"]["legacy_cycle_elapsed_s"])
    expected_samples_per_profile = int(round(reference_duration / sample_period)) + 1

    time_order_checks = {}
    segment_set_checks = {}
    load_channels_blank = True
    signed_speed_checks = True
    for profile_id in expected_profiles:
        rows = [row for row in trace if row["profile_variant"] == profile_id]
        times = [float(row["time_s"]) for row in rows]
        time_order_checks[profile_id] = (
            len(times) == expected_samples_per_profile
            and times[0] == 0.0
            and abs(times[-1] - reference_duration) < 1e-9
            and all(b > a for a, b in zip(times, times[1:]))
            and all(abs((b - a) - sample_period) < 1e-8 for a, b in zip(times, times[1:]))
        )
        segment_set_checks[profile_id] = {
            "LIFT", "UPPER_NON_MOTION", "LOWER"
        } == {row["segment_id"] for row in rows}
        for row in rows:
            if any(row[field] != "" for field in LOAD_FIELDS):
                load_channels_blank = False
            if row["segment_id"] == "LIFT" and float(row["motor_speed_rpm_target"]) < -1e-9:
                signed_speed_checks = False
            if row["segment_id"] == "LOWER" and float(row["motor_speed_rpm_target"]) > 1e-9:
                signed_speed_checks = False

    frequency_counts = {
        profile_id: sum(row["profile_variant"] == profile_id for row in frequency)
        for profile_id in expected_profiles
    }
    frequency_waits_nonnegative = all(
        float(row["additional_inter_cycle_wait_s"]) >= -1e-9
        for row in frequency
    )
    all_gates_closed = all(value is False for value in data["decision_gates"].values())
    profile_summaries = {
        item["profile_id"]: item for item in summary["profile_summary"]
    }
    cubic = profile_summaries.get("legacy_cubic_smoothstep", {})
    quintic = profile_summaries.get("quintic_zero_endpoint_acceleration", {})
    profile_speed_comparison = (
        abs(
            quintic.get("motor_peak_speed_rpm_at_candidate_ratio", 0.0)
            / cubic.get("motor_peak_speed_rpm_at_candidate_ratio", 1.0)
            - 1.25
        ) < 1e-8
    )
    doc_exists = DOC.exists()
    checks = {
        "expected_profiles_present": expected_profiles == actual_profiles,
        "sample_count_per_profile": all(
            count == expected_samples_per_profile
            for count in per_profile_counts.values()
        ),
        "timestamps_strictly_increasing_and_uniform": all(time_order_checks.values()),
        "all_three_segments_present": all(
            all(value.values()) if isinstance(value, dict) else bool(value)
            for value in segment_set_checks.values()
        ),
        "load_and_thermal_channels_left_blank": load_channels_blank,
        "signed_speed_convention_consistent": signed_speed_checks,
        "frequency_scenarios_present": (
            len(frequency) == len(expected_profiles)
            * len(data["cycle_frequency_sensitivity"]["cycles_per_hour"])
            and all(count == len(data["cycle_frequency_sensitivity"]["cycles_per_hour"])
                    for count in frequency_counts.values())
        ),
        "inter_cycle_wait_nonnegative": frequency_waits_nonnegative,
        "cubic_to_quintic_peak_speed_ratio_1_25": profile_speed_comparison,
        "all_selection_and_release_gates_closed": all_gates_closed,
        "documentation_present": doc_exists,
    }
    result = {
        "schema": "tr24x5_operating_cycle_audit_v1",
        "status": "KINEMATIC_REFERENCE_DATASET_AUDITED_NO_OPERATING_APPROVAL",
        "audit_pass": all(checks.values()),
        "checks": checks,
        "profile_count": len(expected_profiles),
        "sample_count_per_profile": per_profile_counts,
        "total_trace_rows": len(trace),
        "frequency_scenario_rows": len(frequency),
        "segment_rows": len(segments),
        "blank_load_channels": LOAD_FIELDS,
        "decision_gates": data["decision_gates"],
        "limitations": [
            "A passing audit checks only dataset integrity and provenance; it does not approve an operating cycle.",
            "No measured load-time history, current trace, thermal trace or brake/lock sequence exists.",
            "The trace is analytical kinematics only and must not be imported as a final NCP load cycle.",
        ],
        "outputs": {
            "trace": str(TRACE.relative_to(ROOT)),
            "frequency": str(FREQUENCY.relative_to(ROOT)),
            "segments": str(SEGMENTS.relative_to(ROOT)),
            "summary": str(RESULT.relative_to(ROOT)),
            "audit": str(OUT.relative_to(ROOT)),
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['status']}: audit_pass={result['audit_pass']}, "
        f"{len(trace)} trace rows, {len(frequency)} frequency rows"
    )
    for name, passed in checks.items():
        print(("PASS" if passed else "FAIL"), name)
    return result


if __name__ == "__main__":
    build()
