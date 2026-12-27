#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parameterised quasi-static load-transfer and four-support failure audit."""
from __future__ import annotations

import csv
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.simulation import (
    VehicleAcceleration,
    VehicleLoadCase,
    calculate_vehicle_support,
    four_corner_supports,
)

WHEELBASE_M = 2.720
FRONT_TRACK_M = 1.593
REAR_TRACK_M = 1.603
FRONT_STATIC_SHARE_ASSUMPTION = 0.60
CG_X_M = (FRONT_STATIC_SHARE_ASSUMPTION - 0.5) * WHEELBASE_M
CG_HEIGHT_M = 0.55
SUPPORT_STIFFNESS_N_M = 1_000_000.0
SUPPORT_SCREEN_CAPACITY_N = 9_000.0
CANDIDATE_MASS_RANGE_KG = (1236.0, 1301.0)
HISTORICAL_COMPARISON_MASS_KG = 1600.0
OUTPUT_CSV = ROOT / "simulation/results/vehicle_support_reactions_v1.csv"
OUTPUT_JSON = ROOT / "simulation/results/vehicle_support_reactions_v1.json"


def _case(mass_kg: float, *, cg_height_m: float = CG_HEIGHT_M,
          cg_x_m: float = CG_X_M, cg_y_m: float = 0.0,
          supports=None) -> VehicleLoadCase:
    return VehicleLoadCase(
        mass_kg=mass_kg,
        cg_x_m=cg_x_m,
        cg_y_m=cg_y_m,
        cg_height_m=cg_height_m,
        supports=supports or four_corner_supports(
            wheelbase_m=WHEELBASE_M,
            front_track_m=FRONT_TRACK_M,
            rear_track_m=REAR_TRACK_M,
            stiffness_n_m=SUPPORT_STIFFNESS_N_M,
            capacity_n=SUPPORT_SCREEN_CAPACITY_N,
        ),
    )


def _evaluate(name: str, mass_kg: float, acceleration: VehicleAcceleration,
              *, failed_support: str | None = None, cg_height_m: float = CG_HEIGHT_M,
              cg_x_m: float = CG_X_M, cg_y_m: float = 0.0,
              supports=None) -> dict[str, object]:
    disabled = frozenset({failed_support}) if failed_support else frozenset()
    result = calculate_vehicle_support(
        _case(mass_kg, cg_height_m=cg_height_m, cg_x_m=cg_x_m,
              cg_y_m=cg_y_m, supports=supports),
        acceleration,
        disabled_supports=disabled,
    )
    reactions = {item.name: item.normal_force_n for item in result.reactions}
    utilizations = {item.name: item.utilization for item in result.reactions}
    signed_reactions = {item.name: item.signed_trial_force_n for item in result.reactions}
    return {
        "scenario": name,
        "mass_kg": mass_kg,
        "cg_x_m": cg_x_m,
        "cg_y_m": cg_y_m,
        "cg_height_m": cg_height_m,
        "ax_m_s2": acceleration.longitudinal_m_s2,
        "ay_m_s2": acceleration.lateral_m_s2,
        "az_m_s2": acceleration.vertical_m_s2,
        "failed_support": failed_support or "",
        "equilibrium_found": result.equilibrium_found,
        "statically_stable": result.stable,
        "capacity_passed": result.capacity_passed,
        "support_screen_passed": result.support_screen_passed,
        "effective_cg_x_m": result.effective_cg_x_m,
        "effective_cg_y_m": result.effective_cg_y_m,
        "support_margin_m": result.support_margin_m,
        "vertical_demand_n": result.vertical_force_demand_n,
        "support_force_sum_n": result.support_force_sum_n,
        "force_balance_error_n": result.force_balance_error_n,
        "moment_balance_error_x_nm": result.moment_balance_error_x_nm,
        "moment_balance_error_y_nm": result.moment_balance_error_y_nm,
        "FL_reaction_n": reactions["FL"],
        "FR_reaction_n": reactions["FR"],
        "RL_reaction_n": reactions["RL"],
        "RR_reaction_n": reactions["RR"],
        "FL_signed_trial_reaction_n": signed_reactions["FL"],
        "FR_signed_trial_reaction_n": signed_reactions["FR"],
        "RL_signed_trial_reaction_n": signed_reactions["RL"],
        "RR_signed_trial_reaction_n": signed_reactions["RR"],
        "FL_capacity_utilization": utilizations["FL"],
        "FR_capacity_utilization": utilizations["FR"],
        "RL_capacity_utilization": utilizations["RL"],
        "RR_capacity_utilization": utilizations["RR"],
        "max_capacity_utilization": result.maximum_capacity_utilization,
        "active_supports": list(result.active_supports),
        "overloaded_supports": list(result.overloaded_supports),
        "disabled_supports": list(result.disabled_supports),
        "reason": result.reason,
    }


def run_audit() -> dict[str, object]:
    lower_mass, upper_mass = CANDIDATE_MASS_RANGE_KG
    mid_mass = (lower_mass + upper_mass) / 2.0
    cases: list[dict[str, object]] = []
    zero = VehicleAcceleration()
    cases.append(_evaluate("candidate_mass_lower_static", lower_mass, zero))
    cases.append(_evaluate("candidate_mass_upper_static", upper_mass, zero))
    cases.append(_evaluate("historical_1600kg_comparison_static", HISTORICAL_COMPARISON_MASS_KG, zero))
    cases.extend([
        _evaluate("upper_mass_braking_1m_s2", upper_mass, VehicleAcceleration(-1.0, 0.0, 0.0)),
        _evaluate("upper_mass_acceleration_1m_s2", upper_mass, VehicleAcceleration(1.0, 0.0, 0.0)),
        _evaluate("upper_mass_lateral_0_8m_s2", upper_mass, VehicleAcceleration(0.0, 0.8, 0.0)),
        _evaluate("upper_mass_combined_brake_lateral", upper_mass, VehicleAcceleration(-1.0, 0.8, 0.0)),
        _evaluate("upper_mass_upward_acceleration_0_3", upper_mass, VehicleAcceleration(0.0, 0.0, 0.3)),
        _evaluate("upper_mass_downward_acceleration_0_3", upper_mass, VehicleAcceleration(0.0, 0.0, -0.3)),
    ])
    for height in (0.40, 0.55, 0.70):
        cases.append(_evaluate(
            f"cg_height_sensitivity_{height:.2f}m", upper_mass,
            VehicleAcceleration(-1.0, 0.8, 0.0), cg_height_m=height,
        ))
    for failed in ("FL", "FR", "RL", "RR"):
        cases.append(_evaluate(
            f"single_support_loss_{failed}", mid_mass, zero,
            failed_support=failed,
        ))
    cases.append(_evaluate(
        "lateral_cg_offset_60mm", mid_mass, zero, cg_y_m=0.060,
    ))
    asymmetric = tuple(
        replace(point, stiffness_n_m=(0.5 * SUPPORT_STIFFNESS_N_M
                                      if point.name == "FL"
                                      else SUPPORT_STIFFNESS_N_M))
        for point in _case(mid_mass).supports
    )
    cases.append(_evaluate(
        "front_left_support_stiffness_half", mid_mass, zero, supports=asymmetric,
    ))

    by_name = {item["scenario"]: item for item in cases}
    candidate_cases = [by_name["candidate_mass_lower_static"],
                       by_name["candidate_mass_upper_static"]]
    static = by_name["candidate_mass_upper_static"]
    brake = by_name["upper_mass_braking_1m_s2"]
    accel = by_name["upper_mass_acceleration_1m_s2"]
    lateral = by_name["upper_mass_lateral_0_8m_s2"]
    front_failures = [by_name["single_support_loss_FL"],
                      by_name["single_support_loss_FR"]]
    rear_failures = [by_name["single_support_loss_RL"],
                     by_name["single_support_loss_RR"]]
    checks = {
        "candidate_mass_cases_preserve_published_range": all(
            lower_mass <= item["mass_kg"] <= upper_mass for item in candidate_cases
        ),
        "static_front_share_matches_explicit_60_percent_assumption": (
            abs((static["FL_reaction_n"] + static["FR_reaction_n"])
                / static["vertical_demand_n"] - FRONT_STATIC_SHARE_ASSUMPTION) < 1e-8
        ),
        "static_vertical_force_balance_within_1e_6N": (
            static["force_balance_error_n"] < 1e-6
        ),
        "static_moment_balance_within_1e_6Nm": (
            static["moment_balance_error_x_nm"] < 1e-6
            and static["moment_balance_error_y_nm"] < 1e-6
        ),
        "braking_shifts_load_forward": (
            brake["FL_reaction_n"] + brake["FR_reaction_n"]
            > static["FL_reaction_n"] + static["FR_reaction_n"]
        ),
        "acceleration_shifts_load_rearward": (
            accel["FL_reaction_n"] + accel["FR_reaction_n"]
            < static["FL_reaction_n"] + static["FR_reaction_n"]
        ),
        "lateral_acceleration_increases_right_side_load_for_positive_ay": (
            lateral["FR_reaction_n"] + lateral["RR_reaction_n"]
            > lateral["FL_reaction_n"] + lateral["RL_reaction_n"]
        ),
        "single_front_support_loss_removes_static_equilibrium": all(
            not item["equilibrium_found"] for item in front_failures
        ),
        "single_rear_support_loss_has_three_point_equilibrium_for_forward_cg": all(
            item["equilibrium_found"] for item in rear_failures
        ),
        "all_no_failure_sensitivities_have_compressive_equilibrium": all(
            item["equilibrium_found"] for item in cases
            if not item["failed_support"]
        ),
    }
    return {
        "audit": "vehicle_support_reactions_v1",
        "model": "rigid_chassis_three_dof_heave_roll_pitch_with_unilateral_linear_support_springs",
        "scenario_count": len(cases),
        "passed_checks": sum(bool(value) for value in checks.values()),
        "check_count": len(checks),
        "all_checks_passed": all(checks.values()),
        "inputs_and_provenance": {
            "vehicle_reference": "Hyundai Elantra SE 2025 US is a provisional geometry candidate, not a locked vehicle choice",
            "candidate_mass_range_kg": list(CANDIDATE_MASS_RANGE_KG),
            "candidate_mass_source_status": "published range in project register; exact SE curb mass remains unconfirmed",
            "historical_1600kg_comparison": "separate legacy assumption from simulate_four_wheel_vehicle_lift_v1.py; not the candidate vehicle mass",
            "wheelbase_m": WHEELBASE_M,
            "front_track_m": FRONT_TRACK_M,
            "rear_track_m": REAR_TRACK_M,
            "geometry_source": "project vehicle-reference-parameters.md; provisional 2025 Elantra SE US values",
            "front_static_share": FRONT_STATIC_SHARE_ASSUMPTION,
            "front_static_share_status": "historical sizing assumption; not measured vehicle axle weights",
            "cg_x_m_derived_from_front_share": CG_X_M,
            "cg_lateral_m": 0.0,
            "cg_height_m": CG_HEIGHT_M,
            "cg_height_status": "illustrative sensitivity input; no measured or sourced vehicle CG height",
            "support_stiffness_n_m": SUPPORT_STIFFNESS_N_M,
            "support_stiffness_status": "illustrative equal spring stiffness; no suspension or chassis calibration",
            "support_capacity_n": SUPPORT_SCREEN_CAPACITY_N,
            "support_capacity_status": "screening placeholder only; not a rated hardware capacity",
            "support_positions": {
                point.name: {"x_m": point.x_m, "y_m": point.y_m}
                for point in _case(mid_mass).supports
            },
            "acceleration_cases": "illustrative quasi-static sensitivities, not measured robot performance or selected operational limits",
        },
        "checks": checks,
        "results": cases,
        "limitations": [
            "The model assumes one rigid chassis with heave, roll and pitch and four independent linear vertical support springs.",
            "It does not model suspension geometry, tire compliance, chassis torsion, local contact patches, robot frame flexibility or moving masses.",
            "The 60 percent front axle share is a historical calculation assumption, not measured axle weights for the exact candidate vehicle.",
            "CG height, support stiffness, support capacity and acceleration inputs are illustrative sensitivity values, not verified vehicle or robot parameters.",
            "A three-support static equilibrium is a mathematical result only; it does not establish acceptable transient behavior or safe operation after an appui failure.",
            "No structural stress, fatigue, local contact pressure, tipping transient, friction limit, Mecanum traction, braking distance or physical test is included.",
        ],
    }


def main() -> None:
    result = run_audit()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    fields = list(result["results"][0])
    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for row in result["results"]:
            writer.writerow({**row,
                             "active_supports": ";".join(row["active_supports"]),
                             "overloaded_supports": ";".join(row["overloaded_supports"]),
                             "disabled_supports": ";".join(row["disabled_supports"])})
    OUTPUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items() if key != "results"},
                     indent=2, ensure_ascii=False))
    if not result["all_checks_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
