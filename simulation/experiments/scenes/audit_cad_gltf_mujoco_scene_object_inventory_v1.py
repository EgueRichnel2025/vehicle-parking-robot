#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit every repository CAD glTF/GLB export as separate MuJoCo scene objects.

Each source scene is compiled independently to fixed visual-only mesh geoms.
Non-triangle primitives (lines/points) stay in the source-node catalogue and
are counted explicitly, never inflated into fabricated solids.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_mujoco_scene_object_inventory_v1"

import mujoco

from simulation.experiments.scenes.audit_cad_gltf_mujoco_scene_objects_v1 import (
    compile_scene_object_geoms,
)
from simulation.experiments.scenes.audit_cad_gltf_mujoco_compile_inventory_v1 import (
    discover_assets,
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_scene_object_inventory(
    root: Path = ROOT,
    output_dir: Path | None = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    """Compile all discovered assets and return an aggregate reproducible audit."""
    root = Path(root).resolve()
    assets = discover_assets(root)
    if not assets:
        raise FileNotFoundError(f"No glTF/GLB assets under {root / 'cad/exports'}")
    asset_records: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for index, source in enumerate(assets):
        before = sha256(source)
        try:
            result = compile_scene_object_geoms(source, root=root)
            after = sha256(source)
            if before != after or not result["source_unchanged"]:
                raise RuntimeError("source hash changed during scene-object compilation")
            required = (
                "all_scene_paths_preserved",
                "all_source_node_paths_preserved",
                "all_object_names_unique",
                "all_non_surface_actors_explicitly_cataloged",
                "all_meshes_nonempty",
                "all_compiled_world_bounds_match_vtk_within_0_1mm",
                "all_geometries_visual_only",
            )
            failed_checks = [name for name in required if not result.get(name, False)]
            if failed_checks:
                raise RuntimeError(f"Scene-object audit checks failed: {failed_checks}")
            asset_records.append({
                "source": source.relative_to(root).as_posix(),
                "source_sha256": after,
                "source_unchanged": True,
                "actor_count": result["actor_count"],
                "compiled_actor_count": result["compiled_actor_count"],
                "compiled_mesh_count": result["compiled_mesh_count"],
                "compiled_geom_count": result["compiled_geom_count"],
                "compiled_fixed_body_count": result["compiled_fixed_body_count"],
                "catalog_only_actor_count": result["catalog_only_actor_count"],
                "catalog_only_primitive_modes": result["catalog_only_primitive_modes"],
                "maximum_world_bounds_delta_m": result["maximum_world_bounds_delta_m"],
                "all_scene_paths_preserved": result["all_scene_paths_preserved"],
                "all_source_node_paths_preserved": result["all_source_node_paths_preserved"],
                "all_object_names_unique": result["all_object_names_unique"],
                "all_meshes_nonempty": result["all_meshes_nonempty"],
                "all_compiled_world_bounds_match_vtk_within_0_1mm": result["all_compiled_world_bounds_match_vtk_within_0_1mm"],
                "all_geometries_visual_only": result["all_geometries_visual_only"],
                "source_frame_policy_id": result["source_frame_policy"]["policy_id"],
            })
        except Exception as exc:
            failures.append({
                "source": source.relative_to(root).as_posix(),
                "error_type": type(exc).__name__,
                "error": str(exc),
            })

    total_actors = sum(item["actor_count"] for item in asset_records)
    total_compiled = sum(item["compiled_actor_count"] for item in asset_records)
    total_catalog_only = sum(item["catalog_only_actor_count"] for item in asset_records)
    source_hashes_unchanged = len(asset_records) == len(assets) and all(
        item["source_unchanged"] for item in asset_records
    )
    summary: dict[str, Any] = {
        "schema_version": 1,
        "status": "ALL_GLTF_SCENE_OBJECTS_MUJOCO_VISUAL_INVENTORY",
        "mujoco_version": mujoco.__version__,
        "asset_count": len(assets),
        "successful_asset_count": len(asset_records),
        "failed_asset_count": len(failures),
        "total_scene_actor_count": total_actors,
        "total_compiled_mesh_count": sum(item["compiled_mesh_count"] for item in asset_records),
        "total_compiled_geom_count": sum(item["compiled_geom_count"] for item in asset_records),
        "total_compiled_fixed_body_count": sum(item["compiled_fixed_body_count"] for item in asset_records),
        "total_triangle_surface_actor_count": total_compiled,
        "total_catalog_only_non_triangle_actor_count": total_catalog_only,
        "source_hashes_unchanged": source_hashes_unchanged,
        "all_scene_paths_preserved": len(asset_records) == len(assets) and all(item["all_scene_paths_preserved"] for item in asset_records),
        "all_source_node_paths_preserved": len(asset_records) == len(assets) and all(item["all_source_node_paths_preserved"] for item in asset_records),
        "all_object_names_unique": len(asset_records) == len(assets) and all(item["all_object_names_unique"] for item in asset_records),
        "all_compiled_world_bounds_match_vtk_within_0_1mm": len(asset_records) == len(assets) and all(item["all_compiled_world_bounds_match_vtk_within_0_1mm"] for item in asset_records),
        "all_geometries_visual_only": len(asset_records) == len(assets) and all(item["all_geometries_visual_only"] for item in asset_records),
        "maximum_world_bounds_delta_m": max((item["maximum_world_bounds_delta_m"] for item in asset_records), default=0.0),
        "assets": asset_records,
        "failures": failures,
        "limitations": [
            "Each triangle-surface actor compiles as a fixed MuJoCo mesh/geom/body; glTF lines/points remain catalog-only and are not assigned invented thickness or collision geometry.",
            "All MuJoCo geoms are non-collidable and all bodies fixed. This audit does not qualify physical inertia, contacts, loads, dynamics, manufacturing, safety or vehicle fit.",
            "Node hierarchy transforms are baked into each world-space mesh; original jointed scene behavior, animations, textures and full PBR material behavior are not reconstructed.",
            "Bounding-box agreement is a software import/transform integrity check, not a manufacturing tolerance or physical measurement.",
        ],
    }
    summary["all_assets_compiled_or_explicitly_catalogued"] = (
        summary["successful_asset_count"] == summary["asset_count"]
        and summary["failed_asset_count"] == 0
        and total_actors == total_compiled + total_catalog_only
    )
    if output_dir is not None:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / "cad_gltf_mujoco_scene_object_inventory_v1.json"
        path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        summary["report_path"] = path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = audit_scene_object_inventory(args.root, args.output_dir)
    keys = (
        "asset_count", "successful_asset_count", "failed_asset_count",
        "total_scene_actor_count", "total_compiled_geom_count",
        "total_catalog_only_non_triangle_actor_count", "source_hashes_unchanged",
        "all_scene_paths_preserved", "all_source_node_paths_preserved",
        "all_compiled_world_bounds_match_vtk_within_0_1mm", "all_geometries_visual_only",
        "maximum_world_bounds_delta_m", "all_assets_compiled_or_explicitly_catalogued", "report_path",
    )
    print(json.dumps({key: result[key] for key in keys}, indent=2))
    if not result["all_assets_compiled_or_explicitly_catalogued"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
