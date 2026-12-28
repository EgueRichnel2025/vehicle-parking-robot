#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Read-only audit of physical chassis metrology and vehicle-load evidence for compact V2 P1."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
METROLOGY_INPUT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_input_v1.json"
METROLOGY_VALIDATION = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_metrology_validation_v1.json"
MEASURED_ENVELOPE = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_measured_envelope_v1.json"
GEOMETRY_AUDIT = ROOT / "cad/reports/robot/front_arm_v5_chassis_interface_geometry_audit_v1.json"
V5_LOAD_GATE = ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json"
V5_READINESS_GATE = ROOT / "cad/reports/robot/front_arm_v5_mechanical_readiness_gate_v1.json"
WHEEL_LIFT_SIZING = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
WHEEL_LIFT_REPORT = ROOT / "cad/reports/robot/wheel_lift_mechanism_report_v1.json"
VEHICLE_PARAMETERS = ROOT / "docs/project/specifications/vehicle-reference-parameters.md"
VEHICLE_STUDY = ROOT / "docs/project/research/reference-vehicle-study.md"
ARCHITECTURE_DECISION = ROOT / "cad/reports/robot/compact_v2_lifting_architecture_baseline_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_lift_p1_input_readiness_v1.json"

EXPECTED_MEASUREMENT_KEYS = {
    "host.outer_width_y_mm",
    "host.outer_height_z_mm",
    "host.corner_radius_top_inboard_mm",
    "host.corner_radius_top_outboard_mm",
    "host.corner_radius_bottom_inboard_mm",
    "host.corner_radius_bottom_outboard_mm",
    "host.top_surface_flatness_mm",
    "host.top_surface_slope_across_width_mm",
    "host.longitudinal_straightness_mm",
    "mount_zone.usable_length_x_mm",
    "mount_zone.usable_width_y_mm",
    "mount_zone.clearance_above_mm",
    "mount_zone.clearance_below_mm",
    "mount_zone.inboard_clearance_mm",
    "mount_zone.outboard_clearance_mm",
    "mount_zone.distance_to_longeron_end_mm",
    "mount_zone.distance_to_adjacent_crossmember_mm",
}

REQUIRED_LOAD_EVIDENCE = [
    {
        "id": "vehicle_configuration_and_mass",
        "description": "Confirm exact vehicle model/year/trim/market and obtain traceable curb and maximum loaded mass evidence for that configuration.",
        "required_records": ["exact_vehicle_identity", "curb_mass_source_or_measurement", "maximum_loaded_mass_or_GVWR_source", "payload_state_for_operation"],
    },
    {
        "id": "axle_and_wheel_reactions",
        "description": "Obtain measured or OEM-supported front/rear axle reactions and corner/wheel reactions for the defined vehicle load states.",
        "required_records": ["front_axle_reaction", "rear_axle_reaction", "left_right_distribution", "measurement_or_OEM_provenance", "uncertainty_or_tolerance"],
    },
    {
        "id": "centre_of_gravity_and_geometry",
        "description": "Establish centre-of-gravity location/height and the relevant tire, track, wheelbase and suspension geometry for the exact vehicle configuration.",
        "required_records": ["CG_longitudinal_position", "CG_lateral_position", "CG_height", "wheel_and_tire_configuration", "suspension_state"],
    },
    {
        "id": "operational_and_transient_load_cases",
        "description": "Define approved vertical, longitudinal, lateral, overturning, acceleration/deceleration, emergency-stop, uneven-floor and transient cases with explicit provenance and combinations.",
        "required_records": ["vertical_cases", "longitudinal_cases", "lateral_cases", "overturning_cases", "transient_cases", "load_combinations", "approval_record"],
    },
    {
        "id": "asymmetric_sharing_and_single_fault_cases",
        "description": "Establish defensible load-sharing bounds across wheels, arms and platforms, including one-sided/asymmetric support and credible single-fault states.",
        "required_records": ["wheel_sharing_basis", "arm_sharing_basis", "platform_sharing_basis", "one_side_or_one_arm_case", "fault_case_basis"],
    },
    {
        "id": "selected_sidewall_pad_contact",
        "description": "For the selected sidewall-arm baseline, obtain tire-manufacturer or test-supported sidewall contact restrictions and a justified pad contact geometry, normal-pressure distribution and lateral-force envelope.",
        "required_records": ["exact_tire_model_and_size", "manufacturer_sidewall_guidance", "pad_contact_patch", "normal_pressure_basis", "lateral_force_and_slip_basis"],
    },
    {
        "id": "design_criteria_and_review",
        "description": "Record applicable design criteria, load factors, acceptance limits, responsible reviewer and approval state before using loads for sizing.",
        "required_records": ["design_standard_or_basis", "load_factor_rationale", "acceptance_criteria", "reviewer", "review_date", "approval_evidence"],
    },
]

REQUIRED_CHASSIS_EVIDENCE = [
    "identified physical host-member sample or controlled OEM/manufacturer drawing explicitly approved as the design source",
    "section type and complete cross-section geometry; wall faces and thicknesses where applicable",
    "three distinct measurement stations with method, instrument, resolution and expanded uncertainty for each required dimension",
    "material grade/product form and traceable certificate or manufacturer source",
    "mounting-zone dimensions and six-direction clearances referenced to documented datums",
    "at least two traceable photographs or equivalent controlled geometric evidence",
    "explicit drilling and welding permissions (allowed or prohibited), not unknown",
    "engineering review of the evidence and confirmation that the measured host is the actual robot-side load-bearing member",
]


def read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(path)
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected JSON object")
    return value


def mass_range_from_markdown(text: str) -> tuple[float, float] | None:
    match = re.search(r"\|\s*Masse à vide\s*\|\s*([0-9,\s]+)\s*(?:[–—-]|à)\s*([0-9,\s]+)\s*kg", text, re.IGNORECASE)
    if not match:
        return None
    return float(match.group(1).replace(",", "").replace(" ", "")), float(match.group(2).replace(",", "").replace(" ", ""))


def main() -> None:
    metrology_input = read_json(METROLOGY_INPUT)
    metrology_validation = read_json(METROLOGY_VALIDATION)
    measured_envelope = read_json(MEASURED_ENVELOPE)
    geometry_audit = read_json(GEOMETRY_AUDIT)
    load_gate = read_json(V5_LOAD_GATE)
    readiness_gate = read_json(V5_READINESS_GATE)
    wheel_sizing = read_json(WHEEL_LIFT_SIZING)
    wheel_report = read_json(WHEEL_LIFT_REPORT)
    architecture = read_json(ARCHITECTURE_DECISION)
    vehicle_parameters_text = VEHICLE_PARAMETERS.read_text(encoding="utf-8")
    vehicle_study_text = VEHICLE_STUDY.read_text(encoding="utf-8")

    context = metrology_input.get("context", {})
    measurements = metrology_input.get("measurements", {})
    actual_keys = set(measurements)
    missing_definitions = sorted(EXPECTED_MEASUREMENT_KEYS - actual_keys)
    unexpected_definitions = sorted(actual_keys - EXPECTED_MEASUREMENT_KEYS)
    observation_count = 0
    fields_with_observations = []
    for key in sorted(EXPECTED_MEASUREMENT_KEYS & actual_keys):
        item = measurements[key]
        observations = item.get("observations", []) if isinstance(item, dict) else []
        if isinstance(observations, list):
            observation_count += len(observations)
            if observations:
                fields_with_observations.append(key)

    permissions = context.get("attachment_permissions", {})
    material = context.get("material_identification", {})
    photo_refs = context.get("photo_references", [])
    geometry_components = geometry_audit.get("components", {})
    geometry_builder_check = geometry_audit.get("source_builder_line_check", {})
    load_basis = load_gate.get("load_basis", {})
    sizing_assumptions = wheel_sizing.get("assumptions", {})
    vehicle_mass_range = mass_range_from_markdown(vehicle_parameters_text)

    measurement_complete = bool(metrology_validation.get("physical_interface_input_complete"))
    physical_sample_identified = bool(context.get("physical_measurement_available")) and bool(context.get("sample_id"))
    material_identified = (
        isinstance(material, dict)
        and material.get("status") == "identified"
        and bool(material.get("grade"))
        and bool(material.get("evidence"))
    )
    attachment_permissions_resolved = (
        isinstance(permissions, dict)
        and permissions.get("drilling") in {"allowed", "prohibited"}
        and permissions.get("welding") in {"allowed", "prohibited"}
    )
    photo_evidence_complete = isinstance(photo_refs, list) and len(photo_refs) >= 2 and all(isinstance(x, str) and x.strip() for x in photo_refs)

    vehicle_candidate_is_provisional = (
        "Statut : candidats comparés, aucun véhicule définitivement retenu" in vehicle_parameters_text
        or "reste provisoire" in vehicle_study_text.lower()
    )
    se_mass_exact_unconfirmed = "masse exacte SE à confirmer" in vehicle_parameters_text
    mass_assumption = load_basis.get("vehicle_mass_assumption_kg")
    mass_verified = load_basis.get("vehicle_mass_verified") is True
    historical_load_status = load_basis.get("status") == "historical_hypothetical_sensitivity_case_not_verified_vehicle_data"
    legacy_design_name = wheel_report.get("design", "")
    legacy_sizing_assumptions = {
        key: sizing_assumptions.get(key)
        for key in (
            "vehicle_mass_kg",
            "front_static_load_fraction",
            "rear_static_load_fraction",
            "dynamic_factor",
            "arm_load_imbalance_fraction",
            "wedge_angle_deg",
            "wedge_friction_coefficient",
            "steel_grade_assumed",
        )
    }
    legacy_basis_matches_v5_assumption = (
        isinstance(mass_assumption, (int, float))
        and isinstance(legacy_sizing_assumptions["vehicle_mass_kg"], (int, float))
        and abs(float(mass_assumption) - float(legacy_sizing_assumptions["vehicle_mass_kg"])) < 1e-9
    )
    selected_architecture_id = architecture.get("selected_working_baseline", {}).get("architecture_id")
    legacy_load_architecture = legacy_design_name
    load_transfer_reconciled = False

    host_longeron = geometry_components.get("host_longeron", "")
    host_geometry_is_nominal_box = bool(geometry_builder_check.get("uses_vtk_cube_source")) and bool(
        geometry_builder_check.get("no_hollow_section_or_wall_thickness_parameter")
    )

    metrology_open = not measurement_complete or not physical_sample_identified or not material_identified or not attachment_permissions_resolved or not photo_evidence_complete
    load_basis_open = not mass_verified or historical_load_status or vehicle_candidate_is_provisional or se_mass_exact_unconfirmed or not load_transfer_reconciled
    v5_mechanical_gates = readiness_gate.get("blocked_gate_ids", [])
    readiness_gate_rows = readiness_gate.get("gates", [])
    verified_load_gate = next(
        (item for item in readiness_gate_rows if item.get("id") == "verified_design_loads"),
        {},
    )

    blockers = []
    if metrology_open:
        blockers.append({
            "gate_id": "P1_ROBOT_HOST_MEMBER_METROLOGY",
            "status": "BLOCKED",
            "evidence": {
                "measurement_definitions_complete": metrology_validation.get("measurement_definitions_complete"),
                "measurement_definitions_expected": metrology_validation.get("measurement_definitions_expected"),
                "actual_input_definitions": len(actual_keys),
                "missing_definitions": missing_definitions,
                "unexpected_definitions": unexpected_definitions,
                "observations_recorded": observation_count,
                "fields_with_observations": fields_with_observations,
                "physical_sample_identified": physical_sample_identified,
                "sample_id": context.get("sample_id"),
                "structure_type": context.get("structure_type"),
                "material_identified": material_identified,
                "drilling_permission": permissions.get("drilling") if isinstance(permissions, dict) else None,
                "welding_permission": permissions.get("welding") if isinstance(permissions, dict) else None,
                "traceable_photo_count": len(photo_refs) if isinstance(photo_refs, list) else 0,
            },
            "required_evidence": REQUIRED_CHASSIS_EVIDENCE,
        })
    if load_basis_open:
        blockers.append({
            "gate_id": "P1_VERIFIED_VEHICLE_AND_DESIGN_LOAD_BASIS",
            "status": "BLOCKED",
            "evidence": {
                "vehicle_parameters_file": str(VEHICLE_PARAMETERS.relative_to(ROOT)),
                "vehicle_candidate_provisional": vehicle_candidate_is_provisional,
                "candidate_mass_range_kg_across_lineup": list(vehicle_mass_range) if vehicle_mass_range else None,
                "exact_SE_mass_unconfirmed": se_mass_exact_unconfirmed,
                "vehicle_mass_assumption_in_V5_load_gate_kg": mass_assumption,
                "vehicle_mass_verified_in_V5_load_gate": mass_verified,
                "V5_load_basis_status": load_basis.get("status"),
                "legacy_worst_arm_load_N": load_basis.get("vertical_design_load_per_worst_arm_N"),
                "legacy_root_moment_Nm": load_basis.get("nominal_root_moment_Nm"),
                "legacy_pivot_sensitivity_moment_Nm": load_basis.get("pivot_screening_moment_Nm"),
                "legacy_wheel_lift_design_label": legacy_design_name,
                "legacy_wheel_lift_sizing_assumptions": legacy_sizing_assumptions,
                "same_mass_assumption_reused_in_V5_gate": legacy_basis_matches_v5_assumption,
                "load_transfer_reconciled_to_selected_architecture": load_transfer_reconciled,
                "selected_working_architecture_id": selected_architecture_id,
            },
            "required_evidence": REQUIRED_LOAD_EVIDENCE,
        })

    gate_checks = {
        "physical_host_member_measurement_complete": measurement_complete,
        "identified_physical_sample_present": physical_sample_identified,
        "host_material_identified_with_traceable_evidence": material_identified,
        "drilling_and_welding_permissions_resolved": attachment_permissions_resolved,
        "traceable_photos_present": photo_evidence_complete,
        "exact_vehicle_configuration_locked": not vehicle_candidate_is_provisional,
        "exact_SE_vehicle_mass_verified": not se_mass_exact_unconfirmed and mass_verified,
        "approved_vehicle_design_load_cases_present": verified_load_gate.get("status") == "INPUTS_PRESENT",
        "legacy_tread_roller_load_basis_reconciled_to_selected_sidewall_arm": load_transfer_reconciled,
        "P1_chassis_and_load_inputs_complete": not blockers,
    }
    p1_complete = not blockers and all(gate_checks.values())

    report = {
        "schema_version": "1.0",
        "audit": "compact_v2_lift_p1_input_readiness_v1",
        "status": "P1_INPUT_EVIDENCE_READY_FOR_ENGINEERING_REVIEW" if p1_complete else "P1_BLOCKED_PHYSICAL_CHASSIS_METROLOGY_AND_VERIFIED_LOAD_BASIS_MISSING",
        "decision_reference": str((ROOT / "docs/decisions/compact-v2-lifting-architecture-baseline-v1.md").relative_to(ROOT)),
        "scope": "Read-only evidence readiness audit for the compact V2 raised-pivot/telescopic sidewall-arm working baseline; does not size or approve any structure.",
        "selected_working_architecture": {
            "architecture_id": selected_architecture_id,
            "decision_status": architecture.get("status"),
            "decision_document": architecture.get("decision_document"),
        },
        "source_reports": {
            "metrology_input": str(METROLOGY_INPUT.relative_to(ROOT)),
            "metrology_validation": str(METROLOGY_VALIDATION.relative_to(ROOT)),
            "measured_envelope": str(MEASURED_ENVELOPE.relative_to(ROOT)),
            "nominal_geometry_audit": str(GEOMETRY_AUDIT.relative_to(ROOT)),
            "V5_load_path_gate": str(V5_LOAD_GATE.relative_to(ROOT)),
            "V5_mechanical_readiness_gate": str(V5_READINESS_GATE.relative_to(ROOT)),
            "legacy_wheel_lift_sizing": str(WHEEL_LIFT_SIZING.relative_to(ROOT)),
            "legacy_wheel_lift_report": str(WHEEL_LIFT_REPORT.relative_to(ROOT)),
            "vehicle_parameters": str(VEHICLE_PARAMETERS.relative_to(ROOT)),
            "vehicle_study": str(VEHICLE_STUDY.relative_to(ROOT)),
        },
        "robot_host_member_metrology": {
            "status": metrology_validation.get("status"),
            "measurement_definitions_expected": metrology_validation.get("measurement_definitions_expected"),
            "measurement_definitions_complete": metrology_validation.get("measurement_definitions_complete"),
            "measurement_definitions_incomplete": metrology_validation.get("measurement_definitions_incomplete"),
            "observation_count_in_input": observation_count,
            "physical_measurement_available": context.get("physical_measurement_available"),
            "sample_id": context.get("sample_id"),
            "structure_type": context.get("structure_type"),
            "material_identification": material,
            "attachment_permissions": permissions,
            "photo_reference_count": len(photo_refs) if isinstance(photo_refs, list) else None,
            "geometry_audit_status": geometry_audit.get("status"),
            "host_longeron_mesh_audit": host_longeron,
            "source_builder_uses_nominal_solid_box": host_geometry_is_nominal_box,
            "measured_envelope_status": measured_envelope.get("status"),
            "measured_envelope_generation_allowed": measured_envelope.get("geometry_generation_allowed"),
            "measured_support_geometry_generation_allowed": measured_envelope.get("support_geometry_generation_allowed"),
            "required_evidence": REQUIRED_CHASSIS_EVIDENCE,
        },
        "vehicle_identity_and_mass": {
            "working_candidate": "Hyundai Elantra SE 2025, United States market (provisional in source registry)",
            "candidate_status_provisional": vehicle_candidate_is_provisional,
            "mass_range_kg_across_2025_Elantra_lineup": list(vehicle_mass_range) if vehicle_mass_range else None,
            "exact_SE_curb_mass_verified": not se_mass_exact_unconfirmed,
            "length_conflict_in_source_registry_mm": [4676, 4710],
            "GVWR_or_maximum_loaded_mass_recorded": False,
            "measured_axle_or_corner_weights_recorded": False,
            "vehicle_underbody_geometry_authoritative": False,
        },
        "legacy_load_basis": {
            "status": load_basis.get("status"),
            "vehicle_mass_assumption_kg": mass_assumption,
            "vehicle_mass_verified": mass_verified,
            "worst_arm_load_N": load_basis.get("vertical_design_load_per_worst_arm_N"),
            "nominal_root_moment_Nm": load_basis.get("nominal_root_moment_Nm"),
            "pivot_screening_moment_Nm": load_basis.get("pivot_screening_moment_Nm"),
            "originating_architecture": legacy_design_name,
            "assumptions": legacy_sizing_assumptions,
            "shared_mass_assumption_matches_V5_gate": legacy_basis_matches_v5_assumption,
            "reconciled_to_current_sidewall_arm": load_transfer_reconciled,
            "interpretation": "Historical under-tread TR24x5 wedge-roller scenario; its 1600 kg, 60/40 split, dynamic factor, 60/40 arm imbalance, friction and S355 assumptions are not verified vehicle data or a qualified load basis for the selected raised-pivot sidewall-arm architecture.",
        },
        "current_V5_gate": {
            "status": readiness_gate.get("status"),
            "blocked_gate_ids": v5_mechanical_gates,
            "gates_blocked": readiness_gate.get("gates_blocked"),
            "vehicle_lifting_authorized": readiness_gate.get("vehicle_lifting_authorized"),
        },
        "readiness_checks": gate_checks,
        "blockers": blockers,
        "authorizations": {
            "P1_input_evidence_complete": p1_complete,
            "vehicle_design_loads_approved": False,
            "host_fit_accepted": False,
            "structural_sizing_authorized": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
        },
        "next_action": "Keep all structural gates closed. Resolve the real robot-side host member source/geometry and obtain the exact vehicle mass/load envelope and approved sidewall-contact load cases. Rerun this audit and the existing metrology validator; only then begin a reviewed pivot/guidance/lock redesign.",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "metrology": {
            "complete": report["robot_host_member_metrology"]["measurement_definitions_complete"],
            "expected": report["robot_host_member_metrology"]["measurement_definitions_expected"],
            "observations": observation_count,
            "physical_sample": physical_sample_identified,
            "material_identified": material_identified,
            "attachment_permissions_resolved": attachment_permissions_resolved,
        },
        "vehicle": report["vehicle_identity_and_mass"],
        "legacy_load_basis": report["legacy_load_basis"],
        "blocked_gates": [item["gate_id"] for item in blockers],
        "P1_complete": p1_complete,
        "authorizations": report["authorizations"],
        "report": str(OUTPUT.relative_to(ROOT)),
    }, indent=2), flush=True)


if __name__ == "__main__":
    main()
