# SPDX-License-Identifier: Apache-2.0
"""Fan-beam proximity sensor simulation using planar obstacle ray geometry."""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Sequence

from src.mobility import Pose2D
from .planar_lidar import (
    CircleObstacle,
    PlanarObstacle,
    PlanarSensorMount,
    SegmentObstacle,
    _finite,
    _positive,
    _ray_obstacle_distance,
)


@dataclass(frozen=True, slots=True)
class ProximitySensorConfig:
    min_range_m: float = 0.02
    max_range_m: float = 1.5
    detection_range_m: float = 0.5
    half_field_of_view_rad: float = math.radians(12.0)
    ray_count: int = 5
    range_noise_std_m: float = 0.0
    dropout_probability: float = 0.0
    seed: int = 0

    def __post_init__(self) -> None:
        minimum = _finite(self.min_range_m, "min_range_m")
        maximum = _positive(self.max_range_m, "max_range_m")
        detection = _positive(self.detection_range_m, "detection_range_m")
        half_fov = _finite(self.half_field_of_view_rad, "half_field_of_view_rad")
        noise = _finite(self.range_noise_std_m, "range_noise_std_m")
        dropout = _finite(self.dropout_probability, "dropout_probability")
        if minimum < 0.0 or minimum >= maximum:
            raise ValueError("min_range_m must be nonnegative and less than max_range_m")
        if not minimum <= detection <= maximum:
            raise ValueError("detection_range_m must be between min_range_m and max_range_m")
        if not 0.0 <= half_fov <= math.pi / 2.0:
            raise ValueError("half_field_of_view_rad must be in [0, pi/2]")
        if isinstance(self.ray_count, bool) or not isinstance(self.ray_count, int) or self.ray_count < 1:
            raise ValueError("ray_count must be a positive integer")
        if noise < 0.0 or not 0.0 <= dropout < 1.0:
            raise ValueError("noise must be nonnegative and dropout_probability in [0, 1)")
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ValueError("seed must be an integer")
        object.__setattr__(self, "min_range_m", minimum)
        object.__setattr__(self, "max_range_m", maximum)
        object.__setattr__(self, "detection_range_m", detection)
        object.__setattr__(self, "half_field_of_view_rad", half_fov)
        object.__setattr__(self, "range_noise_std_m", noise)
        object.__setattr__(self, "dropout_probability", dropout)


@dataclass(frozen=True, slots=True)
class ProximityReading:
    stamp_s: float
    frame_id: str
    sensor_pose_world: Pose2D
    valid: bool
    detected: bool
    nearest_range_m: float | None
    obstacle_id: str | None
    beams_tested: int
    dropped: bool = False


class PlanarProximitySensor:
    """Estimate nearest obstacle in a short-range fan around sensor +X.

    The fan is a set of geometric rays, not a continuous cone or a model of
    ultrasonic/IR time-of-flight, reflectivity, material, or crosstalk.
    """

    def __init__(self, config: ProximitySensorConfig = ProximitySensorConfig(),
                 mount: PlanarSensorMount = PlanarSensorMount(frame_id="proximity_link")) -> None:
        self.config = config
        self.mount = mount
        self._rng = random.Random(config.seed)

    def measure(self, platform_pose_world: Pose2D, obstacles: Sequence[PlanarObstacle],
                stamp_s: float = 0.0) -> ProximityReading:
        stamp = _finite(stamp_s, "stamp_s")
        if stamp < 0.0:
            raise ValueError("stamp_s must be nonnegative")
        for obstacle in obstacles:
            if not isinstance(obstacle, (CircleObstacle, SegmentObstacle)):
                raise TypeError("obstacles must be CircleObstacle or SegmentObstacle instances")

        body_yaw = platform_pose_world.yaw_rad
        cos_yaw, sin_yaw = math.cos(body_yaw), math.sin(body_yaw)
        sensor_pose = Pose2D(
            platform_pose_world.x_m + cos_yaw * self.mount.x_m - sin_yaw * self.mount.y_m,
            platform_pose_world.y_m + sin_yaw * self.mount.x_m + cos_yaw * self.mount.y_m,
            body_yaw + self.mount.yaw_rad,
        )
        if self._rng.random() < self.config.dropout_probability:
            return ProximityReading(stamp, self.mount.frame_id, sensor_pose,
                                    False, False, None, None, 0, True)

        nearest_range: float | None = None
        nearest_id: str | None = None
        count = self.config.ray_count
        half_fov = self.config.half_field_of_view_rad
        if count == 1:
            angles = (0.0,)
        else:
            angles = tuple(-half_fov + 2.0 * half_fov * index / (count - 1)
                           for index in range(count))
        for angle in angles:
            world_angle = sensor_pose.yaw_rad + angle
            direction_x, direction_y = math.cos(world_angle), math.sin(world_angle)
            for obstacle in obstacles:
                distance = _ray_obstacle_distance(
                    sensor_pose.x_m, sensor_pose.y_m, direction_x, direction_y,
                    obstacle, self.config.min_range_m, self.config.max_range_m,
                )
                if distance is not None and (nearest_range is None or distance < nearest_range):
                    nearest_range, nearest_id = distance, obstacle.obstacle_id
        if nearest_range is not None and self.config.range_noise_std_m:
            nearest_range += self._rng.gauss(0.0, self.config.range_noise_std_m)
            nearest_range = min(self.config.max_range_m,
                                max(self.config.min_range_m, nearest_range))
        detected = nearest_range is not None and nearest_range <= self.config.detection_range_m
        return ProximityReading(
            stamp, self.mount.frame_id, sensor_pose, True, detected,
            nearest_range, nearest_id, len(angles), False,
        )

