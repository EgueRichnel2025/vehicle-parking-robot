#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sweep the integrated bevel-drive plane against bearing reactions and AABB gaps.

The entire synchronising-drive group (cross shaft, output gears, right-angle
cases and input gear) is translated together along Y. Bearing stations on the
screw shafts and the motor-input shaft stay fixed. The geometric gaps are
translated using the V2 AABB audit; this is a first-order packaging sensitivity,
not a revised CAD model or manufacturing tolerance study.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V3_SCRIPT = ROOT / "simulation/experiments/mechanical-design/screen_tr24x5_bearing_load_screen_v3.py"
OUT = ROOT / "simulation/results/tr24x5_gear_plane_clearance_v1"
OUT.mkdir(parents=True, exist_ok=True)
OFFSETS_MM = (-6.0, -3.0, 0.0, 3.0, 6.0, 9.0, 12.0)

spec = importlib.util.spec_from_file_location("bearing_screen_v3_shared", V3_SCRIPT)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Cannot import current bearing screen from {V3_SCRIPT}")
v3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v3)
base = v3.base


def build() -> dict:
    current = v3.build()
    v2 = json.loads(v3.V2_META.read_text(encoding="utf-8"))
    audit = v2["geometry_audit"]
    g0 = float(v2["updated_drive_geometry"]["gear_plane_y_mm"])
    screw_y0, screw_y1 = current["geometry"]["screw_root_core_y_bounds_mm"]
    screw_supports = [float(v) for v in current["geometry"]["screw_support_centres_y_mm"]]
    fixed = screw_supports[:2]
    threaded_start, threaded_end = current["geometry"]["screw_threaded_section_y_mm"]
    screw_d = float(v2["updated_drive_geometry"]["screw_root_diameter_assumed_mm"])
    major_d = 24.0
    screw_mass = base.screw_mass_upper_envelope_kg(
        screw_y1 - screw_y0, threaded_end - threaded_start, screw_d, major_d
    )
    del screw_mass  # the upper-envelope mass is already represented by the distributed loads below.
    rho, g = 7850.0, 9.81
    q_plain = rho * math.pi * (screw_d / 1000.0) ** 2 / 4.0 * g
    q_thread = rho * math.pi * (major_d / 1000.0) ** 2 / 4.0 * g
    screw_distributed = [
        (screw_y0, threaded_start, q_plain),
        (threaded_start, threaded_end, q_thread),
        (threaded_end, screw_y1, q_plain),
    ]
    Fout = float(current["load_basis"]["screw_bevel_mesh"]["transverse_resultant_N"])
    Fa_pair = float(current["load_basis"]["screw_axial_worst_case_N"])
    motor_Fr_y = float(current["load_basis"]["central_input_bevel_mesh"]["transverse_resultant_N"])
    motor_Fa = float(current["bearing_checks"]["6204_motor_input"]["load_case"]["Fa_N"])
    motor_y0 = float(current["geometry"]["motor_input_shaft_y_bounds_mm"][0])
    motor_supports = [float(v) for v in current["geometry"]["motor_input_support_centres_y_mm"]]
    motor_d = 20.0
    motor_length0 = g0 - motor_y0
    motor_mass_per_m = rho * math.pi * (motor_d / 1000.0) ** 2 / 4.0
    motor_q = motor_mass_per_m * g

    records = []
    for offset in OFFSETS_MM:
        gear_y = g0 + offset
        screw_gear = base.beam_reactions(
            screw_y0, screw_y1, screw_supports, {gear_y: Fout}, [], screw_d
        )
        screw_weight = base.beam_reactions(
            screw_y0, screw_y1, screw_supports, {}, screw_distributed, screw_d
        )
        local = {
            str(y): base.reaction_norm(screw_gear[y], screw_weight[y])
            for y in screw_supports
        }
        pair_Fr = math.hypot(
            sum(screw_gear[y] for y in fixed),
            sum(screw_weight[y] for y in fixed),
        )
        pair = base.angular_pair_load(pair_Fr, Fa_pair)
        max_local = max(local[str(y)] for y in fixed)
        local_bound = base.single_angular_bearing_bound(max_local, Fa_pair, 1.0)

        motor_y1 = gear_y
        motor_length = motor_y1 - motor_y0
        if motor_length <= 0 or any(not motor_y0 <= y <= motor_y1 for y in motor_supports):
            raise ValueError(f"Invalid motor input support span for drive shift {offset} mm")
        motor_gear = base.beam_reactions(
            motor_y0, motor_y1, motor_supports, {gear_y: motor_Fr_y}, [], motor_d
        )
        motor_weight = base.beam_reactions(
            motor_y0, motor_y1, motor_supports, {}, [(motor_y0, motor_y1, motor_q)], motor_d
        )
        motor_local = {
            str(y): base.reaction_norm(motor_gear[y], motor_weight[y])
            for y in motor_supports
        }
        motor_6204 = base.deep_groove_6204(motor_local[str(motor_supports[0])], motor_Fa)

        clearances = {name: float(gap) + offset for name, gap in audit["clearance_checks_y_mm"].items()}
        records.append({
            "drive_group_shift_mm": offset,
            "gear_plane_y_mm": gear_y,
            "screw_gear_to_fixed_pair_midpoint_mm": gear_y - sum(fixed) / 2.0,
            "screw_7204_A_reaction_N": local[str(fixed[0])],
            "screw_7204_B_reaction_N": local[str(fixed[1])],
            "screw_NU204_distal_reaction_N": local[str(screw_supports[2])],
            "screw_pair_external_Fr_N": pair_Fr,
            "screw_pair_P_dynamic_N": pair["P_dynamic_N"],
            "screw_pair_P0_static_N": pair["P0_static_N"],
            "screw_pair_s0": pair["s0_pair"],
            "max_local_7204_radial_reaction_N": max_local,
            "single_7204_upper_bound_P_dynamic_N": local_bound["P_dynamic_N"],
            "motor_input_span_mm": motor_length,
            "motor_input_6204_reaction_N": motor_local[str(motor_supports[0])],
            "motor_input_NU204_reaction_N": motor_local[str(motor_supports[1])],
            "motor_input_6204_P_dynamic_N": motor_6204["P_dynamic_N"],
            "minimum_AABB_clearance_mm": min(clearances.values()),
            "all_AABB_clearances_nonnegative": all(gap >= 0 for gap in clearances.values()),
            **{f"clearance_{name}_mm": value for name, value in clearances.items()},
        })

    baseline = next(row for row in records if row["drive_group_shift_mm"] == 0.0)
    data = {
        "study": "tr24x5_gear_plane_clearance_v1",
        "status": "ONE_AXIS_PACKAGING_AND_BEAM_SENSITIVITY_NOT_OPTIMIZED_CAD_OR_BEARING_VALIDATION",
        "source_inputs": {
            "current_bearing_screen": str(V3_SCRIPT.relative_to(ROOT)),
            "integrated_V2_CAD_metadata": str(v3.V2_META.relative_to(ROOT)),
        },
        "sweep_definition": {
            "baseline_gear_plane_y_mm": g0,
            "drive_group_shift_values_mm": list(OFFSETS_MM),
            "moving_group": "cross shaft, central and output bevel blanks, right-angle gearbox cases, motor-input mating gear and input-shaft free end",
            "fixed_group": "two screw fixed-bearing pairs, screw shafts, motor-input 6204/NU204 support stations and bearing housings",
            "clearance_method": "The V2 AABB clearance values are translated linearly by the drive-group offset. This assumes the full synchronising-drive group moves as a rigid group.",
            "beam_method": "Same V3 Euler-Bernoulli beam and SKF screening functions. Gear force magnitude and axial load are held constant; only gear station and motor input free-end span change.",
            "motor_input_span_baseline_mm": motor_length0,
            "motor_input_uniform_beam_diameter_mm": motor_d,
            "baseline_AABB_clearances_mm": audit["clearance_checks_y_mm"],
        },
        "baseline": baseline,
        "sweep": records,
        "limitations": [
            "This sweep does not build or move the Blender model; it translates V2 AABB clearance values as a first-order rigid-drive-group sensitivity.",
            "The selected gear tooth forces remain inherited from a smooth schematic module 2.5 / 20-tooth candidate. No new gear geometry, tooth contact, ISO 10300 or AGMA check is made.",
            "The screw support pair still has no internal stiffness, preload or contact model; local beam reactions are not individual rolling-element bearing loads.",
            "The motor input shaft remains a uniform Ø20 upper-envelope beam and not the actual stepped shaft/extension assembly.",
            "A nonnegative AABB gap is not proof of assembly clearance under tolerance, deflection, fasteners, tool access or thermal expansion.",
            "No structure, motor, reduction ratio, fatigue, life, lubrication or physical safety is validated.",
        ],
    }
    return data


def write_outputs(data: dict) -> None:
    (OUT / "tr24x5_gear_plane_clearance_v1.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with (OUT / "gear_plane_sweep.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(data["sweep"][0]))
        writer.writeheader(); writer.writerows(data["sweep"])


def main() -> None:
    data = build()
    write_outputs(data)
    summary = [
        {k: row[k] for k in (
            "drive_group_shift_mm", "gear_plane_y_mm", "minimum_AABB_clearance_mm",
            "screw_7204_A_reaction_N", "screw_7204_B_reaction_N",
            "screw_pair_external_Fr_N", "screw_pair_P_dynamic_N",
            "motor_input_6204_reaction_N", "motor_input_NU204_reaction_N",
        )}
        for row in data["sweep"]
    ]
    print(json.dumps({"sweep": summary, "outputs": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
