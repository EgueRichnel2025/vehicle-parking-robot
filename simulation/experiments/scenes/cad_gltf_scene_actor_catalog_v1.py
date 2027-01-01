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

from simulation.experiments.scenes.cad_gltf_source_frame_policy_v1 import read_gltf_document


@dataclass
class SceneActor:
    """One renderable glTF node mapped to its VTK actor and geometry."""

    actor_id: int
    scene_node_name: str
    parent_node_name: str
    scene_node_path: str
    parent_node_path: str
    source_node_index: int
    source_node_path: str
    source_node_transform: dict[str, Any]
    source_mesh_index: int | None
    source_mesh_name: str
    source_primitive_count: int
    source_materials: list[dict[str, Any]]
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
            "source_node_index": self.source_node_index,
            "source_node_path": self.source_node_path,
            "source_node_transform": self.source_node_transform,
            "source_mesh_index": self.source_mesh_index,
            "source_mesh_name": self.source_mesh_name,
            "source_primitive_count": self.source_primitive_count,
            "source_primitive_modes": [int(item.get("mode", 4)) for item in self.source_materials],
            "source_materials": self.source_materials,
            "source_world_matrix": self.source_world_matrix,
            "vtk_rgba": self.vtk_rgba,
            "texture_present": self.texture_present,
            "point_count": self.point_count,
            "cell_count": self.cell_count,
            "line_count": int(self.polydata.GetNumberOfLines()),
            "polygon_count": int(self.polydata.GetNumberOfPolys()),
            "vertex_cell_count": int(self.polydata.GetNumberOfVerts()),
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




def _source_node_catalog(source: Path) -> dict[str, list[dict[str, Any]]]:
    """Index active glTF scene nodes by name, retaining mesh/material provenance."""
    document = read_gltf_document(source)
    nodes = document.get("nodes", [])
    meshes = document.get("meshes", [])
    materials = document.get("materials", [])
    scenes = document.get("scenes", [])
    if not isinstance(nodes, list) or not isinstance(meshes, list) or not isinstance(materials, list):
        raise ValueError(f"Invalid glTF node/mesh/material arrays: {source}")
    if scenes:
        scene_index = int(document.get("scene", 0))
        if scene_index < 0 or scene_index >= len(scenes):
            raise ValueError(f"Default scene index {scene_index} is outside scene array: {source}")
        roots = scenes[scene_index].get("nodes", [])
    else:
        child_ids = {int(child) for node in nodes for child in node.get("children", [])}
        roots = [index for index in range(len(nodes)) if index not in child_ids]
    by_name: dict[str, list[dict[str, Any]]] = {}
    visited: set[int] = set()

    def visit(index: int, parent_path: str, ancestry: frozenset[int]) -> None:
        if not isinstance(index, int) or index < 0 or index >= len(nodes):
            raise ValueError(f"glTF scene references invalid node index {index}: {source}")
        if index in ancestry:
            raise ValueError(f"Cycle detected in glTF node hierarchy at node {index}: {source}")
        if index in visited:
            raise ValueError(f"glTF node {index} is referenced more than once in active scene: {source}")
        visited.add(index)
        node = nodes[index]
        name = str(node.get("name") or f"node_{index}")
        path = f"{parent_path}/{name}"
        mesh_index = node.get("mesh")
        mesh_record = meshes[mesh_index] if isinstance(mesh_index, int) and 0 <= mesh_index < len(meshes) else None
        if mesh_index is not None and mesh_record is None:
            raise ValueError(f"glTF node {index} references invalid mesh {mesh_index}: {source}")
        primitive_records = []
        for primitive_index, primitive in enumerate(mesh_record.get("primitives", []) if mesh_record else []):
            material_index = primitive.get("material")
            material = materials[material_index] if isinstance(material_index, int) and 0 <= material_index < len(materials) else None
            if material_index is not None and material is None:
                raise ValueError(f"glTF primitive references invalid material {material_index}: {source}")
            pbr = material.get("pbrMetallicRoughness", {}) if material else {}
            primitive_records.append({
                "primitive_index": primitive_index,
                "mode": int(primitive.get("mode", 4)),
                "material_index": material_index,
                "material_name": material.get("name", "") if material else "",
                "base_color_factor": pbr.get("baseColorFactor") if isinstance(pbr, dict) else None,
                "texture_info_present": bool(pbr.get("baseColorTexture")) if isinstance(pbr, dict) else False,
            })
        record = {
            "node_index": index,
            "node_name": name,
            "node_path": path,
            "node_transform": {
                key: node[key] for key in ("matrix", "translation", "rotation", "scale") if key in node
            },
            "mesh_index": mesh_index,
            "mesh_name": mesh_record.get("name", "") if mesh_record else "",
            "primitive_count": len(primitive_records),
            "primitives": primitive_records,
        }
        # vtkDataAssembly sanitizes glTF node names for XML-safe node labels
        # (for example, "-0.36" becomes "036"). Resolve by the same rule,
        # while retaining the untouched original name/path in the record.
        assembly_name = vtk.vtkDataAssembly.MakeValidNodeName(name)
        by_name.setdefault(assembly_name, []).append(record)
        for child in node.get("children", []):
            visit(int(child), path, ancestry | {index})

    for root in roots:
        visit(int(root), "", frozenset())
    if not visited:
        raise ValueError(f"glTF default scene has no reachable nodes: {source}")
    return by_name


def _resolve_source_node(
    source_nodes: dict[str, list[dict[str, Any]]], hierarchy_record: dict[str, Any], actor_id: int
) -> dict[str, Any]:
    """Join a VTK hierarchy actor to one unique glTF node by preserved name."""
    for key in (hierarchy_record["parent_node_name"], hierarchy_record["scene_node_name"]):
        if not key:
            continue
        assembly_name = vtk.vtkDataAssembly.MakeValidNodeName(key)
        matches = source_nodes.get(assembly_name, [])
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise ValueError(f"Actor {actor_id} maps to ambiguous glTF node name {key!r}")
    raise ValueError(
        f"Actor {actor_id} ({hierarchy_record['scene_node_path']}) cannot be mapped to a glTF source node"
    )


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
    source_nodes = _source_node_catalog(source)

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
        source_node = _resolve_source_node(source_nodes, names, actor_id)
        records.append(SceneActor(
            actor_id=actor_id,
            scene_node_name=names["scene_node_name"],
            parent_node_name=names["parent_node_name"],
            scene_node_path=names["scene_node_path"],
            parent_node_path=names["parent_node_path"],
            source_node_index=source_node["node_index"],
            source_node_path=source_node["node_path"],
            source_node_transform=source_node["node_transform"],
            source_mesh_index=source_node["mesh_index"],
            source_mesh_name=source_node["mesh_name"],
            source_primitive_count=source_node["primitive_count"],
            source_materials=source_node["primitives"],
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
        "source_mesh_actor_count": sum(item.source_mesh_index is not None for item in records),
        "source_primitive_count": sum(item.source_primitive_count for item in records),
        "source_material_assignment_count": sum(
            sum(material["material_index"] is not None for material in item.source_materials)
            for item in records
        ),
        "all_actors_have_geometry": all(item.point_count > 0 and item.cell_count > 0 for item in records),
        "hierarchy_mapping_complete": len(records) == len(hierarchy_map),
    }
    return records, catalog
