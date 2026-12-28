#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare tighter captive-nut pockets across all 16 Mecanum interfaces."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "simulation/experiments/mechanical-design"))
import build_compact_v2_mecanum_outboard_drive_captive_nut_candidate_v1 as builder

POCKET_SIZES_MM = (5.55, 5.60, 5.65, 5.70, 5.75, 5.80)
REPORT = ROOT / "simulation/results/compact_v2_mecanum_iso4032_m3_pocket_size_screen_v1.json"
EXPECTED_INTERFACES = 16
STANDARD_NUT_AF_MIN_MM = 5.32
STANDARD_NUT_AF_MAX_MM = 5.50
STANDARD_NUT_HEIGHT_MIN_MM = 2.15
STANDARD_NUT_HEIGHT_MAX_MM = 2.40


def topology_metrics(obj) -> dict:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    boundary = sum(1 for edge in bm.edges if edge.is_boundary)
    nonmanifold = sum(1 for edge in bm.edges if len(edge.link_faces) > 2 or edge.is_wire)
    unseen = set(bm.verts)
    components = 0
    while unseen:
        components += 1
        stack = [unseen.pop()]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    stack.append(other)
    volume = float(bm.calc_volume(signed=True)) * 1e9
    result = {
        "connected_components": components,
        "boundary_edges": boundary,
        "nonmanifold_edges": nonmanifold,
        "signed_volume_mm3": volume,
        "watertight": boundary == 0 and nonmanifold == 0,
    }
    bm.free()
    return result


def one_sided_rotation_limit_deg(pocket_af_mm: float, nut_af_mm: float) -> float | None:
    if pocket_af_mm < nut_af_mm:
        return None
    if math.isclose(pocket_af_mm, nut_af_mm, abs_tol=1e-12):
        return 0.0
    ratio = math.sqrt(3.0) * pocket_af_mm / (2.0 * nut_af_mm)
    if ratio >= 1.0:
        return 30.0
    return 30.0 - math.degrees(math.acos(ratio))


def evaluate_size(pocket_af_mm: float, site_map: dict) -> dict:
    bpy.ops.wm.open_mainfile(filepath=str(builder.SOURCE))
    scene = bpy.context.scene
    monoblocks = [
        obj for obj in scene.objects
        if obj.type == "MESH" and obj.name.startswith(builder.MONOBLOCK_PREFIX)
    ]
    if len(monoblocks) != EXPECTED_INTERFACES:
        raise RuntimeError(f"Expected {EXPECTED_INTERFACES} monoblocks, found {len(monoblocks)}")

    interface_rows = []
    for mono in sorted(monoblocks, key=lambda obj: obj.name):
        key = builder.identity(mono)
        if key not in site_map:
            raise RuntimeError(f"No site map for monoblock identity {key}: {mono.name}")
        sites = site_map[key]
        if len(sites) != 9:
            raise RuntimeError(f"Expected nine sites for {key}, found {len(sites)}")
        y_min_mm, y_max_mm = builder.local_y_extents(mono)
        label = str(pocket_af_mm).replace(".", "P")
        cutter = builder.make_multi_hex_cutter(
            f"FULL_ASSEMBLY_POCKET_AF_{label}_{'_'.join(key)}",
            sites,
            pocket_af_mm,
            y_min_mm - 0.1,
            y_max_mm + 0.1,
            mono.parent,
        )
        builder.apply_boolean(
            mono,
            cutter,
            "DIFFERENCE",
            f"FULL_ASSEMBLY_NUT_POCKET_AF_{label}",
        )
        interface_rows.append({
            "robot_end": key[0],
            "wheel_position": key[1],
            "face_side": key[2],
            "sites": len(sites),
            **topology_metrics(mono),
        })

    nut_af = STANDARD_NUT_AF_MAX_MM
    minimum_clearance = pocket_af_mm - nut_af
    rotation = one_sided_rotation_limit_deg(pocket_af_mm, nut_af)
    worst_case_rotation = one_sided_rotation_limit_deg(pocket_af_mm, STANDARD_NUT_AF_MIN_MM)
    cavity_depth = builder.NUT_THICKNESS_MM
    all_valid = all(
        row["connected_components"] == 1
        and row["watertight"]
        and row["signed_volume_mm3"] > 0
        for row in interface_rows
    )
    return {
        "pocket_across_flats_mm": pocket_af_mm,
        "nut_across_flats_mm": nut_af,
        "nominal_across_flats_clearance_mm": round(minimum_clearance, 6),
        "clearance_per_flat_mm": round(minimum_clearance / 2.0, 6),
        "standard_nut_af_clearance_range_mm": [
            round(pocket_af_mm - STANDARD_NUT_AF_MAX_MM, 6),
            round(pocket_af_mm - STANDARD_NUT_AF_MIN_MM, 6),
        ],
        "worst_case_total_bidirectional_backlash_over_standard_af_range_deg": (
            round(2.0 * worst_case_rotation, 6) if worst_case_rotation is not None else None
        ),
        "standard_nut_axial_stack_gap_range_mm": [
            round(cavity_depth - STANDARD_NUT_HEIGHT_MAX_MM, 6),
            round(cavity_depth - STANDARD_NUT_HEIGHT_MIN_MM, 6),
        ],
        "one_sided_free_rotation_to_first_wall_contact_deg": (
            round(rotation, 6) if rotation is not None else None
        ),
        "total_bidirectional_backlash_deg": (
            round(2.0 * rotation, 6) if rotation is not None else None
        ),
        "all_16_monoblocks_single_component_watertight": all_valid,
        "minimum_signed_volume_mm3": round(
            min(row["signed_volume_mm3"] for row in interface_rows), 6
        ),
        "maximum_connected_components": max(
            row["connected_components"] for row in interface_rows
        ),
        "interfaces": interface_rows,
    }


def main() -> None:
    site_map = builder.load_sites()
    if len(site_map) != EXPECTED_INTERFACES:
        raise RuntimeError(f"Expected {EXPECTED_INTERFACES} site groups, found {len(site_map)}")
    results = [evaluate_size(size, site_map) for size in POCKET_SIZES_MM]
    report = {
        "audit": "compact_v2_mecanum_iso4032_m3_pocket_size_screen_v1",
        "status": "ISO4032_M3_NUT_POCKET_TOPOLOGY_SCREEN_GEOMETRY_ONLY",
        "source_scene": str(builder.SOURCE.relative_to(ROOT)),
        "source_reference_centres_csv": str(builder.REFERENCE_CSV.relative_to(ROOT)),
        "source_geometry_role": "drilled-interface source layout; this screen applies fresh pocket cuts and does not inherit a fastening validation result",
        "interfaces": EXPECTED_INTERFACES,
        "fastening_sites": EXPECTED_INTERFACES * 9,
        "standard_nut_reference_dimensions": {
            "thread_designation": "M3x0.5",
            "standard": "ISO 4032",
            "across_flats_min_mm": STANDARD_NUT_AF_MIN_MM,
            "across_flats_max_mm": STANDARD_NUT_AF_MAX_MM,
            "height_min_mm": STANDARD_NUT_HEIGHT_MIN_MM,
            "height_max_mm": STANDARD_NUT_HEIGHT_MAX_MM,
            "cavity_depth_mm": builder.NUT_THICKNESS_MM,
            "resulting_axial_stack_gap_range_mm": [
                round(builder.NUT_THICKNESS_MM - STANDARD_NUT_HEIGHT_MAX_MM, 6),
                round(builder.NUT_THICKNESS_MM - STANDARD_NUT_HEIGHT_MIN_MM, 6),
            ],
        },
        "method": (
            "For each pocket size, reopen the same source Blender scene and apply exact Boolean "
            "hex-pocket cuts at all nine sites on each of the 16 monoblocks. Measure connected "
            "components, manifoldness and signed volume independently for every interface."
        ),
        "pocket_sizes": results,
        "interpretation": (
            "This is a comparative geometric screen only. A pocket must remain non-interfering "
            "with the 5.5 mm AF standard nut and preserve one watertight connected component on all 16 "
            "monoblocks to remain a geometric candidate."
        ),
        "limitations": [
            "No manufacturing tolerance, corner relief, chamfer, edge break, surface finish or assembly clearance is assigned.",
            "The ideal regular-hex backlash model excludes corner radii, burrs, coatings and elastic deformation.",
            "One connected watertight component is not a structural strength or stiffness result.",
            "No anti-rotation torque capacity, bearing pressure, local stress, fatigue or material allowable is calculated.",
            "No candidate scene is modified or released; each variant is a Boolean sensitivity calculation from the unchanged source scene.",
        ],
        "authorizations": {
            "pocket_size_selected": False,
            "anti_rotation_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for row in results:
        print(
            "POCKET_AF", row["pocket_across_flats_mm"],
            "CLEARANCE", row["nominal_across_flats_clearance_mm"],
            "BACKLASH_DEG", row["total_bidirectional_backlash_deg"],
            "ALL_16_TOPOLOGY_PASS", row["all_16_monoblocks_single_component_watertight"],
            "MIN_VOLUME_MM3", row["minimum_signed_volume_mm3"],
        )
    print("STATUS", report["status"])
    print("REPORT", REPORT.relative_to(ROOT))


if __name__ == "__main__":
    main()
