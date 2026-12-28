#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compile every repository CAD glTF/GLB export as a visual-only MuJoCo mesh.

Sources are read-only. VTK actor transforms are baked into temporary STL files;
MuJoCo compiles one mesh geom per asset with collisions disabled. This is an
import/compile inventory, not a unit, alignment, collision, or mechanical audit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tempfile
from typing import Any
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import mujoco
import vtk

from simulation.experiments.scenes.audit_cad_gltf_mujoco_bridge_v1 import import_gltf_scene, sha256

DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_mujoco_compile_inventory_v1"


def discover_assets(root: Path) -> list[Path]:
    exports = root / "cad/exports"
    return sorted([*exports.rglob("*.gltf"), *exports.rglob("*.glb")])


def compile_asset(source: Path, scratch: Path, index: int, root: Path) -> dict[str, Any]:
    source_hash_before = sha256(source)
    append, imported = import_gltf_scene(source)
    stl_path = scratch / f"asset_{index:03d}.stl"
    writer = vtk.vtkSTLWriter()
    writer.SetFileName(str(stl_path))
    writer.SetInputConnection(append.GetOutputPort())
    writer.SetFileTypeToBinary()
    if writer.Write() != 1:
        raise RuntimeError(f"VTK failed to write derived STL for {source}")

    mjcf_path = scratch / f"asset_{index:03d}.xml"
    mjcf_path.write_text(
        '<?xml version="1.0"?>\n'
        '<mujoco model="cad_gltf_compile_inventory_v1">\n'
        '  <compiler angle="radian" meshdir="."/>\n'
        f'  <asset><mesh name="asset_mesh" file="{stl_path.name}" scale="0.001 0.001 0.001"/></asset>\n'
        '  <worldbody><body name="asset_body">'
        '<geom name="asset_visual" type="mesh" mesh="asset_mesh" '
        'contype="0" conaffinity="0"/></body></worldbody>\n'
        '</mujoco>\n', encoding="utf-8")
    model = mujoco.MjModel.from_xml_path(str(mjcf_path))
    mesh_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MESH, "asset_mesh")
    geom_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "asset_visual")
    if mesh_id < 0 or geom_id < 0 or model.nmesh != 1:
        raise RuntimeError(f"MuJoCo mesh compilation incomplete for {source}")
    start = int(model.mesh_vertadr[mesh_id])
    count = int(model.mesh_vertnum[mesh_id])
    vertices = model.mesh_vert[start:start + count]
    if count <= 0 or not vertices.size:
        raise RuntimeError(f"MuJoCo compiled an empty mesh for {source}")
    compiled_bounds = [float(v) for v in (
        vertices[:, 0].min(), vertices[:, 0].max(),
        vertices[:, 1].min(), vertices[:, 1].max(),
        vertices[:, 2].min(), vertices[:, 2].max())]
    source_hash_after = sha256(source)
    relative = source.resolve().relative_to(root.resolve()).as_posix()
    return {
        "source": relative,
        "source_sha256_before": source_hash_before,
        "source_sha256_after": source_hash_after,
        "source_unchanged": source_hash_before == source_hash_after,
        "vtk_actor_count": imported["actor_count"],
        "vtk_point_count_before_merge": imported["point_count_before_merge"],
        "vtk_cell_count_before_merge": imported["cell_count_before_merge"],
        "vtk_bounds_source_units": imported["scene_bounds_source_units"],
        "derived_stl_triangle_count": int(append.GetOutput().GetNumberOfCells()),
        "mujoco_version": mujoco.__version__,
        "compiled_mesh_count": int(model.nmesh),
        "compiled_vertex_count": count,
        "compiled_bounds_m_after_assumed_mm_scale": compiled_bounds,
        "visual_geom_collision_disabled": int(model.geom_contype[geom_id]) == 0 and int(model.geom_conaffinity[geom_id]) == 0,
    }


def audit_inventory(root: Path = ROOT, output_dir: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    assets = discover_assets(root)
    if not assets:
        raise FileNotFoundError(f"No glTF/GLB assets found under {root / 'cad/exports'}")
    records: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    with tempfile.TemporaryDirectory(prefix="cad_gltf_mujoco_inventory_") as temp:
        scratch = Path(temp)
        for index, source in enumerate(assets):
            try:
                records.append(compile_asset(source, scratch, index, root))
            except Exception as exc:
                failures.append({"source": source.resolve().relative_to(root.resolve()).as_posix(),
                                 "error_type": type(exc).__name__, "error": str(exc)})
    all_compiled = len(records) == len(assets) and not failures
    all_sources_unchanged = all(item["source_unchanged"] for item in records)
    all_visual_only = all(item["visual_geom_collision_disabled"] for item in records)
    summary = {
        "schema_version": 1,
        "status": "ALL_CAD_GLTF_ASSETS_MUJOCO_VISUAL_COMPILE_INVENTORY",
        "asset_count": len(assets),
        "compiled_count": len(records),
        "failed_count": len(failures),
        "all_assets_compiled": all_compiled,
        "all_sources_unchanged": all_sources_unchanged,
        "all_geometries_visual_only": all_visual_only,
        "vtk_version": vtk.vtkVersion.GetVTKVersion(),
        "mujoco_version": mujoco.__version__,
        "mesh_scale_assumption": "0.001 on all axes; source units assumed mm by project convention, not inferred from glTF metadata",
        "assets": records,
        "failures": failures,
        "limitations": [
            "VTK actor transforms are baked into derived STL meshes; glTF hierarchy, names, materials, textures and animations are not preserved.",
            "All sources are assumed to be in millimetres for the explicit 0.001 scale; no embedded unit metadata is verified.",
            "Compilation proves only that MuJoCo accepts a visual mesh; it does not validate semantic axes, orientation, placement, dimensions or CAD design intent.",
            "All imported geoms have collisions disabled; no contact, dynamics, load, stress, fatigue, manufacturability or physical validation is performed.",
            "The derived STL and MJCF files are temporary and are not retained as project deliverables.",
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "cad_gltf_mujoco_compile_inventory_v1.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = audit_inventory(args.root.resolve(), args.output_dir.resolve())
    print(json.dumps({key: result[key] for key in (
        "asset_count", "compiled_count", "failed_count", "all_assets_compiled",
        "all_sources_unchanged", "all_geometries_visual_only")}, indent=2))
    if not (result["all_assets_compiled"] and result["all_sources_unchanged"]
            and result["all_geometries_visual_only"]):
        raise SystemExit(2)

if __name__ == "__main__":
    main()
