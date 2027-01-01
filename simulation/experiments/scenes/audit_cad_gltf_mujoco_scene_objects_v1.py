#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compile glTF scene objects as individually named visual-only MuJoCo geoms.

Unlike the fused-mesh inventory, this proof keeps one VTK actor/source-node as
one named MuJoCo mesh, geom and fixed body. Actor transforms and reviewed
source->glTF->project coordinate conversions are baked into per-object STL
derivatives. Scene names, source node paths, material references, display
colours and compiled placement are recorded. Collision masks remain disabled.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
from typing import Any
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import mujoco
import numpy as np
from PIL import Image
import vtk

from simulation.experiments.scenes.cad_gltf_source_frame_policy_v1 import resolve_source_frame_policy
from simulation.experiments.scenes.cad_gltf_scene_actor_catalog_v1 import (
    SceneActor,
    import_scene_actor_catalog,
)

DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_mujoco_scene_objects_v1"

# Project frame (+X forward, +Y left, +Z up) from glTF (+Y up, +Z forward,
# +X left). The permutation is right-handed and preserves lengths.
GLTF_TO_PROJECT_MATRIX_COLUMN_MAJOR = [
    0.0, 1.0, 0.0, 0.0,
    0.0, 0.0, 1.0, 0.0,
    1.0, 0.0, 0.0, 0.0,
    0.0, 0.0, 0.0, 1.0,
]


def _source_to_project_matrix(policy: dict[str, Any]) -> list[float]:
    """Compose the source->glTF provenance conversion with glTF->project."""
    source_values = policy["world_transform_matrix_column_major"]
    source_to_gltf = (
        np.eye(4, dtype=float)
        if source_values is None
        else np.asarray(source_values, dtype=float).reshape((4, 4), order="F")
    )
    gltf_to_project = np.asarray(
        GLTF_TO_PROJECT_MATRIX_COLUMN_MAJOR, dtype=float
    ).reshape((4, 4), order="F")
    return (gltf_to_project @ source_to_gltf).reshape(16, order="F").tolist()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _slug(value: str, limit: int = 68) -> str:
    slug = re.sub(r"[^A-Za-z0-9_]+", "_", value).strip("_")
    slug = re.sub(r"_+", "_", slug)
    return (slug or "unnamed")[:limit]


def _rgba_for_actor(actor: SceneActor) -> tuple[list[float], str]:
    """Use one source glTF baseColorFactor when unambiguous; else VTK display RGBA."""
    if len(actor.source_materials) == 1:
        factor = actor.source_materials[0].get("base_color_factor")
        if isinstance(factor, list) and len(factor) == 4:
            rgba = [float(value) for value in factor]
            if all(0.0 <= value <= 1.0 for value in rgba):
                return rgba, "GLTF_PBR_BASE_COLOR_FACTOR"
    return list(actor.vtk_rgba), "VTK_IMPORTED_DISPLAY_RGBA_FALLBACK"


def _compiled_geom_world_bounds(model: Any, geom_id: int, mesh_id: int) -> list[float]:
    """Reconstruct the geom's world AABB from MuJoCo's principal-frame mesh."""
    start = int(model.mesh_vertadr[mesh_id])
    count = int(model.mesh_vertnum[mesh_id])
    vertices = np.asarray(model.mesh_vert[start:start + count], dtype=float)
    if count <= 0 or vertices.size == 0:
        raise ValueError(f"MuJoCo compiled an empty mesh id {mesh_id}")
    w, x, y, z = (float(value) for value in model.geom_quat[geom_id])
    rotation = np.asarray([
        [1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w)],
        [2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w)],
        [2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y)],
    ])
    world_vertices = vertices @ rotation.T + np.asarray(model.geom_pos[geom_id], dtype=float)
    lower = world_vertices.min(axis=0)
    upper = world_vertices.max(axis=0)
    return [
        float(lower[0]), float(upper[0]),
        float(lower[1]), float(upper[1]),
        float(lower[2]), float(upper[2]),
    ]


def compile_scene_object_geoms(
    source: Path,
    *,
    root: Path = ROOT,
    scratch_dir: Path | None = None,
    render_path: Path | None = None,
    render_width: int = 1280,
    render_height: int = 800,
) -> dict[str, Any]:
    """Compile one distinct MuJoCo mesh/geom/fixed body per imported actor."""
    source = Path(source).resolve()
    root = Path(root).resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if render_width < 64 or render_height < 64:
        raise ValueError("render dimensions must be at least 64 pixels")
    source_hash_before = sha256(source)
    policy = resolve_source_frame_policy(source, root)
    source_to_project = _source_to_project_matrix(policy)
    mujoco_frame_policy = {
        **policy,
        "mujoco_target_coordinate_frame": "project: +X forward, +Y left, +Z up",
        "gltf_to_project_matrix_column_major": list(GLTF_TO_PROJECT_MATRIX_COLUMN_MAJOR),
        "source_to_mujoco_matrix_column_major": source_to_project,
    }
    actors, catalog_summary = import_scene_actor_catalog(
        source,
        world_transform_matrix_column_major=source_to_project,
    )
    if not actors or not catalog_summary["hierarchy_mapping_complete"]:
        raise RuntimeError(f"No complete scene actor catalog for {source}")

    owns_scratch = scratch_dir is None
    temp_context = tempfile.TemporaryDirectory(prefix="gltf_mujoco_scene_objects_") if owns_scratch else None
    scratch = Path(temp_context.name) if temp_context is not None else Path(scratch_dir).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    try:
        assets_xml: list[str] = []
        worldbody_xml: list[str] = []
        object_records: list[dict[str, Any]] = []
        catalog_only_records: list[dict[str, Any]] = []
        for actor in actors:
            actor_token = f"{actor.actor_id:04d}"
            semantic = _slug(actor.parent_node_name or actor.scene_node_name)
            mesh_name = f"mesh_{actor_token}_{semantic}"
            geom_name = f"geom_{actor_token}_{semantic}"
            body_name = f"object_{actor_token}_{semantic}"
            actor_modes = [int(item.get("mode", 4)) for item in actor.source_materials]
            # glTF primitive modes 4/5/6 are triangles/strips/fans. Lines and
            # points stay in the source catalogue but must not be inflated into
            # invented 3D solids or given arbitrary visual thickness.
            has_triangle_surface = (
                bool(actor_modes)
                and all(mode in {4, 5, 6} for mode in actor_modes)
                and int(actor.polydata.GetNumberOfPolys()) > 0
            )
            if not has_triangle_surface:
                catalog_only_records.append({
                    "actor_id": actor.actor_id,
                    "scene_node_name": actor.scene_node_name,
                    "parent_node_name": actor.parent_node_name,
                    "scene_node_path": actor.scene_node_path,
                    "source_node_index": actor.source_node_index,
                    "source_node_path": actor.source_node_path,
                    "source_mesh_index": actor.source_mesh_index,
                    "source_mesh_name": actor.source_mesh_name,
                    "source_primitive_count": actor.source_primitive_count,
                    "source_primitive_modes": actor_modes,
                    "source_materials": actor.source_materials,
                    "point_count": actor.point_count,
                    "line_count": int(actor.polydata.GetNumberOfLines()),
                    "polygon_count": int(actor.polydata.GetNumberOfPolys()),
                    "bounds_project_frame_m": actor.bounds_normalized_frame,
                    "compile_status": "CATALOG_ONLY_NON_TRIANGLE_PRIMITIVE",
                    "reason": "Source glTF primitive is lines/points or contains no polygon surface; no thickness/solid is invented.",
                })
                continue
            stl_name = f"scene_object_{actor_token}.stl"
            stl_path = scratch / stl_name
            writer = vtk.vtkSTLWriter()
            writer.SetFileName(str(stl_path))
            writer.SetInputData(actor.polydata)
            writer.SetFileTypeToBinary()
            if writer.Write() != 1 or not stl_path.is_file() or stl_path.stat().st_size <= 84:
                raise RuntimeError(f"VTK failed to write surface mesh for actor {actor.actor_id}")
            rgba, rgba_source = _rgba_for_actor(actor)
            rgba_text = " ".join(f"{value:.9g}" for value in rgba)
            assets_xml.append(
                f'<mesh name="{mesh_name}" file="{stl_name}" scale="1 1 1" inertia="shell"/>'
            )
            worldbody_xml.append(
                f'<body name="{body_name}" pos="0 0 0">'
                f'<geom name="{geom_name}" type="mesh" mesh="{mesh_name}" '
                f'rgba="{rgba_text}" contype="0" conaffinity="0"/>'
                '</body>'
            )
            object_records.append({
                "actor_id": actor.actor_id,
                "compile_status": "COMPILED_VISUAL_ONLY_TRIANGLE_SURFACE",
                "source_primitive_modes": actor_modes,
                "body_name": body_name,
                "geom_name": geom_name,
                "mesh_name": mesh_name,
                "stl_file": stl_name,
                "scene_node_name": actor.scene_node_name,
                "parent_node_name": actor.parent_node_name,
                "scene_node_path": actor.scene_node_path,
                "source_node_index": actor.source_node_index,
                "source_node_path": actor.source_node_path,
                "source_mesh_index": actor.source_mesh_index,
                "source_mesh_name": actor.source_mesh_name,
                "source_primitive_count": actor.source_primitive_count,
                "source_materials": actor.source_materials,
                "rgba": rgba,
                "rgba_source": rgba_source,
                "point_count": actor.point_count,
                "triangle_count": actor.cell_count,
                "bounds_project_frame_m": actor.bounds_normalized_frame,
                "source_world_matrix": actor.source_world_matrix,
                "collision_disabled": True,
            })

        xml_text = (
            '<?xml version="1.0"?>\n'
            '<mujoco model="gltf_scene_objects_visual_v1">\n'
            f'  <compiler angle="radian" meshdir="." inertiafromgeom="false"/>\n'
            f'  <visual><global offwidth="{render_width}" offheight="{render_height}"/></visual>\n'
            '  <asset>' + "".join(assets_xml) + '</asset>\n'
            '  <worldbody>' + "".join(worldbody_xml) + '</worldbody>\n'
            '</mujoco>\n'
        )
        mjcf_path = scratch / "gltf_scene_objects_visual_v1.xml"
        mjcf_path.write_text(xml_text, encoding="utf-8")
        # Syntax-check generated MJCF before entering MuJoCo's compiler.
        ET.fromstring(xml_text)
        model = mujoco.MjModel.from_xml_path(str(mjcf_path))
        compiled_actor_count = len(object_records)
        if model.nmesh != compiled_actor_count or model.ngeom != compiled_actor_count:
            raise RuntimeError(
                f"MuJoCo object cardinality mismatch: compiled_surfaces={compiled_actor_count}, "
                f"meshes={model.nmesh}, geoms={model.ngeom}"
            )
        if model.nbody != compiled_actor_count + 1:
            raise RuntimeError(
                f"MuJoCo fixed-body cardinality mismatch: expected {compiled_actor_count + 1}, got {model.nbody}"
            )

        for record in object_records:
            geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, record["geom_name"])
            mesh_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, record["mesh_name"])
            body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, record["body_name"])
            if min(geom_id, mesh_id, body_id) < 0:
                raise RuntimeError(f"MuJoCo lost object identity for actor {record['actor_id']}")
            if int(model.geom_dataid[geom_id]) != mesh_id:
                raise RuntimeError(f"MuJoCo geom/mesh association mismatch for {record['geom_name']}")
            collision_disabled = (
                int(model.geom_contype[geom_id]) == 0
                and int(model.geom_conaffinity[geom_id]) == 0
            )
            if not collision_disabled:
                raise RuntimeError(f"Visual-only collision mask failed for {record['geom_name']}")
            rgba_compiled = [float(value) for value in model.geom_rgba[geom_id]]
            compiled_world_bounds = _compiled_geom_world_bounds(model, geom_id, mesh_id)
            expected_bounds = record["bounds_project_frame_m"]
            bounds_delta = max(abs(a - b) for a, b in zip(compiled_world_bounds, expected_bounds, strict=True))
            record["compiled_geom_id"] = geom_id
            record["compiled_mesh_id"] = mesh_id
            record["compiled_body_id"] = body_id
            record["compiled_geom_rgba"] = rgba_compiled
            record["compiled_geom_pos"] = [float(value) for value in model.geom_pos[geom_id]]
            record["compiled_geom_quat"] = [float(value) for value in model.geom_quat[geom_id]]
            record["compiled_world_bounds_m"] = compiled_world_bounds
            record["compiled_world_bounds_max_abs_delta_m"] = bounds_delta
            record["compiled_world_bounds_match_vtk_within_0_1mm"] = bounds_delta <= 1e-4
            record["compiled_vertex_count"] = int(model.mesh_vertnum[mesh_id])
            record["compiled_collision_disabled"] = collision_disabled

        render_info: dict[str, Any] | None = None
        if render_path is not None:
            render_path = Path(render_path).resolve()
            render_path.parent.mkdir(parents=True, exist_ok=True)
            data = mujoco.MjData(model)
            mujoco.mj_forward(model, data)
            renderer = mujoco.Renderer(model, height=render_height, width=render_width)
            try:
                camera = mujoco.MjvCamera()
                mujoco.mjv_defaultCamera(camera)
                bounds = [record["bounds_project_frame_m"] for record in object_records]
                lower = np.asarray([
                    min(item[0] for item in bounds),
                    min(item[2] for item in bounds),
                    min(item[4] for item in bounds),
                ])
                upper = np.asarray([
                    max(item[1] for item in bounds),
                    max(item[3] for item in bounds),
                    max(item[5] for item in bounds),
                ])
                center = (lower + upper) / 2.0
                extents = upper - lower
                camera.lookat[:] = center.tolist()
                camera.distance = max(float(extents.max()) * 2.4, 0.5)
                camera.azimuth = 135.0
                camera.elevation = -24.0
                renderer.update_scene(data, camera=camera)
                pixels = np.asarray(renderer.render(), dtype=np.uint8)
                if pixels.shape != (render_height, render_width, 3) or not np.any(pixels):
                    raise RuntimeError("MuJoCo did not return a non-empty RGB render")
                Image.fromarray(pixels, mode="RGB").save(render_path)
            finally:
                renderer.close()
            render_info = {
                "path": str(render_path),
                "sha256": sha256(render_path),
                "width_px": render_width,
                "height_px": render_height,
                "format": "RGB",
                "camera_lookat_project_m": center.tolist(),
                "camera_distance_m": camera.distance,
                "camera_azimuth_deg": camera.azimuth,
                "camera_elevation_deg": camera.elevation,
            }

        source_hash_after = sha256(source)
        if source_hash_before != source_hash_after:
            raise RuntimeError(f"glTF/GLB source changed during import: {source}")

        relative = source.relative_to(root).as_posix()
        summary = {
            "schema_version": 1,
            "status": "GLTF_SCENE_OBJECTS_COMPILED_AS_SEPARATE_VISUAL_ONLY_MUJOCO_GEOMS",
            "source": relative,
            "source_sha256_before": source_hash_before,
            "source_sha256_after": source_hash_after,
            "source_unchanged": True,
            "source_frame_policy": mujoco_frame_policy,
            "mujoco_coordinate_frame": "project: +X forward, +Y left, +Z up",
            "catalog": catalog_summary,
            "mujoco_version": mujoco.__version__,
            "render": render_info,
            "rgb_render_written": render_info is not None and Path(render_info["path"]).is_file(),
            "actor_count": len(actors),
            "compiled_actor_count": compiled_actor_count,
            "catalog_only_actor_count": len(catalog_only_records),
            "catalog_only_primitive_modes": sorted({
                mode for item in catalog_only_records for mode in item["source_primitive_modes"]
            }),
            "compiled_mesh_count": int(model.nmesh),
            "compiled_geom_count": int(model.ngeom),
            "compiled_fixed_body_count": int(model.nbody - 1),
            "all_scene_paths_preserved": len({item["scene_node_path"] for item in object_records} | {item["scene_node_path"] for item in catalog_only_records}) == len(actors),
            "all_source_node_paths_preserved": len({item["source_node_path"] for item in object_records} | {item["source_node_path"] for item in catalog_only_records}) == len(actors),
            "all_object_names_unique": len({item["geom_name"] for item in object_records} | {f"catalog_{item['actor_id']:04d}_{_slug(item['parent_node_name'])}" for item in catalog_only_records}) == len(actors),
            "all_non_surface_actors_explicitly_cataloged": len(object_records) + len(catalog_only_records) == len(actors),
            "all_meshes_nonempty": all(item["compiled_vertex_count"] > 0 for item in object_records),
            "all_compiled_world_bounds_match_vtk_within_0_1mm": all(
                item["compiled_world_bounds_match_vtk_within_0_1mm"] for item in object_records
            ),
            "maximum_world_bounds_delta_m": max(
                item["compiled_world_bounds_max_abs_delta_m"] for item in object_records
            ),
            "all_geometries_visual_only": all(item["compiled_collision_disabled"] for item in object_records),
            "object_records": object_records,
            "catalog_only_records": catalog_only_records,
            "limitations": [
                "Each triangle-surface actor becomes one independent fixed MuJoCo body, mesh asset and visual geom; source lines/points remain explicitly catalogued but are not inflated into invented solids. Original parent-child transforms are baked into world-space meshes, not live joints or an editable kinematic hierarchy.",
                "The glTF node path, node/mesh/material references, display RGBA and source actor transform are retained as metadata. Geometry is converted from glTF +Y-up/+Z-forward to project +X-forward/+Y-left/+Z-up for MuJoCo; PBR roughness/metallic, texture sampling, animation, skins and cameras are not recreated in MJCF.",
                "Source material baseColorFactor is used only when one material is unambiguous; otherwise the VTK imported display RGBA is used.",
                'Each display mesh uses MuJoCo mesh inertia="shell" only so thin/non-watertight visual surfaces can be compiled; this is not a physical mass/inertia model. inertiafromgeom=false and fixed bodies prevent dynamic inertial properties from being inferred. All geoms have contype=0 and conaffinity=0, with no collision meshes, contacts, dynamics, loads, stress checks or physical validation.', 
                "VTK actor transforms and the explicit source-frame policy are baked into temporary STL derivatives; original glTF/GLB files are read-only.",
            ],
        }
        return summary
    finally:
        if temp_context is not None:
            temp_context.cleanup()


def audit_scene_objects(
    source: Path,
    *,
    root: Path = ROOT,
    output_dir: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    """Run one scene-object compilation and write a durable JSON report."""
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="gltf_mujoco_scene_audit_") as scratch:
        render_path = output_dir / f"{Path(source).stem}_scene_objects_preview_v1.png"
        result = compile_scene_object_geoms(
            source, root=root, scratch_dir=Path(scratch), render_path=render_path
        )
        report_path = output_dir / f"{Path(source).stem}_scene_objects_v1.json"
        try:
            relative_render = render_path.relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            relative_render = str(render_path)
        result["render_path"] = relative_render
        if result.get("render") is not None:
            result["render"]["path"] = relative_render
        try:
            result["report_path"] = report_path.relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            result["report_path"] = str(report_path)
        report_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = audit_scene_objects(args.source, output_dir=args.output_dir)
    print(json.dumps({key: result[key] for key in (
        "source", "actor_count", "compiled_mesh_count", "compiled_geom_count",
        "compiled_fixed_body_count", "all_scene_paths_preserved", "all_source_node_paths_preserved",
        "compiled_actor_count", "catalog_only_actor_count", "all_scene_paths_preserved", "all_source_node_paths_preserved",
        "all_object_names_unique", "all_non_surface_actors_explicitly_cataloged", "all_meshes_nonempty",
        "all_compiled_world_bounds_match_vtk_within_0_1mm", "maximum_world_bounds_delta_m",
        "all_geometries_visual_only", "rgb_render_written", "render_path", "report_path")}, indent=2))
    if not all(result[key] for key in (
        "source_unchanged", "all_scene_paths_preserved", "all_source_node_paths_preserved",
        "all_object_names_unique", "all_non_surface_actors_explicitly_cataloged", "all_meshes_nonempty",
        "all_compiled_world_bounds_match_vtk_within_0_1mm", "all_geometries_visual_only")):
        raise SystemExit(2)

if __name__ == "__main__":
    main()
