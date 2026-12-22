#!/usr/bin/env python3
"""Sweep an ideal triangular section along a continuous rounded V8 C path.

Coordinates and weld leg are numerical scenarios inherited from the concept.
This creates a geometric bead proxy only; it does not qualify a weld or FEA.
"""
from __future__ import annotations

import math
from collections import defaultdict, deque
from typing import Any

from front_arm_v8_c_weld_centerline_v1 import build_c_centerline


def _positive(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or float(value) <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return float(value)


def _subdivide(points: list[list[float]], max_spacing: float) -> list[tuple[float, float]]:
    result: list[tuple[float, float]] = [(float(points[0][0]), float(points[0][1]))]
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        count = max(1, math.ceil(length / max_spacing))
        for i in range(1, count + 1):
            t = i / count
            point = (float(a[0] + (b[0] - a[0]) * t), float(a[1] + (b[1] - a[1]) * t))
            if math.dist(result[-1], point) > 1e-10:
                result.append(point)
    if len(result) < 4:
        raise ValueError("centerline has too few stations for a closed sweep")
    return result


def _taper_scale(distance: float, total_length: float, runout: float) -> float:
    edge_distance = min(distance, total_length - distance)
    if edge_distance >= runout:
        return 1.0
    u = max(0.0, edge_distance / runout)
    return math.sqrt(max(0.0, 1.0 - (1.0 - u) ** 2))


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def signed_mesh_volume_mm3(vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]]) -> float:
    volume6 = 0.0
    for face in faces:
        for i in range(1, len(face) - 1):
            a, b, c = vertices[face[0]], vertices[face[i]], vertices[face[i + 1]]
            volume6 += _dot(a, _cross(b, c))
    return volume6 / 6.0


def mesh_topology(vertices: list[tuple[float, float, float]], faces: list[tuple[int, ...]]) -> dict[str, Any]:
    edge_counts: dict[tuple[int, int], int] = defaultdict(int)
    edge_orientation: dict[tuple[int, int], int] = defaultdict(int)
    adjacency: dict[int, set[int]] = defaultdict(set)
    for face in faces:
        if len(face) < 3 or len(set(face)) != len(face):
            raise ValueError("face is degenerate or repeats a vertex")
        for a, b in zip(face, face[1:] + face[:1]):
            key = (min(a, b), max(a, b))
            edge_counts[key] += 1
            edge_orientation[key] += 1 if (a, b) == key else -1
            adjacency[a].add(b)
            adjacency[b].add(a)
    non_manifold = [edge for edge, count in edge_counts.items() if count != 2 or edge_orientation[edge] != 0]
    seen: set[int] = set()
    components = 0
    for start in range(len(vertices)):
        if start in seen:
            continue
        components += 1
        queue = deque([start])
        seen.add(start)
        while queue:
            current = queue.popleft()
            for neighbor in adjacency[current]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
    return {
        "vertex_count": len(vertices),
        "face_count": len(faces),
        "edge_count": len(edge_counts),
        "boundary_edge_count": sum(1 for count in edge_counts.values() if count == 1),
        "non_manifold_or_inconsistently_oriented_edge_count": len(non_manifold),
        "connected_component_count": components,
        "euler_characteristic": len(vertices) - len(edge_counts) + len(faces),
        "all_edges_incident_to_two_faces": bool(edge_counts) and all(count == 2 for count in edge_counts.values()),
        "consistent_face_winding": bool(edge_counts) and all(edge_orientation[e] == 0 for e in edge_counts),
    }


def build_swept_bead(
    side: str,
    junction_radius_mm: float = 2.0,
    weld_leg_mm: float = 3.0,
    runout_mm: float = 3.0,
    rhs_outer_width_mm: float = 76.0,
    x_start_mm: float = 3.0,
    x_end_mm: float = 25.0,
    z_toe_mm: float = 18.0,
    z_top_mm: float = 39.5,
    arc_segments: int = 32,
    max_station_spacing_mm: float = 0.5,
) -> dict[str, Any]:
    """Return a closed triangular-prism sweep with two tapered free ends.

    A local frame follows the path in X/Z. The section legs point outwards in
    the lateral Y direction and along the path's right-hand in-plane normal.
    LEFT and RIGHT are mirrored across Y=0.
    """
    if side not in ("LEFT", "RIGHT"):
        raise ValueError("side must be LEFT or RIGHT")
    leg = _positive(weld_leg_mm, "weld_leg_mm")
    runout = _positive(runout_mm, "runout_mm")
    width = _positive(rhs_outer_width_mm, "rhs_outer_width_mm")
    spacing = _positive(max_station_spacing_mm, "max_station_spacing_mm")
    if not isinstance(arc_segments, int) or arc_segments < 4:
        raise ValueError("arc_segments must be an integer >= 4")
    centerline = build_c_centerline(x_start_mm=x_start_mm, x_end_mm=x_end_mm,
                                    z_toe_mm=z_toe_mm, z_top_mm=z_top_mm,
                                    junction_radius_mm=junction_radius_mm,
                                    arc_segments=arc_segments)
    path = _subdivide(centerline["points_mm"], spacing)
    cumulative = [0.0]
    for a, b in zip(path, path[1:]):
        cumulative.append(cumulative[-1] + math.dist(a, b))
    total_length = cumulative[-1]
    if runout >= min(z_top_mm - z_toe_mm - junction_radius_mm, total_length / 2.0):
        raise ValueError("runout must fit inside both terminal straight returns")

    lateral_sign = -1.0 if side == "LEFT" else 1.0
    y_base = lateral_sign * width / 2.0
    vertices: list[tuple[float, float, float]] = [(path[0][0], y_base, path[0][1])]
    ring_indices: list[int] = []

    # One triangular ring per interior station. Central differences provide a
    # tangent that rotates continuously through the sampled circular corners.
    for i in range(1, len(path) - 1):
        before, after = path[i - 1], path[i + 1]
        tx, tz = after[0] - before[0], after[1] - before[1]
        norm = math.hypot(tx, tz)
        if norm <= 1e-12:
            raise ValueError("centerline tangent is undefined")
        tx, tz = tx / norm, tz / norm
        nx, nz = tz, -tx
        scale = _taper_scale(cumulative[i], total_length, runout)
        x, z = path[i]
        anchor = (x, y_base, z)
        outward_y = (x, y_base + lateral_sign * leg * scale, z)
        outward_normal = (x + nx * leg * scale, y_base, z + nz * leg * scale)
        ring_indices.append(len(vertices))
        vertices.extend((anchor, outward_y, outward_normal))

    end_tip = len(vertices)
    vertices.append((path[-1][0], y_base, path[-1][1]))
    if len(ring_indices) < 2:
        raise ValueError("sweep requires at least two interior section rings")

    faces: list[tuple[int, ...]] = []
    first = ring_indices[0]
    for j in range(3):
        k = (j + 1) % 3
        faces.append((0, first + k, first + j))
    for r0, r1 in zip(ring_indices, ring_indices[1:]):
        for j in range(3):
            k = (j + 1) % 3
            faces.append((r0 + j, r0 + k, r1 + k, r1 + j))
    last = ring_indices[-1]
    for j in range(3):
        k = (j + 1) % 3
        faces.append((end_tip, last + j, last + k))

    signed_volume = signed_mesh_volume_mm3(vertices, faces)
    if abs(signed_volume) <= 1e-9:
        raise ValueError("swept bead volume is zero")
    if signed_volume < 0:
        faces = [tuple(reversed(face)) for face in faces]
        signed_volume = -signed_volume
    topology = mesh_topology(vertices, faces)
    min_face_area = float("inf")
    for face in faces:
        for i in range(1, len(face) - 1):
            a, b, c = vertices[face[0]], vertices[face[i]], vertices[face[i + 1]]
            ab = tuple(b[j] - a[j] for j in range(3))
            ac = tuple(c[j] - a[j] for j in range(3))
            cross = _cross(ab, ac)
            area = 0.5 * math.sqrt(_dot(cross, cross))
            min_face_area = min(min_face_area, area)
    return {
        "side": side,
        "parameters": {
            "junction_radius_mm_scenario": float(junction_radius_mm),
            "weld_leg_mm_assumed_not_selected": leg,
            "end_runout_mm_scenario": runout,
            "rhs_outer_width_mm_scenario": width,
            "arc_segments_per_junction": arc_segments,
            "max_station_spacing_mm": spacing,
        },
        "vertices_mm": vertices,
        "faces": faces,
        "path_station_count": len(path),
        "path_length_mm": total_length,
        "cross_section_area_full_mm2": 0.5 * leg * leg,
        "signed_volume_mm3": signed_volume,
        "minimum_triangle_area_mm2": min_face_area,
        "topology": topology,
        "scope": {
            "physical_measurement": False,
            "weld_size_selected": False,
            "weld_profile_qualified": False,
            "self_intersection_checked_by_bvh": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "The triangular section and its leg are conceptual assumptions, not a weld specification.",
            "The local sweep frame is a geometric construction; the solid is not fused to RHS or saddle.",
            "The half-ellipsoid-like end taper is a scenario profile, not a qualified weld run-out.",
            "No root gap, actual toe/root radius, deposition profile, access, WPS/PQR, HAZ or inspection is modeled.",
        ],
    }
