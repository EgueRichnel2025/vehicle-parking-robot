#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen compact V2 two-stage telescope drive kinematics and section envelopes.

This is an analytical architecture screen, not a released drivetrain design.
It compares the existing nested-screw proposal with a single-actuator 3:1
compound rack-and-pinion cascade that gives the required 96 + 192 mm motion.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "simulation/results"
REPORT_PATH = RESULTS / "compact_v2_telescopic_drive_architecture_screen_v1.json"
SWEEP_PATH = RESULTS / "compact_v2_telescopic_drive_architecture_sweep_v1.csv"

# Geometry carried forward from the V2 captured-stop telescope report.
STAGE1_STROKE_MM = 96.0
STAGE2_RELATIVE_STROKE_MM = 192.0
TOTAL_TIP_STROKE_MM = STAGE1_STROKE_MM + STAGE2_RELATIVE_STROKE_MM
ROOT_CHANNEL_MM = (40.0, 12.0)
STAGE1_OUTER_MM = (38.0, 10.0)
STAGE1_INTERNAL_CHANNEL_MM = (28.0, 5.5)
STAGE2_OUTER_MM = (26.0, 4.5)
ROOT_BEAM_OUTER_WIDTH_MM = 54.0
STAGE1_MEMBER_LENGTH_MM = 261.0
STAGE2_MEMBER_LENGTH_MM = 261.0
ROOT_FIXED_BEAM_LENGTH_MM = 149.0
MIN_STAGE2_OVERLAP_MM = 69.0

# Illustrative gear tooth counts/modules for kinematic and coarse-envelope checks.
INPUT_RACK_MODULE_MM = 0.5
INPUT_PINION_TEETH = 16
CASCADE_MODULE_MM = 0.4
CASCADE_SMALL_TEETH = 16
CASCADE_LARGE_TEETH = 32
GEAR_FACE_WIDTH_MM = 3.0
GEAR_PLANE_GAP_MM = 0.5
CASCADE_SIDE_BAY_MM = (ROOT_BEAM_OUTER_WIDTH_MM - STAGE1_OUTER_MM[0]) / 2.0
RACK_END_MARGIN_MM = 10.0
GEAR_ENGAGEMENT_MARGIN_MM = 5.0
SCREW_SHAFT_SCREEN_DIAMETERS_MM = (4.0, 5.0, 6.0, 8.0)


def gear_geometry(module_mm: float, teeth: int) -> dict[str, float | int]:
    """Return standard full-depth spur-gear pitch/outside geometry."""
    if module_mm <= 0 or teeth < 6:
        raise ValueError("Gear module must be positive and tooth count at least six")
    pitch_diameter = module_mm * teeth
    outside_diameter = module_mm * (teeth + 2)
    return {
        "module_mm": module_mm,
        "teeth": teeth,
        "pitch_diameter_mm": pitch_diameter,
        "outside_diameter_mm": outside_diameter,
        "pitch_radius_mm": pitch_diameter / 2.0,
        "circular_pitch_mm": math.pi * module_mm,
    }


def common_root_stage1_stage2_overlap(stage1_mm: float) -> dict[str, float]:
    """Axial intersection shared by root, stage 1 and stage 2 at one pose."""
    if stage1_mm < -1e-9 or stage1_mm > STAGE1_STROKE_MM + 1e-9:
        raise ValueError("Stage-1 position is outside the design stroke")
    stage2_absolute = 3.0 * stage1_mm
    intervals = {
        "root": (0.0, ROOT_FIXED_BEAM_LENGTH_MM),
        "stage1": (stage1_mm, stage1_mm + STAGE1_MEMBER_LENGTH_MM),
        "stage2": (stage2_absolute, stage2_absolute + STAGE2_MEMBER_LENGTH_MM),
    }
    start = max(bounds[0] for bounds in intervals.values())
    end = min(bounds[1] for bounds in intervals.values())
    return {
        "common_start_mm": start,
        "common_end_mm": max(start, end),
        "common_overlap_mm": max(0.0, end - start),
        "stage1_translation_mm": stage1_mm,
        "stage2_absolute_translation_mm": stage2_absolute,
    }


def cascade_pose(stage1_mm: float) -> dict[str, float]:
    """Position relation for a compound pinion rolling on a fixed rack.

    The small gear rolls on a stationary rack. A coaxial gear with twice the
    pitch radius drives the stage-2 rack on the opposite side. Thus the stage-2
    rack absolute velocity is 3*v1; its motion relative to stage 1 is 2*v1.
    """
    if stage1_mm < -1e-9 or stage1_mm > STAGE1_STROKE_MM + 1e-9:
        raise ValueError("Stage-1 position is outside the design stroke")
    small = gear_geometry(CASCADE_MODULE_MM, CASCADE_SMALL_TEETH)
    large = gear_geometry(CASCADE_MODULE_MM, CASCADE_LARGE_TEETH)
    ratio = float(large["pitch_radius_mm"]) / float(small["pitch_radius_mm"])
    rotation_rad = stage1_mm / float(small["pitch_radius_mm"])
    stage2_absolute = (1.0 + ratio) * stage1_mm
    return {
        "stage1_translation_mm": stage1_mm,
        "compound_rotation_rad": rotation_rad,
        "compound_rotation_rev": rotation_rad / (2.0 * math.pi),
        "stage2_absolute_translation_mm": stage2_absolute,
        "stage2_relative_translation_mm": stage2_absolute - stage1_mm,
        "tip_translation_mm": stage2_absolute,
    }


def build_report() -> tuple[dict[str, Any], list[dict[str, float | int | str]]]:
    small = gear_geometry(CASCADE_MODULE_MM, CASCADE_SMALL_TEETH)
    large = gear_geometry(CASCADE_MODULE_MM, CASCADE_LARGE_TEETH)
    input_pinion = gear_geometry(INPUT_RACK_MODULE_MM, INPUT_PINION_TEETH)
    ratio = float(large["pitch_radius_mm"]) / float(small["pitch_radius_mm"])
    rack_center_spacing = (
        float(small["pitch_radius_mm"]) + float(large["pitch_radius_mm"])
    )
    compound_face_stack = 2.0 * GEAR_FACE_WIDTH_MM + GEAR_PLANE_GAP_MM
    input_travel_per_rev = math.pi * float(input_pinion["pitch_diameter_mm"])
    input_pinion_revs = STAGE1_STROKE_MM / input_travel_per_rev

    # The nested members leave only 1.0 mm total width and height clearance.
    internal_width_gap = STAGE1_INTERNAL_CHANNEL_MM[0] - STAGE2_OUTER_MM[0]
    internal_height_gap = STAGE1_INTERNAL_CHANNEL_MM[1] - STAGE2_OUTER_MM[1]
    max_centered_shaft_diameter_from_height = STAGE1_INTERNAL_CHANNEL_MM[1]
    shaft_screen = []
    for diameter in SCREW_SHAFT_SCREEN_DIAMETERS_MM:
        shaft_screen.append({
            "shaft_diameter_mm": diameter,
            "fits_channel_height_without_clearance": diameter <= max_centered_shaft_diameter_from_height,
            "fits_without_intersecting_stage2_envelope": False,
            "reason": (
                "Stage 2 occupies 26 x 4.5 mm inside a 28 x 5.5 mm channel; "
                "a longitudinal shaft has no dedicated side pocket or independent bearing/nut envelope."
            ),
        })

    fixed_rack_length = (
        STAGE1_STROKE_MM
        + float(large["outside_diameter_mm"])
        + 2.0 * RACK_END_MARGIN_MM
    )
    stage2_rack_length = (
        STAGE2_RELATIVE_STROKE_MM
        + float(large["outside_diameter_mm"])
        + 2.0 * RACK_END_MARGIN_MM
    )
    stage1_drive_rack_length = (
        STAGE1_STROKE_MM
        + float(input_pinion["outside_diameter_mm"])
        + 2.0 * RACK_END_MARGIN_MM
    )
    rack_specs = [
        {
            "rack": "stage1_drive_rack",
            "module_mm": INPUT_RACK_MODULE_MM,
            "minimum_length_mm": stage1_drive_rack_length,
            "available_member_length_mm": STAGE1_MEMBER_LENGTH_MM,
            "length_margin_mm": STAGE1_MEMBER_LENGTH_MM - stage1_drive_rack_length,
        },
        {
            "rack": "fixed_root_reaction_rack",
            "module_mm": CASCADE_MODULE_MM,
            "minimum_length_mm": fixed_rack_length,
            "available_member_length_mm": STAGE1_MEMBER_LENGTH_MM,
            "length_margin_mm": STAGE1_MEMBER_LENGTH_MM - fixed_rack_length,
        },
        {
            "rack": "stage2_output_rack",
            "module_mm": CASCADE_MODULE_MM,
            "minimum_length_mm": stage2_rack_length,
            "available_member_length_mm": STAGE2_MEMBER_LENGTH_MM,
            "length_margin_mm": STAGE2_MEMBER_LENGTH_MM - stage2_rack_length,
        },
    ]

    # Key positions and a dense deterministic 1 mm sweep.
    poses = [cascade_pose(float(x)) for x in range(0, int(STAGE1_STROKE_MM) + 1)]
    overlap_rows = [common_root_stage1_stage2_overlap(float(x))
                    for x in range(0, int(STAGE1_STROKE_MM) + 1)]
    first_no_overlap = next((row for row in overlap_rows if row["common_overlap_mm"] <= 0.0), None)
    minimum_gear_window = float(large["outside_diameter_mm"]) + 2.0 * GEAR_ENGAGEMENT_MARGIN_MM
    last_gear_window = max(
        (row for row in overlap_rows if row["common_overlap_mm"] >= minimum_gear_window),
        key=lambda row: row["stage1_translation_mm"],
        default=None,
    )
    sweep_rows: list[dict[str, float | int | str]] = []
    for frame_index, pose in enumerate(poses):
        sweep_rows.append({
            "sample_index": frame_index,
            "stage1_translation_mm": pose["stage1_translation_mm"],
            "compound_rotation_rev": pose["compound_rotation_rev"],
            "stage2_absolute_translation_mm": pose["stage2_absolute_translation_mm"],
            "stage2_relative_translation_mm": pose["stage2_relative_translation_mm"],
            "tip_translation_mm": pose["tip_translation_mm"],
            "kinematic_error_vs_3x_mm": pose["tip_translation_mm"] - 3.0 * pose["stage1_translation_mm"],
        })

    report: dict[str, Any] = {
        "schema_version": "1.0",
        "study": "compact_v2_telescopic_drive_architecture_screen_v1",
        "status": "IDEAL_3_TO_1_KINEMATICS_PROVEN_BUT_REJECTED_BY_FULL_STROKE_ENGAGEMENT_SCREEN",
        "source_geometry": {
            "stage1_stroke_mm": STAGE1_STROKE_MM,
            "stage2_relative_stroke_mm": STAGE2_RELATIVE_STROKE_MM,
            "total_tip_stroke_mm": TOTAL_TIP_STROKE_MM,
            "root_channel_mm": list(ROOT_CHANNEL_MM),
            "stage1_outer_section_mm": list(STAGE1_OUTER_MM),
            "stage1_internal_channel_mm": list(STAGE1_INTERNAL_CHANNEL_MM),
            "stage2_outer_section_mm": list(STAGE2_OUTER_MM),
            "stage1_member_length_mm": STAGE1_MEMBER_LENGTH_MM,
            "stage2_member_length_mm": STAGE2_MEMBER_LENGTH_MM,
            "minimum_stage2_overlap_mm": MIN_STAGE2_OVERLAP_MM,
            "root_fixed_beam_length_mm": ROOT_FIXED_BEAM_LENGTH_MM,
            "nominal_side_bay_per_side_mm": CASCADE_SIDE_BAY_MM,
        },
        "nested_screw_screen": {
            "status": "NOT_FEASIBLE_INSIDE_CURRENT_NESTED_CHANNEL_ENVELOPE",
            "internal_channel_width_gap_mm": internal_width_gap,
            "internal_channel_height_gap_mm": internal_height_gap,
            "shaft_diameter_screen": shaft_screen,
            "conclusion": (
                "The inner member nearly fills the outer-stage channel. Even a shaft that passes "
                "the channel-height arithmetic has no dedicated pocket clear of the stage-2 member; "
                "a nut, bearing supports and sliding torque spline cannot be packaged in this channel."
            ),
        },
        "screened_compound_rack_candidate": {
            "architecture": (
                "One root-mounted motor and input pinion drive a rack fixed to stage 1. "
                "A compound 1:2 pinion carried by stage 1 was screened to roll on a fixed root rack "
                "and drive a rack attached to stage 2 in the opposite direction."
            ),
            "stage1_input_pinion": input_pinion,
            "stage1_translation_per_input_pinion_revolution_mm": input_travel_per_rev,
            "input_pinion_revolutions_for_96mm": input_pinion_revs,
            "compound_small_gear": small,
            "compound_large_gear": large,
            "large_to_small_pitch_radius_ratio": ratio,
            "opposed_rack_pitch_line_spacing_mm": rack_center_spacing,
            "gear_face_width_each_mm": GEAR_FACE_WIDTH_MM,
            "axial_gear_face_stack_mm_before_bearings_and_end_retention": compound_face_stack,
            "nominal_side_bay_per_side_mm": CASCADE_SIDE_BAY_MM,
            "side_bay_margin_before_bearings_mm": CASCADE_SIDE_BAY_MM - compound_face_stack,
            "fixed_root_rack_engagement_length_mm": fixed_rack_length,
            "stage2_rack_length_mm": stage2_rack_length,
            "stage1_drive_rack_length_mm": stage1_drive_rack_length,
            "rack_length_checks": rack_specs,
            "physical_overlap_screen": {
                "root_interval_at_stroke_start_mm": [0.0, ROOT_FIXED_BEAM_LENGTH_MM],
                "root_interval_at_full_extension_mm": [0.0, ROOT_FIXED_BEAM_LENGTH_MM],
                "stage1_interval_at_full_extension_mm": [STAGE1_STROKE_MM, STAGE1_STROKE_MM + STAGE1_MEMBER_LENGTH_MM],
                "stage2_interval_at_full_extension_mm": [TOTAL_TIP_STROKE_MM, TOTAL_TIP_STROKE_MM + STAGE2_MEMBER_LENGTH_MM],
                "minimum_axial_window_for_gear_and_engagement_margins_mm": minimum_gear_window,
                "maximum_stage1_position_with_required_window_mm": (
                    last_gear_window["stage1_translation_mm"] if last_gear_window else None
                ),
                "first_integer_stage1_position_with_no_common_overlap_mm": (
                    first_no_overlap["stage1_translation_mm"] if first_no_overlap else None
                ),
                "common_overlap_at_full_extension_mm": overlap_rows[-1]["common_overlap_mm"],
                "full_stroke_common_engagement_window_present": overlap_rows[-1]["common_overlap_mm"] >= minimum_gear_window,
                "reason_rejected": (
                    "The carrier-mounted compound gear would need to engage both a root-fixed rack "
                    "and a stage-2 rack at the same axial location. At full extension the root/stage-1 "
                    "overlap is near the proximal end while the stage-1/stage-2 overlap is near the distal "
                    "end; their three-member common overlap is zero."
                ),
            },
            "kinematic_relationship": {
                "small_compound_gear_rolling_on_fixed_rack": "omega = v1 / r_small",
                "stage2_absolute_velocity": "v2 = v1 + (r_large / r_small) * v1",
                "stage2_relative_velocity": "v2_relative = v2 - v1",
                "expected_stage2_absolute_ratio": 3.0,
                "expected_stage2_relative_ratio": 2.0,
                "stage1_stroke_mm": STAGE1_STROKE_MM,
                "stage2_absolute_stroke_mm": TOTAL_TIP_STROKE_MM,
                "stage2_relative_stroke_mm": STAGE2_RELATIVE_STROKE_MM,
            },
            "ratio_sensitivity": [
                {
                    "large_to_small_pitch_radius_ratio": candidate_ratio,
                    "stage2_absolute_stroke_mm": (1.0 + candidate_ratio) * STAGE1_STROKE_MM,
                    "stage2_relative_stroke_mm": candidate_ratio * STAGE1_STROKE_MM,
                    "matches_required_288mm_total_tip_stroke": abs(
                        (1.0 + candidate_ratio) * STAGE1_STROKE_MM - TOTAL_TIP_STROKE_MM
                    ) < 1e-9,
                }
                for candidate_ratio in (1.0, 1.5, 2.0, 2.5)
            ],
        },
        "candidate_status": {
            "kinematic_ratio_proven_analytically": True,
            "full_stroke_common_engagement_window_present": overlap_rows[-1]["common_overlap_mm"] >= minimum_gear_window,
            "compound_rack_candidate_passes_full_stroke_physical_engagement": False,
            "input_rack_length_fits_member_length": stage1_drive_rack_length <= STAGE1_MEMBER_LENGTH_MM,
            "fixed_root_rack_length_fits_member_length": fixed_rack_length <= STAGE1_MEMBER_LENGTH_MM,
            "stage2_rack_length_fits_member_length": stage2_rack_length <= STAGE2_MEMBER_LENGTH_MM,
            "compound_gear_stack_fits_nominal_side_bay_before_supports": compound_face_stack <= CASCADE_SIDE_BAY_MM,
            "bearings_and_retention_packaged": False,
            "rack_root_attachment_designed": False,
            "rack_stage2_attachment_designed": False,
            "stage1_input_motor_and_reducer_selected": False,
            "drive_force_and_torque_sized": False,
            "eight_module_synchronization_solved": False,
            "collision_sweep_in_full_vehicle_scene_done": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "recommended_next_direction": (
            "Do not package the compound rack cascade as drawn: its gear carrier cannot remain in the "
            "root/stage-1 and stage-1/stage-2 engagement regions simultaneously. Next compare a "
            "stage-2 actuator carried by stage 1 (with a 96 mm flexible electrical service loop) against "
            "a cable/chain transmission explicitly routed from the root to the distal stage overlap."
        ),
        "required_next_checks": [
            "Develop a physically continuous root-to-distal drive path, or place the second actuator on stage 1; do not rely on a gear carrier with no common overlap.",
            "Check any external drive cassette against the underbody, suspension, yaw cartridge, rails and wheel envelopes through the full 288 mm tip travel.",
            "Size rack tooth root strength, gear bending/contact stress, shaft torsion, bearing reactions and bracket fasteners from measured deployment loads.",
            "Define how eight arm modules are synchronized and how skew, jam, sensor disagreement and power loss are handled.",
            "Select the input motor, reducer, brake and position sensing only after a deployment-force model is available.",
            "Keep positive mechanical stops and independent lock pins; do not use the rack teeth or motor as the vehicle-lift load path.",
        ],
        "limitations": [
            "Rack-and-pinion motion is ideal no-slip kinematics; backlash, tooth compliance, friction and manufacturing tolerances are not modelled.",
            "Module, tooth counts and face widths are illustrative geometric assumptions, not strength selections.",
            "The nominal 8 mm side bay is a simple envelope difference, not verified free space or a mounting datum.",
            "The compound gear face stack excludes bearings, end retainers, shaft shoulders, seals and a structural cassette.",
            "No forces, torques, motor power, thermal duty, impact, wear, fatigue, material or fastener ratings are qualified.",
            "The 3:1 compound rack cascade is kinematically exact but is rejected for the current member lengths because the gear carrier has no common root/stage-1/stage-2 engagement window at full extension.",
            "No full-scene Blender integration, collision sweep, FEA, loaded motion or vehicle lifting is authorized.",
        ],
        "outputs": {
            "report": str(REPORT_PATH.relative_to(ROOT)),
            "sweep": str(SWEEP_PATH.relative_to(ROOT)),
        },
    }
    return report, sweep_rows


def write_outputs(report: dict[str, Any], rows: list[dict[str, float | int | str]]) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with SWEEP_PATH.open("w", newline="", encoding="utf-8") as handle:
        fields = list(rows[0])
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    report, rows = build_report()
    write_outputs(report, rows)
    print("STATUS", report["status"])
    print("KINEMATICS", report["screened_compound_rack_candidate"]["kinematic_relationship"])
    print("PHYSICAL_OVERLAP", report["screened_compound_rack_candidate"]["physical_overlap_screen"])
    print("CANDIDATE_STATUS", report["candidate_status"])
    print("REPORT", REPORT_PATH)
    print("SWEEP", SWEEP_PATH)


if __name__ == "__main__":
    main()
