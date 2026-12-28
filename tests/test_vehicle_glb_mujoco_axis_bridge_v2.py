# SPDX-License-Identifier: Apache-2.0
import json

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")
pytest.importorskip("vtk", reason="requires optional VTK visualization profile")
from simulation.experiments.scenes.audit_vehicle_glb_mujoco_axis_bridge_v2 import (
    DEFAULT_OUTPUT,
    run_axis_bridge,
)


def test_coordinate_aligned_vehicle_glb_is_converted_into_project_z_up_mujoco_scene(tmp_path):
    result = run_axis_bridge(tmp_path, width=640, height=480)
    assert result["all_checks_passed"]
    assert all(result["checks"].values())
    assert result["gltf_import"]["actor_count"] == 79
    assert result["axis_conversion"]["rotation"] == "+90 degrees around world X"
    assert result["axis_conversion"]["converted_dimensions_project_axes_m"] == pytest.approx(
        [4.67614, 2.0500, 1.41478], abs=0.002
    )
    assert result["mujoco"]["mesh_scale"] == [1.0, 1.0, 1.0]
    assert result["mujoco"]["mesh_vertex_count"] > 1000
    assert (tmp_path / result["render"]["path"]).is_file()
    stored = json.loads((tmp_path / "vehicle_glb_mujoco_axis_bridge_summary_v2.json").read_text())
    assert stored["all_checks_passed"]
