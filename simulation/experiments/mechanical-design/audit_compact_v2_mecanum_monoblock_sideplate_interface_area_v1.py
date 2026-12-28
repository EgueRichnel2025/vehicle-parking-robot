#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure geometric face-area available at each external-spider/side-plate interface.

This is a planar-area census only. It does not compute true polygon overlap,
joint capacity, fastener placement, or structural adequacy.
"""
from __future__ import annotations

import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_sideplate_interface_area_v1.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
PLANE_TOLERANCE_MM = 1e-4


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def face_area_at_local_y(obj, plane_y_mm: float, tolerance_mm: float) -> tuple[float, int, float]:
    area_mm2 = 0.0
    face_count = 0
    max_deviation_mm = 0.0
    for polygon in obj.data.polygons:
        ys = [float(obj.data.vertices[index].co.y) * 1000.0 for index in polygon.vertices]
        deviation = max(abs(value - plane_y_mm) for value in ys)
        if deviation <= tolerance_mm:
            area_mm2 += float(polygon.area) * 1e6
            face_count += 1
            max_deviation_mm = max(max_deviation_mm, deviation)
    return area_mm2, face_count, max_deviation_mm


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError(f"Expected 16 monoblocks and 16 plates; got {len(monoblocks)} and {len(plates)}")

    plate_by_key = {identity(obj): obj for obj in plates}
    rows = []
    for monoblock in sorted(monoblocks, key=lambda obj: obj.name):
        key = identity(monoblock)
        plate = plate_by_key.get(key)
        if plate is None:
            raise RuntimeError(f"No matching side plate for {monoblock.name}")
        side = key[2]
        monoblock_y = [float(vertex.co.y) * 1000.0 for vertex in monoblock.data.vertices]
        plate_y = [float(vertex.co.y) * 1000.0 for vertex in plate.data.vertices]
        monoblock_plane = max(monoblock_y) if side == "LEFT" else min(monoblock_y)
        plate_plane = min(plate_y) if side == "LEFT" else max(plate_y)
        plane_delta = abs(monoblock_plane - plate_plane)
        plane = 0.5 * (monoblock_plane + plate_plane)
        monoblock_area, monoblock_faces, monoblock_error = face_area_at_local_y(monoblock, plane, PLANE_TOLERANCE_MM)
        plate_area, plate_faces, plate_error = face_area_at_local_y(plate, plane, PLANE_TOLERANCE_MM)
        rows.append({
            "monoblock": monoblock.name,
            "side_plate": plate.name,
            "face_side": side,
            "monoblock_contact_plane_local_y_mm": monoblock_plane,
            "side_plate_contact_plane_local_y_mm": plate_plane,
            "contact_plane_deviation_mm": plane_delta,
            "monoblock_planar_face_area_mm2": monoblock_area,
            "side_plate_planar_face_area_mm2": plate_area,
            "monoblock_planar_face_count": monoblock_faces,
            "side_plate_planar_face_count": plate_faces,
            "monoblock_face_plane_error_mm": monoblock_error,
            "side_plate_face_plane_error_mm": plate_error,
            "planar_area_ratio_not_overlap": monoblock_area / plate_area if plate_area else None,
        })

    area_values = [row["monoblock_planar_face_area_mm2"] for row in rows]
    plate_values = [row["side_plate_planar_face_area_mm2"] for row in rows]
    max_plane_deviation = max(row["contact_plane_deviation_mm"] for row in rows)
    min_monoblock_area = min(area_values)
    max_monoblock_area = max(area_values)
    uniform_area = max_monoblock_area - min_monoblock_area <= 1e-3
    plane_pass = max_plane_deviation <= PLANE_TOLERANCE_MM
    status = "INTERFACE_PLANAR_AREA_CENSUS_PASS_GEOMETRY_ONLY" if plane_pass and uniform_area else "INTERFACE_PLANAR_AREA_CENSUS_REQUIRES_REVIEW"
    report = {
        "audit": "compact_v2_mecanum_monoblock_sideplate_interface_area_v1",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "method": "sum mesh polygon areas whose vertices lie on the paired local-Y contact plane",
        "tolerance_mm": PLANE_TOLERANCE_MM,
        "counts": {"monoblocks": len(monoblocks), "side_plates": len(plates), "paired_interfaces": len(rows)},
        "summary": {
            "maximum_contact_plane_deviation_mm": max_plane_deviation,
            "minimum_monoblock_planar_face_area_mm2": min_monoblock_area,
            "maximum_monoblock_planar_face_area_mm2": max_monoblock_area,
            "minimum_side_plate_planar_face_area_mm2": min(plate_values),
            "maximum_side_plate_planar_face_area_mm2": max(plate_values),
            "monoblock_planar_face_area_uniform_across_interfaces": uniform_area,
        },
        "interfaces": rows,
        "interpretation": [
            "The reported planar areas are face-area censuses, not Boolean intersections or true load-bearing contact areas.",
            "The side-plate mesh includes axle openings and geometric proxy features; this audit does not subtract projected openings from the monoblock face area.",
            "No fastener coordinates, edge distances, clamp preload, welds, friction, bearing pressure, plate bending or joint capacity are evaluated.",
            "The monoblock radial overhang, tread clearance and thin inboard standoff warnings remain unresolved.",
        ],
        "authorizations": {
            "fastener_layout_selected": False,
            "joint_capacity_validated": False,
            "carrier_load_path_validated": False,
            "structural_release": False,
            "manufacturing_release_authorized": False,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": status, "counts": report["counts"], "summary": report["summary"]}, indent=2))
    if status != "INTERFACE_PLANAR_AREA_CENSUS_PASS_GEOMETRY_ONLY":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
