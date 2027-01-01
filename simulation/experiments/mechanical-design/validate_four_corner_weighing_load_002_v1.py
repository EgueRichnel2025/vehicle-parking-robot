#!/usr/bin/env python3
"""Validate four-corner weighing evidence; never infer physical design loads."""
from __future__ import annotations

import argparse
import json
import math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "cad/reports/robot/four_corner_weighing_load_002_template_v1.json"
REPORT = ROOT / "cad/reports/robot/four_corner_weighing_load_002_validation_v1.json"
CORNERS = ("front_left", "front_right", "rear_left", "rear_right")
CONTEXT = (
    "vehicle_build_id",
    "robot_assembly_id",
    "assembly_revision",
    "weighing_date",
    "operator_id",
    "vehicle_configuration",
    "payload_state",
    "fuel_or_battery_state",
    "tire_pressure_record",
    "floor_level_evidence_ref",
)


def build_template() -> dict:
    return {
        "schema_id": "four_corner_weighing_load_002_v1",
        "schema_version": 1,
        "record_status": "NOT_MEASURED",
        "authority": "LOAD_CAPTURE_ONLY_NOT_DESIGN_AUTHORITY",
        "context": {key: None for key in CONTEXT},
        "scale_setup": {
            "scale_ids": {corner: None for corner in CORNERS},
            "calibration_certificate_refs": {corner: None for corner in CORNERS},
            "calibration_valid_on_weighing_date": {corner: None for corner in CORNERS},
            "capacity_per_scale_kg": {corner: None for corner in CORNERS},
            "resolution_kg": {corner: None for corner in CORNERS},
            "zero_check_evidence_refs": {corner: None for corner in CORNERS},
            "leveling_method": None,
            "simultaneous_setup_evidence_ref": None,
        },
        "corner_reactions": {
            corner: {
                "status": "not_measured",
                "unit": "kg",
                "readings": [None, None, None],
                "instrument_id": None,
                "calibration_certificate_ref": None,
                "expanded_uncertainty_kg": None,
                "position_evidence_ref": None,
                "readings_evidence_ref": None,
                "reading_round_ids": [None, None, None],
            }
            for corner in CORNERS
        },
        "mass_reference_comparison": {
            "reference_record_ref": None,
            "reference_mass_kg": None,
            "configuration_and_payload_match_evidence_ref": None,
            "comparison_note": None,
        },
        "capture_rules": {
            "minimum_independent_readings_per_corner": 3,
            "note": (
                "Use four uniquely identified scales simultaneously on a level floor. Calibration "
                "must be valid on the weighing date; record a zero-check evidence reference for "
                "each scale. Capture each reading round across all four corners using the same "
                "ordered round IDs. Preserve the vehicle configuration and payload. Repeated "
                "readings are repeatability evidence, not a substitute for calibration."
            ),
        },
    }


def nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def finite(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def valid_iso_date(value: object) -> bool:
    if not nonempty(value):
        return False
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return False
    return parsed.isoformat() == value


def is_empty_template(data: dict) -> bool:
    if data.get("record_status") != "NOT_MEASURED":
        return False
    context = data.get("context")
    setup = data.get("scale_setup")
    reactions = data.get("corner_reactions")
    comparison = data.get("mass_reference_comparison")
    if not all(isinstance(value, dict) for value in (context, setup, reactions, comparison)):
        return False
    if set(context) != set(CONTEXT):
        return False
    if any(context.get(key) is not None for key in CONTEXT):
        return False
    for field in (
        "scale_ids",
        "calibration_certificate_refs",
        "calibration_valid_on_weighing_date",
        "capacity_per_scale_kg",
        "resolution_kg",
        "zero_check_evidence_refs",
    ):
        mapping = setup.get(field)
        if not isinstance(mapping, dict) or set(mapping) != set(CORNERS):
            return False
        if any(mapping.get(corner) is not None for corner in CORNERS):
            return False
    if setup.get("leveling_method") is not None or setup.get(
        "simultaneous_setup_evidence_ref"
    ) is not None:
        return False
    if set(reactions) != set(CORNERS):
        return False
    for corner in CORNERS:
        item = reactions.get(corner)
        if not isinstance(item, dict):
            return False
        if item.get("status") != "not_measured" or item.get("unit") != "kg":
            return False
        if item.get("readings") != [None, None, None]:
            return False
        for field in (
            "instrument_id",
            "calibration_certificate_ref",
            "expanded_uncertainty_kg",
            "position_evidence_ref",
            "readings_evidence_ref",
        ):
            if item.get(field) is not None:
                return False
        if item.get("reading_round_ids") != [None, None, None]:
            return False
    comparison_fields = {
        "reference_record_ref",
        "reference_mass_kg",
        "configuration_and_payload_match_evidence_ref",
        "comparison_note",
    }
    return (
        set(comparison) == comparison_fields
        and all(comparison.get(key) is None for key in comparison_fields)
    )


def validate(data: object) -> dict:
    if not isinstance(data, dict) or data.get("schema_id") != "four_corner_weighing_load_002_v1":
        return {
            "status": "INVALID",
            "issues": ["schema_id mismatch"],
            "physical_acceptance": False,
            "load_case_approval": False,
            "wheel_sizing_authorized": False,
            "design_authorized": False,
        }

    issues: list[str] = []
    if data.get("record_status") not in ("NOT_MEASURED", "MEASURED"):
        issues.append("record_status: use NOT_MEASURED or MEASURED")
    context = data.get("context")
    if not isinstance(context, dict):
        context = {}
        issues.append("context: object required")
    for key in CONTEXT:
        if not nonempty(context.get(key)):
            issues.append(f"context.{key}: required")
    if nonempty(context.get("weighing_date")) and not valid_iso_date(context.get("weighing_date")):
        issues.append("context.weighing_date: valid ISO date required")

    setup = data.get("scale_setup")
    if not isinstance(setup, dict):
        setup = {}
        issues.append("scale_setup: object required")

    mappings: dict[str, dict] = {}
    for field in (
        "scale_ids",
        "calibration_certificate_refs",
        "calibration_valid_on_weighing_date",
        "capacity_per_scale_kg",
        "resolution_kg",
        "zero_check_evidence_refs",
    ):
        value = setup.get(field)
        if not isinstance(value, dict):
            value = {}
            issues.append(f"scale_setup.{field}: corner mapping required")
        else:
            if set(value) != set(CORNERS):
                issues.append(f"scale_setup.{field}: exactly four expected corner keys required")
        mappings[field] = value

    scale_ids = [mappings["scale_ids"].get(corner) for corner in CORNERS]
    if all(nonempty(value) for value in scale_ids) and len(set(scale_ids)) != len(CORNERS):
        issues.append("scale_setup.scale_ids: four distinct scale IDs required")
    for corner in CORNERS:
        if not nonempty(mappings["scale_ids"].get(corner)):
            issues.append(f"scale_setup.scale_ids.{corner}: required")
        if not nonempty(mappings["calibration_certificate_refs"].get(corner)):
            issues.append(f"scale_setup.calibration_certificate_refs.{corner}: required")
        if mappings["calibration_valid_on_weighing_date"].get(corner) is not True:
            issues.append(
                f"scale_setup.calibration_valid_on_weighing_date.{corner}: must be true"
            )
        capacity = mappings["capacity_per_scale_kg"].get(corner)
        resolution = mappings["resolution_kg"].get(corner)
        if not finite(capacity) or capacity <= 0:
            issues.append(
                f"scale_setup.capacity_per_scale_kg.{corner}: positive finite value required"
            )
        if not finite(resolution) or resolution <= 0:
            issues.append(f"scale_setup.resolution_kg.{corner}: positive finite value required")
        if finite(capacity) and finite(resolution) and resolution > capacity:
            issues.append(f"scale_setup.{corner}: resolution cannot exceed scale capacity")
        if not nonempty(mappings["zero_check_evidence_refs"].get(corner)):
            issues.append(f"scale_setup.zero_check_evidence_refs.{corner}: evidence required")

    if not nonempty(setup.get("leveling_method")):
        issues.append("scale_setup.leveling_method: required")
    if not nonempty(setup.get("simultaneous_setup_evidence_ref")):
        issues.append("scale_setup.simultaneous_setup_evidence_ref: evidence required")

    reactions = data.get("corner_reactions")
    if not isinstance(reactions, dict):
        reactions = {}
        issues.append("corner_reactions: object required")

    if set(reactions) != set(CORNERS):
        issues.append("corner_reactions: exactly four expected corner keys required")

    values: dict[str, float] = {}
    round_ids_by_corner: dict[str, list[str]] = {}
    for corner in CORNERS:
        prefix = corner
        item = reactions.get(corner)
        if not isinstance(item, dict):
            issues.append(f"{prefix}: object required")
            continue
        readings = item.get("readings")
        valid_readings = (
            isinstance(readings, list)
            and len(readings) >= 3
            and all(finite(value) and value > 0 for value in readings)
        )
        if item.get("status") != "measured" or not valid_readings:
            issues.append(f"{prefix}: at least three positive measured readings required")
        if item.get("unit") != "kg":
            issues.append(f"{prefix}: unit must be kg")
        if not nonempty(item.get("instrument_id")) or item.get("instrument_id") != mappings[
            "scale_ids"
        ].get(corner):
            issues.append(f"{prefix}: instrument_id must match assigned scale")
        if not nonempty(item.get("calibration_certificate_ref")) or item.get(
            "calibration_certificate_ref"
        ) != mappings["calibration_certificate_refs"].get(corner):
            issues.append(f"{prefix}: calibration reference must match scale setup")
        uncertainty = item.get("expanded_uncertainty_kg")
        if not finite(uncertainty) or uncertainty < 0:
            issues.append(f"{prefix}: nonnegative finite expanded uncertainty required")
        if not nonempty(item.get("position_evidence_ref")):
            issues.append(f"{prefix}: position evidence required")
        if not nonempty(item.get("readings_evidence_ref")):
            issues.append(f"{prefix}: readings evidence required")
        round_ids = item.get("reading_round_ids")
        if (
            not isinstance(round_ids, list)
            or len(round_ids) != (len(readings) if isinstance(readings, list) else -1)
            or not all(nonempty(round_id) for round_id in round_ids)
        ):
            issues.append(f"{prefix}: one nonempty reading round ID per reading required")
        else:
            round_ids_by_corner[corner] = round_ids
        capacity = mappings["capacity_per_scale_kg"].get(corner)
        if valid_readings and finite(capacity) and any(value > capacity for value in readings):
            issues.append(f"{prefix}: reading exceeds scale capacity")
        if valid_readings:
            values[corner] = sum(readings) / len(readings)

    if len(round_ids_by_corner) == len(CORNERS):
        reference_round_ids = round_ids_by_corner[CORNERS[0]]
        if any(round_ids_by_corner[corner] != reference_round_ids for corner in CORNERS[1:]):
            issues.append(
                "corner_reactions: reading round IDs must match in order "
                "across all four corners"
            )

    comparison = data.get("mass_reference_comparison")
    if not isinstance(comparison, dict):
        comparison = {}
        issues.append("mass_reference_comparison: object required")
    comparison_keys = (
        "reference_record_ref",
        "reference_mass_kg",
        "configuration_and_payload_match_evidence_ref",
        "comparison_note",
    )
    comparison_values = [comparison.get(key) for key in comparison_keys]
    comparison_supplied = any(value is not None for value in comparison_values)
    mass_comparison = {
        "status": "NOT_PROVIDED",
        "reference_record_ref": None,
        "reference_mass_kg": None,
        "measured_minus_reference_kg": None,
        "absolute_difference_kg": None,
        "disposition": "NO_TOLERANCE_OR_ACCEPTANCE_CRITERION_APPLIED",
    }
    if comparison_supplied:
        for key in (
            "reference_record_ref",
            "configuration_and_payload_match_evidence_ref",
            "comparison_note",
        ):
            if not nonempty(comparison.get(key)):
                issues.append(
                    f"mass_reference_comparison.{key}: required when comparison is used"
                )
        reference_mass = comparison.get("reference_mass_kg")
        if not finite(reference_mass) or reference_mass <= 0:
            issues.append(
                "mass_reference_comparison.reference_mass_kg: positive finite value required"
            )
        else:
            mass_comparison["reference_record_ref"] = comparison.get("reference_record_ref")
            mass_comparison["reference_mass_kg"] = reference_mass
            if len(values) == len(CORNERS):
                measured_total = sum(values.values())
                difference = measured_total - reference_mass
                mass_comparison.update({
                    "status": "REVIEW_REQUIRED",
                    "measured_minus_reference_kg": difference,
                    "absolute_difference_kg": abs(difference),
                })

    empty_template = is_empty_template(data)
    if not empty_template and data.get("record_status") != "MEASURED":
        issues.append("record_status: set to MEASURED when readings or setup data are entered")
    complete = not issues and len(values) == len(CORNERS)
    total = sum(values.values()) if complete else None
    front = (values["front_left"] + values["front_right"]) / total if complete and total else None
    if empty_template:
        status = "TEMPLATE_EMPTY"
        output_issues: list[str] = []
    elif complete:
        status = "COMPLETE_PENDING_ENGINEERING_REVIEW"
        output_issues = []
    else:
        status = "INCOMPLETE"
        output_issues = issues

    return {
        "status": status,
        "issues": output_issues,
        "mean_corner_reactions_kg": values if complete else {},
        "total_measured_mass_kg": total,
        "front_share_fraction": front,
        "synchronized_reading_round_ids": (
            round_ids_by_corner[CORNERS[0]]
            if complete and round_ids_by_corner
            else []
        ),
        "independent_mass_reference_comparison": mass_comparison,
        "physical_acceptance": False,
        "load_case_approval": False,
        "wheel_sizing_authorized": False,
        "design_authorized": False,
        "warning": (
            "Four-corner results describe one measured static state only. A mass-reference delta "
            "is informational and has no automatic tolerance or pass/fail meaning. LOAD-001 source "
            "must match the same vehicle/configuration/payload state. LOAD-003 and LOAD-004 remain "
            "separate gates; no physical acceptance or design authority is granted."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=TEMPLATE)
    parser.add_argument("--output", type=Path, default=REPORT)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    result = validate(data)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    raise SystemExit(
        0
        if result["status"] in ("TEMPLATE_EMPTY", "COMPLETE_PENDING_ENGINEERING_REVIEW")
        else 1
    )


if __name__ == "__main__":
    main()
