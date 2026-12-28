# SPDX-License-Identifier: Apache-2.0
"""Geometry-level sensor simulation and perception interfaces."""

from .planar_lidar import (
    CircleObstacle,
    LidarRay,
    PlanarLidarConfig,
    PlanarLidarScan,
    PlanarLidarSimulator,
    PlanarSensorMount,
    SegmentObstacle,
)
from .planar_proximity import (
    PlanarProximitySensor,
    ProximityReading,
    ProximitySensorConfig,
)

__all__ = [
    "CircleObstacle",
    "LidarRay",
    "PlanarLidarConfig",
    "PlanarLidarScan",
    "PlanarLidarSimulator",
    "PlanarProximitySensor",
    "PlanarSensorMount",
    "ProximityReading",
    "ProximitySensorConfig",
    "SegmentObstacle",
]
