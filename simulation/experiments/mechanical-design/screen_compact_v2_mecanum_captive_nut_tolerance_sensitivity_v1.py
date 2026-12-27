#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen captive-nut AF backlash and axial-seat tolerance sensitivity."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1_validation.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_tolerance_sensitivity_v1.json"
TOLERANCE_AXES_MM = (0.02, 0.05, 0.10, 0.20)


def one_sided_rotation_limit_deg(pocket_af_mm: float, nut_af_mm: float) -> float | None:
    """Return free rotation to first hex-wall contact; None means AF interference."""
    if pocket_af_mm < nut_af_mm:
        return None
    if math.isclose(pocket_af_mm, nut_af_mm, abs_tol=1e-12):
        return 0.0
    ratio = math.sqrt(3.0) * pocket_af_mm / (2.0 * nut_af_mm)
    if ratio >= 1.0:
        return 30.0
    return 30.0 - math.degrees(math.acos(ratio))


def screen() -> dict:
    source = json.loads(SOURCE_REPORT.read_text(encoding="utf-8"))
    if source.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_OUTBOARD_DRIVE_AND_CAPTIVE_NUT_GEOMETRY_ONLY":
        raise RuntimeError("Source candidate validation is absent or not passing")

    d = source["dimensions"]
    pocket_af = float(d["monoblock_hex_pocket_across_flats_mm"])
    nut_af = float(d["captive_nut_across_flats_mm"])
    mono_depth = float(d["monoblock_hex_pocket_depth_mm"])
    cap_depth = float(d["cap_hex_seat_depth_mm"])
    nut_thickness = float(d["captive_nut_thickness_mm"])
    nominal_pocket_depth = mono_depth + cap_depth
    nominal_af_clearance = pocket_af - nut_af
    nominal_rotation = one_sided_rotation_limit_deg(pocket_af, nut_af)

    cases = []
    for tol in TOLERANCE_AXES_MM:
        pocket_min, pocket_max = pocket_af - tol, pocket_af + tol
        nut_min, nut_max = nut_af - tol, nut_af + tol
        clearance_min = pocket_min - nut_max
        clearance_max = pocket_max - nut_min
        rotation_min = one_sided_rotation_limit_deg(pocket_min, nut_max)
        rotation_max = one_sided_rotation_limit_deg(pocket_max, nut_min)

        # The stack has three independently toleranced dimensions:
        # monoblock pocket depth + cap seat depth - nut thickness.
        axial_stack_half_range = 3.0 * tol
        cases.append({
            "independent_dimension_tolerance_plus_minus_mm": tol,
            "pocket_af_range_mm": [round(pocket_min, 6), round(pocket_max, 6)],
            "nut_af_range_mm": [round(nut_min, 6), round(nut_max, 6)],
            "minimum_af_clearance_mm": round(clearance_min, 6),
            "maximum_af_clearance_mm": round(clearance_max, 6),
            "guaranteed_nonnegative_af_clearance": clearance_min >= -1e-12,
            "one_sided_free_rotation_range_deg": (
                [round(rotation_min, 6), round(rotation_max, 6)]
                if rotation_min is not None and rotation_max is not None
                else None
            ),
            "maximum_bidirectional_backlash_among_noninterfering_combinations_deg": (
                round(2.0 * rotation_max, 6) if rotation_max is not None else None
            ),
            "axial_pocket_minus_nut_stack_range_mm": [
                round(-axial_stack_half_range, 6),
                round(axial_stack_half_range, 6),
            ],
            "interpretation": (
                "AF fit is not guaranteed across the full tolerance box."
                if clearance_min < 0
                else "AF fit remains non-interfering in this idealized tolerance box."
            ),
        })

    return {
        "audit": "compact_v2_mecanum_captive_nut_tolerance_sensitivity_v1",
        "status": "CAPTIVE_NUT_FIT_TOLERANCE_SENSITIVITY_SCREEN_GEOMETRY_ONLY",
        "source_validation_report": str(SOURCE_REPORT.relative_to(ROOT)),
        "site_count": int(source["counts"]["captive_nut_envelopes"]),
        "nominal_geometry": {
            "pocket_across_flats_mm": pocket_af,
            "nut_across_flats_mm": nut_af,
            "across_flats_clearance_mm": round(nominal_af_clearance, 6),
            "clearance_per_flat_mm": round(nominal_af_clearance / 2.0, 6),
            "pocket_depth_mm": nominal_pocket_depth,
            "nut_thickness_mm": nut_thickness,
            "axial_stack_difference_mm": round(nominal_pocket_depth - nut_thickness, 6),
            "one_sided_free_rotation_to_first_wall_contact_deg": round(nominal_rotation, 6),
            "total_bidirectional_backlash_deg": round(2.0 * nominal_rotation, 6),
            "monoblock_wall_engagement_depth_mm": mono_depth,
            "cap_wall_engagement_depth_mm": cap_depth,
            "total_nominal_hex_wall_engagement_depth_mm": mono_depth + cap_depth,
        },
        "method": {
            "hex_rotation_model": (
                "For aligned regular hexagons, the nut circumradius is AF_nut/sqrt(3). "
                "First wall contact occurs when (AF_pocket/2) equals "
                "R*cos(30 deg - theta). The reported backlash is symmetric "
                "and assumes rigid, sharp, perfectly aligned regular hexagons."
            ),
            "af_tolerance_model": (
                "Pocket AF and nut AF are independently varied by the listed "
                "plus/minus amount. Guaranteed fit uses pocket_min minus nut_max."
            ),
            "axial_stack_model": (
                "Pocket depth is the sum of monoblock depth and cap seat depth. "
                "Each of those two depths and the nut thickness independently "
                "receive the same plus/minus tolerance; stack range is therefore "
                "plus/minus three times that axis."
            ),
            "tolerance_axes_are_sensitivity_values_not_selected_process_tolerances": True,
        },
        "sensitivity_cases": cases,
        "limitations": [
            "No manufacturing process, tolerance class, surface finish, edge break or inspection method is selected.",
            "The rigid regular-hex model excludes corner radii, chamfers, burrs, coatings, elastic deformation and local plasticity.",
            "Free rotation is a kinematic clearance result, not anti-rotation torque capacity.",
            "The axial stack range is not an approved fit class; cap/monoblock face closure, clamping, local deformation and assembly sequence are not simulated.",
            "No material, thread, fastener grade, preload, tightening torque, fatigue life or joint capacity is selected.",
            "The 144 nominal sites are inherited from the geometry validation; this screen does not re-measure each site's local CAD tolerances.",
        ],
        "authorizations": {
            "tolerance_class_selected": False,
            "manufacturing_fit_approved": False,
            "anti_rotation_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
        },
    }


def main() -> None:
    report = screen()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("STATUS", report["status"])
    print("NOMINAL_AF_CLEARANCE_MM", report["nominal_geometry"]["across_flats_clearance_mm"])
    print("NOMINAL_ONE_SIDED_BACKLASH_DEG", report["nominal_geometry"]["one_sided_free_rotation_to_first_wall_contact_deg"])
    print("TOLERANCE_CASES", len(report["sensitivity_cases"]))
    print("REPORT", OUTPUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
