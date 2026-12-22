#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit provenance and completeness of historical TR24x5 drive/duty parameters."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_operating_parameter_evidence_register_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_operating_parameter_evidence_register_v1"
OUT = OUT_DIR / "tr24x5_operating_parameter_evidence_audit_v1.json"
ALLOWED = {
    "UNVERIFIED_SCENARIO_ASSUMPTION", "MODEL_DERIVED_SCENARIO", "MODEL_SCENARIO_ONLY",
    "NOMINAL_DESIGN_PARAMETER_UNVERIFIED", "ANALYTICAL_GEOMETRY_ASSUMPTION",
    "NOMINAL_GEOMETRY_ASSUMPTION", "UNMEASURED_FRICTION_ASSUMPTION",
    "MODEL_GEOMETRY_INPUT", "TRAJECTORY_ASSUMPTION", "SIMULATION_PROFILE_ASSUMPTION",
    "MODEL_DERIVED_KINEMATICS", "SIMULATION_MODEL_PROPERTY",
    "UNCALIBRATED_SIMULATION_PARAMETER", "UNVERIFIED_DESIGN_ASSUMPTION",
    "PROVISIONAL_ENGINEERING_MARGIN", "UNSELECTED_ARCHITECTURE_CANDIDATE",
    "DERIVED_REFERENCE_POINT_NOT_SELECTION", "GENERIC_REFERENCE_TARGET_ONLY",
    "MODEL_DERIVED_REFERENCE_VALUE", "UNCONFIRMED_SYSTEM_TARGET",
    "SIMPLIFIED_DUTY_SCENARIO", "SENSITIVITY_SWEEP_NOT_OPERATING_REQUIREMENT",
    "MODEL_MASS_ASSUMPTION", "UNKNOWN", "NO_PHYSICAL_MEASUREMENTS",
}
FORBIDDEN_SELECTION_FLAGS = (
    "commercial_motor_selected", "commercial_reducer_selected",
    "transmission_ratio_selected", "common_drive_architecture_validated",
    "physical_losses_measured", "motor_thermal_capacity_verified",
    "duty_cycle_approved", "physical_dual_screw_loadshare_measured",
    "operating_action_quantification_authorized", "load_combinations_authorized",
    "dimensioning_authorized", "local_fea_authorized", "fabrication_release",
    "loading_release",
)

def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    entries = data.get("parameter_entries", [])
    ids = [entry.get("id") for entry in entries]
    duplicate_ids = sorted({item for item in ids if ids.count(item) > 1})
    invalid_classifications = [
        {"id": entry.get("id"), "classification": entry.get("classification")}
        for entry in entries if entry.get("classification") not in ALLOWED
    ]
    missing_sources = []
    for entry in entries:
        refs = entry.get("source_references", [])
        if not refs:
            missing_sources.append({"id": entry.get("id"), "source": None})
        for ref in refs:
            if not (ROOT / ref).is_file():
                missing_sources.append({"id": entry.get("id"), "source": ref})
    false_measurement_claims = [
        entry.get("id") for entry in entries
        if entry.get("actual_measurement_confirmed") is not False
    ]
    unknown_values_populated = [
        entry.get("id") for entry in entries
        if entry.get("classification") == "UNKNOWN" and entry.get("reported_value") is not None
    ]
    source_files = data.get("evidence_files", [])
    missing_evidence_files = [ref for ref in source_files if not (ROOT / ref).is_file()]
    classes = Counter(entry.get("classification") for entry in entries)
    gates = data.get("decision_gates", {})
    unexpected_open_gates = [key for key in FORBIDDEN_SELECTION_FLAGS if gates.get(key) is not False]
    result = {
        "schema": "tr24x5_operating_parameter_evidence_audit_v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "register_status": data.get("status", "UNKNOWN"),
        "parameter_count": len(entries),
        "classification_counts": dict(sorted(classes.items())),
        "unique_source_file_count": len(set(ref for entry in entries for ref in entry.get("source_references", []))),
        "entry_source_reference_count": sum(len(entry.get("source_references", [])) for entry in entries),
        "missing_or_invalid_entry_sources": missing_sources,
        "missing_evidence_files": missing_evidence_files,
        "duplicate_parameter_ids": duplicate_ids,
        "invalid_classifications": invalid_classifications,
        "false_measurement_claims": false_measurement_claims,
        "unknown_values_populated": unknown_values_populated,
        "decision_gates": gates,
        "unexpectedly_open_decision_gates": unexpected_open_gates,
        "provenance_integrity": "PASS" if not (
            missing_sources or missing_evidence_files or duplicate_ids or
            invalid_classifications or false_measurement_claims or
            unknown_values_populated or unexpected_open_gates
        ) else "FAIL",
        "engineering_readiness": "NOT_READY_REAL_WORLD_DRIVE_AND_DUTY_EVIDENCE_MISSING",
        "limitations": [
            "A provenance integrity PASS only means the register is internally consistent and cited files exist.",
            "Historical model values are not measurements, approved operating limits or validated design inputs.",
            "No motor, reducer, ratio, common-drive architecture, physical loss model or duty cycle is selected.",
            "The 720 kg scenario is an unverified single-corner sensitivity, not a rated vehicle or bench load.",
            "The historical RMS sweep is simplified and is not a manufacturer thermal verification.",
            "No load combinations, dimensioning, local FEA, fabrication or loading release is authorized."
        ]
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['provenance_integrity']}: {result['parameter_count']} parameters, "
        f"{result['unique_source_file_count']} source files, "
        f"{len(missing_sources) + len(missing_evidence_files)} missing sources; "
        f"{result['engineering_readiness']}"
    )
    return result

if __name__ == "__main__":
    build()
