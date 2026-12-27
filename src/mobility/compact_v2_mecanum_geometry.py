# SPDX-License-Identifier: Apache-2.0
"""Shared dimensional basis for the Compact V2 Mecanum packaging scenario.

Values are transcribed from the versioned packaging builder. The rolling
radius is the roller-tread envelope parameter, not an approved effective
rolling radius: the current full side-plate rim exceeds that envelope.
"""
from __future__ import annotations

MECANUM_ROLLER_COUNT = 9
MECANUM_ROLLER_SKEW_ANGLE_DEG = 45.0
MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM = 9.0
MECANUM_TREAD_ENVELOPE_RADIUS_MM = 44.2
MECANUM_ROLLER_Y_HALF_SPAN_MM = 17.94
MECANUM_ROLLER_AXLE_BORE_MM = 3.2
MECANUM_ROLLER_AXLE_PIN_MM = 3.0
MECANUM_SIDE_PLATE_THICKNESS_MM = 3.0
MECANUM_SIDE_PLATE_OUTER_RADIUS_MM = 47.0
MECANUM_HUB_SLEEVE_OUTER_RADIUS_MM = 19.0
MECANUM_HUB_SLEEVE_INNER_RADIUS_MM = 11.1
MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM = 3.0
MECANUM_CONTACT_CLEARANCE_SENSITIVITY_MM = (0.5, 1.0, 1.5, 2.0)

COMPACT_V2_MECANUM_HALF_LENGTH_M = 0.180
COMPACT_V2_MECANUM_HALF_WIDTH_M = 0.170
COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M = MECANUM_TREAD_ENVELOPE_RADIUS_MM / 1000.0

LEGACY_SMOOTH_WHEEL_OUTER_DIAMETER_MM = 90.0
LEGACY_SMOOTH_WHEEL_AXIAL_WIDTH_MM = 44.0


def _roller_core_half_extent_y_mm() -> float:
    """Reproduce the packaging builder's 401-station axial-envelope screen."""
    import math

    gamma = math.radians(MECANUM_ROLLER_SKEW_ANGLE_DEG)
    half_length = MECANUM_ROLLER_Y_HALF_SPAN_MM / math.sin(gamma)
    centreline_radius = MECANUM_TREAD_ENVELOPE_RADIUS_MM - MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM
    maximum = 0.0
    for index in range(401):
        station = -half_length + 2.0 * half_length * index / 400.0
        barrel_radius = max(
            0.0,
            math.sqrt(
                MECANUM_TREAD_ENVELOPE_RADIUS_MM ** 2
                - (station * math.sin(gamma)) ** 2
            ) - centreline_radius,
        )
        extent = abs(station * math.sin(gamma)) + barrel_radius * math.cos(gamma)
        maximum = max(maximum, extent)
    return maximum


def compact_v2_mecanum_contact_geometry_audit() -> dict[str, object]:
    """Report tread/flange radial compatibility and flange-hole trade-offs."""
    import math

    protrusion = MECANUM_SIDE_PLATE_OUTER_RADIUS_MM - MECANUM_TREAD_ENVELOPE_RADIUS_MM
    outermost_surface_is_tread = protrusion <= 0.0
    gamma = math.radians(MECANUM_ROLLER_SKEW_ANGLE_DEG)
    roller_core_half_extent = _roller_core_half_extent_y_mm()
    side_plate_centre_y = roller_core_half_extent + MECANUM_SIDE_PLATE_THICKNESS_MM / 2.0
    centreline_radius = MECANUM_TREAD_ENVELOPE_RADIUS_MM - MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM
    maximum_hole_centre_radius = math.hypot(
        centreline_radius,
        side_plate_centre_y * math.cos(gamma) / math.sin(gamma),
    )
    hole_radius = MECANUM_ROLLER_AXLE_BORE_MM / 2.0
    current_hole_edge_ligament = (
        MECANUM_SIDE_PLATE_OUTER_RADIUS_MM - maximum_hole_centre_radius - hole_radius
    )
    clearance_sensitivity = []
    for clearance in MECANUM_CONTACT_CLEARANCE_SENSITIVITY_MM:
        candidate_flange_radius = MECANUM_TREAD_ENVELOPE_RADIUS_MM - clearance
        candidate_ligament = candidate_flange_radius - maximum_hole_centre_radius - hole_radius
        required_inward_shift = max(
            0.0, MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM - candidate_ligament
        )
        clearance_sensitivity.append({
            "assumed_radial_clearance_below_tread_mm": clearance,
            "candidate_flange_outer_radius_mm": candidate_flange_radius,
            "candidate_flange_outer_diameter_mm": 2.0 * candidate_flange_radius,
            "hole_edge_ligament_with_current_axis_positions_mm": candidate_ligament,
            "inward_axis_and_hole_shift_to_recover_3mm_ligament_mm": required_inward_shift,
            "geometric_ligament_pass_with_current_axis_positions": (
                candidate_ligament >= MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM
            ),
        })
    return {
        "status": (
            "PASS_SIDE_PLATES_RECESSED_FROM_ROLLER_TREAD"
            if outermost_surface_is_tread
            else "BLOCKED_SIDE_PLATE_RIM_EXCEEDS_ROLLER_TREAD_ENVELOPE"
        ),
        "roller_tread_envelope_radius_mm": MECANUM_TREAD_ENVELOPE_RADIUS_MM,
        "roller_tread_envelope_diameter_mm": 2.0 * MECANUM_TREAD_ENVELOPE_RADIUS_MM,
        "side_plate_outer_radius_mm": MECANUM_SIDE_PLATE_OUTER_RADIUS_MM,
        "side_plate_outer_diameter_mm": 2.0 * MECANUM_SIDE_PLATE_OUTER_RADIUS_MM,
        "side_plate_radial_protrusion_mm": max(0.0, protrusion),
        "side_plate_recess_below_tread_mm": max(0.0, -protrusion),
        "roller_tread_is_outermost_radial_surface": outermost_surface_is_tread,
        "effective_rolling_radius_confirmed": False,
        "kinematic_radius_scenario_m": COMPACT_V2_MECANUM_TREAD_ENVELOPE_RADIUS_M,
        "roller_count_per_wheel": MECANUM_ROLLER_COUNT,
        "roller_skew_angle_deg": MECANUM_ROLLER_SKEW_ANGLE_DEG,
        "roller_midspan_radius_mm": MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM,
        "side_plate_thickness_mm": MECANUM_SIDE_PLATE_THICKNESS_MM,
        "roller_core_half_extent_y_mm": roller_core_half_extent,
        "side_plate_centre_y_mm": side_plate_centre_y,
        "maximum_side_plate_hole_centre_radius_mm": maximum_hole_centre_radius,
        "roller_axle_hole_radius_mm": hole_radius,
        "current_minimum_hole_edge_ligament_mm": current_hole_edge_ligament,
        "required_hole_edge_ligament_mm": MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM,
        "flange_clearance_sensitivity": clearance_sensitivity,
        "legacy_smooth_wheel_outer_diameter_mm": LEGACY_SMOOTH_WHEEL_OUTER_DIAMETER_MM,
        "legacy_smooth_wheel_axial_width_mm": LEGACY_SMOOTH_WHEEL_AXIAL_WIDTH_MM,
        "required_resolution": (
            "Recess or locally relieve the side-plate outer rim below the roller tread envelope, "
            "or redesign the roller/tread envelope and revalidate all packaging. The full annular "
            "side plate must not become the floor-contact surface."
        ),
        "physical_contact_validation": False,
    }
