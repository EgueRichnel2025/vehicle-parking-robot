#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compile repository CAD glTF/GLB exports as visual-only MuJoCo meshes.

A fail-closed per-asset policy first normalizes known legacy project-frame mm
exports and already-metre glTF/GLB assets to glTF-standard metres/+Y-up/+Z-front.
Sources are read-only. VTK transforms are baked into temporary STL files;
MuJoCo compiles one non-collidable visual mesh per asset. This is not a physical
unit, placement, collision, or mechanical qualification.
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
from simulation.experiments.scenes.cad_gltf_source_frame_policy_v1 import resolve_source_frame_policy

DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_mujoco_compile_inventory_v1"


def discover_assets(root: Path) -> list[Path]:
    exports = root / "cad/exports"
    return sorted([*exports.rglob("*.gltf"), *exports.rglob("*.glb")])


def compile_asset(source: Path, scratch: Path, index: int, root: Path) -> dict[str, Any]:
    source_hash_before = sha256(source)
    frame_policy = resolve_source_frame_policy(source, root)
    append, imported = import_gltf_scene(
        source,
        world_transform_matrix_column_major=frame_policy["world_transform_matrix_column_major"],
    )
    stl_path = scratch / f"asset_{index:03d}.stl"
    writer = vtk.vtkSTLWriter()
    writer.SetFileName(str(stl_path))
    writer.SetInputConnection(append.GetOutputPort())
    writer.SetFileTypeToBinary()
    if writer.Write() != 1:
        raise RuntimeError(f"VTK failed to write derived STL for {source}")

    mjcf_path = scratch / f"asset_{index:03d}.xml"
    scale_text = " ".join(str(value) for value in frame_policy["mujoco_mesh_scale"])
    mjcf_path.write_text(
        '<?xml version="1.0"?>\n'
        '<mujoco model="cad_gltf_compile_inventory_v1">\n'
        '  <compiler angle="radian" meshdir="."/>\n'
        f'  <asset><mesh name="asset_mesh" file="{stl_path.name}" scale="{scale_text}"/></asset>\n'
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
    compiled_dimensions = [
        compiled_bounds[1] - compiled_bounds[0],
        compiled_bounds[3] - compiled_bounds[2],
        compiled_bounds[5] - compiled_bounds[4],
    ]
    source_hash_after = sha256(source)
    relative = source.resolve().relative_to(root.resolve()).as_posix()
    return {
        "source": relative,
        "source_frame_policy": frame_policy,
        "vtk_bounds_native_source_units": imported["scene_bounds_source_units"],
        "vtk_bounds_after_policy_transform_m": imported["scene_bounds_after_policy_transform"],
        "vtk_dimensions_after_policy_transform_m": imported["scene_dimensions_after_policy_transform"],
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
        "compiled_bounds_m_after_source_policy": compiled_bounds,
        "compiled_dimensions_m": compiled_dimensions,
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
    all_units_and_frames_resolved = len(records) == len(assets) and all(
        item["source_frame_policy"]["target_units"] == "metres"
        and item["source_frame_policy"]["mujoco_mesh_scale"] == [1.0, 1.0, 1.0]
        for item in records
    )
    source_frame_policy_counts: dict[str, int] = {}
    for item in records:
        policy_id = item["source_frame_policy"]["policy_id"]
        source_frame_policy_counts[policy_id] = source_frame_policy_counts.get(policy_id, 0) + 1
    summary = {
        "schema_version": 1,
        "status": "ALL_CAD_GLTF_ASSETS_MUJOCO_VISUAL_COMPILE_INVENTORY",
        "asset_count": len(assets),
        "compiled_count": len(records),
        "failed_count": len(failures),
        "all_assets_compiled": all_compiled,
        "all_sources_unchanged": all_sources_unchanged,
        "all_geometries_visual_only": all_visual_only,
        "all_units_and_frames_resolved": all_units_and_frames_resolved,
        "vtk_version": vtk.vtkVersion.GetVTKVersion(),
        "mujoco_version": mujoco.__version__,
        "mesh_scale_policy": "Derived STL meshes are normalized to glTF-standard metres and +Y-up/+Z-forward before MJCF compilation; MJCF mesh scale is 1:1.",
        "source_frame_policy_module": "simulation/experiments/scenes/cad_gltf_source_frame_policy_v1.py",
        "source_frame_policy_counts": source_frame_policy_counts,
        "assets": records,
        "failures": failures,
        "limitations": [
            "VTK actor transforms are baked into derived STL meshes; glTF hierarchy, names, materials, textures and animations are not preserved.",
            "Historical VTK exports are explicitly allowlisted as project-frame millimetres and transformed to glTF-standard metres/Y-up; new or unknown exports fail closed until their provenance is reviewed.",
            "The standard-frame pilot uses asset.extras conversion metadata; Blender-authored GLB files use glTF 2.0 metre/Y-up semantics. Original sources remain unchanged.",
            "MuJoCo may recenter/reorient compiled mesh vertices into a principal frame; compiled local bounds are therefore recorded but are not compared directly with world-frame VTK bounds.",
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
        "all_sources_unchanged", "all_geometries_visual_only", "all_units_and_frames_resolved")}, indent=2))
    if not (result["all_assets_compiled"] and result["all_sources_unchanged"]
            and result["all_geometries_visual_only"] and result["all_units_and_frames_resolved"]):
        raise SystemExit(2)

if __name__ == "__main__":
    main()
