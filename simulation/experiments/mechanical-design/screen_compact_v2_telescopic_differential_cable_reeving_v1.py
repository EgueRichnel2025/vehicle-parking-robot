#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen a paired antagonistic cable reeving for the compact V2 telescope.

The two fixed-length cable paths couple Stage 2 to Stage 1 at an absolute
3:1 displacement ratio. This is a geometric/kinematic screen, not a cable,
sheave, anchor, tensioner, fatigue or actuation design.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "simulation/results"
REPORT_PATH = RESULTS / "compact_v2_telescopic_differential_cable_reeving_v1.json"
SWEEP_PATH = RESULTS / "compact_v2_telescopic_differential_cable_reeving_sweep_v1.csv"

STAGE1_STROKE_MM = 96.0
STAGE2_RELATIVE_STROKE_MM = 192.0
STAGE2_ABSOLUTE_STROKE_MM = STAGE1_STROKE_MM + STAGE2_RELATIVE_STROKE_MM
STAGE1_LENGTH_MM = 261.0
STAGE2_LENGTH_MM = 261.0
ROOT_LENGTH_MM = 149.0
ROOT_REAR_SHEAVE_X_MM = -30.0
ROOT_FRONT_SHEAVE_X_MM = ROOT_LENGTH_MM
SHEAVE_PITCH_DIAMETER_MM = 10.0
SHEAVE_PITCH_RADIUS_MM = SHEAVE_PITCH_DIAMETER_MM / 2.0
CABLE_DIAMETER_MM = 1.0
CABLE_D_TO_D_RATIO = SHEAVE_PITCH_DIAMETER_MM / CABLE_DIAMETER_MM
CABLE_CROSSOVER_TRANSFER_MM = 6.0
SAMPLE_STEP_MM = 1.0


def stage_positions(stage1_mm: float) -> dict[str, float]:
    if not -1e-9 <= stage1_mm <= STAGE1_STROKE_MM + 1e-9:
        raise ValueError("Stage-1 position is outside the design stroke")
    stage2_abs = 3.0 * stage1_mm
    return {
        "stage1_proximal_mm": stage1_mm,
        "stage1_distal_mm": stage1_mm + STAGE1_LENGTH_MM,
        "stage2_proximal_mm": stage2_abs,
        "stage2_distal_mm": stage2_abs + STAGE2_LENGTH_MM,
        "stage2_absolute_mm": stage2_abs,
        "stage2_relative_mm": stage2_abs - stage1_mm,
    }


def _tangent_lengths(center_spans: list[float]) -> list[float]:
    """Straight tangent spans between horizontal top/bottom tangent points.

    Each 180-degree wrap connects a z=+r tangent to a z=-r tangent at the
    same sheave X coordinate. Hence each straight span equals its X separation;
    wrap arcs are added separately. The return lane is laterally offset by a
    fixed crossover length, not folded into these three X spans.
    """
    if len(center_spans) != 3:
        raise ValueError("Each reeving path must contain exactly three variable spans")
    return list(center_spans)


def extension_path(stage1_mm: float) -> dict[str, Any]:
    p = stage_positions(stage1_mm)
    spans = [
        p["stage1_proximal_mm"] - ROOT_REAR_SHEAVE_X_MM,
        p["stage1_distal_mm"] - ROOT_REAR_SHEAVE_X_MM,
        p["stage1_distal_mm"] - p["stage2_proximal_mm"],
    ]
    tangents = _tangent_lengths(spans)
    wraps = 2
    wrap_length = wraps * math.pi * SHEAVE_PITCH_RADIUS_MM
    total = sum(tangents) + wrap_length
    return {
        "center_spans_mm": spans,
        "straight_tangent_spans_mm": tangents,
        "wrap_count_180deg": wraps,
        "wrap_arc_length_mm": wrap_length,
        "constant_crossover_length_mm": 0.0,
        "total_geometric_cable_length_mm": total,
        "stage2_force_direction": "+X_EXTENSION",
        "stage1_reaction_coefficient": -3.0,
    }


def retraction_path(stage1_mm: float) -> dict[str, Any]:
    p = stage_positions(stage1_mm)
    spans = [
        p["stage2_distal_mm"] - p["stage1_proximal_mm"],
        ROOT_FRONT_SHEAVE_X_MM - p["stage1_proximal_mm"],
        ROOT_FRONT_SHEAVE_X_MM - p["stage1_proximal_mm"],
    ]
    tangents = _tangent_lengths(spans)
    wraps = 3
    wrap_length = wraps * math.pi * SHEAVE_PITCH_RADIUS_MM
    total = sum(tangents) + wrap_length + CABLE_CROSSOVER_TRANSFER_MM
    return {
        "center_spans_mm": spans,
        "straight_tangent_spans_mm": tangents,
        "wrap_count_180deg": wraps,
        "wrap_arc_length_mm": wrap_length,
        "constant_crossover_length_mm": CABLE_CROSSOVER_TRANSFER_MM,
        "total_geometric_cable_length_mm": total,
        "stage2_force_direction": "-X_RETRACTION",
        "stage1_reaction_coefficient": 3.0,
    }


def build_report() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    positions = [round(x * SAMPLE_STEP_MM, 9)
                 for x in range(int(STAGE1_STROKE_MM / SAMPLE_STEP_MM) + 1)]
    rows: list[dict[str, Any]] = []
    for x1 in positions:
        p = stage_positions(x1)
        ext = extension_path(x1)
        ret = retraction_path(x1)
        rows.append({
            "stage1_translation_mm": x1,
            "stage2_absolute_translation_mm": p["stage2_absolute_mm"],
            "stage2_relative_translation_mm": p["stage2_relative_mm"],
            "root_stage1_overlap_mm": ROOT_LENGTH_MM - x1,
            "stage1_stage2_overlap_mm": STAGE1_LENGTH_MM - p["stage2_relative_mm"],
            "extension_cable_length_mm": ext["total_geometric_cable_length_mm"],
            "retraction_cable_length_mm": ret["total_geometric_cable_length_mm"],
            "extension_minimum_tangent_mm": min(ext["straight_tangent_spans_mm"]),
            "retraction_minimum_tangent_mm": min(ret["straight_tangent_spans_mm"]),
            "extension_minimum_center_span_mm": min(ext["center_spans_mm"]),
            "retraction_minimum_center_span_mm": min(ret["center_spans_mm"]),
        })

    ext_lengths = [r["extension_cable_length_mm"] for r in rows]
    ret_lengths = [r["retraction_cable_length_mm"] for r in rows]
    ext_tangents = [r["extension_minimum_tangent_mm"] for r in rows]
    ret_tangents = [r["retraction_minimum_tangent_mm"] for r in rows]
    max_ext_variation = max(ext_lengths) - min(ext_lengths)
    max_ret_variation = max(ret_lengths) - min(ret_lengths)
    min_root_overlap = min(r["root_stage1_overlap_mm"] for r in rows)
    min_interstage_overlap = min(r["stage1_stage2_overlap_mm"] for r in rows)
    min_tangent_ext = min(ext_tangents)
    min_tangent_ret = min(ret_tangents)

    report: dict[str, Any] = {
        "schema_version": "1.0",
        "study": "compact_v2_telescopic_differential_cable_reeving_v1",
        "status": "PAIRED_ANTAGONISTIC_CABLES_PROVE_3_TO_1_TELESCOPIC_KINEMATICS_STUDY_ONLY",
        "target_motion": {
            "stage1_stroke_mm": STAGE1_STROKE_MM,
            "stage2_relative_stroke_mm": STAGE2_RELATIVE_STROKE_MM,
            "stage2_absolute_stroke_mm": STAGE2_ABSOLUTE_STROKE_MM,
            "stage2_absolute_to_stage1_ratio": 3.0,
            "stage2_relative_to_stage1_ratio": 2.0,
            "deployment_sequence": [
                "Stage 1 is driven distally by a separate root-side actuator.",
                "The paired fixed-length cable paths constrain Stage 2 to move at 3x the Stage-1 absolute speed.",
                "Stage 2 therefore moves 2x the Stage-1 stroke relative to Stage 1, simultaneously with Stage 1.",
                "Retraction reverses the same relation; the opposing cable carries the reverse-direction tension.",
            ],
            "motion_profile_comparison": {
                "existing_v2_profile": "sequential: Stage 1 completes 96 mm before Stage 2 begins its 192 mm relative stroke",
                "cable_reeving_profile": "simultaneous: Stage 2 absolute position is 3x Stage-1 position throughout the stroke",
                "profiles_are_equivalent": False,
                "example_at_50_percent_stage1_travel": {
                    "stage1_mm": 48.0,
                    "cable_stage2_absolute_mm": 144.0,
                    "cable_stage2_relative_mm": 96.0,
                    "existing_sequential_stage2_absolute_mm": 48.0,
                    "existing_sequential_stage2_relative_mm": 0.0,
                },
                "sequential_operation_requires": "a two-phase mechanical latch/clutch or a second independently controlled drive; neither is included in this cable screen",
            },
        },
        "member_geometry_mm": {
            "root_fixed_guide_length": ROOT_LENGTH_MM,
            "stage1_member_length": STAGE1_LENGTH_MM,
            "stage2_member_length": STAGE2_LENGTH_MM,
            "root_rear_sheave_x": ROOT_REAR_SHEAVE_X_MM,
            "root_front_sheave_x": ROOT_FRONT_SHEAVE_X_MM,
            "root_overlap_at_full_stage1_extension": min_root_overlap,
            "interstage_overlap_at_full_stage2_extension": min_interstage_overlap,
        },
        "sheave_and_cable_candidates": {
            "wire_rope_diameter_mm": CABLE_DIAMETER_MM,
            "sheave_pitch_diameter_mm": SHEAVE_PITCH_DIAMETER_MM,
            "sheave_radius_mm": SHEAVE_PITCH_RADIUS_MM,
            "sheave_to_cable_diameter_ratio": CABLE_D_TO_D_RATIO,
            "extension_path_180deg_wrap_count": 2,
            "retraction_path_180deg_wrap_count": 3,
            "retraction_root_block_crossover_transfer_length_mm": CABLE_CROSSOVER_TRANSFER_MM,
            "status": "illustrative packaging values only; rope construction and minimum sheave diameter require supplier confirmation",
        },
        "extension_cable_path": {
            "route": [
                "Stage-1 proximal dead-end anchor at x1.",
                "Root-fixed rear sheave at x=-30 mm.",
                "Stage-1 distal sheave at x1+261 mm.",
                "Stage-2 proximal dead-end anchor at x2.",
            ],
            "centerline_length_equation_mm": "(x1+30) + (x1+291) + (261+x1-x2) = 3*x1 - x2 + 582",
            "fixed_length_constraint": "x2 = 3*x1",
            "stage2_force_direction": "+X_EXTENSION",
            "stage1_force_coefficient_per_stage2_cable_tension": -3.0,
            "length_at_stow_mm_including_wrap_arcs": ext_lengths[0],
            "length_at_full_extension_mm_including_wrap_arcs": ext_lengths[-1],
            "max_length_variation_over_full_stroke_mm": max_ext_variation,
            "minimum_straight_tangent_span_mm_over_full_stroke": min_tangent_ext,
        },
        "retraction_cable_path": {
            "route": [
                "Stage-2 distal dead-end anchor at x2+261 mm.",
                "Stage-1 proximal moving sheave at x1.",
                "Root-fixed distal reversing sheave block at x=149 mm.",
                "Stage-1 proximal dead-end anchor through a separated return lane.",
            ],
            "centerline_length_equation_mm": "(x2+261-x1) + (149-x1) + (149-x1) = x2 - 3*x1 + 559",
            "fixed_length_constraint": "x2 = 3*x1",
            "stage2_force_direction": "-X_RETRACTION",
            "stage1_force_coefficient_per_stage2_cable_tension": 3.0,
            "length_at_stow_mm_including_wrap_arcs_and_crossover": ret_lengths[0],
            "length_at_full_extension_mm_including_wrap_arcs_and_crossover": ret_lengths[-1],
            "max_length_variation_over_full_stroke_mm": max_ret_variation,
            "minimum_straight_tangent_span_mm_over_full_stroke": min_tangent_ret,
            "note": "The root reversing block needs separated inlet/return grooves so the parallel spans do not overlap; exact crossover geometry and sheave side plates remain to be designed.",
        },
        "mechanical_ratio": {
            "stage2_output_force_per_active_cable_tension": 1.0,
            "stage1_reaction_force_per_active_cable_tension": 3.0,
            "ideal_force_displacement_product_check": "F1*dx1 = F2*dx2 for dx2=3*dx1 implies F1=3*F2",
            "paired_cables_are_antagonistic": True,
            "preload_or_tension_equalizer_required": True,
            "tensioner_design_complete": False,
        },
        "screen_results": {
            "samples": len(rows),
            "max_extension_cable_length_variation_mm": max_ext_variation,
            "max_retraction_cable_length_variation_mm": max_ret_variation,
            "minimum_root_stage1_overlap_mm": min_root_overlap,
            "minimum_stage1_stage2_overlap_mm": min_interstage_overlap,
            "minimum_extension_tangent_span_mm": min_tangent_ext,
            "minimum_retraction_tangent_span_mm": min_tangent_ret,
            "all_extension_and_retraction_spans_positive": min_tangent_ext > 0.0 and min_tangent_ret > 0.0,
            "both_paths_impose_same_3_to_1_absolute_kinematic_ratio": max_ext_variation < 1e-8 and max_ret_variation < 1e-8,
        },
        "required_next_checks": [
            "Create a three-dimensional pulley-block and cable layout on opposite faces of the telescopic member; verify the retraction root block has distinct inlet and return lanes.",
            "Check sheave, anchor and cable sweep against the complete vehicle underbody, exhaust, control arms, yaw cartridge, Mecanum wheels and rails at all 21 or more sampled poses.",
            "Select a wire-rope construction and supplier minimum D/d ratio; validate actual groove profile, fleet angle, wrap angle and terminations.",
            "Define pre-tension, adjustment, equalization, cable stretch and replacement procedure so one cable cannot go slack or overload the other.",
            "Design a root-side actuator for Stage 1's 96 mm motion and prove its mounting and reaction load path without an external sidecar motor.",
            "Size cable tension, sheave bearing reactions, pins, anchors, brackets, cable fatigue and impact using the actual deployment load envelope.",
        ],
        "authorizations": {
            "cable_architecture_selected": False,
            "wire_rope_selected": False,
            "sheaves_selected": False,
            "anchors_and_tensioners_designed": False,
            "stage1_actuator_selected": False,
            "full_vehicle_clearance_validated": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "Cable centerline lengths use collinear span equations with ideal 180-degree sheave wraps; lateral and vertical fleet-angle effects are excluded.",
            "Sheave pitch diameter 10 mm and wire-rope diameter 1 mm are placeholders; D/d=10 is not approved until a rope supplier confirms its construction-specific minimum bend ratio.",
            "The retraction route requires a multi-groove root reversing block and separated return lane; its three-dimensional crossover and side plates have not been packaged.",
            "Cable compliance, stretch, pre-tension, friction, hysteresis, backlash, termination slip, sheave bearing losses and dynamic shock are not modelled.",
            "The paired paths are unilateral tension members. A positive preload/equalization strategy is required for bidirectional motion and fault handling.",
            "This cable topology produces simultaneous Stage-1 and Stage-2 motion, unlike the sequential V2 animation. It must not replace the sequential motion profile unless the control/mechanical requirement is deliberately changed.",
            "No actuator for Stage 1, full-scene CAD integration, collision analysis, force sizing, FEA, loaded motion or manufacturing release is included.",
        ],
        "outputs": {"report": str(REPORT_PATH.relative_to(ROOT)), "sweep": str(SWEEP_PATH.relative_to(ROOT))},
    }
    return report, rows


def write_outputs(report: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with SWEEP_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    report, rows = build_report()
    write_outputs(report, rows)
    print("STATUS", report["status"])
    print("SCREEN_RESULTS", report["screen_results"])
    print("EXTENSION_PATH", report["extension_cable_path"])
    print("RETRACTION_PATH", report["retraction_cable_path"])
    print("REPORT", REPORT_PATH)
    print("SWEEP", SWEEP_PATH)


if __name__ == "__main__":
    main()
