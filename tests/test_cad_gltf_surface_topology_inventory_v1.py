# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

import pytest

pytest.importorskip("vtk", reason="requires optional VTK visualization profile")


def test_all_repository_exports_are_screened_without_enabling_collision(tmp_path):
    import json

    from simulation.experiments.scenes.audit_cad_gltf_surface_topology_v1 import (
        audit_surface_topology_inventory,
    )

    root = Path(__file__).resolve().parents[1]
    result = audit_surface_topology_inventory(root, tmp_path)
    assert result["asset_count"] == 24
    assert result["successful_asset_count"] == 24
    assert result["failed_asset_count"] == 0
    assert result["total_actor_count"] == 2354
    assert result["total_surface_actor_count"] + result["total_catalog_only_actor_count"] == 2354
    assert result["all_source_hashes_unchanged"]
    assert result["all_hierarchy_mappings_complete"]
    assert result["all_source_node_paths_unique"]
    assert result["all_actors_accounted_for"]
    assert result["collision_qualified_actor_count"] == 0
    assert result["mujoco_collision_enabled_actor_count"] == 0
    assert result["all_assets_screened"]
    assert sum(result["classification_counts"].values()) == 2354
    assert result["total_triangle_count_after_exact_weld"] > 0
    assert result["total_boundary_edge_count"] > 0
    assert result["total_non_manifold_edge_count"] > 0
    assert result["total_zero_area_triangle_count_exact"] > 0
    assert result["total_same_direction_two_face_edge_count"] > 0

    underbody = next(
        item for item in result["assets"]
        if item["source"].endswith("vehicle_underbody_clearance_scene_v0.gltf")
    )
    line_actors = [
        actor for actor in underbody["actors"]
        if actor["source_primitive_modes"] == [1]
    ]
    assert len(line_actors) == 3
    assert all(not actor["surface_topology_screen_performed"] for actor in line_actors)
    assert all(not actor["mujoco_collision_enabled"] for actor in line_actors)

    report_path = Path(result["report_path"])
    assert report_path.is_file()
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved["total_actor_count"] == 2354
    assert saved["mujoco_collision_enabled_actor_count"] == 0
