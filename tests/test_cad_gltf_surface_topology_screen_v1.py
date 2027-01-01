# SPDX-License-Identifier: Apache-2.0
import pytest

vtk = pytest.importorskip("vtk", reason="requires optional VTK visualization profile")

from simulation.experiments.scenes.cad_gltf_surface_topology_screen_v1 import (
    analyze_surface_topology,
)


def _polydata(points, faces):
    vtk_points = vtk.vtkPoints()
    for point in points:
        vtk_points.InsertNextPoint(*point)
    cells = vtk.vtkCellArray()
    for face in faces:
        cells.InsertNextCell(len(face))
        for index in face:
            cells.InsertCellPoint(index)
    result = vtk.vtkPolyData()
    result.SetPoints(vtk_points)
    result.SetPolys(cells)
    return result


def test_closed_tetrahedron_is_reported_as_topologically_closed_only():
    mesh = _polydata(
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)],
        [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)],
    )
    result = analyze_surface_topology(mesh)
    assert result["topology_classification"] == "CLOSED_CONNECTED_MANIFOLD_TOPOLOGY_SCREEN"
    assert result["closed_two_manifold_topology_screen"]
    assert result["consistently_oriented_screen"]
    assert result["welded_mesh_metrics"]["boundary_edge_count"] == 0
    assert result["welded_mesh_metrics"]["non_manifold_edge_count"] == 0
    assert result["connected_component_count"] == 1
    assert result["collision_qualified"] is False
    assert result["mujoco_collision_enabled"] is False


def test_open_quad_is_reported_with_four_boundary_edges():
    mesh = _polydata(
        [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)],
        [(0, 1, 2, 3)],
    )
    result = analyze_surface_topology(mesh)
    assert result["topology_classification"] == "OPEN_BOUNDARY_EDGES_PRESENT"
    assert result["welded_mesh_metrics"]["boundary_edge_count"] == 4
    assert not result["closed_two_manifold_topology_screen"]


def test_exact_duplicate_vertices_are_welded_before_topology_screen():
    mesh = _polydata(
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0), (0, 1, 0)],
        [(0, 1, 2), (3, 5, 4)],
    )
    result = analyze_surface_topology(mesh)
    assert result["point_count_removed_by_exact_weld"] == 3
    assert result["welded_mesh_metrics"]["duplicate_triangle_count"] == 1
    assert result["collision_qualified"] is False


def test_non_manifold_edge_is_detected():
    mesh = _polydata(
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)],
        [(0, 1, 2), (1, 0, 3), (0, 1, 4)],
    )
    result = analyze_surface_topology(mesh)
    assert result["welded_mesh_metrics"]["non_manifold_edge_count"] == 1
    assert result["topology_classification"] == "NON_MANIFOLD_EDGES_PRESENT"


def test_disconnected_closed_components_are_counted_separately():
    mesh = _polydata(
        [
            (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1),
            (3, 0, 0), (4, 0, 0), (3, 1, 0), (3, 0, 1),
        ],
        [
            (0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3),
            (4, 6, 5), (4, 5, 7), (5, 6, 7), (6, 4, 7),
        ],
    )
    result = analyze_surface_topology(mesh)
    assert result["closed_two_manifold_topology_screen"]
    assert result["connected_component_count"] == 2
    assert result["topology_classification"] == "CLOSED_MANIFOLD_MULTIPLE_COMPONENTS"


def test_line_primitive_is_catalogued_without_surface_analysis():
    mesh = _polydata([(0, 0, 0), (1, 0, 0)], [])
    result = analyze_surface_topology(mesh, source_primitive_modes=[1])
    assert result["topology_classification"] == "CATALOG_ONLY_NON_TRIANGLE_OR_MIXED_PRIMITIVE"
    assert not result["surface_topology_screen_performed"]
    assert result["collision_qualified"] is False
    assert result["mujoco_collision_enabled"] is False


def test_mixed_primitive_modes_fail_closed_even_with_polygons():
    mesh = _polydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)])
    result = analyze_surface_topology(mesh, source_primitive_modes=[4, 1])
    assert result["topology_classification"] == "CATALOG_ONLY_NON_TRIANGLE_OR_MIXED_PRIMITIVE"
    assert not result["surface_topology_screen_performed"]


def test_zero_area_triangles_are_reported_without_a_physical_threshold():
    mesh = _polydata([(0, 0, 0), (1, 0, 0), (2, 0, 0)], [(0, 1, 2)])
    result = analyze_surface_topology(mesh)
    assert result["raw_mesh_metrics"]["zero_area_triangle_count_exact"] == 1
    assert result["topology_classification"] == "DEGENERATE_TRIANGLES_PRESENT"


def test_inconsistent_winding_is_reported_on_a_closed_shell():
    mesh = _polydata(
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)],
        [(0, 2, 1), (0, 1, 3), (1, 3, 2), (2, 0, 3)],
    )
    result = analyze_surface_topology(mesh)
    assert result["welded_mesh_metrics"]["same_direction_two_face_edge_count"] > 0
    assert result["closed_two_manifold_topology_screen"]
    assert not result["consistently_oriented_screen"]
    assert result["topology_classification"] == "CLOSED_TOPOLOGY_WITH_WINDING_CONFLICTS"
