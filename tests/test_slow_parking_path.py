# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.simulation.slow_parking_path import (
    SlowParkingArc,
    SlowParkingLine,
    SlowParkingPath,
    quintic_blend,
    quintic_blend_rate,
    quintic_segment_duration,
)


def build_path():
    return SlowParkingPath((
        SlowParkingLine("aisle", -5.8, -1.8, -2.0, -1.8, 0.0, 0.35),
        SlowParkingArc("turn", -2.0, 0.2, 2.0, -math.pi / 2, math.pi / 2, 0.25),
        SlowParkingLine("bay_entry", 0.0, 0.2, 0.0, 3.7, math.pi / 2, 0.20),
    ))


def test_quintic_blend_has_zero_endpoint_velocity_and_acceleration():
    assert quintic_blend(0.0) == 0.0
    assert quintic_blend(1.0) == 1.0
    assert quintic_blend_rate(0.0) == 0.0
    assert quintic_blend_rate(1.0) == 0.0
    assert quintic_blend(0.5) == pytest.approx(0.5)
    assert quintic_blend_rate(0.5) == pytest.approx(1.875)


def test_segment_duration_respects_maximum_speed():
    duration = quintic_segment_duration(4.0, 0.4)
    assert duration == pytest.approx(18.75)
    peak = 4.0 * 1.875 / duration
    assert peak == pytest.approx(0.4)


def test_line_segment_starts_and_finishes_at_rest():
    line = SlowParkingLine("line", 0.0, 0.0, 4.0, 0.0, 0.0, 0.5)
    start = line.evaluate(0.0)
    midpoint = line.evaluate(line.duration_s / 2)
    finish = line.evaluate(line.duration_s)
    assert start.x_m == pytest.approx(0.0)
    assert finish.x_m == pytest.approx(4.0)
    assert start.speed_m_s == finish.speed_m_s == 0.0
    assert midpoint.speed_m_s == pytest.approx(0.5)


def test_arc_segment_reports_constant_curvature_and_consistent_yaw_rate():
    arc = SlowParkingArc("arc", 0.0, 0.0, 2.0, -math.pi / 2, math.pi / 2, 0.3)
    start, middle, finish = arc.evaluate(0), arc.evaluate(arc.duration_s / 2), arc.evaluate(arc.duration_s)
    assert start.x_m == pytest.approx(0.0)
    assert start.y_m == pytest.approx(-2.0)
    assert finish.x_m == pytest.approx(2.0)
    assert finish.y_m == pytest.approx(0.0)
    assert middle.curvature_inv_m == pytest.approx(0.5)
    assert middle.yaw_rate_rad_s == pytest.approx(middle.speed_m_s * 0.5)
    assert start.speed_m_s == finish.speed_m_s == 0.0


def test_negative_sweep_arc_changes_curvature_and_yaw_rate_sign():
    arc = SlowParkingArc("reverse", 0.0, 0.0, 3.0, math.pi / 2, -math.pi / 2, 0.2)
    middle = arc.evaluate(arc.duration_s / 2)
    assert middle.curvature_inv_m == pytest.approx(-1 / 3)
    assert middle.yaw_rate_rad_s < 0.0


def test_slow_parking_path_is_continuous_and_ends_in_the_bay():
    path = build_path()
    assert path.start_pose == pytest.approx((-5.8, -1.8, 0.0))
    assert path.end_pose == pytest.approx((0.0, 3.7, math.pi / 2))
    assert path.evaluate(path.duration_s).x_m == pytest.approx(0.0)
    assert path.evaluate(path.duration_s).y_m == pytest.approx(3.7)
    assert path.evaluate(path.duration_s).yaw_rad == pytest.approx(math.pi / 2)


def test_path_stops_at_segment_junctions():
    path = build_path()
    junction1 = path.segments[0].duration_s
    junction2 = junction1 + path.segments[1].duration_s
    assert path.evaluate(junction1).speed_m_s == 0.0
    assert path.evaluate(junction2).speed_m_s == 0.0
    assert path.evaluate(junction1).segment_id == "aisle"
    assert path.evaluate(junction1 + 1e-5).segment_id == "turn"


def test_path_sampling_includes_exact_final_time_and_bounded_speed():
    path = build_path()
    states = path.sample(0.1)
    assert states[0].time_s == 0.0
    assert states[-1].time_s == pytest.approx(path.duration_s)
    bounds = {"aisle": 0.35, "turn": 0.25, "bay_entry": 0.20}
    assert all(state.speed_m_s <= bounds[state.segment_id] + 1e-9 for state in states)


def test_arc_and_line_end_pose_must_join_with_matching_heading():
    line = SlowParkingLine("line", -2.0, -1.8, -2.0, -1.0, math.pi / 2, 0.2)
    wrong = SlowParkingLine("wrong", 0.0, 0.2, 0.0, 1.0, math.pi / 2, 0.2)
    with pytest.raises(ValueError, match="position discontinuity"):
        SlowParkingPath((line, wrong))


@pytest.mark.parametrize("kwargs", [
    {"maximum_speed_m_s": 0.0},
    {"end_x_m": -5.8, "end_y_m": -1.8},
    {"yaw_rad": 1.0},
])
def test_invalid_line_segments_are_rejected(kwargs):
    values = dict(segment_id="line", start_x_m=-5.8, start_y_m=-1.8,
                  end_x_m=-2.0, end_y_m=-1.8, yaw_rad=0.0, maximum_speed_m_s=0.3)
    values.update(kwargs)
    with pytest.raises(ValueError):
        SlowParkingLine(**values)


@pytest.mark.parametrize("kwargs", [
    {"radius_m": 0.0},
    {"sweep_angle_rad": 0.0},
    {"sweep_angle_rad": 7.0},
    {"maximum_speed_m_s": 0.0},
])
def test_invalid_arc_segments_are_rejected(kwargs):
    values = dict(segment_id="arc", center_x_m=0.0, center_y_m=0.0,
                  radius_m=2.0, start_angle_rad=0.0, sweep_angle_rad=math.pi/2,
                  maximum_speed_m_s=0.2)
    values.update(kwargs)
    with pytest.raises(ValueError):
        SlowParkingArc(**values)


def test_path_rejects_empty_duplicate_and_invalid_time_inputs():
    with pytest.raises(ValueError):
        SlowParkingPath(())
    line = SlowParkingLine("one", 0, 0, 1, 0, 0, 0.2)
    duplicate = SlowParkingLine("one", 1, 0, 2, 0, 0, 0.2)
    with pytest.raises(ValueError, match="unique"):
        SlowParkingPath((line, duplicate))
    path = SlowParkingPath((line,))
    with pytest.raises(ValueError):
        path.evaluate(-0.1)
    with pytest.raises(ValueError):
        path.sample(0.0)
