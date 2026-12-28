# SPDX-License-Identifier: Apache-2.0
import math

import pytest

from src.mobility import Pose2D
from src.perception.planar_lidar import CircleObstacle, PlanarSensorMount, SegmentObstacle
from src.perception.planar_proximity import (
    PlanarProximitySensor,
    ProximitySensorConfig,
)


def test_proximity_sensor_detects_obstacle_inside_threshold():
    sensor = PlanarProximitySensor(ProximitySensorConfig(detection_range_m=0.6, ray_count=1))
    reading = sensor.measure(Pose2D(), [CircleObstacle(0.8, 0.0, 0.3, "wheel_stop")])
    assert reading.valid and reading.detected
    assert reading.nearest_range_m == pytest.approx(0.5)
    assert reading.obstacle_id == "wheel_stop"
    assert reading.beams_tested == 1


def test_proximity_sensor_reports_obstacle_beyond_detection_threshold():
    sensor = PlanarProximitySensor(ProximitySensorConfig(
        min_range_m=0.02, max_range_m=1.5, detection_range_m=0.4, ray_count=1
    ))
    reading = sensor.measure(Pose2D(), [SegmentObstacle(0.8, -0.2, 0.8, 0.2, "wall")])
    assert reading.valid and not reading.detected
    assert reading.nearest_range_m == pytest.approx(0.8)


def test_fan_geometry_can_detect_a_lateral_object_inside_cone():
    sensor = PlanarProximitySensor(ProximitySensorConfig(
        detection_range_m=1.0, half_field_of_view_rad=math.radians(20), ray_count=5
    ))
    reading = sensor.measure(Pose2D(), [CircleObstacle(0.7, 0.15, 0.08, "corner")])
    assert reading.detected
    assert reading.nearest_range_m < 1.0


def test_object_outside_proximity_fan_is_not_detected():
    sensor = PlanarProximitySensor(ProximitySensorConfig(
        detection_range_m=1.0, half_field_of_view_rad=math.radians(10), ray_count=7
    ))
    reading = sensor.measure(Pose2D(), [CircleObstacle(0.5, 0.5, 0.05, "side")])
    assert reading.valid and not reading.detected
    assert reading.nearest_range_m is None


def test_mount_pose_and_sensor_frame_are_returned():
    mount = PlanarSensorMount(0.2, -0.1, math.pi / 2, "underbody_front_proximity_link")
    sensor = PlanarProximitySensor(ProximitySensorConfig(ray_count=1), mount)
    reading = sensor.measure(Pose2D(1.0, 2.0, 0.0), [])
    assert reading.frame_id == "underbody_front_proximity_link"
    assert reading.sensor_pose_world.x_m == pytest.approx(1.2)
    assert reading.sensor_pose_world.y_m == pytest.approx(1.9)
    assert reading.sensor_pose_world.yaw_rad == pytest.approx(math.pi / 2)


def test_dropout_is_distinct_from_a_valid_no_detection_reading():
    dropped = PlanarProximitySensor(ProximitySensorConfig(dropout_probability=0.999, seed=4))
    valid = PlanarProximitySensor(ProximitySensorConfig(dropout_probability=0.0, seed=4))
    lost = dropped.measure(Pose2D(), [])
    clear = valid.measure(Pose2D(), [])
    assert lost.dropped and not lost.valid and lost.nearest_range_m is None
    assert clear.valid and not clear.detected and not clear.dropped


def test_noise_and_dropout_repeat_with_fixed_seed():
    config = ProximitySensorConfig(range_noise_std_m=0.02, dropout_probability=0.15, seed=72)
    obstacles = [CircleObstacle(0.9, 0.0, 0.2, "post")]
    a = PlanarProximitySensor(config).measure(Pose2D(), obstacles, 0.4)
    b = PlanarProximitySensor(config).measure(Pose2D(), obstacles, 0.4)
    assert a == b


@pytest.mark.parametrize("overrides", [
    {"min_range_m": -0.1},
    {"max_range_m": 0.0},
    {"min_range_m": 0.5, "max_range_m": 0.4},
    {"detection_range_m": 0.0},
    {"detection_range_m": 2.0},
    {"half_field_of_view_rad": -0.1},
    {"half_field_of_view_rad": 2.0},
    {"ray_count": 0},
    {"range_noise_std_m": -0.1},
    {"dropout_probability": 1.0},
])
def test_invalid_proximity_configuration_is_rejected(overrides):
    with pytest.raises(ValueError):
        ProximitySensorConfig(**overrides)


def test_invalid_timestamp_and_obstacle_type_are_rejected():
    sensor = PlanarProximitySensor()
    with pytest.raises(ValueError):
        sensor.measure(Pose2D(), [], -0.1)
    with pytest.raises(TypeError):
        sensor.measure(Pose2D(), [object()])  # type: ignore[list-item]


def test_proximity_fan_reports_nearest_obstacle_not_first_input_obstacle():
    sensor = PlanarProximitySensor(ProximitySensorConfig(
        min_range_m=0.01, max_range_m=2.0, detection_range_m=1.5, ray_count=1
    ))
    far = CircleObstacle(1.5, 0.0, 0.1, "far")
    near = CircleObstacle(0.8, 0.0, 0.1, "near")
    forward = sensor.measure(Pose2D(), [far, near])
    reverse = sensor.measure(Pose2D(), [near, far])
    assert forward.nearest_range_m == pytest.approx(0.7)
    assert reverse.nearest_range_m == pytest.approx(0.7)
    assert forward.obstacle_id == reverse.obstacle_id == "near"
