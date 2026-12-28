#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen provisional AF, axial-seat and M3 engagement tolerance envelopes for V3/V4."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REPORT = ROOT / "simulation/results/compact_v2_mecanum_threaded_captive_nut_tolerance_envelope_v1.json"

CANDIDATES = {
    "V3_AF5P5": {
        "validation": ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v3_validation.json",
        "pocket_af_mm": 5.5,
    },
    "V4_AF5P4": {
        "validation": ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_threaded_captive_nut_candidate_v4_validation.json",
        "pocket_af_mm": 5.4,
    },
}

NUT_AF_NOMINAL_MM = 5.3
NUT_THICKNESS_NOMINAL_MM = 2.4
MONOBLOCK_DEPTH_NOMINAL_MM = 2.0
CAP_SEAT_DEPTH_NOMINAL_MM = 0.5
THREAD_PITCH_MM = 0.5
THREAD_ENGAGEMENT_GROUP_N_LIMITS_MM = (1.5, 4.5)

TOLERANCES = {
    "pocket_across_flats_plus_minus_mm": 0.02,
    "nut_across_flats_plus_minus_mm": 0.02,
    "monoblock_pocket_depth_plus_minus_mm": 0.01,
    "cap_seat_depth_plus_minus_mm": 0.01,
    "nut_thickness_plus_minus_mm": 0.02,
}


def one_sided_rotation_limit_deg(pocket_af_mm: float, nut_af_mm: float) -> float | None:
    """Rigid aligned regular-hex model; return rotation to first wall contact."""
    if pocket_af_mm < nut_af_mm:
        return None
    if math.isclose(pocket_af_mm, nut_af_mm, abs_tol=1e-12):
        return 0.0
    ratio = math.sqrt(3.0) * pocket_af_mm / (2.0 * nut_af_mm)
    if ratio >= 1.0:
        return 30.0
    return 30.0 - math.degrees(math.acos(ratio))


def candidate_case(name: str, spec: dict) -> dict:
    source = json.loads(spec["validation"].read_text(encoding="utf-8"))
    expected_status = (
        "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V3_GEOMETRY_ONLY"
        if name.startswith("V3")
        else "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_THREADED_CAPTIVE_NUT_V4_GEOMETRY_ONLY"
    )
    if source.get("status") != expected_status:
        raise RuntimeError(f"{name} source validation does not pass: {source.get('status')}")
    if source["counts"]["captive_nut_envelopes"] != 144:
        raise RuntimeError(f"{name} does not contain 144 captive nuts")

    pocket_nom = float(source["dimensions"]["monoblock_hex_pocket_across_flats_mm"])
    nut_nom = float(source["dimensions"]["captive_nut_across_flats_mm"])
    pocket_tol = TOLERANCES["pocket_across_flats_plus_minus_mm"]
    nut_tol = TOLERANCES["nut_across_flats_plus_minus_mm"]
    pocket_min, pocket_max = pocket_nom - pocket_tol, pocket_nom + pocket_tol
    nut_min, nut_max = nut_nom - nut_tol, nut_nom + nut_tol

    af_clearance_min = pocket_min - nut_max
    af_clearance_max = pocket_max - nut_min
    backlash_min = one_sided_rotation_limit_deg(pocket_min, nut_max)
    backlash_max = one_sided_rotation_limit_deg(pocket_max, nut_min)

    return {
        "candidate": name,
        "source_validation_report": str(spec["validation"].relative_to(ROOT)),
        "nominal_pocket_across_flats_mm": pocket_nom,
        "nominal_nut_across_flats_mm": nut_nom,
        "nominal_total_af_clearance_mm": round(pocket_nom - nut_nom, 6),
        "nominal_clearance_per_flat_mm": round((pocket_nom - nut_nom) / 2.0, 6),
        "pocket_af_range_mm": [round(pocket_min, 6), round(pocket_max, 6)],
        "nut_af_range_mm": [round(nut_min, 6), round(nut_max, 6)],
        "worst_case_total_af_clearance_range_mm": [
            round(af_clearance_min, 6),
            round(af_clearance_max, 6),
        ],
        "worst_case_clearance_per_flat_range_mm": [
            round(af_clearance_min / 2.0, 6),
            round(af_clearance_max / 2.0, 6),
        ],
        "guaranteed_noninterfering_across_flats_fit": af_clearance_min >= 0.0,
        "rigid_hex_total_backlash_range_deg": [
            round(2.0 * backlash_min, 6) if backlash_min is not None else None,
            round(2.0 * backlash_max, 6) if backlash_max is not None else None,
        ],
        "interpretation": (
            "Guaranteed positive AF clearance in the provisional independent tolerance box."
            if af_clearance_min > 0.0
            else "AF fit is not guaranteed over the provisional tolerance box."
        ),
    }


def axial_and_thread_stack() -> dict:
    mono_nom = MONOBLOCK_DEPTH_NOMINAL_MM
    cap_nom = CAP_SEAT_DEPTH_NOMINAL_MM
    nut_nom = NUT_THICKNESS_NOMINAL_MM
    mono_tol = TOLERANCES["monoblock_pocket_depth_plus_minus_mm"]
    cap_tol = TOLERANCES["cap_seat_depth_plus_minus_mm"]
    nut_tol = TOLERANCES["nut_thickness_plus_minus_mm"]

    pocket_depth_min = mono_nom - mono_tol + cap_nom - cap_tol
    pocket_depth_max = mono_nom + mono_tol + cap_nom + cap_tol
    nut_thickness_min = nut_nom - nut_tol
    nut_thickness_max = nut_nom + nut_tol
    axial_gap_min = pocket_depth_min - nut_thickness_max
    axial_gap_max = pocket_depth_max - nut_thickness_min

    engagement_min = nut_thickness_min
    engagement_max = nut_thickness_max
    group_min, group_max = THREAD_ENGAGEMENT_GROUP_N_LIMITS_MM
    pitch_count_min = engagement_min / THREAD_PITCH_MM
    pitch_count_max = engagement_max / THREAD_PITCH_MM

    return {
        "monoblock_pocket_depth_nominal_mm": mono_nom,
        "cap_seat_depth_nominal_mm": cap_nom,
        "combined_pocket_depth_nominal_mm": mono_nom + cap_nom,
        "combined_pocket_depth_range_mm": [
            round(pocket_depth_min, 6),
            round(pocket_depth_max, 6),
        ],
        "nut_thickness_nominal_mm": nut_nom,
        "nut_thickness_range_mm": [
            round(nut_thickness_min, 6),
            round(nut_thickness_max, 6),
        ],
        "worst_case_axial_free_clearance_range_mm": [
            round(axial_gap_min, 6),
            round(axial_gap_max, 6),
        ],
        "guaranteed_positive_axial_clearance": axial_gap_min > 0.0,
        "thread_designation": "M3x0.5",
        "thread_tolerance_pair_candidate": "6H/6g",
        "nominal_thread_engagement_mm": nut_nom,
        "engagement_range_mm": [round(engagement_min, 6), round(engagement_max, 6)],
        "pitch_range": [round(pitch_count_min, 6), round(pitch_count_max, 6)],
        "iso_965_1_2026_group_N_limits_for_M3x0p5_mm": [group_min, group_max],
        "all_engagement_cases_in_normal_group_N": (
            engagement_min > group_min and engagement_max <= group_max
        ),
        "scope_note": (
            "Engagement length is the nominal axial thread envelope. Tap lead, entry chamfer, "
            "runout and actual full-form thread length are not represented."
        ),
    }


def main() -> None:
    candidates = [candidate_case(name, spec) for name, spec in CANDIDATES.items()]
    v3, v4 = candidates
    axial = axial_and_thread_stack()

    report = {
        "audit": "compact_v2_mecanum_threaded_captive_nut_tolerance_envelope_v1",
        "status": "PROVISIONAL_THREAD_AND_CAPTURE_TOLERANCE_ENVELOPE_SCREEN_GEOMETRY_ONLY",
        "inputs": {
            **TOLERANCES,
            "nominal_nut_af_mm": NUT_AF_NOMINAL_MM,
            "nominal_nut_thickness_mm": NUT_THICKNESS_NOMINAL_MM,
            "nominal_monoblock_depth_mm": MONOBLOCK_DEPTH_NOMINAL_MM,
            "nominal_cap_seat_depth_mm": CAP_SEAT_DEPTH_NOMINAL_MM,
            "proposed_process_capability_confirmed": False,
            "tolerances_are_design_targets_not_selected_manufacturing_limits": True,
        },
        "hex_fit_comparison": candidates,
        "axial_and_thread_stack": axial,
        "comparison": {
            "v4_nominal_total_hex_backlash_reduction_percent_vs_v3": round(
                100.0 * (
                    1.0 - (
                        one_sided_rotation_limit_deg(5.4, 5.3)
                        / one_sided_rotation_limit_deg(5.5, 5.3)
                    )
                ),
                3,
            ),
            "v4_minimum_af_clearance_mm": v4["worst_case_total_af_clearance_range_mm"][0],
            "v3_minimum_af_clearance_mm": v3["worst_case_total_af_clearance_range_mm"][0],
        },
        "inspection_plan": [
            {
                "feature": "Captive nut and pocket across flats",
                "proposed_check": "Measure across flats at multiple orientations with calibrated micrometer/CMM; inspect burrs and corner breaks.",
                "acceptance_basis": "Use the drawing's explicit limit dimensions, derived from the selected process after supplier capability confirmation.",
            },
            {
                "feature": "Combined nut-pocket depth",
                "proposed_check": "Measure monoblock pocket and cap seat depths from their defined mating-face datums; record both components and the stack.",
                "acceptance_basis": "Provisional ±0.01 mm per depth component; verify stack clearance remains positive.",
            },
            {
                "feature": "Captive-nut thickness",
                "proposed_check": "Measure each insert thickness with calibrated micrometer; record maximum and minimum.",
                "acceptance_basis": "Provisional 2.40 ±0.02 mm target, subject to supplier process capability.",
            },
            {
                "feature": "Internal M3x0.5 thread",
                "proposed_check": "Use calibrated GO/NO-GO plug gauges for the selected internal thread class.",
                "acceptance_basis": "6H candidate under ISO 965-2:2024; actual gauge limits must be derived from the purchased standard and released drawing.",
            },
            {
                "feature": "External M3x0.5 thread",
                "proposed_check": "Use calibrated GO/NO-GO ring gauges for the selected external thread class.",
                "acceptance_basis": "6g candidate under ISO 965-2:2024; actual gauge limits must be derived from the purchased standard and released drawing.",
            },
        ],
        "limitations": [
            "The ±0.02 / ±0.01 mm values are proposed sensitivity targets only. No shop, machining process, inspection capability or cost has been confirmed.",
            "Across-flats tolerance is applied as independent symmetric dimensional variation; corner radii, coatings, burrs, orientation error and elastic deformation are excluded.",
            "The rigid regular-hex backlash model estimates first contact only. It is not anti-rotation torque capacity or wall-bearing strength.",
            "The axial stack is worst-case arithmetic using independent variations; cap/monoblock clamp closure, preload, deformation and assembly sequence are not simulated.",
            "6H/6g class labels are proposed drawing callouts, not proof of gauge acceptance; the actual thread helix and flank geometry remain absent from CAD.",
            "The 2.4 mm engagement is a geometric envelope. Effective full-form thread length can be lower due to tap lead, entry chamfer and runout.",
            "No material, strength class, preload, torque, thread stripping capacity, fatigue or joint load capacity is selected or validated.",
            "The V3 and V4 source validations are geometry-only and do not authorize structural or manufacturing release.",
        ],
        "authorizations": {
            "tolerance_class_selected": False,
            "manufacturing_process_confirmed": False,
            "thread_gauge_acceptance_validated": False,
            "anti_rotation_torque_capacity_validated": False,
            "thread_strength_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
        },
        "references": [
            {
                "reference": "ISO 965-2:2024",
                "use": "Standard defines limits of sizes and contains tolerance classes 6H and 6g for M1.6 to M100.",
                "url": "https://www.iso.org/standard/87890.html",
            },
            {
                "reference": "ISO 965-1:2026",
                "use": "Current tolerance-system edition; Table 6 classifies thread engagement length groups. For M3x0.5, normal group N spans >1.5 mm to 4.5 mm.",
                "url": "https://www.iso.org/standard/87889.html",
            },
            {
                "reference": "Tissenbach metric thread data",
                "use": "Basic M3x0.5 reference sizes: pitch 0.5 mm, external root 2.387 mm and recommended tap drill 2.5 mm.",
                "url": "https://www.tissenbach.com/en/tools/threads",
            },
        ],
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("V3_AF_CLEARANCE", v3["worst_case_total_af_clearance_range_mm"])
    print("V4_AF_CLEARANCE", v4["worst_case_total_af_clearance_range_mm"])
    print("V3_BACKLASH", v3["rigid_hex_total_backlash_range_deg"])
    print("V4_BACKLASH", v4["rigid_hex_total_backlash_range_deg"])
    print("AXIAL_GAP", axial["worst_case_axial_free_clearance_range_mm"])
    print("ENGAGEMENT", axial["engagement_range_mm"], "GROUP_N", axial["all_engagement_cases_in_normal_group_N"])
    print("REPORT", REPORT.relative_to(ROOT))


if __name__ == "__main__":
    main()
