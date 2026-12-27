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


def _roller_core_half_extent_y_mm(
    y_half_span_mm: float = MECANUM_ROLLER_Y_HALF_SPAN_MM,
) -> float:
    """Reproduce the packaging builder's 401-station axial-envelope screen."""
    import math

    gamma = math.radians(MECANUM_ROLLER_SKEW_ANGLE_DEG)
    if not math.isfinite(y_half_span_mm) or y_half_span_mm <= 0.0:
        raise ValueError("y_half_span_mm must be finite and positive")
    half_length = y_half_span_mm / math.sin(gamma)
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


def compact_v2_mecanum_flange_relocation_sweep() -> dict[str, object]:
    """Screen a first-order flange/roller-hole relocation design envelope.

    The inward shift is applied to the maximum in-plane hole-centre radius only.
    It is a geometric sensitivity, not a physically aligned roller-axis design.
    """
    import math

    hole_radius = MECANUM_ROLLER_AXLE_BORE_MM / 2.0
    current_hole_radius = compact_v2_mecanum_contact_geometry_audit()[
        "maximum_side_plate_hole_centre_radius_mm"
    ]
    clearances = MECANUM_CONTACT_CLEARANCE_SENSITIVITY_MM
    shifts = tuple(index * 0.5 for index in range(13))
    candidates = []
    for clearance in clearances:
        flange_radius = MECANUM_TREAD_ENVELOPE_RADIUS_MM - clearance
        for shift in shifts:
            relocated_hole_radius = max(0.0, float(current_hole_radius) - shift)
            ligament = flange_radius - relocated_hole_radius - hole_radius
            candidates.append({
                "tread_radial_clearance_mm": clearance,
                "flange_outer_radius_mm": flange_radius,
                "hole_centre_inward_shift_mm": shift,
                "maximum_hole_centre_radius_after_shift_mm": relocated_hole_radius,
                "minimum_hole_edge_ligament_mm": ligament,
                "meets_3mm_geometric_ligament": (
                    ligament >= MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM
                ),
            })
    thresholds = []
    for clearance in clearances:
        flange_radius = MECANUM_TREAD_ENVELOPE_RADIUS_MM - clearance
        required_shift = max(
            0.0,
            MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM
            + hole_radius + float(current_hole_radius) - flange_radius,
        )
        thresholds.append({
            "tread_radial_clearance_mm": clearance,
            "minimum_inward_hole_centre_shift_mm": required_shift,
            "minimum_shift_is_within_6mm_sweep": required_shift <= shifts[-1],
        })

    gamma = math.radians(MECANUM_ROLLER_SKEW_ANGLE_DEG)
    centreline_radius = MECANUM_TREAD_ENVELOPE_RADIUS_MM - MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM
    roller_core_half_extent = _roller_core_half_extent_y_mm()
    current_plate_centre_y = roller_core_half_extent + MECANUM_SIDE_PLATE_THICKNESS_MM / 2.0
    axial_hole_projection = current_plate_centre_y / math.tan(gamma)
    axis_geometry_sensitivity = []
    for threshold in thresholds:
        target_hole_radius = (
            MECANUM_TREAD_ENVELOPE_RADIUS_MM
            - float(threshold["tread_radial_clearance_mm"])
            - hole_radius
            - MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM
        )
        new_centreline_radius = math.sqrt(target_hole_radius ** 2 - axial_hole_projection ** 2)
        centreline_reduction = centreline_radius - new_centreline_radius
        new_plate_projection = math.sqrt(target_hole_radius ** 2 - centreline_radius ** 2)
        new_plate_centre_y = new_plate_projection * math.tan(gamma)
        plate_inward_shift = current_plate_centre_y - new_plate_centre_y
        new_plate_inner_face_y = new_plate_centre_y - MECANUM_SIDE_PLATE_THICKNESS_MM / 2.0
        roller_core_overlap = max(0.0, roller_core_half_extent - new_plate_inner_face_y)
        axis_geometry_sensitivity.append({
            "tread_radial_clearance_mm": threshold["tread_radial_clearance_mm"],
            "target_hole_centre_radius_mm": target_hole_radius,
            "centreline_only": {
                "required_inward_centreline_shift_mm": centreline_reduction,
                "resulting_tread_radius_mm_if_midspan_roller_radius_is_unchanged": (
                    MECANUM_TREAD_ENVELOPE_RADIUS_MM - centreline_reduction
                ),
                "required_midspan_roller_radius_mm_to_retain_current_tread_radius": (
                    MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM + centreline_reduction
                ),
            },
            "side_plate_axial_position_only": {
                "required_inward_plate_centre_shift_mm": plate_inward_shift,
                "new_plate_inner_face_y_mm": new_plate_inner_face_y,
                "roller_core_overlap_mm_if_current_roller_width_is_retained": roller_core_overlap,
            },
            "neither_route_is_cad_validated": True,
        })
    return {
        "study": "compact_v2_mecanum_flange_relocation_sweep_v1",
        "status": "GEOMETRIC_SENSITIVITY_ONLY_NOT_A_ROLLER_AXIS_DESIGN",
        "current_maximum_hole_centre_radius_mm": current_hole_radius,
        "roller_axle_hole_radius_mm": hole_radius,
        "required_hole_edge_ligament_mm": MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM,
        "candidate_count": len(candidates),
        "clearance_thresholds": thresholds,
        "axis_geometry_sensitivity": axis_geometry_sensitivity,
        "candidates": candidates,
        "interpretation": (
            "This planar sensitivity shows how much the hole centres would need to move inward "
            "to preserve a 3 mm edge ligament after reducing the continuous flange below the "
            "roller tread. It does not prove that the roller axes, pins, rollers, hub, bearings, "
            "or side-plate profile can be relocated while preserving assembly alignment and "
            "clearance. A CAD variant and independent fit validation are still required."
        ),
        "physical_contact_validation": False,
        "roller_axis_alignment_validated": False,
        "structural_strength_validated": False,
        "manufacturing_release_authorized": False,
    }



def compact_v2_mecanum_axial_width_sweep() -> dict[str, object]:
    """Screen shorter roller barrels as a route to recessed side plates.

    The nominal tread envelope and roller centreline radius are held fixed.
    Roller axial half-span is reduced so the side plates can move inward while
    retaining a specified axial gap to the roller core. This is geometric
    packaging sensitivity only; no load/contact capacity is inferred.
    """
    import math

    gamma = math.radians(MECANUM_ROLLER_SKEW_ANGLE_DEG)
    centreline_radius = MECANUM_TREAD_ENVELOPE_RADIUS_MM - MECANUM_ROLLER_RADIUS_AT_MIDSPAN_MM
    roller_half_spans = tuple(
        round(MECANUM_ROLLER_Y_HALF_SPAN_MM - 0.25 * index, 2)
        for index in range(49)
    )
    radial_clearances = MECANUM_CONTACT_CLEARANCE_SENSITIVITY_MM
    axial_clearances = (0.5, 1.0)
    candidates = []
    best_by_clearance: dict[str, dict[str, object] | None] = {}

    for radial_clearance in radial_clearances:
        flange_radius = MECANUM_TREAD_ENVELOPE_RADIUS_MM - radial_clearance
        for axial_clearance in axial_clearances:
            key = f"radial_{radial_clearance:.1f}_axial_{axial_clearance:.1f}"
            passing: list[dict[str, object]] = []
            for y_half_span in roller_half_spans:
                core_half_extent = _roller_core_half_extent_y_mm(y_half_span)
                plate_centre_y = (
                    core_half_extent
                    + MECANUM_SIDE_PLATE_THICKNESS_MM / 2.0
                    + axial_clearance
                )
                hole_centre_radius = math.hypot(
                    centreline_radius,
                    plate_centre_y / math.tan(gamma),
                )
                ligament = flange_radius - hole_centre_radius - MECANUM_ROLLER_AXLE_BORE_MM / 2.0
                candidate = {
                    "radial_tread_clearance_mm": radial_clearance,
                    "axial_plate_to_roller_core_clearance_mm": axial_clearance,
                    "roller_y_half_span_mm": y_half_span,
                    "roller_axis_length_mm": 2.0 * y_half_span / math.sin(gamma),
                    "roller_core_half_extent_y_mm": core_half_extent,
                    "side_plate_centre_y_mm": plate_centre_y,
                    "side_plate_inner_face_y_mm": plate_centre_y - MECANUM_SIDE_PLATE_THICKNESS_MM / 2.0,
                    "complete_wheel_axial_width_mm": 2.0 * (plate_centre_y + MECANUM_SIDE_PLATE_THICKNESS_MM / 2.0),
                    "side_plate_outer_radius_mm": flange_radius,
                    "maximum_hole_centre_radius_mm": hole_centre_radius,
                    "minimum_hole_edge_ligament_mm": ligament,
                    "meets_3mm_geometric_ligament": ligament >= MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM,
                }
                candidates.append(candidate)
                if candidate["meets_3mm_geometric_ligament"]:
                    passing.append(candidate)
            best = max(passing, key=lambda row: float(row["roller_y_half_span_mm"])) if passing else None
            best_by_clearance[key] = best

    return {
        "study": "compact_v2_mecanum_axial_width_sweep_v1",
        "status": "GEOMETRIC_PACKAGING_SENSITIVITY_NOT_LOAD_VALIDATED",
        "nominal_tread_envelope_radius_mm": MECANUM_TREAD_ENVELOPE_RADIUS_MM,
        "nominal_roller_centreline_radius_mm": centreline_radius,
        "nominal_roller_y_half_span_mm": MECANUM_ROLLER_Y_HALF_SPAN_MM,
        "nominal_roller_axis_length_mm": 2.0 * MECANUM_ROLLER_Y_HALF_SPAN_MM / math.sin(gamma),
        "nominal_complete_wheel_axial_width_mm": 2.0 * (
            _roller_core_half_extent_y_mm() + MECANUM_SIDE_PLATE_THICKNESS_MM + 0.0
        ),
        "required_hole_edge_ligament_mm": MECANUM_REQUIRED_HOLE_EDGE_LIGAMENT_MM,
        "roller_y_half_span_sweep_mm": list(roller_half_spans),
        "radial_tread_clearance_sweep_mm": list(radial_clearances),
        "axial_plate_to_roller_core_clearance_sweep_mm": list(axial_clearances),
        "candidate_count": len(candidates),
        "best_geometric_candidate_by_clearance": best_by_clearance,
        "candidates": candidates,
        "interpretation": (
            "The sweep keeps the nominal roller tread envelope and centreline radius fixed while "
            "shortening the roller axial half-span and moving the side plates inward to preserve "
            "the requested axial core gap. A geometric pass only means the simplified flange "
            "radius retains the selected 3 mm hole-edge ligament. Narrower rollers may have less "
            "contact area and higher contact pressure; bearing, pin, deflection, strength, traction "
            "and thermal effects are not assessed."
        ),
        "effective_rolling_radius_confirmed": False,
        "roller_contact_capacity_validated": False,
        "roller_axis_alignment_validated": False,
        "structural_strength_validated": False,
        "physical_contact_validation": False,
        "manufacturing_release_authorized": False,
    }
