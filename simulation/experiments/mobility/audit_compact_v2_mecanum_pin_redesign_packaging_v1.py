#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen packaging consequences of enlarging the Mecanum roller axle pins."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PIN_AUDIT = ROOT / "simulation/results/compact_v2_mecanum_roller_pin_bending_v1.json"
CAD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1.json"
VALIDATION_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1_validation.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_pin_redesign_packaging_v1.json"


def run_audit() -> dict[str, object]:
    pin_report = json.loads(PIN_AUDIT.read_text(encoding="utf-8"))
    cad = json.loads(CAD_REPORT.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION_REPORT.read_text(encoding="utf-8"))
    geom = cad["candidate_geometry"]
    wheel_geom = cad["corners"][0]["geometry_mm"]
    measured = validation["corners"][0]
    radial_clearance = float(geom["radial_tread_clearance_mm"])
    flange_radius = float(geom["side_plate_outer_radius_mm"])
    tread_radius = float(geom["nominal_tread_envelope_radius_mm"])
    centreline_radius = float(geom["nominal_roller_centreline_radius_mm"])
    roller_mid_radius = float(geom["nominal_roller_midspan_radius_mm"])
    roller_end_radius = float(wheel_geom["roller_end_radius_mm"])
    hub_radius = float(wheel_geom["hub_sleeve_outer_diameter_mm"]) / 2.0
    bore_diameter = float(wheel_geom["roller_bore_diameter_mm"])
    pin_diameter = float(wheel_geom["roller_axle_pin_diameter_mm"])
    plate_centre_y = float(geom["side_plate_centre_y_mm"])
    gamma = math.radians(45.0)
    axial_projection = plate_centre_y / math.tan(gamma)
    current_hole_centre_radius = flange_radius - float(measured["minimum_side_plate_hole_edge_ligament_mm"]) - bore_diameter / 2.0
    required_ligament = 3.0
    diametral_clearance_scenario = 0.2
    circle_pitch_factor = 2.0 * math.sin(math.pi / 9.0)

    diameter_rows = []
    required_sets = []
    for row in pin_report["required_diameter_screen_sensitivity"]:
        source_allowable = float(row["screening_allowable_bending_stress_mpa"])
        for demand_model in ("uniform_load", "point_load_bound"):
            d_pin = float(row[f"required_pin_diameter_mm_{demand_model}"])
            d_bore = d_pin + diametral_clearance_scenario
            bore_radius = d_bore / 2.0
            current_ligament = flange_radius - current_hole_centre_radius - bore_radius
            target_hole_radius = flange_radius - bore_radius - required_ligament
            feasible_triangle = target_hole_radius > axial_projection
            new_centreline = (
                math.sqrt(target_hole_radius ** 2 - axial_projection ** 2)
                if feasible_triangle else None
            )
            new_mid_radius = tread_radius - new_centreline if new_centreline is not None else None
            new_end_radius = (
                math.sqrt(tread_radius ** 2 - (geom["roller_y_half_span_mm"] ** 2)) - new_centreline
                if new_centreline is not None else None
            )
            inner_radial_envelope = (
                new_centreline - new_mid_radius if new_centreline is not None else None
            )
            adjacent_pitch = circle_pitch_factor * new_centreline if new_centreline is not None else None
            adjacent_midspan_overlap = (
                max(0.0, 2.0 * new_mid_radius - adjacent_pitch)
                if new_mid_radius is not None and adjacent_pitch is not None else None
            )
            current_bore_end_wall = roller_end_radius - bore_radius
            current_bore_mid_wall = roller_mid_radius - bore_radius
            relocated_bore_end_wall = (
                new_end_radius - bore_radius if new_end_radius is not None else None
            )
            relocated_bore_mid_wall = (
                new_mid_radius - bore_radius if new_mid_radius is not None else None
            )
            required_inward_axis_shift = (
                current_hole_centre_radius - new_centreline
                if new_centreline is not None else None
            )
            record = {
                "screening_allowable_bending_stress_mpa": source_allowable,
                "pin_demand_model": demand_model,
                "required_pin_diameter_mm": d_pin,
                "assumed_diametral_running_clearance_mm": diametral_clearance_scenario,
                "required_roller_bore_and_sideplate_hole_diameter_mm": d_bore,
                "current_hole_edge_ligament_if_bore_enlarged_in_place_mm": current_ligament,
                "inward_hole_centre_relocation_required_for_3mm_ligament_mm": (
                    max(0.0, required_ligament - current_ligament)
                ),
                "target_hole_centre_radius_to_retain_3mm_ligament_mm": target_hole_radius,
                "centreline_radius_required_if_axial_plate_position_is_unchanged_mm": new_centreline,
                "roller_midspan_radius_required_to_keep_44p2mm_tread_envelope_mm": new_mid_radius,
                "roller_end_radius_after_same_profile_recentring_mm": new_end_radius,
                "current_centreline_to_hub_radial_clearance_mm": centreline_radius - roller_mid_radius - hub_radius,
                "hub_radial_clearance_after_same_profile_recentring_mm": (
                    inner_radial_envelope - hub_radius if inner_radial_envelope is not None else None
                ),
                "current_midspan_circumscribed_adjacent_roller_gap_mm": (
                    circle_pitch_factor * centreline_radius - 2.0 * roller_mid_radius
                ),
                "adjacent_midspan_circumscribed_overlap_after_recentering_mm": adjacent_midspan_overlap,
                "current_barrel_wall_at_midspan_after_bore_enlargement_mm": current_bore_mid_wall,
                "current_barrel_wall_at_end_after_bore_enlargement_mm": current_bore_end_wall,
                "recentered_barrel_wall_at_midspan_mm": relocated_bore_mid_wall,
                "recentered_barrel_wall_at_end_mm": relocated_bore_end_wall,
                "simple_circle_geometry_indicates_hub_interference": (
                    inner_radial_envelope <= hub_radius if inner_radial_envelope is not None else None
                ),
                "simple_circle_geometry_indicates_adjacent_roller_overlap": (
                    adjacent_midspan_overlap > 0.0 if adjacent_midspan_overlap is not None else None
                ),
                "exact_cad_interference_test_performed_for_this_redesign": False,
            }
            diameter_rows.append(record)
            required_sets.append(record)

    preferred = next(
        row for row in diameter_rows
        if row["screening_allowable_bending_stress_mpa"] == 150.0
        and row["pin_demand_model"] == "uniform_load"
    )
    return {
        "audit": "compact_v2_mecanum_pin_redesign_packaging_v1",
        "status": "PIN_DIAMETER_REDIMENSIONING_CONFLICTS_WITH_CURRENT_ROLLER_AND_HUB_PACKAGING",
        "sources": {
            "pin_bending_screen": str(PIN_AUDIT.relative_to(ROOT)),
            "axial_width_candidate": str(CAD_REPORT.relative_to(ROOT)),
            "independent_cad_geometry_validation": str(VALIDATION_REPORT.relative_to(ROOT)),
        },
        "current_geometry": {
            "pin_diameter_mm": pin_diameter,
            "roller_bore_diameter_mm": bore_diameter,
            "roller_midspan_outer_radius_mm": roller_mid_radius,
            "roller_end_outer_radius_mm": roller_end_radius,
            "roller_centreline_radius_mm": centreline_radius,
            "side_plate_outer_radius_mm": flange_radius,
            "current_maximum_hole_centre_radius_mm": current_hole_centre_radius,
            "side_plate_centre_y_mm": plate_centre_y,
            "hub_outer_radius_mm": hub_radius,
            "current_minimum_hole_edge_ligament_mm": measured["minimum_side_plate_hole_edge_ligament_mm"],
        },
        "screening_assumptions": {
            "running_clearance_diametral_mm": diametral_clearance_scenario,
            "required_hole_edge_ligament_mm": required_ligament,
            "axial_flange_position_held_fixed_for_recentering_scenario": True,
            "tread_envelope_held_fixed_mm": tread_radius,
            "roller_profile_shape_held_fixed_when_recentred": True,
            "adjacent_roller_overlap_metric": "circumscribed_midspan_circle_screen_not_exact_skewed_barrel_intersection",
        },
        "diameter_compatibility_sensitivity": diameter_rows,
        "preferred_150mpa_uniform_load_scenario": preferred,
        "interpretation": (
            "The stress-based pin diameters cannot be inserted into the existing 3.2 mm roller bore. "
            "Enlarging the bore and side-plate holes in place removes the current outer ligament. "
            "Recovering the ligament by moving the roller axes inward while preserving the tread "
            "radius makes the barrels larger and moves their inner radial envelope toward the hub; "
            "the simple midspan circle check also flags adjacent-roller overlap for the illustrated "
            "larger-shaft cases. This is a compatibility warning, not an exact CAD collision result. "
            "The pin, roller barrel, hub and side plates require a joint architecture redesign."
        ),
        "not_validated": [
            "No exact 3D CAD rebuild/intersection test was run for the enlarged-pin variants.",
            "The assumed 0.2 mm diametral clearance is a scenario, not a selected fit or bearing clearance.",
            "No roller bearing/bushing, lubrication, retention, contact pressure, materials or fatigue design.",
            "No structural FEA, nonlinear contact, prototype measurement or physical load test.",
        ],
        "authorizations": {
            "larger_pin_selected": False,
            "roller_bore_selected": False,
            "hub_geometry_approved": False,
            "mecanum_roller_architecture_selected": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }


def main() -> None:
    report = run_audit()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    preferred = report["preferred_150mpa_uniform_load_scenario"]
    print(json.dumps({
        "status": report["status"],
        "preferred_150mpa_uniform_load_scenario": preferred,
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
