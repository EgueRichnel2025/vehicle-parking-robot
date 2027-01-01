#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write a source-linked object/material catalogue for all CAD glTF/GLB exports.

The catalogue keeps each active scene actor mapped to one original glTF node,
mesh and material reference. It normalizes actor bounds into standard glTF
metres/+Y-up/+Z-forward for consistent interchange reporting. No source file is
modified and non-triangle primitives are represented with their actual cell
kinds instead of being mislabeled as triangles.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_scene_actor_catalog_v1"

from simulation.experiments.scenes.cad_gltf_source_frame_policy_v1 import resolve_source_frame_policy
from simulation.experiments.scenes.cad_gltf_scene_actor_catalog_v1 import import_scene_actor_catalog


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def discover_assets(root: Path) -> list[Path]:
    exports = root / "cad/exports"
    return sorted([*exports.rglob("*.gltf"), *exports.rglob("*.glb")])


def audit_scene_actor_catalog(
    root: Path = ROOT,
    output_dir: Path | None = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    """Inventory every active glTF scene actor with stable source provenance."""
    root = Path(root).resolve()
    assets = discover_assets(root)
    if not assets:
        raise FileNotFoundError(f"No glTF/GLB assets under {root / 'cad/exports'}")

    asset_records: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    actor_total = primitive_total = material_reference_total = 0
    global_actor_keys: set[str] = set()

    for source in assets:
        source_hash_before = sha256(source)
        relative = source.relative_to(root).as_posix()
        try:
            policy = resolve_source_frame_policy(source, root)
            actors, summary = import_scene_actor_catalog(
                source,
                world_transform_matrix_column_major=policy["world_transform_matrix_column_major"],
            )
            actor_records = [item.to_manifest() for item in actors]
            source_hash_after = sha256(source)
            if source_hash_before != source_hash_after:
                raise RuntimeError("source hash changed during scene actor catalogue import")
            if (
                len(actors) != summary["actor_count"]
                or len(actors) != summary["mapped_actor_count"]
                or not summary["hierarchy_mapping_complete"]
            ):
                raise RuntimeError("VTK scene hierarchy mapping is incomplete")
            names = [item["source_node_path"] for item in actor_records]
            if len(set(names)) != len(names):
                raise RuntimeError("source node paths are not unique within the active scene")
            for name in names:
                key = f"{relative}::{name}"
                if key in global_actor_keys:
                    raise RuntimeError(f"duplicate global actor key {key}")
                global_actor_keys.add(key)
            actor_total += len(actor_records)
            primitive_total += sum(item["source_primitive_count"] for item in actor_records)
            material_reference_total += sum(
                sum(material["material_index"] is not None for material in item["source_materials"])
                for item in actor_records
            )
            asset_records.append({
                "source": relative,
                "source_sha256_before": source_hash_before,
                "source_sha256_after": source_hash_after,
                "source_unchanged": True,
                "source_frame_policy": policy,
                "catalog_summary": summary,
                "actor_count": len(actor_records),
                "primitive_count": sum(item["source_primitive_count"] for item in actor_records),
                "material_reference_count": sum(
                    sum(material["material_index"] is not None for material in item["source_materials"])
                    for item in actor_records
                ),
                "actors": actor_records,
            })
        except Exception as exc:
            failures.append({
                "source": relative,
                "error_type": type(exc).__name__,
                "error": str(exc),
            })

    summary: dict[str, Any] = {
        "schema_version": 1,
        "status": "COMPLETE_SOURCE_LINKED_GLTF_SCENE_ACTOR_CATALOG",
        "catalog_coordinate_frame": "glTF 2.0 standard: metres, +Y up, +Z forward, -X right",
        "asset_count": len(assets),
        "successful_asset_count": len(asset_records),
        "failed_asset_count": len(failures),
        "total_actor_count": actor_total,
        "total_primitive_count": primitive_total,
        "total_material_reference_count": material_reference_total,
        "all_source_hashes_unchanged": len(asset_records) == len(assets) and all(
            item["source_unchanged"] for item in asset_records
        ),
        "all_actor_paths_unique_per_source": len(global_actor_keys) == actor_total,
        "all_actor_meshes_nonempty": len(asset_records) == len(assets) and all(
            item["catalog_summary"]["all_actors_have_geometry"] for item in asset_records
        ),
        "all_hierarchy_mappings_complete": len(asset_records) == len(assets) and all(
            item["catalog_summary"]["hierarchy_mapping_complete"] for item in asset_records
        ),
        "assets": asset_records,
        "failures": failures,
        "limitations": [
            "The catalogue preserves actor-to-node/mesh/material references and imported display metadata; it does not reconstruct the editable glTF hierarchy or PBR renderer.",
            "Coordinate normalization applies the reviewed unit/frame policy but does not validate semantic physical placement, CAD design intent, OEM dimensions or physical alignment.",
            "Primitive modes, cell kinds and materials are records only; this catalogue does not create collision geometry, dynamics, contacts or mechanical validation.",
            "All original glTF/GLB source files are read-only; source hashes are compared before and after import.",
        ],
    }
    summary["all_assets_catalogued"] = (
        summary["successful_asset_count"] == summary["asset_count"]
        and summary["failed_asset_count"] == 0
        and summary["all_source_hashes_unchanged"]
        and summary["all_actor_paths_unique_per_source"]
        and summary["all_actor_meshes_nonempty"]
        and summary["all_hierarchy_mappings_complete"]
    )
    if output_dir is not None:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        report_path = output_dir / "cad_gltf_scene_actor_catalog_v1.json"
        try:
            summary["report_path"] = report_path.relative_to(root).as_posix()
        except ValueError:
            summary["report_path"] = str(report_path)
        report_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = audit_scene_actor_catalog(args.root, args.output_dir)
    keys = (
        "asset_count", "successful_asset_count", "failed_asset_count", "total_actor_count",
        "total_primitive_count", "total_material_reference_count", "all_source_hashes_unchanged",
        "all_actor_paths_unique_per_source", "all_actor_meshes_nonempty", "all_hierarchy_mappings_complete",
        "all_assets_catalogued", "report_path",
    )
    print(json.dumps({key: result[key] for key in keys}, indent=2))
    if not result["all_assets_catalogued"]:
        raise SystemExit(2)

if __name__ == "__main__":
    main()
