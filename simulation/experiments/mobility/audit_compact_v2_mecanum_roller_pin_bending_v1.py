#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen Mecanum roller axle-pin bending using the existing support-load case."""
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
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_roller_pin_bending_v1.json"


def run_audit() -> dict[str, object]:
    load_report = json.loads(LOAD_REPORT.read_text(encoding="utf-8"))
    cad_report = json.loads(CAD_REPORT.read_text(encoding="utf-8"))
    nominal = next(row for row in load_report["summaries"] if row["case"] == "nominal_full_closed_loop_mission")
    corners = nominal["static_corner_loads_n"]
    front_wheel_load = (corners["FL"] + corners["FR"]) / 4.0
    rear_wheel_load = (corners["RL"] + corners["RR"]) / 4.0
    candidate = cad_report["candidate_geometry"]
    angle = math.radians(45.0)
    support_span = 2.0 * candidate["side_plate_centre_y_mm"] / math.sin(angle)
    load_span = candidate["roller_axis_length_mm"]
    pin_diameter = float(cad_report["corners"][0]["geometry_mm"]["roller_axle_pin_diameter_mm"])

    configs = {
        "current_pin_3mm": MecanumRollerPinConfig(
            pin_diameter_mm=pin_diameter,
            support_span_mm=support_span,
            distributed_load_span_mm=load_span,
            young_modulus_mpa=200_000.0,
        ),
    }
    baseline = configs["current_pin_3mm"]
    diameters = (3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 14.0)
    dynamic_factors = (1.0, 1.5, 2.0)
    sharing_counts = (1, 2, 4)

    rows = []
    for platform, wheel_load in (("front", front_wheel_load), ("rear", rear_wheel_load)):
        for sharing in sharing_counts:
            for dynamic in dynamic_factors:
                uniform = calculate_mecanum_roller_pin_screen(
                    wheel_load, baseline,
                    load_sharing_roller_count=sharing,
                    dynamic_load_factor=dynamic,
                )
                point_config = MecanumRollerPinConfig(
                    pin_diameter_mm=pin_diameter,
                    support_span_mm=support_span,
                    distributed_load_span_mm=0.0,
                    young_modulus_mpa=baseline.young_modulus_mpa,
                )
                point = calculate_mecanum_roller_pin_screen(
                    wheel_load, point_config,
                    load_sharing_roller_count=sharing,
                    dynamic_load_factor=dynamic,
                )
                rows.append({
                    "platform": platform,
                    "wheel_normal_load_n": wheel_load,
                    "assumed_load_sharing_roller_count": sharing,
                    "dynamic_load_factor": dynamic,
                    "load_per_pin_n": uniform.load_per_pin_n,
                    "uniform_over_roller_length": {
                        "maximum_bending_moment_nmm": uniform.maximum_bending_moment_nmm,
                        "maximum_bending_stress_mpa": uniform.maximum_bending_stress_mpa,
                        "maximum_transverse_shear_stress_mpa": uniform.maximum_transverse_shear_stress_mpa,
                        "midspan_deflection_mm": uniform.midspan_deflection_mm,
                    },
                    "concentrated_midspan_bound": {
                        "maximum_bending_moment_nmm": point.maximum_bending_moment_nmm,
                        "maximum_bending_stress_mpa": point.maximum_bending_stress_mpa,
                        "maximum_transverse_shear_stress_mpa": point.maximum_transverse_shear_stress_mpa,
                        "midspan_deflection_mm": point.midspan_deflection_mm,
                    },
                })

    front_uniform = calculate_mecanum_roller_pin_screen(front_wheel_load, baseline)
    front_point = calculate_mecanum_roller_pin_screen(
        front_wheel_load,
        MecanumRollerPinConfig(
            pin_diameter_mm=pin_diameter,
            support_span_mm=support_span,
            distributed_load_span_mm=0.0,
            young_modulus_mpa=baseline.young_modulus_mpa,
        ),
    )
    allowable_stresses = (100.0, 150.0, 200.0, 250.0)
    required_diameters = [
        {
            "screening_allowable_bending_stress_mpa": allowable,
            "required_pin_diameter_mm_uniform_load": (
                32.0 * front_uniform.maximum_bending_moment_nmm / (math.pi * allowable)
            ) ** (1.0 / 3.0),
            "required_pin_diameter_mm_point_load_bound": (
                32.0 * front_point.maximum_bending_moment_nmm / (math.pi * allowable)
            ) ** (1.0 / 3.0),
        }
        for allowable in allowable_stresses
    ]
    deflection_limits = (support_span / 500.0, support_span / 200.0)
    required_deflection_diameters = [
        {
            "screening_midspan_deflection_limit_mm": limit,
            "required_pin_diameter_mm_uniform_load": pin_diameter * (
                front_uniform.midspan_deflection_mm / limit
            ) ** 0.25,
        }
        for limit in deflection_limits
    ]

    return {
        "audit": "compact_v2_mecanum_roller_pin_bending_v1",
        "status": "PIN_BENDING_SCREEN_FLAGS_CURRENT_3MM_PIN_FOR_REDIMENSIONING",
        "load_source": str(LOAD_REPORT.relative_to(ROOT)),
        "geometry_source": str(CAD_REPORT.relative_to(ROOT)),
        "load_case": {
            "vehicle_mass_kg": nominal["load_case_mass_kg"],
            "front_share_assumption": nominal["load_case_front_share_assumption"],
            "cg_height_assumption_m": nominal["load_case_cg_height_m_assumption"],
            "front_platform_wheel_normal_load_n": front_wheel_load,
            "rear_platform_wheel_normal_load_n": rear_wheel_load,
            "interpretation": "Front/rear axle support reactions are divided equally among the four Mecanum floor wheels on the corresponding platform. The load is not independently measured.",
        },
        "geometry": {
            "side_plate_centre_y_mm": candidate["side_plate_centre_y_mm"],
            "roller_pin_support_span_mm": support_span,
            "roller_load_span_mm": load_span,
            "pin_diameter_mm": pin_diameter,
            "roller_bore_diameter_mm": cad_report["corners"][0]["geometry_mm"]["roller_bore_diameter_mm"],
            "support_model": "simply_supported_circular_beam_between_side_plate_hole_centres",
            "load_model": "uniform_central_load_over_full_roller_axial_length_with_point_load_bound",
        },
        "material_scenario": {
            "young_modulus_mpa": baseline.young_modulus_mpa,
            "description": "steel-like elastic modulus assumption used only to estimate deflection",
            "material_selected": False,
            "yield_strength_known": False,
        },
        "baseline_front_wheel_single_roller_uniform_load": {
            "load_per_pin_n": front_uniform.load_per_pin_n,
            "maximum_bending_moment_nmm": front_uniform.maximum_bending_moment_nmm,
            "maximum_bending_stress_mpa": front_uniform.maximum_bending_stress_mpa,
            "maximum_transverse_shear_stress_mpa": front_uniform.maximum_transverse_shear_stress_mpa,
            "midspan_deflection_mm": front_uniform.midspan_deflection_mm,
        },
        "baseline_front_wheel_single_roller_point_load_bound": {
            "maximum_bending_moment_nmm": front_point.maximum_bending_moment_nmm,
            "maximum_bending_stress_mpa": front_point.maximum_bending_stress_mpa,
            "midspan_deflection_mm": front_point.midspan_deflection_mm,
        },
        "diameter_sensitivity_mm": [
            {
                "pin_diameter_mm": diameter,
                "maximum_bending_stress_mpa": calculate_mecanum_roller_pin_screen(
                    front_wheel_load,
                    MecanumRollerPinConfig(
                        pin_diameter_mm=diameter,
                        support_span_mm=support_span,
                        distributed_load_span_mm=load_span,
                        young_modulus_mpa=baseline.young_modulus_mpa,
                    ),
                ).maximum_bending_stress_mpa,
                "midspan_deflection_mm": calculate_mecanum_roller_pin_screen(
                    front_wheel_load,
                    MecanumRollerPinConfig(
                        pin_diameter_mm=diameter,
                        support_span_mm=support_span,
                        distributed_load_span_mm=load_span,
                        young_modulus_mpa=baseline.young_modulus_mpa,
                    ),
                ).midspan_deflection_mm,
            }
            for diameter in diameters
        ],
        "required_diameter_screen_sensitivity": required_diameters,
        "required_diameter_by_deflection_screen_sensitivity": required_deflection_diameters,
        "load_sharing_and_dynamic_sensitivity": rows,
        "not_validated": [
            "No physical wheel load measurement or confirmed front/rear weight distribution.",
            "No validated number of simultaneously load-sharing rollers; one roller carrying the full wheel load is the conservative baseline and 2/4-way sharing are sensitivities only.",
            "No roller-end bearing/bushing design, contact pressure, local bearing stress, pin-hole bearing stress, plate flexibility, pin fatigue or impact spectrum.",
            "No selected pin material, heat treatment, yield strength, fatigue allowable, corrosion allowance, fit or manufacturing tolerance.",
            "No nonlinear contact, elastomer deformation, floor compliance, FEA or physical test.",
        ],
        "engineering_interpretation": (
            "The current 3 mm axle pin is strongly flagged by the simply-supported beam screen. "
            "The baseline front wheel load produces a bending demand far beyond plausible use of a 3 mm steel-like pin. "
            "A larger pin cannot simply be substituted: the current roller bore is 3.2 mm, so the roller, side-plate bores, "
            "roller wall thickness, plate ligaments and assembly clearances need a coordinated redesign."
        ),
        "design_authorization": {
            "pin_diameter_selected": False,
            "pin_material_selected": False,
            "roller_bearing_selected": False,
            "roller_load_capacity_verified": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }


def main() -> None:
    report = run_audit()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "load_case": report["load_case"],
        "geometry": report["geometry"],
        "baseline_front_wheel_single_roller_uniform_load": report["baseline_front_wheel_single_roller_uniform_load"],
        "required_diameter_screen_sensitivity": report["required_diameter_screen_sensitivity"],
        "output": str(OUTPUT.relative_to(ROOT)),
    }, indent=2))


if __name__ == "__main__":
    main()
