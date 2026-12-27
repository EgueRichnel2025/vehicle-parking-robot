#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a separate Blender scene for the narrowed Compact V2 Mecanum wheel candidate.

The candidate uses the best geometric case from the 0.5 mm radial / 0.5 mm
axial-clearance sweep. It preserves the nominal 44.2 mm roller tread envelope
and 35.2 mm roller centreline radius while reducing the roller axial half-span.
This is a packaging study only; roller load capacity is not validated.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.mobility.compact_v2_mecanum_geometry import _roller_core_half_extent_y_mm

BUILDER_PATH = ROOT / "simulation/experiments/mechanical-design/build_compact_v2_mecanum_drive_packaging_study_v1.py"
OUTPUT_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_axial_width_variant_v1.blend"
OUTPUT_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1.json"
OUTPUT_RENDER = ROOT / "assets/renders/compact_v2_mecanum_axial_width_variant_v1/front_left_mecanum_wheel.png"
ROLLER_Y_HALF_SPAN_MM = 9.19
RADIAL_TREAD_CLEARANCE_MM = 0.5
AXIAL_PLATE_TO_CORE_CLEARANCE_MM = 0.5
SIDE_PLATE_OUTER_RADIUS_MM = 43.7


def load_builder():
    spec = importlib.util.spec_from_file_location("compact_v2_mecanum_base_builder", BUILDER_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load base Mecanum builder: {BUILDER_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main() -> None:
    builder = load_builder()
    core_half_extent = _roller_core_half_extent_y_mm(ROLLER_Y_HALF_SPAN_MM)
    roller_length = 2.0 * ROLLER_Y_HALF_SPAN_MM / builder.math.sin(builder.GAMMA)
    plate_centre_y = (
        core_half_extent
        + builder.SIDE_PLATE_THICKNESS_MM / 2.0
        + AXIAL_PLATE_TO_CORE_CLEARANCE_MM
    )

    # Override only the wheel-geometry scenario and output paths. The original
    # packaging builder and its baseline scene/report remain untouched.
    builder.ROLLER_Y_HALF_SPAN_MM = ROLLER_Y_HALF_SPAN_MM
    builder.ROLLER_LENGTH_MM = roller_length
    builder.ROLLER_CORE_HALF_EXTENT_MM = core_half_extent
    builder.SIDE_PLATE_CENTRE_Y_MM = plate_centre_y
    builder.SIDE_PLATE_OUTER_RADIUS_MM = SIDE_PLATE_OUTER_RADIUS_MM
    builder.HUB_SLEEVE_LENGTH_MM = 2.0 * core_half_extent
    builder.OUTPUT_SCENE = OUTPUT_SCENE
    builder.OUTPUT_REPORT = OUTPUT_REPORT
    builder.OUTPUT_RENDER = OUTPUT_RENDER
    builder.main()

    report = json.loads(OUTPUT_REPORT.read_text(encoding="utf-8"))
    report["case"] = "compact_v2_mecanum_axial_width_variant_v1"
    report["status"] = "AXIAL_WIDTH_VARIANT_BUILT_PENDING_INDEPENDENT_REOPEN_VALIDATION"
    report["candidate_geometry"] = {
        "source_sweep": "compact_v2_mecanum_axial_width_sweep_v1",
        "radial_tread_clearance_mm": RADIAL_TREAD_CLEARANCE_MM,
        "axial_plate_to_roller_core_clearance_mm": AXIAL_PLATE_TO_CORE_CLEARANCE_MM,
        "roller_y_half_span_mm": ROLLER_Y_HALF_SPAN_MM,
        "roller_axis_length_mm": roller_length,
        "roller_core_half_extent_y_mm": core_half_extent,
        "side_plate_centre_y_mm": plate_centre_y,
        "side_plate_outer_radius_mm": SIDE_PLATE_OUTER_RADIUS_MM,
        "side_plate_outer_diameter_mm": 2.0 * SIDE_PLATE_OUTER_RADIUS_MM,
        "hub_sleeve_length_mm": 2.0 * core_half_extent,
        "nominal_tread_envelope_radius_mm": builder.ROLLER_WHEEL_ENVELOPE_RADIUS_MM,
        "nominal_roller_centreline_radius_mm": builder.ROLLER_CENTRELINE_RADIUS_MM,
        "nominal_roller_midspan_radius_mm": builder.ROLLER_RADIUS_CENTRE_MM,
    }
    report["packaging_summary"]["packaging_status"] = (
        "WITHIN_44MM_AXIAL_AND_90MM_DIAMETER_REFERENCE_ENVELOPES"
        if report["packaging_summary"]["complete_wheel_axial_width_mm"] <= 44.0
        and report["packaging_summary"]["nominal_outer_diameter_mm"] <= 90.0
        else "EXCEEDS_ONE_OR_MORE_REFERENCE_ENVELOPES"
    )
    report["limitations"] = [
        "Separate packaging candidate only; the baseline wheel packaging study remains unchanged.",
        "The 44.2 mm value is the nominal ideal roller-tread envelope parameter, not a physically confirmed effective rolling radius.",
        "The shortened rollers retain the nominal radial envelope but have much less axial length; contact area, contact pressure, roller deflection, pin bending, bearing load and traction capacity are not validated.",
        "Side plates, pins and hub sleeves remain geometric proxies. Material, fasteners, bearings/bushings, lubrication, thrust retention, tolerance stack and fatigue are not selected.",
        "The 3 mm hole-edge ligament is only a geometric screening threshold, not a strength or stiffness acceptance criterion.",
        "No physical contact, traction, loaded motion, lifting, structural, fatigue, thermal or manufacturing validation is claimed.",
    ]
    report["authorizations"]["mecanum_wheel_geometry_released"] = False
    report["authorizations"]["loaded_motion_authorized"] = False
    report["authorizations"]["manufacturing_release_authorized"] = False
    OUTPUT_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    # Tag the saved Blender scene explicitly as a distinct axial-width variant.
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(OUTPUT_SCENE))
    scene = bpy.context.scene
    scene["study"] = "compact_v2_mecanum_axial_width_variant_v1"
    scene["variant_status"] = "PACKAGING_CANDIDATE_NOT_RELEASED"
    scene["radial_tread_clearance_mm"] = RADIAL_TREAD_CLEARANCE_MM
    scene["axial_plate_to_roller_core_clearance_mm"] = AXIAL_PLATE_TO_CORE_CLEARANCE_MM
    scene["roller_y_half_span_mm"] = ROLLER_Y_HALF_SPAN_MM
    scene["roller_axis_length_mm"] = roller_length
    scene["side_plate_outer_diameter_mm"] = 2.0 * SIDE_PLATE_OUTER_RADIUS_MM
    scene["effective_rolling_radius_confirmed"] = False
    scene["roller_contact_capacity_validated"] = False
    scene["manufacturing_release_authorized"] = False
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_SCENE))
    print(json.dumps({
        "output_scene": str(OUTPUT_SCENE.relative_to(ROOT)),
        "output_report": str(OUTPUT_REPORT.relative_to(ROOT)),
        "output_render": str(OUTPUT_RENDER.relative_to(ROOT)),
        "candidate_geometry": report["candidate_geometry"],
        "packaging_summary": report["packaging_summary"],
    }, indent=2))


if __name__ == "__main__":
    main()
