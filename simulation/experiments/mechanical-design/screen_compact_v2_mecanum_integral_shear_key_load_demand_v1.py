#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen per-key torque demand for the V1 integral Mecanum shear-key geometry."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TORQUE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json"
KEY_BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
KEY_VALIDATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_integral_shear_key_load_demand_v1.json"

TORQUE_MULTIPLIERS = (1.0, 1.5, 2.0)
ENGAGED_KEY_COUNTS = (1, 2, 4, 9)


def main():
    torque_data = json.loads(TORQUE_REPORT.read_text(encoding="utf-8"))
    key_data = json.loads(KEY_BUILD_REPORT.read_text(encoding="utf-8"))
    validation = json.loads(KEY_VALIDATION_REPORT.read_text(encoding="utf-8"))
    if validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY":
        raise RuntimeError("The integral-key CAD candidate has not passed independent reopen validation")

    torque_nm = float(torque_data["torque_input"]["screening_torque_nm_used_for_all_groups"])
    geo = key_data["geometry"]
    pitch_radius = float(geo["key_pitch_radius_mm"])
    radial_length = float(geo["key_radial_length_mm"])
    tangential_width = float(geo["key_tangential_width_mm"])
    projection = float(geo["key_projection_into_side_plate_mm"])
    total_keys = int(key_data["counts"]["keys_per_interface"])
    bearing_area = radial_length * projection
    root_shear_area = radial_length * tangential_width
    root_section_modulus = radial_length * tangential_width**2 / 6.0
    load_centroid_offset = projection / 2.0

    scenarios = []
    for multiplier in TORQUE_MULTIPLIERS:
        torque_nmm = torque_nm * multiplier * 1000.0
        rows = []
        for engaged in ENGAGED_KEY_COUNTS:
            if engaged > total_keys:
                continue
            force = torque_nmm / (engaged * pitch_radius)
            bearing = force / bearing_area
            root_shear = force / root_shear_area
            root_moment = force * load_centroid_offset
            root_bending = root_moment / root_section_modulus
            rows.append({
                "keys_assumed_engaged": engaged,
                "equal_share_assumption": True,
                "tangential_force_per_key_n": force,
                "average_projected_flank_pressure_mpa": bearing,
                "average_root_direct_shear_mpa": root_shear,
                "simple_root_bending_proxy_mpa": root_bending,
                "root_bending_moment_per_key_nmm": root_moment,
                "interpretation": "Idealized equal sharing across the stated engaged-key count; not a capacity or peak-stress result.",
            })
        scenarios.append({
            "torque_multiplier": multiplier,
            "applied_wheel_output_torque_nm": torque_nm * multiplier,
            "assumed_key_engagement_cases": rows,
        })

    report = {
        "audit": "compact_v2_mecanum_integral_shear_key_load_demand_v1",
        "status": "PARAMETRIC_POSITIVE_KEY_LOAD_DEMAND_ONLY_NOT_STRENGTH",
        "sources": {
            "torque_demand": str(TORQUE_REPORT.relative_to(ROOT)),
            "key_candidate_geometry": str(KEY_BUILD_REPORT.relative_to(ROOT)),
            "independent_key_candidate_validation": str(KEY_VALIDATION_REPORT.relative_to(ROOT)),
        },
        "baseline": {
            "nominal_mission_peak_wheel_output_torque_nm": torque_nm,
            "wheel_output_torque_limit_configured": torque_data["torque_input"]["wheel_output_torque_limit_configured"],
            "key_count_per_interface": total_keys,
            "key_pitch_radius_mm": pitch_radius,
            "torque_interpretation": "Nominal closed-loop simulated traction-demand torque only; not a motor/reducer stall torque, rated torque limit or verified upper bound.",
            "clearance_interpretation": "The 0.15 mm per-side mortise clearance means keys engage after relative motion takes up fit clearance; equal engagement is not guaranteed.",
        },
        "geometry_and_idealized_sections": {
            "key_radial_length_mm": radial_length,
            "key_tangential_width_mm": tangential_width,
            "key_projection_mm": projection,
            "nominal_flank_bearing_area_mm2": bearing_area,
            "nominal_root_shear_area_mm2": root_shear_area,
            "rectangular_root_section_modulus_mm3": root_section_modulus,
            "load_resultant_offset_from_root_mm": load_centroid_offset,
        },
        "method": {
            "torque_equilibrium": "T = n_engaged * F_key * r_key",
            "per_key_force": "F_key = T / (n_engaged * r_key)",
            "average_flank_pressure": "p_avg = F_key / (key_radial_length * key_projection)",
            "average_root_direct_shear": "tau_avg = F_key / (key_radial_length * key_tangential_width)",
            "simple_root_bending_proxy": "M_root = F_key * (key_projection / 2); sigma_b = M_root / (key_radial_length * key_tangential_width^2 / 6)",
            "units": "N, mm, N/mm^2 (MPa), N*mm",
        },
        "scenario_axes": {
            "torque_multipliers": list(TORQUE_MULTIPLIERS),
            "engaged_key_counts": list(ENGAGED_KEY_COUNTS),
            "all_shares_assumed_equal_within_each_engagement_case": True,
            "warning": "Engaged-key counts and equal sharing are sensitivity assumptions. They do not model tolerance stack-up, elastic load redistribution, flank contact concentration or backlash impact.",
        },
        "scenarios": scenarios,
        "limitations": [
            "The upstream wheel torque is a nominal-mission simulated demand and is not an established upper-bound torque.",
            "No simultaneous translation force, vertical wheel reaction, lateral load, prying or bending interaction is included.",
            "Average flank pressure assumes the full projected flank area is uniformly loaded; local edge pressure can be higher.",
            "Root shear and bending are simple rectangular-section proxies with no fillet or stress concentration factor.",
            "No material, yield strength, fatigue allowable, wear limit, safety factor or duty cycle is selected.",
            "Key load sharing is not solved; fit clearance can cause only a subset of keys to engage initially.",
            "No key bearing capacity, root strength, joint strength, structural release or loaded-operation authorization is provided.",
        ],
        "authorizations": {
            "key_load_demand_sensitivity_completed": True,
            "key_bearing_capacity_validated": False,
            "key_root_strength_validated": False,
            "fatigue_validated": False,
            "joint_strength_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    for scenario in scenarios:
        print(f"{scenario['applied_wheel_output_torque_nm']:.3f} N*m: " + ", ".join(
            f"{row['keys_assumed_engaged']} key(s) {row['tangential_force_per_key_n']:.2f} N/key, {row['average_projected_flank_pressure_mpa']:.2f} MPa average flank"
            for row in scenario["assumed_key_engagement_cases"]
        ))


if __name__ == "__main__":
    main()
