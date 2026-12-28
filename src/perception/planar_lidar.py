# SPDX-License-Identifier: Apache-2.0
"""Deterministic 2D LiDAR ray casting against simple planar obstacle geometry.

This is a geometry-level sensor simulator for software integration. It is not
an optical model, calibrated device model, or replacement for a 3D sensor stack.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
from typing import Sequence, TypeAlias

from src.mobility import Pose2D


def _finite(value: float, name: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _positive(value: float, name: str) -> float:
    result = _finite(value, name)
    if result <= 0.0:
        raise ValueError(f"{name} must be greater than zero")
    return result


def _wrap_angle(angle_rad: float) -> float:
    return (angle_rad + math.pi) % (2.0 * math.pi) - math.pi


@dataclass(frozen=True, slots=True)
class PlanarSensorMount:
    """Sensor pose relative to its platform body frame; +X is sensor-forward."""

    x_m: float = 0.0
    y_m: float = 0.0
    yaw_rad: float = 0.0
    frame_id: str = "lidar_link"

    def __post_init__(self) -> None:
        for name in ("x_m", "y_m", "yaw_rad"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))
        if not isinstance(self.frame_id, str) or not self.frame_id.strip():
            raise ValueError("frame_id must be a non-empty string")
        object.__setattr__(self, "frame_id", self.frame_id.strip())


@dataclass(frozen=True, slots=True)
class CircleObstacle:
    """Circular obstacle in the world/map plane."""

    x_m: float
    y_m: float
    radius_m: float
    obstacle_id: str

    def __post_init__(self) -> None:
        for name in ("x_m", "y_m"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))
        object.__setattr__(self, "radius_m", _positive(self.radius_m, "radius_m"))
        if not isinstance(self.obstacle_id, str) or not self.obstacle_id.strip():
            raise ValueError("obstacle_id must be a non-empty string")
        object.__setattr__(self, "obstacle_id", self.obstacle_id.strip())


@dataclass(frozen=True, slots=True)
class SegmentObstacle:
    """Finite straight obstacle segment in the world/map plane."""

    start_x_m: float
    start_y_m: float
    end_x_m: float
    end_y_m: float
    obstacle_id: str

    def __post_init__(self) -> None:
        for name in ("start_x_m", "start_y_m", "end_x_m", "end_y_m"):
            object.__setattr__(self, name, _finite(getattr(self, name), name))
        length = math.hypot(self.end_x_m - self.start_x_m, self.end_y_m - self.start_y_m)
        if length <= 1e-12:
            raise ValueError("segment obstacle must have non-zero length")
        if not isinstance(self.obstacle_id, str) or not self.obstacle_id.strip():
            raise ValueError("obstacle_id must be a non-empty string")
        object.__setattr__(self, "obstacle_id", self.obstacle_id.strip())


PlanarObstacle: TypeAlias = CircleObstacle | SegmentObstacle


@dataclass(frozen=True, slots=True)
class PlanarLidarConfig:
    min_range_m: float = 0.05
    max_range_m: float = 12.0
    field_of_view_rad: float = 2.0 * math.pi
    ray_count: int = 181
    range_noise_std_m: float = 0.0
    dropout_probability: float = 0.0
    seed: int = 0

    def __post_init__(self) -> None:
        minimum = _finite(self.min_range_m, "min_range_m")
        maximum = _positive(self.max_range_m, "max_range_m")
        fov = _positive(self.field_of_view_rad, "field_of_view_rad")
        noise = _finite(self.range_noise_std_m, "range_noise_std_m")
        dropout = _finite(self.dropout_probability, "dropout_probability")
        if minimum < 0.0 or minimum >= maximum:
            raise ValueError("min_range_m must be nonnegative and less than max_range_m")
        if fov > 2.0 * math.pi + 1e-12:
            raise ValueError("field_of_view_rad cannot exceed 2*pi")
        if isinstance(self.ray_count, bool) or not isinstance(self.ray_count, int) or self.ray_count < 1:
            raise ValueError("ray_count must be a positive integer")
        if noise < 0.0 or not 0.0 <= dropout < 1.0:
            raise ValueError("noise must be nonnegative and dropout_probability in [0, 1)")
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ValueError("seed must be an integer")
        object.__setattr__(self, "min_range_m", minimum)
        object.__setattr__(self, "max_range_m", maximum)
        object.__setattr__(self, "field_of_view_rad", fov)
        object.__setattr__(self, "range_noise_std_m", noise)
        object.__setattr__(self, "dropout_probability", dropout)


@dataclass(frozen=True, slots=True)
class LidarRay:
    """One beam; ``range_m=None`` denotes a dropped measurement."""

    angle_rad: float
    range_m: float | None
    hit: bool
    obstacle_id: str | None
    dropped: bool = False


@dataclass(frozen=True, slots=True)
class PlanarLidarScan:
    stamp_s: float
    frame_id: str
    sensor_pose_world: Pose2D
    rays: tuple[LidarRay, ...]

    @property
    def hit_count(self) -> int:
        return sum(ray.hit for ray in self.rays)

    @property
    def dropout_count(self) -> int:
        return sum(ray.dropped for ray in self.rays)

    @property
    def points_sensor_m(self) -> tuple[tuple[float, float], ...]:
        """Hit points in the sensor frame, excluding max-range and dropped rays."""
        return tuple(
            (ray.range_m * math.cos(ray.angle_rad), ray.range_m * math.sin(ray.angle_rad))
            for ray in self.rays
            if ray.hit and ray.range_m is not None
        )

    @property
    def points_world_m(self) -> tuple[tuple[float, float], ...]:
        """Hit points transformed into the ``map``/world plane."""
        cosine = math.cos(self.sensor_pose_world.yaw_rad)
        sine = math.sin(self.sensor_pose_world.yaw_rad)
        return tuple(
            (
                self.sensor_pose_world.x_m + cosine * x_sensor - sine * y_sensor,
                self.sensor_pose_world.y_m + sine * x_sensor + cosine * y_sensor,
            )
            for x_sensor, y_sensor in self.points_sensor_m
        )


class PlanarLidarSimulator:
    """Cast a fixed angular beam pattern from a mounted sensor pose.

    The random generator persists across scans; a fixed seed and identical
    call sequence reproduce noise and dropout exactly.
    """

    def __init__(self, config: PlanarLidarConfig = PlanarLidarConfig(),
                 mount: PlanarSensorMount = PlanarSensorMount()) -> None:
        self.config = config
        self.mount = mount
        self._rng = random.Random(config.seed)

    def scan(self, platform_pose_world: Pose2D, obstacles: Sequence[PlanarObstacle],
             stamp_s: float = 0.0) -> PlanarLidarScan:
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
        angles = self._beam_angles()
        rays: list[LidarRay] = []
        for angle in angles:
            if self._rng.random() < self.config.dropout_probability:
                rays.append(LidarRay(angle, None, False, None, True))
                continue
            world_angle = sensor_pose.yaw_rad + angle
            direction = (math.cos(world_angle), math.sin(world_angle))
            nearest_range: float | None = None
            nearest_id: str | None = None
            for obstacle in obstacles:
                distance = _ray_obstacle_distance(
                    sensor_pose.x_m, sensor_pose.y_m, direction[0], direction[1],
                    obstacle, self.config.min_range_m, self.config.max_range_m,
                )
                if distance is not None and (nearest_range is None or distance < nearest_range):
                    nearest_range, nearest_id = distance, obstacle.obstacle_id
            if nearest_range is None:
                rays.append(LidarRay(angle, self.config.max_range_m, False, None))
            else:
                measured = nearest_range
                if self.config.range_noise_std_m:
                    measured += self._rng.gauss(0.0, self.config.range_noise_std_m)
                measured = min(self.config.max_range_m, max(self.config.min_range_m, measured))
                rays.append(LidarRay(angle, measured, True, nearest_id))
        return PlanarLidarScan(stamp, self.mount.frame_id, sensor_pose, tuple(rays))

    def _beam_angles(self) -> tuple[float, ...]:
        count = self.config.ray_count
        fov = self.config.field_of_view_rad
        if count == 1:
            return (0.0,)
        if math.isclose(fov, 2.0 * math.pi, rel_tol=0.0, abs_tol=1e-12):
            return tuple(-math.pi + 2.0 * math.pi * index / count for index in range(count))
        return tuple(-0.5 * fov + fov * index / (count - 1) for index in range(count))


def _cross(ax: float, ay: float, bx: float, by: float) -> float:
    return ax * by - ay * bx


def _ray_obstacle_distance(origin_x: float, origin_y: float, direction_x: float,
                           direction_y: float, obstacle: PlanarObstacle,
                           minimum: float, maximum: float) -> float | None:
    if isinstance(obstacle, CircleObstacle):
        rel_x = obstacle.x_m - origin_x
        rel_y = obstacle.y_m - origin_y
        projection = rel_x * direction_x + rel_y * direction_y
        perpendicular_sq = rel_x * rel_x + rel_y * rel_y - projection * projection
        discriminant = obstacle.radius_m * obstacle.radius_m - perpendicular_sq
        if discriminant < -1e-12:
            return None
        half_chord = math.sqrt(max(0.0, discriminant))
        near = projection - half_chord
        far = projection + half_chord
        if near >= minimum:
            distance = near
        elif near < 0.0 and far >= minimum:
            # Sensor origin is inside the obstacle: return the forward exit.
            distance = far
        else:
            return None
    else:
        segment_x = obstacle.end_x_m - obstacle.start_x_m
        segment_y = obstacle.end_y_m - obstacle.start_y_m
        offset_x = obstacle.start_x_m - origin_x
        offset_y = obstacle.start_y_m - origin_y
        denominator = _cross(direction_x, direction_y, segment_x, segment_y)
        if abs(denominator) <= 1e-12:
            return None
        distance = _cross(offset_x, offset_y, segment_x, segment_y) / denominator
        along_segment = _cross(offset_x, offset_y, direction_x, direction_y) / denominator
        if distance < minimum or not -1e-12 <= along_segment <= 1.0 + 1e-12:
            return None
    if distance > maximum:
        return None
    return max(minimum, distance)
