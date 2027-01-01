#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit surface topology for every CAD glTF/GLB actor without enabling collision."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import vtk

from simulation.experiments.scenes.audit_cad_gltf_mujoco_compile_inventory_v1 import (
    discover_assets,
)
from simulation.experiments.scenes.cad_gltf_scene_actor_catalog_v1 import (
    import_scene_actor_catalog,
)
from simulation.experiments.scenes.cad_gltf_source_frame_policy_v1 import (
    resolve_source_frame_policy,
)
from simulation.experiments.scenes.cad_gltf_surface_topology_screen_v1 import (
    analyze_surface_topology,
)

DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_surface_topology_screen_v1"

METHODOLOGY = {
    "coordinate_basis": "source frame policy normalized to metres; rigid axis permutation does not affect topology",
    "primitive_scope": "only actors whose every source primitive mode is glTF TRIANGLES, TRIANGLE_STRIP or TRIANGLE_FAN (4/5/6)",
    "triangulation": "vtkTriangleFilter over polygon cells",
    "point_welding": "exact-coordinate merge only, absolute tolerance 0.0; near points are not merged",
    "edge_incidence": "computed over the exact-welded triangle connectivity",
    "boundary_edge": "undirected edge incident to exactly one triangle",
    "non_manifold_edge": "undirected edge incident to more than two triangles",
    "winding_conflict": "two-face edge traversed in the same direction by both incident triangles",
    "degenerate_triangle": "computed area exactly equals 0.0; no physical tolerance is introduced",
    "collision_authority": "NOT_QUALIFIED; no collision mesh is generated and no MuJoCo collision mask is changed",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_surface_topology_inventory(
    root: Path = ROOT,
    output_dir: Path | None = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    """Screen every imported source actor and preserve source identity/provenance."""
    root = Path(root).resolve()
    assets = discover_assets(root)
    if not assets:
        raise FileNotFoundError(f"No glTF/GLB exports under {root / 'cad/exports'}")

    asset_records: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    total_actor_count = 0
    total_surface_actor_count = 0
    total_catalog_only_actor_count = 0
    classification_counts: dict[str, int] = {}

    for source in assets:
        source_before = sha256(source)
        try:
            policy = resolve_source_frame_policy(source, root)
            actors, summary = import_scene_actor_catalog(
                source,
                world_transform_matrix_column_major=policy["world_transform_matrix_column_major"],
            )
            if not actors or not summary["hierarchy_mapping_complete"]:
                raise RuntimeError("Source actor hierarchy mapping is incomplete")

            actor_records: list[dict[str, Any]] = []
            asset_classes: dict[str, int] = {}
            surface_count = 0
            catalog_only_count = 0
            for actor in actors:
                primitive_modes = [
                    int(item.get("mode", 4)) for item in actor.source_materials
                ]
                topology = analyze_surface_topology(
                    actor.polydata,
                    source_primitive_modes=primitive_modes,
                )
                classification = str(topology["topology_classification"])
                asset_classes[classification] = asset_classes.get(classification, 0) + 1
                if topology["surface_topology_screen_performed"]:
                    surface_count += 1
                else:
                    catalog_only_count += 1
                # The common method statement is stored once at report level.
                topology.pop("method", None)
                actor_records.append({
                    "actor_id": actor.actor_id,
                    "scene_node_name": actor.scene_node_name,
                    "scene_node_path": actor.scene_node_path,
                    "source_node_index": actor.source_node_index,
                    "source_node_path": actor.source_node_path,
                    "source_mesh_index": actor.source_mesh_index,
                    "source_mesh_name": actor.source_mesh_name,
                    "source_primitive_modes": primitive_modes,
                    "bounds_normalized_frame_m": actor.bounds_normalized_frame,
                    **topology,
                })

            source_after = sha256(source)
            if source_before != source_after:
                raise RuntimeError("Source hash changed during read-only topology screen")
            if len({item["source_node_path"] for item in actor_records}) != len(actor_records):
                raise RuntimeError("Source node paths are not unique within the asset")

            for classification, count in asset_classes.items():
                classification_counts[classification] = (
                    classification_counts.get(classification, 0) + count
                )
            asset_records.append({
                "source": source.relative_to(root).as_posix(),
                "source_sha256": source_after,
                "source_unchanged": True,
                "source_frame_policy_id": policy["policy_id"],
                "actor_count": len(actor_records),
                "surface_actor_count": surface_count,
                "catalog_only_actor_count": catalog_only_count,
                "classification_counts": asset_classes,
                "hierarchy_mapping_complete": bool(summary["hierarchy_mapping_complete"]),
                "source_node_paths_unique": True,
                "actors": actor_records,
            })
            total_actor_count += len(actor_records)
            total_surface_actor_count += surface_count
            total_catalog_only_actor_count += catalog_only_count
        except Exception as exc:
            failures.append({
                "source": source.relative_to(root).as_posix(),
                "error_type": type(exc).__name__,
                "error": str(exc),
            })

    successful_actor_count = sum(item["actor_count"] for item in asset_records)
    def total_surface_metric(metric_name: str) -> int:
        return sum(
            int(actor.get("welded_mesh_metrics", {}).get(metric_name, 0))
            for asset in asset_records
            for actor in asset["actors"]
        )

    flagged_actors = [
        {
            "source": asset["source"],
            "actor_id": actor["actor_id"],
            "scene_node_name": actor["scene_node_name"],
            "scene_node_path": actor["scene_node_path"],
            "source_node_index": actor["source_node_index"],
            "source_node_path": actor["source_node_path"],
            "source_mesh_index": actor["source_mesh_index"],
            "source_mesh_name": actor["source_mesh_name"],
            "topology_classification": actor["topology_classification"],
            "triangle_count": actor.get("welded_mesh_metrics", {}).get("triangle_count", 0),
            "boundary_edge_count": actor.get("welded_mesh_metrics", {}).get("boundary_edge_count", 0),
            "non_manifold_edge_count": actor.get("welded_mesh_metrics", {}).get("non_manifold_edge_count", 0),
            "zero_area_triangle_count_exact": actor.get("welded_mesh_metrics", {}).get("zero_area_triangle_count_exact", 0),
            "same_direction_two_face_edge_count": actor.get("welded_mesh_metrics", {}).get("same_direction_two_face_edge_count", 0),
            "duplicate_triangle_count": actor.get("welded_mesh_metrics", {}).get("duplicate_triangle_count", 0),
            "connected_component_count": actor.get("connected_component_count", 0),
            "collision_qualified": False,
            "mujoco_collision_enabled": False,
        }
        for asset in asset_records
        for actor in asset["actors"]
        if actor["surface_topology_screen_performed"]
        and actor["topology_classification"] != "CLOSED_CONNECTED_MANIFOLD_TOPOLOGY_SCREEN"
    ]

    report: dict[str, Any] = {
        "schema_version": 1,
        "status": "READ_ONLY_GLTF_SURFACE_TOPOLOGY_SCREEN",
        "vtk_version": vtk.vtkVersion.GetVTKVersion(),
        "asset_count": len(assets),
        "successful_asset_count": len(asset_records),
        "failed_asset_count": len(failures),
        "total_actor_count": total_actor_count,
        "total_surface_actor_count": total_surface_actor_count,
        "total_catalog_only_actor_count": total_catalog_only_actor_count,
        "flagged_surface_actor_count": len(flagged_actors),
        "classification_counts": dict(sorted(classification_counts.items())),
        "total_triangle_count_after_exact_weld": total_surface_metric("triangle_count"),
        "total_boundary_edge_count": total_surface_metric("boundary_edge_count"),
        "total_non_manifold_edge_count": total_surface_metric("non_manifold_edge_count"),
        "total_zero_area_triangle_count_exact": total_surface_metric("zero_area_triangle_count_exact"),
        "total_same_direction_two_face_edge_count": total_surface_metric("same_direction_two_face_edge_count"),
        "total_duplicate_triangle_count": total_surface_metric("duplicate_triangle_count"),
        "all_source_hashes_unchanged": (
            len(asset_records) == len(assets)
            and all(item["source_unchanged"] for item in asset_records)
        ),
        "all_hierarchy_mappings_complete": (
            len(asset_records) == len(assets)
            and all(item["hierarchy_mapping_complete"] for item in asset_records)
        ),
        "all_source_node_paths_unique": (
            len(asset_records) == len(assets)
            and all(item["source_node_paths_unique"] for item in asset_records)
        ),
        "all_actors_accounted_for": (
            len(asset_records) == len(assets)
            and successful_actor_count == total_surface_actor_count + total_catalog_only_actor_count
        ),
        "collision_qualified_actor_count": 0,
        "mujoco_collision_enabled_actor_count": 0,
        "methodology": METHODOLOGY,
        "limitations": [
            "This is a topology and mesh-data screen only; it does not establish geometric accuracy, physical dimensions, material, mass, contact, loads, dynamics, manufacturing suitability or safety.",
            "An open surface may be intentional CAD display geometry. A closed two-manifold screen result does not establish a physically correct or collision-safe solid.",
            "Exact-coordinate welding is diagnostic only; no near-point welding, hole filling, normal repair, remeshing, simplification or collision proxy generation is performed.",
            "No actor is collision-qualified and no collision geometry is enabled in MuJoCo.",
        ],
        "assets": asset_records,
        "flagged_actors": flagged_actors,
        "failures": failures,
    }
    report["all_assets_screened"] = (
        report["successful_asset_count"] == report["asset_count"]
        and report["failed_asset_count"] == 0
        and report["all_actors_accounted_for"]
    )
    if output_dir is not None:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / "cad_gltf_surface_topology_screen_v1.json"
        triage_path = output_dir / "cad_gltf_surface_topology_triage_v1.csv"
        report["report_path"] = (
            path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)
        )
        report["triage_csv_path"] = (
            triage_path.relative_to(root).as_posix()
            if triage_path.is_relative_to(root)
            else str(triage_path)
        )
        fields = [
            "source", "actor_id", "scene_node_name", "scene_node_path",
            "source_node_index", "source_node_path", "source_mesh_index",
            "source_mesh_name", "topology_classification", "triangle_count",
            "boundary_edge_count", "non_manifold_edge_count",
            "zero_area_triangle_count_exact", "same_direction_two_face_edge_count",
            "duplicate_triangle_count", "connected_component_count",
            "collision_qualified", "mujoco_collision_enabled",
        ]
        with triage_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(flagged_actors)
        path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = audit_surface_topology_inventory(args.root, args.output_dir)
    keys = (
        "asset_count", "successful_asset_count", "failed_asset_count",
        "total_actor_count", "total_surface_actor_count",
        "total_catalog_only_actor_count", "flagged_surface_actor_count", "classification_counts",
        "total_triangle_count_after_exact_weld", "total_boundary_edge_count",
        "total_non_manifold_edge_count", "total_zero_area_triangle_count_exact",
        "total_same_direction_two_face_edge_count", "total_duplicate_triangle_count",
        "all_source_hashes_unchanged", "all_hierarchy_mappings_complete",
        "all_source_node_paths_unique", "all_actors_accounted_for",
        "collision_qualified_actor_count", "mujoco_collision_enabled_actor_count",
        "all_assets_screened", "report_path", "triage_csv_path",
    )
    print(json.dumps({key: result[key] for key in keys}, indent=2))
    if not result["all_assets_screened"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
