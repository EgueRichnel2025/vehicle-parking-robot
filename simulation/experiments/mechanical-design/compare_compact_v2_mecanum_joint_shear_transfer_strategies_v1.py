#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric comparison of friction-clamp and positive-key torque transfer."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TORQUE_REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_torque_only_fastener_group_screen_v1.json"
CONTACT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_captive_nut_contact_load_path_geometry_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_joint_shear_transfer_strategy_comparison_v1.json"

# Explicit scenario axes, not measured surface properties or selected geometry.
FRICTION_COEFFICIENTS = (0.08, 0.12, 0.20, 0.30)
EFFECTIVE_RADII_MM = (20.0, 25.0, 30.0, 35.0)
KEY_COUNTS = (1, 2, 4)
KEY_RADII_MM = (20.0, 25.0, 30.0, 35.0)
TORQUE_MULTIPLIERS = (1.0, 1.5, 2.0)


def main() -> None:
    torque_data = json.loads(TORQUE_REPORT.read_text())
    contact_data = json.loads(CONTACT_REPORT.read_text())
    torque_nm = float(torque_data["torque_input"]["screening_torque_nm_used_for_all_groups"])
    max_bolt_shear = max(
        interface["base_full_torque_one_face_response"]["maximum_fastener_shear_n"]
        for interface in torque_data["interfaces"]
    )
    multipliers = []
    for factor in TORQUE_MULTIPLIERS:
        moment_nmm = torque_nm * factor * 1000.0
        friction_rows = []
        for mu in FRICTION_COEFFICIENTS:
            for radius in EFFECTIVE_RADII_MM:
                friction_rows.append({
                    "assumed_friction_coefficient": mu,
                    "assumed_effective_friction_radius_mm": radius,
                    "required_total_clamp_normal_force_n": moment_nmm / (mu * radius),
                })
        key_rows = []
        for count in KEY_COUNTS:
            for radius in KEY_RADII_MM:
                key_rows.append({
                    "assumed_number_of_equally_loaded_keys": count,
                    "assumed_key_pitch_radius_mm": radius,
                    "tangential_force_per_key_n": moment_nmm / (count * radius),
                })
        multipliers.append({
            "torque_multiplier": factor,
            "applied_moment_nm": torque_nm * factor,
            "friction_clamp_sensitivity": friction_rows,
            "positive_key_sensitivity": key_rows,
        })
    report = {
        "audit": "compact_v2_mecanum_joint_shear_transfer_strategy_comparison_v1",
        "status": "PARAMETRIC_LOAD_TRANSFER_ARCHITECTURE_COMPARISON_NOT_STRUCTURAL",
        "sources": {
            "torque_demand": str(TORQUE_REPORT.relative_to(ROOT)),
            "v4_contact_geometry": str(CONTACT_REPORT.relative_to(ROOT)),
        },
        "baseline": {
            "nominal_mission_peak_wheel_output_torque_nm": torque_nm,
            "single_face_nine_fastener_group_max_shear_n": max_bolt_shear,
            "fastener_shank_radial_clearance_mm": contact_data["clearance_and_contact_sequence"]["fastener_shank_radial_clearance_mm"],
            "plate_monoblock_nominal_bearing_area_mean_mm2": contact_data["summary"]["plate_to_monoblock_bearing_area_mm2"]["mean_mm2"],
            "wheel_torque_limit_configured": torque_data["torque_input"]["wheel_output_torque_limit_configured"],
            "torque_interpretation": "Nominal closed-loop simulated traction demand only; not a motor/reducer rating, stall torque or verified upper bound.",
        },
        "method": {
            "friction_model": "T = mu * N_total * r_effective; required N_total = T/(mu*r_effective).",
            "key_model": "T = n_keys * F_tangential_per_key * r_key; equal key load share is an idealized assumption.",
            "units": "N, mm, N*m",
            "scenario_axes_only": True,
            "no_contact_pressure_distribution_or_elasticity_modelled": True,
        },
        "scenario_axes": {
            "friction_coefficients": list(FRICTION_COEFFICIENTS),
            "effective_friction_radii_mm": list(EFFECTIVE_RADII_MM),
            "key_counts": list(KEY_COUNTS),
            "key_pitch_radii_mm": list(KEY_RADII_MM),
            "torque_multipliers": list(TORQUE_MULTIPLIERS),
            "warning": "All values are sensitivity variables, not measured properties, selected geometry, design allowables or safety factors.",
        },
        "scenarios": multipliers,
        "architecture_comparison": {
            "friction_clamp": {
                "advantages": ["No additional shear-lug cutouts or key-root geometry if the existing flat interface is retained.", "Potentially distributes torque over a broad interface when contact pressure and preload are controlled."],
                "dependencies": ["Verified fastener preload and retention", "Measured/qualified friction coefficient and surface condition", "Effective pressure-weighted friction radius", "Joint stiffness, separation/prying and preload-loss assessment"],
                "failure_modes_to_check": ["Interface slip", "Preload loss", "Fretting", "Local crushing or separation", "Fastener tension and fatigue"],
            },
            "positive_shear_key": {
                "advantages": ["Transfers torque by flank bearing after engagement rather than relying solely on friction." , "Can provide a defined geometric shear path if key fit and backing are controlled."],
                "dependencies": ["Actual free placement zone and key engagement depth", "Key-root and receiving-pocket net section", "Bearing area, edge distance and local bending", "Fit/tolerance, backlash, load sharing and assembly access"],
                "failure_modes_to_check": ["Key shear", "Flank bearing/crushing", "Root bending", "Pocket tear-out/net-section failure", "Impact from backlash and fatigue"],
            },
        },
        "geometry_findings": {
            "v4_has_positive_plate_to_monoblock_shear_key": False,
            "existing_m3_shanks_are_initial_positive_shear_keys": False,
            "m3_hole_bearing_requires_clearance_takeup": True,
            "m3_nominal_radial_clearance_mm": contact_data["clearance_and_contact_sequence"]["fastener_shank_radial_clearance_mm"],
            "candidate_key_geometry_screened": False,
            "reason": "No key geometry has yet been proven clear of the 144 fastener/nut pockets, side-plate openings, roller/tread envelope and local minimum sections.",
        },
        "decision": {
            "preferred_architecture_for_next_geometry_study": "integral_positive_shear_key_candidate_with_clamp_fasteners_retained_for_joint_closure",
            "why": "A positive feature can remove friction as the sole in-plane torque-transfer mechanism; the existing M3 group can still close the stack. This is a concept direction only, not a selected or qualified design.",
            "friction_only_rejected": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
        "limitations": [
            "The upstream wheel torque is a simulated nominal-mission peak and no configured wheel torque ceiling exists.",
            "Friction sensitivity assumes a single equivalent effective radius and does not integrate an actual pressure distribution.",
            "Positive-key sensitivity assumes equal load sharing and does not include local stress concentration, compliance or contact sequence.",
            "The assumed radii and key counts are scenario axes only; no available CAD envelope has been certified for them.",
            "No material, allowable, preload, friction coefficient, key dimensions, fastener grade or fatigue duty has been selected.",
            "No structural capacity, safety factor, loaded operation, manufacturing or structural release is authorized.",
        ],
    }
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    print(f"Torque baseline: {torque_nm:.6f} N*m; max idealized M3 group shear: {max_bolt_shear:.3f} N")
    print(f"Scenarios: {len(multipliers)} torque levels; {len(FRICTION_COEFFICIENTS)*len(EFFECTIVE_RADII_MM)} friction points and {len(KEY_COUNTS)*len(KEY_RADII_MM)} key points per level")

if __name__ == "__main__":
    main()
