# SPDX-License-Identifier: Apache-2.0
"""Small log-odds occupancy grid updated from planar range scans."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from src.perception.planar_lidar import PlanarLidarScan

CellState = Literal["UNKNOWN", "FREE", "OCCUPIED", "UNCERTAIN"]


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


@dataclass(frozen=True, slots=True)
class OccupancyGridConfig:
    resolution_m: float = 0.10
    width_cells: int = 240
    height_cells: int = 240
    origin_x_m: float = -12.0
    origin_y_m: float = -12.0
    hit_log_odds: float = 0.85
    miss_log_odds: float = -0.40
    min_log_odds: float = -5.0
    max_log_odds: float = 5.0
    free_probability_threshold: float = 0.35
    occupied_probability_threshold: float = 0.65

    def __post_init__(self) -> None:
        resolution = _positive(self.resolution_m, "resolution_m")
        for name in ("width_cells", "height_cells"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        origin_x = _finite(self.origin_x_m, "origin_x_m")
        origin_y = _finite(self.origin_y_m, "origin_y_m")
        hit = _positive(self.hit_log_odds, "hit_log_odds")
        miss = _finite(self.miss_log_odds, "miss_log_odds")
        minimum = _finite(self.min_log_odds, "min_log_odds")
        maximum = _finite(self.max_log_odds, "max_log_odds")
        free_threshold = _finite(self.free_probability_threshold, "free_probability_threshold")
        occupied_threshold = _finite(self.occupied_probability_threshold,
                                     "occupied_probability_threshold")
        if miss >= 0.0:
            raise ValueError("miss_log_odds must be negative")
        if minimum >= 0.0 or maximum <= 0.0 or minimum >= maximum:
            raise ValueError("log-odds clamps must straddle zero")
        if not 0.0 < free_threshold < 0.5 < occupied_threshold < 1.0:
            raise ValueError("probability thresholds must bracket 0.5")
        object.__setattr__(self, "resolution_m", resolution)
        object.__setattr__(self, "origin_x_m", origin_x)
        object.__setattr__(self, "origin_y_m", origin_y)
        object.__setattr__(self, "hit_log_odds", hit)
        object.__setattr__(self, "miss_log_odds", miss)
        object.__setattr__(self, "min_log_odds", minimum)
        object.__setattr__(self, "max_log_odds", maximum)
        object.__setattr__(self, "free_probability_threshold", free_threshold)
        object.__setattr__(self, "occupied_probability_threshold", occupied_threshold)


@dataclass(frozen=True, slots=True)
class OccupancyCell:
    x_index: int
    y_index: int
    center_x_m: float
    center_y_m: float
    log_odds: float
    probability: float | None
    observations: int
    state: CellState


@dataclass(frozen=True, slots=True)
class OccupancyUpdateSummary:
    rays_total: int
    rays_integrated: int
    rays_dropped: int
    free_cell_updates: int
    occupied_cell_updates: int
    endpoints_outside_grid: int


class PlanarOccupancyGrid:
    """Grid in a fixed world/map frame; rows are stored with y increasing upward."""

    def __init__(self, config: OccupancyGridConfig = OccupancyGridConfig()) -> None:
        self.config = config
        self._log_odds = [[0.0 for _ in range(config.width_cells)]
                          for _ in range(config.height_cells)]
        self._observations = [[0 for _ in range(config.width_cells)]
                              for _ in range(config.height_cells)]

    @property
    def bounds_world_m(self) -> tuple[float, float, float, float]:
        cfg = self.config
        return (
            cfg.origin_x_m,
            cfg.origin_y_m,
            cfg.origin_x_m + cfg.width_cells * cfg.resolution_m,
            cfg.origin_y_m + cfg.height_cells * cfg.resolution_m,
        )

    def world_to_cell(self, x_m: float, y_m: float) -> tuple[int, int] | None:
        x, y = _finite(x_m, "x_m"), _finite(y_m, "y_m")
        cfg = self.config
        ix = math.floor((x - cfg.origin_x_m) / cfg.resolution_m)
        iy = math.floor((y - cfg.origin_y_m) / cfg.resolution_m)
        if 0 <= ix < cfg.width_cells and 0 <= iy < cfg.height_cells:
            return ix, iy
        return None

    def cell(self, x_index: int, y_index: int) -> OccupancyCell:
        if not 0 <= x_index < self.config.width_cells:
            raise IndexError("x_index is outside the occupancy grid")
        if not 0 <= y_index < self.config.height_cells:
            raise IndexError("y_index is outside the occupancy grid")
        log_odds = self._log_odds[y_index][x_index]
        count = self._observations[y_index][x_index]
        probability = _logistic(log_odds) if count else None
        if count == 0:
            state: CellState = "UNKNOWN"
        elif probability >= self.config.occupied_probability_threshold:
            state = "OCCUPIED"
        elif probability <= self.config.free_probability_threshold:
            state = "FREE"
        else:
            state = "UNCERTAIN"
        return OccupancyCell(
            x_index, y_index,
            self.config.origin_x_m + (x_index + 0.5) * self.config.resolution_m,
            self.config.origin_y_m + (y_index + 0.5) * self.config.resolution_m,
            log_odds, probability, count, state,
        )

    def update(self, scan: PlanarLidarScan) -> OccupancyUpdateSummary:
        """Integrate a scan; dropped rays are ignored, clear rays mark free space."""
        origin_x = scan.sensor_pose_world.x_m
        origin_y = scan.sensor_pose_world.y_m
        if self.world_to_cell(origin_x, origin_y) is None:
            raise ValueError("LiDAR origin must be inside the occupancy grid")
        free_updates = occupied_updates = dropped = integrated = outside = 0
        for ray in scan.rays:
            if ray.dropped:
                dropped += 1
                continue
            if ray.range_m is None:
                raise ValueError("non-dropped scan rays must contain a range")
            if ray.range_m < 0.0 or not math.isfinite(ray.range_m):
                raise ValueError("scan ranges must be finite and nonnegative")
            world_angle = scan.sensor_pose_world.yaw_rad + ray.angle_rad
            end_x = origin_x + ray.range_m * math.cos(world_angle)
            end_y = origin_y + ray.range_m * math.sin(world_angle)
            clipped_end, endpoint_inside = self._clip_endpoint(origin_x, origin_y, end_x, end_y)
            if clipped_end is None:
                continue
            end_cell = self._clamped_cell(*clipped_end)
            start_cell = self.world_to_cell(origin_x, origin_y)
            assert start_cell is not None
            cells = _bresenham_cells(start_cell, end_cell)
            is_obstacle_endpoint = bool(ray.hit and endpoint_inside)
            free_cells = cells[:-1] if is_obstacle_endpoint else cells
            for ix, iy in free_cells:
                self._apply(ix, iy, self.config.miss_log_odds)
                free_updates += 1
            if is_obstacle_endpoint:
                ix, iy = cells[-1]
                self._apply(ix, iy, self.config.hit_log_odds)
                occupied_updates += 1
            if ray.hit and not endpoint_inside:
                outside += 1
            integrated += 1
        return OccupancyUpdateSummary(
            len(scan.rays), integrated, dropped, free_updates, occupied_updates, outside
        )

    def _clip_endpoint(self, start_x: float, start_y: float,
                       end_x: float, end_y: float) -> tuple[tuple[float, float] | None, bool]:
        """Clip a ray endpoint to the map rectangle, assuming its origin is inside."""
        xmin, ymin, xmax, ymax = self.bounds_world_m
        dx, dy = end_x - start_x, end_y - start_y
        limit = 1.0
        inside = xmin <= end_x < xmax and ymin <= end_y < ymax
        eps_x = max(1e-12, self.config.resolution_m * 1e-12)
        eps_y = eps_x
        if dx > 0.0:
            limit = min(limit, (math.nextafter(xmax, xmin) - start_x) / dx)
        elif dx < 0.0:
            limit = min(limit, (math.nextafter(xmin, xmax) - start_x) / dx)
        if dy > 0.0:
            limit = min(limit, (math.nextafter(ymax, ymin) - start_y) / dy)
        elif dy < 0.0:
            limit = min(limit, (math.nextafter(ymin, ymax) - start_y) / dy)
        if limit < 0.0:
            return None, inside
        limit = max(0.0, min(1.0, limit))
        return (start_x + limit * dx, start_y + limit * dy), inside

    def _clamped_cell(self, x_m: float, y_m: float) -> tuple[int, int]:
        """Map a clipped boundary point to the nearest valid edge cell."""
        cfg = self.config
        ix = math.floor((x_m - cfg.origin_x_m) / cfg.resolution_m)
        iy = math.floor((y_m - cfg.origin_y_m) / cfg.resolution_m)
        return (
            min(cfg.width_cells - 1, max(0, ix)),
            min(cfg.height_cells - 1, max(0, iy)),
        )

    def _apply(self, x_index: int, y_index: int, increment: float) -> None:
        self._log_odds[y_index][x_index] = min(
            self.config.max_log_odds,
            max(self.config.min_log_odds,
                self._log_odds[y_index][x_index] + increment),
        )
        self._observations[y_index][x_index] += 1

    def to_rows(self) -> list[list[float | None]]:
        """Return occupancy probabilities, top row first; ``None`` means unknown."""
        rows: list[list[float | None]] = []
        for iy in range(self.config.height_cells - 1, -1, -1):
            rows.append([
                _logistic(self._log_odds[iy][ix]) if self._observations[iy][ix] else None
                for ix in range(self.config.width_cells)
            ])
        return rows


def _logistic(value: float) -> float:
    if value >= 0.0:
        z = math.exp(-value)
        return 1.0 / (1.0 + z)
    z = math.exp(value)
    return z / (1.0 + z)


def _bresenham_cells(start: tuple[int, int], end: tuple[int, int]) -> list[tuple[int, int]]:
    x0, y0 = start
    x1, y1 = end
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    step_x = 1 if x0 < x1 else -1
    step_y = 1 if y0 < y1 else -1
    error = dx - dy
    cells: list[tuple[int, int]] = []
    while True:
        cells.append((x0, y0))
        if x0 == x1 and y0 == y1:
            break
        doubled = 2 * error
        if doubled > -dy:
            error -= dy
            x0 += step_x
        if doubled < dx:
            error += dx
            y0 += step_y
    return cells
