#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Map inner-side plate bearing-face support for illustrative washer/nut annuli."""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_nine_lobe_clamp_cap_drilled_interface_candidate_v1.blend"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_inboard_retention_seat_support_screen_v1.json"
ZONE_MODULE = ROOT / "simulation/experiments/mechanical-design/audit_compact_v2_mecanum_monoblock_attachment_zone_map_v1.py"

PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
OUTER_DIAMETERS_MM = (4.0, 5.0, 5.5, 6.0, 7.0, 8.0, 10.0)
HOLE_DIAMETER_MM = 3.2
ANNULAR_INNER_DIAMETER_MM = 3.6
EDGE_BUFFER_MM = 0.5 * math.sqrt(2.0) / 2.0
PLANAR_EDGE_MARGIN_MM = 0.5


def load_zone_module():
    spec = importlib.util.spec_from_file_location("attachment_zone_audit", ZONE_MODULE)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot import previous attachment-zone raster helper")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def load_sites():
    import csv
    sites = {}
    with REFERENCE_CSV.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["robot_end"], row["wheel_position"], row["face_side"])
            sites.setdefault(key, []).append({
                "candidate_index": int(row["candidate_index"]),
                "x_mm": float(row["x_mm"]),
                "z_mm": float(row["z_mm"]),
            })
    if len(sites) != 16 or any(len(rows) != 9 for rows in sites.values()):
        raise RuntimeError("Expected nine candidate centres per each of 16 inboard side faces")
    return sites


def main():
    zone = load_zone_module()
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    if len(plates) != 16:
        raise RuntimeError(f"Expected 16 side plates, got {len(plates)}")
    plate_by_key = {identity(obj): obj for obj in plates}
    sites_by_key = load_sites()

    grid_values = zone.GRID_MIN_MM + np.arange(zone.GRID_COUNT) * zone.GRID_STEP_MM
    grid_x, grid_z = np.meshgrid(grid_values, grid_values)
    interface_rows = []
    aggregate = {
        diameter: {
            "candidate_sites_checked": 0,
            "candidate_sites_with_full_sampled_annular_seat": 0,
            "interfaces_with_all_nine_seats": 0,
            "minimum_supported_area_mm2": None,
            "minimum_supported_fraction": None,
        }
        for diameter in OUTER_DIAMETERS_MM
    }

    for key in sorted(sites_by_key):
        plate = plate_by_key[key]
        side = key[2]
        local_y = [float(vertex.co.y) * 1000.0 for vertex in plate.data.vertices]
        inner_face_y = max(local_y) if side == "LEFT" else min(local_y)
        face_mask = zone.rasterize_triangles(zone.mesh_triangles_xz(plate, inner_face_y))
        interface = {
            "side_plate": plate.name,
            "inboard_face_local_y_mm": inner_face_y,
            "candidate_sites": [],
        }
        face_scenarios = {diameter: [] for diameter in OUTER_DIAMETERS_MM}

        for site in sites_by_key[key]:
            site_row = {
                "candidate_index": site["candidate_index"],
                "centre_x_mm": site["x_mm"],
                "centre_z_mm": site["z_mm"],
                "envelopes": [],
            }
            distance = np.hypot(grid_x - site["x_mm"], grid_z - site["z_mm"])
            for diameter in OUTER_DIAMETERS_MM:
                outer_radius = diameter / 2.0
                # Shrink both annular boundaries by the half-cell diagonal, making this a conservative cell-centre screen.
                annulus = (
                    (distance >= HOLE_DIAMETER_MM / 2.0 + (ANNULAR_INNER_DIAMETER_MM - HOLE_DIAMETER_MM) / 2.0 + EDGE_BUFFER_MM)
                    & (distance <= outer_radius - EDGE_BUFFER_MM)
                )
                total_cells = int(annulus.sum())
                supported_cells = int((annulus & face_mask).sum())
                area_mm2 = supported_cells * zone.GRID_STEP_MM ** 2
                fraction = supported_cells / total_cells if total_cells else 0.0
                fully_supported = total_cells > 0 and supported_cells == total_cells
                face_scenarios[diameter].append({
                    "area_mm2": area_mm2,
                    "fraction": fraction,
                    "fully_supported": fully_supported,
                })
                site_row["envelopes"].append({
                    "illustrative_outer_diameter_mm": diameter,
                    "annular_inner_diameter_mm": ANNULAR_INNER_DIAMETER_MM,
                    "annular_edge_buffer_mm": EDGE_BUFFER_MM,
                    "minimum_planar_edge_margin_mm": PLANAR_EDGE_MARGIN_MM,
                    "sampled_annulus_cells": total_cells,
                    "supported_cells": supported_cells,
                    "supported_area_mm2": area_mm2,
                    "supported_fraction": fraction,
                    "fully_supported": fully_supported,
                })
            interface["candidate_sites"].append(site_row)

        for diameter in OUTER_DIAMETERS_MM:
            values = face_scenarios[diameter]
            fully = sum(1 for row in values if row["fully_supported"])
            min_area = min(row["area_mm2"] for row in values)
            min_fraction = min(row["fraction"] for row in values)
            agg = aggregate[diameter]
            agg["candidate_sites_checked"] += len(values)
            agg["candidate_sites_with_full_sampled_annular_seat"] += fully
            agg["interfaces_with_all_nine_seats"] += int(fully == 9)
            agg["minimum_supported_area_mm2"] = min_area if agg["minimum_supported_area_mm2"] is None else min(agg["minimum_supported_area_mm2"], min_area)
            agg["minimum_supported_fraction"] = min_fraction if agg["minimum_supported_fraction"] is None else min(agg["minimum_supported_fraction"], min_fraction)
        interface_rows.append(interface)

    aggregate_rows = [
        {"illustrative_outer_diameter_mm": diameter, **values}
        for diameter, values in aggregate.items()
    ]
    report = {
        "audit": "compact_v2_mecanum_inboard_retention_seat_support_screen_v1",
        "status": "INBOARD_RETENTION_SEAT_GEOMETRY_SCREEN_COMPLETED_NO_HARDWARE_SELECTED",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "method": "0.5 mm local-XZ raster of the actual inboard side-plate planar face with conservative annulus cell buffer",
        "parameters": {
            "hole_diameter_mm": HOLE_DIAMETER_MM,
            "annular_inner_diameter_mm": ANNULAR_INNER_DIAMETER_MM,
            "outer_diameters_mm": list(OUTER_DIAMETERS_MM),
            "grid_step_mm": zone.GRID_STEP_MM,
            "annular_cell_buffer_mm": EDGE_BUFFER_MM,
            "minimum_planar_edge_margin_mm": PLANAR_EDGE_MARGIN_MM,
        },
        "counts": {
            "side_plates": len(plates),
            "inboard_interfaces": len(interface_rows),
            "candidate_sites": sum(len(row["candidate_sites"]) for row in interface_rows),
        },
        "aggregate_scenarios": aggregate_rows,
        "interfaces": interface_rows,
        "interpretation": [
            "Each annular footprint surrounds the existing 3.2 mm through passage with a 3.6 mm illustrative inner diameter and a tested outer diameter.",
            "The audit uses the actual inboard planar face of each drilled side plate and removes a half-cell-diagonal buffer from both annulus boundaries.",
            "A site is counted as fully supported only when every sampled annulus cell lies on the inboard planar side-plate face.",
            "This is a plan-view contact-footprint screen. It does not measure surface flatness, local contact pressure, plate stiffness, washer shape, hex-nut flats or tool access.",
            "A fully supported annulus does not prove that a matching washer, nut or other retainer has been selected or structurally validated.",
        ],
        "authorizations": {
            "washer_or_nut_seat_selected": False,
            "continuous_bearing_face_proven": False,
            "fastener_selected": False,
            "joint_capacity_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "aggregate_scenarios": aggregate_rows,
    }, indent=2))


if __name__ == "__main__":
    main()
