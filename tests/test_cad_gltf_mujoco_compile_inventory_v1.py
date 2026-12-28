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
    assert all(item["compiled_mesh_count"] == 1 for item in result["assets"])
    assert all(item["compiled_vertex_count"] > 0 for item in result["assets"])
    assert all(item["visual_geom_collision_disabled"] for item in result["assets"])
    saved = json.loads((tmp_path / "cad_gltf_mujoco_compile_inventory_v1.json").read_text())
    assert saved == result


def test_glTF_inventory_discovers_all_supported_export_files():
    assets = discover_assets(ROOT)
    assert len(assets) >= 22  # Include new exports as they are added to cad/exports.
    assert all(path.suffix.lower() in {".gltf", ".glb"} for path in assets)
