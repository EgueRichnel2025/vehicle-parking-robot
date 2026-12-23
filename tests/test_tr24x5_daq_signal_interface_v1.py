# SPDX-License-Identifier: Apache-2.0
"""Tests for the TR24x5 DAQ wiring interface and encoder-rate screen."""
from __future__ import annotations

import csv
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIRING = ROOT / "simulation/inputs/mechanical-design/tr24x5_daq_sensor_interface_wiring_map_v1.csv"
SCRIPT = ROOT / "simulation/experiments/mechanical-design/analyze_tr24x5_daq_signal_interfaces_v1.py"
ENCODER = ROOT / "simulation/results/tr24x5_daq_signal_interface_v1/tr24x5_daq_encoder_frequency_envelope_v1.csv"
EXCITATION = ROOT / "simulation/results/tr24x5_daq_signal_interface_v1/tr24x5_ni9237_bridge_excitation_budget_examples_v1.csv"
REPORT = ROOT / "simulation/results/tr24x5_daq_signal_interface_v1/tr24x5_daq_signal_interface_analysis_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-daq-signal-interface-and-wiring-v1.md"


def load_module():
    spec = importlib.util.spec_from_file_location("tr24x5_daq_signal_interfaces", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def csv_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_wiring_map_covers_all_35_protocol_channels_once():
    protocol = {r["channel_id"] for r in csv_rows(ROOT / "simulation/inputs/mechanical-design/tr24x5_acquisition_channel_map_v1.csv")}
    wiring = csv_rows(WIRING)
    identifiers = [r["channel_id"] for r in wiring]
    assert len(wiring) == 35
    assert len(identifiers) == len(set(identifiers))
    assert set(identifiers) == protocol


def test_force_and_branch_torque_map_to_bridge_inputs():
    rows = {r["channel_id"]: r for r in csv_rows(WIRING)}
    for key in ("LC-L", "LC-R", "LC-ACT", "TC-L", "TC-R"):
        assert rows[key]["module_candidate"] == "NI-9237"
        assert "bridge" in rows[key]["signal_class"].lower()


def test_motor_and_gearbox_torque_inputs_remain_conditional():
    rows = {r["channel_id"]: r for r in csv_rows(WIRING)}
    for key in ("TC-M", "TC-G"):
        assert "OR" in rows[key]["module_candidate"]
        assert "bridge" in rows[key]["required_conditioning"].lower()


def test_vbus_and_ibus_require_isolated_scaled_transducers():
    rows = {r["channel_id"]: r for r in csv_rows(WIRING)}
    assert "isolated" in rows["VBUS"]["required_conditioning"].lower()
    assert "no direct battery bus" in rows["VBUS"]["required_conditioning"].lower()
    assert "isolated" in rows["IBUS"]["signal_class"].lower()


def test_phase_current_is_not_accepted_as_a_1khz_waveform():
    rows = {r["channel_id"]: r for r in csv_rows(WIRING)}
    for key in ("I-PHASE-U", "I-PHASE-V", "I-PHASE-W"):
        assert "not accepted at 1 kS/s" in rows[key]["acquisition_target"]


def test_encoder_module_mapping_uses_two_encoders_with_abc_per_module():
    rows = {r["channel_id"]: r for r in csv_rows(WIRING)}
    assert rows["ENC-M"]["module_instance"] == rows["ENC-G"]["module_instance"]
    assert rows["ENC-L"]["module_instance"] == rows["ENC-R"]["module_instance"]
    for key in ("ENC-M", "ENC-G", "ENC-L", "ENC-R"):
        assert "=Z" in rows[key]["input_assignment"]


def test_thermocouple_only_temperature_module_does_not_claim_raw_rtd_support():
    rows = {r["channel_id"]: r for r in csv_rows(WIRING)}
    assert "thermocouple" in rows["TEMP-MOTOR-WINDING"]["signal_class"]
    assert "raw Pt100/NTC is not supported" in rows["TEMP-MOTOR-WINDING"]["required_conditioning"]


def test_digital_logic_threshold_uncertainty_is_explicit():
    rows = {r["channel_id"]: r for r in csv_rows(WIRING)}
    assert "11–30 V" in rows["DRIVE-ENABLE"]["required_conditioning"]
    assert "5–11 V undefined" in rows["DRIVE-ENABLE"]["required_conditioning"]


def test_ni9237_bridge_power_budget_examples_are_generated():
    load_module().build()
    rows = csv_rows(EXCITATION)
    high = next(r for r in rows if r["bridge_channels_on_one_module"] == "4" and r["excitation_voltage_V"] == "5.0")
    low = next(r for r in rows if r["bridge_channels_on_one_module"] == "4" and r["excitation_voltage_V"] == "3.3")
    assert high["within_internal_excitation_power_limit"] == "False"
    assert low["within_internal_excitation_power_limit"] == "True"


def test_encoder_signal_frequency_is_not_confused_with_x4_count_rate():
    load_module().build()
    rows = csv_rows(ENCODER)
    row = next(r for r in rows if r["encoder_id"] == "ENC-M" and r["shaft_speed_rpm"] == "3900.0" and r["A_B_cycles_per_revolution_PPR"] == "1024")
    assert float(row["A_or_B_input_frequency_Hz"]) == 66560.0
    assert float(row["X4_decoded_count_rate_counts_per_s"]) == 266240.0
    assert float(row["input_frequency_utilization_percent"]) == 6.656


def test_encoder_ppr_at_3900rpm_respects_1mhz_signal_limit_through_8192ppr():
    load_module().build()
    rows = csv_rows(ENCODER)
    row_8192 = next(r for r in rows if r["encoder_id"] == "ENC-M" and r["shaft_speed_rpm"] == "3900.0" and r["A_B_cycles_per_revolution_PPR"] == "8192")
    row_16384 = next(r for r in rows if r["encoder_id"] == "ENC-M" and r["shaft_speed_rpm"] == "3900.0" and r["A_B_cycles_per_revolution_PPR"] == "16384")
    assert row_8192["within_NI9361_signal_frequency_spec"] == "True"
    assert row_16384["within_NI9361_signal_frequency_spec"] == "False"


def test_report_keeps_all_selection_and_test_gates_closed():
    report = load_module().build()
    assert all(value is False for value in report["decision_gates"].values())
    assert report["wiring_channel_count"] == 35


def test_builder_reproduces_all_csv_outputs():
    subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, check=True, capture_output=True, text=True)
    assert ENCODER.exists() and EXCITATION.exists() and REPORT.exists()


def test_doc_records_host_compatibility_and_wiring_safety_limits():
    text = DOC.read_text(encoding="utf-8").lower()
    for phrase in ("ubuntu 26.04.1", "0–5 v", "0–24 v", "150 mw", "ppr", "a/b/z", "aucun essai physique", "48 v ne doit pas être connecté directement", "arrêt d'urgence"):
        assert phrase in text
