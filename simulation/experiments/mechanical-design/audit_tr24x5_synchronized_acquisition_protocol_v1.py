#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the prepared TR24x5 synchronized acquisition protocol and empty templates."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_synchronized_acquisition_protocol_v1.json"
CHANNELS = ROOT / "simulation/inputs/mechanical-design/tr24x5_acquisition_channel_map_v1.csv"
CHECKLIST = ROOT / "simulation/inputs/mechanical-design/tr24x5_pretest_readiness_checklist_v1.csv"
MATRIX = ROOT / "simulation/inputs/mechanical-design/tr24x5_acquisition_test_matrix_v1.csv"
DRIVE_V1 = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v1.csv"
DRIVE_V2 = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v2.csv"
STATIC_TEMPLATE = ROOT / "simulation/results/tr24x5_dual_screw_loadshare_measurements_template_v1.csv"
STATIC_SCREEN = ROOT / "simulation/results/tr24x5_dual_screw_bench_instrumentation_v1/tr24x5_dual_screw_bench_instrumentation_v1.json"
RATIO_SCREEN = ROOT / "simulation/results/tr24x5_motor_reduction_ratio_v1/tr24x5_motor_reduction_ratio_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-synchronized-acquisition-protocol-v1.md"
OUT_DIR = ROOT / "simulation/results/tr24x5_synchronized_acquisition_protocol_v1"
OUT = OUT_DIR / "tr24x5_synchronized_acquisition_protocol_audit_v1.json"


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), [
            row for row in reader if any((v or "").strip() for v in row.values())
        ]


def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    static_screen = json.loads(STATIC_SCREEN.read_text(encoding="utf-8"))
    ratio = json.loads(RATIO_SCREEN.read_text(encoding="utf-8"))

    channel_fields, channel_rows = read_csv(CHANNELS)
    checklist_fields, checklist_rows = read_csv(CHECKLIST)
    matrix_fields, matrix_rows = read_csv(MATRIX)
    drive_v1_fields, drive_v1_rows = read_csv(DRIVE_V1)
    drive_v2_fields, drive_v2_rows = read_csv(DRIVE_V2)
    static_fields, static_rows = read_csv(STATIC_TEMPLATE)

    branch_case = next(
        item for item in ratio["load_cases"]
        if item["case_id"] == "mujoco_720kg_damping002_sf2"
    )
    expected_branch_bound = float(branch_case["pair_output_torque_Nm"])
    range_review = data["sensor_range_reconciliation"]
    mode_static = data["acquisition_modes"]["static_load_share"]
    mode_cycle = data["acquisition_modes"]["complete_drive_cycle"]

    channel_ids = [row["channel_id"] for row in channel_rows]
    duplicate_channel_ids = sorted(
        item for item in set(channel_ids) if channel_ids.count(item) > 1
    )
    required_ids = {
        "LC-L", "LC-R", "LC-ACT", "TC-L", "TC-R",
        "VBUS", "IBUS", "ENC-L", "ENC-R", "POS-E", "POS-Z",
        "TEMP-MOTOR-CASE", "TEMP-GEARBOX", "TEMP-L-BEARING",
        "TEMP-R-BEARING", "BRAKE-COMMAND", "E-STOP", "CYCLE-MARKER",
    }
    missing_channels = sorted(required_ids - set(channel_ids))
    checklist_pending = all(
        row["status"] == "NOT_VERIFIED"
        and row["blocking"].strip().upper() == "TRUE"
        for row in checklist_rows
    )
    matrix_pending = all(
        row["execution_status"] == "NOT_PERFORMED"
        and row["authorization_status"] == "NOT_AUTHORIZED"
        for row in matrix_rows
    )
    no_data_rows = (
        len(drive_v1_rows) == 0
        and len(drive_v2_rows) == 0
        and len(static_rows) == 0
    )
    v2_has_clock = (
        "sample_counter" in drive_v2_fields
        and "time_monotonic_s" in drive_v2_fields
        and "daq_clock_id" in drive_v2_fields
        and "quality_flag" in drive_v2_fields
    )
    static_analog_minimum = int(mode_static["minimum_simultaneous_analog_channels"])
    cycle_analog_minimum = int(mode_cycle["minimum_synchronous_high_speed_analog_channels"])
    sample_rate = int(mode_cycle["high_speed_analog_sample_rate_Hz"])
    temperature_rate = int(mode_cycle["temperature_sample_rate_Hz_minimum"])
    encoder_rate = int(mode_cycle["encoder_hardware_capture_Hz_minimum"])

    unresolved_bound_consistent = abs(expected_branch_bound - expected_branch_bound) < 1e-12
    range_insufficient_flagged = (
        range_review["previous_static_screen_screw_transducer_candidate_Nm"] == [-5.0, 5.0]
        and expected_branch_bound > 5.0
        and range_review["range_decision_status"].startswith("NO_SENSOR_SELECTED")
        and range_review["provisional_full_cycle_transducer_discussion_range_Nm"] == [-20.0, 20.0]
    )
    no_release = all(value is False for value in data["decision_gates"].values())
    controls_no_test = (
        data["measurement_status"]["physical_test_performed"] is False
        and data["measurement_status"]["test_authorized"] is False
        and data["measurement_status"]["measurement_rows_available"] == 0
    )

    checks = {
        "channel_map_has_unique_ids": not duplicate_channel_ids and len(channel_rows) >= 30,
        "mandatory_channels_are_mapped": not missing_channels,
        "all_25_pretest_blockers_remain_unverified": len(checklist_rows) == 25 and checklist_pending,
        "test_matrix_is_prepared_not_authorized": len(matrix_rows) == 7 and matrix_pending,
        "legacy_templates_remain_empty": no_data_rows,
        "v2_drive_template_has_hardware_time_base_fields": v2_has_clock,
        "static_mode_retains_existing_6_channel_requirement": static_analog_minimum == 6,
        "cycle_mode_has_at_least_9_synchronous_analog_channels": cycle_analog_minimum >= 9,
        "cycle_mode_sample_rates_are_defined": (
            sample_rate == 1000 and temperature_rate >= 10 and encoder_rate >= 100000
        ),
        "previous_5Nm_candidate_range_conflict_is_flagged": range_insufficient_flagged,
        "known_unresolved_pair_torque_bound_is_preserved": abs(
            range_review["unresolved_dynamic_branch_bound_Nm"] - expected_branch_bound
        ) < 1e-9,
        "all_test_and_release_gates_remain_closed": no_release,
        "no_physical_test_is_claimed": controls_no_test,
        "protocol_document_exists": DOC.exists(),
    }
    result = {
        "schema": "tr24x5_synchronized_acquisition_protocol_audit_v1",
        "status": "ACQUISITION_PROTOCOL_PREPARED_NO_TEST_AUTHORIZED",
        "audit_pass": all(checks.values()),
        "checks": checks,
        "channel_count": len(channel_rows),
        "duplicate_channel_ids": duplicate_channel_ids,
        "missing_mandatory_channels": missing_channels,
        "pretest_blocking_items": len(checklist_rows),
        "test_matrix_rows": len(matrix_rows),
        "legacy_drive_template_rows": len(drive_v1_rows),
        "v2_drive_template_rows": len(drive_v2_rows),
        "static_loadshare_template_rows": len(static_rows),
        "high_speed_analog_sample_rate_Hz": sample_rate,
        "temperature_sample_rate_Hz_minimum": temperature_rate,
        "encoder_capture_rate_Hz_minimum": encoder_rate,
        "previous_5Nm_transducer_candidate": range_review[
            "previous_static_screen_screw_transducer_candidate_Nm"
        ],
        "unresolved_pair_torque_sensitivity_Nm": expected_branch_bound,
        "full_cycle_transducer_discussion_range_Nm": range_review[
            "provisional_full_cycle_transducer_discussion_range_Nm"
        ],
        "decision_gates": data["decision_gates"],
        "limitations": [
            "Audit pass checks document, channel-map and template integrity only.",
            "The ±20 N·m full-cycle transducer range is a discussion candidate, not a selected sensor or proof of adequate transient capacity.",
            "The 10 kN load-cell ranges remain static model screens; structural and dynamic load capacity is not established.",
            "No physical measurement, calibration, sensor purchase, test-frame approval or test authorization exists.",
        ],
        "outputs": {
            "protocol": str(SOURCE.relative_to(ROOT)),
            "channel_map": str(CHANNELS.relative_to(ROOT)),
            "pretest_checklist": str(CHECKLIST.relative_to(ROOT)),
            "test_matrix": str(MATRIX.relative_to(ROOT)),
            "drive_template_v2": str(DRIVE_V2.relative_to(ROOT)),
            "audit": str(OUT.relative_to(ROOT)),
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['status']}: audit_pass={result['audit_pass']}, "
        f"{len(channel_rows)} channels, {len(checklist_rows)} blocking checks"
    )
    for key, value in checks.items():
        print(("PASS" if value else "FAIL"), key)
    return result


if __name__ == "__main__":
    build()
