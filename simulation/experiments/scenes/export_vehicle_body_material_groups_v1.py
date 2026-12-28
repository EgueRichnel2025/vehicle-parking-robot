#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Export a GLB visual mesh into VTK appearance groups and compile in MuJoCo.

The input GLB is read-only. Actor transforms are baked and the glTF +Y-up
coordinates are explicitly mapped to the project +Z-up frame. Each distinct
VTK actor colour/opacity becomes its own STL and MuJoCo visual geom, preserving
coarse material appearance while intentionally dropping PBR textures.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any

import mujoco
import numpy as np
import vtk
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / "cad/exports/vehicle/elantra_se_2025_body_only_visual_v1.glb"
DEFAULT_OUTPUT = ROOT / "simulation/results/vehicle_body_material_bridge_v1"
DEFAULT_DIMENSIONS_M = (4.6761403, 2.05, 1.09753)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def import_appearance_groups(source: Path) -> tuple[dict[tuple[float, ...], dict[str, Any]], dict[str, Any]]:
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
    groups: dict[tuple[float, ...], dict[str, Any]] = {}
    actor_count = point_count = cell_count = 0
    all_bounds: list[tuple[float, ...]] = []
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
        color = tuple(float(value) for value in actor.GetProperty().GetColor())
        opacity = float(actor.GetProperty().GetOpacity())
        key = tuple(round(value, 6) for value in (*color, opacity))
        transform = vtk.vtkTransform()
        transform.SetMatrix(actor.GetMatrix())
        bake = vtk.vtkTransformPolyDataFilter()
        bake.SetTransform(transform)
        bake.SetInputData(poly)
        bake.Update()
        if key not in groups:
            groups[key] = {
                "append": vtk.vtkAppendPolyData(),
                "rgba": [*color, opacity],
                "actor_count": 0,
                "point_count": 0,
                "cell_count": 0,
            }
        group = groups[key]
        group["append"].AddInputData(bake.GetOutput())
        group["actor_count"] += 1
        group["point_count"] += int(poly.GetNumberOfPoints())
        group["cell_count"] += int(poly.GetNumberOfCells())
        actor_count += 1
        point_count += int(poly.GetNumberOfPoints())
        cell_count += int(poly.GetNumberOfCells())
        all_bounds.append(tuple(float(value) for value in actor.GetBounds()))
    window.Finalize()
    if actor_count == 0 or cell_count == 0 or not groups:
        raise ValueError(f"GLB contains no importable actor geometry: {source}")

    for group in groups.values():
        group["append"].Update()
        transformed = vtk.vtkTransform()
        transformed.RotateX(90.0)
        bake = vtk.vtkTransformPolyDataFilter()
        bake.SetTransform(transformed)
        bake.SetInputConnection(group["append"].GetOutputPort())
        bake.Update()
        polydata = vtk.vtkPolyData()
        polydata.DeepCopy(bake.GetOutput())
        group["polydata_project_z_up"] = polydata
        group.pop("append")

    bounds = [min(item[axis] for item in all_bounds) for axis in (0, 2, 4)] + [
        max(item[axis] for item in all_bounds) for axis in (1, 3, 5)
    ]
    bounds = [bounds[0], bounds[3], bounds[1], bounds[4], bounds[2], bounds[5]]
    # The source mesh groups have already had actor matrices baked.
    project_axis_bounds = [
        [float(group["polydata_project_z_up"].GetBounds()[axis])
         for group in groups.values()]
        for axis in range(6)
    ]
    combined_bounds = [
        min(project_axis_bounds[0]), max(project_axis_bounds[1]),
        min(project_axis_bounds[2]), max(project_axis_bounds[3]),
        min(project_axis_bounds[4]), max(project_axis_bounds[5]),
    ]
    return groups, {
        "actor_count": actor_count,
        "point_count_before_merge": point_count,
        "triangle_count_before_merge": cell_count,
        "appearance_group_count": len(groups),
        "source_bounds_gltf_y_up": bounds,
        "converted_bounds_project_z_up": combined_bounds,
        "converted_dimensions_project_z_up_m": [
            combined_bounds[1] - combined_bounds[0],
            combined_bounds[3] - combined_bounds[2],
            combined_bounds[5] - combined_bounds[4],
        ],
    }


def run_export(source: Path, output_dir: Path, expected_dimensions_m: tuple[float, float, float] = DEFAULT_DIMENSIONS_M,
               *, width: int = 960, height: int = 540) -> dict[str, Any]:
    if width < 256 or height < 160:
        raise ValueError("render dimensions must be at least 256x160")
    if len(expected_dimensions_m) != 3 or any(not math.isfinite(v) or v <= 0 for v in expected_dimensions_m):
        raise ValueError("expected_dimensions_m must contain three finite positive values")
    if not source.is_file():
        raise FileNotFoundError(source)
    source_hash_before = sha256(source)
    groups, import_info = import_appearance_groups(source)
    output_dir.mkdir(parents=True, exist_ok=True)

    group_records = []
    for index, (appearance, group) in enumerate(sorted(groups.items(), key=lambda item: item[0])):
        stl_name = f"vehicle_body_visual_appearance_{index:02d}.stl"
        stl_path = output_dir / stl_name
        writer = vtk.vtkSTLWriter()
        writer.SetFileName(str(stl_path))
        writer.SetInputData(group["polydata_project_z_up"])
        writer.SetFileTypeToBinary()
        if writer.Write() != 1:
            raise RuntimeError(f"VTK failed to write visual appearance group {index}")
        bounds = tuple(float(v) for v in group["polydata_project_z_up"].GetBounds())
        group_records.append({
            "mesh_name": f"vehicle_body_appearance_{index:02d}",
            "geom_name": f"vehicle_body_appearance_geom_{index:02d}",
            "file": stl_name,
            "file_sha256": sha256(stl_path),
            "rgba": group["rgba"],
            "actor_count": group["actor_count"],
            "point_count_before_merge": group["point_count"],
            "triangle_count_before_merge": group["cell_count"],
            "stl_triangle_count": int(group["polydata_project_z_up"].GetNumberOfCells()),
            "bounds_project_z_up_m": list(bounds),
        })

    assets = "\n".join(
        f'    <mesh name="{item["mesh_name"]}" file="{item["file"]}" scale="1 1 1" />'
        for item in group_records
    )
    geoms = "\n".join(
        f'      <geom name="{item["geom_name"]}" type="mesh" mesh="{item["mesh_name"]}" '
        f'rgba="{" ".join(f"{v:.6f}" for v in item["rgba"])}" contype="0" conaffinity="0" group="1" />'
        for item in group_records
    )
    mjcf_path = output_dir / "vehicle_body_material_groups_mujoco_v1.xml"
    mjcf_path.write_text(f'''<?xml version="1.0"?>
<mujoco model="vehicle_body_material_groups_v1">
  <compiler angle="radian" meshdir="." />
  <visual><global offwidth="{width}" offheight="{height}" /></visual>
  <asset>
{assets}
  </asset>
  <worldbody>
    <light name="key" pos="5 -6 8" dir="-0.5 0.6 -1" directional="true" />
    <light name="fill" pos="-5 4 7" dir="0.4 -0.4 -1" directional="true" diffuse="0.45 0.48 0.52" />
    <geom name="floor" type="plane" pos="0 0 -0.025" size="5 5 0.1" rgba="0.18 0.20 0.22 1" contype="0" conaffinity="0" />
    <body name="vehicle_body_visual">
{geoms}
    </body>
  </worldbody>
</mujoco>\n''', encoding="utf-8")
    model = mujoco.MjModel.from_xml_path(str(mjcf_path))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    mesh_valid = len(group_records) == model.nmesh
    collision_disabled = True
    compiled_meshes = []
    for item in group_records:
        mesh_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, item["mesh_name"])
        geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, item["geom_name"])
        if mesh_id < 0 or geom_id < 0:
            mesh_valid = False
            continue
        start = int(model.mesh_vertadr[mesh_id])
        count = int(model.mesh_vertnum[mesh_id])
        vertices = model.mesh_vert[start:start+count]
        valid = count > 0 and np.all(np.isfinite(vertices)) and np.all(np.max(vertices, axis=0) > np.min(vertices, axis=0))
        disabled = int(model.geom_contype[geom_id]) == 0 and int(model.geom_conaffinity[geom_id]) == 0
        mesh_valid = mesh_valid and bool(valid)
        collision_disabled = collision_disabled and disabled
        compiled_meshes.append({"mesh_name": item["mesh_name"], "vertex_count": count,
                                "geom_collision_disabled": disabled})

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
        render_path = output_dir / "vehicle_body_material_groups_mujoco_v1.png"
        Image.fromarray(pixels, mode="RGB").save(render_path)
    finally:
        renderer.close()

    source_hash_after = sha256(source)
    converted_dimensions = import_info["converted_dimensions_project_z_up_m"]
    tolerance_m = 0.002
    dimensions_match = all(math.isclose(a, b, rel_tol=0.0, abs_tol=tolerance_m)
                           for a, b in zip(sorted(converted_dimensions), sorted(expected_dimensions_m), strict=True))
    checks = {
        "source_glb_unchanged": source_hash_before == source_hash_after,
        "multiple_actors_imported": import_info["actor_count"] > 1,
        "appearance_groups_preserved": len(group_records) >= 2,
        "all_group_meshes_compiled_in_mujoco": mesh_valid,
        "all_group_geoms_collision_disabled": collision_disabled,
        "converted_dimensions_match_expected_within_2mm": dimensions_match,
        "render_written": render_path.is_file() and pixels.shape == (height, width, 3) and int(np.count_nonzero(pixels)) > 0,
    }
    manifest_path = output_dir / "vehicle_body_visual_material_manifest_v1.json"
    manifest = {
        "schema_version": 1,
        "status": "BODY_VISUAL_MATERIAL_GROUPS_FOR_MUJOCO",
        "source_glb": str(source.resolve().relative_to(ROOT.resolve())) if source.resolve().is_relative_to(ROOT.resolve()) else str(source.resolve()),
        "source_glb_sha256_before": source_hash_before,
        "source_glb_sha256_after": source_hash_after,
        "source_glb_unchanged": source_hash_before == source_hash_after,
        "axis_conversion": "glTF +Y-up to project +Z-up via +90deg rotation around X; (x,y,z)->(x,-z,y)",
        "coordinate_units": "metres",
        "assets": group_records,
        "all_assets_visual_only": True,
        "all_assets_collision_disabled": collision_disabled,
        "expected_dimensions_project_z_up_m": list(expected_dimensions_m),
        "converted_dimensions_project_z_up_m": converted_dimensions,
        "dimension_check_tolerance_m": tolerance_m,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = {
        "schema_version": 1,
        "status": "GLB_VTK_APPEARANCE_GROUPS_MUJOCO_VISUAL_COMPILE",
        "source_glb": manifest["source_glb"],
        "source_glb_sha256_before": source_hash_before,
        "source_glb_sha256_after": source_hash_after,
        "gltf_import": import_info,
        "appearance_groups": group_records,
        "mujoco": {"version": mujoco.__version__, "compiled_mesh_count": int(model.nmesh),
                   "compiled_meshes": compiled_meshes, "collision_disabled": collision_disabled},
        "manifest": manifest_path.name,
        "mjcf": {"path": mjcf_path.name, "sha256": sha256(mjcf_path)},
        "render": {"path": render_path.name, "sha256": sha256(render_path), "width_px": width, "height_px": height},
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "Only actor base colour and opacity are retained; PBR textures, normal maps and detailed material physics are not represented.",
            "This is a visual-only asset. Every geom has collision masks disabled; no contact, dynamics, load, fit or physical test is performed.",
            "Source dimensions and axis mapping are asset interchange checks, not OEM metrology or manufacturing tolerances.",
        ],
    }
    (output_dir / "vehicle_body_material_groups_summary_v1.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    cli = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--expected-dimensions-m", type=float, nargs=3, default=DEFAULT_DIMENSIONS_M)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    args = parser.parse_args(cli)
    result = run_export(args.source, args.output_dir, tuple(args.expected_dimensions_m),
                        width=args.width, height=args.height)
    print(json.dumps({"actor_count": result["gltf_import"]["actor_count"],
                      "appearance_group_count": len(result["appearance_groups"]),
                      "compiled_mesh_count": result["mujoco"]["compiled_mesh_count"],
                      "checks": result["checks"], "all_checks_passed": result["all_checks_passed"]}, indent=2))
    if not result["all_checks_passed"]:
        raise SystemExit(2)

if __name__ == "__main__": main()
