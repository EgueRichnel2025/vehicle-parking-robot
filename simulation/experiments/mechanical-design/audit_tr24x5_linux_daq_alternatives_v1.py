#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit Linux DAQ alternatives and the provisional SIRIUS XHS channel allocation."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_linux_daq_alternative_screen_v1.json"
COMPARISON = ROOT / "simulation/inputs/mechanical-design/tr24x5_linux_daq_candidate_comparison_v1.csv"
ALLOCATION = ROOT / "simulation/inputs/mechanical-design/tr24x5_sirius_xhs_channel_allocation_v1.csv"
QUESTIONS = ROOT / "simulation/inputs/mechanical-design/tr24x5_linux_daq_vendor_questions_v1.csv"
DOC = ROOT / "docs/mechanical/tr24x5-linux-daq-alternatives-v1.md"
OUT_DIR = ROOT / "simulation/results/tr24x5_linux_daq_alternative_screen_v1"
OUT = OUT_DIR / "tr24x5_linux_daq_alternative_audit_v1.json"


def csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    comparison = csv_rows(COMPARISON)
    allocation = csv_rows(ALLOCATION)
    questions = csv_rows(QUESTIONS)
    xhs = data["candidate_B_dewesoft_sirius_xhs"]
    analog = xhs["analog_front_end"]
    counter = xhs["counter_and_digital"]
    host = data["observed_host"]

    assigned = [row for row in allocation if row["signal_id"] != "SPARE"]
    spare = [row for row in allocation if row["signal_id"] == "SPARE"]
    unique_signals = {row["signal_id"] for row in allocation}
    slice_counts: dict[str, int] = {}
    for row in allocation:
        slice_counts[row["slice"]] = slice_counts.get(row["slice"], 0) + 1

    expected_ids = {
        "LC-L", "LC-R", "LC-ACT", "TC-L", "TC-R",
        "VBUS", "IBUS", "POS-E", "POS-Z", "TC-M", "TC-G",
        "I-PHASE-U", "I-PHASE-V", "I-PHASE-W",
        "TEMP-MOTOR-CASE", "TEMP-MOTOR-WINDING", "TEMP-DRIVE",
        "TEMP-GEARBOX", "TEMP-L-BEARING", "TEMP-R-BEARING",
        "TEMP-L-NUT", "TEMP-R-NUT", "TEMP-AMBIENT",
    }
    encoder_lines = int(counter["proposed_usage"]["encoder_channels"]) * 3
    digital_events = int(counter["proposed_usage"]["digital_event_lines"])
    digital_total = int(counter["digital_capacity"].split()[0])
    t8 = data["candidate_C_labjack_t8_multi_device"]
    t8_subtotal = int(t8["price"]["T8_public_list_price_USD_per_unit"]) * int(t8["units_required_for_23_analog_channels"])

    gcc_major = int(host["gcc"].split(".")[0])
    cmake_major, cmake_minor, *_ = host["cmake"].split(".")
    cmake_tuple = (int(cmake_major), int(cmake_minor))

    question_by_id = {row["question_id"]: row for row in questions}
    checks = {
        "observed_host_is_ubuntu_26_04": host["os"] == "Ubuntu 26.04.1 LTS" and host["kernel"] == "7.0.0-48-generic",
        "openDAQ_general_linux_toolchain_floor_is_met": gcc_major >= 7 and cmake_tuple >= (3, 24),
        "host_python_is_available": host["python"].startswith("3."),
        "host_has_libusb_runtime": "libusb-1.0" in host["libusb"],
        "NI_host_gap_remains_explicit": data["candidate_A_ni_compactdaq"]["host_and_software"]["observed_host_ubuntu_26_04_listed"] is False,
        "SIRIUS_XHS_is_openDAQ_compliant": xhs["host_and_software"]["hardware_open_daq_compliance"] is True,
        "SIRIUS_XHS_has_three_8_channel_slices": int(analog["slice_count"]) == 3 and int(analog["channels_per_slice"]) == 8,
        "SIRIUS_XHS_allocation_has_23_unique_signals": len(assigned) == 23 and set(row["signal_id"] for row in assigned) == expected_ids and len(unique_signals) == 24,
        "SIRIUS_XHS_has_one_spare_analog_channel": int(analog["analog_channels_total"]) - len(assigned) == 1 and len(spare) == 1,
        "each_analog_slice_is_filled_to_eight": all(count == 8 for count in slice_counts.values()) and len(slice_counts) == 3,
        "four_encoder_ABZ_lines_and_eight_events_fit_nominal_DIO_capacity": encoder_lines + digital_events == 20 and digital_total == 24 and int(counter["proposed_usage"]["digital_input_lines_nominally_remaining"]) == 4,
        "four_encoders_fit_counter_channel_count_on_paper": int(counter["proposed_usage"]["encoder_channels"]) == 4 and int(counter["counter_option"].split("-")[0]) == 8,
        "host_exact_ubuntu_and_python_binding_are_not_claimed": (
            xhs["host_and_software"]["exact_ubuntu_26_04_certification"].startswith("NOT_PUBLISHED")
            and "Python 3.14" in xhs["host_and_software"]["integration_route"]
        ),
        "LabJack_three_T8_cost_math_matches_public_price": t8_subtotal == int(t8["price"]["hardware_subtotal_USD"]) == 4200,
        "supplier_questions_exist": len(questions) >= 21 and any(row["priority"] == "BLOCKER" for row in questions),
        "SIRIUS_XHS_firmware_and_XHS_UNI_limitations_are_supplier_gates": all(
            qid in question_by_id and question_by_id[qid]["priority"] == "BLOCKER"
            for qid in ("DS-11", "DS-12")
        ),
        "openDAQ_native_network_and_mDNS_requirements_are_supplier_gates": (
            "DS-13" in question_by_id
            and question_by_id["DS-13"]["priority"] == "BLOCKER"
            and "UDP 5353" in question_by_id["DS-13"]["question"]
            and "TCP 7420" in question_by_id["DS-13"]["question"]
        ),
        "all_selection_purchase_and_test_gates_remain_closed": all(value is False for value in data["decision_gates"].values()),
        "all_candidates_remain_unselected": data["decision"]["no_vendor_or_hardware_selected"] is True and data["decision"]["purchase_authorized"] is False,
        "architecture_document_exists": DOC.exists(),
    }
    result = {
        "schema": "tr24x5_linux_daq_alternative_audit_v1",
        "status": "LINUX_DAQ_ALTERNATIVES_SCREEN_AUDITED_NO_SELECTION",
        "audit_pass": all(checks.values()),
        "checks": checks,
        "observed_host": host,
        "sirius_xhs_provisional_allocation": {
            "analog_slices": int(analog["slice_count"]),
            "analog_channels_total": int(analog["analog_channels_total"]),
            "analog_channels_assigned": len(assigned),
            "analog_channels_spare": len(spare),
            "counter_channels_total": int(counter["counter_option"].split("-")[0]),
            "encoder_channels_planned": int(counter["proposed_usage"]["encoder_channels"]),
            "encoder_signal_lines_planned": encoder_lines,
            "digital_event_lines_planned": digital_events,
            "digital_input_lines_nominally_remaining": digital_total - encoder_lines - digital_events,
        },
        "labjack_t8_cost_screen": {
            "units": int(t8["units_required_for_23_analog_channels"]),
            "unit_price_USD": int(t8["price"]["T8_public_list_price_USD_per_unit"]),
            "hardware_subtotal_USD": t8_subtotal,
            "excludes": t8["price"]["exclusions"],
        },
        "vendor_question_count": len(questions),
        "decision_gates": data["decision_gates"],
        "limitations": [
            "This audit verifies document arithmetic and status controls only; it does not validate any DAQ hardware.",
            "openDAQ generic Linux support and local compiler/CMake versions do not constitute Dewesoft certification for Ubuntu 26.04.1 or Python 3.14.4.",
            "SIRIUS XHS standard versus special openDAQ firmware, XHS-UNI limitations and native-stream/mDNS behavior need manufacturer evidence.",
            "SIRIUS XHS mixed four-encoder plus eight-event operation, counter electrical interfaces and cross-domain synchronization need manufacturer evidence.",
            "Three T8 units require a common external scan clock; actual inter-unit skew and encoder allocation require bench/vendor proof.",
            "No list price for SIRIUS XHS or a fully configured NI cDAQ system was found; itemized quotes remain pending.",
            "No sensor, DAQ, software, safety system or test is selected or authorized.",
        ],
        "outputs": {
            "screen": str(SOURCE.relative_to(ROOT)),
            "candidate_comparison": str(COMPARISON.relative_to(ROOT)),
            "sirius_channel_allocation": str(ALLOCATION.relative_to(ROOT)),
            "supplier_questions": str(QUESTIONS.relative_to(ROOT)),
            "audit": str(OUT.relative_to(ROOT)),
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{result['status']}: audit_pass={result['audit_pass']}, SIRIUS XHS {len(assigned)}/24 analog channels, vendor questions={len(questions)}")
    for name, passed in checks.items():
        print(("PASS" if passed else "FAIL"), name)
    return result


if __name__ == "__main__":
    build()
