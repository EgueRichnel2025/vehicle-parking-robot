# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.mobility import Pose2D
from src.perception.planar_lidar import (
    CircleObstacle,
    PlanarLidarConfig,
    PlanarLidarSimulator,
    PlanarSensorMount,
    SegmentObstacle,
)


def test_forward_ray_hits_circle_at_near_surface():
    lidar = PlanarLidarSimulator(PlanarLidarConfig(ray_count=1, min_range_m=0.01))
    scan = lidar.scan(Pose2D(), [CircleObstacle(2.0, 0.0, 0.5, "car")])
    assert scan.rays[0].range_m == pytest.approx(1.5)
    assert scan.rays[0].hit
    assert scan.rays[0].obstacle_id == "car"


def test_ray_intersects_finite_segment_and_rejects_segment_outside_beam():
    lidar = PlanarLidarSimulator(PlanarLidarConfig(ray_count=1))
    hit = lidar.scan(Pose2D(), [SegmentObstacle(3.0, -1.0, 3.0, 1.0, "wall")])
    miss = lidar.scan(Pose2D(), [SegmentObstacle(3.0, 1.0, 3.0, 2.0, "wall")])
    assert hit.rays[0].range_m == pytest.approx(3.0)
    assert hit.rays[0].obstacle_id == "wall"
    assert not miss.rays[0].hit
    assert miss.rays[0].range_m == pytest.approx(12.0)


def test_nearest_obstacle_wins_independent_of_input_order():
    near = CircleObstacle(2.0, 0.0, 0.2, "near")
    far = CircleObstacle(4.0, 0.0, 0.2, "far")
    cfg = PlanarLidarConfig(ray_count=1)
    a = PlanarLidarSimulator(cfg).scan(Pose2D(), [near, far])
    b = PlanarLidarSimulator(cfg).scan(Pose2D(), [far, near])
    assert a.rays[0] == b.rays[0]
    assert a.rays[0].obstacle_id == "near"
    assert a.rays[0].range_m == pytest.approx(1.8)


def test_sensor_mount_translation_and_yaw_are_composed_in_world_frame():
    mount = PlanarSensorMount(1.0, 0.0, 0.0, "front_lidar_link")
    lidar = PlanarLidarSimulator(PlanarLidarConfig(ray_count=1), mount)
    scan = lidar.scan(Pose2D(2.0, 3.0, math.pi / 2),
                      [CircleObstacle(2.0, 5.0, 0.25, "target")])
    assert scan.frame_id == "front_lidar_link"
    assert scan.sensor_pose_world.x_m == pytest.approx(2.0)
    assert scan.sensor_pose_world.y_m == pytest.approx(4.0)
    assert scan.sensor_pose_world.yaw_rad == pytest.approx(math.pi / 2)
    assert scan.rays[0].range_m == pytest.approx(0.75)


def test_partial_fov_has_inclusive_endpoints_and_full_circle_avoids_duplicate_ray():
    partial = PlanarLidarSimulator(PlanarLidarConfig(field_of_view_rad=math.pi, ray_count=3))
    full = PlanarLidarSimulator(PlanarLidarConfig(field_of_view_rad=2 * math.pi, ray_count=4))
    assert [ray.angle_rad for ray in partial.scan(Pose2D(), []).rays] == pytest.approx(
        [-math.pi / 2, 0.0, math.pi / 2]
    )
    full_angles = [ray.angle_rad for ray in full.scan(Pose2D(), []).rays]
    assert full_angles == pytest.approx([-math.pi, -math.pi / 2, 0.0, math.pi / 2])
    assert len(set(full_angles)) == 4


def test_minimum_and_maximum_range_clip_geometry_not_the_return_metadata():
    lidar = PlanarLidarSimulator(PlanarLidarConfig(min_range_m=0.5, max_range_m=5.0, ray_count=1))
    too_close = lidar.scan(Pose2D(), [CircleObstacle(0.2, 0.0, 0.05, "blind_zone")])
    too_far = lidar.scan(Pose2D(), [CircleObstacle(8.0, 0.0, 0.5, "far")])
    assert not too_close.rays[0].hit
    assert too_close.rays[0].range_m == 5.0
    assert not too_far.rays[0].hit
    assert too_far.rays[0].range_m == 5.0


def test_sensor_origin_inside_circle_reports_forward_exit_surface():
    lidar = PlanarLidarSimulator(PlanarLidarConfig(ray_count=1, min_range_m=0.01))
    scan = lidar.scan(Pose2D(), [CircleObstacle(0.0, 0.0, 1.0, "inside")])
    assert scan.rays[0].range_m == pytest.approx(1.0)


def test_noise_and_dropout_are_reproducible_for_identical_call_sequences():
    config = PlanarLidarConfig(ray_count=21, field_of_view_rad=math.pi, range_noise_std_m=0.03,
                               dropout_probability=0.2, seed=91)
    obstacle = [CircleObstacle(4.0, 0.0, 0.5, "post")]
    first, second = PlanarLidarSimulator(config), PlanarLidarSimulator(config)
    a = first.scan(Pose2D(), obstacle)
    b = second.scan(Pose2D(), obstacle)
    assert a == b
    assert a.dropout_count > 0
    assert any(ray.hit for ray in a.rays)
    assert all(ray.range_m is None for ray in a.rays if ray.dropped)


def test_repeated_scans_advance_the_same_deterministic_random_stream():
    config = PlanarLidarConfig(ray_count=16, range_noise_std_m=0.01, seed=4)
    obstacle = [CircleObstacle(3.0, 0.0, 0.5, "target")]
    sensor = PlanarLidarSimulator(config)
    a = sensor.scan(Pose2D(), obstacle, 0.1)
    b = sensor.scan(Pose2D(), obstacle, 0.2)
    other = PlanarLidarSimulator(config)
    assert a == other.scan(Pose2D(), obstacle, 0.1)
    assert b == other.scan(Pose2D(), obstacle, 0.2)
    assert a.stamp_s < b.stamp_s


@pytest.mark.parametrize("overrides", [
    {"min_range_m": -0.1},
    {"min_range_m": 12.0},
    {"max_range_m": 0.0},
    {"field_of_view_rad": 0.0},
    {"field_of_view_rad": 7.0},
    {"ray_count": 0},
    {"range_noise_std_m": -0.1},
    {"dropout_probability": 1.0},
])
def test_invalid_sensor_configuration_is_rejected(overrides):
    with pytest.raises(ValueError):
        PlanarLidarSimulator(PlanarLidarConfig(**overrides))


def test_invalid_sensor_mount_stamp_and_obstacles_are_rejected():
    with pytest.raises(ValueError):
        PlanarSensorMount(frame_id="  ")
    sensor = PlanarLidarSimulator()
    with pytest.raises(ValueError):
        sensor.scan(Pose2D(), [], -1.0)
    with pytest.raises(TypeError):
        sensor.scan(Pose2D(), [object()])  # type: ignore[list-item]


def test_full_circle_lidar_has_no_duplicate_direction_and_ordered_angles():
    scan = PlanarLidarSimulator(PlanarLidarConfig(ray_count=360)).scan(Pose2D(), [])
    angles = [ray.angle_rad for ray in scan.rays]
    assert len(angles) == 360
    assert len(set(angles)) == 360
    assert all(a < b for a, b in zip(angles, angles[1:]))
    assert angles[0] == pytest.approx(-math.pi)
    assert angles[-1] < math.pi


def test_tangent_circle_is_reported_at_tangent_distance():
    sensor = PlanarLidarSimulator(PlanarLidarConfig(ray_count=1))
    reading = sensor.scan(Pose2D(), [CircleObstacle(2.0, 0.5, 0.5, "tangent")]).rays[0]
    assert reading.hit
    assert reading.range_m == pytest.approx(2.0)


def test_stamp_and_nonfinite_sensor_inputs_are_validated():
    sensor = PlanarLidarSimulator()
    with pytest.raises(ValueError):
        sensor.scan(Pose2D(), [], math.inf)
    with pytest.raises(ValueError):
        PlanarSensorMount(x_m=math.nan)


def test_scan_exposes_sensor_frame_and_world_frame_hit_point_clouds():
    mount = PlanarSensorMount(1.0, 0.0, 0.0, "front_lidar_link")
    scan = PlanarLidarSimulator(PlanarLidarConfig(ray_count=1), mount).scan(
        Pose2D(2.0, 3.0, math.pi / 2),
        [CircleObstacle(2.0, 5.0, 0.25, "target")],
    )
    assert len(scan.points_sensor_m) == 1
    assert scan.points_sensor_m[0] == pytest.approx((0.75, 0.0))
    assert len(scan.points_world_m) == 1
    assert scan.points_world_m[0] == pytest.approx((2.0, 4.75))


def test_point_cloud_excludes_clear_rays_and_dropped_measurements():
    config = PlanarLidarConfig(ray_count=4, dropout_probability=0.999, seed=4)
    scan = PlanarLidarSimulator(config).scan(Pose2D(), [])
    assert scan.points_sensor_m == ()
    assert scan.points_world_m == ()
