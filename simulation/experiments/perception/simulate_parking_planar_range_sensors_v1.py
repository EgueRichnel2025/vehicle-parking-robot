#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Generate a deterministic synthetic parking scene LiDAR/proximity example."""
from __future__ import annotations

import argparse
import csv
from dataclasses import asdict
import json
import math
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.mobility import Pose2D
from src.perception import (
    CircleObstacle,
    PlanarLidarConfig,
    PlanarLidarSimulator,
    PlanarProximitySensor,
    PlanarSensorMount,
    ProximitySensorConfig,
    SegmentObstacle,
)


def _rectangle(prefix: str, x_min: float, y_min: float,
               x_max: float, y_max: float) -> list[SegmentObstacle]:
    return [
        SegmentObstacle(x_min, y_min, x_max, y_min, f"{prefix}_south"),
        SegmentObstacle(x_max, y_min, x_max, y_max, f"{prefix}_east"),
        SegmentObstacle(x_max, y_max, x_min, y_max, f"{prefix}_north"),
        SegmentObstacle(x_min, y_max, x_min, y_min, f"{prefix}_west"),
    ]


def simulate_synthetic_parking_scene() -> dict[str, Any]:
    """Return all measurements; every obstacle/dimension is an explicit proxy."""
    obstacles = [
        SegmentObstacle(-3.5, -3.0, 3.5, -3.0, "garage_south_wall"),
        SegmentObstacle(-3.5, 3.0, 3.5, 3.0, "garage_north_wall"),
        SegmentObstacle(-3.5, -3.0, -3.5, 3.0, "garage_west_wall"),
        SegmentObstacle(3.5, -3.0, 3.5, 3.0, "garage_east_wall"),
        *_rectangle("parked_vehicle_proxy", 1.7, 0.8, 3.0, 2.1),
        CircleObstacle(-1.25, -1.35, 0.18, "column_proxy"),
        SegmentObstacle(0.98, -0.32, 0.98, 0.32, "front_parking_stop_proxy"),
        SegmentObstacle(-0.98, -0.32, -0.98, 0.32, "rear_parking_stop_proxy"),
    ]

    platform_pose = Pose2D(0.0, 0.0, 0.0)
    rear_pose = Pose2D(0.0, 0.0, math.pi)
    lidar_fov = 1.5 * math.pi
    front_lidar_config = PlanarLidarConfig(
        min_range_m=0.08, max_range_m=8.0, field_of_view_rad=lidar_fov,
        ray_count=121, range_noise_std_m=0.008,
        dropout_probability=0.01, seed=20261228,
    )
    rear_lidar_config = PlanarLidarConfig(
        min_range_m=0.08, max_range_m=8.0, field_of_view_rad=lidar_fov,
        ray_count=121, range_noise_std_m=0.008,
        dropout_probability=0.01, seed=20261229,
    )
    front_lidar_mount = PlanarSensorMount(0.35, 0.0, 0.0, "front_lidar_link")
    rear_lidar_mount = PlanarSensorMount(0.35, 0.0, 0.0, "rear_lidar_link")
    front_lidar = PlanarLidarSimulator(front_lidar_config, front_lidar_mount).scan(
        platform_pose, obstacles, stamp_s=1.0
    )
    rear_lidar = PlanarLidarSimulator(rear_lidar_config, rear_lidar_mount).scan(
        rear_pose, obstacles, stamp_s=1.0
    )

    proximity_config = ProximitySensorConfig(
        min_range_m=0.03, max_range_m=1.0, detection_range_m=0.65,
        half_field_of_view_rad=0.18, ray_count=7,
        range_noise_std_m=0.003,
    )
    front_proximity_mount = PlanarSensorMount(
        0.42, 0.0, 0.0, "front_underbody_proximity_link"
    )
    rear_proximity_mount = PlanarSensorMount(
        0.42, 0.0, 0.0, "rear_underbody_proximity_link"
    )
    front_proximity_values = asdict(proximity_config)
    rear_proximity_values = asdict(proximity_config)
    front_proximity_values["seed"] = 51
    rear_proximity_values["seed"] = 52
    front_proximity_config = ProximitySensorConfig(**front_proximity_values)
    rear_proximity_config = ProximitySensorConfig(**rear_proximity_values)
    front_proximity = PlanarProximitySensor(
        front_proximity_config, front_proximity_mount
    ).measure(platform_pose, obstacles, stamp_s=1.0)
    rear_proximity = PlanarProximitySensor(
        rear_proximity_config, rear_proximity_mount
    ).measure(rear_pose, obstacles, stamp_s=1.0)

    scans = {"front_lidar": front_lidar, "rear_lidar": rear_lidar}
    scan_summary = {}
    ray_rows = []
    for name, scan in scans.items():
        scan_summary[name] = {
            "frame_id": scan.frame_id,
            "config": asdict(front_lidar_config if name == "front_lidar" else rear_lidar_config),
            "mount": asdict(front_lidar_mount if name == "front_lidar" else rear_lidar_mount),
            "stamp_s": scan.stamp_s,
            "ray_count": len(scan.rays),
            "hit_count": scan.hit_count,
            "dropout_count": scan.dropout_count,
            "clear_count": len(scan.rays) - scan.hit_count - scan.dropout_count,
            "sensor_pose_world": {
                "x_m": scan.sensor_pose_world.x_m,
                "y_m": scan.sensor_pose_world.y_m,
                "yaw_rad": scan.sensor_pose_world.yaw_rad,
            },
            "points_world_m": [list(point) for point in scan.points_world_m],
        }
        for index, ray in enumerate(scan.rays):
            # Derive each point from its beam so clear/dropout rays remain represented.
            x_world = y_world = None
            if ray.hit and ray.range_m is not None:
                angle = scan.sensor_pose_world.yaw_rad + ray.angle_rad
                x_world = scan.sensor_pose_world.x_m + ray.range_m * math.cos(angle)
                y_world = scan.sensor_pose_world.y_m + ray.range_m * math.sin(angle)
            ray_rows.append({
                "sensor": name,
                "beam_index": index,
                "angle_sensor_rad": ray.angle_rad,
                "range_m": ray.range_m,
                "hit": ray.hit,
                "dropped": ray.dropped,
                "obstacle_id": ray.obstacle_id,
                "point_world_x_m": x_world,
                "point_world_y_m": y_world,
            })

    proximity = {
        "front_underbody": _proximity_dict(front_proximity),
        "rear_underbody": _proximity_dict(rear_proximity),
    }
    return {
        "schema_version": 1,
        "scenario": "synthetic_parking_planar_range_sensors",
        "status": "GEOMETRY_PROXY_DEMONSTRATION_NOT_HARDWARE_VALIDATION",
        "units": {"distance": "m", "angle": "rad", "time": "s"},
        "obstacle_count": len(obstacles),
        "obstacles": [
            {"type": type(item).__name__, **asdict(item)}
            for item in obstacles
        ],
        "lidar": scan_summary,
        "proximity": {
            "front_underbody": {
                **proximity["front_underbody"],
                "config": asdict(front_proximity_config),
                "mount": asdict(front_proximity_mount),
            },
            "rear_underbody": {
                **proximity["rear_underbody"],
                "config": asdict(rear_proximity_config),
                "mount": asdict(rear_proximity_mount),
            },
        },
        "ray_rows": ray_rows,
    }


def _proximity_dict(reading: Any) -> dict[str, Any]:
    return {
        "frame_id": reading.frame_id,
        "stamp_s": reading.stamp_s,
        "valid": reading.valid,
        "detected": reading.detected,
        "nearest_range_m": reading.nearest_range_m,
        "obstacle_id": reading.obstacle_id,
        "beams_tested": reading.beams_tested,
        "dropped": reading.dropped,
    }


def write_results(output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    result = simulate_synthetic_parking_scene()
    json_path = output_dir / "planar_range_sensors_synthetic_parking_v1.json"
    csv_path = output_dir / "planar_range_sensors_synthetic_parking_v1.csv"
    serializable = {key: value for key, value in result.items() if key != "ray_rows"}
    json_path.write_text(json.dumps(serializable, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(result["ray_rows"][0]))
        writer.writeheader()
        writer.writerows(result["ray_rows"])
    return {"json": json_path, "csv": csv_path}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path,
                        default=Path("simulation/results"))
    args = parser.parse_args()
    paths = write_results(args.output_dir)
    result = simulate_synthetic_parking_scene()
    print(json.dumps({
        "json": str(paths["json"]),
        "csv": str(paths["csv"]),
        "front_lidar_hits": result["lidar"]["front_lidar"]["hit_count"],
        "rear_lidar_hits": result["lidar"]["rear_lidar"]["hit_count"],
        "front_proximity_detected": result["proximity"]["front_underbody"]["detected"],
        "rear_proximity_detected": result["proximity"]["rear_underbody"]["detected"],
    }, indent=2))


if __name__ == "__main__":
    main()
