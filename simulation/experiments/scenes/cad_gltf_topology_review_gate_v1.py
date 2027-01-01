#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed topology-only gate before semantic/source-authority review."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

TRIANGLE_MODES = frozenset({4, 5, 6})
PASS_CLASSIFICATION = "CLOSED_CONNECTED_MANIFOLD_TOPOLOGY_SCREEN"


def classify_topology_review(actor: Mapping[str, Any]) -> dict[str, Any]:
    """Classify one topology record for the next review stage, never for collision.

    A pass means only that a mesh may proceed to separate semantic/source
    authority review. It does not qualify the mesh as a collision proxy or
    establish physical geometry, solid validity, contact or mechanical safety.
    """
    required = {
        "source_primitive_modes",
        "surface_topology_screen_performed",
        "topology_classification",
    }
    missing = sorted(required - set(actor))
    if missing:
        raise ValueError(f"Topology record is missing required fields: {missing}")

    modes_value = actor["source_primitive_modes"]
    if not isinstance(modes_value, list) or not modes_value:
        raise ValueError("source_primitive_modes must be a non-empty list")
    modes = [int(value) for value in modes_value]
    surface_performed = actor["surface_topology_screen_performed"] is True
    triangle_surface = all(mode in TRIANGLE_MODES for mode in modes)

    if not triangle_surface:
        if surface_performed:
            raise ValueError("Non-triangle/mixed primitives cannot have a surface topology screen")
        return {
            "review_disposition": "CATALOG_ONLY_NON_SURFACE",
            "topology_gate_pass": False,
            "topology_gate_blockers": ["NON_TRIANGLE_OR_MIXED_SOURCE_PRIMITIVE"],
            "next_review_stage": "SOURCE_ROLE_REVIEW_ONLY",
            "collision_qualified": False,
            "mujoco_collision_enabled": False,
        }

    if not surface_performed:
        return {
            "review_disposition": "HOLD_FOR_TOPOLOGY_REVIEW",
            "topology_gate_pass": False,
            "topology_gate_blockers": ["SURFACE_TOPOLOGY_SCREEN_NOT_PERFORMED"],
            "next_review_stage": "TOPOLOGY_REVIEW_REQUIRED",
            "collision_qualified": False,
            "mujoco_collision_enabled": False,
        }

    surface_required = {
        "closed_two_manifold_topology_screen",
        "consistently_oriented_screen",
        "connected_component_count",
        "welded_mesh_metrics",
    }
    missing_surface = sorted(surface_required - set(actor))
    if missing_surface:
        raise ValueError(f"Surface topology record is missing required fields: {missing_surface}")

    metrics = actor["welded_mesh_metrics"]
    if not isinstance(metrics, Mapping):
        raise ValueError("welded_mesh_metrics must be a mapping")
    metric_names = (
        "boundary_edge_count",
        "non_manifold_edge_count",
        "zero_area_triangle_count_exact",
        "same_direction_two_face_edge_count",
        "duplicate_triangle_count",
        "triangle_count",
    )
    missing_metrics = [name for name in metric_names if name not in metrics]
    if missing_metrics:
        raise ValueError(f"Topology metrics are incomplete: {missing_metrics}")

    blockers: list[str] = []
    if actor["topology_classification"] != PASS_CLASSIFICATION:
        blockers.append(f"CLASSIFICATION_{actor['topology_classification']}")
    if actor["closed_two_manifold_topology_screen"] is not True:
        blockers.append("NOT_CLOSED_TWO_MANIFOLD")
    if actor["consistently_oriented_screen"] is not True:
        blockers.append("INCONSISTENT_FACE_WINDING")
    try:
        components = int(actor["connected_component_count"])
    except (TypeError, ValueError) as exc:
        raise ValueError("connected_component_count must be an integer") from exc
    if components != 1:
        blockers.append(f"CONNECTED_COMPONENT_COUNT_{components}")

    for metric_name, blocker in (
        ("boundary_edge_count", "BOUNDARY_EDGES_PRESENT"),
        ("non_manifold_edge_count", "NON_MANIFOLD_EDGES_PRESENT"),
        ("zero_area_triangle_count_exact", "ZERO_AREA_TRIANGLES_PRESENT"),
        ("same_direction_two_face_edge_count", "WINDING_CONFLICTS_PRESENT"),
        ("duplicate_triangle_count", "DUPLICATE_TRIANGLES_PRESENT"),
    ):
        try:
            value = int(metrics[metric_name])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{metric_name} must be an integer") from exc
        if value != 0:
            blockers.append(f"{blocker}_{value}")
    if int(metrics["triangle_count"]) <= 0:
        blockers.append("NO_TRIANGLES")

    passed = not blockers
    return {
        "review_disposition": (
            "ADVANCE_TO_SEMANTIC_REVIEW_ONLY" if passed else "HOLD_FOR_TOPOLOGY_REVIEW"
        ),
        "topology_gate_pass": passed,
        "topology_gate_blockers": blockers,
        "next_review_stage": (
            "SOURCE_AND_SEMANTIC_AUTHORITY_REVIEW_REQUIRED"
            if passed
            else "TOPOLOGY_REVIEW_REQUIRED"
        ),
        "collision_qualified": False,
        "mujoco_collision_enabled": False,
    }
