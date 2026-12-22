#!/usr/bin/env python3
"""Screen V5 vertical-carriage load-lock functions without selecting hardware.

This is a requirements and architecture screen. It deliberately creates no
CAD, dimensions, ratings, load capacity, or manufacturing authorization.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CARRIAGE = ROOT / "cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1.json"
DEFAULT_LOAD = ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json"
DEFAULT_OUTPUT = ROOT / "cad/reports/robot/front_arm_v5_lift_lock_architecture_screen_v1.json"


def _read(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: JSON root must be an object")
    return data


def evaluate(carriage: dict[str, Any], load: dict[str, Any]) -> dict[str, Any]:
    kin = carriage.get("kinematics", {})
    fixed = carriage.get("fixed_frame", {})
    decision = load.get("decision", {})
    basis = load.get("load_basis", {})
    guide = load.get("guide_reaction_screen", {})
    mech_gates = load.get("mechanical_architecture_gates", {})

    stroke = kin.get("stroke_mm")
    spacing = fixed.get("guide_rod_spacing_mm")
    rod_diameter = fixed.get("guide_rod_diameter_mm")
    valid_geometry_inputs = all(isinstance(x, (int, float)) and x > 0 for x in (stroke, spacing, rod_diameter))
    if not valid_geometry_inputs:
        raise ValueError("V5 carriage report is missing positive stroke / guide spacing / rod diameter")

    candidates = [
        {
            "id": "paired_transverse_lock_pins",
            "function": "positive static service lock at a defined raised position",
            "positive_geometric_engagement": True,
            "static_service_load_path_independent_of_drive": True,
            "full_stroke_fall_protection": False,
            "advantages": [
                "clear positive engagement and straightforward state indication",
                "load can be routed through pin bearing into fixed clevises rather than through the lead screw",
                "replaceable pins and receiver bushes can be inspected independently",
            ],
            "open_checks": [
                "pin shear and bending, receiver bearing, tear-out, edge distance and fatigue",
                "engagement depth, retention against unintended withdrawal and tolerance stack",
                "load sharing under asymmetric loading and one-side-not-engaged fault",
                "packaging in the redesigned wide-spaced support frame",
            ],
            "status": "candidate_for_concept_comparison_only",
        },
        {
            "id": "paired_drop_in_support_dogs",
            "function": "positive static service lock at a defined raised position",
            "positive_geometric_engagement": True,
            "static_service_load_path_independent_of_drive": True,
            "full_stroke_fall_protection": False,
            "advantages": [
                "can transmit service load by direct bearing on positive shoulders",
                "can be spring-biased toward engagement and remain mechanically captured",
                "potentially avoids assigning the service load to a slender pin in bending",
            ],
            "open_checks": [
                "bearing-face contact pressure, local crushing and edge breakout",
                "dog-root bending, retention geometry and release under residual load",
                "symmetric engagement, tolerance accommodation and contamination sensitivity",
                "packaging and inspection access in the redesigned support frame",
            ],
            "status": "candidate_for_concept_comparison_only",
        },
        {
            "id": "paired_rack_and_pawl_catch",
            "function": "positive catch at multiple discrete heights during travel",
            "positive_geometric_engagement": True,
            "static_service_load_path_independent_of_drive": True,
            "full_stroke_fall_protection": "potentially_yes_but_unverified",
            "advantages": [
                "can provide engagement opportunities throughout the lift stroke",
                "tooth engagement is geometric rather than relying solely on friction",
            ],
            "open_checks": [
                "tooth-root bending, contact stress, impact energy and dynamic engagement",
                "tooth pitch versus stopping distance and maximum permitted drop",
                "wear, debris, lubrication, rebound and simultaneous left/right engagement",
                "release and reset procedure after a catch event",
            ],
            "status": "candidate_for_independent_travel_catch_study_only",
        },
        {
            "id": "spring_applied_friction_rail_clamp",
            "function": "continuous fail-applied restraint on a guide rail",
            "positive_geometric_engagement": False,
            "static_service_load_path_independent_of_drive": True,
            "full_stroke_fall_protection": "supplier_and_application_dependent",
            "advantages": [
                "may act at arbitrary positions along the stroke",
                "can be released by power for commanded motion and applied on loss of power",
            ],
            "open_checks": [
                "verified supplier static and emergency-stop ratings for the exact rail",
                "friction sensitivity to oil, water, dust, temperature and wear",
                "braking distance, dynamic energy and rail local stress",
            ],
            "status": "secondary_candidate_only_not_a_positive_geometric_lock",
        },
        {
            "id": "self_locking_screw_or_motor_brake_only",
            "function": "hold through the drive train",
            "positive_geometric_engagement": False,
            "static_service_load_path_independent_of_drive": False,
            "full_stroke_fall_protection": False,
            "advantages": ["may provide a secondary holding function when correctly rated"],
            "open_checks": ["back-drive under wear, lubrication, vibration, temperature and failure", "brake torque, thermal duty and independent monitoring"],
            "status": "rejected_as_the_only_service_load_lock",
        },
    ]

    sequence = [
        {
            "state": "RAISING",
            "required_conditions": ["service locks confirmed retracted", "independent travel catch active", "actuator and brake status valid"],
            "prohibited": ["vehicle translation", "crediting the service lock before physical engagement"],
        },
        {
            "state": "SETTLE_AT_SERVICE_HEIGHT",
            "required_conditions": ["target height reached", "motion stopped", "height spread within an approved limit", "actuators maintain position"],
            "prohibited": ["release of actuator holding function", "vehicle translation"],
        },
        {
            "state": "ENGAGE_SERVICE_LOCKS",
            "required_conditions": ["both sides commanded to engage", "independent full-engagement sensing on each side", "mechanical capture confirmed"],
            "prohibited": ["READY state with one side unconfirmed", "assuming command equals engagement"],
        },
        {
            "state": "TRANSFER_LOAD_TO_LOCKS",
            "required_conditions": ["controlled transfer to positive support faces", "evidence that each load path is seated", "approved actuator/lock load-share window"],
            "prohibited": ["switching off actuator support before the lock path is proven"],
        },
        {
            "state": "LOCKED_SERVICE",
            "required_conditions": ["all service locks confirmed and mechanically captured", "load carried through fixed frame", "secondary brake retained", "travel prohibited unless separate system conditions are met"],
            "prohibited": ["relying on screw self-locking as the primary load path"],
        },
        {
            "state": "TRANSFER_LOAD_TO_DRIVE",
            "required_conditions": ["actuator re-established at current height", "drive support proven", "service-lock reaction reduced below an approved release threshold"],
            "prohibited": ["unlocking under unknown or residual load"],
        },
        {
            "state": "RELEASE_SERVICE_LOCKS",
            "required_conditions": ["both locks confirmed retracted", "travel catch remains active", "height control and actuator support valid"],
            "prohibited": ["lowering with either lock partly engaged", "vehicle translation"],
        },
        {
            "state": "LOWERING",
            "required_conditions": ["drive actively controls descent", "independent travel catch remains available", "height/load monitoring valid"],
            "prohibited": ["disabling the travel catch during descent"],
        },
        {
            "state": "FAULT",
            "required_conditions": ["stop commanded motion", "apply secondary brake", "retain every lock already mechanically engaged", "inhibit vehicle translation"],
            "prohibited": ["automatic release of a load-bearing lock", "automatic restart without fault recovery"],
        },
    ]

    gates = {
        "verified_service_load_cases": basis.get("vehicle_mass_verified") is True and basis.get("design_load_cases_verified") is True,
        "wide_spaced_rated_support_frame": mech_gates.get("linear_guidance", {}).get("status") == "APPROVED",
        "structural_frame_to_chassis_load_path": mech_gates.get("chassis_mount", {}).get("status") == "APPROVED",
        "service_lock_hardware_and_capacity": False,
        "full_stroke_fall_protection_selected_and_rated": False,
        "independent_engagement_and_release_sensing": False,
        "load_transfer_and_unlock_threshold_defined": False,
        "single_fault_and_asymmetric_load_review": False,
    }

    return {
        "schema_version": "1.0",
        "study": "front_arm_v5_lift_lock_architecture_screen_v1",
        "status": "CONCEPT_SCREEN_COMPLETE_HARDWARE_NOT_SELECTED",
        "scope": "functional requirements and architecture comparison for the V5 vertical carriage; no CAD or load rating",
        "source_inputs": {
            "carriage_report": "cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1.json",
            "load_path_report": "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json",
        },
        "existing_v5_reference": {
            "vertical_stroke_mm": float(stroke),
            "guide_rod_diameter_mm": float(rod_diameter),
            "guide_rod_pitch_mm": float(spacing),
            "current_guide_pair_rejected_for_service_moment": decision.get("D8_rod_pair_accepted_for_service_moment") is False,
            "historical_pivot_sensitivity_moment_Nm": basis.get("pivot_screening_moment_Nm"),
            "historical_vehicle_mass_assumption_kg": basis.get("vehicle_mass_assumption_kg"),
            "historical_load_basis_verified": basis.get("vehicle_mass_verified") is True and basis.get("design_load_cases_verified") is True,
            "note": "Historical mass and moment are unverified scenario inputs; not design loads or lock ratings.",
        },
        "required_safety_layers": [
            {
                "id": "service_positive_lock",
                "purpose": "carry the static raised-service load directly from moving carriage into the fixed support frame, bypassing the drive screw",
                "required": True,
                "hardware_selected": False,
            },
            {
                "id": "independent_travel_fall_protection",
                "purpose": "limit uncontrolled descent during raising/lowering and protect against drive-train failure across the stroke",
                "required": True,
                "hardware_selected": False,
            },
            {
                "id": "normally_applied_drive_brake",
                "purpose": "secondary restraint and controlled stopping, not the primary service load path",
                "required": True,
                "hardware_selected": False,
            },
        ],
        "candidate_architectures": candidates,
        "candidate_for_next_concept_iteration": None,
        "service_lock_count_and_spacing": "not_defined_until_support_frame_and_load_basis_are_redesigned",
        "state_sequence_requirements": sequence,
        "readiness_gates": gates,
        "readiness_gate_count": len(gates),
        "readiness_gates_open": sum(bool(v) for v in gates.values()),
        "readiness_gates_blocked": [key for key, value in gates.items() if not value],
        "design_decisions": {
            "drive_screw_is_primary_service_load_path": False,
            "motor_brake_is_primary_service_lock": False,
            "service_lock_and_travel_catch_are_separate_functions": True,
            "lock_command_alone_proves_engagement": False,
            "vehicle_translation_permitted_by_this_study": False,
        },
        "authorization": {
            "architecture_selected": False,
            "lock_dimensions_selected": False,
            "lock_capacity_assessed": False,
            "dynamic_fall_protection_rated": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
        },
        "decision": "Separate static service locking from full-stroke fall protection. Continue only with requirements and concept comparison until the verified load basis, redesigned support frame and supplier-rated guide envelope are available.",
        "limitations": [
            "This screen is not a risk assessment, safety integrity calculation, design code check or safety certification.",
            "No pin, dog, rack, pawl, brake, safety nut, spring, sensor, fastener or material has been selected.",
            "No dimensions, load capacity, stopping distance, impact energy, fatigue life or safety factor are calculated.",
            "The V7 keeper relates to a separate telescopic axial-stop interface and is not treated as a V5 vertical-carriage lock.",
            "The 36 mm stroke and 30 mm guide pitch are nominal CAD values; the current guide pair was rejected for service-moment support.",
            "No part of this report authorizes a physical lift, loaded movement, fabrication or vehicle translation.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--carriage", type=Path, default=DEFAULT_CARRIAGE)
    parser.add_argument("--load-path", type=Path, default=DEFAULT_LOAD)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        report = evaluate(_read(args.carriage), _read(args.load_path))
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"INPUT_ERROR: {exc}")
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("EXISTING_V5_STROKE_MM", report["existing_v5_reference"]["vertical_stroke_mm"])
    print("EXISTING_GUIDE_PITCH_MM", report["existing_v5_reference"]["guide_rod_pitch_mm"])
    print("READINESS", f"{report['readiness_gates_open']}/{report['readiness_gate_count']} gates open")
    print("CANDIDATE_SELECTED", report["candidate_for_next_concept_iteration"] is not None)
    print("VEHICLE_LIFTING_AUTHORIZED", report["authorization"]["vehicle_lifting_authorized"])
    print("REPORT", args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
