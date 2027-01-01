#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Import glTF scene actors without discarding their VTK hierarchy identities.

VTK's glTF importer exposes a vtkDataAssembly with flat_actor_id attributes.
This module uses that explicit mapping rather than relying on incidental actor
iteration order, and returns one transformed vtkPolyData per scene actor.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import vtk


@dataclass
class SceneActor:
    """One renderable glTF node mapped to its VTK actor and geometry."""

    actor_id: int
    scene_node_name: str
    parent_node_name: str
    scene_node_path: str
    parent_node_path: str
    source_world_matrix: list[list[float]]
    vtk_rgba: list[float]
    texture_present: bool
    point_count: int
    cell_count: int
    bounds_source_frame: list[float]
    bounds_normalized_frame: list[float]
    polydata: Any

    def to_manifest(self) -> dict[str, Any]:
        """Return JSON-ready metadata without serializing VTK objects."""
        return {
            "actor_id": self.actor_id,
            "scene_node_name": self.scene_node_name,
            "parent_node_name": self.parent_node_name,
            "scene_node_path": self.scene_node_path,
            "parent_node_path": self.parent_node_path,
            "source_world_matrix": self.source_world_matrix,
            "vtk_rgba": self.vtk_rgba,
            "texture_present": self.texture_present,
            "point_count": self.point_count,
            "triangle_count": self.cell_count,
            "bounds_source_frame": self.bounds_source_frame,
            "bounds_normalized_frame_m": self.bounds_normalized_frame,
            "appearance_authority": "VTK_IMPORTED_DISPLAY_PROPERTY_ONLY_NOT_PBR_MATERIAL_PRESERVATION",
        }


def _actor_hierarchy_map(assembly: Any, actor_count: int) -> dict[int, dict[str, Any]]:
    """Map VTK flat actor IDs to named assembly nodes; fail if incomplete."""
    root = assembly.GetRootNode()
    mapping: dict[int, dict[str, Any]] = {}
    for node_id in assembly.GetChildNodes(root, True):
        actor_id = int(assembly.GetAttributeOrDefault(node_id, "flat_actor_id", -1))
        if actor_id < 0:
            continue
        if actor_id in mapping:
            raise ValueError(f"Duplicate flat_actor_id {actor_id} in VTK scene hierarchy")
        parent_id = int(assembly.GetParent(node_id))
        mapping[actor_id] = {
            "scene_node_name": assembly.GetNodeName(node_id) or f"actor_{actor_id}",
            "parent_node_name": (
                assembly.GetAttributeOrDefault(node_id, "parent_node_name", "")
                or (assembly.GetNodeName(parent_id) if parent_id >= 0 else "")
            ),
            "scene_node_path": assembly.GetNodePath(node_id),
            "parent_node_path": assembly.GetNodePath(parent_id) if parent_id >= 0 else "",
        }
    expected = set(range(actor_count))
    actual = set(mapping)
    if actual != expected:
        missing = sorted(expected - actual)
        unexpected = sorted(actual - expected)
        raise ValueError(
            "VTK scene hierarchy does not map every imported actor: "
            f"missing={missing[:12]}, unexpected={unexpected[:12]}, "
            f"actors={actor_count}, mapped={len(mapping)}"
        )
    return mapping


def _transform_polydata(polydata: Any, matrix_values: list[float] | None) -> Any:
    """Copy geometry after applying an optional column-major 4x4 transform."""
    if matrix_values is None:
        result = vtk.vtkPolyData()
        result.DeepCopy(polydata)
        return result
    if len(matrix_values) != 16:
        raise ValueError("world transform must contain 16 column-major values")
    matrix = vtk.vtkMatrix4x4()
    for row in range(4):
        for column in range(4):
            matrix.SetElement(row, column, float(matrix_values[column * 4 + row]))
    transform = vtk.vtkTransform()
    transform.SetMatrix(matrix)
    transform_filter = vtk.vtkTransformPolyDataFilter()
    transform_filter.SetTransform(transform)
    transform_filter.SetInputData(polydata)
    transform_filter.Update()
    result = vtk.vtkPolyData()
    result.DeepCopy(transform_filter.GetOutput())
    return result


def import_scene_actor_catalog(
    source: Path,
    *,
    world_transform_matrix_column_major: list[float] | None = None,
) -> tuple[list[SceneActor], dict[str, Any]]:
    """Import every renderable scene actor, preserving name/path/color metadata.

    Actor-local transforms are baked into the returned polydata. The optional
    policy transform is then applied once to produce canonical metres/+Y-up/
    +Z-forward geometry. The original source remains read-only.
    """
    source = Path(source).resolve()
    if not source.is_file():
        raise FileNotFoundError(source)

    renderer = vtk.vtkRenderer()
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.AddRenderer(renderer)
    importer = vtk.vtkGLTFImporter()
    importer.SetFileName(str(source))
    importer.SetRenderWindow(window)
    importer.Update()

    actors = renderer.GetActors()
    actor_count = int(actors.GetNumberOfItems())
    if actor_count == 0:
        window.Finalize()
        raise ValueError(f"glTF contains no renderable actors: {source}")
    hierarchy = importer.GetSceneHierarchy()
    if hierarchy is None:
        window.Finalize()
        raise ValueError(f"VTK did not provide a scene hierarchy for {source}")
    hierarchy_map = _actor_hierarchy_map(hierarchy, actor_count)

    records: list[SceneActor] = []
    actors.InitTraversal()
    for actor_id in range(actor_count):
        actor = actors.GetNextActor()
        if actor is None:
            window.Finalize()
            raise RuntimeError(f"VTK actor traversal ended before actor {actor_id}")
        mapper = actor.GetMapper()
        if mapper is None:
            window.Finalize()
            raise ValueError(f"VTK actor {actor_id} has no mapper")
        mapper.Update()
        input_polydata = mapper.GetInput()
        if (
            input_polydata is None
            or input_polydata.GetNumberOfPoints() == 0
            or input_polydata.GetNumberOfCells() == 0
        ):
            window.Finalize()
            raise ValueError(f"VTK actor {actor_id} has empty geometry")

        actor_matrix = actor.GetMatrix()
        actor_transform = vtk.vtkTransform()
        actor_transform.SetMatrix(actor_matrix)
        actor_filter = vtk.vtkTransformPolyDataFilter()
        actor_filter.SetTransform(actor_transform)
        actor_filter.SetInputData(input_polydata)
        actor_filter.Update()
        source_polydata = vtk.vtkPolyData()
        source_polydata.DeepCopy(actor_filter.GetOutput())
        source_bounds = [float(value) for value in source_polydata.GetBounds()]
        normalized_polydata = _transform_polydata(
            source_polydata, world_transform_matrix_column_major
        )
        normalized_bounds = [float(value) for value in normalized_polydata.GetBounds()]
        prop = actor.GetProperty()
        color = [float(value) for value in prop.GetColor()]
        rgba = [*color, float(prop.GetOpacity())]
        values = [
            [float(actor_matrix.GetElement(row, column)) for column in range(4)]
            for row in range(4)
        ]
        names = hierarchy_map[actor_id]
        records.append(SceneActor(
            actor_id=actor_id,
            scene_node_name=names["scene_node_name"],
            parent_node_name=names["parent_node_name"],
            scene_node_path=names["scene_node_path"],
            parent_node_path=names["parent_node_path"],
            source_world_matrix=values,
            vtk_rgba=rgba,
            texture_present=actor.GetTexture() is not None,
            point_count=int(source_polydata.GetNumberOfPoints()),
            cell_count=int(source_polydata.GetNumberOfCells()),
            bounds_source_frame=source_bounds,
            bounds_normalized_frame=normalized_bounds,
            polydata=normalized_polydata,
        ))
    window.Finalize()

    catalog = {
        "actor_count": len(records),
        "mapped_actor_count": len(hierarchy_map),
        "unique_scene_paths": len({item.scene_node_path for item in records}),
        "unique_parent_paths": len({item.parent_node_path for item in records}),
        "total_points": sum(item.point_count for item in records),
        "total_triangles": sum(item.cell_count for item in records),
        "named_actor_count": sum(bool(item.scene_node_name) for item in records),
        "textured_actor_count": sum(item.texture_present for item in records),
        "all_actors_have_geometry": all(item.point_count > 0 and item.cell_count > 0 for item in records),
        "hierarchy_mapping_complete": len(records) == len(hierarchy_map),
    }
    return records, catalog
