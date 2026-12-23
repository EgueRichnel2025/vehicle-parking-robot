#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the TR24x5 DAQ architecture screen without selecting or approving hardware."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_daq_architecture_screen_v1.json"
SCHEDULE = ROOT / "simulation/inputs/mechanical-design/tr24x5_daq_candidate_module_schedule_v1.csv"
REQUIREMENTS = ROOT / "simulation/inputs/mechanical-design/tr24x5_daq_supplier_requirement_matrix_v1.csv"
PROTOCOL = ROOT / "simulation/inputs/mechanical-design/tr24x5_synchronized_acquisition_protocol_v1.json"
DOC = ROOT / "docs/mechanical/tr24x5-daq-hardware-architecture-screen-v1.md"
OUT_DIR = ROOT / "simulation/results/tr24x5_daq_architecture_screen_v1"
OUT = OUT_DIR / "tr24x5_daq_architecture_audit_v1.json"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    schedule = read_csv(SCHEDULE)
    requirements = read_csv(REQUIREMENTS)
    candidate = data["candidate_A"]
    chassis = candidate["chassis"]
    modules = candidate["modules"]
    module_by_model = {m["model"]: m for m in modules}
    slot_sum = sum(int(m["quantity"]) * int(m["slot_count"]) for m in modules)
    total_slots = int(chassis["slots_total"])
    spare_slots = total_slots - slot_sum
    bridge = module_by_model["NI-9237"]
    voltage = module_by_model["NI-9220"]
    encoder = module_by_model["NI-9361"]
    thermal = module_by_model["NI-9213"]
    digital = module_by_model["NI-9423"]

    base_analog = (
        int(candidate["measured_signal_allocation"]["bridge_inputs"])
        + int(candidate["measured_signal_allocation"]["conditioned_voltage_inputs"])
    )
    maximum_analog = (
        int(candidate["measured_signal_allocation"]["bridge_inputs"])
        + int(candidate["measured_signal_allocation"]["conditioned_voltage_inputs"])
        + int(candidate["measured_signal_allocation"]["optional_conditioned_voltage_inputs"])
    )
    encoder_protocol_target = int(protocol["acquisition_modes"]["complete_drive_cycle"]["encoder_hardware_capture_Hz_minimum"])
    analog_protocol_target = int(protocol["acquisition_modes"]["complete_drive_cycle"]["high_speed_analog_sample_rate_Hz"])
    temp_protocol_target = int(protocol["acquisition_modes"]["complete_drive_cycle"]["temperature_sample_rate_Hz_minimum"])

    checks = {
        "source_status_is_documentary_only": data["status"] == "DOCUMENTARY_ARCHITECTURE_SCREEN_NO_VENDOR_SELECTION_NO_PURCHASE",
        "chassis_slot_count_matches_module_schedule": slot_sum == int(chassis["slots_used"]),
        "chassis_has_nonnegative_expansion_margin": spare_slots >= 1 and spare_slots == int(chassis["slots_spare"]),
        "five_required_bridge_sensors_fit": int(bridge["aggregate_capacity"]) >= 5 and int(bridge["planned_use"]) == 5,
        "maximum_optional_analog_channels_fit": int(voltage["aggregate_capacity"]) >= int(voltage["planned_use"]) and maximum_analog == 14,
        "mandatory_fast_analog_count_is_nine": base_analog == int(data["requirements_basis"]["mandatory_fast_analog_channels"]) == 9,
        "two_9361_modules_cover_four_ABZ_encoders": int(encoder["quantity"]) == 2 and int(encoder["aggregate_capacity"]) == 4,
        "thermal_module_has_nine_channels": int(thermal["aggregate_capacity"]) >= int(thermal["planned_use"]) == 9,
        "thermal_high_speed_mode_exceeds_target": "75 S/s all channels" in thermal["capability_per_module"] and temp_protocol_target == 10,
        "digital_module_has_eight_correlated_inputs": int(digital["aggregate_capacity"]) >= 8 and "correlated" in digital["capability_per_module"].lower(),
        "slot_math_is_seven_modules": slot_sum == 7,
        "supplier_requirement_matrix_has_blockers": len(requirements) >= 20 and any(r["priority"] == "BLOCKER" for r in requirements),
        "all_previous_protocol_rates_are_preserved": analog_protocol_target == 1000 and encoder_protocol_target >= 100000 and temp_protocol_target == 10,
        "no_vendor_or_purchase_gate_is_open": all(v is False for k, v in data["decision_gates"].items() if k in ("daq_vendor_selected", "exact_chassis_sku_selected", "module_skus_finalized", "purchase_authorized")),
        "all_decision_gates_remain_closed": all(v is False for v in data["decision_gates"].values()),
        "safety_boundary_is_explicit": any("not a safety controller" in item.lower() for item in data["safety_boundary"]),
        "architecture_document_exists": DOC.exists(),
        "NI_linux_driver_check_is_open": data["decision_gates"]["current_ubuntu_driver_compatibility_confirmed"] is False,
        "cross_module_skew_check_is_open": data["decision_gates"]["cross_module_analog_skew_verified"] is False,
        "current_project_host_compatibility_gap_is_explicit": (
            data["current_host_environment"]["os_version"] == "26.04.1 LTS"
            and data["current_host_environment"]["NI_official_matrix_ubuntu_26_04_listed"] is False
            and data["decision_gates"]["host_os_listed_in_NI_linux_driver_matrix"] is False
        ),
    }

    result = {
        "schema": "tr24x5_daq_architecture_audit_v1",
        "status": "DAQ_ARCHITECTURE_SCREEN_AUDITED_NO_VENDOR_SELECTION",
        "audit_pass": all(checks.values()),
        "checks": checks,
        "candidate_A": {
            "chassis": chassis["model"],
            "slots_total": total_slots,
            "slots_used": slot_sum,
            "slots_spare": spare_slots,
            "module_count": len(modules),
            "bridge_capacity": int(bridge["aggregate_capacity"]),
            "bridge_required": 5,
            "conditioned_voltage_capacity": int(voltage["aggregate_capacity"]),
            "maximum_fast_analog_channels": maximum_analog,
            "encoder_capacity_with_ABZ": int(encoder["aggregate_capacity"]),
            "temperature_capacity": int(thermal["aggregate_capacity"]),
            "digital_state_capacity": int(digital["aggregate_capacity"]),
        },
        "supplier_requirement_rows": len(requirements),
        "current_host_environment": data["current_host_environment"],
        "unresolved_blockers": [r["requirement_id"] for r in requirements if r["priority"] == "BLOCKER"],
        "decision_gates": data["decision_gates"],
        "limitations": [
            "This audit verifies arithmetic and document consistency only; it does not validate a real vendor configuration.",
            "Cross-module analog skew, hardware timestamps, exact Ubuntu driver support and sensor interface compatibility remain open.",
            "The candidate uses thermocouples; a Pt100/Pt1000 architecture requires an alternate module schedule.",
            "The 1 kHz, 100 us, 100 kHz and 1 ms values remain engineering targets pending manufacturer proof and bench verification.",
            "No physical measurements, purchases, test authorizations or safety approvals are created.",
        ],
        "outputs": {
            "architecture": str(SOURCE.relative_to(ROOT)),
            "module_schedule": str(SCHEDULE.relative_to(ROOT)),
            "supplier_requirements": str(REQUIREMENTS.relative_to(ROOT)),
            "audit": str(OUT.relative_to(ROOT)),
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{result['status']}: audit_pass={result['audit_pass']}, modules={slot_sum}, spare_slots={spare_slots}, blockers={len(result['unresolved_blockers'])}")
    for key, passed in checks.items():
        print(("PASS" if passed else "FAIL"), key)
    return result


if __name__ == "__main__":
    build()
