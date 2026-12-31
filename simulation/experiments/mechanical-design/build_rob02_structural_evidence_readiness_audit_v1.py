#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a provenance-aware readiness gate for ROB-02 structural work."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "simulation/results/rob02_structural_evidence_readiness_audit_v1.json"

EVIDENCE = [
    {"id":"VEHICLE_VARIANT","item":"2025 Hyundai Elantra SE US reference","status":"PROVISIONAL","class":"published_reference_candidate","source":"docs/mechanical/underbody-component-coordinate-alignment-v2.md","limitation":"Vehicle choice is not locked; published model-level dimensions do not identify exact installed chassis configuration."},
    {"id":"BODY_GEOMETRY","item":"Vehicle body GLB geometry","status":"VISUAL_PROXY_ONLY","class":"simplified_geometry","source":"cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb","limitation":"Not OEM body CAD, dimensioned section data, or a verified structural model."},
    {"id":"UNDERBODY_COMPONENTS","item":"25 underbody component envelopes","status":"ESTIMATED","class":"assumed_geometry","source":"cad/reports/robot/underbody_component_collision_report_v1_1.json","limitation":"Positions, sections, radii and heights are carried from the earlier estimate; source diagrams may support identity/topology but not installed dimensions."},
    {"id":"UNDERBODY_ALIGNMENT","item":"Coordinate-aligned underbody scene","status":"FRAME_CHECK_ONLY","class":"geometric_bookkeeping","source":"cad/reports/robot/underbody_component_coordinate_alignment_v2.json","limitation":"Checks reference-body axes and frame consistency; does not calibrate component placement or section accuracy."},
    {"id":"VEHICLE_MASS","item":"Candidate vehicle mass range 1236–1301 kg","status":"PUBLISHED_RANGE_UNCONFIRMED_FOR_EXACT_TRIM","class":"published_reference_candidate","source":"simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py","limitation":"Exact SE curb mass and equipment/configuration remain unconfirmed; 1600 kg is a separate legacy comparison assumption."},
    {"id":"AXLE_LOAD_SPLIT","item":"60 percent front static share","status":"ASSUMPTION","class":"historical_sizing_assumption","source":"simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py","limitation":"Not measured axle weights for the exact vehicle."},
    {"id":"CG","item":"CG location and 0.55 m CG height","status":"ILLUSTRATIVE","class":"model_input_assumption","source":"simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py","limitation":"CG height is not measured or sourced; longitudinal position is derived from the assumed front share."},
    {"id":"SUPPORTS","item":"Four vertical supports, stiffness 1 MN/m, capacity 9 kN","status":"PLACEHOLDER","class":"model_input_assumption","source":"simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py","limitation":"No calibrated suspension/chassis stiffness or rated support hardware capacity."},
    {"id":"ACCELERATION","item":"Braking, lateral and vertical acceleration cases","status":"ILLUSTRATIVE","class":"sensitivity_inputs","source":"simulation/experiments/dynamics/audit_vehicle_support_reactions_v1.py","limitation":"Sensitivity inputs, not measured operating envelope or approved design load cases."},
    {"id":"OUTPUT_SHAFT_PASSAGE","item":"Eight Ø22 mm output shafts through rail proxies","status":"GEOMETRY_SCREEN_ONLY","class":"proxy_interference_result","source":"docs/mechanical/compact-v2-mecanum-output-shaft-base-passage-and-reinforcement-v1.md","limitation":"Rail solids are simplified cuboids; Candidate A notch/doubler is Boolean-unioned geometry only, not a structural joint."},
]

MISSING = [
    "Exact vehicle VIN/trim/build configuration and authoritative OEM chassis/body CAD or measured as-built geometry.",
    "Actual rail and crossmember section profiles, wall thicknesses, local reinforcements, material grades and condition.",
    "Robot total mass, mass distribution, measured CG in all relevant configurations, and payload range.",
    "Per-wheel ground reactions, drive/brake torque, Mecanum roller/contact force vectors and transient load sharing.",
    "Output-shaft bearing/support reactions, shaft torque/bending, gear mesh loads, shock and jam/stall cases.",
    "Vehicle suspension/tire properties and measured load transfer or validated vehicle model.",
    "Exact doubler/rail joint definition: weld/fastener type, size, length, spacing, prep, process, material compatibility and inspection class.",
    "Boundary conditions and load introduction points tied to the actual chassis and robot interfaces.",
    "Applicable design standard, load combinations, safety factors, fatigue spectrum, corrosion/environment and acceptance criteria.",
    "Manufacturing tolerances, fit/clearance stack, repairability and physical validation plan.",
]

GATES = [
    {"gate":"G0_SOURCE_GEOMETRY","required":"OEM or measured rail sections and attachment geometry with traceable provenance","status":"BLOCKED"},
    {"gate":"G1_LOAD_BASIS","required":"Measured/validated masses, CG, wheel reactions, shaft torque and multi-axis load cases","status":"BLOCKED"},
    {"gate":"G2_MATERIAL_AND_JOINT","required":"Verified material properties and fully defined joint/attachment detail","status":"BLOCKED"},
    {"gate":"G3_ANALYSIS","required":"Traceable boundary conditions, mesh convergence, strength/buckling/fatigue checks and reviewed margins","status":"NOT_AUTHORIZED"},
    {"gate":"G4_VALIDATION","required":"Instrumented prototype or representative coupon/component tests against acceptance criteria","status":"NOT_AUTHORIZED"},
]


def build_report() -> dict:
    return {
        "audit":"rob02_structural_evidence_readiness_v1",
        "created_on":"2026-12-31",
        "purpose":"Evidence/provenance readiness gate only; not a structural calculation or design release.",
        "summary":{"evidence_items":len(EVIDENCE),"missing_input_count":len(MISSING),"gates_blocked":sum(g["status"]=="BLOCKED" for g in GATES),"structural_analysis_authorized":False,"manufacturing_release":False,"loaded_operation_release":False},
        "evidence":EVIDENCE,
        "missing_inputs":MISSING,
        "release_gates":GATES,
        "decision":"ROB-02 and MOB-01 remain BLOCKED. Do not perform or present FEA, stress margins, rail cutting, reinforcement sizing, or loaded-operation approval as validated until G0–G2 are closed and the analysis basis is independently reviewed.",
        "known_limits":[
            "A successful geometry Boolean or collision screen does not establish strength, stiffness, fatigue life, buckling resistance or a safe load path.",
            "The four-support model is a rigid-body quasi-static sensitivity model with independent vertical springs; it omits suspension geometry, tire compliance, chassis torsion, local contact patches and robot-frame flexibility.",
            "Published global ground clearance does not establish local clearance at every underbody component.",
            "Identity or topology evidence from service diagrams does not establish installed dimensions, section thickness or material properties.",
        ],
    }


def main() -> None:
    report = build_report()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))

if __name__ == "__main__":
    main()
