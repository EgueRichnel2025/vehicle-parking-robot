#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Import one CAD-exported STL into MuJoCo and render a reproducible preview.

The input STL is treated as millimetres and scaled explicitly to metres in
MJCF. The source CAD export is read-only. The compiled mesh is visual-only;
this probe does not validate collision geometry or robot mechanics.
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

import numpy as np
from PIL import Image
import vtk

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SOURCE_STL = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted.stl"
DEFAULT_OUTPUT = ROOT / "simulation/results/cad_to_mujoco_bridge_v1"
DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 720
MM_TO_M = 0.001


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative_or_absolute(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def _build_probe_mjcf(output_dir: Path, meshdir: str, width: int, height: int) -> str:
    return f'''<?xml version="1.0" encoding="utf-8"?>
<mujoco model="cad_stl_import_probe_v1">
  <compiler angle="radian" meshdir="{meshdir}" />
  <option gravity="0 0 -9.81" timestep="0.002" />
  <visual><global offwidth="{width}" offheight="{height}" /></visual>
  <asset>
    <mesh name="cad_robot_mesh" file="{SOURCE_STL.name}" scale="0.001 0.001 0.001" />
  </asset>
  <worldbody>
    <light name="probe_key_light" pos="1 -2 3" dir="-1 2 -3" directional="true" />
    <geom name="probe_floor" type="plane" pos="0 0 -0.005" size="2 2 0.1"
          rgba="0.18 0.20 0.22 1" contype="0" conaffinity="0" />
    <body name="cad_robot_body" pos="0 0 0">
      <geom name="cad_robot_visual" type="mesh" mesh="cad_robot_mesh"
            rgba="0.20 0.38 0.58 1" contype="0" conaffinity="0" group="1" />
    </body>
  </worldbody>
</mujoco>
'''


def run_import_render_probe(
    output_dir: Path,
    *,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
) -> dict[str, Any]:
    if width < 64 or height < 64:
        raise ValueError("render dimensions must be at least 64 pixels")
    if not SOURCE_STL.is_file():
        raise FileNotFoundError(SOURCE_STL)

    import mujoco

    source_hash_before = _sha256(SOURCE_STL)
    stl_reader = vtk.vtkSTLReader()
    stl_reader.SetFileName(str(SOURCE_STL))
    stl_reader.Update()
    stl_mesh = stl_reader.GetOutput()
    if stl_mesh.GetNumberOfPoints() == 0 or stl_mesh.GetNumberOfCells() == 0:
        raise ValueError("CAD STL has no readable surface points or triangles")
    source_bounds = tuple(float(value) for value in stl_mesh.GetBounds())
    source_dimensions_mm = [
        source_bounds[1] - source_bounds[0],
        source_bounds[3] - source_bounds[2],
        source_bounds[5] - source_bounds[4],
    ]

    output_dir.mkdir(parents=True, exist_ok=True)
    model_xml = output_dir / "cad_robot_stl_import_probe_v1.xml"
    meshdir = os.path.relpath(SOURCE_STL.parent.resolve(), output_dir.resolve())
    model_xml.write_text(_build_probe_mjcf(output_dir, meshdir, width, height), encoding="utf-8")

    model = mujoco.MjModel.from_xml_path(str(model_xml))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    mesh_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, "cad_robot_mesh")
    geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "cad_robot_visual")
    if mesh_id < 0 or geom_id < 0:
        raise RuntimeError("MuJoCo did not compile the requested named CAD mesh and visual geom")

    vertex_start = int(model.mesh_vertadr[mesh_id])
    vertex_count = int(model.mesh_vertnum[mesh_id])
    compiled_vertices = model.mesh_vert[vertex_start:vertex_start + vertex_count]
    compiled_bounds = [
        [float(value) for value in compiled_vertices.min(axis=0)],
        [float(value) for value in compiled_vertices.max(axis=0)],
    ]
    compiled_dimensions_m = [
        compiled_bounds[1][axis] - compiled_bounds[0][axis] for axis in range(3)
    ]
    expected_dimensions_m = [value * MM_TO_M for value in source_dimensions_mm]
    dimensions_match = all(
        math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6)
        for actual, expected in zip(
            sorted(compiled_dimensions_m), sorted(expected_dimensions_m), strict=True
        )
    )

    # MuJoCo may rotate mesh vertices into a principal frame at compile time;
    # compare sorted extents and use the viewer's geom transform for rendering.
    renderer = mujoco.Renderer(model, height=height, width=width)
    try:
        camera = mujoco.MjvCamera()
        mujoco.mjv_defaultCamera(camera)
        camera.lookat[:] = (0.0, 0.0, 0.045)
        camera.distance = 1.35
        camera.azimuth = 135.0
        camera.elevation = -25.0
        renderer.update_scene(data, camera=camera)
        pixels = np.asarray(renderer.render(), dtype=np.uint8)
        if pixels.shape != (height, width, 3):
            raise RuntimeError(f"unexpected renderer output shape: {pixels.shape}")
        render_path = output_dir / "cad_robot_mujoco_preview_v1.png"
        Image.fromarray(pixels, mode="RGB").save(render_path)
    finally:
        renderer.close()

    source_hash_after = _sha256(SOURCE_STL)
    checks = {
        "source_stl_unchanged": source_hash_before == source_hash_after,
        "stl_contains_surface_triangles": stl_mesh.GetNumberOfCells() > 0,
        "one_named_mesh_compiled_in_mujoco": model.nmesh == 1 and mesh_id >= 0,
        "compiled_dimensions_match_mm_to_m_scale": dimensions_match,
        "visual_geom_has_no_collision_masks": (
            int(model.geom_contype[geom_id]) == 0 and int(model.geom_conaffinity[geom_id]) == 0
        ),
        "rgb_render_written": render_path.is_file() and pixels.shape == (height, width, 3),
    }
    summary = {
        "schema_version": 1,
        "pipeline": "cad_stl_mm_to_mujoco_mjcf_mesh_to_python_rgb_render_v1",
        "status": "VISUAL_IMPORT_AND_RENDER_PROBE_NOT_MECHANICAL_OR_COLLISION_VALIDATION",
        "source_stl": _relative_or_absolute(SOURCE_STL),
        "source_stl_sha256_before": source_hash_before,
        "source_stl_sha256_after": source_hash_after,
        "source_units": "mm",
        "mjcf_mesh_scale": [MM_TO_M, MM_TO_M, MM_TO_M],
        "source_vertex_count": int(stl_mesh.GetNumberOfPoints()),
        "source_triangle_count": int(stl_mesh.GetNumberOfCells()),
        "source_bounds_mm": list(source_bounds),
        "source_dimensions_mm": source_dimensions_mm,
        "mujoco_version": mujoco.__version__,
        "compiled_mesh_vertex_count": vertex_count,
        "compiled_mesh_bounds_in_mujoco_principal_frame_m": compiled_bounds,
        "compiled_mesh_dimensions_m": compiled_dimensions_m,
        "render": {
            "width_px": width,
            "height_px": height,
            "rgb_path": render_path.name,
            "rgb_sha256": _sha256(render_path),
            "nonzero_pixel_count": int(np.count_nonzero(pixels)),
        },
        "mjcf_path": model_xml.name,
        "mjcf_sha256": _sha256(model_xml),
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "This probe imports one exported robot STL as a visual-only MuJoCo mesh; collision masks are disabled.",
            "The STL is a triangulated CAD export; analytic CAD surfaces and mechanical dimensions are not reconstructed.",
            "The compiled mesh may use a principal-inertia coordinate frame internally; the render uses MuJoCo's compiled geometry transform.",
            "No contact, dynamics, load, mobility, actuator or physical validation is performed.",
            "MuJoCo output is MJCF plus a rendered image; this is not a reverse export of a MuJoCo model to editable CAD or glTF.",
        ],
    }
    summary_path = output_dir / "cad_robot_mujoco_import_summary_v1.json"
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH)
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT)
    args = parser.parse_args()
    summary = run_import_render_probe(args.output_dir, width=args.width, height=args.height)
    print(json.dumps({
        "output_dir": str(args.output_dir),
        "source_dimensions_mm": summary["source_dimensions_mm"],
        "compiled_mesh_dimensions_m": summary["compiled_mesh_dimensions_m"],
        "triangle_count": summary["source_triangle_count"],
        "render": summary["render"],
        "checks": summary["checks"],
        "all_checks_passed": summary["all_checks_passed"],
    }, indent=2))
    if not summary["all_checks_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
