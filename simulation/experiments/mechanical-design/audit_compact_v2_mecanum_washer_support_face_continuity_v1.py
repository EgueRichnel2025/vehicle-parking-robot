#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit integrated Mecanum washer support faces in the shared through-pin carriers.

The Blender scene is opened read-only. This is a topology/face-envelope audit,
not a structural, contact-pressure, bearing, or manufacturing qualification.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[3]
SCENE = ROOT / "cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend"
SOURCE_CARRIER_REPORT = ROOT / "simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json"
SOURCE_SUPPORT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_support_face_envelope_v1.json"
SOURCE_DOWEL_REPORT = ROOT / "simulation/results/compact_v2_mecanum_thrust_washer_dowel_anti_rotation_v1.json"
SOURCE_THRUST_REPORT = ROOT / "simulation/results/compact_v2_mecanum_pin_axial_retention_thrust_screen_v1.json"
OUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_washer_support_face_continuity_v1.json"
OUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_washer_support_face_continuity_v1.csv"

STANDOFF_PREFIX = "MECANUM_INBOARD_AXIAL_STANDOFF_INTEGRATED |"
CARTRIDGE_PREFIX = "MECANUM_INBOARD_SUPPORT_CARTRIDGE_ENVELOPE |"
CARRIER_PREFIX = "MECANUM_THROUGH_PIN_CARRIER_SCREEN_V1 |"
WHEEL_ROOT_PREFIX = "DRIVE_CORNER_ROOT |"
RADIAL_SEGMENTS = 48
FACE_PLANAR_TOLERANCE_MM = 0.002
SUPPORT_BORE_MM = 8.088530451232796
CURRENT_SUPPORT_OD_MM = 12.00
WASHER_ID_MM = 8.10
WASHER_OD_MM = 12.05
CANDIDATE_SHOULDER_OD_MM = 12.10
POST_RADIAL_POSITION_MM = 5.10
SUPPORT_SHOULDER_OD_SCENARIOS_MM = (CURRENT_SUPPORT_OD_MM, CANDIDATE_SHOULDER_OD_MM)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def annulus_area(outer_diameter_mm: float, inner_diameter_mm: float) -> float:
    if outer_diameter_mm <= inner_diameter_mm:
        return 0.0
    return math.pi * 0.25 * (outer_diameter_mm**2 - inner_diameter_mm**2)


def topology_report(obj: bpy.types.Object) -> dict[str, Any]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    unseen = {vertex.index for vertex in bm.verts}
    components = 0
    while unseen:
        components += 1
        seed = unseen.pop()
        stack = [bm.verts[seed]]
        while stack:
            vertex = stack.pop()
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other.index in unseen:
                    unseen.remove(other.index)
                    stack.append(other)
    nonmanifold = sum(not edge.is_manifold for edge in bm.edges)
    boundary = sum(edge.is_boundary for edge in bm.edges)
    result = {
        "vertices": len(bm.verts),
        "edges": len(bm.edges),
        "faces": len(bm.faces),
        "nonmanifold_edges": nonmanifold,
        "boundary_edges": boundary,
        "connected_components": components,
        "closed_manifold": nonmanifold == 0 and boundary == 0,
    }
    bm.free()
    return result


def poly_area_mm2(points: list[Vector]) -> float:
    area = 0.0
    for index in range(1, len(points) - 1):
        area += 0.5 * ((points[index] - points[0]).cross(points[index + 1] - points[0])).length
    return area


def project_to_plane(point: Vector, centre: Vector, normal: Vector) -> Vector:
    delta = point - centre
    return delta - delta.dot(normal) * normal


def support_face_measure(
    standoff: bpy.types.Object,
    carrier: bpy.types.Object,
) -> dict[str, Any]:
    """Find the 48 coplanar annular support-face polygons in the integrated carrier."""
    root = standoff.parent
    if root is None or carrier.parent != root:
        raise ValueError(f"Standoff/carrier parent mismatch: {standoff.name} / {carrier.name}")
    inverse_root = root.matrix_world.inverted_safe()

    # The first 48 source vertices form the outer start ring; the next 48
    # form its inner ring. These hidden objects are retained as measurement datums.
    outer_root = [
        (inverse_root @ (standoff.matrix_world @ standoff.data.vertices[index].co)) * 1000.0
        for index in range(RADIAL_SEGMENTS)
    ]
    inner_root = [
        (inverse_root @ (standoff.matrix_world @ standoff.data.vertices[index + RADIAL_SEGMENTS].co)) * 1000.0
        for index in range(RADIAL_SEGMENTS)
    ]
    centre = sum(outer_root, Vector()) / RADIAL_SEGMENTS
    normal = (outer_root[1] - outer_root[0]).cross(outer_root[2] - outer_root[1]).normalized()
    u_axis = (outer_root[0] - centre).normalized()
    v_axis = normal.cross(u_axis).normalized()

    outer_radii = [project_to_plane(point, centre, normal).length for point in outer_root]
    inner_radii = [project_to_plane(point, centre, normal).length for point in (point - centre + centre for point in inner_root)]
    expected_outer = sum(outer_radii) / len(outer_radii)
    expected_inner = sum(inner_radii) / len(inner_radii)

    carrier_vertices = [
        (inverse_root @ (carrier.matrix_world @ vertex.co)) * 1000.0
        for vertex in carrier.data.vertices
    ]
    planar_faces: list[tuple[float, float, float]] = []
    face_area = 0.0
    face_normals: list[float] = []
    for polygon in carrier.data.polygons:
        points = [carrier_vertices[index] for index in polygon.vertices]
        distances = [abs((point - centre).dot(normal)) for point in points]
        if max(distances) > FACE_PLANAR_TOLERANCE_MM:
            continue
        radial = [project_to_plane(point, centre, normal).length for point in points]
        centroid = sum(points, Vector()) / len(points)
        centroid_radius = project_to_plane(centroid, centre, normal).length
        if not (3.80 <= centroid_radius <= 6.20):
            continue
        if min(radial) < 3.90 or max(radial) > 6.10:
            continue
        area = poly_area_mm2(points)
        if area <= 0.0:
            continue
        face_area += area
        planar_faces.append((max(distances), min(radial), max(radial)))

        normal_matrix = inverse_root.to_3x3() @ carrier.matrix_world.to_3x3()
        normal_poly = (normal_matrix.inverted_safe().transposed() @ polygon.normal).normalized()
        face_normals.append(abs(normal_poly.dot(normal)))

    # Reconstruct the source face's annular boundary points in world space and
    # find their distance to the matching cartridge envelope.
    return {
        "support_face_center_root_local_mm": list(centre),
        "support_face_normal_root_local": list(normal),
        "support_face_radial_u_root_local": list(u_axis),
        "support_face_radial_v_root_local": list(v_axis),
        "support_face_outer_radius_measured_mm": max(outer_radii),
        "support_face_inner_radius_measured_mm": min(inner_radii),
        "support_face_planar_polygon_count": len(planar_faces),
        "support_face_planar_area_measured_mm2": face_area,
        "support_face_max_planarity_residual_mm": max((item[0] for item in planar_faces), default=float("inf")),
        "support_face_polygon_normal_minimum_abs_dot": min(face_normals, default=0.0),
        "outer_ring_root_local_mm": [list(point) for point in outer_root],
        "inner_ring_root_local_mm": [list(point) for point in inner_root],
        "expected_outer_radius_mean_mm": expected_outer,
        "expected_inner_radius_mean_mm": expected_inner,
    }


def cartridge_proximity(
    standoff: bpy.types.Object,
    face: dict[str, Any],
    cartridge: bpy.types.Object,
    tree: BVHTree,
) -> dict[str, float]:
    inverse_cartridge = cartridge.matrix_world.inverted_safe()
    root = standoff.parent
    # Evaluate both rings (inner and outer) across their 48 source vertices.
    distances = []
    for ring_name in ("outer_ring_root_local_mm", "inner_ring_root_local_mm"):
        for coordinates in face[ring_name]:
            point_root_m = Vector(coordinates) * 0.001
            point_world = root.matrix_world @ point_root_m
            point_cartridge = inverse_cartridge @ point_world
            nearest = tree.find_nearest(point_cartridge)
            if nearest is None:
                raise ValueError(f"No nearest cartridge surface for {standoff.name}")
            distances.append(float(nearest[3]) * 1000.0)
    return {
        "support_face_ring_points_checked": len(distances),
        "maximum_support_face_to_cartridge_nearest_distance_mm": max(distances),
        "mean_support_face_to_cartridge_nearest_distance_mm": sum(distances) / len(distances),
    }


def raycast_support_face_coverage(
    standoff: bpy.types.Object,
    carrier: bpy.types.Object,
    face: dict[str, Any],
    tree: BVHTree,
) -> dict[str, Any]:
    """Sample the annular face from its exposed side using rays into the carrier mesh."""
    root = standoff.parent
    inverse_carrier = carrier.matrix_world.inverted_safe()
    centre = Vector(face["support_face_center_root_local_mm"])
    normal = Vector(face["support_face_normal_root_local"])
    side = int(standoff["global_wheel_side"])
    if normal.y * side < 0.0:
        normal.negate()
    outward = -normal
    u_axis = Vector(face["support_face_radial_u_root_local"])
    v_axis = normal.cross(u_axis).normalized()
    inner_radius = float(face["support_face_inner_radius_measured_mm"])
    outer_radius = float(face["support_face_outer_radius_measured_mm"])
    sample_step_mm = 0.20
    edge_inset_mm = 0.05
    plane_tolerances_mm = (0.002, 0.005, 0.010)
    counts = {value: 0 for value in plane_tolerances_mm}
    total = 0
    ray_hits = 0
    maximum_hit_plane_residual_mm = 0.0
    ray_origin_offset_mm = 0.02
    ray_max_distance_m = 0.00005
    direction_local = (
        inverse_carrier.to_3x3()
        @ root.matrix_world.to_3x3()
        @ (-outward)
    ).normalized()

    lower = inner_radius + edge_inset_mm
    upper = outer_radius - edge_inset_mm
    for ix in range(math.floor(-upper / sample_step_mm), math.ceil(upper / sample_step_mm) + 1):
        for iy in range(math.floor(-upper / sample_step_mm), math.ceil(upper / sample_step_mm) + 1):
            x = ix * sample_step_mm
            y = iy * sample_step_mm
            radius = math.hypot(x, y)
            if radius < lower or radius > upper:
                continue
            total += 1
            point_root_local_m = (
                centre
                + u_axis * x
                + v_axis * y
                + outward * ray_origin_offset_mm
            ) * 0.001
            point_world = root.matrix_world @ point_root_local_m
            origin_local = inverse_carrier @ point_world
            location, _normal_hit, _polygon_index, _distance = tree.ray_cast(
                origin_local,
                direction_local,
                ray_max_distance_m,
            )
            if location is None:
                continue
            ray_hits += 1
            hit_root_local = (
                root.matrix_world.inverted_safe()
                @ (carrier.matrix_world @ location)
            ) * 1000.0
            plane_residual = abs((hit_root_local - centre).dot(normal))
            maximum_hit_plane_residual_mm = max(maximum_hit_plane_residual_mm, plane_residual)
            for tolerance in plane_tolerances_mm:
                if plane_residual <= tolerance:
                    counts[tolerance] += 1

    if total == 0:
        raise ValueError(f"No support-face sample points generated for {standoff.name}")
    fractions = {
        f"coverage_fraction_at_{tolerance:.3f}_mm": counts[tolerance] / total
        for tolerance in plane_tolerances_mm
    }
    return {
        "face_sample_count": total,
        "face_ray_hit_count": ray_hits,
        "face_sample_step_mm": sample_step_mm,
        "face_sample_edge_inset_mm": edge_inset_mm,
        "face_ray_origin_offset_mm": ray_origin_offset_mm,
        "face_ray_max_distance_mm": ray_max_distance_m * 1000.0,
        "face_sample_hits_by_plane_tolerance": {
            f"{tolerance:.3f}_mm": counts[tolerance] for tolerance in plane_tolerances_mm
        },
        **fractions,
        "maximum_face_ray_hit_plane_residual_mm": maximum_hit_plane_residual_mm,
    }


def layout_row_metrics(
    layout: dict[str, Any],
    support_od: float,
    bushing_od_min: float,
    bushing_id_max: float,
) -> dict[str, float]:
    count = int(layout["post_count"])
    post_diameter = float(layout["post_diameter_mm"])
    hole_diameter = float(layout["hole_diameter_mm"])
    post_radius = post_diameter / 2.0
    hole_radius = hole_diameter / 2.0
    radial_clearance = hole_radius - post_radius
    if count < 1 or radial_clearance <= 0.0:
        raise ValueError(f"Invalid dowel/hole layout: {layout}")

    angles = [2.0 * math.pi * index / count for index in range(count)]
    post_centres = [
        (POST_RADIAL_POSITION_MM * math.cos(angle), POST_RADIAL_POSITION_MM * math.sin(angle))
        for angle in angles
    ]
    post_edge_margin_inner = POST_RADIAL_POSITION_MM - post_radius - SUPPORT_BORE_MM / 2.0
    post_edge_margin_outer = support_od / 2.0 - (POST_RADIAL_POSITION_MM + post_radius)
    post_edge_margin = min(post_edge_margin_inner, post_edge_margin_outer)
    hole_edge_margin_inner = POST_RADIAL_POSITION_MM - hole_radius - WASHER_ID_MM / 2.0
    hole_edge_margin_outer = WASHER_OD_MM / 2.0 - (POST_RADIAL_POSITION_MM + hole_radius)
    hole_edge_margin = min(hole_edge_margin_inner, hole_edge_margin_outer)

    post_spacing = float("inf")
    if count > 1:
        post_spacing = min(
            math.dist(post_centres[first], post_centres[second])
            for first in range(count)
            for second in range(first + 1, count)
        )
    post_to_post_clearance = post_spacing - post_diameter if count > 1 else float("inf")

    hole_area = count * math.pi * hole_radius**2
    washer_area = annulus_area(WASHER_OD_MM, WASHER_ID_MM)
    bushing_area = annulus_area(bushing_od_min, bushing_id_max)
    support_overlap = annulus_area(min(WASHER_OD_MM, support_od), max(WASHER_ID_MM, SUPPORT_BORE_MM))
    bushing_overlap = annulus_area(min(WASHER_OD_MM, bushing_od_min), max(WASHER_ID_MM, bushing_id_max))
    support_contact_after_holes = max(0.0, support_overlap - hole_area)
    bushing_contact_after_holes = max(0.0, bushing_overlap - hole_area)
    supported_fraction = support_contact_after_holes / washer_area
    bushing_coverage = bushing_contact_after_holes / bushing_area
    one_way_play = math.degrees(math.atan2(radial_clearance, POST_RADIAL_POSITION_MM))

    return {
        "post_radial_clearance_to_support_bore_mm": post_edge_margin_inner,
        "post_radial_clearance_to_support_outer_edge_mm": post_edge_margin_outer,
        "minimum_post_footprint_margin_to_actual_support_annulus_mm": post_edge_margin,
        "minimum_washer_hole_edge_margin_to_washer_annulus_mm": hole_edge_margin,
        "minimum_post_to_post_edge_clearance_mm": post_to_post_clearance,
        "total_washer_hole_area_mm2": hole_area,
        "washer_supported_area_fraction_after_holes": supported_fraction,
        "bushing_end_face_coverage_fraction_after_holes": bushing_coverage,
        "support_shoulder_radial_margin_to_washer_mm": 0.5 * (support_od - WASHER_OD_MM),
        "post_diametral_hole_clearance_mm": hole_diameter - post_diameter,
        "post_radial_hole_clearance_mm": radial_clearance,
        "one_way_angular_free_play_deg": one_way_play,
        "peak_to_peak_angular_free_play_deg": 2.0 * one_way_play,
        "ideal_support_annular_area_mm2": annulus_area(support_od, SUPPORT_BORE_MM),
        "ideal_washer_annular_area_mm2": washer_area,
        "ideal_minimum_bushing_face_area_mm2": bushing_area,
    }


def audit() -> dict[str, Any]:
    scene_hash_before = sha256(SCENE)
    support_source = json.loads(SOURCE_SUPPORT_REPORT.read_text(encoding="utf-8"))
    dowel_source = json.loads(SOURCE_DOWEL_REPORT.read_text(encoding="utf-8"))
    thrust_source = json.loads(SOURCE_THRUST_REPORT.read_text(encoding="utf-8"))
    carrier_source = json.loads(SOURCE_CARRIER_REPORT.read_text(encoding="utf-8"))
    if support_source["source_files"]["scene_unchanged"] is not True:
        raise ValueError("Upstream support-face audit did not preserve its source scene")
    if carrier_source["source_scene_unchanged"] is not True:
        raise ValueError("Through-pin carrier source scene was not verified unchanged")

    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    scene = bpy.context.scene
    roots = {obj.name: obj for obj in scene.objects if obj.name.startswith(WHEEL_ROOT_PREFIX)}
    standoffs = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(STANDOFF_PREFIX)]
    cartridges = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(CARTRIDGE_PREFIX)]
    carriers = [obj for obj in scene.objects if obj.type == "MESH" and obj.name.startswith(CARRIER_PREFIX)]
    if (len(roots), len(standoffs), len(cartridges), len(carriers)) != (8, 144, 144, 16):
        raise ValueError(
            f"Unexpected through-pin scene inventory: roots={len(roots)}, standoffs={len(standoffs)}, "
            f"cartridges={len(cartridges)}, carriers={len(carriers)}"
        )

    carrier_by_key = {}
    carrier_topology = {}
    for carrier in carriers:
        parts = [part.strip() for part in carrier.name[len(CARRIER_PREFIX):].split(" | ")]
        if len(parts) != 3:
            raise ValueError(f"Unexpected carrier name: {carrier.name}")
        carrier_by_key[tuple(parts)] = carrier
        carrier_topology[carrier.name] = topology_report(carrier)
    if any(not item["closed_manifold"] or item["connected_components"] != 1 for item in carrier_topology.values()):
        raise ValueError("At least one through-pin carrier is not a single closed manifold component")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    carrier_trees = {
        carrier.name: BVHTree.FromObject(carrier, depsgraph, epsilon=0.0)
        for carrier in carriers
    }

    cartridge_by_key = {}
    cartridge_trees = {}
    for cartridge in cartridges:
        key = (
            str(cartridge["robot_end"]),
            str(cartridge["wheel_position"]),
            int(cartridge["roller_index"]),
            int(cartridge["global_wheel_side"]),
        )
        cartridge_by_key[key] = cartridge
        cartridge_trees[cartridge.name] = BVHTree.FromObject(
            cartridge, bpy.context.evaluated_depsgraph_get(), epsilon=0.0
        )

    sleeve = thrust_source["baseline_geometry"]
    bushing_od_min, _bushing_od_max = map(float, sleeve["sleeve_od_min_max_mm"])
    _bushing_id_min, bushing_id_max = map(float, sleeve["sleeve_id_min_max_mm"])
    layouts = dowel_source["scenario_assumptions"]["post_layouts"]
    if len(layouts) != 7:
        raise ValueError("Expected seven upstream dowel layouts")

    rows = []
    face_records = []
    layout_pass_counts: Counter[str] = Counter()
    face_polygon_counts: Counter[int] = Counter()
    max_cartridge_distance = 0.0
    min_face_area = float("inf")
    max_face_area = 0.0
    min_face_normal_dot = 1.0
    min_support_outer_radius = float("inf")
    max_support_outer_radius = 0.0
    min_support_inner_radius = float("inf")
    max_support_inner_radius = 0.0

    for standoff in sorted(standoffs, key=lambda item: (
        str(item["robot_end"]), str(item["wheel_position"]), int(item["roller_index"]), int(item["global_wheel_side"])
    )):
        side_name = "LEFT" if int(standoff["global_wheel_side"]) < 0 else "RIGHT"
        carrier_key = (str(standoff["robot_end"]), str(standoff["wheel_position"]), side_name)
        carrier = carrier_by_key.get(carrier_key)
        if carrier is None:
            raise ValueError(f"No carrier for support site {standoff.name}")
        cartridge_key = (
            str(standoff["robot_end"]),
            str(standoff["wheel_position"]),
            int(standoff["roller_index"]),
            int(standoff["global_wheel_side"]),
        )
        cartridge = cartridge_by_key.get(cartridge_key)
        if cartridge is None:
            raise ValueError(f"No cartridge for support site {standoff.name}")

        face = support_face_measure(standoff, carrier)
        proximity = cartridge_proximity(standoff, face, cartridge, cartridge_trees[cartridge.name])
        ray_coverage = raycast_support_face_coverage(
            standoff, carrier, face, carrier_trees[carrier.name]
        )
        if face["support_face_planar_polygon_count"] < 1 or face["support_face_planar_area_measured_mm2"] <= 0.0:
            raise ValueError(f"No measurable integrated support face was found at {standoff.name}")
        if face["support_face_polygon_normal_minimum_abs_dot"] < 0.9999:
            raise ValueError(f"Support face polygon normals do not align with datum plane: {standoff.name}")
        if face["support_face_max_planarity_residual_mm"] > FACE_PLANAR_TOLERANCE_MM:
            raise ValueError(f"Support face planarity exceeds tolerance: {standoff.name}")

        face_area = float(face["support_face_planar_area_measured_mm2"])
        max_cartridge_distance = max(max_cartridge_distance, proximity["maximum_support_face_to_cartridge_nearest_distance_mm"])
        min_face_area = min(min_face_area, face_area)
        max_face_area = max(max_face_area, face_area)
        min_face_normal_dot = min(min_face_normal_dot, face["support_face_polygon_normal_minimum_abs_dot"])
        min_support_outer_radius = min(min_support_outer_radius, face["support_face_outer_radius_measured_mm"])
        max_support_outer_radius = max(max_support_outer_radius, face["support_face_outer_radius_measured_mm"])
        min_support_inner_radius = min(min_support_inner_radius, face["support_face_inner_radius_measured_mm"])
        max_support_inner_radius = max(max_support_inner_radius, face["support_face_inner_radius_measured_mm"])
        face_polygon_counts[face["support_face_planar_polygon_count"]] += 1

        site = {
            "robot_end": str(standoff["robot_end"]),
            "wheel_position": str(standoff["wheel_position"]),
            "roller_index": int(standoff["roller_index"]),
            "support_side": "NEG" if int(standoff["global_wheel_side"]) < 0 else "POS",
            "carrier_side": side_name,
            "standoff_name": standoff.name,
            "cartridge_name": cartridge.name,
            "carrier_name": carrier.name,
            "wheel_root": standoff.parent.name,
        }
        face_record = {
            **site,
            "support_face_planar_polygon_count": face["support_face_planar_polygon_count"],
            "support_face_planar_area_measured_mm2": face_area,
            "support_face_max_planarity_residual_mm": face["support_face_max_planarity_residual_mm"],
            "support_face_polygon_normal_minimum_abs_dot": face["support_face_polygon_normal_minimum_abs_dot"],
            "support_face_outer_radius_measured_mm": face["support_face_outer_radius_measured_mm"],
            "support_face_inner_radius_measured_mm": face["support_face_inner_radius_measured_mm"],
            **ray_coverage,
            **proximity,
        }
        face_records.append(face_record)

        for layout in layouts:
            for support_od in SUPPORT_SHOULDER_OD_SCENARIOS_MM:
                metrics = layout_row_metrics(layout, support_od, bushing_od_min, bushing_id_max)
                geometry_pass = (
                    face["support_face_planar_polygon_count"] >= 1
                    and face["support_face_planar_area_measured_mm2"] > 0.0
                    and face["support_face_polygon_normal_minimum_abs_dot"] >= 0.9999
                    and ray_coverage["coverage_fraction_at_0.010_mm"] >= 0.98
                    and metrics["minimum_post_footprint_margin_to_actual_support_annulus_mm"] > 0.0
                    and metrics["minimum_washer_hole_edge_margin_to_washer_annulus_mm"] > 0.0
                    and metrics["minimum_post_to_post_edge_clearance_mm"] > 0.0
                    and metrics["washer_supported_area_fraction_after_holes"] >= 0.98
                    and metrics["bushing_end_face_coverage_fraction_after_holes"] >= 0.98
                    and metrics["support_shoulder_radial_margin_to_washer_mm"] >= 0.0
                )
                row = {
                    **site,
                    "support_shoulder_od_scenario_mm": support_od,
                    "support_face_actual_outer_diameter_mm": 2.0 * face["support_face_outer_radius_measured_mm"],
                    "support_face_actual_inner_diameter_mm": 2.0 * face["support_face_inner_radius_measured_mm"],
                    "support_face_actual_planar_area_mm2": face_area,
                    "support_face_planar_polygon_count": face["support_face_planar_polygon_count"],
                    "support_face_max_planarity_residual_mm": face["support_face_max_planarity_residual_mm"],
                    "face_sample_count": ray_coverage["face_sample_count"],
                    "face_ray_hit_count": ray_coverage["face_ray_hit_count"],
                    "coverage_fraction_at_0.002_mm": ray_coverage["coverage_fraction_at_0.002_mm"],
                    "coverage_fraction_at_0.005_mm": ray_coverage["coverage_fraction_at_0.005_mm"],
                    "coverage_fraction_at_0.010_mm": ray_coverage["coverage_fraction_at_0.010_mm"],
                    "maximum_face_ray_hit_plane_residual_mm": ray_coverage["maximum_face_ray_hit_plane_residual_mm"],
                    "carrier_is_single_closed_manifold": True,
                    "post_layout": layout["layout"],
                    "post_count": layout["post_count"],
                    "post_diameter_mm": layout["post_diameter_mm"],
                    "washer_hole_diameter_mm": layout["hole_diameter_mm"],
                    "post_radial_position_mm": POST_RADIAL_POSITION_MM,
                    **metrics,
                    "maximum_support_face_to_cartridge_nearest_distance_mm": proximity[
                        "maximum_support_face_to_cartridge_nearest_distance_mm"
                    ],
                    "geometry_only_support_face_and_dowel_envelope_pass": geometry_pass,
                    "not_a_hardware_or_design_selection": True,
                }
                rows.append(row)
                if geometry_pass:
                    layout_pass_counts[f"OD{support_od:.2f}:{layout['layout']}"] += 1

    expected_rows = 144 * len(layouts) * len(SUPPORT_SHOULDER_OD_SCENARIOS_MM)
    if len(rows) != expected_rows:
        raise ValueError(f"Scenario count mismatch: {len(rows)} != {expected_rows}")
    if Counter(item["carrier_name"] for item in face_records) != Counter({
        carrier.name: 9 for carrier in carriers
    }):
        raise ValueError("Support sites do not map to nine per shared carrier")

    coverage_at_2um = [item["coverage_fraction_at_0.002_mm"] for item in face_records]
    coverage_at_5um = [item["coverage_fraction_at_0.005_mm"] for item in face_records]
    coverage_at_10um = [item["coverage_fraction_at_0.010_mm"] for item in face_records]
    scene_hash_after = sha256(SCENE)
    if scene_hash_before != scene_hash_after:
        raise ValueError("Source Blender scene changed during read-only audit")

    passing_layouts_actual = [
        layout for layout in layouts
        if layout_pass_counts[f"OD{CURRENT_SUPPORT_OD_MM:.2f}:{layout['layout']}"] == 144
    ]
    passing_layouts_expanded = [
        layout for layout in layouts
        if layout_pass_counts[f"OD{CANDIDATE_SHOULDER_OD_MM:.2f}:{layout['layout']}"] == 144
    ]
    return {
        "audit": "compact_v2_mecanum_washer_support_face_continuity_v1",
        "date": date.today().isoformat(),
        "status": "SUPPORT_FACE_CONTINUITY_GEOMETRY_AUDITED_ANTI_ROTATION_FEATURE_AND_CARRIER_STRENGTH_OPEN",
        "source_files": {
            "scene": str(SCENE.relative_to(ROOT)),
            "scene_sha256_before": scene_hash_before,
            "scene_sha256_after": scene_hash_after,
            "scene_unchanged": scene_hash_before == scene_hash_after,
            "upstream_through_pin_carrier_report": {
                "path": str(SOURCE_CARRIER_REPORT.relative_to(ROOT)),
                "sha256": sha256(SOURCE_CARRIER_REPORT),
            },
            "upstream_support_face_report": {
                "path": str(SOURCE_SUPPORT_REPORT.relative_to(ROOT)),
                "sha256": sha256(SOURCE_SUPPORT_REPORT),
            },
            "upstream_dowel_screen": {
                "path": str(SOURCE_DOWEL_REPORT.relative_to(ROOT)),
                "sha256": sha256(SOURCE_DOWEL_REPORT),
            },
            "upstream_pin_thrust_report": {
                "path": str(SOURCE_THRUST_REPORT.relative_to(ROOT)),
                "sha256": sha256(SOURCE_THRUST_REPORT),
            },
            "scene_modified_by_audit": False,
        },
        "inventory": {
            "wheel_roots": len(roots),
            "shared_side_carriers": len(carriers),
            "integrated_standoff_reference_meshes": len(standoffs),
            "cartridge_envelope_meshes": len(cartridges),
            "support_end_faces_audited": len(face_records),
            "dowel_layouts": len(layouts),
            "support_shoulder_od_scenarios": len(SUPPORT_SHOULDER_OD_SCENARIOS_MM),
            "scenario_rows": len(rows),
        },
        "actual_integrated_face_measurements": {
            "planar_face_polygon_counts_per_site_distribution": dict(face_polygon_counts),
            "planar_face_polygon_count_min": min(item["support_face_planar_polygon_count"] for item in face_records),
            "planar_face_polygon_count_max": max(item["support_face_planar_polygon_count"] for item in face_records),
            "selected_coplanar_polygon_subset_area_min_mm2_not_complete_face_area": min_face_area,
            "selected_coplanar_polygon_subset_area_max_mm2_not_complete_face_area": max_face_area,
            "ideal_annular_face_area_at_od_12_id_8p08853_mm2_for_reference_only": annulus_area(CURRENT_SUPPORT_OD_MM, SUPPORT_BORE_MM),
            "coplanar_polygon_subset_area_min_fraction_of_ideal_for_diagnostics_only": min_face_area / annulus_area(CURRENT_SUPPORT_OD_MM, SUPPORT_BORE_MM),
            "minimum_face_polygon_normal_alignment_abs_dot": min_face_normal_dot,
            "ray_sample_step_mm": 0.20,
            "ray_sample_edge_inset_mm": 0.05,
            "ray_sample_tolerance_sensitivity": {
                "0.002_mm": {
                    "coverage_fraction_min": min(coverage_at_2um),
                    "coverage_fraction_median": sorted(coverage_at_2um)[len(coverage_at_2um) // 2],
                    "coverage_fraction_max": max(coverage_at_2um),
                    "sites_at_or_above_98_percent": sum(value >= 0.98 for value in coverage_at_2um),
                },
                "0.005_mm": {
                    "coverage_fraction_min": min(coverage_at_5um),
                    "coverage_fraction_median": sorted(coverage_at_5um)[len(coverage_at_5um) // 2],
                    "coverage_fraction_max": max(coverage_at_5um),
                    "sites_at_or_above_98_percent": sum(value >= 0.98 for value in coverage_at_5um),
                },
                "0.010_mm": {
                    "coverage_fraction_min": min(coverage_at_10um),
                    "coverage_fraction_median": sorted(coverage_at_10um)[len(coverage_at_10um) // 2],
                    "coverage_fraction_max": max(coverage_at_10um),
                    "sites_at_or_above_98_percent": sum(value >= 0.98 for value in coverage_at_10um),
                },
            },
            "maximum_face_to_cartridge_ring_nearest_distance_mm": max_cartridge_distance,
            "measured_support_outer_radius_min_max_mm": [min_support_outer_radius, max_support_outer_radius],
            "measured_support_inner_radius_min_max_mm": [min_support_inner_radius, max_support_inner_radius],
        },
        "support_face_records": face_records,
        "carrier_topology": {
            "all_carriers_single_closed_manifold": True,
            "per_carrier": carrier_topology,
            "support_sites_per_carrier": 9,
            "support_faces_are_parts_of_the_same_connected_carrier_mesh": True,
        },
        "scenario_assumptions": {
            "actual_support_od_mm": CURRENT_SUPPORT_OD_MM,
            "hypothetical_expanded_support_od_mm": CANDIDATE_SHOULDER_OD_MM,
            "support_bore_mm": SUPPORT_BORE_MM,
            "washer_id_mm": WASHER_ID_MM,
            "washer_od_mm": WASHER_OD_MM,
            "post_radial_position_mm": POST_RADIAL_POSITION_MM,
            "post_layouts": layouts,
            "support_od_scenarios_mm": list(SUPPORT_SHOULDER_OD_SCENARIOS_MM),
            "coverage_thresholds": {
                "washer_supported_area_fraction": 0.98,
                "bushing_end_face_coverage_fraction": 0.98,
            },
            "coverage_area_method": "concentric ideal annulus overlap with the full washer-hole area deducted as a conservative projected-contact loss",
        },
        "screen_summary": {
            "scenario_rows": len(rows),
            "passing_rows_by_support_od_and_layout": dict(sorted(layout_pass_counts.items())),
            "layouts_passing_all_144_sites_on_actual_od_12_mm_support_face": [item["layout"] for item in passing_layouts_actual],
            "layouts_passing_all_144_sites_with_hypothetical_od_12_10_mm_shoulder": [item["layout"] for item in passing_layouts_expanded],
            "all_144_integrated_support_faces_have_detectable_coplanar_area": len(face_records) == 144 and all(item["support_face_planar_area_measured_mm2"] > 0.0 for item in face_records),
            "all_144_faces_have_at_least_98_percent_ray_sample_coverage_at_0p01_mm": sum(value >= 0.98 for value in coverage_at_10um) == 144,
            "faces_at_or_above_98_percent_ray_sample_coverage_at_0p01_mm": sum(value >= 0.98 for value in coverage_at_10um),
            "all_support_faces_belong_to_16_single_closed_carriers": True,
            "all_support_face_rings_remain_within_0p01_mm_of_matching_cartridge_envelopes": max_cartridge_distance <= 0.01,
            "actual_support_face_does_not_cover_full_washer_od": max_support_outer_radius * 2.0 < WASHER_OD_MM,
            "actual_support_face_outer_edge_shortfall_radial_mm": 0.5 * (WASHER_OD_MM - 2.0 * max_support_outer_radius),
        },
        "decision": {
            "selected_support_carrier": None,
            "selected_support_shoulder": None,
            "selected_dowel_layout": None,
            "dowel_posts_integrated_into_scene": False,
            "manufacturing_geometry_defined": False,
            "conclusion": (
                "The existing through-pin carrier scene contains 144 exposed annular support-face "
                "locations integrated into 16 single closed manifold carrier meshes. Boolean face "
                "tessellation varies by site (8–48 coplanar polygons); it is not a reliable standalone "
                "area measure. Ray sampling at 0.20 mm pitch and 0.05 mm edge inset finds at least "
                "98% face coverage at all sites only with a 0.010 mm plane-residual threshold; 128/144 "
                "sites meet that threshold at 0.005 mm and 72/144 at 0.002 mm. The 0.010 mm value is "
                "an exploratory numerical tolerance, not an approved drawing tolerance. The measured "
                "support OD remains 12.00 mm and is 0.02494 mm short radially of the 12.05 mm washer "
                "envelope. A hypothetical OD12.10 mm shoulder leaves five dowel layouts above ideal "
                "98% projected-area thresholds, but no new shoulder or dowel geometry is built or selected."
            ),
            "next_required_evidence": [
                "independent candidate CAD build for shoulder OD12.10 and one or more dowel layouts without modifying the current source scene",
                "Boolean/topology validation of the added shoulder and dowel features in all 16 carriers",
                "actual washer drawing, tolerances, material, flatness and surface finish",
                "dowel position, diameter, height, hole fit, post shear/bending, washer-hole bearing and fatigue checks",
                "measured axial thrust and relative sliding speed, lubrication, wear, temperature and maintenance",
                "connected carrier anchorage to the chassis and verified load path",
                "bushing-to-roller axial retention in both directions and physical assembly validation",
            ],
        },
        "limitations": [
            "The selected coplanar polygon subset is incomplete when Boolean triangulation leaves face regions with vertex offsets; its subset area is a diagnostic only, not the full bearing-face area.",
            "Ray-sampled coverage depends on the exploratory 0.010 mm plane-residual tolerance; this threshold is not an approved manufacturing tolerance or flatness specification.",
            "The 144 hidden standoff objects are used as geometric datums; the actual visible through-pin carrier meshes are independently checked for the exposed annular faces.",
            "Cartridge proximity is sampled at the 96 datum vertices of each inner/outer support ring, not a continuous contact proof.",
            "The through-pin carrier meshes are digital geometry proxies; single closed manifold topology does not prove a physical joining/manufacturing process.",
            "The hypothetical OD12.10 shoulder is only an analytical envelope; no collar, shoulder or dowel post was built into the scene.",
            "Hole areas are deducted from ideal concentric annular face areas; no Boolean washer solid, hole edge break, positional tolerance, pin bending, bearing stress or load sharing is modelled.",
            "No actual washer, bearing, bushing, material, torque, axial load, speed, lubrication, wear, FEA or physical test is selected or validated.",
            "The support carrier is not structurally anchored to the chassis by this audit; the physical load path remains open.",
            "ROB-02 and MOB-01 remain BLOCKED; no manufacturing release or loaded operation is authorized.",
        ],
        "face_records": face_records,
        "rows": rows,
    }


def main() -> None:
    report = audit()
    rows = report.pop("rows")
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with OUT_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({
        "status": report["status"],
        "inventory": report["inventory"],
        "actual_integrated_face_measurements": report["actual_integrated_face_measurements"],
        "screen_summary": report["screen_summary"],
        "face_record_count": len(report["support_face_records"]),
        "json": str(OUT_JSON.relative_to(ROOT)),
        "csv": str(OUT_CSV.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
