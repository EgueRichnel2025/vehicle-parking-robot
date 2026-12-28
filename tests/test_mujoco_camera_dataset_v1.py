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


def test_geometry_name_mapping_is_explicit_and_unknown_names_stay_unknown():
    from simulation.experiments.perception.capture_parking_robot_rgb_depth_segmentation_v1 import (
        semantic_class_for_geom_name,
    )
    assert semantic_class_for_geom_name("main_vehicle_elantra_front_bumper") == 2
    assert semantic_class_for_geom_name("south_parked_4_tire_1") == 2
    assert semantic_class_for_geom_name("robot_F01_front_bezel") == 3
    assert semantic_class_for_geom_name("pedestrian_north_west_torso") == 4
    assert semantic_class_for_geom_name("wheel_stop_1") == 5
    assert semantic_class_for_geom_name("tree_canopy_0") == 6
    assert semantic_class_for_geom_name("front_robot_planned_path") == 8
    assert semantic_class_for_geom_name("unmapped_geom_name") == 7


def test_camera_capture_exports_pseudo_semantic_masks(tmp_path):
    manifest = capture_dataset(tmp_path, width=64, height=48)
    legend = manifest["semantic_annotation_representation"]["class_legend"]
    assert legend["2"] == "vehicle"
    assert legend["4"] == "pedestrian_or_driver"
    assert legend["8"] == "visualization_overlay_ignore"
    for sample in manifest["samples"]:
        arrays = np.load(tmp_path / sample["files"]["arrays_npz"])
        semantic = arrays["semantic_class_id"]
        preview = np.asarray(Image.open(tmp_path / sample["files"]["semantic_class_ids_preview"]))
        assert semantic.shape == (48, 64)
        assert preview.shape == (48, 64)
        assert np.array_equal(semantic, preview)
        assert set(np.unique(semantic)).issubset(set(map(int, legend)))
