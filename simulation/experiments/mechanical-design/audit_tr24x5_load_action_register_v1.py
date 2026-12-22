#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed audit for TR24x5 action and load-scenario definition."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_load_action_register_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_load_action_register_v1"
OUT = OUT_DIR / "tr24x5_load_action_register_audit_v1.json"

BASIS_REQUIRED = {
    "governance.jurisdiction": "applicable jurisdiction",
    "governance.governing_standard": "governing standard",
    "governance.standard_edition": "standard edition",
    "governance.design_basis_reference": "approved design basis",
    "governance.risk_assessment_reference": "risk assessment",
    "governance.prepared_by": "responsible preparer",
    "governance.independent_reviewer": "independent reviewer",
    "system_boundary.bench_configuration_revision": "bench configuration revision",
    "system_boundary.rated_vehicle_or_test_payload_kg": "rated payload mass",
    "system_boundary.moving_carriage_and_fixture_mass_kg": "moving assembly mass",
    "system_boundary.maximum_travel_mm": "maximum travel",
    "system_boundary.maximum_travel_speed_mm_s": "maximum speed",
    "system_boundary.maximum_acceleration_mm_s2": "maximum acceleration",
    "system_boundary.drive_motor_and_reducer_reference": "drive motor and reducer identification",
    "system_boundary.operating_cycle_definition": "operating cycle definition",
}
ACTION_REQUIRED = (
    "magnitude",
    "direction",
    "application_point_or_distribution",
    "time_characterization",
    "source_or_evidence_reference",
    "uncertainty_or_tolerance",
)

def value_at(data: dict, dotted: str):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value

def is_filled(value) -> bool:
    return value is not None and value != "" and value != []

def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    missing_basis = [
        {"field": path, "description": label}
        for path, label in BASIS_REQUIRED.items()
        if not is_filled(value_at(data, path))
    ]
    actions = data.get("action_definitions", [])
    action_missing = [
        {"action_id": action.get("id"), "field": field}
        for action in actions
        for field in ACTION_REQUIRED
        if not is_filled(action.get(field))
    ]
    scenarios = data.get("candidate_scenarios", [])
    scenario_missing = [
        {"scenario_id": case.get("id"), "field": field}
        for case in scenarios
        for field in ("applicability", "position_or_configuration", "time_window", "evidence_reference")
        if not is_filled(case.get(field))
    ]
    missing_total = len(missing_basis) + len(action_missing) + len(scenario_missing)
    result = {
        "schema": "tr24x5_load_action_register_audit_v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "intake_status": data.get("status", "UNKNOWN"),
        "basis_and_system_boundary_required_field_count": len(BASIS_REQUIRED),
        "basis_and_system_boundary_completed_field_count": len(BASIS_REQUIRED) - len(missing_basis),
        "missing_basis_and_system_boundary_fields": missing_basis,
        "action_count": len(actions) if isinstance(actions, list) else 0,
        "action_required_field_count": len(actions) * len(ACTION_REQUIRED) if isinstance(actions, list) else 0,
        "missing_action_definition_fields": action_missing,
        "candidate_scenario_count": len(scenarios) if isinstance(scenarios, list) else 0,
        "missing_scenario_definition_fields": scenario_missing,
        "total_missing_items": missing_total,
        "definition_readiness": "INCOMPLETE" if missing_total else "INPUTS_COMPLETE_FOR_ENGINEERING_REVIEW_ONLY",
        "combination_authorization": False,
        "coefficients_assigned": False,
        "load_combinations_generated": False,
        "connection_dimensioning_authorized": False,
        "local_fea_authorized": False,
        "fabrication_release": False,
        "loading_release": False,
        "limitations": [
            "This is an administrative completeness audit, not a load calculation or code compliance assessment.",
            "Populated values and evidence references require technical verification and independent review.",
            "Candidate scenarios do not establish that actions are simultaneous or that a scenario is applicable.",
            "No load factors, partial factors, dynamic factors, proof-test factors, or normative combinations are generated.",
            "A completed register does not itself authorize combinations, dimensioning, FEA, fabrication, or loading."
        ]
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['definition_readiness']}: "
        f"{result['basis_and_system_boundary_completed_field_count']}/"
        f"{result['basis_and_system_boundary_required_field_count']} basis/system fields; "
        f"{len(action_missing)} action fields and {len(scenario_missing)} scenario fields missing"
    )
    return result

if __name__ == "__main__":
    build()
