#!/usr/bin/env python3
"""Pure geometry helpers for rounded V8 RHS / saddle / weld scenario families.

All dimensions are scenario assumptions inherited from the V8 concept unless
otherwise stated. No physical fit, weld approval, or manufacturing release.
"""
from __future__ import annotations

import math
from typing import Any

DEFAULT_RADIUS_SCENARIOS_MM = (0.0, 2.25, 4.5, 6.75, 9.0, 13.5, 18.0)
DEFAULT_TERMINATION_RUNOUT_MM = 3.0


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _positive(value: Any, name: str) -> float:
    if not _finite(value) or float(value) <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return float(value)


def rounded_rectangle_outline(width_mm: float, height_mm: float, radius_mm: float, segments_per_corner: int = 12) -> list[tuple[float, float]]:
    """Counter-clockwise rounded rectangle in Y/Z coordinates, centered at 0."""
    width = _positive(width_mm, "width_mm")
    height = _positive(height_mm, "height_mm")
    if not _finite(radius_mm) or radius_mm < 0:
        raise ValueError("radius_mm must be finite and nonnegative")
    radius = float(radius_mm)
    if radius * 2 >= min(width, height):
        raise ValueError("radius must be smaller than half the narrow dimension")
    if not isinstance(segments_per_corner, int) or segments_per_corner < 2:
        raise ValueError("segments_per_corner must be an integer >= 2")
    ymin, ymax = -width / 2, width / 2
    zmin, zmax = -height / 2, height / 2
    if radius == 0:
        return [(ymin, zmin), (ymax, zmin), (ymax, zmax), (ymin, zmax)]
    arcs = [
        (ymax - radius, zmax - radius, 0.0, 90.0),
        (ymin + radius, zmax - radius, 90.0, 180.0),
        (ymin + radius, zmin + radius, 180.0, 270.0),
        (ymax - radius, zmin + radius, 270.0, 360.0),
    ]
    points: list[tuple[float, float]] = []
    for cy, cz, a0, a1 in arcs:
        for i in range(segments_per_corner + 1):
            angle = math.radians(a0 + (a1 - a0) * i / segments_per_corner)
            point = (cy + radius * math.cos(angle), cz + radius * math.sin(angle))
            if not points or math.dist(points[-1], point) > 1e-10:
                points.append(point)
    return points


def upper_u_path(width_mm: float, height_mm: float, radius_mm: float, z_cut_mm: float, segments_per_corner: int = 12) -> list[tuple[float, float]]:
    """Open-bottom U boundary: left cut, up side, over crown, down right side."""
    width = _positive(width_mm, "width_mm")
    height = _positive(height_mm, "height_mm")
    if not _finite(z_cut_mm):
        raise ValueError("z_cut_mm must be finite")
    if not _finite(radius_mm) or radius_mm < 0 or radius_mm * 2 >= min(width, height):
        raise ValueError("radius_mm is invalid for this rounded rectangle")
    r = float(radius_mm)
    ymin, ymax = -width / 2, width / 2
    zmin, zmax = -height / 2, height / 2
    if z_cut_mm <= zmin + r or z_cut_mm >= zmax:
        raise ValueError("z_cut_mm must intersect both straight side walls below the crown")
    if r == 0:
        return [(ymin, z_cut_mm), (ymin, zmax), (ymax, zmax), (ymax, z_cut_mm)]
    pts = [(ymin, z_cut_mm), (ymin, zmax - r)]
    # Left upper corner: left tangent (180 deg) to top tangent (90 deg).
    cy, cz = ymin + r, zmax - r
    for i in range(segments_per_corner + 1):
        a = math.radians(180.0 - 90.0 * i / segments_per_corner)
        p = (cy + r * math.cos(a), cz + r * math.sin(a))
        if math.dist(pts[-1], p) > 1e-10:
            pts.append(p)
    pts.append((ymax - r, zmax))
    # Right upper corner: top tangent (90 deg) to right tangent (0 deg).
    cy, cz = ymax - r, zmax - r
    for i in range(segments_per_corner + 1):
        a = math.radians(90.0 - 90.0 * i / segments_per_corner)
        p = (cy + r * math.cos(a), cz + r * math.sin(a))
        if math.dist(pts[-1], p) > 1e-10:
            pts.append(p)
    pts.append((ymax, z_cut_mm))
    return pts


def square_outer_u_path(width_mm: float, height_mm: float, z_cut_mm: float) -> list[tuple[float, float]]:
    """Flat external side-wall and crown envelope for preserving the M5 land.

    The RHS-facing inner U profile remains rounded. The external U envelope is
    intentionally square, so the side-wall mounting land reaches the legacy
    M5 center height; material thickness consequently grows around the crown.
    """
    width = _positive(width_mm, "outer saddle width")
    height = _positive(height_mm, "outer saddle height")
    if not _finite(z_cut_mm) or z_cut_mm <= -height / 2 or z_cut_mm >= height / 2:
        raise ValueError("outer saddle Z cut must lie inside the external profile")
    return [(-width / 2, float(z_cut_mm)), (-width / 2, height / 2),
            (width / 2, height / 2), (width / 2, float(z_cut_mm))]


def polygon_area(points: list[tuple[float, float]]) -> float:
    if len(points) < 3:
        raise ValueError("polygon needs at least three points")
    return abs(sum(points[i][0] * points[(i + 1) % len(points)][1] - points[(i + 1) % len(points)][0] * points[i][1] for i in range(len(points))) / 2.0)


def rounded_rectangle_area(width_mm: float, height_mm: float, radius_mm: float) -> float:
    width = _positive(width_mm, "width_mm")
    height = _positive(height_mm, "height_mm")
    if not _finite(radius_mm) or radius_mm < 0 or radius_mm * 2 >= min(width, height):
        raise ValueError("radius_mm is invalid for this rounded rectangle")
    return width * height - (4.0 - math.pi) * float(radius_mm) ** 2


def build_variant(
    outer_width_mm: float = 76.0,
    outer_height_mm: float = 88.0,
    wall_mm: float = 4.5,
    saddle_plate_mm: float = 12.0,
    saddle_x_length_mm: float = 22.0,
    saddle_x_start_mm: float = 3.0,
    lower_toe_z_mm: float = 18.0,
    outer_radius_mm: float = 4.5,
    interface_gap_mm: float = 0.0,
    weld_leg_mm: float = 3.0,
    termination_runout_mm: float = DEFAULT_TERMINATION_RUNOUT_MM,
    segments_per_corner: int = 12,
) -> dict[str, Any]:
    """Return dimensioned RHS, matching U-saddle and C-weld path geometry."""
    w = _positive(outer_width_mm, "outer_width_mm")
    h = _positive(outer_height_mm, "outer_height_mm")
    t = _positive(wall_mm, "wall_mm")
    plate = _positive(saddle_plate_mm, "saddle_plate_mm")
    xlen = _positive(saddle_x_length_mm, "saddle_x_length_mm")
    xstart = float(saddle_x_start_mm)
    zcut = float(lower_toe_z_mm)
    if not _finite(xstart) or not _finite(zcut):
        raise ValueError("X start and lower toe Z must be finite")
    if not _finite(outer_radius_mm) or outer_radius_mm < 0 or outer_radius_mm * 2 >= min(w, h):
        raise ValueError("outer_radius_mm is invalid for RHS dimensions")
    if not _finite(interface_gap_mm) or interface_gap_mm < 0:
        raise ValueError("interface_gap_mm must be finite and nonnegative")
    gap = float(interface_gap_mm)
    leg = _positive(weld_leg_mm, "weld_leg_mm")
    runout = _positive(termination_runout_mm, "termination_runout_mm")
    r = float(outer_radius_mm)
    if 2 * t >= min(w, h):
        raise ValueError("RHS wall thickness leaves no positive inner section")
    if zcut <= -h / 2 + r or zcut >= h / 2 - r:
        raise ValueError("lower toe Z must lie within both straight side walls")
    tangent_z = h / 2 - r
    return_length = tangent_z - zcut
    if return_length <= 0:
        raise ValueError("outer radius leaves no vertical C-weld return length")
    if 2 * runout > return_length + 1e-9:
        raise ValueError("termination runout must fit twice within each vertical return")
    if 2 * runout > xlen + 1e-9:
        raise ValueError("termination runout must fit twice within the lower toe")

    inner_width, inner_height = w - 2 * t, h - 2 * t
    inner_radius = max(0.0, r - t)
    outer_profile = rounded_rectangle_outline(w, h, r, segments_per_corner)
    inner_profile = rounded_rectangle_outline(inner_width, inner_height, inner_radius, segments_per_corner)

    # A zero gap is a nominal geometric coincidence, not a fit tolerance.
    pocket_width, pocket_height, pocket_radius = w + 2 * gap, h + 2 * gap, r + gap
    saddle_inner = upper_u_path(pocket_width, pocket_height, pocket_radius, zcut, segments_per_corner)
    # Preserve the legacy vertical M5 mounting land at Z=44.5 mm. The RHS-facing
    # pocket remains rounded, while the saddle exterior stays square and flat;
    # this intentionally increases section thickness around the upper corners.
    saddle_outer = square_outer_u_path(pocket_width + 2 * plate, pocket_height + 2 * plate, zcut)
    saddle_polygon = saddle_outer + list(reversed(saddle_inner))

    rhs_area = rounded_rectangle_area(w, h, r) - rounded_rectangle_area(inner_width, inner_height, inner_radius)
    saddle_area = polygon_area(saddle_polygon)
    if rhs_area <= 0 or saddle_area <= 0:
        raise ValueError("generated RHS or saddle cross-section has nonpositive area")
    expected_pocket = upper_u_path(pocket_width, pocket_height, pocket_radius, zcut, segments_per_corner)
    mismatch = max(math.dist(a, b) for a, b in zip(saddle_inner, expected_pocket))
    if mismatch > 1e-8:
        raise ValueError("saddle pocket boundary does not reproduce RHS external profile plus stated gap")

    path_per_side = xlen + 2 * return_length
    total_path = 2 * path_per_side
    # Rounded longitudinal run-outs have a sqrt-like cross-section scale. Integrating
    # scale^2 over a half-ellipsoid gives an effective length L - 2r/3.
    effective_length_total = 2 * ((xlen - 2 * runout / 3.0) + 2 * (return_length - 2 * runout / 3.0))
    ideal_bead_volume = 0.5 * leg * leg * effective_length_total

    return {
        "parameters": {
            "rhs_outer_width_mm": w,
            "rhs_outer_height_mm": h,
            "rhs_wall_mm": t,
            "rhs_outer_corner_radius_mm": r,
            "rhs_inner_corner_radius_proxy_mm": inner_radius,
            "saddle_plate_thickness_mm": plate,
            "saddle_interface_gap_scenario_mm": gap,
            "saddle_x_start_mm": xstart,
            "saddle_x_end_mm": xstart + xlen,
            "saddle_x_length_mm": xlen,
            "lower_toe_z_mm": zcut,
            "weld_leg_mm_assumed_not_selected": leg,
            "weld_termination_runout_mm_scenario": runout,
            "segments_per_corner": segments_per_corner,
        },
        "profiles_yz_mm": {
            "rhs_outer": outer_profile,
            "rhs_inner_proxy": inner_profile,
            "saddle_inner_u": saddle_inner,
            "saddle_outer_u": saddle_outer,
            "saddle_polygon": saddle_polygon,
        },
        "weld_layout": {
            "straight_sidewall_tangent_z_mm": tangent_z,
            "return_length_each_mm": return_length,
            "lower_toe_length_each_mm": xlen,
            "path_length_each_side_mm": path_per_side,
            "total_C_path_both_sides_mm": total_path,
            "effective_length_after_rounded_runouts_mm": effective_length_total,
            "idealized_bead_volume_mm3": ideal_bead_volume,
            "segments": [
                {"side": side, "segment": segment, "axis": axis, "start_mm": start, "end_mm": end,
                 "path_length_mm": end - start, "runout_each_end_mm": runout,
                 "termination_shape": "half_ellipsoid_cross_section_scale"}
                for side in ("LEFT", "RIGHT")
                for segment, axis, start, end in (
                    ("lower_toe", "X", xstart, xstart + xlen),
                    ("front_return", "Z", zcut, tangent_z),
                    ("rear_return", "Z", zcut, tangent_z),
                )
            ],
        },
        "geometry_metrics": {
            "rhs_cross_section_metal_area_mm2": rhs_area,
            "rhs_volume_mm3_over_100mm_display_length": rhs_area * 100.0,
            "saddle_cross_section_area_mm2": saddle_area,
            "saddle_volume_mm3": saddle_area * xlen,
            "rhs_outer_profile_point_count": len(outer_profile),
            "rhs_inner_profile_point_count": len(inner_profile),
            "saddle_boundary_match_max_error_mm": mismatch,
            "nominal_interface_gap_mm": gap,
            "expected_rhs_saddle_interface_relation": "coincident_profiles_at_zero_gap" if gap == 0 else "uniform_offset_profile_scenario",
            "saddle_outer_sidewall_top_z_mm": (h + 2 * plate + 2 * gap) / 2,
            "legacy_M5_mounting_center_z_mm": 44.5,
            "legacy_M5_patch_z_interval_mm": [42.5, 46.5],
            "M5_patch_within_flat_outer_sidewall": (42.5 >= zcut and 46.5 <= (h + 2 * plate + 2 * gap) / 2),
            "saddle_section_strategy": "rounded_inner_pocket_with_square_external_sidewall_and_crown_to_preserve_M5_mounting_land; section thickness grows near upper corners",
        },
        "scope": {
            "status": "rounded_geometry_scenario_only",
            "measurement_claim": False,
            "fit_acceptance": False,
            "weld_design_approval": False,
            "fea_restart_authorized": False,
            "manufacturing_release_authorized": False,
        },
        "limitations": [
            "All RHS dimensions are inherited nominal scenario inputs, not measurements or certified specifications.",
            "The RHS inner corner radius is approximated as max(outer radius minus wall thickness, zero); this is not a certified hollow-section corner-thickness construction.",
            "The saddle inner U boundary follows the RHS outer profile with the declared scenario gap; zero gap denotes coincident geometry, not an accepted fit or tolerance.",
            "The saddle outer side walls and crown remain square/flat to preserve the legacy M5 mounting patch at Z=44.5 mm; section thickness therefore grows around the rounded RHS upper corners and is not a uniform 12 mm offset.",
            "Weld beads are ideal triangular fillet proxies with analytically tapered longitudinal run-outs; no welding process, code, WPS/PQR, HAZ, defects, shrinkage or fatigue is represented.",
            "The curved toe/root transition between segments is not a qualified continuous weld path; segment overlap and blending require detailed joint design.",
            "No structural calculation, contact/friction, stress, fatigue, pass/fail, manufacturing, lifting or loaded telescopic-operation conclusion is implied.",
        ],
    }
