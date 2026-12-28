# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest
import mujoco
import numpy as np

from simulation.experiments.scenes.audit_parking_markings_and_pedestrian_zones_v1 import (
    REPORT,
    audit_scene,
)

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / "simulation/worlds/parking_surface_scene_v1.xml"
CONFIG = ROOT / "simulation/scenarios/parking_layout_v1.json"


def test_parking_stalls_road_markings_and_wheel_stops_are_complete():
    report = audit_scene()
    assert report["all_checks_passed"]
    assert all(report["checks"].values())
    assert report["counts"]["parking_stall_lines"] == 28
    assert report["counts"]["wheel_stops"] == 13
    assert report["counts"]["crosswalk_stripes"] == 4
    assert report["counts"]["crossing_stop_bars"] == 2
    assert report["counts"]["lane_dashes"] == 3
    assert report["counts"]["directional_arrow_stems"] == 4
    assert report["counts"]["directional_arrow_heads"] == 8
    assert report["counts"]["bollards"] == 4
    assert report["counts"]["pedestrian_bodies"] == 2
    assert REPORT.is_file()
    stored = json.loads(REPORT.read_text(encoding="utf-8"))
    assert stored["all_checks_passed"]


def test_south_and_north_sidewalks_are_outside_parking_stall_envelopes():
    report = audit_scene()
    bounds = report["measured_scene_bounds_m"]
    assert bounds["north_sidewalk_y"][0] > bounds["north_stall_far_edge_y"]
    assert bounds["south_sidewalk_y"][1] < bounds["south_stall_far_edge_y"]
    # Keep a small, positive separation to the south-row parking envelope.
    south_gap = bounds["south_stall_far_edge_y"] - bounds["south_sidewalk_y"][1]
    assert south_gap == pytest.approx(0.10, abs=1e-6)
    assert bounds["crosswalk_y"][0] >= bounds["circulation_aisle_y"][0]
    assert bounds["crosswalk_y"][1] <= bounds["circulation_aisle_y"][1]


def test_visual_paint_is_noncollidable_but_wheel_stops_and_walkways_remain_obstacles():
    report = audit_scene()
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    assert all(tuple(mask) == (0, 0) for mask in report["visual_marking_collision_masks"].values())
    assert all(tuple(mask) != (0, 0) for mask in report["wheel_stop_collision_masks"].values())
    for name in ("north_walk", "south_walk"):
        assert int(np.asarray(model.geom(name).contype).reshape(-1)[0]) == 1
        assert int(np.asarray(model.geom(name).conaffinity).reshape(-1)[0]) == 1
    for name in ("crossing_stop_bar_west", "crossing_stop_bar_east"):
        assert int(np.asarray(model.geom(name).contype).reshape(-1)[0]) == 0
        assert int(np.asarray(model.geom(name).conaffinity).reshape(-1)[0]) == 0


def test_scene_builder_does_not_append_legacy_log_entries():
    builder = ROOT / "simulation/experiments/scenes/build_parking_scene_v1.py"
    source = builder.read_text(encoding="utf-8")
    assert "log.open('a')" not in source
    assert "Parking exterior reference scene V1 — visual refinement" not in source
