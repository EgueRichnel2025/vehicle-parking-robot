# SPDX-License-Identifier: Apache-2.0
import os

import pytest

os.environ.setdefault("MUJOCO_GL", "egl")
pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")

from PIL import Image
import numpy as np

from simulation.experiments.perception.capture_parking_robot_rgb_depth_segmentation_v1 import (
    SOURCE_SCENE,
    capture_dataset,
)


def test_mujoco_camera_dataset_exports_rgb_metric_depth_and_geometry_masks(tmp_path):
    manifest = capture_dataset(tmp_path, width=64, height=48, max_depth_m=8.0)
    assert manifest["sample_count"] == 6
    assert manifest["status"] == "RENDERED_MUJOCO_SENSOR_VIEWS_NOT_REAL_CAMERA_CALIBRATION_OR_VISION_MODEL"
    assert manifest["source_scene_sha256"]
    assert SOURCE_SCENE.is_file()
    assert {item["camera_side"] for item in manifest["samples"]} == {"front", "rear"}

    for sample in manifest["samples"]:
        files = sample["files"]
        rgb = np.asarray(Image.open(tmp_path / files["rgb"]))
        depth_preview = np.asarray(Image.open(tmp_path / files["depth_metric_preview_mm"]))
        segmentation_preview = np.asarray(Image.open(tmp_path / files["segmentation_geom_ids_preview"]))
        arrays = np.load(tmp_path / files["arrays_npz"])
        assert rgb.shape == (48, 64, 3)
        assert depth_preview.shape == (48, 64)
        assert segmentation_preview.shape == (48, 64)
        assert arrays["depth_m"].shape == (48, 64)
        assert arrays["depth_valid_mask"].shape == (48, 64)
        assert arrays["segmentation_object_id"].shape == (48, 64)
        assert arrays["segmentation_object_type"].shape == (48, 64)
        assert arrays["depth_valid_mask"].any()
        assert np.isnan(arrays["depth_m"][~arrays["depth_valid_mask"]]).all()
        assert np.isfinite(arrays["depth_m"][arrays["depth_valid_mask"]]).all()
        assert arrays["segmentation_object_id"].min() == -1
        assert sample["quality"]["depth_valid_fraction"] > 0.0
        assert len(sample["camera_world_position_m"]) == 3
        assert len(sample["intrinsics"]) == 7
