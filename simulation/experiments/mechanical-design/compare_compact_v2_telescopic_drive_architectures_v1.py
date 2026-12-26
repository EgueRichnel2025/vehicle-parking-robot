#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare feasible drive topologies after the 3:1 rack-cascade overlap gate."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "simulation/results"
TELESCOPE = ROOT / "cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json"
SCREEN = RESULTS / "compact_v2_telescopic_drive_architecture_screen_v1.json"
OUTPUT = RESULTS / "compact_v2_telescopic_drive_architecture_comparison_v1.json"

STAGE1_STROKE_MM = 96.0
STAGE2_STROKE_MM = 192.0
STAGE1_LEAD_MM_REV = 4.0
STAGE2_LEAD_MM_REV = 8.0
ARM_MODULES = 8
NESTED_CHANNEL_MM = (28.0, 5.5)
STAGE2_ENVELOPE_MM = (26.0, 4.5)
ROOT_SIDE_BAY_MM = 8.0


def build_report() -> dict[str, Any]:
    telescope = json.loads(TELESCOPE.read_text(encoding="utf-8"))
    screen = json.loads(SCREEN.read_text(encoding="utf-8"))
    screw_turns_stage1 = STAGE1_STROKE_MM / STAGE1_LEAD_MM_REV
    screw_turns_stage2 = STAGE2_STROKE_MM / STAGE2_LEAD_MM_REV
    internal_width_clearance = NESTED_CHANNEL_MM[0] - STAGE2_ENVELOPE_MM[0]
    internal_height_clearance = NESTED_CHANNEL_MM[1] - STAGE2_ENVELOPE_MM[1]
    rack_status = screen["candidate_status"]
    if rack_status["compound_rack_candidate_passes_full_stroke_physical_engagement"]:
        raise ValueError("The compound rack cascade must not be rejected when its full-stroke gate passes")

    report: dict[str, Any] = {
        "schema_version": "1.0",
        "study": "compact_v2_telescopic_drive_architecture_comparison_v1",
        "status": "DUAL_STAGE_INDEPENDENT_ACTUATION_IS_NEXT_PACKAGING_CANDIDATE_NOT_SELECTED",
        "source_telescope_geometry": {
            "build_report": str(TELESCOPE.relative_to(ROOT)),
            "stage1_stroke_mm": STAGE1_STROKE_MM,
            "stage2_relative_stroke_mm": STAGE2_STROKE_MM,
            "total_tip_stroke_mm": STAGE1_STROKE_MM + STAGE2_STROKE_MM,
            "arm_modules": ARM_MODULES,
        },
        "independent_screw_pair_kinematics": {
            "stage1_screw_lead_mm_per_revolution_candidate": STAGE1_LEAD_MM_REV,
            "stage2_screw_lead_mm_per_revolution_candidate": STAGE2_LEAD_MM_REV,
            "stage1_screw_revolutions_for_full_stroke": screw_turns_stage1,
            "stage2_screw_revolutions_for_full_stroke": screw_turns_stage2,
            "turn_count_match": abs(screw_turns_stage1 - screw_turns_stage2) < 1e-9,
            "deployment_sequence": [
                "Stage 1 actuator moves 96 mm while Stage 2 is held at its nested position.",
                "Stage 1 actuator holds; Stage 2 actuator moves 192 mm relative to Stage 1.",
                "Retraction reverses the order: Stage 2 first, then Stage 1.",
            ],
            "screw_rotations_are_kinematic_targets_not_motor_commands": True,
        },
        "packaging_constraints": {
            "stage1_internal_channel_mm": list(NESTED_CHANNEL_MM),
            "stage2_member_envelope_mm": list(STAGE2_ENVELOPE_MM),
            "remaining_internal_width_mm": internal_width_clearance,
            "remaining_internal_height_mm": internal_height_clearance,
            "nominal_side_bay_per_side_mm": ROOT_SIDE_BAY_MM,
            "candidate_screw_major_diameter_mm_screen": 8.0,
            "side_bay_residual_after_8mm_shaft_mm": ROOT_SIDE_BAY_MM - 8.0,
            "conclusion": (
                "Neither screw and nut can be placed inside the nested guide channel. An Ø8 mm screw "
                "would consume the entire 8 mm nominal side bay before accounting for a nut, bearings, "
                "retention, motor or support bracket. Both actuator cartridges therefore need a new "
                "external sidecar envelope or revised arm cross-section."
            ),
        },
        "architecture_options": [
            {
                "id": "A_NESTED_DUAL_SCREWS_SHARED_SPLINE",
                "description": "One root motor drives a 4 mm/rev outer screw and an 8 mm/rev inner screw through a shared sliding torque shaft.",
                "status": "REJECTED_WITHIN_CURRENT_NESTED_CHANNEL",
                "strengths": ["One motor per arm", "Both screws can turn 24 revolutions for their respective target strokes"],
                "blocking_issues": ["No clear nested screw/nut pocket", "No room for a bearing-supported sliding spline", "Shaft and nut sizes cannot be selected without enlarging sections"],
            },
            {
                "id": "B_INDEPENDENT_STAGE_ACTUATORS",
                "description": "A root-fixed actuator drives Stage 1; a second actuator carried by Stage 1 drives Stage 2. The second motor receives power through a flexible 96 mm service loop.",
                "status": "NEXT_PACKAGING_CANDIDATE_NOT_SELECTED",
                "strengths": ["No rotating torque path must telescope through the inner guide", "Stage motions can be sequenced independently", "Candidate leads give 24 screw turns for each target stroke"],
                "blocking_issues": ["Two motors per arm (16 across eight modules if fully independent)", "Both screw/nut cartridges need external space", "Flexible electrical harness routing and bend radius are open", "No force/torque, buckling, thermal or motor sizing"],
            },
            {
                "id": "C_COMPOUND_RACK_CASCADE",
                "description": "A 1:2 compound rack pinion theoretically produces 3x absolute Stage-2 travel from Stage-1 travel.",
                "status": "REJECTED_NO_COMMON_FULL_STROKE_ENGAGEMENT_WINDOW",
                "strengths": ["Exact ideal 96 mm + 192 mm kinematic ratio"],
                "blocking_issues": ["At full extension root/Stage-1 overlap is proximal while Stage-1/Stage-2 overlap is distal", "Common axial engagement window is 0 mm", "A rigid carrier cannot mesh both racks through full stroke"],
            },
            {
                "id": "D_FLEXIBLE_CABLE_OR_CHAIN_CASCADE",
                "description": "A root-driven cable, chain or belt runs through the telescoping span and transmits motion to the distal Stage-2 overlap.",
                "status": "OPEN_TOPOLOGY_REQUIRES_EXPLICIT_REEVING_AND_LENGTH_PROOF",
                "strengths": ["Flexible transmission can bridge the separated proximal and distal overlap regions", "Potentially one motor per arm"],
                "blocking_issues": ["No routed path yet demonstrates the required 3x absolute Stage-2 motion", "Anchor and pulley topology, tensioning, fatigue and service access unresolved", "Cable/chain path needs full-stroke collision analysis"],
            },
        ],
        "recommended_next_step": {
            "architecture": "B_INDEPENDENT_STAGE_ACTUATORS",
            "scope": "Build a single-arm external sidecar package with the Stage-1 motor fixed to root and the Stage-2 motor carried by Stage 1.",
            "check_sequence": [
                "Create an external cross-section envelope for both Ø8 mm screw candidates, nuts, bearings, motor housings and side brackets.",
                "Place the Stage-2 motor at the Stage-1 proximal end and check its screw length, 192 mm nut travel and 69 mm retained overlap.",
                "Route a 96 mm flexible electrical service loop and verify minimum bend radius through both end poses.",
                "Integrate one representative arm into the full Blender scene and run tyre, underbody, rail and yaw-cartridge clearance sweeps.",
                "Only then build a force model, select screw forms and size motors, reducers and brakes.",
            ],
        },
        "authorizations": {
            "drive_architecture_selected": False,
            "motor_selected": False,
            "screw_selected": False,
            "bearings_selected": False,
            "full_vehicle_clearance_validated": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "The 4 mm/rev and 8 mm/rev values are kinematic candidates, not selected screw specifications.",
            "The Ø8 mm shaft size is a packaging screen only; thread root diameter and buckling capacity are not evaluated.",
            "The external sidecar has not been drawn or checked against underbody and suspension proxies.",
            "A flexible harness length of 96 mm is only the required translation; loop geometry and bend radius are not designed.",
            "No structural, fatigue, thermal, motor, gearbox, braking or safety validation is included.",
        ],
        "outputs": {"report": str(OUTPUT.relative_to(ROOT))},
    }
    return report


def main() -> None:
    report = build_report()
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("SCREW_TURNS", report["independent_screw_pair_kinematics"])
    print("OPTIONS", [(item["id"], item["status"]) for item in report["architecture_options"]])
    print("NEXT", report["recommended_next_step"])
    print("REPORT", OUTPUT)


if __name__ == "__main__":
    main()
