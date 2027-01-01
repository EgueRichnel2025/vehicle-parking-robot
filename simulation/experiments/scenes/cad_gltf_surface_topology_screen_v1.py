#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Non-authoritative topology screening for imported glTF triangle surfaces.

This module reports mesh topology and basic geometric diagnostics. It does not
create collision geometry, repair meshes, infer physical solids, or establish
mechanical/physical suitability.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import math
from typing import Any

import vtk

TRIANGLE_PRIMITIVE_MODES = frozenset({4, 5, 6})


def _triangulate_surface(polydata: Any) -> Any:
    """Keep polygon surfaces only and triangulate them without changing input."""
    surface = vtk.vtkPolyData()
    surface.SetPoints(polydata.GetPoints())
    surface.SetPolys(polydata.GetPolys())
    triangle_filter = vtk.vtkTriangleFilter()
    triangle_filter.SetInputData(surface)
    triangle_filter.PassVertsOff()
    triangle_filter.PassLinesOff()
    triangle_filter.Update()
    output = vtk.vtkPolyData()
    output.DeepCopy(triangle_filter.GetOutput())
    return output


def _count_edges_and_face_quality(triangles: Any) -> dict[str, Any]:
    """Count edge incidence, winding conflicts, duplicate faces and triangle areas."""
    ids = vtk.vtkIdList()
    polygons = triangles.GetPolys()
    polygons.InitTraversal()
    edge_directions: dict[tuple[int, int], list[int]] = defaultdict(list)
    face_keys: Counter[tuple[int, int, int]] = Counter()
    triangle_count = 0
    zero_area_count = 0
    areas: list[float] = []
    edge_lengths: list[float] = []
    points = triangles.GetPoints()

    while polygons.GetNextCell(ids):
        if ids.GetNumberOfIds() != 3:
            raise ValueError("Triangle filter returned a non-triangle polygon")
        triangle_count += 1
        a_id, b_id, c_id = (int(ids.GetId(i)) for i in range(3))
        face_keys[tuple(sorted((a_id, b_id, c_id)))] += 1
        a = points.GetPoint(a_id)
        b = points.GetPoint(b_id)
        c = points.GetPoint(c_id)
        ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        ac = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        cross = (
            ab[1] * ac[2] - ab[2] * ac[1],
            ab[2] * ac[0] - ab[0] * ac[2],
            ab[0] * ac[1] - ab[1] * ac[0],
        )
        area = 0.5 * math.sqrt(sum(value * value for value in cross))
        areas.append(area)
        if area == 0.0:
            zero_area_count += 1
        for first, second in ((a_id, b_id), (b_id, c_id), (c_id, a_id)):
            p = points.GetPoint(first)
            q = points.GetPoint(second)
            edge_lengths.append(math.dist(p, q))
            key = (min(first, second), max(first, second))
            direction = 1 if first < second else -1
            edge_directions[key].append(direction)

    boundary_edge_count = sum(len(uses) == 1 for uses in edge_directions.values())
    non_manifold_edge_count = sum(len(uses) > 2 for uses in edge_directions.values())
    same_direction_two_face_edge_count = sum(
        len(uses) == 2 and uses[0] == uses[1] for uses in edge_directions.values()
    )
    duplicate_face_count = sum(count - 1 for count in face_keys.values() if count > 1)
    return {
        "triangle_count": triangle_count,
        "zero_area_triangle_count_exact": zero_area_count,
        "minimum_triangle_area_m2": min(areas) if areas else None,
        "maximum_triangle_area_m2": max(areas) if areas else None,
        "minimum_triangle_edge_length_m": min(edge_lengths) if edge_lengths else None,
        "boundary_edge_count": int(boundary_edge_count),
        "non_manifold_edge_count": int(non_manifold_edge_count),
        "same_direction_two_face_edge_count": int(same_direction_two_face_edge_count),
        "duplicate_triangle_count": int(duplicate_face_count),
        "unique_undirected_edge_count": len(edge_directions),
    }


def analyze_surface_topology(
    polydata: Any,
    *,
    source_primitive_modes: list[int] | tuple[int, ...] = (4,),
) -> dict[str, Any]:
    """Return read-only topology metrics for one scene actor's polygon surface.

    glTF modes 4/5/6 are triangle, strip and fan surfaces. Mixed or non-surface
    actors are intentionally catalogued without guessing how to convert them.
    Coincident point merging uses exact-coordinate tolerance only; no geometric
    repair, hole filling, remeshing or simplification is performed.
    """
    modes = [int(value) for value in source_primitive_modes]
    base: dict[str, Any] = {
        "source_primitive_modes": modes,
        "source_point_count": int(polydata.GetNumberOfPoints()) if polydata else 0,
        "source_polygon_count": int(polydata.GetNumberOfPolys()) if polydata else 0,
        "source_line_count": int(polydata.GetNumberOfLines()) if polydata else 0,
    }
    if polydata is None or not modes or not all(mode in TRIANGLE_PRIMITIVE_MODES for mode in modes):
        return {
            **base,
            "topology_classification": "CATALOG_ONLY_NON_TRIANGLE_OR_MIXED_PRIMITIVE",
            "surface_topology_screen_performed": False,
            "closed_two_manifold_topology_screen": False,
            "consistently_oriented_screen": False,
            "collision_qualified": False,
            "mujoco_collision_enabled": False,
        }
    if polydata.GetNumberOfPoints() == 0 or polydata.GetNumberOfPolys() == 0:
        return {
            **base,
            "topology_classification": "NO_POLYGON_SURFACE",
            "surface_topology_screen_performed": False,
            "closed_two_manifold_topology_screen": False,
            "consistently_oriented_screen": False,
            "collision_qualified": False,
            "mujoco_collision_enabled": False,
        }

    triangulated = _triangulate_surface(polydata)
    raw_metrics = _count_edges_and_face_quality(triangulated)

    # Exact coordinate welding is needed because glTF may duplicate vertices at
    # normal/material seams. A zero tolerance avoids merging nearby, distinct
    # points and makes the policy explicit and reproducible.
    cleaner = vtk.vtkCleanPolyData()
    cleaner.SetInputData(triangulated)
    cleaner.ToleranceIsAbsoluteOn()
    cleaner.SetAbsoluteTolerance(0.0)
    cleaner.ConvertLinesToPointsOff()
    cleaner.ConvertPolysToLinesOff()
    cleaner.ConvertStripsToPolysOff()
    cleaner.Update()
    welded = vtk.vtkPolyData()
    welded.DeepCopy(cleaner.GetOutput())
    clean_metrics = _count_edges_and_face_quality(welded)

    connectivity = vtk.vtkPolyDataConnectivityFilter()
    connectivity.SetInputData(welded)
    connectivity.SetExtractionModeToAllRegions()
    connectivity.ColorRegionsOff()
    connectivity.Update()
    connected_component_count = int(connectivity.GetNumberOfExtractedRegions())

    closed_two_manifold = (
        clean_metrics["triangle_count"] > 0
        and clean_metrics["boundary_edge_count"] == 0
        and clean_metrics["non_manifold_edge_count"] == 0
        and clean_metrics["zero_area_triangle_count_exact"] == 0
    )
    consistently_oriented = clean_metrics["same_direction_two_face_edge_count"] == 0
    if clean_metrics["triangle_count"] == 0:
        classification = "NO_TRIANGLES_AFTER_TRIANGULATION"
    elif clean_metrics["zero_area_triangle_count_exact"]:
        classification = "DEGENERATE_TRIANGLES_PRESENT"
    elif clean_metrics["non_manifold_edge_count"]:
        classification = "NON_MANIFOLD_EDGES_PRESENT"
    elif clean_metrics["boundary_edge_count"]:
        classification = "OPEN_BOUNDARY_EDGES_PRESENT"
    elif not consistently_oriented:
        classification = "CLOSED_TOPOLOGY_WITH_WINDING_CONFLICTS"
    elif connected_component_count > 1:
        classification = "CLOSED_MANIFOLD_MULTIPLE_COMPONENTS"
    else:
        classification = "CLOSED_CONNECTED_MANIFOLD_TOPOLOGY_SCREEN"

    return {
        **base,
        "source_triangle_count_before_exact_weld": raw_metrics["triangle_count"],
        "exact_weld_point_count": int(welded.GetNumberOfPoints()),
        "point_count_removed_by_exact_weld": max(
            0, int(triangulated.GetNumberOfPoints()) - int(welded.GetNumberOfPoints())
        ),
        "triangle_count_after_exact_weld": clean_metrics["triangle_count"],
        "connected_component_count": connected_component_count,
        "raw_mesh_metrics": raw_metrics,
        "welded_mesh_metrics": clean_metrics,
        "topology_classification": classification,
        "surface_topology_screen_performed": True,
        "closed_two_manifold_topology_screen": bool(closed_two_manifold),
        "consistently_oriented_screen": bool(consistently_oriented),
        "collision_qualified": False,
        "mujoco_collision_enabled": False,
        "method": {
            "polygon_modes_accepted": sorted(TRIANGLE_PRIMITIVE_MODES),
            "triangulation": "vtkTriangleFilter; input polygon cells only",
            "point_welding": "vtkCleanPolyData exact-coordinate merge, absolute tolerance 0.0",
            "boundary_and_non_manifold_edges": "edge incidence computed from welded triangle connectivity",
            "winding_conflicts": "two-face edges whose incident triangles traverse the edge in the same direction",
            "degenerate_triangle_rule": "exact computed area == 0.0; no physical/geometric tolerance applied",
            "collision_authority": "NOT_QUALIFIED; this report never enables MuJoCo collision masks",
        },
    }
