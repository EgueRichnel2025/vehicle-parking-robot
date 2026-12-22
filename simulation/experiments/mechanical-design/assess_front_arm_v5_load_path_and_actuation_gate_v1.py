#!/usr/bin/env python3
"""Reproducible load-path gate for the V5 vertical carriage and pivot interface.

This is a screening calculation using legacy hypothetical vehicle loads. It is
not a component rating, structural verification, or manufacturing release.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUILD_REPORT = ROOT / "cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1.json"
OUT = ROOT / "cad/reports/robot/front_arm_v5_load_path_and_actuation_gate_v1.json"

# Historical sensitivity case documented in arm-pivot-crossroller-bearing-v1.md
# and wheel-lift-mechanism-design.md. The 1,600 kg vehicle mass is unverified.
VERTICAL_DESIGN_LOAD_N = 4237.92
ROOT_MOMENT_NM = 2830.93
PIVOT_DESIGN_MOMENT_NM = 3680.00
VEHICLE_MASS_ASSUMPTION_KG = 1600.0


def r(value: float, digits: int = 3) -> float:
    return round(float(value), digits)


def build_report() -> dict:
    if not BUILD_REPORT.exists():
        raise FileNotFoundError(BUILD_REPORT)
    carriage = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    frame = carriage["fixed_frame"]
    pivot = carriage["pivot"]
    moving = carriage["moving_carriage"]

    spacing = float(frame["guide_rod_spacing_mm"])
    rod_diameter = float(frame["guide_rod_diameter_mm"])
    lever = PIVOT_DESIGN_MOMENT_NM / (spacing / 1000.0)
    guide_spacings = [30.0, 50.0, 75.0, 100.0, 150.0, 200.0, 250.0, 300.0]
    guide_sensitivity = [
        {
            "guide_center_spacing_mm": s,
            "moment_couple_reaction_per_guide_N": r(PIVOT_DESIGN_MOMENT_NM / (s / 1000.0), 1),
            "note": "Ideal two-line reaction couple; excludes direct shear, flexibility, preload and local effects.",
        }
        for s in guide_spacings
    ]
    target_reactions = [5000.0, 10000.0, 15000.0, 20000.0]
    required_spacings = [
        {
            "screening_reaction_target_per_guide_N": target,
            "required_center_spacing_mm": r(1000.0 * PIVOT_DESIGN_MOMENT_NM / target, 1),
            "note": "Arithmetic sensitivity only; target is not a bearing allowable or design approval.",
        }
        for target in target_reactions
    ]

    return {
        "schema_version": "1.0",
        "study": "front_arm_v5_load_path_and_actuation_gate_v1",
        "status": "screening_complete_current_v5_lift_carriage_architecture_rejected_for_service_load_path",
        "source_geometry": {
            "scene_report": str(BUILD_REPORT.relative_to(ROOT)),
            "lift_stroke_mm": carriage["kinematics"]["stroke_mm"],
            "guide_rod_diameter_mm": rod_diameter,
            "guide_center_spacing_mm": spacing,
            "guide_support_span_z_mm": frame["guide_rod_span_z_mm"],
            "anchor_plate_dimensions_mm": frame["lower_anchor_plate_mm"],
            "anchor_plate_center_mm": frame["lower_anchor_center_mm"],
            "vehicle_anchor_fasteners_defined": frame["vehicle_anchor_fasteners_defined"],
            "lead_screw_proxy_diameter_mm": frame["lead_screw_proxy_diameter_mm"],
            "lead_screw_threads_modelled": frame["lead_screw_threads_modelled"],
            "pivot_boss_diameter_mm": pivot["boss_diameter_mm"],
            "pivot_boss_height_mm": pivot["boss_height_mm"],
            "pivot_boss_closed_solid": pivot["boss_is_closed_solid"],
            "bearing_type_or_supplier_selected": moving["bearing_type_or_supplier_selected"],
            "thread_engagement_defined": moving["thread_engagement_defined"],
            "anti_backdrive_defined": moving["anti_backdrive_defined"],
        },
        "load_basis": {
            "vehicle_mass_assumption_kg": VEHICLE_MASS_ASSUMPTION_KG,
            "vehicle_mass_verified": False,
            "vertical_design_load_per_worst_arm_N": VERTICAL_DESIGN_LOAD_N,
            "nominal_root_moment_Nm": ROOT_MOMENT_NM,
            "pivot_screening_moment_Nm": PIVOT_DESIGN_MOMENT_NM,
            "provenance": [
                "docs/mechanical/wheel-lift-mechanism-design.md",
                "docs/mechanical/arm-pivot-crossroller-bearing-v1.md",
                "docs/mechanical/deployment-transmission-plan17-v3.md",
            ],
            "status": "historical_hypothetical_sensitivity_case_not_verified_vehicle_data",
        },
        "guide_reaction_screen": {
            "method": "R = M / s, ideal opposing reaction pair across guide center spacing",
            "current_v5_spacing_mm": spacing,
            "current_per_guide_reaction_N": r(lever, 1),
            "opposing_reaction_pair_total_magnitude_N": r(2.0 * lever, 1),
            "sensitivity": guide_sensitivity,
            "required_spacing_sensitivities": required_spacings,
            "decision": "reject_current_30mm_D8_rod_pair_as_a_service_moment_support_architecture",
            "limitation": "Not a rail/bearing rating calculation; actual moment split and frame compliance are unknown.",
        },
        "vertical_load_screen": {
            "total_vertical_design_load_N": VERTICAL_DESIGN_LOAD_N,
            "ideal_equal_share_two_guides_N_each": r(VERTICAL_DESIGN_LOAD_N / 2.0, 2),
            "single_guide_full_share_N": VERTICAL_DESIGN_LOAD_N,
            "decision": "do_not_route_vehicle_service_load_through_the_drive_screw_or_small_guide_rods",
            "required_architecture": "dedicated_positive_mechanical_locks_transfer_service_load_into_a_structural_subframe; actuator_positions_only_when_unloaded",
        },
        "pivot_interface_candidate": {
            "candidate": "THK RB20035H cross-roller ring (existing project candidate only)",
            "dimensions_mm": {"bore": 200.0, "outer_diameter": 295.0, "width": 35.0},
            "catalogue_basic_load_ratings_kN": {"dynamic_C": 175.0, "static_C0": 296.0},
            "housing_thickness_guideline_mm": 21.0,
            "presser_flange_thickness_guideline_mm": [17.5, 42.0],
            "presser_bolt_guideline": "For outer diameter 200–500mm, at least 16 equally spaced bolts, reference sizes M5–M12.",
            "previous_project_concept_mm": {"housing": 25.0, "presser_flange": 20.0, "bolt_count": 20, "bolt_size": "M8"},
            "compatibility_with_current_D34_boss": False,
            "selected_for_this_V5_assembly": False,
            "required_change": "replace the small open-surface D34 boss with a purpose-designed bearing housing, inner-ring hub, precision shoulders and retaining flange; redesign chassis support around the ring.",
            "caveat": "The earlier candidate ratings and mounting envelope do not approve the bearing for this application. Supplier calculation, exact RB-H installation drawing, stiffness, bolt group and fatigue review remain open.",
            "official_sources": [
                "https://www.thk.com/us/en/products/cross_roller_ring/cross_roller_ring/rb/rb-h/",
                "https://www.thk.com/us/en/products/cross_roller_ring/cross_roller_ring/design/0002/",
            ],
        },
        "mechanical_architecture_gates": {
            "chassis_mount": {
                "status": "BLOCKED",
                "reason": "Current vehicle host is a nominal surface/envelope mesh; wall thickness, cross-section, material, weld access and real anchor zones are not defined. The 44x22x4mm base plate has no chassis fastener pattern.",
                "next_input": "physical or OEM section drawing of the host rail/crossmember, wall thickness, material, and permitted attachment zones",
            },
            "linear_guidance": {
                "status": "REDESIGN_REQUIRED",
                "reason": "Two D8 rods at 30mm pitch create an ideal 122.7kN opposing reaction per guide under the historical 3.68kN.m sensitivity moment.",
                "target": "wide-spaced profile guide rails or a purpose-built captured carriage with supplier moment/static ratings and calculated support stiffness",
            },
            "threaded_drive": {
                "status": "NOT_SELECTED",
                "reason": "Current D6 proxy is smooth, has no threads, thrust bearings, nut material, support arrangement or actuator data.",
                "candidate_direction": "central trapezoidal screw with fixed/floating end support, sized only for unloaded positioning force; a TR24x5 exists in a separate wheel-lift design and is not automatically transferable",
            },
            "pivot_axial_retention": {
                "status": "NOT_DEFINED",
                "reason": "D34x12 boss is an open surface with no raceway, shaft shoulder, axial clamp or retaining flange.",
                "candidate_direction": "cross-roller ring with its separable ring captured by a supplier-compliant rigid presser flange and the rotating ring integrated into a shoulder-controlled hub",
            },
            "anti_backdrive": {
                "status": "REQUIREMENT_DEFINED_NOT_DESIGNED",
                "reason": "No independent restraint exists in the V5 carriage model.",
                "required_layers": [
                    "normally-engaged motor brake as a secondary restraint",
                    "independent positive mechanical locks between the moving carriage and fixed structural frame",
                    "lock-state sensing and a control interlock; no reliance on screw self-locking alone",
                ],
            },
        },
        "decision": {
            "current_v5_carriage_accepted_as_load_bearing": False,
            "D8_rod_pair_accepted_for_service_moment": False,
            "D6_proxy_accepted_as_power_screw": False,
            "RB20035H_selected_for_V5": False,
            "chassis_mount_defined": False,
            "pivot_axial_retention_defined": False,
            "anti_backdrive_hardware_defined": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
        },
        "next_design_sequence": [
            "capture the real chassis rail/crossmember section and permitted fastening/welding zones",
            "set a verified worst-case vertical, horizontal and overturning load set, including transient and uneven load share",
            "redesign the V5 lift frame with guide rails far enough apart for the calculated moment and supplier ratings",
            "integrate the pivot bearing as a large annular interface with a controlled inner hub and outer retaining flange",
            "size the screw, thrust bearings, motor and brake for unloaded motion only",
            "design independent positive locks to carry the service load directly into the chassis subframe",
            "run full-cycle clearance, stiffness, fastener, fatigue and independent validation before any physical prototype",
        ],
        "limitations": [
            "Load values are historical assumptions, not measured vehicle or actuator data.",
            "Guide reaction is an ideal static couple and omits frame flexibility, preload, impact, alignment and contact distribution.",
            "Catalogue load ratings are not application approval and do not replace supplier selection and mounting instructions.",
            "No physical chassis dimensions, materials, fastening, weld, bearing fit, actuator force, brake torque or safety factor have been verified.",
        ],
    }


def main() -> None:
    report = build_report()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"REPORT={OUT.relative_to(ROOT)}")
    print(f"CURRENT_GUIDE_REACTION_N={report['guide_reaction_screen']['current_per_guide_reaction_N']}")
    print(f"GUIDE_SPACING_REQUIRED_FOR_15KN_MM={report['guide_reaction_screen']['required_spacing_sensitivities'][2]['required_center_spacing_mm']}")
    print(f"STATUS={report['status']}")


if __name__ == "__main__":
    main()
