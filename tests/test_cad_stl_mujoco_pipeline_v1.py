# SPDX-License-Identifier: Apache-2.0
import hashlib
import json

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")
pytest.importorskip("vtk", reason="requires optional VTK visualization profile")

from simulation.experiments.scenes.probe_cad_stl_mujoco_pipeline_v1 import (
    SOURCE_STL,
    run_import_render_probe,
)


def test_cad_stl_import_scale_and_mujoco_render_are_reproducible(tmp_path):
    source_hash_before = hashlib.sha256(SOURCE_STL.read_bytes()).hexdigest()
    summary = run_import_render_probe(tmp_path, width=640, height=480)

    assert hashlib.sha256(SOURCE_STL.read_bytes()).hexdigest() == source_hash_before
    assert summary["all_checks_passed"]
    assert all(summary["checks"].values())
    assert summary["source_stl_sha256_before"] == source_hash_before
    assert summary["source_stl_sha256_after"] == source_hash_before
    assert summary["source_units"] == "mm"
    assert summary["mjcf_mesh_scale"] == [0.001, 0.001, 0.001]
    assert summary["source_triangle_count"] > 100
    assert summary["compiled_mesh_vertex_count"] > 100
    assert sorted(summary["compiled_mesh_dimensions_m"]) == pytest.approx([0.09, 0.384, 0.62])
    assert summary["render"]["width_px"] == 640
    assert summary["render"]["height_px"] == 480
    assert summary["render"]["nonzero_pixel_count"] > 0
    assert (tmp_path / summary["mjcf_path"]).is_file()
    assert (tmp_path / summary["render"]["rgb_path"]).is_file()
    stored = json.loads((tmp_path / "cad_robot_mujoco_import_summary_v1.json").read_text())
    assert stored["all_checks_passed"]


def test_cad_stl_import_rejects_small_render_dimensions_before_creating_output(tmp_path):
    with pytest.raises(ValueError, match="at least 64"):
        run_import_render_probe(tmp_path / "invalid", width=32, height=64)
    assert not (tmp_path / "invalid").exists()
