#!/usr/bin/env python3
"""Validate LOAD-001 vehicle mass evidence capture without authorizing design."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "cad/reports/robot/vehicle_mass_load_001_capture_template_v1.json"
REPORT = ROOT / "cad/reports/robot/vehicle_mass_load_001_capture_validation_v1.json"
SCHEMA_ID = "vehicle_mass_load_001_v1"
REQUIRED_STATES = {"curb_mass", "operating_payload_mass"}
REVIEW_FIELDS = (
    "reviewer_name",
    "reviewer_qualification",
    "organization",
    "review_date",
    "review_record_ref",
)
VEHICLE_STATE_FIELDS = (
    "fuel_or_battery_state",
    "fluid_state_and_definition",
    "cargo_and_payload_description",
    "installed_accessories_and_options",
    "robot_attachment_state",
    "tire_configuration_and_pressure_ref",
)


def nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def positive_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def valid_iso_date(value: object) -> bool:
    if not nonempty(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def is_blank_record(record: dict) -> bool:
    source = record.get("source", {})
    bridge = record.get("weighbridge", {})
    vehicle_state = record.get("vehicle_state", {})
    if not all(isinstance(value, dict) for value in (source, bridge, vehicle_state)):
        return False
    return (
        record.get("status") == "not_measured"
        and record.get("reported_mass_kg") is None
        and all(source.get(key) is None for key in (
            "method", "evidence_ref", "issuer", "document_date",
            "mass_definition_as_published_or_measured", "build_match_rationale",
            "uncertainty_or_tolerance_basis",
        ))
        and all(bridge.get(key) is None for key in (
            "instrument_id", "calibration_certificate_ref", "calibration_valid_on_measurement_date",
            "capacity_kg", "resolution_kg", "zero_check_evidence_ref", "measurement_date",
            "location_ref", "platform_setup_method", "entire_vehicle_supported_by_platform",
            "expanded_uncertainty_kg",
        ))
        and bridge.get("readings_kg") == [None, None, None]
        and bridge.get("measurement_evidence_refs") == []
        and record.get("state_definition") is None
        and record.get("payload_state_ref") is None
        and all(value is None for value in vehicle_state.values())
    )


def validate(data: object) -> dict:
    if not isinstance(data, dict) or data.get("schema_id") != SCHEMA_ID:
        return {
            "status": "INVALID",
            "issues": ["schema_id mismatch"],
            "load_001_evidence_accepted": False,
            "wheel_sizing_authorized": False,
            "design_authorized": False,
        }

    issues: list[str] = []
    context = data.get("vehicle_context")
    if not isinstance(context, dict):
        context = {}
        issues.append("vehicle_context: object required")
    for field in (
        "vehicle_build_id",
        "configuration_revision",
        "vehicle_identity_evidence_ref",
    ):
        if not nonempty(context.get(field)):
            issues.append(f"vehicle_context.{field}: required")

    records = data.get("mass_records")
    if not isinstance(records, list):
        records = []
        issues.append("mass_records: array required")

    record_ids: set[str] = set()
    state_counts = {state: 0 for state in REQUIRED_STATES}
    complete_count = 0
    derived_masses: list[dict] = []
    blank_records = True

    for index, record in enumerate(records):
        prefix = f"mass_records[{index}]"
        if not isinstance(record, dict):
            issues.append(f"{prefix}: object required")
            blank_records = False
            continue

        record_id = record.get("record_id")
        if not nonempty(record_id):
            issues.append(f"{prefix}.record_id: required")
        elif record_id in record_ids:
            issues.append(f"{prefix}.record_id: duplicate")
        else:
            record_ids.add(record_id)

        state = record.get("mass_state")
        if state not in REQUIRED_STATES:
            issues.append(f"{prefix}.mass_state: unsupported state")
            blank_records = False
        else:
            state_counts[state] += 1

        if is_blank_record(record):
            continue
        blank_records = False

        for field in ("state_definition", "payload_state_ref"):
            if not nonempty(record.get(field)):
                issues.append(f"{prefix}.{field}: required")
        if record.get("status") != "captured":
            issues.append(f"{prefix}.status: must be captured when data are entered")

        source = record.get("source")
        if not isinstance(source, dict):
            source = {}
            issues.append(f"{prefix}.source: object required")
        method = source.get("method")
        for field in (
            "evidence_ref",
            "issuer",
            "mass_definition_as_published_or_measured",
            "build_match_rationale",
            "uncertainty_or_tolerance_basis",
        ):
            if not nonempty(source.get(field)):
                issues.append(f"{prefix}.source.{field}: required")

        if method == "oem_build_record":
            if not positive_number(record.get("reported_mass_kg")):
                issues.append(f"{prefix}.reported_mass_kg: positive OEM mass required")
            if not valid_iso_date(source.get("document_date")):
                issues.append(f"{prefix}.source.document_date: valid ISO date required")
            bridge = record.get("weighbridge", {})
            if not isinstance(bridge, dict):
                issues.append(f"{prefix}.weighbridge: object required")
            else:
                bridge_has_data = any(
                    bridge.get(field) is not None
                    for field in (
                        "instrument_id",
                        "calibration_certificate_ref",
                        "calibration_valid_on_measurement_date",
                        "capacity_kg",
                        "resolution_kg",
                        "zero_check_evidence_ref",
                        "measurement_date",
                        "location_ref",
                        "platform_setup_method",
                        "entire_vehicle_supported_by_platform",
                        "expanded_uncertainty_kg",
                    )
                ) or bridge.get("readings_kg") != [None, None, None] or bool(
                    bridge.get("measurement_evidence_refs")
                )
                if bridge_has_data:
                    issues.append(f"{prefix}: OEM source must not mix in weighbridge fields")
            derived_masses.append({
                "record_id": record_id,
                "mass_state": state,
                "mass_kg": record.get("reported_mass_kg"),
                "basis": "OEM_BUILD_SPECIFIC_RECORD",
            })
        elif method == "calibrated_weighbridge":
            if record.get("reported_mass_kg") is not None:
                issues.append(
                    f"{prefix}.reported_mass_kg: leave null; mass is derived from readings"
                )
            bridge = record.get("weighbridge")
            if not isinstance(bridge, dict):
                bridge = {}
                issues.append(f"{prefix}.weighbridge: object required")
            for field in (
                "instrument_id",
                "calibration_certificate_ref",
                "zero_check_evidence_ref",
                "location_ref",
                "platform_setup_method",
            ):
                if not nonempty(bridge.get(field)):
                    issues.append(f"{prefix}.weighbridge.{field}: required")
            if bridge.get("calibration_valid_on_measurement_date") is not True:
                issues.append(
                    f"{prefix}.weighbridge.calibration_valid_on_measurement_date: must be true"
                )
            if not positive_number(bridge.get("capacity_kg")):
                issues.append(f"{prefix}.weighbridge.capacity_kg: positive capacity required")
            if not positive_number(bridge.get("resolution_kg")):
                issues.append(f"{prefix}.weighbridge.resolution_kg: positive resolution required")
            if not positive_number(bridge.get("expanded_uncertainty_kg")):
                issues.append(
                    f"{prefix}.weighbridge.expanded_uncertainty_kg: positive uncertainty required"
                )
            if bridge.get("entire_vehicle_supported_by_platform") is not True:
                issues.append(
                    f"{prefix}.weighbridge.entire_vehicle_supported_by_platform: must be true"
                )
            if not valid_iso_date(bridge.get("measurement_date")):
                issues.append(f"{prefix}.weighbridge.measurement_date: valid ISO date required")
            readings = bridge.get("readings_kg")
            valid_readings = (
                isinstance(readings, list)
                and len(readings) >= 3
                and all(positive_number(value) for value in readings)
            )
            if not valid_readings:
                issues.append(
                    f"{prefix}.weighbridge.readings_kg: at least three positive "
                    "independent readings required"
                )
            evidence_refs = bridge.get("measurement_evidence_refs")
            if not isinstance(evidence_refs, list) or not evidence_refs or not all(
                nonempty(ref) for ref in evidence_refs
            ):
                issues.append(f"{prefix}.weighbridge.measurement_evidence_refs: evidence required")
            if valid_readings and positive_number(bridge.get("capacity_kg")):
                if any(value > bridge["capacity_kg"] for value in readings):
                    issues.append(f"{prefix}.weighbridge.readings_kg: scale capacity exceeded")
            if valid_readings:
                mean = sum(readings) / len(readings)
                derived_masses.append({
                    "record_id": record_id,
                    "mass_state": state,
                    "mass_kg": mean,
                    "basis": "CALIBRATED_WEIGHBRIDGE_MEAN",
                    "reading_count": len(readings),
                    "expanded_uncertainty_kg": bridge.get("expanded_uncertainty_kg"),
                })
        else:
            issues.append(f"{prefix}.source.method: use oem_build_record or calibrated_weighbridge")

        vehicle_state = record.get("vehicle_state")
        if not isinstance(vehicle_state, dict):
            vehicle_state = {}
            issues.append(f"{prefix}.vehicle_state: object required")
        for field in VEHICLE_STATE_FIELDS:
            if not nonempty(vehicle_state.get(field)):
                issues.append(f"{prefix}.vehicle_state.{field}: required")
        occupants = vehicle_state.get("occupant_count")
        if not isinstance(occupants, int) or isinstance(occupants, bool) or occupants < 0:
            issues.append(f"{prefix}.vehicle_state.occupant_count: non-negative integer required")

        if not any(issue.startswith(prefix) for issue in issues):
            complete_count += 1

    if state_counts["curb_mass"] < 1:
        issues.append("mass_records: at least one curb_mass record required")
    if state_counts["operating_payload_mass"] < 1:
        issues.append("mass_records: at least one operating_payload_mass record required")

    review = data.get("review")
    if not isinstance(review, dict):
        review = {}
        issues.append("review: object required")
    review_state = review.get("state", "pending")
    if review_state not in ("pending", "accepted", "rejected"):
        issues.append("review.state: invalid review state")
    if review_state in ("accepted", "rejected"):
        for field in REVIEW_FIELDS:
            value = review.get(field)
            valid = valid_iso_date(value) if field == "review_date" else nonempty(value)
            if not valid:
                issues.append(f"review.{field}: valid reviewer record required")

    records_complete = (
        complete_count == len(records)
        and state_counts["curb_mass"] >= 1
        and state_counts["operating_payload_mass"] >= 1
        and len(derived_masses) == len(records)
    )
    expected_template_records = {
        "LOAD-001-CURB-001": "curb_mass",
        "LOAD-001-OPERATING-001": "operating_payload_mass",
    }
    empty_template = (
        data.get("record_status") == "NOT_MEASURED"
        and len(records) == 2
        and blank_records
        and len(record_ids) == 2
        and all(
            isinstance(record, dict)
            and record.get("record_id") in expected_template_records
            and record.get("mass_state") == expected_template_records[record.get("record_id")]
            and record.get("status") == "not_measured"
            for record in records
        )
        and all(value is None for value in context.values())
        and review_state == "pending"
    )
    if empty_template:
        status = "TEMPLATE_EMPTY"
    elif records_complete and not issues and review_state == "accepted":
        status = "EVIDENCE_REVIEWED_NOT_DESIGN_APPROVED"
    elif records_complete and review_state == "pending" and not issues:
        status = "COMPLETE_PENDING_INDEPENDENT_REVIEW"
    else:
        status = "INCOMPLETE"

    return {
        "status": status,
        "issues": [] if empty_template else issues,
        "required_mass_state_types": sorted(REQUIRED_STATES),
        "captured_record_count": complete_count,
        "required_record_count": len(records),
        "curb_mass_record_count": state_counts["curb_mass"],
        "operating_payload_mass_record_count": state_counts["operating_payload_mass"],
        "derived_mass_records": derived_masses,
        "review_state": review_state,
        "load_001_evidence_accepted": status == "EVIDENCE_REVIEWED_NOT_DESIGN_APPROVED",
        "load_002_four_corner_reactions_accepted": False,
        "load_003_centre_of_gravity_accepted": False,
        "load_004_load_cases_approved": False,
        "wheel_sizing_authorized": False,
        "component_sizing_authorized": False,
        "structural_fea_authorized": False,
        "fabrication_authorized": False,
        "physical_operation_authorized": False,
        "design_authorized": False,
        "warning": (
            "Total mass evidence does not establish axle/corner reactions or centre of gravity. "
            "LOAD-002, LOAD-003 and LOAD-004 remain separate gates; this report grants no sizing "
            "or design authority. Update the evidence register only after independent review."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=TEMPLATE)
    parser.add_argument("--output", type=Path, default=REPORT)
    args = parser.parse_args()
    result = validate(json.loads(args.input.read_text(encoding="utf-8")))
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if result["status"] not in (
        "TEMPLATE_EMPTY",
        "COMPLETE_PENDING_INDEPENDENT_REVIEW",
        "EVIDENCE_REVIEWED_NOT_DESIGN_APPROVED",
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
