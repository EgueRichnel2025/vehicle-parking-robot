#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed audit for TR24x5 motor, drive, gearbox and duty intake."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_system_supplier_and_test_intake_v1.json"
VENDOR_CSV = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_vendor_data_request_v1.csv"
MEASUREMENT_CSV = ROOT / "simulation/inputs/mechanical-design/tr24x5_drive_cycle_measurements_template_v1.csv"
OUT_DIR = ROOT / "simulation/results/tr24x5_drive_system_supplier_and_test_intake_v1"
OUT = OUT_DIR / "tr24x5_drive_system_supplier_and_test_intake_audit_v1.json"

REQUIRED = {
    "system_boundary.application_classification": "application classification",
    "system_boundary.motor_technology": "motor technology",
    "system_boundary.supply_architecture": "supply architecture",
    "system_boundary.battery_or_dc_bus_min_voltage_V": "minimum bus voltage",
    "system_boundary.battery_or_dc_bus_nominal_voltage_V": "nominal bus voltage",
    "system_boundary.battery_or_dc_bus_max_voltage_V": "maximum bus voltage",
    "motor.manufacturer": "motor manufacturer",
    "motor.exact_model_and_variant": "motor model",
    "motor.datasheet_revision_and_date": "motor datasheet revision",
    "motor.rated_voltage_V": "motor rated voltage",
    "motor.rated_speed_rpm": "motor rated speed",
    "motor.rated_continuous_torque_Nm": "motor continuous torque",
    "motor.peak_torque_Nm": "motor peak torque",
    "motor.peak_torque_duration_s": "motor peak duration",
    "motor.torque_speed_curve_reference": "motor torque-speed curve",
    "motor.rotor_inertia_kg_m2": "motor rotor inertia",
    "motor.thermal_class_and_temperature_limits": "motor thermal limits",
    "motor.cooling_method_and_conditions": "motor cooling conditions",
    "motor.encoder_type_resolution_and_interface": "motor feedback specification",
    "drive_controller.exact_model_and_firmware": "drive model and firmware",
    "drive_controller.dc_bus_operating_range_V": "drive bus range",
    "drive_controller.continuous_output_current_A": "drive continuous current",
    "drive_controller.peak_output_current_A_and_duration": "drive peak current and duration",
    "drive_controller.regenerative_energy_handling": "regeneration handling",
    "gearbox.manufacturer": "gearbox manufacturer",
    "gearbox.exact_model_and_variant": "gearbox model",
    "gearbox.nominal_ratio": "gearbox ratio",
    "gearbox.continuous_output_torque_Nm": "gearbox continuous torque",
    "gearbox.peak_output_torque_Nm_and_duration": "gearbox peak rating",
    "gearbox.maximum_input_speed_rpm": "gearbox input speed",
    "gearbox.maximum_output_speed_rpm": "gearbox output speed",
    "gearbox.efficiency_data_by_speed_and_load": "gearbox efficiency",
    "distribution_transmission.architecture": "distribution architecture",
    "distribution_transmission.overall_ratio_motor_to_screw": "overall transmission ratio",
    "brake_and_load_holding.holding_architecture": "load holding architecture",
    "brake_and_load_holding.behavior_on_power_loss": "power loss behavior",
    "operating_duty.approved_cycle_definition": "approved operating cycle",
    "operating_duty.lift_profile_position_speed_acceleration": "lift profile",
    "operating_duty.lowering_profile_position_speed_acceleration": "lowering profile",
    "operating_duty.hold_state_duration_and_power": "holding state",
    "operating_duty.cycles_per_hour_peak_and_average": "peak and average cycles",
    "operating_duty.motor_rms_or_equivalent_thermal_load_calculation": "thermal load calculation",
    "physical_test_intake.risk_assessment_and_approved_test_procedure": "approved test procedure",
    "physical_test_intake.instrumentation_and_calibration_register": "instrument calibration register",
}

GATE_KEYS = (
    "application_classification_confirmed", "motor_selected", "drive_controller_selected",
    "gearbox_selected", "distribution_architecture_selected", "brake_and_mechanical_lock_validated",
    "duty_cycle_approved", "manufacturer_torque_speed_envelope_verified",
    "thermal_capacity_verified", "power_loss_behavior_verified", "physical_drive_test_completed",
    "operating_actions_quantified", "load_combinations_authorized", "dimensioning_authorized",
    "local_fea_authorized", "fabrication_release", "loading_release",
)

def value_at(data: dict, dotted: str):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value

def filled(value) -> bool:
    return value is not None and value != "" and value != [] and value != {}

def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    missing = [
        {"field": path, "description": description}
        for path, description in REQUIRED.items()
        if not filled(value_at(data, path))
    ]
    with VENDOR_CSV.open(encoding="utf-8", newline="") as handle:
        vendor_rows = list(csv.DictReader(handle))
    with MEASUREMENT_CSV.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        measurement_header = reader.fieldnames or []
        measurement_rows = list(reader)
    references = data.get("reference_document_screen", [])
    missing_reference_metadata = [
        item.get("id") for item in references
        if not all(item.get(key) for key in ("reference", "title", "official_url"))
    ]
    pending_reference_scope = [
        item.get("id") for item in references
        if item.get("applicability_decision") == "NOT_ASSESSED"
    ]
    unexpected_reference_decisions = [
        item.get("id") for item in references
        if item.get("applicability_decision") not in ("NOT_ASSESSED",)
    ]
    gates = data.get("decision_gates", {})
    gate_issues = [key for key in GATE_KEYS if gates.get(key) is not False]
    result = {
        "schema": "tr24x5_drive_system_supplier_and_test_intake_audit_v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "intake_status": data.get("status", "UNKNOWN"),
        "required_field_count": len(REQUIRED),
        "completed_required_field_count": len(REQUIRED) - len(missing),
        "missing_required_fields": missing,
        "vendor_request_line_count": len(vendor_rows),
        "measurement_template_column_count": len(measurement_header),
        "measurement_template_row_count": len(measurement_rows),
        "measurement_template_has_data": bool(measurement_rows),
        "reference_document_count": len(references),
        "reference_document_scope_pending_ids": pending_reference_scope,
        "reference_document_scope_pending_count": len(pending_reference_scope),
        "missing_reference_metadata": missing_reference_metadata,
        "unexpected_reference_decisions": unexpected_reference_decisions,
        "decision_gate_issues": gate_issues,
        "intake_completeness": "INCOMPLETE" if missing else "INPUTS_COMPLETE_FOR_INDEPENDENT_REVIEW_ONLY",
        "reference_scope_status": "NOT_ASSESSED" if pending_reference_scope else "REVIEW_REQUIRED",
        "motor_selection_authorized": False,
        "drive_selection_authorized": False,
        "gearbox_selection_authorized": False,
        "duty_cycle_approval": False,
        "physical_test_completion_claimed": bool(measurement_rows),
        "load_combinations_authorized": False,
        "dimensioning_authorized": False,
        "local_fea_authorized": False,
        "fabrication_release": False,
        "loading_release": False,
        "limitations": [
            "This audit checks intake completeness only; it does not verify manufacturer claims or technical compatibility.",
            "An empty measurement template is intentional and is not evidence that a test was performed.",
            "Reference standards are a screening list, not a declared design basis or applicability decision.",
            "No motor, controller, gearbox, ratio, brake, duty cycle or safety architecture is selected.",
            "The final cycle and thermal load must be assessed against the exact manufacturer's torque-speed and duty data.",
            "No load combination, engineering dimensioning, FEA, fabrication or loading authorization is created."
        ]
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['intake_completeness']}: "
        f"{result['completed_required_field_count']}/{result['required_field_count']} required fields; "
        f"{len(vendor_rows)} vendor requests; {len(measurement_header)} measurement columns; "
        f"{len(measurement_rows)} measurement rows; "
        f"{len(pending_reference_scope)}/{len(references)} reference scopes not assessed"
    )
    return result

if __name__ == "__main__":
    build()
