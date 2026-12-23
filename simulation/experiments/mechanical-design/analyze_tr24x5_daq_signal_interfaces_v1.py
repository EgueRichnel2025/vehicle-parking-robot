#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build encoder input-rate and bridge-excitation screens for the TR24x5 DAQ."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WIRING = ROOT / "simulation/inputs/mechanical-design/tr24x5_daq_sensor_interface_wiring_map_v1.csv"
OUT_DIR = ROOT / "simulation/results/tr24x5_daq_signal_interface_v1"
ENCODER_OUT = OUT_DIR / "tr24x5_daq_encoder_frequency_envelope_v1.csv"
EXCITATION_OUT = OUT_DIR / "tr24x5_ni9237_bridge_excitation_budget_examples_v1.csv"
REPORT_OUT = OUT_DIR / "tr24x5_daq_signal_interface_analysis_v1.json"
NI9361_MAX_SIGNAL_HZ = 1_000_000.0
MOTOR_RATED_RPM = 3000.0
MOTOR_MAX_MECHANICAL_RPM = 3900.0
SCREW_HISTORICAL_PEAK_RPM = 640.38
SCREW_PRELIMINARY_RANGE_RPM = 1000.0
ENCODER_PPR = (1024, 2048, 4096, 8192, 16384)
BRIDGE_RESISTANCE_OHM = 350.0
BRIDGE_EXCITATIONS_V = (2.5, 3.3, 5.0, 10.0)
BRIDGE_COUNTS_PER_MODULE = (2, 3, 4)
NI9237_INTERNAL_EXCITATION_LIMIT_MW = 150.0


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_rows(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def build() -> dict:
    wiring = read_rows(WIRING)
    channel_ids = [row["channel_id"] for row in wiring]
    if len(channel_ids) != len(set(channel_ids)):
        raise ValueError("duplicate channel_id in wiring map")
    if len(wiring) != 35:
        raise ValueError(f"expected 35 mapped channels, got {len(wiring)}")

    speed_cases = [
        ("ENC-M", MOTOR_RATED_RPM, "candidate motor rated speed; motor not selected"),
        ("ENC-M", MOTOR_MAX_MECHANICAL_RPM, "candidate motor maximum mechanical speed; motor not selected"),
        ("ENC-G", SCREW_HISTORICAL_PEAK_RPM, "4:1 candidate output-speed proxy; actual distribution ratio unverified"),
        ("ENC-L", SCREW_HISTORICAL_PEAK_RPM, "historical simulated screw speed; not a measurement"),
        ("ENC-R", SCREW_HISTORICAL_PEAK_RPM, "historical simulated screw speed; not a measurement"),
        ("ENC-L", SCREW_PRELIMINARY_RANGE_RPM, "preliminary instrumentation range; not a rated operating speed"),
        ("ENC-R", SCREW_PRELIMINARY_RANGE_RPM, "preliminary instrumentation range; not a rated operating speed"),
    ]
    encoder_rows: list[dict[str, object]] = []
    for encoder_id, rpm, basis in speed_cases:
        for ppr in ENCODER_PPR:
            phase_hz = ppr * rpm / 60.0
            x4_counts_s = phase_hz * 4.0
            z_index_hz = rpm / 60.0
            util = 100.0 * phase_hz / NI9361_MAX_SIGNAL_HZ
            encoder_rows.append({
                "encoder_id": encoder_id,
                "shaft_speed_rpm": rpm,
                "speed_basis": basis,
                "A_B_cycles_per_revolution_PPR": ppr,
                "A_or_B_input_frequency_Hz": round(phase_hz, 6),
                "X4_decoded_count_rate_counts_per_s": round(x4_counts_s, 6),
                "Z_index_pulses_per_s_if_one_per_revolution": round(z_index_hz, 6),
                "NI9361_specified_input_signal_limit_Hz": int(NI9361_MAX_SIGNAL_HZ),
                "input_frequency_utilization_percent": round(util, 4),
                "within_NI9361_signal_frequency_spec": phase_hz <= NI9361_MAX_SIGNAL_HZ,
                "status": "RATE_SCREEN_ONLY_ENCODER_NOT_SELECTED",
            })
    write_rows(
        ENCODER_OUT,
        encoder_rows,
        list(encoder_rows[0].keys()),
    )

    excitation_rows: list[dict[str, object]] = []
    for bridge_count in BRIDGE_COUNTS_PER_MODULE:
        for voltage in BRIDGE_EXCITATIONS_V:
            per_bridge_mw = voltage * voltage / BRIDGE_RESISTANCE_OHM * 1000.0
            total_mw = per_bridge_mw * bridge_count
            excitation_rows.append({
                "bridge_configuration": "full_bridge_example_only",
                "assumed_bridge_resistance_ohm": BRIDGE_RESISTANCE_OHM,
                "bridge_channels_on_one_module": bridge_count,
                "excitation_voltage_V": voltage,
                "power_per_bridge_mW": round(per_bridge_mw, 4),
                "total_module_excitation_power_mW": round(total_mw, 4),
                "NI9237_internal_module_limit_mW": NI9237_INTERNAL_EXCITATION_LIMIT_MW,
                "within_internal_excitation_power_limit": total_mw <= NI9237_INTERNAL_EXCITATION_LIMIT_MW,
                "status": "HYPOTHETICAL_POWER_BUDGET_NOT_SENSOR_COMPATIBILITY",
            })
    write_rows(EXCITATION_OUT, excitation_rows, list(excitation_rows[0].keys()))

    max_motor_ppr = NI9361_MAX_SIGNAL_HZ * 60.0 / MOTOR_MAX_MECHANICAL_RPM
    recommended_test_ppr = 1024
    test_line_rate = recommended_test_ppr * MOTOR_MAX_MECHANICAL_RPM / 60.0
    report = {
        "schema": "tr24x5_daq_signal_interface_analysis_v1",
        "status": "INTERFACE_SCREEN_COMPLETE_SENSOR_AND_HOST_COMPATIBILITY_BLOCKED",
        "wiring_channel_count": len(wiring),
        "encoder_screen": {
            "NI9361_max_specified_input_signal_rate_Hz": int(NI9361_MAX_SIGNAL_HZ),
            "motor_rated_speed_candidate_rpm": MOTOR_RATED_RPM,
            "motor_max_mechanical_speed_candidate_rpm": MOTOR_MAX_MECHANICAL_RPM,
            "maximum_PPR_at_motor_mechanical_speed_without_margin": round(max_motor_ppr, 3),
            "1024_PPR_A_or_B_frequency_at_motor_mechanical_max_Hz": round(test_line_rate, 3),
            "1024_PPR_X4_count_rate_at_motor_mechanical_max_counts_per_s": round(test_line_rate * 4, 3),
            "1024_PPR_signal_frequency_utilization_percent": round(test_line_rate / NI9361_MAX_SIGNAL_HZ * 100, 3),
            "interpretation": "PPR means A-channel cycles per revolution; X4 count rate is four times the A/B signal cycle frequency. The 1 MHz limit applies to input signal frequency, not the X4 decoded count total.",
            "module_allocation": "Two NI-9361 modules remain required for four encoders using A/B/Z position/index signals: two such encoders per module. The exact 5 V vs 24 V SKU and single-ended vs differential wiring depend on the encoder output.",
        },
        "bridge_excitation_screen": {
            "NI9237_internal_excitation_levels_V": [2.5, 3.3, 5.0, 10.0],
            "NI9237_internal_excitation_power_limit_per_module_mW": 150.0,
            "example_bridge_resistance_ohm": BRIDGE_RESISTANCE_OHM,
            "formula": "P_total = number_of_bridges * Vexcitation^2 / R_bridge; full-bridge R is the bridge element resistance. Half/quarter-bridge wiring uses a different effective resistance; use the actual sensor wiring.",
            "interpretation": "A hypothetical four-channel 350 ohm full-bridge bank at 3.3 V consumes about 124.46 mW; at 5 V it would exceed 150 mW and NI may reduce internal excitation. This example does not assert that any selected sensor is 350 ohm.",
        },
        "open_interface_gates": [
            "load-cell model, bridge resistance, mV/V sensitivity and rated excitation unknown",
            "torque transducer output type and rotary telemetry unknown",
            "encoder model, PPR, output logic and line-driver type unknown",
            "motor winding temperature sensor type unknown; NI-9213 is thermocouple-only",
            "drive digital output levels and source/sink polarity unknown",
            "VBUS/IBUS transducer isolation and voltage scaling unknown",
            "phase-current bandwidth and PWM spectrum unknown",
            "host Ubuntu 26.04.1 is not listed in NI Linux Drivers 2026 Q4 supported Ubuntu matrix",
        ],
        "outputs": {
            "wiring_map": str(WIRING.relative_to(ROOT)),
            "encoder_envelope": str(ENCODER_OUT.relative_to(ROOT)),
            "bridge_excitation_examples": str(EXCITATION_OUT.relative_to(ROOT)),
            "report": str(REPORT_OUT.relative_to(ROOT)),
        },
        "decision_gates": {
            "sensor_models_and_datasheets_received": False,
            "load_cell_bridge_excitation_budget_verified": False,
            "torque_sensor_signal_interface_verified": False,
            "encoder_output_type_and_PPR_verified": False,
            "NI9361_variant_selected": False,
            "NI9237_connector_and_excitation_variant_selected": False,
            "NI9213_thermocouple_type_and_channel_rate_verified": False,
            "digital_signal_levels_and_polarity_verified": False,
            "VBUS_IBUS_isolation_and_scaling_verified": False,
            "phase_current_bandwidth_requirement_defined": False,
            "host_OS_driver_compatibility_confirmed": False,
            "wiring_review_signed": False,
            "calibration_completed": False,
            "physical_test_authorized": False,
        },
        "limitations": [
            "All encoder speeds are model or preliminary range values, not measured operation.",
            "PPR sweep is a frequency compatibility screen, not an encoder selection or accuracy analysis.",
            "Bridge power examples assume full-bridge resistance only and do not establish sensor compatibility.",
            "No physical wiring, purchase, calibration or test is authorized.",
        ],
    }
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{report['status']}: {len(wiring)} channels, "
        f"{len(encoder_rows)} encoder cases, {len(excitation_rows)} excitation cases"
    )
    print(
        f"1024 PPR at {MOTOR_MAX_MECHANICAL_RPM:.0f} rpm: "
        f"{test_line_rate:.1f} Hz per A/B, {test_line_rate * 4:.1f} X4 counts/s"
    )
    return report


if __name__ == "__main__":
    build()
