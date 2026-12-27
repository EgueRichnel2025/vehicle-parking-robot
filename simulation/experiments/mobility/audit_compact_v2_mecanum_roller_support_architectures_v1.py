#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare roller-pin support spans and preliminary bearing-seat packaging.

The inboard case represents two local bearing cartridges per roller, close to
its ends. It is not a complete carrier/frame design: a structural load path
from those cartridges into the wheel hub/platform remains to be developed.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.simulation import MecanumRollerPinConfig, calculate_mecanum_roller_pin_screen

LOAD_REPORT = ROOT / "simulation/results/hardware_runtime_closed_loop_v1.json"
CAD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_axial_width_variant_v1.json"
PIN_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_pin_bending_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_roller_support_architectures_v1.json"


def _required_diameter(moment_nmm: float, allowable_mpa: float) -> float:
    return (32.0 * moment_nmm / (math.pi * allowable_mpa)) ** (1.0 / 3.0)


def _cantilever_case(load_n: float, length_mm: float, diameter_mm: float, modulus_mpa: float,
                     point_load: bool) -> dict[str, float]:
    area_i = math.pi * diameter_mm ** 4 / 64.0
    if point_load:
        moment = load_n * length_mm
        deflection = load_n * length_mm ** 3 / (3.0 * modulus_mpa * area_i)
    else:
        moment = load_n * length_mm / 2.0
        deflection = load_n * length_mm ** 3 / (8.0 * modulus_mpa * area_i)
    stress = 32.0 * moment / (math.pi * diameter_mm ** 3)
    return {
        "maximum_bending_moment_nmm": moment,
        "maximum_bending_stress_mpa": stress,
        "tip_deflection_mm": deflection,
    }


def run_audit() -> dict[str, object]:
    load = json.loads(LOAD_REPORT.read_text(encoding="utf-8"))
    cad = json.loads(CAD_REPORT.read_text(encoding="utf-8"))
    pin_audit = json.loads(PIN_REPORT.read_text(encoding="utf-8"))
    nominal = next(row for row in load["summaries"] if row["case"] == "nominal_full_closed_loop_mission")
    front_corner = nominal["static_corner_loads_n"]
    front_wheel_load = (front_corner["FL"] + front_corner["FR"]) / 4.0
    geom = cad["candidate_geometry"]
    wheel_geom = cad["corners"][0]["geometry_mm"]

    gamma = math.radians(45.0)
    roller_length = float(geom["roller_axis_length_mm"])
    half_roller = roller_length / 2.0
    tread_radius = float(geom["nominal_tread_envelope_radius_mm"])
    roller_mid_radius = float(geom["nominal_roller_midspan_radius_mm"])
    roller_centreline = float(geom["nominal_roller_centreline_radius_mm"])
    roller_end_radius = float(wheel_geom["roller_end_radius_mm"])
    plate_outer_radius = float(geom["side_plate_outer_radius_mm"])
    hub_outer_radius = float(wheel_geom["hub_sleeve_outer_diameter_mm"]) / 2.0
    current_pin_diameter = float(wheel_geom["roller_axle_pin_diameter_mm"])
    current_bore_diameter = float(wheel_geom["roller_bore_diameter_mm"])

    side_plate_centre_y = float(geom["side_plate_centre_y_mm"])
    current_support_station = side_plate_centre_y / math.sin(gamma)
    bearing_width = 2.0
    diametral_running_clearance = 0.2
    bearing_outer_diameter = 12.0
    required_ligament = 3.0
    modulus = 200_000.0
    front_reaction_per_support = front_wheel_load / 2.0

    architectures = [
        {
            "name": "current_outboard_side_plate_supports",
            "type": "double_supported_between_existing_side_plates",
            "support_station_from_roller_midplane_mm": current_support_station,
            "support_span_mm": 2.0 * current_support_station,
            "support_overhang_beyond_roller_end_each_side_mm": current_support_station - half_roller,
            "bearing_cartridge_axial_width_mm": None,
            "inner_face_clearance_to_roller_end_mm": None,
            "primary_support_points_per_pin": 2,
        },
        {
            "name": "inboard_double_end_cartridges_0p25mm_end_gap",
            "type": "double_supported_by_local_inboard_bearing_cartridges",
            "support_station_from_roller_midplane_mm": half_roller + 1.25,
            "support_span_mm": 2.0 * (half_roller + 1.25),
            "support_overhang_beyond_roller_end_each_side_mm": 1.25,
            "bearing_cartridge_axial_width_mm": bearing_width,
            "inner_face_clearance_to_roller_end_mm": 1.25 - bearing_width / 2.0,
            "primary_support_points_per_pin": 2,
        },
        {
            "name": "near_end_ideal_supports_zero_clearance",
            "type": "double_supported_at_roller_end_planes_ideal_limit",
            "support_station_from_roller_midplane_mm": half_roller,
            "support_span_mm": roller_length,
            "support_overhang_beyond_roller_end_each_side_mm": 0.0,
            "bearing_cartridge_axial_width_mm": None,
            "inner_face_clearance_to_roller_end_mm": 0.0,
            "primary_support_points_per_pin": 2,
        },
    ]
    allowable_levels = (150.0, 200.0, 250.0)
    architecture_rows = []

    for architecture in architectures:
        span = float(architecture["support_span_mm"])
        pin_cfg = MecanumRollerPinConfig(
            pin_diameter_mm=current_pin_diameter,
            support_span_mm=span,
            distributed_load_span_mm=roller_length,
            young_modulus_mpa=modulus,
        )
        uniform = calculate_mecanum_roller_pin_screen(front_wheel_load, pin_cfg)
        point_cfg = MecanumRollerPinConfig(
            pin_diameter_mm=current_pin_diameter,
            support_span_mm=span,
            distributed_load_span_mm=0.0,
            young_modulus_mpa=modulus,
        )
        point = calculate_mecanum_roller_pin_screen(front_wheel_load, point_cfg)
        bore_rows = []
        for demand_name, demand in (("uniform_over_roller_length", uniform), ("point_load_bound", point)):
            for allowable in allowable_levels:
                required_pin = _required_diameter(demand.maximum_bending_moment_nmm, allowable)
                bore = required_pin + diametral_running_clearance
                if architecture["name"] == "current_outboard_side_plate_supports":
                    support_station = span / 2.0
                else:
                    support_station = float(architecture["support_station_from_roller_midplane_mm"])
                projected_offset = support_station * math.cos(gamma)
                hole_centre_radius = math.hypot(roller_centreline, projected_offset)
                hole_ligament = plate_outer_radius - hole_centre_radius - bore / 2.0
                target_hole_centre_radius = plate_outer_radius - bore / 2.0 - required_ligament
                cartridge_radial_wall = (bearing_outer_diameter - bore) / 2.0
                cartridge_outer_envelope = hole_centre_radius + bearing_outer_diameter / 2.0
                target_centreline_sq = target_hole_centre_radius ** 2 - projected_offset ** 2
                target_centreline = math.sqrt(target_centreline_sq) if target_centreline_sq > 0.0 else None
                inward_shift = (
                    max(0.0, roller_centreline - target_centreline)
                    if target_centreline is not None else None
                )
                adjusted_mid_radius = (
                    tread_radius - target_centreline
                    if target_centreline is not None else None
                )
                adjusted_hub_clearance = (
                    target_centreline - adjusted_mid_radius - hub_outer_radius
                    if target_centreline is not None else None
                )
                adjacent_midspan_gap = (
                    2.0 * target_centreline * math.sin(math.pi / 9.0) - 2.0 * adjusted_mid_radius
                    if target_centreline is not None else None
                )
                bore_rows.append({
                    "pin_demand_model": demand_name,
                    "screening_allowable_bending_stress_mpa": allowable,
                    "required_pin_diameter_mm": required_pin,
                    "required_roller_bore_and_running_hole_diameter_mm": bore,
                    "equivalent_carrier_radial_ligament_with_current_roller_centreline_mm": hole_ligament,
                    "axis_inward_shift_to_recover_3mm_equivalent_carrier_ligament_mm": inward_shift,
                    "assumed_cartridge_outer_diameter_mm": bearing_outer_diameter,
                    "assumed_cartridge_radial_wall_mm": cartridge_radial_wall,
                    "cartridge_radial_outer_envelope_mm": cartridge_outer_envelope,
                    "cartridge_radial_clearance_to_tread_envelope_mm": tread_radius - cartridge_outer_envelope,
                    "roller_midspan_radius_after_tread_envelope_recovery_mm": adjusted_mid_radius,
                    "hub_radial_clearance_after_recentring_mm": adjusted_hub_clearance,
                    "adjacent_roller_midspan_circumscribed_gap_after_recentring_mm": adjacent_midspan_gap,
                    "roller_end_wall_after_bore_enlargement_mm": roller_end_radius - bore / 2.0,
                    "roller_midspan_wall_after_bore_enlargement_mm": roller_mid_radius - bore / 2.0,
                    "equivalent_carrier_3mm_radial_ligament_pass_without_axis_relocation": hole_ligament >= required_ligament,
                })

        baseline_bearing_pressure = front_reaction_per_support / (
            current_pin_diameter * 3.0
        )
        nominal_pin_150 = next(
            row for row in bore_rows
            if row["pin_demand_model"] == "uniform_over_roller_length"
            and row["screening_allowable_bending_stress_mpa"] == 150.0
        )
        bearing_pin_d = float(nominal_pin_150["required_pin_diameter_mm"])
        seat_spacing_radius = math.hypot(
            roller_centreline,
            float(architecture["support_station_from_roller_midplane_mm"]) * math.cos(gamma),
        )
        cartridge_center_spacing = 2.0 * seat_spacing_radius * math.sin(math.pi / 9.0)
        support = {
            **architecture,
            "current_3mm_pin_uniform_load": {
                "load_per_pin_n": uniform.load_per_pin_n,
                "maximum_bending_moment_nmm": uniform.maximum_bending_moment_nmm,
                "maximum_bending_stress_mpa": uniform.maximum_bending_stress_mpa,
                "midspan_deflection_mm": uniform.midspan_deflection_mm,
            },
            "current_3mm_pin_point_load_bound": {
                "maximum_bending_moment_nmm": point.maximum_bending_moment_nmm,
                "maximum_bending_stress_mpa": point.maximum_bending_stress_mpa,
                "midspan_deflection_mm": point.midspan_deflection_mm,
            },
            "sizing_sensitivity": bore_rows,
            "cartridge_layout_sensitivity": {
                "assumed_bearing_outer_diameter_mm": bearing_outer_diameter,
                "assumed_bearing_axial_width_mm": bearing_width,
                "adjacent_cartridge_centre_distance_mm": cartridge_center_spacing,
                "adjacent_cartridge_outer_diameter_clearance_mm": cartridge_center_spacing - bearing_outer_diameter,
                "assumed_cartridge_radial_wall_mm_at_uniform_150mpa_pin_size": (
                    bearing_outer_diameter - (bearing_pin_d + diametral_running_clearance)
                ) / 2.0,
                "cartridge_outer_radial_envelope_mm": seat_spacing_radius + bearing_outer_diameter / 2.0,
                "cartridge_clearance_to_tread_envelope_mm": (
                    tread_radius - seat_spacing_radius - bearing_outer_diameter / 2.0
                ),
                "two_cartridges_per_roller_required": True,
                "total_cartridges_for_eight_wheels": 8 * 9 * 2,
            },
            "nominal_150mpa_uniform_case_bearing_pressure_sensitivity_mpa": (
                front_reaction_per_support / (bearing_pin_d * bearing_width)
            ),
            "material_selected": False,
            "bearing_selected": False,
            "carrier_load_path_validated": False,
        }
        architecture_rows.append(support)

    half_roller = roller_length / 2.0
    cantilever_distributed = _cantilever_case(front_wheel_load, half_roller, current_pin_diameter, modulus, False)
    cantilever_point = _cantilever_case(front_wheel_load, half_roller, current_pin_diameter, modulus, True)
    cantilever = {
        "name": "single_end_stub_axle_cantilever",
        "overhang_load_length_mm": half_roller,
        "current_3mm_pin_uniform_load": cantilever_distributed,
        "current_3mm_pin_point_load_bound": cantilever_point,
        "required_pin_diameter_mm_at_150mpa_uniform_load": _required_diameter(
            cantilever_distributed["maximum_bending_moment_nmm"], 150.0,
        ),
        "required_pin_diameter_mm_at_150mpa_point_load": _required_diameter(
            cantilever_point["maximum_bending_moment_nmm"], 150.0,
        ),
        "engineering_note": "The one-sided support removes the opposite bearing pair but creates a longer cantilever moment arm and is not automatically lighter or stronger.",
    }

    return {
        "audit": "compact_v2_mecanum_roller_support_architectures_v1",
        "status": "INBOARD_DUAL_CARTRIDGE_ARCHITECTURE_REDUCES_PIN_SPAN_BUT_CARRIER_REMAINS_UNDESIGNED",
        "load_case": {
            "vehicle_mass_kg": nominal["load_case_mass_kg"],
            "front_axle_share_assumption": nominal["load_case_front_share_assumption"],
            "front_wheel_normal_load_n": front_wheel_load,
            "load_source": str(LOAD_REPORT.relative_to(ROOT)),
        },
        "wheel_geometry": {
            "roller_axis_length_mm": roller_length,
            "roller_half_length_mm": half_roller,
            "roller_midspan_radius_mm": roller_mid_radius,
            "roller_end_radius_mm": roller_end_radius,
            "roller_centreline_radius_mm": roller_centreline,
            "side_plate_centre_y_mm": side_plate_centre_y,
            "side_plate_support_station_from_roller_midplane_mm": current_support_station,
            "side_plate_outer_radius_mm": plate_outer_radius,
            "hub_outer_radius_mm": hub_outer_radius,
            "current_pin_diameter_mm": current_pin_diameter,
            "current_bore_diameter_mm": current_bore_diameter,
        },
        "support_architectures": architecture_rows,
        "single_end_cantilever_sensitivity": cantilever,
        "preferred_candidate": {
            "architecture": "inboard_double_end_cartridges_0p25mm_end_gap",
            "support_span_mm": 2.0 * (half_roller + 1.25),
            "support_span_reduction_vs_current_percent": 100.0 * (
                1.0 - (half_roller + 1.25) / current_support_station
            ),
            "bearing_pair_per_roller": 2,
            "bearing_cartridge_axial_width_mm": bearing_width,
            "inner_face_clearance_to_roller_end_mm": 0.25,
            "design_status": "ANALYTICAL_CANDIDATE_ONLY_LOCAL_SUPPORT_CARRIER_NOT_DESIGNED",
            "uniform_load_150mpa_pin_diameter_mm": next(
                row["required_pin_diameter_mm"]
                for row in next(item for item in architecture_rows if item["name"] == "inboard_double_end_cartridges_0p25mm_end_gap")["sizing_sensitivity"]
                if row["pin_demand_model"] == "uniform_over_roller_length" and row["screening_allowable_bending_stress_mpa"] == 150.0
            ),
            "point_load_150mpa_pin_diameter_mm": next(
                row["required_pin_diameter_mm"]
                for row in next(item for item in architecture_rows if item["name"] == "inboard_double_end_cartridges_0p25mm_end_gap")["sizing_sensitivity"]
                if row["pin_demand_model"] == "point_load_bound" and row["screening_allowable_bending_stress_mpa"] == 150.0
            ),
            "structural_carrier_concept_unresolved": [
                "Each inboard cartridge must transfer reaction into a structural wheel spider or equivalent frame.",
                "A full planar inner side plate at the cartridge Y coordinate would intersect the current roller barrel envelopes.",
                "The support must therefore use individual angled lugs, a scalloped carrier or another topology that clears all nine roller ends.",
                "No carrier geometry, attachment, local bending, weld/fastener group or exact clearance has been designed.",
            ],
        },
        "interpretation": (
            "Moving the primary pin support points from the distant side-plate planes to local "
            "bearing cartridges just beyond the roller ends cuts the support span materially and "
            "reduces the required pin diameter in the ideal beam model. The cartridges cannot be "
            "treated as free-floating bearings: each pair needs a stiff carrier and a load path into "
            "the wheel hub/frame. That carrier must be packaged around the skewed roller ends without "
            "intersecting adjacent rollers, and the bearing seats, retention, lubrication and fatigue "
            "must be designed. This report does not establish that carrier geometry."
        ),
        "not_validated": [
            "No three-dimensional carrier/spider or tie-member CAD exists for the inboard cartridges.",
            "The two local bearing cartridges per roller (144 across eight wheels) are a count estimate, not a bearing selection.",
            "No bearing dynamic/static rating, speed, lubricant, sealing, fit, preload, misalignment or life calculation.",
            "No pin material, yield/fatigue allowable, contact pressure, pin-hole bearing, carrier stiffness or fastener design.",
            "The beam model assumes one roller receives the full wheel load and ideal simply-supported end reactions; actual contact sharing is unknown.",
        "The equivalent radial carrier ligament is only a circular-envelope sensitivity; it does not validate a real spider, scalloped plate or lug topology.",
            "No exact CAD interference, FEA, physical prototype or loaded contact validation for the inboard support architecture.",
        ],
        "authorizations": {
            "support_architecture_selected": False,
            "pin_diameter_selected": False,
            "bearings_selected": False,
            "carrier_load_path_approved": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }


def main() -> None:
    report = run_audit()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    selected = next(
        row for row in report["support_architectures"]
        if row["name"] == "inboard_double_end_cartridges_0p25mm_end_gap"
    )
    nominal = next(
        row for row in selected["sizing_sensitivity"]
        if row["pin_demand_model"] == "uniform_over_roller_length"
        and row["screening_allowable_bending_stress_mpa"] == 150.0
    )
    print(json.dumps({
        "status": report["status"],
        "preferred_candidate": report["preferred_candidate"],
        "inboard_candidate_uniform_150mpa": nominal,
        "current_pin_stress_mpa": selected["current_3mm_pin_uniform_load"]["maximum_bending_stress_mpa"],
        "cantilever": report["single_end_cantilever_sensitivity"],
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
