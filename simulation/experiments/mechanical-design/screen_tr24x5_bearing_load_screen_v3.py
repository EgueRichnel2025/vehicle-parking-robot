#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Re-screen screw and motor-input bearing reactions using the V2 CAD stations.

Reuses the vetted beam and SKF factor functions from bearing screen V2, but
rebuilds the beams from the integrated V2 shaft extents and Y=-263 mm gear plane.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v2.py"
SIZING = ROOT / "cad/reports/robot/wheel_lift_mechanism_sizing_v1.json"
BEVEL = ROOT / "simulation/results/tr24x5_bevel_gear_stage_v1/tr24x5_bevel_gear_stage_v1.json"
V2_META = ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v2/tr24x5_dual_support_module_v2.json"
CAD_GEOMETRY = ROOT / "simulation/results/tr24x5_nut_travel_buckling_v1/bearing_detail_scene_geometry.json"
OLD_RESULT = ROOT / "simulation/results/tr24x5_bearing_load_screen_v2/tr24x5_bearing_load_screen_v2_results.json"
OUT = ROOT / "simulation/results/tr24x5_bearing_load_screen_v3"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("bearing_load_screen_v2_shared", BASE_SCRIPT)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Cannot load V2 screening functions from {BASE_SCRIPT}")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)

G = 9.81
RHO_STEEL = 7850.0


def build() -> dict:
    sizing = json.loads(SIZING.read_text(encoding="utf-8"))
    bevel = json.loads(BEVEL.read_text(encoding="utf-8"))
    v2 = json.loads(V2_META.read_text(encoding="utf-8"))
    cad = json.loads(CAD_GEOMETRY.read_text(encoding="utf-8"))
    old = json.loads(OLD_RESULT.read_text(encoding="utf-8"))

    drive = v2["updated_drive_geometry"]
    audit = v2["geometry_audit"]
    screw_thrust = float(sizing["wedge_actuator"]["horizontal_force_per_wedge_N"])
    screw_torque = float(sizing["wedge_actuator"]["two_wedge_screw_torque_Nm"]) / 2.0
    gear = bevel["illustrative_candidate_2p5mm_20teeth"]
    Ft_out = float(gear["tangential_tooth_force_N"])
    Fr_out = float(gear["radial_force_N"])
    Fa_out = float(gear["axial_force_N"])
    Fout = math.hypot(Ft_out, Fr_out)
    Ft_center, Fr_center, Fa_center = 2.0 * Ft_out, 2.0 * Fr_out, 2.0 * Fa_out
    Fcenter = math.hypot(Ft_center, Fr_center)

    # Screw geometry now follows the 620 mm root-core object in the current CAD.
    screw_y0, screw_y1 = [float(v) for v in cad["shaft_root_core"]["world_y_bounds_mm"]]
    screw_supports = [
        *[float(v) for v in drive["fixed_7204_pair_centres_y_mm"]],
        float(drive["distal_NU204_centre_y_mm"]),
    ]
    screw_gear_station = float(drive["gear_plane_y_mm"])
    threaded_start, threaded_end = [float(v) for v in drive["threaded_section_y_mm"]]
    screw_core_d = float(drive["screw_root_diameter_assumed_mm"])
    screw_major_d = 24.0
    screw_total = screw_y1 - screw_y0
    threaded_length = threaded_end - threaded_start
    screw_mass = base.screw_mass_upper_envelope_kg(
        screw_total, threaded_length, screw_core_d, screw_major_d
    )
    q_plain = RHO_STEEL * math.pi * (screw_core_d / 1000.0) ** 2 / 4.0 * G
    q_thread = RHO_STEEL * math.pi * (screw_major_d / 1000.0) ** 2 / 4.0 * G
    screw_gear_rx = base.beam_reactions(
        screw_y0, screw_y1, screw_supports,
        {screw_gear_station: Fout}, [], screw_core_d,
    )
    screw_weight_rx = base.beam_reactions(
        screw_y0, screw_y1, screw_supports, {},
        [(screw_y0, threaded_start, q_plain),
         (threaded_start, threaded_end, q_thread),
         (threaded_end, screw_y1, q_plain)], screw_core_d,
    )
    screw_individual = {
        str(x): base.reaction_norm(screw_gear_rx[x], screw_weight_rx[x])
        for x in screw_supports
    }
    fixed = screw_supports[:2]
    screw_pair_Fr = math.hypot(
        sum(screw_gear_rx[x] for x in fixed),
        sum(screw_weight_rx[x] for x in fixed),
    )
    screw_pair_Fa = screw_thrust + Fa_out
    screw_max_7204_Fr = max(screw_individual[str(x)] for x in fixed)

    # Cross-shaft X stations and force directions are unchanged by the Y shift.
    cross_x_start, cross_x_end = -468.0, 28.0
    cross_supports = [float(x) for x in drive["cross_shaft_support_stations_x_mm"]]
    cross_gear_stations = [-440.0, -220.0, 0.0]
    point_cross = {
        cross_gear_stations[0]: Fout,
        cross_gear_stations[1]: Fcenter,
        cross_gear_stations[2]: Fout,
    }
    cross_length = cross_x_end - cross_x_start
    cross_d = 18.0
    cross_mass = base.solid_cyl_mass_kg(cross_d, cross_length)
    cross_q = cross_mass * G / (cross_length / 1000.0)
    cross_gear_rx = base.beam_reactions(
        cross_x_start, cross_x_end, cross_supports, point_cross, [], cross_d,
    )
    cross_weight_rx = base.beam_reactions(
        cross_x_start, cross_x_end, cross_supports, {},
        [(cross_x_start, cross_x_end, cross_q)], cross_d,
    )
    cross_individual = {
        str(x): base.reaction_norm(cross_gear_rx[x], cross_weight_rx[x])
        for x in cross_supports
    }
    cross_fixed = [-250.0, -236.0]
    cross_pair_Fr = math.hypot(
        sum(cross_gear_rx[x] for x in cross_fixed),
        sum(cross_weight_rx[x] for x in cross_fixed),
    )
    cross_pair_Fa = 2.0 * Fa_out + Fa_center
    cross_max_7204_Fr = max(cross_individual[str(x)] for x in cross_fixed)

    # Input-shaft envelope is extended to the relocated Y=-263 gear plane.
    motor_y0, motor_y1 = [float(v) for v in drive["input_shaft_envelope_y_bounds_mm"]]
    motor_supports = [float(v) for v in drive["input_shaft_bearing_centres_y_mm"]]
    motor_gear_station = float(drive["gear_plane_y_mm"])
    motor_d = 20.0
    motor_mass = base.solid_cyl_mass_kg(motor_d, motor_y1 - motor_y0)
    motor_q = motor_mass * G / ((motor_y1 - motor_y0) / 1000.0)
    motor_gear_rx = base.beam_reactions(
        motor_y0, motor_y1, motor_supports,
        {motor_gear_station: Fcenter}, [], motor_d,
    )
    motor_weight_rx = base.beam_reactions(
        motor_y0, motor_y1, motor_supports, {},
        [(motor_y0, motor_y1, motor_q)], motor_d,
    )
    motor_individual = {
        str(x): base.reaction_norm(motor_gear_rx[x], motor_weight_rx[x])
        for x in motor_supports
    }
    motor_6204_Fr = motor_individual[str(motor_supports[0])]
    motor_6204_Fa = Fa_center

    screw_pair = base.angular_pair_load(screw_pair_Fr, screw_pair_Fa)
    cross_pair = base.angular_pair_load(cross_pair_Fr, cross_pair_Fa)
    screw_local = [
        base.single_angular_bearing_bound(screw_max_7204_Fr, screw_pair_Fa, multiplier)
        for multiplier in (1.0, 1.5, 2.0)
    ]
    cross_local = [
        base.single_angular_bearing_bound(cross_max_7204_Fr, cross_pair_Fa, multiplier)
        for multiplier in (1.0, 1.5, 2.0)
    ]
    motor_6204 = base.deep_groove_6204(motor_6204_Fr, motor_6204_Fa)

    nu_loads = {
        "screw_far_end": screw_individual[str(screw_supports[2])],
        "cross_left": cross_individual[str(cross_supports[0])],
        "cross_right": cross_individual[str(cross_supports[-1])],
        "motor_input_floating": motor_individual[str(motor_supports[1])],
    }
    nu_min_by_speed = {
        str(speed): base.nu204_minimum_load(speed)
        for speed in (0, 50, 100, 300, 600, 640.38, 1000)
    }

    # Isolate the effect of moving only the screw gear station while keeping
    # the old V2 beam span and the same load/support idealizations.
    old_screw = old["reactions"]["screw"]
    old_span_station_new_rx = base.beam_reactions(
        -340.0, 280.0, screw_supports,
        {-263.0: Fout}, [], screw_core_d,
    )
    old_span_weight_rx = base.beam_reactions(
        -340.0, 280.0, screw_supports, {},
        [(-340.0, threaded_start, q_plain),
         (threaded_start, threaded_end, q_thread),
         (threaded_end, 280.0, q_plain)], screw_core_d,
    )
    isolated_gear_shift = {
        str(x): {
            "old_reaction_at_y_minus290_N": old_screw["combined_radial_N"][str(x)],
            "new_reaction_at_y_minus263_same_old_span_N": base.reaction_norm(
                old_span_station_new_rx[x], old_span_weight_rx[x]
            ),
            "delta_N": base.reaction_norm(old_span_station_new_rx[x], old_span_weight_rx[x])
                      - old_screw["combined_radial_N"][str(x)],
        }
        for x in screw_supports
    }

    old_motor = old["reactions"]["motor_input"]["combined_radial_N"]
    deltas = {
        "screw": {
            str(x): {
                "old_v2_reaction_N": old_screw["combined_radial_N"][str(x)],
                "new_v3_reaction_N": screw_individual[str(x)],
                "delta_N": screw_individual[str(x)] - old_screw["combined_radial_N"][str(x)],
            }
            for x in screw_supports
        },
        "motor_input": {
            str(x): {
                "old_v2_reaction_N": old_motor[str(x)],
                "new_v3_reaction_N": motor_individual[str(x)],
                "delta_N": motor_individual[str(x)] - old_motor[str(x)],
            }
            for x in motor_supports
        },
    }

    data = {
        "study": "tr24x5_bearing_load_screen_v3",
        "status": "V2_CAD_STATION_BEAM_RESCREEN_PRELIMINARY_NOT_ISO281_OR_MANUFACTURER_APPROVAL",
        "source_inputs": {
            "bearing_screen_v2_functions_and_baseline": str(BASE_SCRIPT.relative_to(ROOT)),
            "v2_integrated_assembly_metadata": str(V2_META.relative_to(ROOT)),
            "bearing_detail_geometry_extraction": str(CAD_GEOMETRY.relative_to(ROOT)),
            "mechanism_load_basis": str(SIZING.relative_to(ROOT)),
            "bevel_gear_force_basis": str(BEVEL.relative_to(ROOT)),
        },
        "method": {
            "beam_model": "Same Euler-Bernoulli multi-support beam FEM as V2. Support translations are constrained, rotations free; gear and self-weight planes are solved separately.",
            "load_basis": "Retains the same preliminary 2.5 module, 20-tooth bevel force candidate and the same 1.404 kN thrust / 3.423 N.m screw torque basis as V2.",
            "comparison": "The isolated gear-shift sensitivity keeps the old screw beam envelope and changes only the gear station from -290 to -263 mm. The final V3 result also updates the beam extents to the integrated CAD geometry.",
            "SKF_factors": "Reuses the product-specific SKF bearing factors and formula functions from the tested V2 screen without changing catalogue assumptions.",
        },
        "load_basis": {
            "screw_thrust_each_N": screw_thrust,
            "screw_torque_each_Nm": screw_torque,
            "screw_axial_worst_case_N": screw_pair_Fa,
            "screw_bevel_mesh": {
                "Ft_N": Ft_out, "Fr_N": Fr_out, "Fa_N": Fa_out,
                "transverse_resultant_N": Fout,
            },
            "central_input_bevel_mesh": {
                "Ft_N": Ft_center, "Fr_N": Fr_center, "Fa_N": Fa_center,
                "transverse_resultant_N": Fcenter,
            },
        },
        "geometry": {
            "screw_root_core_y_bounds_mm": [screw_y0, screw_y1],
            "screw_support_centres_y_mm": screw_supports,
            "screw_gear_station_y_mm": screw_gear_station,
            "screw_gear_station_v2_mm": -290.0,
            "gear_station_shift_mm": screw_gear_station + 290.0,
            "screw_threaded_section_y_mm": [threaded_start, threaded_end],
            "cross_shaft_physical_length_mm": cross_length,
            "cross_shaft_support_centres_x_mm": cross_supports,
            "cross_shaft_gear_stations_x_mm": cross_gear_stations,
            "motor_input_shaft_y_bounds_mm": [motor_y0, motor_y1],
            "motor_input_shaft_length_mm": motor_y1 - motor_y0,
            "motor_input_support_centres_y_mm": motor_supports,
            "motor_input_gear_station_y_mm": motor_gear_station,
            "motor_input_length_mm": motor_y1 - motor_y0,
        },
        "shaft_self_weight": {
            "screw_upper_envelope_mass_kg": screw_mass,
            "cross_shaft_mass_kg": cross_mass,
            "motor_input_upper_envelope_mass_kg": motor_mass,
            "motor_input_upper_envelope_diameter_mm": motor_d,
        },
        "reactions": {
            "screw": {
                "gear_plane_N": {str(k): v for k, v in screw_gear_rx.items()},
                "weight_plane_N": {str(k): v for k, v in screw_weight_rx.items()},
                "combined_radial_N": screw_individual,
                "7204_pair_external_Fr_N": screw_pair_Fr,
                "7204_pair_axial_Fa_N": screw_pair_Fa,
                "max_individual_7204_Fr_N": screw_max_7204_Fr,
            },
            "cross_shaft": {
                "gear_plane_N": {str(k): v for k, v in cross_gear_rx.items()},
                "weight_plane_N": {str(k): v for k, v in cross_weight_rx.items()},
                "combined_radial_N": cross_individual,
                "7204_pair_external_Fr_N": cross_pair_Fr,
                "7204_pair_axial_Fa_N": cross_pair_Fa,
                "max_individual_7204_Fr_N": cross_max_7204_Fr,
            },
            "motor_input": {
                "gear_plane_N": {str(k): v for k, v in motor_gear_rx.items()},
                "weight_plane_N": {str(k): v for k, v in motor_weight_rx.items()},
                "combined_radial_N": motor_individual,
                "6204_radial_Fr_N": motor_6204_Fr,
                "6204_axial_Fa_N": motor_6204_Fa,
            },
        },
        "bearing_checks": {
            "7204_BEGA_DB_O": {
                "catalogue": base.SKF["7204 BEGAP"],
                "screw_pair": screw_pair,
                "cross_pair": cross_pair,
                "individual_bearing_conservative_sensitivity_screw": screw_local,
                "individual_bearing_conservative_sensitivity_cross": cross_local,
            },
            "6204_motor_input": {
                "catalogue": base.SKF["6204"],
                "load_case": motor_6204,
            },
            "NU204_ECP": {
                "catalogue": base.SKF["NU 204 ECP"],
                "radial_loads_N": nu_loads,
                "minimum_load_sensitivity_N_by_speed": nu_min_by_speed,
            },
        },
        "comparison_to_v2": {
            "old_v2_screw_beam_bounds_mm": [-340.0, 280.0],
            "new_v3_screw_beam_bounds_mm": [screw_y0, screw_y1],
            "old_v2_screw_gear_station_y_mm": -290.0,
            "new_v3_screw_gear_station_y_mm": screw_gear_station,
            "isolated_gear_station_shift_same_old_span": isolated_gear_shift,
            "full_v2_to_v3_reaction_deltas": deltas,
            "cross_shaft_reaction_model_unchanged": True,
        },
        "limitations": [
            "All loads remain preliminary analytical values. The bevel forces are inherited from a schematic module 2.5 / 20-tooth gear candidate and do not include validated tooth contact geometry.",
            "The V2 gear-plane shift changes the screw-gear overhang relative to the fixed 7204 pair; the updated reaction screen does not make the bearing layout final.",
            "The input shaft is represented by a uniform Ø20 mm upper-envelope beam over the 150 mm span; the actual stepped shaft and the 27 mm extension joint are not strength/contact modeled.",
            "The beam model has ideal radial support constraints and excludes bearing stiffness, preloads, housing flexibility, fits, shoulders, stress concentrations and contact mechanics.",
            "Axial load sharing inside the 7204 DB/O pair is not resolved; the local upper-bound applies the full external Fa to the maximum-radial row as a sensitivity only.",
            "The SKF catalogue factors are preliminary. No SKF SimPro, modified ISO 281 life, L10h, lubrication, contamination, temperature, fatigue or supplier approval is produced.",
            "The gear force directions are still idealized and aligned in the conservative direction. Final bevel geometry, gear quality, contact pattern, backlash and manufacturing tolerance are not set.",
            "No structural manufacturing release and no permission to lift a real vehicle follows from this screen.",
        ],
    }
    return data


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_bearing_load_screen_v3.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    rows = []
    for shaft, reactions in data["reactions"].items():
        positions = reactions["combined_radial_N"]
        for position, load in positions.items():
            rows.append({"shaft": shaft, "support_position": float(position), "radial_resultant_N": load})
    with (OUT / "bearing_reactions_v3.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["shaft", "support_position", "radial_resultant_N"])
        writer.writeheader(); writer.writerows(rows)

    pairs = [
        {"bearing": "7204_BEGA_DB_O_screw", **data["bearing_checks"]["7204_BEGA_DB_O"]["screw_pair"]},
        {"bearing": "7204_BEGA_DB_O_cross", **data["bearing_checks"]["7204_BEGA_DB_O"]["cross_pair"]},
        {"bearing": "6204_motor_input", **data["bearing_checks"]["6204_motor_input"]["load_case"]},
    ]
    pair_fields = list(dict.fromkeys(key for row in pairs for key in row))
    with (OUT / "bearing_pair_checks_v3.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=pair_fields)
        writer.writeheader(); writer.writerows(pairs)


def main() -> None:
    data = build()
    write_outputs(data)
    print(json.dumps({
        "geometry": data["geometry"],
        "screw_reactions_N": data["reactions"]["screw"]["combined_radial_N"],
        "screw_pair": data["bearing_checks"]["7204_BEGA_DB_O"]["screw_pair"],
        "motor_input_reactions_N": data["reactions"]["motor_input"]["combined_radial_N"],
        "motor_input_6204": data["bearing_checks"]["6204_motor_input"]["load_case"],
        "nu204_radial_N": data["bearing_checks"]["NU204_ECP"]["radial_loads_N"],
        "isolated_gear_shift": data["comparison_to_v2"]["isolated_gear_station_shift_same_old_span"],
        "outputs": str(OUT),
    }, indent=2))


if __name__ == "__main__":
    main()
