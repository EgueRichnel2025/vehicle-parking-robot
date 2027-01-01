#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a fail-closed, actor-level review matrix from the glTF topology audit."""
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

from simulation.experiments.scenes.cad_gltf_topology_review_gate_v1 import (
    classify_topology_review,
)

DEFAULT_INPUT = ROOT / "simulation/results/cad_gltf_surface_topology_screen_v1/cad_gltf_surface_topology_screen_v1.json"
DEFAULT_OUTPUT = ROOT / "simulation/results/cad_gltf_topology_review_gate_v1"

MATRIX_FIELDS = [
    "source",
    "source_sha256",
    "source_frame_policy_id",
    "actor_id",
    "scene_node_name",
    "scene_node_path",
    "source_node_index",
    "source_node_path",
    "source_mesh_index",
    "source_mesh_name",
    "source_primitive_modes",
    "topology_classification",
    "review_disposition",
    "topology_gate_pass",
    "topology_gate_blockers",
    "next_review_stage",
    "triangle_count",
    "boundary_edge_count",
    "non_manifold_edge_count",
    "zero_area_triangle_count_exact",
    "same_direction_two_face_edge_count",
    "duplicate_triangle_count",
    "connected_component_count",
    "collision_qualified",
    "mujoco_collision_enabled",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _actor_matrix_row(asset: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    decision = classify_topology_review(actor)
    metrics = actor.get("welded_mesh_metrics", {})
    return {
        "source": asset["source"],
        "source_sha256": asset["source_sha256"],
        "source_frame_policy_id": asset["source_frame_policy_id"],
        "actor_id": actor["actor_id"],
        "scene_node_name": actor["scene_node_name"],
        "scene_node_path": actor["scene_node_path"],
        "source_node_index": actor["source_node_index"],
        "source_node_path": actor["source_node_path"],
        "source_mesh_index": actor["source_mesh_index"],
        "source_mesh_name": actor["source_mesh_name"],
        "source_primitive_modes": ";".join(str(value) for value in actor["source_primitive_modes"]),
        "topology_classification": actor["topology_classification"],
        "review_disposition": decision["review_disposition"],
        "topology_gate_pass": decision["topology_gate_pass"],
        "topology_gate_blockers": ";".join(decision["topology_gate_blockers"]),
        "next_review_stage": decision["next_review_stage"],
        "triangle_count": int(metrics.get("triangle_count", 0)),
        "boundary_edge_count": int(metrics.get("boundary_edge_count", 0)),
        "non_manifold_edge_count": int(metrics.get("non_manifold_edge_count", 0)),
        "zero_area_triangle_count_exact": int(metrics.get("zero_area_triangle_count_exact", 0)),
        "same_direction_two_face_edge_count": int(metrics.get("same_direction_two_face_edge_count", 0)),
        "duplicate_triangle_count": int(metrics.get("duplicate_triangle_count", 0)),
        "connected_component_count": int(actor.get("connected_component_count", 0)),
        "collision_qualified": False,
        "mujoco_collision_enabled": False,
    }


def build_topology_review_gate(
    input_report: Path = DEFAULT_INPUT,
    output_dir: Path | None = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    """Create a semantic-review matrix; does not regenerate or change source meshes."""
    input_report = Path(input_report).resolve()
    if not input_report.is_file():
        raise FileNotFoundError(input_report)
    input_hash = sha256(input_report)
    report = json.loads(input_report.read_text(encoding="utf-8"))
    if report.get("schema_version") != 1 or report.get("status") != "READ_ONLY_GLTF_SURFACE_TOPOLOGY_SCREEN":
        raise ValueError("Unsupported or unexpected topology-screen report")
    if not report.get("all_assets_screened") or report.get("failed_asset_count") != 0:
        raise ValueError("Input topology report is incomplete; refusing to build review gate")
    if not report.get("all_source_hashes_unchanged"):
        raise ValueError("Input topology report does not attest unchanged source hashes")

    rows: list[dict[str, Any]] = []
    per_asset: list[dict[str, Any]] = []
    seen_actor_keys: set[tuple[str, int]] = set()
    totals = {
        "ADVANCE_TO_SEMANTIC_REVIEW_ONLY": 0,
        "HOLD_FOR_TOPOLOGY_REVIEW": 0,
        "CATALOG_ONLY_NON_SURFACE": 0,
    }

    for asset in report["assets"]:
        asset_rows: list[dict[str, Any]] = []
        for actor in asset["actors"]:
            key = (asset["source"], int(actor["actor_id"]))
            if key in seen_actor_keys:
                raise ValueError(f"Duplicate actor identity in topology report: {key}")
            seen_actor_keys.add(key)
            row = _actor_matrix_row(asset, actor)
            asset_rows.append(row)
            rows.append(row)
            totals[row["review_disposition"]] += 1
        if len(asset_rows) != int(asset["actor_count"]):
            raise ValueError(f"Actor count mismatch for {asset['source']}")
        per_asset.append({
            "source": asset["source"],
            "source_sha256": asset["source_sha256"],
            "actor_count": len(asset_rows),
            "review_disposition_counts": {
                name: sum(row["review_disposition"] == name for row in asset_rows)
                for name in totals
            },
            "semantic_review_queue_count": sum(
                row["review_disposition"] == "ADVANCE_TO_SEMANTIC_REVIEW_ONLY"
                for row in asset_rows
            ),
            "topology_hold_count": sum(
                row["review_disposition"] == "HOLD_FOR_TOPOLOGY_REVIEW"
                for row in asset_rows
            ),
            "catalog_only_count": sum(
                row["review_disposition"] == "CATALOG_ONLY_NON_SURFACE"
                for row in asset_rows
            ),
        })

    if len(rows) != int(report["total_actor_count"]):
        raise ValueError("Review matrix does not account for every imported scene actor")
    if totals["ADVANCE_TO_SEMANTIC_REVIEW_ONLY"] + totals["HOLD_FOR_TOPOLOGY_REVIEW"] + totals["CATALOG_ONLY_NON_SURFACE"] != len(rows):
        raise RuntimeError("Review gate disposition totals do not reconcile")
    if any(row["collision_qualified"] or row["mujoco_collision_enabled"] for row in rows):
        raise RuntimeError("Review gate must never qualify or enable collisions")

    summary: dict[str, Any] = {
        "schema_version": 1,
        "status": "TOPOLOGY_GATE_FOR_SEMANTIC_REVIEW_ONLY",
        "input_report": (
            input_report.relative_to(ROOT).as_posix()
            if input_report.is_relative_to(ROOT)
            else str(input_report)
        ),
        "input_report_sha256": input_hash,
        "input_topology_status": report["status"],
        "source_asset_count": int(report["asset_count"]),
        "source_actor_count": int(report["total_actor_count"]),
        "semantic_review_queue_count": totals["ADVANCE_TO_SEMANTIC_REVIEW_ONLY"],
        "topology_hold_count": totals["HOLD_FOR_TOPOLOGY_REVIEW"],
        "catalog_only_count": totals["CATALOG_ONLY_NON_SURFACE"],
        "disposition_counts": totals,
        "all_actor_identities_unique": len(seen_actor_keys) == len(rows),
        "all_actors_accounted_for": len(rows) == int(report["total_actor_count"]),
        "all_source_hashes_unchanged": bool(report["all_source_hashes_unchanged"]),
        "collision_qualified_actor_count": 0,
        "mujoco_collision_enabled_actor_count": 0,
        "disposition_semantics": {
            "ADVANCE_TO_SEMANTIC_REVIEW_ONLY": "Passed this topology-only gate; still requires semantic identification and independent source/physical authority review.",
            "HOLD_FOR_TOPOLOGY_REVIEW": "One or more topology conditions failed or remain unresolved; review the reported blockers before any later stage.",
            "CATALOG_ONLY_NON_SURFACE": "Source primitive is not a triangle surface; retain it in the catalogue and do not invent a solid.",
        },
        "limitations": [
            "Passing the topology gate is not collision qualification and is not a recommendation to use the rendered mesh for collision.",
            "Semantic role, source authority, physical dimensions, exact shape, contact purpose, collision decomposition and simplified proxy design remain separate review stages.",
            "No geometry is repaired, changed, simplified, decomposed or exported by this gate.",
            "All existing MuJoCo visual geoms remain collision-disabled; no physical or mechanical validation is implied.",
        ],
        "assets": per_asset,
    }

    if output_dir is not None:
        output_dir = Path(output_dir).resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        matrix_path = output_dir / "cad_gltf_topology_review_matrix_v1.csv"
        queue_path = output_dir / "cad_gltf_semantic_review_queue_v1.csv"
        summary_path = output_dir / "cad_gltf_topology_review_gate_v1.json"
        with matrix_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=MATRIX_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        queue_rows = [
            row for row in rows
            if row["review_disposition"] == "ADVANCE_TO_SEMANTIC_REVIEW_ONLY"
        ]
        with queue_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=MATRIX_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(queue_rows)
        summary["review_matrix_csv_path"] = (
            matrix_path.relative_to(ROOT).as_posix()
            if matrix_path.is_relative_to(ROOT)
            else str(matrix_path)
        )
        summary["semantic_review_queue_csv_path"] = (
            queue_path.relative_to(ROOT).as_posix()
            if queue_path.is_relative_to(ROOT)
            else str(queue_path)
        )
        summary["summary_json_path"] = (
            summary_path.relative_to(ROOT).as_posix()
            if summary_path.is_relative_to(ROOT)
            else str(summary_path)
        )
        summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if sha256(input_report) != input_hash:
            raise RuntimeError("Input topology report changed while generating the review gate")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-report", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = build_topology_review_gate(args.input_report, args.output_dir)
    print(json.dumps(result, indent=2))
    if not result["all_actors_accounted_for"] or not result["all_actor_identities_unique"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
