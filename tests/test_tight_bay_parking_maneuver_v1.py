# SPDX-License-Identifier: Apache-2.0
import hashlib
import json

import pytest

pytest.importorskip("mujoco", reason="requires optional MuJoCo physics profile")

from simulation.experiments.parking.simulate_tight_bay_parking_maneuver_v1 import (
    SOURCE_SCENE,
    build_parking_path,
    run_scenario,
)


def test_parking_path_is_slow_stop_to_stop_and_targets_the_vacant_bay():
    path = build_parking_path()
    assert [segment.segment_id for segment in path.segments] == [
        "aisle_approach", "northbound_turn", "slow_bay_entry"
    ]
    assert path.start_pose == pytest.approx((-5.8, -1.8, 0.0))
    assert path.end_pose == pytest.approx((0.0, 3.7, 1.5707963267948966))
    assert max(segment.maximum_speed_m_s for segment in path.segments) == 0.35
    for segment in path.segments:
        assert segment.evaluate(0.0).speed_m_s == 0.0
        assert segment.evaluate(segment.duration_s).speed_m_s == 0.0


def test_tight_bay_parking_scenario_passes_geometry_and_mujoco_contact_screen(tmp_path):
    source_hash_before = hashlib.sha256(SOURCE_SCENE.read_bytes()).hexdigest()
    summary = run_scenario(tmp_path, sample_period_s=0.1)
    source_hash_after = hashlib.sha256(SOURCE_SCENE.read_bytes()).hexdigest()

    assert source_hash_before == source_hash_after == summary["source_scene_sha256"]
    assert summary["all_checks_passed"]
    assert all(summary["checks"].values())
    assert summary["mujoco_contact_screen"]["parked_vehicle_bodies"] == 13
    assert summary["mujoco_contact_screen"]["maximum_forbidden_vehicle_contact_count_in_one_sample"] == 0
    assert summary["parking_clearances_m"]["final_minimum_slot_margin"] == pytest.approx(0.162)
    assert summary["parking_clearances_m"]["minimum_sat_margin_to_parked_vehicles_along_path"] > 0.05
    assert summary["maximum_speed_by_segment_m_s"]["aisle_approach"] <= 0.35
    assert summary["maximum_speed_by_segment_m_s"]["northbound_turn"] <= 0.25
    assert summary["maximum_speed_by_segment_m_s"]["slow_bay_entry"] <= 0.20

    summary_path = tmp_path / "tight_bay_parking_summary_v1.json"
    csv_path = tmp_path / "tight_bay_parking_trajectory_v1.csv"
    image_path = tmp_path / "tight_bay_parking_topdown_v1.png"
    assert json.loads(summary_path.read_text())["all_checks_passed"]
    assert csv_path.is_file() and image_path.is_file()
    assert len(csv_path.read_text().splitlines()) == summary["path_model"]["sample_count"] + 1


def test_tight_bay_path_is_dense_and_covers_all_three_maneuver_segments():
    path = build_parking_path()
    states = path.sample(0.1)
    assert len(states) > 500
    assert all(state.speed_m_s <= 0.35 + 1e-9 for state in states)
    assert all(state.normalized_progress >= 0.0 for state in states)
    assert {state.segment_id for state in states} == {
        "aisle_approach", "northbound_turn", "slow_bay_entry"
    }
    for segment_id in ("aisle_approach", "northbound_turn", "slow_bay_entry"):
        progress = [state.normalized_progress for state in states if state.segment_id == segment_id]
        assert progress[0] <= 1e-4
        assert progress[-1] >= 1.0 - 1e-4
        assert all(a <= b for a, b in zip(progress, progress[1:]))
