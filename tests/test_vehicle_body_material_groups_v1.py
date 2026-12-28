# SPDX-License-Identifier: Apache-2.0
import json

import pytest

pytest.importorskip("vtk", reason="requires optional VTK visualization profile")
pytest.importorskip("mujoco", reason="requires MuJoCo simulation profile")

from simulation.experiments.scenes.export_vehicle_body_material_groups_v1 import (
    DEFAULT_DIMENSIONS_M,
    DEFAULT_SOURCE,
    run_export,
)


def test_body_visual_appearance_groups_compile_and_preserve_actor_colours(tmp_path):
    result = run_export(DEFAULT_SOURCE, tmp_path, DEFAULT_DIMENSIONS_M, width=480, height=270)
    assert result["all_checks_passed"]
    assert result["gltf_import"]["actor_count"] == 27
    assert result["gltf_import"]["appearance_group_count"] == 6
    assert len(result["appearance_groups"]) == 6
    assert result["mujoco"]["compiled_mesh_count"] == 6
    assert len(result["mujoco"]["compiled_meshes"]) == 6
    assert all(item["geom_collision_disabled"] for item in result["mujoco"]["compiled_meshes"])
    manifest = json.loads((tmp_path / "vehicle_body_visual_material_manifest_v1.json").read_text())
    assert manifest["source_glb_unchanged"]
    assert manifest["all_assets_visual_only"]
    assert manifest["all_assets_collision_disabled"]
    assert len(manifest["assets"]) == 6
    assert len({tuple(round(value, 3) for value in item["rgba"]) for item in manifest["assets"]}) == 6
    for item in manifest["assets"]:
        assert (tmp_path / item["file"]).is_file()
        assert item["stl_triangle_count"] > 0


def test_body_material_group_dimension_validation_rejects_invalid_envelope(tmp_path):
    with pytest.raises(ValueError, match="finite positive"):
        run_export(DEFAULT_SOURCE, tmp_path, (4.67, 0.0, 1.09), width=480, height=270)
