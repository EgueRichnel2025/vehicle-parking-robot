#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a 2D occupancy map from the deterministic synthetic parking LiDAR scans."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.mobility import Pose2D
from src.navigation import OccupancyGridConfig, PlanarOccupancyGrid
from src.perception import LidarRay
from src.perception.planar_lidar import PlanarLidarScan
from simulation.experiments.perception.simulate_parking_planar_range_sensors_v1 import (
    simulate_synthetic_parking_scene,
)


def build_synthetic_occupancy_map() -> dict[str, Any]:
    """Rebuild scans from the scenario's complete per-beam records and map them."""
    scenario = simulate_synthetic_parking_scene()
    grid_config = OccupancyGridConfig(
        resolution_m=0.10, width_cells=240, height_cells=240,
        origin_x_m=-12.0, origin_y_m=-12.0,
    )
    grid = PlanarOccupancyGrid(grid_config)
    update_summaries: dict[str, dict[str, int]] = {}
    for sensor_name, sensor_summary in scenario["lidar"].items():
        pose_data = sensor_summary["sensor_pose_world"]
        pose = Pose2D(pose_data["x_m"], pose_data["y_m"], pose_data["yaw_rad"])
        rays = tuple(
            LidarRay(
                angle_rad=row["angle_sensor_rad"],
                range_m=row["range_m"],
                hit=row["hit"],
                obstacle_id=row["obstacle_id"],
                dropped=row["dropped"],
            )
            for row in scenario["ray_rows"]
            if row["sensor"] == sensor_name
        )
        scan = PlanarLidarScan(
            stamp_s=sensor_summary["stamp_s"],
            frame_id=sensor_summary["frame_id"],
            sensor_pose_world=pose,
            rays=rays,
        )
        summary = grid.update(scan)
        update_summaries[sensor_name] = {
            "rays_total": summary.rays_total,
            "rays_integrated": summary.rays_integrated,
            "rays_dropped": summary.rays_dropped,
            "free_cell_updates": summary.free_cell_updates,
            "occupied_cell_updates": summary.occupied_cell_updates,
            "endpoints_outside_grid": summary.endpoints_outside_grid,
        }

    counts = {"UNKNOWN": 0, "FREE": 0, "OCCUPIED": 0, "UNCERTAIN": 0}
    observed_cells = []
    for iy in range(grid_config.height_cells):
        for ix in range(grid_config.width_cells):
            cell = grid.cell(ix, iy)
            counts[cell.state] += 1
            if cell.state != "UNKNOWN":
                observed_cells.append({
                    "x_index": cell.x_index,
                    "y_index": cell.y_index,
                    "center_x_m": cell.center_x_m,
                    "center_y_m": cell.center_y_m,
                    "log_odds": cell.log_odds,
                    "probability": cell.probability,
                    "observations": cell.observations,
                    "state": cell.state,
                })
    return {
        "schema_version": 1,
        "scenario": "synthetic_parking_planar_range_sensors",
        "status": "SYNTHETIC_OCCUPANCY_MAP_NOT_A_NAVIGATION_OR_SAFETY_MAP",
        "frame_id": "map",
        "grid": {
            "resolution_m": grid_config.resolution_m,
            "width_cells": grid_config.width_cells,
            "height_cells": grid_config.height_cells,
            "origin_x_m": grid_config.origin_x_m,
            "origin_y_m": grid_config.origin_y_m,
            "bounds_world_m": list(grid.bounds_world_m),
        },
        "input_scans": update_summaries,
        "cell_state_counts": counts,
        "observed_cell_count": len(observed_cells),
        "cells": observed_cells,
    }


def write_results(output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    result = build_synthetic_occupancy_map()
    json_path = output_dir / "synthetic_parking_occupancy_map_v1.json"
    csv_path = output_dir / "synthetic_parking_occupancy_map_v1.csv"
    summary = {key: value for key, value in result.items() if key != "cells"}
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    fields = [
        "x_index", "y_index", "center_x_m", "center_y_m", "log_odds",
        "probability", "observations", "state",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result["cells"])
    return {"json": json_path, "csv": csv_path}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("simulation/results"))
    args = parser.parse_args()
    paths = write_results(args.output_dir)
    result = build_synthetic_occupancy_map()
    print(json.dumps({
        "json": str(paths["json"]),
        "csv": str(paths["csv"]),
        "cell_state_counts": result["cell_state_counts"],
        "observed_cell_count": result["observed_cell_count"],
    }, indent=2))


if __name__ == "__main__":
    main()
