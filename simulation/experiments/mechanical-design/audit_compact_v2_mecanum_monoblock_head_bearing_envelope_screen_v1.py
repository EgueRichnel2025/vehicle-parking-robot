#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen planar head/washer bearing-envelope fit at reference attachment centres."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_head_bearing_envelope_screen_v1.json"
AUDIT_MODULE = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_attachment_zone_map_v1.py"
HEAD_ENVELOPE_DIAMETERS_MM = (4.0, 5.0, 6.0, 7.0, 8.0)
PLANAR_EDGE_MARGINS_MM = (0.5, 1.0)


def load_zone_module():
    spec = importlib.util.spec_from_file_location("attachment_zone_audit", AUDIT_MODULE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load attachment-zone audit module: {AUDIT_MODULE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def main():
    zone = load_zone_module()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    monoblocks = [obj for obj in meshes if obj.name.startswith(zone.MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(zone.PLATE_PREFIX)]
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError(f"Expected 16 monoblocks and plates; got {len(monoblocks)}, {len(plates)}")

    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        reference_rows = list(csv.DictReader(handle))
    if len(reference_rows) != 144:
        raise RuntimeError(f"Expected 144 reference sites, got {len(reference_rows)}")
    references = {}
    for row in reference_rows:
        key = (row["robot_end"], row["wheel_position"], row["face_side"])
        references.setdefault(key, []).append({
            "candidate_index": int(row["candidate_index"]),
            "x_mm": float(row["x_mm"]),
            "z_mm": float(row["z_mm"]),
        })
    if len(references) != 16 or any(len(items) != 9 for items in references.values()):
        raise RuntimeError("Reference CSV must contain nine candidate centres for every wheel-side interface")

    plate_by_key = {identity(obj): obj for obj in plates}
    interfaces = []
    aggregate = {
        (diameter, margin): {"candidate_sites_checked": 0, "candidate_sites_with_head_support": 0,
                             "interfaces_with_all_nine_supported": 0, "interfaces_with_any_supported": 0}
        for diameter in HEAD_ENVELOPE_DIAMETERS_MM for margin in PLANAR_EDGE_MARGINS_MM
    }

    for monoblock in sorted(monoblocks, key=lambda obj: obj.name):
        key = identity(monoblock)
        plate = plate_by_key.get(key)
        if plate is None:
            raise RuntimeError(f"Missing matching plate for {monoblock.name}")
        side = key[2]
        mono_y = [float(vertex.co.y) * 1000.0 for vertex in monoblock.data.vertices]
        plate_y = [float(vertex.co.y) * 1000.0 for vertex in plate.data.vertices]
        mono_plane = max(mono_y) if side == "LEFT" else min(mono_y)
        plate_plane = min(plate_y) if side == "LEFT" else max(plate_y)
        plane = 0.5 * (mono_plane + plate_plane)
        if abs(mono_plane - plate_plane) > zone.PLANE_TOLERANCE_MM:
            raise RuntimeError(f"Contact plane mismatch for {monoblock.name}")

        monoblock_mask = zone.rasterize_triangles(zone.mesh_triangles_xz(monoblock, plane))
        plate_mask = zone.rasterize_triangles(zone.mesh_triangles_xz(plate, plane))
        common_mask = monoblock_mask & plate_mask
        sites = references[key]
        interface = {
            "monoblock": monoblock.name,
            "side_plate": plate.name,
            "candidate_site_count": len(sites),
            "sites": [],
            "scenarios": [],
        }
        for diameter in HEAD_ENVELOPE_DIAMETERS_MM:
            for margin in PLANAR_EDGE_MARGINS_MM:
                required_radius = diameter / 2.0 + margin
                valid_mask, kernel_cells = zone.erode_disk(common_mask, required_radius)
                site_rows = []
                for site in sites:
                    ix = int(round((site["x_mm"] - zone.GRID_MIN_MM) / zone.GRID_STEP_MM))
                    iz = int(round((site["z_mm"] - zone.GRID_MIN_MM) / zone.GRID_STEP_MM))
                    fits = 0 <= ix < zone.GRID_COUNT and 0 <= iz < zone.GRID_COUNT and bool(valid_mask[iz, ix])
                    site_rows.append({
                        **site,
                        "head_envelope_fits_common_planar_face": fits,
                    })
                fitted = sum(1 for row in site_rows if row["head_envelope_fits_common_planar_face"])
                agg = aggregate[(diameter, margin)]
                agg["candidate_sites_checked"] += len(site_rows)
                agg["candidate_sites_with_head_support"] += fitted
                if fitted == len(site_rows):
                    agg["interfaces_with_all_nine_supported"] += 1
                if fitted:
                    agg["interfaces_with_any_supported"] += 1
                interface["scenarios"].append({
                    "illustrative_head_or_washer_envelope_diameter_mm": diameter,
                    "minimum_planar_edge_margin_mm": margin,
                    "conservative_raster_screen_radius_mm": required_radius + zone.GRID_STEP_MM * 2 ** 0.5 / 2.0,
                    "disk_kernel_grid_cells": kernel_cells,
                    "supported_candidate_sites": fitted,
                    "candidate_sites": site_rows,
                })
        interfaces.append(interface)

    aggregate_rows = [
        {
            "illustrative_head_or_washer_envelope_diameter_mm": diameter,
            "minimum_planar_edge_margin_mm": margin,
            **values,
        }
        for (diameter, margin), values in sorted(aggregate.items())
    ]
    report = {
        "audit": "compact_v2_mecanum_monoblock_head_bearing_envelope_screen_v1",
        "status": "HEAD_BEARING_ENVELOPE_GEOMETRY_SCREEN_COMPLETED_NO_HARDWARE_SELECTED",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "reference_shaft_clearance_scenario": {"diameter_mm": 3.2, "planar_edge_margin_mm": 0.5,
                                               "projected_internal_obstacle_clearance_mm": 0.5},
        "method": "conservative circular-disk erosion of common planar monoblock/side-plate raster at the 144 reference shaft centres",
        "grid": {
            "step_mm": zone.GRID_STEP_MM,
            "conservative_half_cell_diagonal_buffer_mm": zone.GRID_STEP_MM * 2 ** 0.5 / 2.0,
        },
        "scenario_inputs": {
            "illustrative_head_or_washer_envelope_diameters_mm": list(HEAD_ENVELOPE_DIAMETERS_MM),
            "planar_edge_margins_mm": list(PLANAR_EDGE_MARGINS_MM),
        },
        "counts": {"monoblocks": 16, "side_plates": 16, "candidate_sites": len(reference_rows)},
        "aggregate_scenarios": aggregate_rows,
        "interfaces": interfaces,
        "interpretation": [
            "The candidate centres are inherited from the 3.2 mm shaft-clearance, 0.5 mm planar-edge-margin, 0.5 mm projected-internal-obstacle-clearance screen.",
            "A head or washer envelope passes only when its full circular planar footprint, plus the stated edge margin and raster buffer, fits within the common planar face intersection.",
            "This screen is conservative and planar. It does not model a real screw head, washer geometry, recess, countersink, bearing face flatness, tool access or clamp load.",
            "The proposed shaft opening is not cut from the mesh. The full-disk fit criterion is therefore a geometric envelope test, not a detailed annular head-contact pressure model.",
            "The side plate remains a 3 mm proxy. No blind thread engagement, screw head height, nut or through-fastener retention is evaluated.",
            "No material, fastener standard, preload, local plate bending, contact pressure, joint capacity or structural release is established.",
        ],
        "authorizations": {
            "head_or_washer_hardware_selected": False,
            "head_seat_or_counterbore_defined": False,
            "tool_access_validated": False,
            "blind_thread_feasibility_validated": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "counts": report["counts"],
                      "aggregate_scenarios": aggregate_rows}, indent=2))


if __name__ == "__main__":
    main()
