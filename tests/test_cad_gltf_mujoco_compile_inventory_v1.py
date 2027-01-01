# SPDX-License-Identifier: Apache-2.0
import json

import pytest

pytest.importorskip("vtk", reason="requires optional VTK visualization profile")
pytest.importorskip("mujoco", reason="requires MuJoCo simulation profile")

from simulation.experiments.scenes.audit_cad_gltf_mujoco_compile_inventory_v1 import (
    ROOT,
    audit_inventory,
    discover_assets,
)
from simulation.experiments.scenes.audit_cad_gltf_mujoco_bridge_v1 import import_gltf_scene
from simulation.experiments.scenes.cad_gltf_source_frame_policy_v1 import resolve_source_frame_policy


def test_repository_glTF_assets_compile_as_visual_only_mujoco_meshes(tmp_path):
    result = audit_inventory(ROOT, tmp_path)
    discovered_assets = discover_assets(ROOT)
    assert result["asset_count"] == len(discovered_assets)
    assert result["asset_count"] >= 22  # Preserve the initial inventory baseline without freezing its size.
    assert result["compiled_count"] == len(discovered_assets)
    assert result["failed_count"] == 0
    assert result["all_assets_compiled"]
    assert result["all_sources_unchanged"]
    assert result["all_geometries_visual_only"]
    assert result["all_units_and_frames_resolved"]
    assert sum(result["source_frame_policy_counts"].values()) == len(discovered_assets)
    assert all(item["source_frame_policy"]["target_units"] == "metres" for item in result["assets"])
    assert all(item["source_frame_policy"]["mujoco_mesh_scale"] == [1.0, 1.0, 1.0] for item in result["assets"])
    assert all(item["compiled_mesh_count"] == 1 for item in result["assets"])
    assert all(item["compiled_vertex_count"] > 0 for item in result["assets"])
    assert all(item["visual_geom_collision_disabled"] for item in result["assets"])
    saved = json.loads((tmp_path / "cad_gltf_mujoco_compile_inventory_v1.json").read_text())
    assert saved == result


def test_glTF_inventory_discovers_all_supported_export_files():
    assets = discover_assets(ROOT)
    assert len(assets) >= 22  # Include new exports as they are added to cad/exports.
    assert all(path.suffix.lower() in {".gltf", ".glb"} for path in assets)


def test_legacy_project_mm_export_and_standard_pilot_converge_to_same_glTF_frame():
    legacy = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted.gltf"
    pilot = ROOT / "cad/exports/robot/parking_robot_compact_v2_retracted_standard_pilot.gltf"
    legacy_policy = resolve_source_frame_policy(legacy, ROOT)
    pilot_policy = resolve_source_frame_policy(pilot, ROOT)
    legacy_mesh, legacy_info = import_gltf_scene(
        legacy, world_transform_matrix_column_major=legacy_policy["world_transform_matrix_column_major"]
    )
    pilot_mesh, pilot_info = import_gltf_scene(
        pilot, world_transform_matrix_column_major=pilot_policy["world_transform_matrix_column_major"]
    )
    assert legacy_mesh.GetOutput().GetNumberOfCells() > 0
    assert pilot_mesh.GetOutput().GetNumberOfCells() > 0
    assert legacy_info["scene_dimensions_after_policy_transform"] == pytest.approx(
        pilot_info["scene_dimensions_after_policy_transform"], abs=1e-6
    )
    assert legacy_info["scene_bounds_after_policy_transform"] == pytest.approx(
        pilot_info["scene_bounds_after_policy_transform"], abs=1e-6
    )


def test_blender_vehicle_glb_is_normalized_to_glTF_positive_z_forward():
    source = ROOT / "cad/exports/vehicle/elantra_se_2025_body_coordinate_aligned_v2.glb"
    policy = resolve_source_frame_policy(source, ROOT)
    mesh, info = import_gltf_scene(
        source, world_transform_matrix_column_major=policy["world_transform_matrix_column_major"]
    )
    assert mesh.GetOutput().GetNumberOfCells() > 0
    bounds = info["scene_bounds_after_policy_transform"]
    dimensions = info["scene_dimensions_after_policy_transform"]
    assert dimensions == pytest.approx([2.05, 1.41478, 4.67614], abs=2e-5)
    assert bounds[3] == pytest.approx(1.41478, abs=2e-5)  # +Y is up
    assert bounds[5] == pytest.approx(2.33807, abs=2e-5)  # +Z is vehicle forward
