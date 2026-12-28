# SPDX-License-Identifier: Apache-2.0
import hashlib
import json

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")
pytest.importorskip("vtk", reason="requires optional VTK visualization profile")

from simulation.experiments.scenes.audit_cad_gltf_mujoco_bridge_v1 import DEFAULT_SOURCE, run_bridge


def test_gltf_scene_imports_through_stl_mujoco_and_rgb_without_mutating_source(tmp_path):
    before = hashlib.sha256(DEFAULT_SOURCE.read_bytes()).hexdigest()
    result = run_bridge(DEFAULT_SOURCE, tmp_path, width=640, height=480)
    assert hashlib.sha256(DEFAULT_SOURCE.read_bytes()).hexdigest() == before
    assert result["all_checks_passed"]
    assert all(result["checks"].values())
    assert result["scene"]["actor_count"] > 1
    assert result["merged_stl"]["triangle_count"] > 1000
    assert sorted(result["mjcf"]["compiled_dimensions_m"]) == pytest.approx([0.09, 0.384, 0.62], abs=2e-5)
    assert result["render"]["width_px"] == 640
    assert result["render"]["height_px"] == 480
    stored = json.loads((tmp_path / "cad_gltf_mujoco_bridge_summary_v1.json").read_text())
    assert stored["all_checks_passed"]
    assert (tmp_path / result["render"]["path"]).is_file()


def test_gltf_bridge_rejects_too_small_render_before_output_creation(tmp_path):
    with pytest.raises(ValueError, match="at least 64"):
        run_bridge(DEFAULT_SOURCE, tmp_path / "invalid", width=32, height=64)
    assert not (tmp_path / "invalid").exists()


def test_vehicle_reference_gltf_scene_also_compiles_and_renders(tmp_path):
    source = DEFAULT_SOURCE.parents[1] / "vehicle" / "elantra_se_2025_reference_envelope.gltf"
    result = run_bridge(source, tmp_path, width=640, height=480)
    assert result["all_checks_passed"]
    assert result["scene"]["actor_count"] == 31
    assert result["merged_stl"]["triangle_count"] > 4000
    assert sorted(result["mjcf"]["compiled_dimensions_m"]) == pytest.approx([1.415, 1.825, 4.676], abs=0.01)
    assert all(result["checks"].values())
