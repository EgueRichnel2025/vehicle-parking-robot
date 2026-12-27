#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Calculate outer fastener-head axial budget against the existing Mecanum package."""
from __future__ import annotations

import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_inboard_nut_envelope_candidate_v1.blend"
HEAD_SUPPORT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_annular_clamp_cap_screen_v1.json"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_outboard_fastener_head_axial_budget_v1.json"

CAP_PREFIX = "MECANUM_EXTERNAL_SPIDER_NINE_LOBE_CLAMP_CAP |"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
CAP_THICKNESS_MM = 1.25
PACKAGE_LIMIT_MM = 44.0
HEAD_DIAMETER_MM = 8.0
COUNTERBORE_DIAMETER_MM = 8.4
HEAD_THICKNESSES_MM = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0)
MINIMUM_FLOOR_SCENARIOS_MM = (0.5, 0.75, 1.0)


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    caps = [obj for obj in meshes if obj.name.startswith(CAP_PREFIX)]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    if (len(caps), len(monoblocks), len(plates)) != (16, 16, 16):
        raise RuntimeError(f"Expected16 caps/monoblocks/plates, got {len(caps)}/{len(monoblocks)}/{len(plates)}")
    maximum_absolute_y = max(
        abs(float(vertex.co.y)) * 1000.0
        for obj in caps + monoblocks + plates for vertex in obj.data.vertices
    )
    base_width = 2.0 * maximum_absolute_y
    base_margin = PACKAGE_LIMIT_MM - base_width
    maximum_protrusion_per_side = base_margin / 2.0

    head_report = json.loads(HEAD_SUPPORT_REPORT.read_text(encoding="utf-8"))
    nine_lobe = next(row for row in head_report["cap_style_aggregate"] if row["cap_style"] == "nine_lobe_cap_r5.0mm")
    head_8mm = next(row for row in nine_lobe["head_envelope_scenarios"] if row["illustrative_head_or_washer_envelope_diameter_mm"] == HEAD_DIAMETER_MM)
    cap_head_sites_supported = head_8mm["sites_with_head_envelope"]

    scenarios = []
    for minimum_floor in MINIMUM_FLOOR_SCENARIOS_MM:
        maximum_counterbore_depth = CAP_THICKNESS_MM - minimum_floor
        for head_thickness in HEAD_THICKNESSES_MM:
            counterbore_depth = maximum_counterbore_depth
            external_protrusion = max(0.0, head_thickness - counterbore_depth)
            total_width = base_width + 2.0 * external_protrusion
            scenarios.append({
                "illustrative_head_diameter_mm": HEAD_DIAMETER_MM,
                "illustrative_head_thickness_mm": head_thickness,
                "minimum_remaining_cap_floor_mm": minimum_floor,
                "maximum_counterbore_depth_mm": maximum_counterbore_depth,
                "external_head_protrusion_per_side_mm": external_protrusion,
                "resulting_axial_width_mm": total_width,
                "package_limit_mm": PACKAGE_LIMIT_MM,
                "remaining_axial_margin_mm": PACKAGE_LIMIT_MM - total_width,
                "axial_package_fits": total_width <= PACKAGE_LIMIT_MM + 1e-9,
            })

    selected_reference = next(
        row for row in scenarios
        if row["minimum_remaining_cap_floor_mm"] == 0.5
        and row["illustrative_head_thickness_mm"] == 1.0
    )
    maximum_head_at_half_mm_floor = maximum_protrusion_per_side + (CAP_THICKNESS_MM - 0.5)
    report = {
        "audit": "compact_v2_mecanum_outboard_fastener_head_axial_budget_v1",
        "status": "OUTBOARD_HEAD_AXIAL_BUDGET_SCREEN_COMPLETED_NO_HARDWARE_SELECTED",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "head_support_source_report": str(HEAD_SUPPORT_REPORT.relative_to(ROOT)),
        "base_package": {
            "measured_existing_axial_width_mm": base_width,
            "package_limit_mm": PACKAGE_LIMIT_MM,
            "remaining_axial_margin_without_heads_mm": base_margin,
            "maximum_external_head_protrusion_per_side_without_recess_mm": maximum_protrusion_per_side,
        },
        "head_seat_geometry": {
            "illustrative_head_diameter_mm": HEAD_DIAMETER_MM,
            "illustrative_counterbore_diameter_mm": COUNTERBORE_DIAMETER_MM,
            "radial_head_to_counterbore_clearance_mm": (COUNTERBORE_DIAMETER_MM - HEAD_DIAMETER_MM) / 2.0,
            "cap_lobe_radius_mm": 5.0,
            "counterbore_to_lobe_radial_margin_mm": 5.0 - COUNTERBORE_DIAMETER_MM / 2.0,
            "cap_thickness_mm": CAP_THICKNESS_MM,
            "eight_mm_head_envelope_sites_supported": cap_head_sites_supported,
            "total_reference_sites": 144,
        },
        "maximum_head_thickness_at_floor_0_5mm_mm": maximum_head_at_half_mm_floor,
        "reference_head_scenario": selected_reference,
        "scenarios": scenarios,
        "interpretation": [
            "The current cap/monoblock/sideplate envelope is measured from the saved candidate scene; the inboard nut envelopes do not increase the outer width.",
            "A head sitting proud of the cap consumes axial package on both sides. With no recess, the available projection is only half the remaining package margin per face.",
            "For an illustrative 1.0 mm thick, 8.0 mm diameter head and a 0.75 mm counterbore, the cap floor remaining is0.5 mm and head projection is0.25 mm per face.",
            "That geometry leaves0.258 mm nominal axial margin to the44 mm package. It is a narrow envelope screen, not a strength recommendation.",
            "The0.5 mm residual cap floor is only a scenario input. No material or minimum structural wall has been justified.",
            "The cap lobe supports the tested8.0 mm head envelope at all144 sites, and the8.4 mm counterbore leaves0.8 mm nominal radial margin to the5.0 mm lobe radius.",
            "No screw, head standard, counterbore, preload, material, joint capacity or structural release is selected.",
        ],
        "authorizations": {
            "head_geometry_selected": False,
            "counterbore_geometry_released": False,
            "minimum_cap_floor_structurally_justified": False,
            "fastener_standard_selected": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "base_package": report["base_package"],
        "head_seat_geometry": report["head_seat_geometry"],
        "maximum_head_thickness_at_floor_0_5mm_mm": maximum_head_at_half_mm_floor,
        "reference_head_scenario": selected_reference,
        "scenarios": scenarios,
    }, indent=2))


if __name__ == "__main__":
    main()
