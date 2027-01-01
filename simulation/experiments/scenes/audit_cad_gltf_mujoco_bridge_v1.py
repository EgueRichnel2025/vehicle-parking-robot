#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit a CAD glTF scene through VTK, STL, MJCF and a MuJoCo RGB render.

The glTF source is read-only. VTK scene actors are baked into one derived STL
in the output directory; that mesh is visual-only in MuJoCo. No collision,
dynamics, CAD feature reconstruction or physical validation is performed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

import numpy as np
from PIL import Image
import vtk
from vtk.util.numpy_support import vtk_to_numpy

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted.gltf"
DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_mujoco_bridge_v1"
MM_TO_M = 0.001


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def import_gltf_scene(
    source: Path,
    *,
    world_transform_matrix_column_major: list[float] | None = None,
) -> tuple[Any, dict[str, Any]]:
    renderer = vtk.vtkRenderer()
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.AddRenderer(renderer)
    importer = vtk.vtkGLTFImporter()
    importer.SetFileName(str(source.resolve()))
    importer.SetRenderWindow(window)
    importer.Update()

    actors = renderer.GetActors()
    actors.InitTraversal()
    append = vtk.vtkAppendPolyData()
    actor_count = point_count = cell_count = 0
    while True:
        actor = actors.GetNextActor()
        if actor is None:
            break
        mapper = actor.GetMapper()
        if mapper is None:
            continue
        mapper.Update()
        poly = mapper.GetInput()
        if poly is None or poly.GetNumberOfPoints() == 0 or poly.GetNumberOfCells() == 0:
            continue
        transform = vtk.vtkTransform()
        transform.SetMatrix(actor.GetMatrix())
        bake = vtk.vtkTransformPolyDataFilter()
        bake.SetTransform(transform)
        bake.SetInputData(poly)
        bake.Update()
        append.AddInputData(bake.GetOutput())
        actor_count += 1
        point_count += poly.GetNumberOfPoints()
        cell_count += poly.GetNumberOfCells()
    append.Update()
    native_bounds = tuple(float(v) for v in append.GetOutput().GetBounds())
    geometry = append
    if world_transform_matrix_column_major is not None:
        if len(world_transform_matrix_column_major) != 16:
            raise ValueError("world transform must contain a 4x4 column-major matrix")
        matrix = vtk.vtkMatrix4x4()
        for row in range(4):
            for column in range(4):
                matrix.SetElement(row, column, float(world_transform_matrix_column_major[column * 4 + row]))
        transform = vtk.vtkTransform()
        transform.SetMatrix(matrix)
        transform_filter = vtk.vtkTransformPolyDataFilter()
        transform_filter.SetTransform(transform)
        transform_filter.SetInputConnection(append.GetOutputPort())
        transform_filter.Update()
        transformed_append = vtk.vtkAppendPolyData()
        transformed_append.AddInputData(transform_filter.GetOutput())
        transformed_append.Update()
        geometry = transformed_append
    bounds = tuple(float(v) for v in geometry.GetOutput().GetBounds())
    window.Finalize()
    if actor_count == 0 or cell_count == 0:
        raise ValueError(f"glTF contains no importable triangle actors: {source}")
    dimensions = [bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4]]
    return geometry, {
        "actor_count": actor_count,
        "point_count_before_merge": point_count,
        "cell_count_before_merge": cell_count,
        "scene_bounds_source_units": list(native_bounds),
        "scene_dimensions_source_units": [native_bounds[1]-native_bounds[0], native_bounds[3]-native_bounds[2], native_bounds[5]-native_bounds[4]],
        "scene_bounds_after_policy_transform": list(bounds),
        "scene_dimensions_after_policy_transform": dimensions,
    }


def run_bridge(source: Path, output_dir: Path, *, width: int = 960, height: int = 640) -> dict[str, Any]:
    if width < 64 or height < 64:
        raise ValueError("render dimensions must be at least 64 pixels")
    if not source.is_file():
        raise FileNotFoundError(source)
    import mujoco

    source_hash_before = sha256(source)
    append, scene = import_gltf_scene(source)
    output_dir.mkdir(parents=True, exist_ok=True)
    stl_path = output_dir / "cad_gltf_scene_merged_v1.stl"
    writer = vtk.vtkSTLWriter()
    writer.SetFileName(str(stl_path))
    writer.SetInputConnection(append.GetOutputPort())
    writer.SetFileTypeToBinary()
    if writer.Write() != 1:
        raise RuntimeError("VTK failed to write derived STL")

    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(stl_path))
    reader.Update()
    mesh = reader.GetOutput()
    bounds = tuple(float(v) for v in mesh.GetBounds())
    source_dims = [bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4]]
    mjcf = output_dir / "cad_gltf_scene_mujoco_probe_v1.xml"
    mjcf.write_text(f'''<?xml version="1.0"?>
<mujoco model="cad_gltf_visual_bridge_v1">
  <compiler angle="radian" meshdir="." />
  <visual><global offwidth="{width}" offheight="{height}" /></visual>
  <asset><mesh name="gltf_scene_mesh" file="{stl_path.name}" scale="0.001 0.001 0.001" /></asset>
  <worldbody>
    <light pos="1 -2 3" dir="-1 2 -3" directional="true" />
    <geom name="floor" type="plane" pos="0 0 -0.01" size="2 2 0.1" rgba="0.18 0.20 0.22 1" contype="0" conaffinity="0" />
    <body name="cad_gltf_body"><geom name="cad_gltf_visual" type="mesh" mesh="gltf_scene_mesh" rgba="0.20 0.38 0.58 1" contype="0" conaffinity="0" /></body>
  </worldbody>
</mujoco>\n''', encoding="utf-8")
    model = mujoco.MjModel.from_xml_path(str(mjcf))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    mid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, "gltf_scene_mesh")
    gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "cad_gltf_visual")
    if mid < 0 or gid < 0:
        raise RuntimeError("MuJoCo did not compile imported glTF mesh")
    start, count = int(model.mesh_vertadr[mid]), int(model.mesh_vertnum[mid])
    vertices = model.mesh_vert[start:start+count]
    compiled_dims = (vertices.max(axis=0)-vertices.min(axis=0)).tolist()
    dims_match = all(math.isclose(a, b*MM_TO_M, rel_tol=0, abs_tol=1e-2)
                     for a, b in zip(sorted(compiled_dims), sorted(source_dims), strict=True))
    renderer = mujoco.Renderer(model, height=height, width=width)
    try:
        camera = mujoco.MjvCamera(); mujoco.mjv_defaultCamera(camera)
        camera.lookat[:] = [0.31, 0.192, 0.045]
        camera.distance = 1.5; camera.azimuth = 135; camera.elevation = -25
        renderer.update_scene(data, camera=camera)
        pixels = np.asarray(renderer.render(), dtype=np.uint8)
        render_path = output_dir / "cad_gltf_scene_mujoco_rgb_v1.png"
        Image.fromarray(pixels, mode="RGB").save(render_path)
    finally:
        renderer.close()
    source_hash_after = sha256(source)
    checks = {
        "gltf_source_unchanged": source_hash_before == source_hash_after,
        "multiple_scene_actors_imported": scene["actor_count"] > 1,
        "triangle_mesh_exported": mesh.GetNumberOfCells() > 0,
        "mesh_compiled_in_mujoco": model.nmesh == 1 and mid >= 0,
        "compiled_dimensions_match_source_mm_to_m_with_10mm_aabb_tolerance": dims_match,
        "visual_geom_collision_disabled": int(model.geom_contype[gid]) == 0 and int(model.geom_conaffinity[gid]) == 0,
        "rgb_render_written": render_path.is_file() and pixels.shape == (height, width, 3) and int(np.count_nonzero(pixels)) > 0,
    }
    summary = {
        "schema_version": 1,
        "status": "GLTF_SCENE_TO_VISUAL_ONLY_MUJOCO_RGB_BRIDGE_AUDIT",
        "source_gltf": str(source.resolve().relative_to(ROOT)) if source.resolve().is_relative_to(ROOT) else str(source.resolve()),
        "source_gltf_sha256_before": source_hash_before,
        "source_gltf_sha256_after": source_hash_after,
        "source_units_assumed": "mm; verified only by comparison with exported envelope dimensions, not embedded glTF metadata",
        "vtk_version": vtk.vtkVersion.GetVTKVersion(),
        "scene": scene,
        "merged_stl": {"path": stl_path.name, "sha256": sha256(stl_path), "triangle_count": int(mesh.GetNumberOfCells()), "bounds": list(bounds), "dimensions": source_dims},
        "mujoco_version": mujoco.__version__,
        "mjcf": {"path": mjcf.name, "sha256": sha256(mjcf), "mesh_scale": [MM_TO_M]*3, "compiled_dimensions_m": compiled_dims},
        "render": {"path": render_path.name, "sha256": sha256(render_path), "width_px": width, "height_px": height},
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "glTF actor meshes are flattened into one derived STL; scene hierarchy, names, materials and animation are not preserved in MJCF.",
            "Millimetres are an explicit project convention for this selected CAD export, not a unit inferred from glTF metadata.",
            "The imported mesh is visual-only; no collision geometry, contact, dynamics, load or mechanical validation is performed.",
            "The 10 mm dimension-screen tolerance covers axis-aligned bounding-box changes after MuJoCo principal-frame reorientation; it is not a dimensional or manufacturing tolerance.",
            "This bridge does not reconstruct editable parametric CAD or export MuJoCo state back to CAD/glTF.",
        ],
    }
    (output_dir / "cad_gltf_mujoco_bridge_summary_v1.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return summary


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    p.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    p.add_argument("--width", type=int, default=960); p.add_argument("--height", type=int, default=640)
    a = p.parse_args(); result = run_bridge(a.source, a.output_dir, width=a.width, height=a.height)
    print(json.dumps({"scene": result["scene"], "merged_stl": result["merged_stl"], "checks": result["checks"], "all_checks_passed": result["all_checks_passed"]}, indent=2))
    if not result["all_checks_passed"]: raise SystemExit(2)

if __name__ == "__main__": main()
