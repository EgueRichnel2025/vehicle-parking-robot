#!/usr/bin/env python3
"""Validate LOAD-003 mass-property evidence capture without authorizing design."""
from __future__ import annotations

import argparse
import json
import math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = ROOT / "cad/reports/robot/load_003_mass_properties_capture_template_v1.json"
REPORT = ROOT / "cad/reports/robot/load_003_mass_properties_capture_validation_v1.json"
SCHEMA_ID = "load_003_mass_properties_capture_v1"
REQUIRED_ENTITY_TYPES = {"vehicle", "robot_system"}
ALLOWED_ENTITY_TYPES = REQUIRED_ENTITY_TYPES | {
    "robot_platform",
    "combined_vehicle_robot",
    "payload",
}
SOURCE_METHODS = {
    "oem_build_specific_mass_properties",
    "qualified_measurement_report",
    "qualified_calculation_report",
}
DISTRIBUTION_METHODS = {"component_mass_ledger", "qualified_distribution_report"}
CONTEXT_FIELDS = (
    "scope_definition_ref",
    "vehicle_build_id",
    "vehicle_configuration_revision",
    "robot_assembly_id",
    "robot_assembly_revision",
    "mission_or_load_state_scope_ref",
)
REVIEW_FIELDS = (
    "reviewer_name",
    "reviewer_qualification",
    "organization",
    "review_date",
    "review_record_ref",
)
REVIEW_CHECKLIST_FIELDS = (
    "configuration_identity_verified",
    "load_state_match_verified",
    "coordinate_frame_and_datums_verified",
    "source_method_and_report_verified",
    "mass_value_and_uncertainty_verified",
    "cg_coordinates_and_axis_uncertainties_verified",
    "mass_distribution_completeness_verified",
    "exclusions_and_unresolved_items_reviewed",
    "uncertainty_and_sensitivity_reviewed",
    "load_001_load_002_scope_consistency_reviewed",
)
COORDINATES = ("x_m", "y_m", "z_m")
UNCERTAINTY_FIELDS = (
    "expanded_uncertainty_x_m",
    "expanded_uncertainty_y_m",
    "expanded_uncertainty_z_m",
)


def nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def finite(value: object) -> bool:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def positive(value: object) -> bool:
    return finite(value) and value > 0


def nonnegative(value: object) -> bool:
    return finite(value) and value >= 0


def valid_iso_date(value: object) -> bool:
    if not nonempty(value):
        return False
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return False
    return parsed.isoformat() == value


def blank_study_context(context: object) -> bool:
    return (
        isinstance(context, dict)
        and set(context) == set(CONTEXT_FIELDS) | {"coordinate_convention_ref"}
        and all(context.get(field) is None for field in CONTEXT_FIELDS)
        and context.get("coordinate_convention_ref")
        == "docs/project/specifications/units-frames-and-naming-conventions-v1.md"
    )


def is_empty_template(data: dict) -> bool:
    return (
        data.get("record_status") == "NOT_ESTABLISHED"
        and data.get("required_entity_types") == ["vehicle", "robot_system"]
        and data.get("records") == []
        and blank_study_context(data.get("study_context"))
    )


def validate_component(component: object, prefix: str, frame_id: str, issues: list[str]) -> None:
    if not isinstance(component, dict):
        issues.append(f"{prefix}: object required")
        return
    for field in ("component_id", "description", "source_evidence_ref", "uncertainty_basis_ref"):
        if not nonempty(component.get(field)):
            issues.append(f"{prefix}.{field}: required")
    if component.get("reference_frame_id") != frame_id:
        issues.append(
            f"{prefix}.reference_frame_id: must match entity reference frame"
        )
    if not positive(component.get("mass_kg")):
        issues.append(f"{prefix}.mass_kg: positive finite mass required")
    if not nonnegative(component.get("expanded_mass_uncertainty_kg")):
        issues.append(
            f"{prefix}.expanded_mass_uncertainty_kg: "
            "nonnegative finite uncertainty required"
        )
    for axis in COORDINATES:
        if not finite(component.get(f"cg_{axis}")):
            issues.append(f"{prefix}.cg_{axis}: finite coordinate required")
    for axis in ("x", "y", "z"):
        field = f"expanded_cg_uncertainty_{axis}_m"
        if not nonnegative(component.get(field)):
            issues.append(f"{prefix}.{field}: nonnegative finite uncertainty required")


def validate_record(
    record: object, index: int, study_context: dict, issues: list[str]
) -> tuple[str | None, bool]:
    prefix = f"records[{index}]"
    if not isinstance(record, dict):
        issues.append(f"{prefix}: object required")
        return None, False

    record_id = record.get("record_id")
    entity_type = record.get("entity_type")
    if not nonempty(record_id):
        issues.append(f"{prefix}.record_id: required")
    if not isinstance(entity_type, str) or entity_type not in ALLOWED_ENTITY_TYPES:
        issues.append(f"{prefix}.entity_type: unsupported entity type")
    for field in (
        "entity_build_or_assembly_id",
        "configuration_revision",
        "load_state_ref",
        "configuration_evidence_ref",
    ):
        if not nonempty(record.get(field)):
            issues.append(f"{prefix}.{field}: required")
    if entity_type == "vehicle":
        if record.get("entity_build_or_assembly_id") != study_context.get("vehicle_build_id"):
            issues.append(
                f"{prefix}.entity_build_or_assembly_id: does not match study vehicle build"
            )
        if record.get("configuration_revision") != study_context.get(
            "vehicle_configuration_revision"
        ):
            issues.append(
                f"{prefix}.configuration_revision: does not match study vehicle revision"
            )
    elif entity_type == "robot_system":
        if record.get("entity_build_or_assembly_id") != study_context.get("robot_assembly_id"):
            issues.append(
                f"{prefix}.entity_build_or_assembly_id: does not match study robot assembly"
            )
        if record.get("configuration_revision") != study_context.get(
            "robot_assembly_revision"
        ):
            issues.append(
                f"{prefix}.configuration_revision: does not match study robot revision"
            )

    frame = record.get("reference_frame")
    if not isinstance(frame, dict):
        frame = {}
        issues.append(f"{prefix}.reference_frame: object required")
    for field in (
        "frame_id",
        "origin_definition_ref",
        "axis_convention_ref",
        "datum_registration_evidence_ref",
    ):
        if not nonempty(frame.get(field)):
            issues.append(f"{prefix}.reference_frame.{field}: required")
    frame_id = frame.get("frame_id") if nonempty(frame.get("frame_id")) else ""

    mass = record.get("mass_properties")
    if not isinstance(mass, dict):
        mass = {}
        issues.append(f"{prefix}.mass_properties: object required")
    if not positive(mass.get("mass_kg")):
        issues.append(f"{prefix}.mass_properties.mass_kg: positive finite mass required")
    if not nonnegative(mass.get("expanded_mass_uncertainty_kg")):
        issues.append(
            f"{prefix}.mass_properties.expanded_mass_uncertainty_kg: "
            "nonnegative finite uncertainty required"
        )
    if not nonempty(mass.get("mass_uncertainty_basis_ref")):
        issues.append(f"{prefix}.mass_properties.mass_uncertainty_basis_ref: required")

    cg = record.get("center_of_gravity")
    if not isinstance(cg, dict):
        cg = {}
        issues.append(f"{prefix}.center_of_gravity: object required")
    for axis in COORDINATES:
        if not finite(cg.get(axis)):
            issues.append(f"{prefix}.center_of_gravity.{axis}: finite coordinate required")
    if cg.get("frame_id") != frame_id or not nonempty(frame_id):
        issues.append(
            f"{prefix}.center_of_gravity.frame_id: must match declared reference frame"
        )
    for field in UNCERTAINTY_FIELDS:
        if not nonnegative(cg.get(field)):
            issues.append(
                f"{prefix}.center_of_gravity.{field}: "
                "nonnegative finite uncertainty required"
            )
    if not nonempty(cg.get("uncertainty_basis_ref")):
        issues.append(f"{prefix}.center_of_gravity.uncertainty_basis_ref: required")
    refs = cg.get("source_evidence_refs")
    if not isinstance(refs, list) or not refs or not all(nonempty(ref) for ref in refs):
        issues.append(f"{prefix}.center_of_gravity.source_evidence_refs: evidence required")

    source = record.get("source")
    if not isinstance(source, dict):
        source = {}
        issues.append(f"{prefix}.source: object required")
    method = source.get("method_type")
    if not isinstance(method, str) or method not in SOURCE_METHODS:
        issues.append(f"{prefix}.source.method_type: unsupported evidence method")
    for field in (
        "method_description",
        "source_report_ref",
        "uncertainty_method_ref",
        "build_match_rationale",
    ):
        if not nonempty(source.get(field)):
            issues.append(f"{prefix}.source.{field}: required")
    supporting = source.get("supporting_evidence_refs")
    if not isinstance(supporting, list) or not supporting or not all(
        nonempty(ref) for ref in supporting
    ):
        issues.append(f"{prefix}.source.supporting_evidence_refs: evidence required")
    if method == "oem_build_specific_mass_properties":
        if not nonempty(source.get("issuer")):
            issues.append(f"{prefix}.source.issuer: OEM issuer required")
        if not valid_iso_date(source.get("source_document_date")):
            issues.append(f"{prefix}.source.source_document_date: valid ISO date required")
    elif method == "qualified_measurement_report":
        for field in ("method_procedure_ref", "instrumentation_and_calibration_refs"):
            value = source.get(field)
            if field.endswith("refs"):
                valid = (
                    isinstance(value, list)
                    and bool(value)
                    and all(nonempty(ref) for ref in value)
                )
            else:
                valid = nonempty(value)
            if not valid:
                issues.append(f"{prefix}.source.{field}: required for qualified measurement")
    elif method == "qualified_calculation_report":
        for field in ("model_revision_ref", "input_evidence_refs"):
            value = source.get(field)
            if field.endswith("refs"):
                valid = (
                    isinstance(value, list)
                    and bool(value)
                    and all(nonempty(ref) for ref in value)
                )
            else:
                valid = nonempty(value)
            if not valid:
                issues.append(f"{prefix}.source.{field}: required for qualified calculation")

    distribution = record.get("mass_distribution")
    if not isinstance(distribution, dict):
        distribution = {}
        issues.append(f"{prefix}.mass_distribution: object required")
    if distribution.get("status") != "complete":
        issues.append(f"{prefix}.mass_distribution.status: complete inventory or report required")
    distribution_method = distribution.get("method_type")
    if (
        not isinstance(distribution_method, str)
        or distribution_method not in DISTRIBUTION_METHODS
    ):
        issues.append(f"{prefix}.mass_distribution.method_type: unsupported method")
    for field in (
        "inventory_scope_ref",
        "completeness_evidence_ref",
        "unresolved_items_disposition",
    ):
        if not nonempty(distribution.get(field)):
            issues.append(f"{prefix}.mass_distribution.{field}: required")
    components = distribution.get("components")
    if not isinstance(components, list):
        components = []
        issues.append(f"{prefix}.mass_distribution.components: array required")
    if distribution_method == "component_mass_ledger":
        if not components:
            issues.append(
                f"{prefix}.mass_distribution.components: "
                "nonempty component ledger required"
            )
        component_ids: set[str] = set()
        for component_index, component in enumerate(components):
            component_prefix = f"{prefix}.mass_distribution.components[{component_index}]"
            validate_component(component, component_prefix, frame_id, issues)
            if isinstance(component, dict) and nonempty(component.get("component_id")):
                component_id = component["component_id"]
                if component_id in component_ids:
                    issues.append(f"{component_prefix}.component_id: duplicate ID")
                component_ids.add(component_id)
    elif distribution_method == "qualified_distribution_report":
        if not nonempty(distribution.get("distribution_report_ref")):
            issues.append(f"{prefix}.mass_distribution.distribution_report_ref: required")
        if components:
            component_ids: set[str] = set()
            for component_index, component in enumerate(components):
                component_prefix = f"{prefix}.mass_distribution.components[{component_index}]"
                validate_component(component, component_prefix, frame_id, issues)
                if isinstance(component, dict) and nonempty(component.get("component_id")):
                    component_id = component["component_id"]
                    if component_id in component_ids:
                        issues.append(f"{component_prefix}.component_id: duplicate ID")
                    component_ids.add(component_id)

    review = record.get("review")
    if not isinstance(review, dict):
        review = {}
        issues.append(f"{prefix}.review: object required")
    review_state = review.get("state", "pending")
    if review_state not in ("pending", "accepted", "rejected"):
        issues.append(f"{prefix}.review.state: invalid review state")
    if review_state in ("accepted", "rejected"):
        for field in REVIEW_FIELDS:
            value = review.get(field)
            valid = valid_iso_date(value) if field == "review_date" else nonempty(value)
            if not valid:
                issues.append(f"{prefix}.review.{field}: valid review record required")
    if review_state == "accepted":
        checklist = review.get("checklist")
        if not isinstance(checklist, dict):
            checklist = {}
            issues.append(f"{prefix}.review.checklist: object required for acceptance")
        for field in REVIEW_CHECKLIST_FIELDS:
            if checklist.get(field) is not True:
                issues.append(
                    f"{prefix}.review.checklist.{field}: explicit true required for acceptance"
                )

    record_has_issues = any(issue.startswith(prefix) for issue in issues)
    return entity_type if entity_type in ALLOWED_ENTITY_TYPES else None, (
        not record_has_issues and review_state == "accepted"
    )


def validate(data: object) -> dict:
    if not isinstance(data, dict) or data.get("schema_id") != SCHEMA_ID:
        return {
            "status": "INVALID",
            "issues": ["schema_id mismatch"],
            "load_003_evidence_accepted": False,
            "load_case_approval": False,
            "design_authorized": False,
        }

    issues: list[str] = []
    if data.get("record_status") not in ("NOT_ESTABLISHED", "CAPTURE_IN_PROGRESS", "CAPTURED"):
        issues.append("record_status: unsupported state")
    required_types = data.get("required_entity_types")
    if (
        not isinstance(required_types, list)
        or not required_types
        or not all(
            isinstance(entity_type, str) and entity_type in ALLOWED_ENTITY_TYPES
            for entity_type in required_types
        )
        or len(set(required_types)) != len(required_types)
        or not REQUIRED_ENTITY_TYPES.issubset(set(required_types))
    ):
        issues.append("required_entity_types: must include vehicle and robot_system")
        required_types = ["vehicle", "robot_system"]

    study_context = data.get("study_context")
    if not isinstance(study_context, dict):
        study_context = {}
        issues.append("study_context: object required")
    if data.get("records") != [] or data.get("record_status") != "NOT_ESTABLISHED":
        for field in CONTEXT_FIELDS:
            if not nonempty(study_context.get(field)):
                issues.append(f"study_context.{field}: required when records are entered")
    if not nonempty(study_context.get("coordinate_convention_ref")):
        issues.append("study_context.coordinate_convention_ref: required")

    records = data.get("records")
    if not isinstance(records, list):
        records = []
        issues.append("records: array required")

    record_ids: set[str] = set()
    seen_entity_types: set[str] = set()
    accepted_record_count = 0
    for index, record in enumerate(records):
        entity_type, accepted = validate_record(record, index, study_context, issues)
        if entity_type is not None:
            seen_entity_types.add(entity_type)
        if accepted:
            accepted_record_count += 1
        if isinstance(record, dict) and nonempty(record.get("record_id")):
            record_id = record["record_id"]
            if record_id in record_ids:
                issues.append(f"records[{index}].record_id: duplicate ID")
            record_ids.add(record_id)

    for entity_type in required_types:
        if entity_type not in seen_entity_types:
            issues.append(f"records: required entity type {entity_type} is missing")

    empty_template = is_empty_template(data)
    if not empty_template and data.get("record_status") == "NOT_ESTABLISHED":
        issues.append("record_status: set CAPTURE_IN_PROGRESS or CAPTURED when records are entered")
    complete = (
        bool(records)
        and seen_entity_types.issuperset(set(required_types))
        and accepted_record_count == len(records)
        and not issues
        and data.get("record_status") == "CAPTURED"
    )
    pending_complete = (
        bool(records)
        and seen_entity_types.issuperset(set(required_types))
        and not issues
        and all(
            isinstance(record, dict)
            and isinstance(record.get("review"), dict)
            and record["review"].get("state") in ("pending", "accepted")
            for record in records
        )
        and any(
            isinstance(record, dict)
            and isinstance(record.get("review"), dict)
            and record["review"].get("state") == "pending"
            for record in records
        )
        and data.get("record_status") == "CAPTURED"
    )

    if empty_template:
        status = "TEMPLATE_EMPTY"
        output_issues: list[str] = []
    elif complete:
        status = "MASS_PROPERTIES_REVIEWED_NOT_DESIGN_APPROVED"
        output_issues = []
    elif pending_complete:
        status = "COMPLETE_PENDING_INDEPENDENT_REVIEW"
        output_issues = []
    else:
        status = "INCOMPLETE"
        output_issues = issues

    return {
        "status": status,
        "issues": output_issues,
        "required_entity_types": required_types,
        "captured_record_count": len(records),
        "accepted_record_count": accepted_record_count,
        "present_entity_types": sorted(seen_entity_types),
        "load_003_evidence_accepted": complete,
        "load_001_mass_evidence_accepted": False,
        "load_002_corner_reactions_accepted": False,
        "load_004_load_cases_approved": False,
        "component_sizing_authorized": False,
        "wheel_sizing_authorized": False,
        "structural_fea_authorized": False,
        "fabrication_authorized": False,
        "physical_operation_authorized": False,
        "design_authorized": False,
        "warning": (
            "A complete mass-property dossier is evidence only. It does not validate the truth "
            "of cited sources or grant LOAD-004 approval, stability acceptance, component sizing, "
            "structural FEA, fabrication or physical operation. LOAD-001 and LOAD-002 remain "
            "independent evidence gates."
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
        "MASS_PROPERTIES_REVIEWED_NOT_DESIGN_APPROVED",
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
