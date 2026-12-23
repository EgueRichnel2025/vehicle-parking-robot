# SPDX-License-Identifier: Apache-2.0
"""Tests for Linux-compatible DAQ alternatives and SIRIUS XHS allocation."""
from __future__ import annotations

import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_linux_daq_alternative_screen_v1.json"
COMPARISON = ROOT / "simulation/inputs/mechanical-design/tr24x5_linux_daq_candidate_comparison_v1.csv"
ALLOCATION = ROOT / "simulation/inputs/mechanical-design/tr24x5_sirius_xhs_channel_allocation_v1.csv"
QUESTIONS = ROOT / "simulation/inputs/mechanical-design/tr24x5_linux_daq_vendor_questions_v1.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_linux_daq_alternatives_v1.py"
OUT = ROOT / "simulation/results/tr24x5_linux_daq_alternative_screen_v1/tr24x5_linux_daq_alternative_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-linux-daq-alternatives-v1.md"


def module():
    spec = importlib.util.spec_from_file_location("tr24x5_linux_daq_alternatives", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(result)
    return result


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_current_host_and_general_opendaq_toolchain_are_recorded():
    host = json.loads(SOURCE.read_text())["observed_host"]
    assert host["os"] == "Ubuntu 26.04.1 LTS"
    assert host["kernel"] == "7.0.0-48-generic"
    assert host["python"] == "3.14.4"
    assert host["gcc"] == "15.2.0"
    assert host["cmake"] == "4.2.3"


def test_ni_candidate_keeps_current_host_blocked():
    candidate = json.loads(SOURCE.read_text())["candidate_A_ni_compactdaq"]
    assert candidate["host_and_software"]["observed_host_ubuntu_26_04_listed"] is False
    assert candidate["status"] == "DOCUMENTED_ARCHITECTURE_BUT_BLOCKED_FOR_OBSERVED_HOST"


def test_sirius_xhs_analog_allocation_is_24_channels_with_one_spare():
    candidate = json.loads(SOURCE.read_text())["candidate_B_dewesoft_sirius_xhs"]
    front = candidate["analog_front_end"]
    assert front["slice_count"] == 3
    assert front["channels_per_slice"] == 8
    assert front["analog_channels_total"] == 24
    assert front["allocation"]["total_planned"] == 23
    assert front["allocation"]["spare_channels"] == 1


def test_sirius_xhs_channel_map_covers_exactly_23_distinct_signals():
    allocation = [r for r in rows(ALLOCATION) if r["signal_id"] != "SPARE"]
    assert len(allocation) == 23
    assert len({r["signal_id"] for r in allocation}) == 23
    assert {r["slice"] for r in allocation} == {"XHS-UNI-1", "XHS-UNI-2", "XHS-UNI-3"}


def test_each_sirius_xhs_analog_slice_has_eight_channels_including_spare():
    allocation = rows(ALLOCATION)
    from collections import Counter
    assert Counter(r["slice"] for r in allocation) == {
        "XHS-UNI-1": 8, "XHS-UNI-2": 8, "XHS-UNI-3": 8
    }


def test_sirius_counter_capacity_includes_four_abz_encoders_on_paper():
    counter = json.loads(SOURCE.read_text())["candidate_B_dewesoft_sirius_xhs"]["counter_and_digital"]
    assert counter["per_counter_signals"] == ["A", "B", "Z"]
    assert counter["proposed_usage"]["encoder_channels"] == 4
    assert counter["counter_option"].startswith("8-channel")


def test_sirius_digital_allocation_has_capacity_margin_but_mixed_mode_unverified():
    counter = json.loads(SOURCE.read_text())["candidate_B_dewesoft_sirius_xhs"]["counter_and_digital"]
    assert counter["proposed_usage"]["encoder_signal_lines"] == 12
    assert counter["proposed_usage"]["digital_event_lines"] == 8
    assert counter["proposed_usage"]["total_digital_input_lines_planned"] == 20
    assert counter["proposed_usage"]["digital_input_lines_nominally_remaining"] == 4
    assert "must confirm" in counter["critical_mixed_mode_check"]


def test_sirius_linux_sdk_is_not_misrepresented_as_ubuntu_26_certification():
    host = json.loads(SOURCE.read_text())["candidate_B_dewesoft_sirius_xhs"]["host_and_software"]
    assert host["hardware_open_daq_compliance"] is True
    assert "NOT_PUBLISHED" in host["exact_ubuntu_26_04_certification"]
    assert "remains to be tested" in host["integration_route"]


def test_labjack_t8_budget_math_is_three_units_at_1400_each():
    candidate = json.loads(SOURCE.read_text())["candidate_C_labjack_t8_multi_device"]
    assert candidate["units_required_for_23_analog_channels"] == 3
    assert candidate["price"]["T8_public_list_price_USD_per_unit"] == 1400
    assert candidate["price"]["hardware_subtotal_USD"] == 4200


def test_labjack_t8_external_clock_sync_does_not_claim_guaranteed_skew():
    candidate = json.loads(SOURCE.read_text())["candidate_C_labjack_t8_multi_device"]
    assert "exact aperture skew" in candidate["multi_device_sync"]
    assert candidate["status"] == "LOWER_COST_ENGINEERING_ALTERNATIVE_REQUIRES_MULTI_DEVICE_VALIDATION"


def test_t7_is_not_misrepresented_as_full_4_encoder_simultaneous_system():
    candidate = json.loads(SOURCE.read_text())["candidate_D_labjack_t7_single"]
    assert candidate["status"] == "AFFORDABLE_SUBSET_OR_AUXILIARY_LOGGER_NOT_FULL_BENCH_DAQ"
    assert "three pairs" in candidate["encoder"]
    assert "sequentially" in candidate["analog_rate"]


def test_supplier_questions_cover_all_required_vendor_evidence():
    questions = rows(QUESTIONS)
    assert len(questions) == 21
    by_id = {row["question_id"]: row for row in questions}
    assert {"DS-02", "DS-06", "DS-11", "DS-12", "DS-13", "LJ-02", "NI-01"} <= by_id.keys()
    assert by_id["DS-11"]["priority"] == "BLOCKER"
    assert by_id["DS-12"]["priority"] == "BLOCKER"
    assert by_id["DS-13"]["priority"] == "BLOCKER"
    assert "firmware" in by_id["DS-11"]["question"].lower()
    assert "xhs-uni" in by_id["DS-12"]["question"].lower()
    assert "udp 5353" in by_id["DS-13"]["question"].lower()
    assert "tcp 7420" in by_id["DS-13"]["question"].lower()


def test_all_selection_and_test_gates_remain_closed():
    gates = json.loads(SOURCE.read_text())["decision_gates"]
    assert all(value is False for value in gates.values())


def test_audit_builds_consistent_report():
    result = module().build()
    assert result["audit_pass"] is True
    assert result["status"] == "LINUX_DAQ_ALTERNATIVES_SCREEN_AUDITED_NO_SELECTION"
    assert result["sirius_xhs_provisional_allocation"]["analog_channels_assigned"] == 23
    assert result["labjack_t8_cost_screen"]["hardware_subtotal_USD"] == 4200
    assert all(value is False for value in result["decision_gates"].values())


def test_builder_reproduces_report():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    assert json.loads(OUT.read_text())["audit_pass"] is True


def test_document_covers_linux_comparison_cost_and_safety_limits():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("sirius xhs", "opendaq", "ubuntu 26.04.1", "trois t8", "4 200", "aucun matériel sélectionné", "quatre codeurs", "automate de sécurité"):
        assert phrase in text
