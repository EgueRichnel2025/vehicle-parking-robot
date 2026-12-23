# SPDX-License-Identifier: Apache-2.0
"""Tests for TR24x5 DAQ hardware architecture documentary screen."""
from __future__ import annotations

import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_daq_architecture_screen_v1.json"
SCHEDULE = ROOT / "simulation/inputs/mechanical-design/tr24x5_daq_candidate_module_schedule_v1.csv"
REQUIREMENTS = ROOT / "simulation/inputs/mechanical-design/tr24x5_daq_supplier_requirement_matrix_v1.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/audit_tr24x5_daq_architecture_v1.py"
OUT = ROOT / "simulation/results/tr24x5_daq_architecture_screen_v1/tr24x5_daq_architecture_audit_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-daq-hardware-architecture-screen-v1.md"


def load_module():
    spec = importlib.util.spec_from_file_location("tr24x5_daq_architecture_audit", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_candidate_is_not_a_hardware_selection_or_purchase():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    assert data["status"] == "DOCUMENTARY_ARCHITECTURE_SCREEN_NO_VENDOR_SELECTION_NO_PURCHASE"
    assert all(value is False for value in data["decision_gates"].values())


def test_module_slot_arithmetic_leaves_seven_spare_slots():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    candidate = data["candidate_A"]
    slots = sum(m["quantity"] * m["slot_count"] for m in candidate["modules"])
    assert slots == 7
    assert candidate["chassis"]["slots_total"] == 14
    assert candidate["chassis"]["slots_spare"] == 7


def test_five_bridge_inputs_fit_with_three_spare_channels():
    modules = {m["model"]: m for m in json.loads(SOURCE.read_text())["candidate_A"]["modules"]}
    bridge = modules["NI-9237"]
    assert bridge["quantity"] == 2
    assert bridge["aggregate_capacity"] == 8
    assert bridge["planned_use"] == 5
    assert bridge["spare_capacity"] == 3


def test_base_and_optional_analog_capacity_are_reconciled():
    data = json.loads(SOURCE.read_text())
    allocation = data["candidate_A"]["measured_signal_allocation"]
    assert allocation["bridge_inputs"] + allocation["conditioned_voltage_inputs"] == 9
    assert allocation["bridge_inputs"] + allocation["conditioned_voltage_inputs"] + allocation["optional_conditioned_voltage_inputs"] == 14
    modules = {m["model"]: m for m in data["candidate_A"]["modules"]}
    assert modules["NI-9220"]["aggregate_capacity"] == 16
    assert modules["NI-9220"]["planned_use"] == 9


def test_four_ABZ_encoders_require_two_9361_modules():
    modules = {m["model"]: m for m in json.loads(SOURCE.read_text())["candidate_A"]["modules"]}
    enc = modules["NI-9361"]
    assert enc["quantity"] == 2
    assert enc["aggregate_capacity"] == 4
    assert "A/B/Z" in enc["capability_per_module"]


def test_thermocouple_high_speed_mode_is_distinguished_from_high_resolution():
    modules = {m["model"]: m for m in json.loads(SOURCE.read_text())["candidate_A"]["modules"]}
    temp = modules["NI-9213"]
    assert temp["planned_use"] == 9
    assert "75 S/s all channels" in temp["capability_per_module"]
    assert "1 S/s all channels" in temp["capability_per_module"]
    assert "scanned" in temp["capability_per_module"]


def test_correlated_digital_module_covers_eight_event_channels():
    modules = {m["model"]: m for m in json.loads(SOURCE.read_text())["candidate_A"]["modules"]}
    digital = modules["NI-9423"]
    assert digital["aggregate_capacity"] == 8
    assert "correlated" in digital["capability_per_module"].lower()


def test_supplier_requirement_matrix_has_twenty_three_rows_and_blockers():
    data = rows(REQUIREMENTS)
    assert len(data) == 23
    assert any(row["priority"] == "BLOCKER" for row in data)
    assert {row["requirement_id"] for row in data} == {f"DAQ-{i:03d}" for i in range(1, 24)}


def test_critical_gates_are_still_closed():
    gates = json.loads(SOURCE.read_text())["decision_gates"]
    assert gates["current_ubuntu_driver_compatibility_confirmed"] is False
    assert gates["cross_module_analog_skew_verified"] is False
    assert gates["daq_vendor_selected"] is False
    assert gates["purchase_authorized"] is False
    assert gates["physical_test_authorized"] is False


def test_alternative_vendor_architectures_are_included_without_selection():
    data = json.loads(SOURCE.read_text())
    assert data["alternative_B"]["status"] == "ALTERNATIVE_FOR_FORMAL_CONFIGURATION_AND_QUOTE"
    assert data["alternative_C"]["status"] == "ALTERNATIVE_FOR_FORMAL_CONFIGURATION_AND_QUOTE"
    assert "microsecond accuracy" in data["alternative_B"]["evidence"]
    assert "40 kS/s" in data["alternative_C"]["evidence"]


def test_audit_passes_and_keeps_selection_gates_closed():
    result = load_module().build()
    assert result["audit_pass"] is True
    assert result["status"] == "DAQ_ARCHITECTURE_SCREEN_AUDITED_NO_VENDOR_SELECTION"
    assert result["candidate_A"]["slots_used"] == 7
    assert result["candidate_A"]["slots_spare"] == 7
    assert all(value is False for value in result["decision_gates"].values())


def test_builder_reproduces_audit_json():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    report = json.loads(OUT.read_text())
    assert report["audit_pass"] is True


def test_document_states_critical_safety_and_selection_limits():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("aucun matériel sélectionné", "ni-9425", "index z", "ubuntu", "100 µs", "aucun essai physique autorisé", "sécurité"):
        assert phrase in text


def test_current_host_ubuntu_version_is_explicitly_blocked():
    data = json.loads(SOURCE.read_text())
    host = data["current_host_environment"]
    assert host["os_version"] == "26.04.1 LTS"
    assert host["kernel"] == "7.0.0-48-generic"
    assert host["NI_official_matrix_ubuntu_26_04_listed"] is False
    assert data["decision_gates"]["host_os_listed_in_NI_linux_driver_matrix"] is False
