# SPDX-License-Identifier: Apache-2.0
import hashlib
import json

import pytest


def test_mujoco_pedestrian_animation_exports_distinct_instances_and_preserves_source(tmp_path):
    pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")
    import numpy as np
    from PIL import Image
    from simulation.experiments.perception.animate_protected_sidewalk_pedestrians_v1 import (
        SOURCE_SCENE,
        capture_animation,
    )

    source_hash_before = hashlib.sha256(SOURCE_SCENE.read_bytes()).hexdigest()
    manifest = capture_animation(tmp_path, width=160, height=120)
    source_hash_after = hashlib.sha256(SOURCE_SCENE.read_bytes()).hexdigest()

    assert source_hash_before == source_hash_after == manifest["source_scene_sha256"]
    assert manifest["sample_count"] == 16
    assert manifest["clearance_audit"]["all_clearance_checks_passed"]
    assert manifest["clearance_audit"]["minimum_clearance_m"] > 0.0
    assert len(list(tmp_path.glob("*_rgb.png"))) == 16
    assert len(list(tmp_path.glob("*_semantic.png"))) == 16
    assert len(list(tmp_path.glob("*_pedestrian_instances.png"))) == 16
    assert set(manifest["animations"]) == {"CAM_TOP", "CAM_MAIN"}
    for gif_name in manifest["animations"].values():
        with Image.open(tmp_path / gif_name) as gif:
            assert gif.is_animated
            assert gif.n_frames == 8
    assert not list(SOURCE_SCENE.parent.glob(".pedestrian_motion_*.xml"))

    articulated_motion_detected = False
    for sample in manifest["samples"]:
        assert sample["visible_pedestrian_labels"]
        assert sample["both_pedestrians_visible"]
        for state in sample["pedestrian_states"].values():
            angles = state["gait_joint_angles_rad"]
            articulated_motion_detected |= any(abs(value) > 0.05 for value in angles.values())
        assert all(value > 0 for value in sample["pedestrian_instance_pixel_counts"].values())
        semantic = np.asarray(Image.open(tmp_path / sample["semantic_mask_file"]))
        instance = np.asarray(Image.open(tmp_path / sample["pedestrian_instance_mask_file"]))
        rgb = np.asarray(Image.open(tmp_path / sample["rgb_file"]))
        assert semantic.shape == instance.shape == (120, 160)
        assert rgb.shape == (120, 160, 3)
        assert set(np.unique(instance)).issubset({0, 1, 2})
        assert np.count_nonzero(instance == 1) > 0
        assert np.count_nonzero(instance == 2) > 0
    assert articulated_motion_detected


def test_animation_manifest_and_trajectory_csv_are_reproducible(tmp_path):
    pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")
    import csv
    from simulation.experiments.perception.animate_protected_sidewalk_pedestrians_v1 import (
        capture_animation,
    )
    manifest = capture_animation(tmp_path, width=160, height=120)
    manifest_path = tmp_path / "pedestrian_animation_manifest_v1.json"
    csv_path = tmp_path / manifest["trajectory_csv"]
    loaded = json.loads(manifest_path.read_text())
    assert loaded["routes"] == manifest["routes"]
    rows = list(csv.DictReader(csv_path.open(newline="")))
    assert len(rows) == 2 * 101
    assert all(f"gait_{name}_angle_rad" in rows[0] for name in
               ("leg_-1", "leg_1", "arm_-1", "arm_1"))
    assert any(abs(float(row["gait_leg_1_angle_rad"])) > 0.05 for row in rows)
    assert {row["pedestrian_id"] for row in rows} == {
        "pedestrian_north_west", "pedestrian_north_east"
    }
    assert all(float(row["static_proxy_clearance_m"]) > 0.0 for row in rows)


def test_regeneration_removes_stale_dataset_frames_but_preserves_unrelated_files(tmp_path):
    pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")
    from simulation.experiments.perception.animate_protected_sidewalk_pedestrians_v1 import (
        capture_animation,
    )
    stale = tmp_path / "cam_top_09p9s_rgb.png"
    unrelated = tmp_path / "keep_this_note.txt"
    stale.write_bytes(b"old generated output")
    unrelated.write_text("not owned by the pedestrian dataset")
    manifest = capture_animation(tmp_path, width=64, height=48)
    assert not stale.exists()
    assert unrelated.read_text() == "not owned by the pedestrian dataset"
    assert len(list(tmp_path.glob("cam_*_rgb.png"))) == manifest["sample_count"]
