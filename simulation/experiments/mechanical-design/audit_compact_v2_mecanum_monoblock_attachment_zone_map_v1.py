#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Map candidate fastener-centre regions on the compact V2 monoblock interfaces.

All diameters and edge margins are sensitivity inputs, not hardware selections.
"""
from __future__ import annotations

import csv
import json
import math
from collections import deque
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_map_v1.json"
REFERENCE_CSV = ROOT / "simulation/results/compact_v2_mecanum_monoblock_attachment_zone_reference_centres_v1.csv"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
GRID_STEP_MM = 0.5
GRID_MIN_MM = -45.0
GRID_MAX_MM = 45.0
GRID_COUNT = int(round((GRID_MAX_MM - GRID_MIN_MM) / GRID_STEP_MM)) + 1
GRID_EPSILON = 1e-8
PLANE_TOLERANCE_MM = 1e-4
HOLE_DIAMETERS_MM = (2.5, 3.0, 3.2, 4.0, 5.0)
EDGE_MARGINS_MM = (0.5, 1.0, 1.5)
PROJECTED_INTERNAL_OBSTACLE_CLEARANCE_MM = 0.5
MAX_REPORTED_REGIONS = 10


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def mesh_triangles_xz(obj, plane_y_mm=None):
    triangles = []
    for polygon in obj.data.polygons:
        coords = [obj.data.vertices[index].co for index in polygon.vertices]
        if plane_y_mm is not None:
            ys = [float(v.y) * 1000.0 for v in coords]
            if max(abs(y - plane_y_mm) for y in ys) > PLANE_TOLERANCE_MM:
                continue
        contour = [Vector((float(v.x) * 1000.0, float(v.z) * 1000.0, 0.0)) for v in coords]
        for tri in tessellate_polygon([contour]):
            points = tuple((float(contour[index].x), float(contour[index].y)) for index in tri)
            area2 = abs(sum(
                points[i][0] * points[(i + 1) % 3][1] - points[(i + 1) % 3][0] * points[i][1]
                for i in range(3)
            ))
            if area2 > 1e-10:
                triangles.append(points)
    return triangles


def rasterize_triangles(triangles):
    mask = np.zeros((GRID_COUNT, GRID_COUNT), dtype=bool)
    x_values = GRID_MIN_MM + np.arange(GRID_COUNT) * GRID_STEP_MM
    z_values = GRID_MIN_MM + np.arange(GRID_COUNT) * GRID_STEP_MM
    for triangle in triangles:
        (ax, az), (bx, bz), (cx, cz) = triangle
        denominator = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(denominator) <= 1e-12:
            continue
        min_x = max(0, int(math.floor((min(ax, bx, cx) - GRID_MIN_MM) / GRID_STEP_MM)))
        max_x = min(GRID_COUNT - 1, int(math.ceil((max(ax, bx, cx) - GRID_MIN_MM) / GRID_STEP_MM)))
        min_z = max(0, int(math.floor((min(az, bz, cz) - GRID_MIN_MM) / GRID_STEP_MM)))
        max_z = min(GRID_COUNT - 1, int(math.ceil((max(az, bz, cz) - GRID_MIN_MM) / GRID_STEP_MM)))
        if min_x > max_x or min_z > max_z:
            continue
        xx, zz = np.meshgrid(x_values[min_x:max_x + 1], z_values[min_z:max_z + 1])
        u = ((bz - cz) * (xx - cx) + (cx - bx) * (zz - cz)) / denominator
        v = ((cz - az) * (xx - cx) + (ax - cx) * (zz - cz)) / denominator
        w = 1.0 - u - v
        inside = (u >= -GRID_EPSILON) & (v >= -GRID_EPSILON) & (w >= -GRID_EPSILON)
        mask[min_z:max_z + 1, min_x:max_x + 1] |= inside
    return mask


def disk_offsets(radius_mm):
    effective_radius = radius_mm + GRID_STEP_MM * math.sqrt(2.0) / 2.0
    max_offset = int(math.ceil(effective_radius / GRID_STEP_MM))
    offsets = []
    for dz in range(-max_offset, max_offset + 1):
        for dx in range(-max_offset, max_offset + 1):
            if math.hypot(dx * GRID_STEP_MM, dz * GRID_STEP_MM) <= effective_radius + 1e-12:
                offsets.append((dz, dx))
    return offsets


def erode_disk(mask, radius_mm):
    offsets = disk_offsets(radius_mm)
    pad = max(max(abs(dz), abs(dx)) for dz, dx in offsets)
    padded = np.pad(mask, pad, mode="constant", constant_values=False)
    valid = np.ones_like(mask, dtype=bool)
    for dz, dx in offsets:
        valid &= padded[pad + dz:pad + dz + GRID_COUNT, pad + dx:pad + dx + GRID_COUNT]
    return valid, len(offsets)


def connected_regions(mask):
    seen = np.zeros_like(mask, dtype=bool)
    regions = []
    z_max, x_max = mask.shape
    for z0, x0 in zip(*np.nonzero(mask)):
        if seen[z0, x0]:
            continue
        queue = deque([(int(z0), int(x0))])
        seen[z0, x0] = True
        points = []
        while queue:
            z, x = queue.popleft()
            points.append((z, x))
            for dz in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dz == 0 and dx == 0:
                        continue
                    nz, nx = z + dz, x + dx
                    if 0 <= nz < z_max and 0 <= nx < x_max and mask[nz, nx] and not seen[nz, nx]:
                        seen[nz, nx] = True
                        queue.append((nz, nx))
        if not points:
            continue
        indices = np.asarray(points, dtype=int)
        z_indices = indices[:, 0]
        x_indices = indices[:, 1]
        cx = GRID_MIN_MM + float(x_indices.mean()) * GRID_STEP_MM
        cz = GRID_MIN_MM + float(z_indices.mean()) * GRID_STEP_MM
        # Return an actual valid grid point nearest the component centroid.
        squared = (x_indices - x_indices.mean()) ** 2 + (z_indices - z_indices.mean()) ** 2
        best = int(np.argmin(squared))
        sample_x = GRID_MIN_MM + int(x_indices[best]) * GRID_STEP_MM
        sample_z = GRID_MIN_MM + int(z_indices[best]) * GRID_STEP_MM
        regions.append({
            "grid_cells": len(points),
            "area_mm2": len(points) * GRID_STEP_MM ** 2,
            "centroid_xz_mm": {"x": cx, "z": cz},
            "representative_valid_center_xz_mm": {"x": sample_x, "z": sample_z},
        })
    regions.sort(key=lambda row: row["area_mm2"], reverse=True)
    return regions


def pattern_metrics(regions):
    centers = [
        (row["representative_valid_center_xz_mm"]["x"], row["representative_valid_center_xz_mm"]["z"])
        for row in regions
    ]
    if not centers:
        return {
            "candidate_site_count": 0, "minimum_center_pitch_mm": None,
            "minimum_radius_mm": None, "maximum_radius_mm": None,
            "minimum_angular_gap_deg": None, "maximum_angular_gap_deg": None,
            "mean_angular_gap_deg": None,
            "minimum_candidate_center_region_area_mm2": None,
            "maximum_candidate_center_region_area_mm2": None,
        }
    radii = [math.hypot(x, z) for x, z in centers]
    angles = sorted(math.degrees(math.atan2(z, x)) % 360.0 for x, z in centers)
    gaps = [((angles[(index + 1) % len(angles)] - angles[index]) % 360.0) for index in range(len(angles))] if len(angles) > 1 else []
    pitches = [math.hypot(a[0] - b[0], a[1] - b[1]) for index, a in enumerate(centers) for b in centers[index + 1:]]
    areas = [row["area_mm2"] for row in regions]
    return {
        "candidate_site_count": len(centers),
        "minimum_center_pitch_mm": min(pitches) if pitches else None,
        "minimum_radius_mm": min(radii),
        "maximum_radius_mm": max(radii),
        "minimum_angular_gap_deg": min(gaps) if gaps else None,
        "maximum_angular_gap_deg": max(gaps) if gaps else None,
        "mean_angular_gap_deg": sum(gaps) / len(gaps) if gaps else None,
        "minimum_candidate_center_region_area_mm2": min(areas),
        "maximum_candidate_center_region_area_mm2": max(areas),
    }


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    standoffs = [obj for obj in meshes if obj.name.startswith(STANDOFF_PREFIX)]
    if len(monoblocks) != 16 or len(plates) != 16 or len(standoffs) != 144:
        raise RuntimeError(
            f"Expected 16 monoblocks, 16 plates, 144 standoffs; got {len(monoblocks)}, {len(plates)}, {len(standoffs)}"
        )

    plate_by_key = {identity(obj): obj for obj in plates}
    rows = []
    aggregate = {}
    reference_sites = []
    for monoblock in sorted(monoblocks, key=lambda obj: obj.name):
        key = identity(monoblock)
        plate = plate_by_key.get(key)
        if plate is None:
            raise RuntimeError(f"Missing side plate for {monoblock.name}")
        side = key[2]
        plane_y_values = [float(v.co.y) * 1000.0 for v in monoblock.data.vertices]
        plate_y_values = [float(v.co.y) * 1000.0 for v in plate.data.vertices]
        monoblock_plane = max(plane_y_values) if side == "LEFT" else min(plane_y_values)
        plate_plane = min(plate_y_values) if side == "LEFT" else max(plate_y_values)
        plane = 0.5 * (monoblock_plane + plate_plane)
        plane_deviation = abs(monoblock_plane - plate_plane)
        if plane_deviation > PLANE_TOLERANCE_MM:
            raise RuntimeError(f"Non-coincident interface: {monoblock.name}")

        support_side = "NEG" if side == "LEFT" else "POS"
        wheel_prefix = f"{key[0]} | {key[1]} |"
        wheel_standoffs = [obj for obj in standoffs if wheel_prefix in obj.name]
        support_items = [obj for obj in wheel_standoffs if obj.name.endswith(f"| {support_side}")]
        wheel_cartridges = [obj for obj in meshes if obj.name.startswith("MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |") and wheel_prefix in obj.name]
        wheel_rollers = [obj for obj in meshes if obj.name.startswith(f"MECANUM_ROLLER | {wheel_prefix}")]
        wheel_pins = [obj for obj in meshes if obj.name.startswith(f"MECANUM_ROLLER_AXLE_PIN | {wheel_prefix}")]
        wheel_hubs = [obj for obj in meshes if obj.name == f"MECANUM_HOLLOW_HUB_SLEEVE | {key[0]} | {key[1]}"]
        if len(support_items) != 9 or len(wheel_standoffs) != 18 or len(wheel_cartridges) != 18 or len(wheel_rollers) != 9 or len(wheel_pins) != 9 or len(wheel_hubs) != 1:
            raise RuntimeError(f"Unexpected internal obstacle counts for {monoblock.name}: side_standoffs={len(support_items)}, standoffs={len(wheel_standoffs)}, cartridges={len(wheel_cartridges)}, rollers={len(wheel_rollers)}, pins={len(wheel_pins)}, hubs={len(wheel_hubs)}")

        monoblock_mask = rasterize_triangles(mesh_triangles_xz(monoblock, plane))
        plate_mask = rasterize_triangles(mesh_triangles_xz(plate, plane))
        common_mask = monoblock_mask & plate_mask
        support_mask = rasterize_triangles([
            triangle for obj in support_items for triangle in mesh_triangles_xz(obj)
        ])
        standoff_clear_mask = common_mask & ~support_mask
        all_internal_obstacles = wheel_standoffs + wheel_cartridges + wheel_rollers + wheel_pins + wheel_hubs
        internal_obstacle_mask = rasterize_triangles([
            triangle for obj in all_internal_obstacles for triangle in mesh_triangles_xz(obj)
        ])
        complete_path_mask = common_mask & ~internal_obstacle_mask
        interface_row = {
            "monoblock": monoblock.name,
            "side_plate": plate.name,
            "face_side": side,
            "contact_plane_deviation_mm": plane_deviation,
            "matching_standoffs": len(support_items),
            "full_internal_obstacle_counts": {
                "standoffs": len(wheel_standoffs), "cartridges": len(wheel_cartridges),
                "rollers": len(wheel_rollers), "pins": len(wheel_pins), "hubs": len(wheel_hubs),
            },
            "common_face_grid_cells": int(common_mask.sum()),
            "standoff_clear_grid_cells_before_fastener_margin": int(standoff_clear_mask.sum()),
            "complete_internal_path_clear_grid_cells_before_fastener_margin": int(complete_path_mask.sum()),
            "scenarios": [],
        }
        for diameter in HOLE_DIAMETERS_MM:
            for ligament in EDGE_MARGINS_MM:
                required_radius = diameter / 2.0 + ligament
                face_valid, offset_count = erode_disk(common_mask, required_radius)
                standoff_valid, _ = erode_disk(standoff_clear_mask, required_radius + PROJECTED_INTERNAL_OBSTACLE_CLEARANCE_MM)
                complete_path_valid, _ = erode_disk(complete_path_mask, required_radius + PROJECTED_INTERNAL_OBSTACLE_CLEARANCE_MM)
                face_regions = connected_regions(face_valid)
                standoff_regions = connected_regions(standoff_valid)
                complete_path_regions = connected_regions(complete_path_valid)
                if diameter == 3.2 and ligament == 0.5:
                    for candidate_index, region in enumerate(complete_path_regions, 1):
                        point = region["representative_valid_center_xz_mm"]
                        reference_sites.append({
                            "robot_end": key[0], "wheel_position": key[1], "face_side": side,
                            "candidate_index": candidate_index,
                            "x_mm": point["x"], "z_mm": point["z"],
                            "radial_position_mm": math.hypot(point["x"], point["z"]),
                            "angular_position_deg": math.degrees(math.atan2(point["z"], point["x"])) % 360.0,
                            "candidate_centre_region_area_mm2": region["area_mm2"],
                            "illustrative_clearance_diameter_mm": diameter,
                            "minimum_planar_edge_margin_mm": ligament,
                            "projected_internal_obstacle_clearance_mm": PROJECTED_INTERNAL_OBSTACLE_CLEARANCE_MM,
                        })
                scenario = {
                    "illustrative_clearance_diameter_mm": diameter,
                    "minimum_planar_edge_margin_mm": ligament,
                    "planar_edge_screen_radius_mm": required_radius + GRID_STEP_MM * math.sqrt(2.0) / 2.0,
                    "projected_internal_obstacle_screen_radius_mm": required_radius + PROJECTED_INTERNAL_OBSTACLE_CLEARANCE_MM + GRID_STEP_MM * math.sqrt(2.0) / 2.0,
                    "projected_internal_obstacle_clearance_mm": PROJECTED_INTERNAL_OBSTACLE_CLEARANCE_MM,
                    "disk_kernel_grid_cells": offset_count,
                    "face_only": {
                        "valid_center_grid_cells": int(face_valid.sum()),
                        "candidate_regions": len(face_regions),
                        "regions": face_regions[:MAX_REPORTED_REGIONS],
                    },
                    "standoff_clearance_only": {
                        "valid_center_grid_cells": int(standoff_valid.sum()),
                        "candidate_regions": len(standoff_regions),
                        "regions": standoff_regions[:MAX_REPORTED_REGIONS],
                    },
                    "complete_internal_path_clearance": {
                        "valid_center_grid_cells": int(complete_path_valid.sum()),
                        "candidate_regions": len(complete_path_regions),
                        "pattern_metrics": pattern_metrics(complete_path_regions),
                        "regions": complete_path_regions[:MAX_REPORTED_REGIONS],
                    },
                }
                interface_row["scenarios"].append(scenario)
                agg_key = (diameter, ligament)
                agg = aggregate.setdefault(agg_key, {
                    "face_only_interfaces_with_candidates": 0,
                    "standoff_clear_interfaces_with_candidates": 0,
                    "complete_internal_path_interfaces_with_candidates": 0,
                    "face_only_candidate_regions_total": 0,
                    "standoff_clear_candidate_regions_total": 0,
                    "complete_internal_path_candidate_regions_total": 0,
                    "face_only_valid_center_cells_total": 0,
                    "standoff_clear_valid_center_cells_total": 0,
                    "complete_internal_path_valid_center_cells_total": 0,
                })
                if face_regions:
                    agg["face_only_interfaces_with_candidates"] += 1
                if standoff_regions:
                    agg["standoff_clear_interfaces_with_candidates"] += 1
                if complete_path_regions:
                    agg["complete_internal_path_interfaces_with_candidates"] += 1
                agg["face_only_candidate_regions_total"] += len(face_regions)
                agg["standoff_clear_candidate_regions_total"] += len(standoff_regions)
                agg["complete_internal_path_candidate_regions_total"] += len(complete_path_regions)
                agg["face_only_valid_center_cells_total"] += int(face_valid.sum())
                agg["standoff_clear_valid_center_cells_total"] += int(standoff_valid.sum())
                agg["complete_internal_path_valid_center_cells_total"] += int(complete_path_valid.sum())
        rows.append(interface_row)

    aggregate_rows = [
        {
            "illustrative_clearance_diameter_mm": diameter,
            "minimum_planar_edge_margin_mm": ligament,
            **values,
        }
        for (diameter, ligament), values in sorted(aggregate.items())
    ]
    report = {
        "audit": "compact_v2_mecanum_monoblock_attachment_zone_map_v1",
        "status": "ATTACHMENT_ZONE_GEOMETRY_MAP_COMPLETED_NO_HARDWARE_SELECTED",
        "source_scene": str(SCENE.relative_to(ROOT)),
        "reference_candidate_centres_csv": str(REFERENCE_CSV.relative_to(ROOT)),
        "reference_candidate_scenario": {"clearance_diameter_mm": 3.2, "planar_edge_margin_mm": 0.5},
        "method": "0.5 mm local-XZ rasterization of coincident planar face intersection; conservative circular disk erosion",
        "grid": {
            "step_mm": GRID_STEP_MM,
            "minimum_coordinate_mm": GRID_MIN_MM,
            "maximum_coordinate_mm": GRID_MAX_MM,
            "conservative_half_cell_diagonal_buffer_mm": GRID_STEP_MM * math.sqrt(2.0) / 2.0,
        },
        "scenario_inputs": {
            "illustrative_clearance_diameters_mm": list(HOLE_DIAMETERS_MM),
            "planar_edge_margins_mm": list(EDGE_MARGINS_MM),
            "projected_internal_obstacle_clearance_mm": PROJECTED_INTERNAL_OBSTACLE_CLEARANCE_MM,
        },
        "counts": {
            "monoblocks": len(monoblocks),
            "side_plates": len(plates),
            "paired_interfaces": len(rows),
            "inboard_standoffs": len(standoffs),
        },
        "aggregate_scenarios": aggregate_rows,
        "interfaces": rows,
        "interpretation": [
            "Candidate regions are rasterized geometric areas, not an approved fastener pattern or drill template.",
            "Face-only candidates clear the coincident monoblock/side-plate planar face intersection, including existing plate openings.",
            "Standoff-clearance-only candidates exclude the projected silhouette of the nine matching inboard standoffs, but do not clear the other internal components.",
            "Complete-internal-path candidates additionally exclude projected silhouettes of all 18 standoffs, 18 cartridges, nine rollers, nine pins and one hub sleeve for the wheel. This conservative full-depth screen is still only a mesh-projection test.",
            "The raster screen uses 0.5 mm cells plus a half-cell-diagonal buffer. It is a screening map, not final dimensional metrology.",
            "No screw diameter, thread, head, nut, washer, embedment, edge-distance rule, tool access, material or preload is selected.",
            "The existing plate is 3 mm thick. Blind-thread feasibility and thread engagement are not evaluated.",
            "No joint capacity, local plate bending, fatigue, bearing pressure, carrier load path, structural release or manufacturing release is established.",
        ],
        "authorizations": {
            "fastener_pattern_selected": False,
            "blind_thread_feasibility_validated": False,
            "through_fastener_path_validated": False,
            "full_depth_projection_corridor_validated": False,
            "joint_capacity_validated": False,
            "carrier_load_path_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    REFERENCE_CSV.parent.mkdir(parents=True, exist_ok=True)
    with REFERENCE_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(reference_sites[0].keys()) if reference_sites else [])
        if reference_sites:
            writer.writeheader()
            writer.writerows(reference_sites)
    print(json.dumps({
        "status": report["status"],
        "reference_candidate_centres": len(reference_sites),
        "counts": report["counts"],
        "aggregate_scenarios": aggregate_rows,
    }, indent=2))


if __name__ == "__main__":
    main()
