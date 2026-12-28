#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compute true projected planar overlap between monoblock and side-plate faces."""
from __future__ import annotations

import json
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_external_spider_monoblock_candidate_v1.blend"
REPORT = ROOT / "simulation/results/compact_v2_mecanum_monoblock_sideplate_projected_overlap_v1.json"
MONOBLOCK_PREFIX = "MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK |"
PLATE_PREFIX = "MECANUM_SIDE_PLATE |"
PLANE_TOLERANCE_MM = 1e-4
AREA_EPSILON_MM2 = 1e-10
COVERAGE_AREA_TOLERANCE_MM2 = 1e-5
COORD_EPSILON_MM = 1e-9


def identity(obj):
    return tuple(part.strip() for part in obj.name.split("|")[1:4])


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def signed_area(poly):
    return 0.5 * sum(
        poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
        for i in range(len(poly))
    )


def polygon_centroid(poly):
    cross_sum = 0.0
    x_sum = 0.0
    y_sum = 0.0
    for index, point in enumerate(poly):
        following = poly[(index + 1) % len(poly)]
        cross = point[0] * following[1] - following[0] * point[1]
        cross_sum += cross
        x_sum += (point[0] + following[0]) * cross
        y_sum += (point[1] + following[1]) * cross
    if abs(cross_sum) <= 1e-18:
        return (sum(point[0] for point in poly) / len(poly),
                sum(point[1] for point in poly) / len(poly))
    return (x_sum / (3.0 * cross_sum), y_sum / (3.0 * cross_sum))


def triangle_bbox(triangle):
    return (
        min(p[0] for p in triangle), min(p[1] for p in triangle),
        max(p[0] for p in triangle), max(p[1] for p in triangle),
    )


def bboxes_overlap(a, b):
    return not (a[2] < b[0] - COORD_EPSILON_MM or b[2] < a[0] - COORD_EPSILON_MM
                or a[3] < b[1] - COORD_EPSILON_MM or b[3] < a[1] - COORD_EPSILON_MM)


def line_intersection(p, q, a, b):
    direction = (q[0] - p[0], q[1] - p[1])
    edge = (b[0] - a[0], b[1] - a[1])
    denominator = cross2(direction, edge)
    if abs(denominator) <= 1e-18:
        return q
    offset = (a[0] - p[0], a[1] - p[1])
    t = cross2(offset, edge) / denominator
    return (p[0] + t * direction[0], p[1] + t * direction[1])


def clip_convex_polygon(subject, clip_triangle):
    output = list(subject)
    orientation = 1.0 if signed_area(clip_triangle) >= 0.0 else -1.0
    for index, a in enumerate(clip_triangle):
        b = clip_triangle[(index + 1) % 3]
        input_poly = output
        output = []
        if not input_poly:
            break
        previous = input_poly[-1]
        previous_inside = orientation * cross2((b[0] - a[0], b[1] - a[1]),
                                                (previous[0] - a[0], previous[1] - a[1])) >= -COORD_EPSILON_MM
        for current in input_poly:
            current_inside = orientation * cross2((b[0] - a[0], b[1] - a[1]),
                                                    (current[0] - a[0], current[1] - a[1])) >= -COORD_EPSILON_MM
            if current_inside:
                if not previous_inside:
                    output.append(line_intersection(previous, current, a, b))
                output.append(current)
            elif previous_inside:
                output.append(line_intersection(previous, current, a, b))
            previous = current
            previous_inside = current_inside
    return output


def planar_triangles(obj, plane_y_mm):
    triangles = []
    for polygon in obj.data.polygons:
        vertices = [obj.data.vertices[index].co for index in polygon.vertices]
        ys = [float(vertex.y) * 1000.0 for vertex in vertices]
        if max(abs(value - plane_y_mm) for value in ys) > PLANE_TOLERANCE_MM:
            continue
        contour = [Vector((float(vertex.x) * 1000.0, float(vertex.z) * 1000.0, 0.0)) for vertex in vertices]
        for tri in tessellate_polygon([contour]):
            triangle = tuple((float(point.x), float(point.y)) for point in (contour[index] for index in tri))
            area = abs(signed_area(triangle))
            if area > AREA_EPSILON_MM2:
                triangles.append({"points": triangle, "bbox": triangle_bbox(triangle), "area": area})
    return triangles


def overlap_area(first, second):
    candidate_pairs = 0
    intersections = 0
    area = 0.0
    empty_envelope = [float("inf"), float("inf"), float("-inf"), float("-inf")]
    coverage = {"fully_backed_triangles": 0, "partially_backed_triangles": 0,
                "unbacked_triangles": 0, "unbacked_area_mm2": 0.0,
                "fully_unbacked_area_mm2": 0.0, "partially_unbacked_area_mm2": 0.0,
                "unbacked_first_moment_x_mm3": 0.0, "unbacked_first_moment_z_mm3": 0.0,
                "fully_unbacked_envelope_xz_mm": list(empty_envelope),
                "partially_backed_envelope_xz_mm": list(empty_envelope)}
    for a in first:
        triangle_covered = 0.0
        covered_moment_x = 0.0
        covered_moment_z = 0.0
        original_centroid = (sum(point[0] for point in a["points"]) / 3.0,
                             sum(point[1] for point in a["points"]) / 3.0)
        for b in second:
            if not bboxes_overlap(a["bbox"], b["bbox"]):
                continue
            candidate_pairs += 1
            clipped = clip_convex_polygon(list(a["points"]), b["points"])
            if len(clipped) >= 3:
                intersection_area = abs(signed_area(clipped))
                if intersection_area > AREA_EPSILON_MM2:
                    area += intersection_area
                    triangle_covered += intersection_area
                    intersection_centroid = polygon_centroid(clipped)
                    covered_moment_x += intersection_centroid[0] * intersection_area
                    covered_moment_z += intersection_centroid[1] * intersection_area
                    intersections += 1
        remainder = max(0.0, a["area"] - triangle_covered)
        coverage["unbacked_area_mm2"] += remainder
        coverage["unbacked_first_moment_x_mm3"] += original_centroid[0] * a["area"] - covered_moment_x
        coverage["unbacked_first_moment_z_mm3"] += original_centroid[1] * a["area"] - covered_moment_z
        if triangle_covered <= AREA_EPSILON_MM2:
            coverage["unbacked_triangles"] += 1
            coverage["fully_unbacked_area_mm2"] += a["area"]
            envelope = coverage["fully_unbacked_envelope_xz_mm"]
        elif remainder <= COVERAGE_AREA_TOLERANCE_MM2:
            coverage["fully_backed_triangles"] += 1
            continue
        else:
            coverage["partially_backed_triangles"] += 1
            coverage["partially_unbacked_area_mm2"] += remainder
            envelope = coverage["partially_backed_envelope_xz_mm"]
        box = a["bbox"]
        envelope[0] = min(envelope[0], box[0])
        envelope[1] = min(envelope[1], box[1])
        envelope[2] = max(envelope[2], box[2])
        envelope[3] = max(envelope[3], box[3])
    return area, candidate_pairs, intersections, coverage


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    monoblocks = [obj for obj in meshes if obj.name.startswith(MONOBLOCK_PREFIX)]
    plates = [obj for obj in meshes if obj.name.startswith(PLATE_PREFIX)]
    if len(monoblocks) != 16 or len(plates) != 16:
        raise RuntimeError(f"Expected 16 monoblocks and plates; got {len(monoblocks)}, {len(plates)}")
    plate_by_key = {identity(obj): obj for obj in plates}
    rows = []
    for monoblock in sorted(monoblocks, key=lambda obj: obj.name):
        plate = plate_by_key.get(identity(monoblock))
        if plate is None:
            raise RuntimeError(f"Missing paired side plate for {monoblock.name}")
        side = identity(monoblock)[2]
        mono_y = [float(v.co.y) * 1000.0 for v in monoblock.data.vertices]
        plate_y = [float(v.co.y) * 1000.0 for v in plate.data.vertices]
        mono_plane = max(mono_y) if side == "LEFT" else min(mono_y)
        plate_plane = min(plate_y) if side == "LEFT" else max(plate_y)
        plane_deviation = abs(mono_plane - plate_plane)
        plane = 0.5 * (mono_plane + plate_plane)
        mono_triangles = planar_triangles(monoblock, plane)
        plate_triangles = planar_triangles(plate, plane)
        area, candidates, intersections, coverage = overlap_area(mono_triangles, plate_triangles)
        mono_area = sum(item["area"] for item in mono_triangles)
        plate_area = sum(item["area"] for item in plate_triangles)
        rows.append({
            "monoblock": monoblock.name,
            "side_plate": plate.name,
            "face_side": side,
            "contact_plane_deviation_mm": plane_deviation,
            "monoblock_planar_area_mm2": mono_area,
            "side_plate_planar_area_mm2": plate_area,
            "projected_overlap_area_mm2": area,
            "overlap_fraction_of_monoblock_face": area / mono_area if mono_area else None,
            "overlap_fraction_of_side_plate_face": area / plate_area if plate_area else None,
            "monoblock_triangle_count": len(mono_triangles),
            "side_plate_triangle_count": len(plate_triangles),
            "triangle_bbox_candidate_pairs": candidates,
            "positive_triangle_intersection_pairs": intersections,
            "fully_backed_monoblock_triangles": coverage["fully_backed_triangles"],
            "partially_backed_monoblock_triangles": coverage["partially_backed_triangles"],
            "unbacked_monoblock_triangles": coverage["unbacked_triangles"],
            "unbacked_monoblock_area_mm2": coverage["unbacked_area_mm2"],
            "unbacked_area_centroid_local_xz_mm": {
                "x": coverage["unbacked_first_moment_x_mm3"] / coverage["unbacked_area_mm2"] if coverage["unbacked_area_mm2"] else None,
                "z": coverage["unbacked_first_moment_z_mm3"] / coverage["unbacked_area_mm2"] if coverage["unbacked_area_mm2"] else None,
            },
            "fully_unbacked_monoblock_area_mm2": coverage["fully_unbacked_area_mm2"],
            "partially_unbacked_monoblock_area_mm2": coverage["partially_unbacked_area_mm2"],
            "fully_unbacked_facet_envelope_local_xz_mm": {
                "min_x": coverage["fully_unbacked_envelope_xz_mm"][0],
                "min_z": coverage["fully_unbacked_envelope_xz_mm"][1],
                "max_x": coverage["fully_unbacked_envelope_xz_mm"][2],
                "max_z": coverage["fully_unbacked_envelope_xz_mm"][3],
            },
            "partially_backed_facet_envelope_local_xz_mm": {
                "min_x": coverage["partially_backed_envelope_xz_mm"][0],
                "min_z": coverage["partially_backed_envelope_xz_mm"][1],
                "max_x": coverage["partially_backed_envelope_xz_mm"][2],
                "max_z": coverage["partially_backed_envelope_xz_mm"][3],
            },
        })

    overlap_values = [row["projected_overlap_area_mm2"] for row in rows]
    max_plane_deviation = max(row["contact_plane_deviation_mm"] for row in rows)
    status = "PROJECTED_INTERFACE_OVERLAP_PASS_GEOMETRY_ONLY" if max_plane_deviation <= PLANE_TOLERANCE_MM and min(overlap_values) > 0.0 else "PROJECTED_INTERFACE_OVERLAP_REQUIRES_REVIEW"
    report = {
        "audit": "compact_v2_mecanum_monoblock_sideplate_projected_overlap_v1",
        "status": status,
        "source_scene": str(SCENE.relative_to(ROOT)),
        "method": "local-XZ triangle tessellation and pairwise convex triangle clipping on the coincident local-Y interface plane",
        "plane_tolerance_mm": PLANE_TOLERANCE_MM,
        "coordinate_epsilon_mm": COORD_EPSILON_MM,
        "coverage_area_tolerance_mm2": COVERAGE_AREA_TOLERANCE_MM2,
        "counts": {"monoblocks": len(monoblocks), "side_plates": len(plates), "paired_interfaces": len(rows)},
        "summary": {
            "maximum_contact_plane_deviation_mm": max_plane_deviation,
            "minimum_projected_overlap_area_mm2": min(overlap_values),
            "maximum_projected_overlap_area_mm2": max(overlap_values),
            "mean_projected_overlap_area_mm2": sum(overlap_values) / len(overlap_values),
            "minimum_overlap_fraction_of_monoblock_face": min(row["overlap_fraction_of_monoblock_face"] for row in rows),
            "maximum_overlap_fraction_of_monoblock_face": max(row["overlap_fraction_of_monoblock_face"] for row in rows),
            "minimum_unbacked_monoblock_area_mm2": min(row["unbacked_monoblock_area_mm2"] for row in rows),
            "maximum_unbacked_monoblock_area_mm2": max(row["unbacked_monoblock_area_mm2"] for row in rows),
            "total_unbacked_monoblock_triangles": sum(row["unbacked_monoblock_triangles"] for row in rows),
            "total_partially_backed_monoblock_triangles": sum(row["partially_backed_monoblock_triangles"] for row in rows),
        },
        "interfaces": rows,
        "limitations": [
            "This is projected geometric face overlap only; it does not establish pressure distribution, flatness, friction or actual loaded contact.",
            "The plate openings are excluded where no plate face triangles exist, but mesh tessellation and geometric proxy fidelity still bound the result.",
            "No fastener locations, edge distances, tool access, preload, welds, material, stress, fatigue or joint capacity are evaluated.",
            "The monoblock radial overhang, tread margin and thin inboard standoff remain unresolved.",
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
    if status != "PROJECTED_INTERFACE_OVERLAP_PASS_GEOMETRY_ONLY":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
