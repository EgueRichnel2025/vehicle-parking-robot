# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.mobility import Pose2D
from src.navigation import OccupancyGridConfig, PlanarOccupancyGrid
from src.perception import CircleObstacle, LidarRay, PlanarLidarConfig, PlanarLidarSimulator
from src.perception.planar_lidar import PlanarLidarScan


def _grid():
    return PlanarOccupancyGrid(OccupancyGridConfig(
        resolution_m=0.5, width_cells=12, height_cells=12,
        origin_x_m=-1.0, origin_y_m=-1.0,
    ))


def test_grid_starts_unknown_and_maps_world_coordinates_to_cells():
    grid = _grid()
    assert grid.cell(2, 2).state == "UNKNOWN"
    assert grid.cell(2, 2).probability is None
    assert grid.world_to_cell(0.1, 0.1) == (2, 2)
    assert grid.world_to_cell(5.0, 0.0) is None


def test_hit_ray_marks_traversed_cells_free_and_endpoint_occupied():
    grid = _grid()
    scan = PlanarLidarSimulator(PlanarLidarConfig(
        min_range_m=0.01, max_range_m=5.0, ray_count=1
    )).scan(Pose2D(), [CircleObstacle(2.4, 0.0, 0.2, "post")])
    summary = grid.update(scan)
    endpoint = grid.world_to_cell(*scan.points_world_m[0])
    assert endpoint is not None
    assert summary.occupied_cell_updates == 1
    assert summary.free_cell_updates >= 1
    assert grid.cell(*endpoint).state == "OCCUPIED"
    assert grid.cell(*endpoint).probability > 0.5
    sensor_cell = grid.world_to_cell(0.0, 0.0)
    assert sensor_cell is not None
    assert grid.cell(*sensor_cell).state == "UNCERTAIN"
    assert grid.cell(*sensor_cell).probability < 0.5


def test_clear_ray_marks_free_space_without_inventing_obstacle_endpoint():
    grid = _grid()
    scan = PlanarLidarSimulator(PlanarLidarConfig(
        min_range_m=0.01, max_range_m=2.0, ray_count=1
    )).scan(Pose2D(), [])
    summary = grid.update(scan)
    assert summary.free_cell_updates >= 1
    assert summary.occupied_cell_updates == 0
    assert all(grid.cell(ix, 2).state != "OCCUPIED" for ix in range(2, 6))


def test_dropped_ray_does_not_change_any_cell():
    grid = _grid()
    scan = PlanarLidarScan(0.0, "lidar_link", Pose2D(), (
        LidarRay(0.0, None, False, None, True),
    ))
    summary = grid.update(scan)
    assert summary.rays_dropped == 1
    assert summary.rays_integrated == 0
    assert summary.free_cell_updates == summary.occupied_cell_updates == 0
    assert grid.cell(2, 2).state == "UNKNOWN"


def test_ray_endpoint_outside_map_is_clipped_and_only_free_cells_are_marked():
    grid = PlanarOccupancyGrid(OccupancyGridConfig(
        resolution_m=0.5, width_cells=4, height_cells=4,
        origin_x_m=-1.0, origin_y_m=-1.0,
    ))
    scan = PlanarLidarSimulator(PlanarLidarConfig(
        min_range_m=0.01, max_range_m=8.0, ray_count=1
    )).scan(Pose2D(), [CircleObstacle(5.0, 0.0, 0.2, "outside")])
    summary = grid.update(scan)
    assert summary.endpoints_outside_grid == 1
    assert summary.occupied_cell_updates == 0
    assert summary.free_cell_updates > 0


def test_repeated_hits_increase_probability_and_log_odds_are_clamped():
    grid = _grid()
    scan = PlanarLidarSimulator(PlanarLidarConfig(
        min_range_m=0.01, max_range_m=5.0, ray_count=1
    )).scan(Pose2D(), [CircleObstacle(2.4, 0.0, 0.2, "post")])
    endpoint = grid.world_to_cell(*scan.points_world_m[0])
    assert endpoint is not None
    first = None
    for _ in range(20):
        grid.update(scan)
        first = grid.cell(*endpoint)
    assert first is not None
    assert first.log_odds == pytest.approx(grid.config.max_log_odds)
    assert first.probability > 0.99
    assert first.state == "OCCUPIED"


def test_scan_origin_must_be_inside_grid():
    grid = _grid()
    scan = PlanarLidarSimulator(PlanarLidarConfig(ray_count=1)).scan(
        Pose2D(10.0, 0.0), []
    )
    with pytest.raises(ValueError, match="origin"):
        grid.update(scan)


def test_world_to_cell_rejects_nonfinite_coordinates_and_cell_bounds():
    grid = _grid()
    with pytest.raises(ValueError):
        grid.world_to_cell(math.nan, 0.0)
    with pytest.raises(IndexError):
        grid.cell(12, 0)


def test_probability_rows_are_top_to_bottom_with_unknown_cells_as_none():
    grid = _grid()
    scan = PlanarLidarSimulator(PlanarLidarConfig(
        min_range_m=0.01, max_range_m=2.0, ray_count=1
    )).scan(Pose2D(), [])
    grid.update(scan)
    rows = grid.to_rows()
    assert len(rows) == 12 and all(len(row) == 12 for row in rows)
    assert any(value is not None for row in rows for value in row)
    assert any(value is None for row in rows for value in row)


@pytest.mark.parametrize("overrides", [
    {"resolution_m": 0.0},
    {"width_cells": 0},
    {"height_cells": -1},
    {"origin_x_m": math.inf},
    {"hit_log_odds": 0.0},
    {"miss_log_odds": 0.0},
    {"min_log_odds": 1.0},
    {"max_log_odds": -1.0},
    {"free_probability_threshold": 0.5},
    {"occupied_probability_threshold": 0.5},
])
def test_invalid_grid_configurations_are_rejected(overrides):
    with pytest.raises(ValueError):
        OccupancyGridConfig(**overrides)


def test_two_clear_observations_cross_the_free_probability_threshold():
    grid = _grid()
    scan = PlanarLidarSimulator(PlanarLidarConfig(
        min_range_m=0.01, max_range_m=2.0, ray_count=1
    )).scan(Pose2D(), [])
    grid.update(scan)
    grid.update(scan)
    sensor_cell = grid.world_to_cell(0.0, 0.0)
    assert sensor_cell is not None
    assert grid.cell(*sensor_cell).state == "FREE"


def test_rotated_platform_pose_places_hit_in_world_y_direction():
    grid = _grid()
    scan = PlanarLidarSimulator(PlanarLidarConfig(
        min_range_m=0.01, max_range_m=5.0, ray_count=1
    )).scan(Pose2D(yaw_rad=math.pi / 2), [CircleObstacle(0.0, 2.4, 0.2, "north_post")])
    endpoint = grid.world_to_cell(*scan.points_world_m[0])
    assert endpoint is not None
    grid.update(scan)
    assert grid.cell(*endpoint).state == "OCCUPIED"
    assert endpoint[1] > grid.world_to_cell(0.0, 0.0)[1]


def test_non_dropped_ray_without_range_is_rejected():
    grid = _grid()
    malformed = PlanarLidarScan(0.0, "lidar_link", Pose2D(), (
        LidarRay(0.0, None, False, None, False),
    ))
    with pytest.raises(ValueError, match="must contain a range"):
        grid.update(malformed)


@pytest.mark.parametrize("bad_range", [-0.1, math.nan, math.inf])
def test_negative_or_nonfinite_range_is_rejected(bad_range):
    grid = _grid()
    malformed = PlanarLidarScan(0.0, "lidar_link", Pose2D(), (
        LidarRay(0.0, bad_range, False, None, False),
    ))
    with pytest.raises(ValueError, match="ranges"):
        grid.update(malformed)
