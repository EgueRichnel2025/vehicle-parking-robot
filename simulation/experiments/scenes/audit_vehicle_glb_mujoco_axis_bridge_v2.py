#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Import the aligned vehicle GLB, convert glTF Y-up to project Z-up, and render.

The glTF source is read-only. VTK actor transforms are baked, then the explicit
+90? axis conversion is applied: (x, y_up, z_lateral) -> (x, z_lateral, -y_up).
The output mesh is visual-only in MuJoCo. This proves an interchange/render
path and axis-envelope consistency, not collision, fit or vehicle mechanics.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from typing import Any

import mujoco
import numpy as np
import vtk
from PIL import Image
from vtk.util.numpy_support import vtk_to_numpy

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SOURCE_GLB = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
DEFAULT_OUTPUT = ROOT / "simulation/results/vehicle_glb_mujoco_axis_bridge_v2"
MM_TO_M = 0.001


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def import_and_bake_gltf(path: Path) -> tuple[vtk.vtkAppendPolyData, dict[str, Any]]:
    renderer = vtk.vtkRenderer()
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.AddRenderer(renderer)
    importer = vtk.vtkGLTFImporter()
    importer.SetFileName(str(path.resolve()))
    importer.SetRenderWindow(window)
    importer.Update()
    actors = renderer.GetActors()
    actors.InitTraversal()
    append = vtk.vtkAppendPolyData()
    count = points = cells = 0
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
        count += 1
        points += poly.GetNumberOfPoints()
        cells += poly.GetNumberOfCells()
    append.Update()
    bounds = tuple(float(v) for v in append.GetOutput().GetBounds())
    window.Finalize()
    if count == 0 or cells == 0:
        raise ValueError("vehicle GLB has no non-empty triangle actors")
    return append, {
        "actor_count": count,
        "point_count": points,
        "triangle_count": cells,
        "bounds_gltf_y_up": list(bounds),
        "dimensions_gltf_y_up": [bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4]],
    }


def apply_gltf_y_up_to_project_z_up(polydata: vtk.vtkPolyData) -> vtk.vtkPolyData:
    transform = vtk.vtkTransform()
    transform.RotateX(90.0)
    filter_ = vtk.vtkTransformPolyDataFilter()
    filter_.SetTransform(transform)
    filter_.SetInputData(polydata)
    filter_.Update()
    result = vtk.vtkPolyData()
    result.DeepCopy(filter_.GetOutput())
    return result


def run_axis_bridge(
    output_dir: Path,
    *,
    source_glb: Path = SOURCE_GLB,
    expected_dimensions_m: tuple[float, float, float] = (4.676, 2.050, 1.415),
    width: int = 1280,
    height: int = 800,
) -> dict[str, Any]:
    if width < 256 or height < 160:
        raise ValueError("render dimensions must be at least 256x160")
    if not source_glb.is_file():
        raise FileNotFoundError(source_glb)
    if len(expected_dimensions_m) != 3 or any(not math.isfinite(value) or value <= 0 for value in expected_dimensions_m):
        raise ValueError("expected_dimensions_m must contain three finite positive dimensions")
    source_hash_before = sha256(source_glb)
    append, gltf_info = import_and_bake_gltf(source_glb)
    z_up_mesh = apply_gltf_y_up_to_project_z_up(append.GetOutput())
    bounds = tuple(float(v) for v in z_up_mesh.GetBounds())
    dims_m = [bounds[1]-bounds[0], bounds[3]-bounds[2], bounds[5]-bounds[4]]

    output_dir.mkdir(parents=True, exist_ok=True)
    stl_path = output_dir / "elantra_coordinate_aligned_z_up_v2.stl"
    writer = vtk.vtkSTLWriter()
    writer.SetFileName(str(stl_path))
    writer.SetInputData(z_up_mesh)
    writer.SetFileTypeToBinary()
    if writer.Write() != 1:
        raise RuntimeError("failed to write converted vehicle STL")

    mjcf_path = output_dir / "elantra_coordinate_aligned_mujoco_v2.xml"
    mjcf_path.write_text(f'''<?xml version="1.0"?>
<mujoco model="elantra_coordinate_aligned_vehicle_visual_v2">
  <compiler angle="radian" meshdir="." />
  <option gravity="0 0 -9.81" timestep="0.002" />
  <visual><global offwidth="{width}" offheight="{height}" /></visual>
  <asset><mesh name="elantra_visual_mesh" file="{stl_path.name}" scale="1 1 1" /></asset>
  <worldbody>
    <light name="key" pos="5 -6 8" dir="-0.5 0.6 -1" directional="true" />
    <light name="fill" pos="-5 4 7" dir="0.4 -0.4 -1" directional="true" diffuse="0.45 0.48 0.52" />
    <geom name="floor" type="plane" pos="0 0 -0.025" size="5 5 0.1" rgba="0.18 0.20 0.22 1" contype="0" conaffinity="0" />
    <body name="vehicle_reference_body">
      <geom name="vehicle_reference_visual" type="mesh" mesh="elantra_visual_mesh" rgba="0.18 0.32 0.48 1" contype="0" conaffinity="0" group="1" />
    </body>
  </worldbody>
</mujoco>\n''', encoding="utf-8")
    model = mujoco.MjModel.from_xml_path(str(mjcf_path))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    mesh_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, "elantra_visual_mesh")
    geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "vehicle_reference_visual")
    if mesh_id < 0 or geom_id < 0 or model.nmesh != 1:
        raise RuntimeError("MuJoCo did not compile converted vehicle visual mesh")
    first = int(model.mesh_vertadr[mesh_id])
    count = int(model.mesh_vertnum[mesh_id])
    vertices = model.mesh_vert[first:first+count]
    compiled_dims = (vertices.max(axis=0) - vertices.min(axis=0)).tolist()
    expected_dims = [float(value) for value in expected_dimensions_m]
    converted_dims_m = dims_m
    tolerance_m = 0.002
    dimensions_match = all(math.isclose(a, b, rel_tol=0.0, abs_tol=tolerance_m)
                           for a, b in zip(sorted(converted_dims_m), sorted(expected_dims), strict=True))
    compiled_mesh_valid = bool(count > 0 and np.all(np.isfinite(vertices))
                               and np.all(np.max(vertices, axis=0) > np.min(vertices, axis=0)))

    renderer = mujoco.Renderer(model, height=height, width=width)
    try:
        camera = mujoco.MjvCamera()
        mujoco.mjv_defaultCamera(camera)
        camera.lookat[:] = [0.0, 0.0, 0.70]
        camera.distance = 7.2
        camera.azimuth = 135.0
        camera.elevation = -20.0
        renderer.update_scene(data, camera=camera)
        pixels = np.asarray(renderer.render(), dtype=np.uint8)
        render_path = output_dir / "elantra_coordinate_aligned_mujoco_v2.png"
        Image.fromarray(pixels, mode="RGB").save(render_path)
    finally:
        renderer.close()

    source_hash_after = sha256(source_glb)
    checks = {
        "source_glb_unchanged": source_hash_before == source_hash_after,
        "gltf_scene_has_multiple_mesh_actors": gltf_info["actor_count"] > 10,
        "gltf_source_longitudinal_axis_preserved": math.isclose(dims_m[0], gltf_info["dimensions_gltf_y_up"][0], abs_tol=1e-6),
        "gltf_y_up_converted_to_project_z_up": math.isclose(dims_m[2], gltf_info["dimensions_gltf_y_up"][1], abs_tol=1e-6)
            and math.isclose(dims_m[1], gltf_info["dimensions_gltf_y_up"][2], abs_tol=1e-6),
        "converted_mesh_matches_vehicle_map_envelope_within_2mm": dimensions_match,
        "vehicle_visual_mesh_compiled_in_mujoco": model.nmesh == 1 and mesh_id >= 0,
        "compiled_mesh_has_finite_positive_extent": compiled_mesh_valid,
        "collision_masks_disabled": int(model.geom_contype[geom_id]) == 0 and int(model.geom_conaffinity[geom_id]) == 0,
        "rgb_render_written": render_path.is_file() and pixels.shape == (height, width, 3) and int(np.count_nonzero(pixels)) > 0,
    }
    summary = {
        "schema_version": 1,
        "status": "GLB_VTK_EXPLICIT_AXIS_CONVERSION_MUJOCO_VISUAL_RENDER",
        "source_glb": str(source_glb.resolve().relative_to(ROOT.resolve())) if source_glb.resolve().is_relative_to(ROOT.resolve()) else str(source_glb.resolve()),
        "source_glb_sha256_before": source_hash_before,
        "source_glb_sha256_after": source_hash_after,
        "source_glb_unchanged": source_hash_before == source_hash_after,
        "gltf_import": gltf_info,
        "expected_dimensions_project_axes_m": expected_dims,
        "dimension_check_tolerance_m": tolerance_m,
        "axis_conversion": {
            "input": "glTF +Y-up scene coordinates",
            "output": "project Blender/vehicle map +Z-up coordinates",
            "rotation": "+90 degrees around world X",
            "point_mapping": "(x, y_gltf, z_gltf) -> (x, -z_gltf, y_gltf)",
            "coordinate_units": "metres (Blender GLB exporter stores scene dimensions in metres)",
            "converted_bounds_project_axes_m": list(bounds),
            "converted_dimensions_project_axes_m": dims_m,
        },
        "mujoco": {"version": mujoco.__version__, "mesh_vertex_count": count, "mesh_scale": [1.0, 1.0, 1.0],
                   "compiled_dimensions_m": compiled_dims, "visual_geom_collision_disabled": True},
        "render": {"path": render_path.name, "sha256": sha256(render_path),
                   "width_px": width, "height_px": height},
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "The GLB is a simplified visual vehicle reference, not OEM body/chassis CAD.",
            "The STL and MuJoCo geom are visual-only with collision disabled; no fit, contact, dynamics, load or mechanical validation is performed.",
            "MuJoCo internally reorients mesh vertices into a principal frame; its raw compiled vertex AABB is not directly comparable to the project-axis source AABB. The dimensions check is performed on the VTK mesh after explicit axis conversion, before MuJoCo compilation.",
            "The conversion validates the aggregate vehicle visual envelope; it does not independently validate every named axle datum or platform pose.",
            "The GLB export already encodes Blender scene dimensions in metres; the MJCF mesh scale is therefore 1:1, not the millimetre-to-metre 0.001 used for CAD STL exports.",
            "The 2 mm check is an import consistency screen, not an OEM tolerance or manufacturing tolerance.",
        ],
    }
    (output_dir / "vehicle_glb_mujoco_axis_bridge_summary_v2.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--source", type=Path, default=SOURCE_GLB)
    parser.add_argument("--expected-dimensions-m", type=float, nargs=3,
                        default=(4.676, 2.050, 1.415), metavar=("LENGTH", "WIDTH", "HEIGHT"))
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=800)
    args = parser.parse_args()
    summary = run_axis_bridge(args.output_dir, source_glb=args.source,
                              expected_dimensions_m=tuple(args.expected_dimensions_m),
                              width=args.width, height=args.height)
    print(json.dumps({"gltf_import": summary["gltf_import"], "axis_conversion": summary["axis_conversion"],
                      "checks": summary["checks"], "all_checks_passed": summary["all_checks_passed"]}, indent=2))
    if not summary["all_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
