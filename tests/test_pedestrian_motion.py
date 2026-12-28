# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.simulation.pedestrian_motion import (
    PedestrianRoute,
    pedestrian_motion_state,
    sample_pedestrian_route,
)


@pytest.fixture
def west_route():
    return PedestrianRoute(
        pedestrian_id="pedestrian_north_west",
        x_start_m=-7.8, x_end_m=-6.8, y_center_m=7.15,
        yaw_rad=0.15, cycle_period_s=10.0,
    )


def test_route_starts_and_reaches_its_endpoints(west_route):
    start = pedestrian_motion_state(west_route, 0.0)
    midpoint = pedestrian_motion_state(west_route, 5.0)
    end = pedestrian_motion_state(west_route, 10.0)
    assert start.x_m == pytest.approx(-7.8)
    assert midpoint.x_m == pytest.approx(-6.8)
    assert end.x_m == pytest.approx(-7.8)
    assert start.vx_m_s == pytest.approx(0.0, abs=1e-12)
    assert midpoint.vx_m_s == pytest.approx(0.0, abs=1e-12)


def test_peak_speed_is_bounded_and_motion_is_smooth(west_route):
    states = sample_pedestrian_route(west_route, 0.01, 10.0)
    peak = max(state.speed_m_s for state in states)
    assert peak == pytest.approx(math.pi / 10.0, rel=2e-4)
    assert peak < west_route.maximum_speed_m_s
    assert max(abs(a.vx_m_s - b.vx_m_s) for a, b in zip(states, states[1:])) < 0.01


def test_body_footprint_remains_inside_protected_sidewalk(west_route):
    states = sample_pedestrian_route(west_route, 0.05, 10.0)
    for state in states:
        assert west_route.sidewalk_y_min_m + west_route.body_clearance_radius_m <= state.y_m
        assert state.y_m <= west_route.sidewalk_y_max_m - west_route.body_clearance_radius_m
        assert state.sidewalk_clearance_m >= 0.0


def test_route_sampling_includes_requested_terminal_time(west_route):
    states = sample_pedestrian_route(west_route, 0.3, 1.0)
    assert states[-1].time_s == pytest.approx(1.0)
    assert states[0].time_s == 0.0


@pytest.mark.parametrize("bad_time", [-0.1, math.nan, math.inf])
def test_invalid_time_is_rejected(west_route, bad_time):
    with pytest.raises(ValueError):
        pedestrian_motion_state(west_route, bad_time)


@pytest.mark.parametrize("kwargs", [
    {"pedestrian_id": ""},
    {"cycle_period_s": 0.0},
    {"cycle_period_s": -1.0},
    {"y_center_m": 6.8, "body_clearance_radius_m": 0.2},
    {"maximum_speed_m_s": 0.1},
    {"body_clearance_radius_m": 0.0},
    {"x_start_m": math.inf},
])
def test_invalid_route_parameters_are_rejected(kwargs):
    defaults = dict(
        pedestrian_id="ped", x_start_m=-7.8, x_end_m=-6.8,
        y_center_m=7.15, yaw_rad=0.0,
    )
    defaults.update(kwargs)
    with pytest.raises(ValueError):
        PedestrianRoute(**defaults)


def test_invalid_sampling_period_and_duration_are_rejected(west_route):
    with pytest.raises(ValueError):
        sample_pedestrian_route(west_route, 0.0, 1.0)
    with pytest.raises(ValueError):
        sample_pedestrian_route(west_route, 0.1, -1.0)
