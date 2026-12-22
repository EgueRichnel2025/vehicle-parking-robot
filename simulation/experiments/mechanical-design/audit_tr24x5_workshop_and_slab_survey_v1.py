#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed completeness audit for workshop and slab survey intake."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_workshop_and_slab_survey_template_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_workshop_and_slab_survey_v1"
OUT = OUT_DIR / "tr24x5_workshop_and_slab_survey_audit_v1.json"

REQUIRED = {
    "survey_metadata.survey_date": "survey date",
    "survey_metadata.surveyed_by": "surveyor identity",
    "survey_metadata.workshop_name": "workshop identity",
    "survey_metadata.site_name": "site identity",
    "workshop.welding.processes_available": "welding processes",
    "workshop.welding.qualified_welding_procedures": "qualified welding procedure evidence",
    "workshop.welding.welder_qualifications": "welder qualification evidence",
    "workshop.fabrication.cutting_processes": "cutting capability",
    "workshop.fabrication.drilling_or_punching_capacity_mm": "drilling/punching capacity",
    "workshop.fabrication.dimensional_metrology_equipment": "dimensional measurement equipment",
    "workshop.assembly_and_quality.lifting_capacity_and_certificates": "lifting capacity evidence",
    "slab.geometry.measured_thickness_mm": "measured slab thickness",
    "slab.geometry.edges_and_openings_location": "slab edge/opening survey",
    "slab.geometry.construction_joint_locations": "construction joint survey",
    "slab.geometry.visible_cracks_and_damage_map": "crack/damage map",
    "slab.materials_and_reinforcement.concrete_grade_document": "concrete grade evidence",
    "slab.materials_and_reinforcement.verified_in_situ_concrete_strength": "verified in-situ concrete strength",
    "slab.materials_and_reinforcement.reinforcement_scan_report": "reinforcement scan",
    "slab.materials_and_reinforcement.embedded_services_scan": "embedded services scan",
}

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
    missing = [
        {"field": path, "description": label}
        for path, label in REQUIRED.items()
        if not is_filled(value_at(data, path))
    ]
    evidence = data.get("evidence_register", [])
    result = {
        "schema": "tr24x5_workshop_and_slab_survey_audit_v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "intake_status": data.get("status", "UNKNOWN"),
        "required_field_count": len(REQUIRED),
        "completed_required_field_count": len(REQUIRED) - len(missing),
        "missing_required_fields": missing,
        "evidence_item_count": len(evidence) if isinstance(evidence, list) else 0,
        "survey_completeness": "INCOMPLETE" if missing else "FIELDS_POPULATED_EVIDENCE_REVIEW_REQUIRED",
        "engineering_selection_gate": "BLOCKED_PENDING_EVIDENCE_AND_INDEPENDENT_REVIEW",
        "topology_selection_authorized": False,
        "connection_dimensioning_authorized": False,
        "anchor_design_authorized": False,
        "local_fea_authorized": False,
        "fabrication_release": False,
        "loading_release": False,
        "limitations": [
            "Populating fields does not verify the truth, quality, or traceability of the evidence.",
            "Concrete strength, reinforcement, slab thickness, and embedded services require suitable measured or documentary evidence.",
            "This audit is administrative completeness screening, not engineering approval."
        ]
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{result['survey_completeness']}: {result['completed_required_field_count']}/{result['required_field_count']} required fields; {len(missing)} missing")
    return result

if __name__ == "__main__":
    build()
