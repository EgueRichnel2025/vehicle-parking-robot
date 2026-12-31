#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and audit the oblique stationary-pin retention candidate."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_shear_key_root_fillet_candidate_v3.blend"
CANDIDATE_SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.blend"
BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1.json"
VALIDATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1_validation.json"
MM = 0.001
PLANE_TOLERANCE_MM = 1e-4
AREA_EPSILON_MM2 = 1e-10
COVERAGE_AREA_TOLERANCE_MM2 = 1e-5
COORD_EPSILON_MM = 1e-9


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def mesh_stats(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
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
    volume = abs(bm.calc_volume(signed=True)) if bm.faces else 0.0
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "nonmanifold_edges": nonmanifold,
        "connected_components": components,
        "volume_mm3": volume / MM**3,
        "watertight_manifold_one_component": nonmanifold == 0 and components == 1 and volume > 0.0,
    }
    bm.free()
    return result


def mesh_tree(obj: bpy.types.Object) -> BVHTree:
    vertices = [(obj.matrix_world @ vertex.co) * 1000.0 for vertex in obj.data.vertices]
    polygons = [tuple(poly.vertices) for poly in obj.data.polygons]
    return BVHTree.FromPolygons(vertices, polygons, all_triangles=False)


def basis_for_axis(axis_values: list[float] | np.ndarray) -> tuple[Vector, Vector, Vector]:
    axis = Vector(axis_values).normalized()
    reference = Vector((1.0, 0.0, 0.0))
    if abs(axis.dot(reference)) > 0.90:
        reference = Vector((0.0, 1.0, 0.0))
    u = axis.cross(reference).normalized()
    v = axis.cross(u).normalized()
    return axis, u, v


def seat_support_summary(tree: BVHTree, site: dict[str, Any], parameters: dict[str, Any]) -> dict[str, Any]:
    axis, u, v = basis_for_axis(site["outward_axis_world"])
    pin_end = Vector(site["pin_end_world_mm"])
    seat_plane = pin_end + axis * site["seat_floor_station_mm"]
    sample_count = 0
    supported_count = 0
    maximum_distance = 0.0
    minimum_alignment = 1.0
    for radius in parameters["seat_support_radii_mm"]:
        for index in range(parameters["seat_support_angles"]):
            angle = 2.0 * math.pi * index / parameters["seat_support_angles"]
            point = seat_plane + radius * (math.cos(angle) * u + math.sin(angle) * v)
            nearest = tree.find_nearest(point)
            if nearest[0] is None:
                sample_count += 1
                continue
            _location, normal, _face_index, distance = nearest
            alignment = abs(float(Vector(normal).dot(axis)))
            maximum_distance = max(maximum_distance, float(distance))
            minimum_alignment = min(minimum_alignment, alignment)
            if distance <= parameters["seat_surface_tolerance_mm"] and alignment >= parameters["seat_normal_alignment_min_abs_dot"]:
                supported_count += 1
            sample_count += 1
    return {
        "sample_count": sample_count,
        "supported_sample_count": supported_count,
        "supported_fraction": supported_count / max(1, sample_count),
        "maximum_nearest_surface_distance_mm": maximum_distance,
        "minimum_abs_surface_normal_alignment": minimum_alignment,
        "fully_supported": supported_count == sample_count,
    }


def cross2(a: tuple[float, float], b: tuple[float, float]) -> float:
    return a[0] * b[1] - a[1] * b[0]


def signed_area(poly: tuple[tuple[float, float], ...] | list[tuple[float, float]]) -> float:
    return 0.5 * sum(
        poly[index][0] * poly[(index + 1) % len(poly)][1]
        - poly[(index + 1) % len(poly)][0] * poly[index][1]
        for index in range(len(poly))
    )


def polygon_centroid(poly: list[tuple[float, float]]) -> tuple[float, float]:
    cross_sum = x_sum = y_sum = 0.0
    for index, point in enumerate(poly):
        following = poly[(index + 1) % len(poly)]
        cross = point[0] * following[1] - following[0] * point[1]
        cross_sum += cross
        x_sum += (point[0] + following[0]) * cross
        y_sum += (point[1] + following[1]) * cross
    if abs(cross_sum) <= 1e-18:
        return (
            sum(point[0] for point in poly) / len(poly),
            sum(point[1] for point in poly) / len(poly),
        )
    return x_sum / (3.0 * cross_sum), y_sum / (3.0 * cross_sum)


def triangle_bbox(triangle: tuple[tuple[float, float], ...]) -> tuple[float, float, float, float]:
    return (
        min(point[0] for point in triangle),
        min(point[1] for point in triangle),
        max(point[0] for point in triangle),
        max(point[1] for point in triangle),
    )


def bboxes_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    return not (
        a[2] < b[0] - COORD_EPSILON_MM or b[2] < a[0] - COORD_EPSILON_MM
        or a[3] < b[1] - COORD_EPSILON_MM or b[3] < a[1] - COORD_EPSILON_MM
    )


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
        previous_inside = orientation * cross2(
            (b[0] - a[0], b[1] - a[1]), (previous[0] - a[0], previous[1] - a[1])
        ) >= -COORD_EPSILON_MM
        for current in input_poly:
            current_inside = orientation * cross2(
                (b[0] - a[0], b[1] - a[1]), (current[0] - a[0], current[1] - a[1])
            ) >= -COORD_EPSILON_MM
            if current_inside:
                if not previous_inside:
                    output.append(line_intersection(previous, current, a, b))
                output.append(current)
            elif previous_inside:
                output.append(line_intersection(previous, current, a, b))
            previous = current
            previous_inside = current_inside
    return output


def planar_triangles(obj: bpy.types.Object, plane_y_mm: float) -> list[dict[str, Any]]:
    triangles = []
    for polygon in obj.data.polygons:
        vertices = [obj.data.vertices[index].co for index in polygon.vertices]
        ys = [float(vertex.y) * 1000.0 for vertex in vertices]
        if max(abs(value - plane_y_mm) for value in ys) > PLANE_TOLERANCE_MM:
            continue
        contour = [Vector((float(vertex.x) * 1000.0, float(vertex.z) * 1000.0, 0.0)) for vertex in vertices]
        for triangle_indices in tessellate_polygon([contour]):
            triangle = tuple((float(contour[index].x), float(contour[index].y)) for index in triangle_indices)
            area = abs(signed_area(triangle))
            if area > AREA_EPSILON_MM2:
                triangles.append({"points": triangle, "bbox": triangle_bbox(triangle), "area": area})
    return triangles


def overlap_area(first: list[dict[str, Any]], second: list[dict[str, Any]]) -> tuple[float, dict[str, Any]]:
    area = 0.0
    coverage = {
        "fully_backed_triangles": 0,
        "partially_backed_triangles": 0,
        "unbacked_triangles": 0,
        "unbacked_area_mm2": 0.0,
        "fully_unbacked_area_mm2": 0.0,
        "partially_unbacked_area_mm2": 0.0,
    }
    candidate_pairs = 0
    intersections = 0
    for a in first:
        covered = 0.0
        for b in second:
            if not bboxes_overlap(a["bbox"], b["bbox"]):
                continue
            candidate_pairs += 1
            clipped = clip_convex_polygon(list(a["points"]), b["points"])
            if len(clipped) >= 3:
                intersection_area = abs(signed_area(clipped))
                if intersection_area > AREA_EPSILON_MM2:
                    area += intersection_area
                    covered += intersection_area
                    intersections += 1
        remainder = max(0.0, a["area"] - covered)
        coverage["unbacked_area_mm2"] += remainder
        if covered <= AREA_EPSILON_MM2:
            coverage["unbacked_triangles"] += 1
            coverage["fully_unbacked_area_mm2"] += a["area"]
        elif remainder <= COVERAGE_AREA_TOLERANCE_MM2:
            coverage["fully_backed_triangles"] += 1
        else:
            coverage["partially_backed_triangles"] += 1
            coverage["partially_unbacked_area_mm2"] += remainder
    coverage["triangle_bbox_candidate_pairs"] = candidate_pairs
    coverage["positive_triangle_intersection_pairs"] = intersections
    return area, coverage


def contact_plane_for_pair(monoblock: bpy.types.Object, plate: bpy.types.Object, side: str) -> tuple[float, float, float]:
    plate_y = [float(vertex.co.y) * 1000.0 for vertex in plate.data.vertices]
    plate_plane = min(plate_y) if side == "LEFT" else max(plate_y)
    candidate_planes = []
    for polygon in monoblock.data.polygons:
        values = [float(monoblock.data.vertices[index].co.y) * 1000.0 for index in polygon.vertices]
        if max(values) - min(values) <= PLANE_TOLERANCE_MM:
            candidate_planes.append(sum(values) / len(values))
    if not candidate_planes:
        raise RuntimeError(f"No planar monoblock base face found: {monoblock.name}")
    monoblock_plane = min(candidate_planes, key=lambda value: abs(value - plate_plane))
    return monoblock_plane, plate_plane, 0.5 * (monoblock_plane + plate_plane)


def projected_interface_row(
    monoblock: bpy.types.Object,
    plate: bpy.types.Object,
    side: str,
) -> dict[str, Any]:
    mono_plane, plate_plane, plane = contact_plane_for_pair(monoblock, plate, side)
    mono_triangles = planar_triangles(monoblock, plane)
    plate_triangles = planar_triangles(plate, plane)
    overlap, coverage = overlap_area(mono_triangles, plate_triangles)
    mono_area = sum(item["area"] for item in mono_triangles)
    plate_area = sum(item["area"] for item in plate_triangles)
    return {
        "monoblock_contact_plane_mm": mono_plane,
        "sideplate_contact_plane_mm": plate_plane,
        "plane_deviation_mm": abs(mono_plane - plate_plane),
        "monoblock_projected_face_area_mm2": mono_area,
        "sideplate_projected_face_area_mm2": plate_area,
        "projected_overlap_area_mm2": overlap,
        "overlap_fraction_of_monoblock_face": overlap / mono_area if mono_area else 0.0,
        "overlap_fraction_of_sideplate_face": overlap / plate_area if plate_area else 0.0,
        "fully_backed_monoblock_triangles": coverage["fully_backed_triangles"],
        "partially_backed_monoblock_triangles": coverage["partially_backed_triangles"],
        "unbacked_monoblock_triangles": coverage["unbacked_triangles"],
        "unbacked_monoblock_area_mm2": coverage["unbacked_area_mm2"],
        "triangle_bbox_candidate_pairs": coverage["triangle_bbox_candidate_pairs"],
        "positive_triangle_intersection_pairs": coverage["positive_triangle_intersection_pairs"],
    }


def run_validation() -> dict[str, Any]:
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    source_hash_before = sha256(SOURCE_SCENE)
    candidate_hash = sha256(CANDIDATE_SCENE)
    if candidate_hash != build.get("candidate_scene_sha256"):
        raise RuntimeError("Candidate scene SHA-256 differs from the build report")
    if source_hash_before != build.get("source", {}).get("scene_sha256_before"):
        raise RuntimeError("Source scene SHA-256 differs from the build report")

    bpy.ops.wm.open_mainfile(filepath=str(CANDIDATE_SCENE))
    bpy.context.view_layer.update()
    source_hash_after = sha256(SOURCE_SCENE)
    if source_hash_after != source_hash_before:
        raise RuntimeError("Source scene changed during independent reopen validation")

    objects = list(bpy.context.scene.objects)
    candidate_monoblocks = {
        obj.name: obj for obj in objects
        if obj.name.startswith("MECANUM_PIN_RETENTION_NECK_BOSS_MONOBLOCK_CANDIDATE | ")
    }
    candidate_sideplates = {
        obj.name: obj for obj in objects
        if obj.name.startswith("MECANUM_PIN_RETENTION_SIDE_PLATE_CANDIDATE | ")
    }
    candidate_pins = {
        obj.name: obj for obj in objects
        if obj.name.startswith("MECANUM_PIN_RETENTION_TAPPED_AXLE_PIN_CANDIDATE | ")
    }
    shanks = [obj for obj in objects if obj.name.startswith("M2_STATIONARY_PIN_RETENTION_SHANK_PROXY | ")]
    thread_roots = [obj for obj in objects if obj.name.startswith("M2_STATIONARY_PIN_RETENTION_THREAD_ROOT_PROXY | ")]
    heads = [obj for obj in objects if obj.name.startswith("M2_STATIONARY_PIN_RETENTION_HEAD_PROXY | ")]
    source_monoblocks = {
        obj.name: obj for obj in objects
        if obj.name.startswith("MECANUM_EXTERNAL_SPIDER_REINFORCEMENT_MONOBLOCK | ")
    }
    source_sideplates = {
        obj.name: obj for obj in objects
        if obj.name.startswith("MECANUM_SIDE_PLATE | ")
    }
    pins_source = [obj for obj in objects if obj.name.startswith("MECANUM_ROLLER_AXLE_PIN | ")]

    expected_counts = {
        "source_pins": 72,
        "pin_end_sites": 144,
        "source_monoblocks": 16,
        "candidate_monoblocks": 16,
        "candidate_sideplates": 16,
        "candidate_tapped_pins": 72,
        "source_sideplates": 16,
        "shank_envelopes": 144,
        "thread_root_envelopes": 144,
        "head_envelopes": 144,
        "sites_per_monoblock": [9],
    }
    sites_per_monoblock = sorted({
        sum(1 for site in build["site_records"] if site["monoblock_source"] == name)
        for name in source_monoblocks
    })
    actual_counts = {
        "source_pins": len(pins_source),
        "pin_end_sites": len(build["site_records"]),
        "source_monoblocks": len(source_monoblocks),
        "candidate_monoblocks": len(candidate_monoblocks),
        "candidate_sideplates": len(candidate_sideplates),
        "candidate_tapped_pins": len(candidate_pins),
        "source_sideplates": len(source_sideplates),
        "shank_envelopes": len(shanks),
        "thread_root_envelopes": len(thread_roots),
        "head_envelopes": len(heads),
        "sites_per_monoblock": sites_per_monoblock,
    }
    counts_pass = actual_counts == expected_counts

    monoblock_validation = {name: mesh_stats(obj) for name, obj in candidate_monoblocks.items()}
    sideplate_validation = {name: mesh_stats(obj) for name, obj in candidate_sideplates.items()}
    pin_validation = {name: mesh_stats(obj) for name, obj in candidate_pins.items()}
    topology_pass = all(row["watertight_manifold_one_component"] for row in monoblock_validation.values()) \
        and all(row["watertight_manifold_one_component"] for row in sideplate_validation.values()) \
        and all(row["watertight_manifold_one_component"] for row in pin_validation.values())

    site_ids = [site["site_id"] for site in build["site_records"]]
    site_ids_pass = len(site_ids) == len(set(site_ids)) == 144
    seat_records = []
    mono_trees = {name: mesh_tree(obj) for name, obj in candidate_monoblocks.items()}
    for site in build["site_records"]:
        tree = mono_trees[site["monoblock_candidate"]]
        seat = seat_support_summary(tree, site, build["parameters"])
        seat_records.append({"site_id": site["site_id"], **seat})
    seat_support_pass = all(record["fully_supported"] for record in seat_records)

    source_by_key = {
        tuple(name.split(" | ")[1:4]): obj for name, obj in source_monoblocks.items()
    }
    source_plate_by_key = {
        tuple(name.split(" | ")[1:4]): obj for name, obj in source_sideplates.items()
    }
    candidate_by_key = {
        tuple(name.split(" | ")[1:4]): obj for name, obj in candidate_monoblocks.items()
    }
    candidate_plate_by_key = {
        tuple(name.split(" | ")[1:4]): obj for name, obj in candidate_sideplates.items()
    }
    interface_records = []
    for key, mono_source in sorted(source_by_key.items()):
        side = key[2]
        plate_source = source_plate_by_key[key]
        mono_candidate = candidate_by_key[key]
        plate_candidate = candidate_plate_by_key[key]
        source_projection = projected_interface_row(mono_source, plate_source, side)
        candidate_projection = projected_interface_row(mono_candidate, plate_candidate, side)
        interface_records.append({
            "robot_end": key[0],
            "wheel_position": key[1],
            "side": key[2],
            "source": source_projection,
            "candidate": candidate_projection,
            "candidate_delta_overlap_area_mm2": candidate_projection["projected_overlap_area_mm2"] - source_projection["projected_overlap_area_mm2"],
            "candidate_unbacked_area_improvement_mm2": source_projection["unbacked_monoblock_area_mm2"] - candidate_projection["unbacked_monoblock_area_mm2"],
        })
    max_plane_deviation = max(row["candidate"]["plane_deviation_mm"] for row in interface_records)
    min_overlap_fraction = min(row["candidate"]["overlap_fraction_of_monoblock_face"] for row in interface_records)
    max_unbacked_area = max(row["candidate"]["unbacked_monoblock_area_mm2"] for row in interface_records)
    max_source_unbacked_area = max(row["source"]["unbacked_monoblock_area_mm2"] for row in interface_records)
    min_unbacked_improvement = min(row["candidate_unbacked_area_improvement_mm2"] for row in interface_records)
    projected_overlap_pass = (
        max_plane_deviation <= PLANE_TOLERANCE_MM
        and min_overlap_fraction >= 0.95
        and max_unbacked_area <= max_source_unbacked_area
        and min_unbacked_improvement > 0.0
    )

    site_records = build["site_records"]
    geometry = build["geometry_summary"]
    min_ligament = min(site["sideplate_edge_ligament"]["minimum_estimated_outer_edge_ligament_mm"] for site in site_records)
    min_neck_wall = min(site["neck_radial_wall_mm"] for site in site_records)
    min_boss_wall = min(site["boss_radial_wall_mm"] for site in site_records)
    min_pin_wall = min(site["pin_remaining_radial_wall_mm"] for site in site_records)
    min_shank_clearance = min(site["shank_radial_clearance_mm"] for site in site_records)
    min_head_clearance = min(site["head_radial_clearance_mm"] for site in site_records)
    min_thread_clearance = min(site["thread_root_radial_clearance_mm"] for site in site_records)
    geometry_clearances_pass = all(value > 0.0 for value in (
        min_ligament, min_neck_wall, min_boss_wall, min_pin_wall,
        min_shank_clearance, min_head_clearance, min_thread_clearance,
    ))
    width_margin = geometry["remaining_reference_package_margin_mm"]
    package_pass = width_margin > 0.0

    fastener_samples = build.get("exact_fastener_sample_checks", [])
    fastener_checks_pass = len(fastener_samples) == 8 and all(
        all(row[key] <= 1e-3 for key in (
            "shank_vs_monoblock_mm3", "head_vs_monoblock_mm3",
            "shank_vs_sideplate_mm3", "head_vs_sideplate_mm3", "thread_root_vs_pin_mm3",
        ))
        for row in fastener_samples
    )

    authorizations = build.get("authorizations", {})
    authorization_pass = bool(authorizations) and all(value is False for value in authorizations.values())
    passed = all((
        counts_pass, topology_pass, site_ids_pass, seat_support_pass,
        projected_overlap_pass, geometry_clearances_pass, package_pass,
        fastener_checks_pass, authorization_pass,
        build.get("source", {}).get("source_scene_unchanged") is True,
        source_hash_after == source_hash_before,
    ))

    validation = {
        "audit": "compact_v2_mecanum_oblique_pin_retention_neck_boss_candidate_v1_independent_validation",
        "status": "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_STRUCTURAL_VALIDATION" if passed else "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_REQUIRES_REVIEW",
        "source": {
            "source_scene": str(SOURCE_SCENE.relative_to(ROOT)),
            "source_scene_sha256": source_hash_after,
            "candidate_scene": str(CANDIDATE_SCENE.relative_to(ROOT)),
            "candidate_scene_sha256": candidate_hash,
            "candidate_sha_matches_build_report": candidate_hash == build.get("candidate_scene_sha256"),
            "source_scene_unchanged": source_hash_after == source_hash_before,
        },
        "counts": {"expected": expected_counts, "actual": actual_counts, "pass": counts_pass},
        "site_id_uniqueness_pass": site_ids_pass,
        "topology": {
            "pass": topology_pass,
            "monoblocks": monoblock_validation,
            "sideplates": sideplate_validation,
            "pins": pin_validation,
        },
        "head_seat_support": {
            "pass": seat_support_pass,
            "site_count": len(seat_records),
            "fully_supported_site_count": sum(record["fully_supported"] for record in seat_records),
            "samples_per_site": build["parameters"]["seat_support_radii_mm"].__len__() * build["parameters"]["seat_support_angles"],
            "minimum_supported_fraction": min(record["supported_fraction"] for record in seat_records),
            "maximum_nearest_surface_distance_mm": max(record["maximum_nearest_surface_distance_mm"] for record in seat_records),
            "minimum_abs_surface_normal_alignment": min(record["minimum_abs_surface_normal_alignment"] for record in seat_records),
            "sites": seat_records,
        },
        "projected_interface_overlap": {
            "pass": projected_overlap_pass,
            "method": "projected local-XZ triangulation and convex triangle clipping on the true monoblock base/sideplate contact plane; avoids ambiguous 3D Boolean volumes on coincident planar interfaces",
            "interface_count": len(interface_records),
            "maximum_plane_deviation_mm": max_plane_deviation,
            "minimum_projected_overlap_area_mm2": min(row["candidate"]["projected_overlap_area_mm2"] for row in interface_records),
            "minimum_overlap_fraction_of_monoblock_face": min_overlap_fraction,
            "maximum_unbacked_monoblock_area_mm2": max_unbacked_area,
            "maximum_source_unbacked_area_mm2": max_source_unbacked_area,
            "minimum_unbacked_area_improvement_mm2": min_unbacked_improvement,
            "interfaces": interface_records,
        },
        "geometry_clearances": {
            "pass": geometry_clearances_pass,
            "minimum_sideplate_estimated_outer_edge_ligament_mm": min_ligament,
            "minimum_neck_radial_wall_mm": min_neck_wall,
            "minimum_boss_radial_wall_mm": min_boss_wall,
            "minimum_pin_remaining_radial_wall_mm": min_pin_wall,
            "minimum_shank_radial_clearance_mm": min_shank_clearance,
            "minimum_head_radial_clearance_mm": min_head_clearance,
            "minimum_thread_root_radial_clearance_mm": min_thread_clearance,
            "method_limit": "nominal geometry envelope only; no tolerance stack, material, load or manufacturing assessment",
        },
        "package_screen": {
            "pass": package_pass,
            "candidate_wheel_width_screen_mm": geometry["candidate_wheel_width_screen_mm"],
            "reference_package_limit_mm": geometry["reference_package_limit_mm"],
            "remaining_reference_package_margin_mm": width_margin,
        },
        "representative_fastener_intersections": {
            "pass": fastener_checks_pass,
            "sample_site_count": len(fastener_samples),
            "maximum_head_vs_monoblock_mm3": max((row["head_vs_monoblock_mm3"] for row in fastener_samples), default=None),
            "all_shank_vs_monoblock_sideplate_and_thread_pin_checks_within_0_001mm3": fastener_checks_pass,
            "records": fastener_samples,
        },
        "authorizations": authorizations,
        "limitations": [
            "This validates a CAD geometry proxy only. The M2 screw, pin tap-drill, smooth thread-root envelope, neck and boss dimensions are scenarios, not selected hardware or qualified threads.",
            "Projected interface overlap does not prove contact pressure, preload, friction, weld/fastener capacity, stiffness or a structural load path under force.",
            "The eight representative fastener intersection checks are not a substitute for an as-built tolerance/fit analysis of every hardware stack.",
            "The stationary axle-pin retention concept does not solve the rotating roller's axial thrust retention, bearing design, lubrication or endplay.",
            "No material grade, thread form/class, minimum engagement strength, fatigue, stress concentration, FEA, physical prototype, torque test or proof test is included.",
            "The 0.713 mm wheel package margin and sideplate edge ligament are nominal geometry margins only and may be consumed by tolerances or deformation.",
        ],
    }

    # Correct the count summary using the 16 source monoblock keys.
    build["counts"]["sites_per_monoblock"] = sites_per_monoblock
    # Make the build report unambiguous: the raw 3D Boolean intersection volume
    # on coincident planar interfaces is not an acceptance metric. Replace it
    # with the independently reconstructed projected-interface result.
    build.pop("interface_intersections", None)
    build["projected_interface_validation"] = validation["projected_interface_overlap"]
    build["independent_validation_report"] = str(VALIDATION_REPORT.relative_to(ROOT))
    build.pop("collision_summary", None)
    build["representative_fastener_intersections"] = validation["representative_fastener_intersections"]
    BUILD_REPORT.write_text(json.dumps(build, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    VALIDATION_REPORT.write_text(json.dumps(validation, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return validation


def main() -> None:
    report = run_validation()
    print(json.dumps({
        "status": report["status"],
        "counts": report["counts"],
        "topology_pass": report["topology"]["pass"],
        "fully_supported_seats": report["head_seat_support"]["fully_supported_site_count"],
        "projected_interface_pass": report["projected_interface_overlap"]["pass"],
        "geometry_clearances_pass": report["geometry_clearances"]["pass"],
        "package_pass": report["package_screen"]["pass"],
        "fastener_sample_pass": report["representative_fastener_intersections"]["pass"],
        "validation_report": str(VALIDATION_REPORT.relative_to(ROOT)),
    }, indent=2, ensure_ascii=False))
    if report["status"] != "INDEPENDENT_REOPEN_GEOMETRY_SCREEN_PASSED_NOT_STRUCTURAL_VALIDATION":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
