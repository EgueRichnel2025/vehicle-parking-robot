# SPDX-License-Identifier: Apache-2.0
import csv
import hashlib
import json

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")

from simulation.experiments.visualization.animate_demo_vehicle_pickup_v1 import (
    SOURCE_SCENE,
    run_animation,
)


def test_demo_vehicle_pickup_animation_is_reproducible_and_read_only(tmp_path):
    source_hash = hashlib.sha256(SOURCE_SCENE.read_bytes()).hexdigest()
    summary = run_animation(tmp_path, sample_period_s=0.25, frame_count=4,
                            width=480, height=270)
    assert hashlib.sha256(SOURCE_SCENE.read_bytes()).hexdigest() == source_hash
    assert summary["source_scene_sha256_before"] == source_hash
    assert summary["source_scene_sha256_after"] == source_hash
    assert summary["all_checks_passed"]
    assert all(summary["checks"].values())
    assert summary["clearance_screen"]["parked_vehicle_count"] == 13
    assert summary["contact_screen"]["maximum_forbidden_contacts_in_one_state"] == 0
    assert summary["wheel_animation"]["hinge_count"] == 4
    assert summary["path"]["sample_count"] > 10
    assert summary["pickup_zone"]["longitudinal_reference_margin_m"] == pytest.approx(0.112)
    assert summary["pickup_zone"]["lateral_reference_margin_m"] == pytest.approx(0.437)
    assert len(list((tmp_path / "frames").rglob("*.png"))) == 8
    assert all((tmp_path / path).is_file() for path in summary["render"]["gifs"].values())
    assert (tmp_path / summary["render"]["storyboard"]).is_file()
    assert len(summary["render"]["artifact_sha256"]) == 1 + 1 + 2 + 8
    with (tmp_path / summary["trajectory_csv"]).open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == summary["path"]["sample_count"]
    assert float(rows[-1]["wheel_front_left_angle_rad"]) < -1.0
    stored = json.loads((tmp_path / "demo_vehicle_pickup_summary_v1.json").read_text())
    assert stored["all_checks_passed"]
    from PIL import Image
    for gif_name in summary["render"]["gifs"].values():
        with Image.open(tmp_path / gif_name) as gif:
            assert gif.n_frames == 4
    assert not list(SOURCE_SCENE.parent.glob("parking_surface_scene_vehicle_animation_*.xml"))


def test_demo_vehicle_pickup_animation_rejects_invalid_frame_configuration(tmp_path):
    with pytest.raises(ValueError, match="frame_count"):
        run_animation(tmp_path / "invalid", frame_count=1)
    assert not (tmp_path / "invalid").exists()
