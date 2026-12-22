#!/usr/bin/env python3
"""Parametric centerline for a continuous rounded C-layout weld scenario.

This is a path-geometry study only. It does not create a weld bead solid,
select a weld size, qualify a process, or authorize structural FEA.
"""
from __future__ import annotations

import math
from typing import Any


def _positive(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)) or float(value) <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return float(value)


def build_c_centerline(
    x_start_mm: float = 3.0,
    x_end_mm: float = 25.0,
    z_toe_mm: float = 18.0,
    z_top_mm: float = 39.5,
    junction_radius_mm: float = 2.0,
    arc_segments: int = 12,
) -> dict[str, Any]:
    """Return one continuous 3-branch C path in the X/Z plane.

    The path starts at the top of the front return, descends, rounds the
    front lower corner, traverses the toe, rounds the rear lower corner and
    ascends the rear return. Only the two upper ends remain free terminations.
    Coordinates are centerline scenarios, not a welding instruction.
    """
    x0 = _positive(x_start_mm, "x_start_mm")
    x1 = _positive(x_end_mm, "x_end_mm")
    z0 = _positive(z_toe_mm, "z_toe_mm")
    z1 = _positive(z_top_mm, "z_top_mm")
    radius = _positive(junction_radius_mm, "junction_radius_mm")
    if x1 <= x0 or z1 <= z0:
        raise ValueError("end coordinates must exceed start coordinates")
    if radius >= min((x1 - x0) / 2.0, z1 - z0):
        raise ValueError("junction radius must fit within half toe length and return height")
    if not isinstance(arc_segments, int) or arc_segments < 2:
        raise ValueError("arc_segments must be an integer >= 2")

    points: list[tuple[float, float]] = [(x0, z1), (x0, z0 + radius)]
    # Front quarter-circle: vertical tangent to horizontal toe tangent.
    c1 = (x0 + radius, z0 + radius)
    for i in range(arc_segments + 1):
        angle = math.radians(180.0 + 90.0 * i / arc_segments)
        point = (c1[0] + radius * math.cos(angle), c1[1] + radius * math.sin(angle))
        if math.dist(points[-1], point) > 1e-10:
            points.append(point)
    points.append((x1 - radius, z0))
    # Rear quarter-circle: horizontal toe tangent to vertical tangent.
    c2 = (x1 - radius, z0 + radius)
    for i in range(arc_segments + 1):
        angle = math.radians(270.0 + 90.0 * i / arc_segments)
        point = (c2[0] + radius * math.cos(angle), c2[1] + radius * math.sin(angle))
        if math.dist(points[-1], point) > 1e-10:
            points.append(point)
    points.append((x1, z1))

    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    if any(length <= 1e-9 for length in lengths):
        raise ValueError("centerline contains a zero-length segment")
    total = sum(lengths)
    straight_total = 2.0 * (z1 - z0) + (x1 - x0)
    # Each 90-degree corner replaces two radius-long straight portions by a quarter arc.
    expected = straight_total - 4.0 * radius + math.pi * radius
    # The stored points approximate circular arcs by chords, so their summed
    # polyline length must be slightly shorter than the exact arc-length result.
    if total > expected + max(1e-7, expected * 1e-7):
        raise RuntimeError("sampled centerline exceeds its analytical arc length")

    return {
        "status": "continuous_centerline_geometry_scenario_only",
        "plane": "X_Z",
        "points_mm": [[x, z] for x, z in points],
        "branches": ["front_return", "rounded_front_junction", "lower_toe", "rounded_rear_junction", "rear_return"],
        "free_termination_count": 2,
        "junction_count": 2,
        "junction_radius_mm_scenario": radius,
        "arc_segments_per_junction": arc_segments,
        "polyline_length_mm": total,
        "analytical_length_mm": expected,
        "sharp_segment_count": 3,
        "disconnected_segment_count": 0,
        "scope": {
            "physical_measurement": False,
            "weld_bead_solid_generated": False,
            "weld_size_selected": False,
            "weld_code_checked": False,
            "fea_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "The centerline is a geometric path only; no bead cross-section or swept solid is created.",
            "The junction radius is an unselected scenario parameter, not a weld toe/root radius recommendation.",
            "A continuous centerline does not prove a continuous, accessible, inspectable or code-compliant weld.",
            "The path has not been checked against the real RHS corner, saddle interface, torch access or thermal sequence.",
        ],
    }
