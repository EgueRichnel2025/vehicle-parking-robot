#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Propagate MuJoCo phase-resolved roller normal loads into the current pin screen.

This audit joins two independently recorded reports that refer to the exact
same Blender source-scene SHA: the 324-case static roller-contact screen and
the current v3 physical-load-path geometry inventory. It evaluates elementary
beam sensitivities only; it is not a strength or bearing qualification.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.simulation.mecanum_roller_pin import (
    MecanumRollerPinConfig,
    calculate_mecanum_roller_pin_screen,
)

CONTACT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_roller_ground_contact_v1.json"
LOAD_PATH_REPORT = ROOT / "simulation/results/compact_v2_mecanum_physical_load_path_v1.json"
OUTPUT_JSON = ROOT / "simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.json"
OUTPUT_CSV = ROOT / "simulation/results/compact_v2_mecanum_phase_aware_roller_pin_load_v1.csv"
DYNAMIC_FACTORS = (1.0, 1.5, 2.0)
YOUNG_MODULUS_MPA = 200_000.0
ILLUSTRATIVE_BENDING_THRESHOLD_MPA = 150.0


def _finite(value: Any, label: str) -> float:
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _max_record(rows: list[dict[str, Any]], field: str) -> dict[str, Any]:
    if not rows:
        raise ValueError(f"cannot select maximum of empty rows for {field}")
    return max(rows, key=lambda row: float(row[field]))


def build_audit(
    contact_report: dict[str, Any],
    load_path_report: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Build the phase-aware pin-load report and detail rows without file I/O."""
    if contact_report.get("audit") != "compact_v2_mecanum_roller_ground_contact_v1":
        raise ValueError("unexpected roller-contact report")
    if not contact_report.get("all_equilibrium_screens_pass"):
        raise ValueError("roller-contact report contains a failed equilibrium screen")
    if load_path_report.get("audit") != "compact_v2_mecanum_physical_load_path_v1":
        raise ValueError("unexpected physical-load-path report")

    contact_source = contact_report.get("source", {})
    scene_sha = contact_source.get("scene_sha256")
    if not scene_sha or scene_sha != load_path_report.get("source_scene_sha256_before"):
        raise ValueError("roller-contact and load-path reports do not share the same source-scene SHA")
    if load_path_report.get("source_scene_sha256_before") != load_path_report.get("source_scene_sha256_after"):
        raise ValueError("physical-load-path source scene changed during its audit")

    contact_model = contact_report.get("model", {})
    geometry = load_path_report.get("roller_pin_and_support_geometry", {})
    load_basis = load_path_report.get("wheel_normal_load_basis", {})
    if int(contact_model.get("wheel_roller_count", 0)) != int(geometry.get("rollers_per_wheel", 0)):
        raise ValueError("roller count differs between contact model and current scene")

    pin_diameter_mm = _finite(geometry["pin_diameter_mm"], "pin_diameter_mm")
    support_span_mm = _finite(geometry["bearing_support_span_mm"], "bearing_support_span_mm")
    roller_span_mm = _finite(geometry["roller_axis_length_mm"], "roller_axis_length_mm")
    if not 0.0 < roller_span_mm <= support_span_mm:
        raise ValueError("roller span must be positive and no greater than the pin support span")

    if not math.isclose(
        _finite(contact_model["roller_axis_length_mm"], "contact roller_axis_length_mm"),
        roller_span_mm,
        rel_tol=0.0,
        abs_tol=1e-6,
    ):
        raise ValueError("roller contact mesh and load-path roller spans do not match")

    expected_loads = {
        "front_provisional": _finite(load_basis["front_mecanum_wheel_normal_load_n"], "front wheel load"),
        "rear_provisional": _finite(load_basis["rear_mecanum_wheel_normal_load_n"], "rear wheel load"),
    }
    base_pin_config = MecanumRollerPinConfig(
        pin_diameter_mm=pin_diameter_mm,
        support_span_mm=support_span_mm,
        distributed_load_span_mm=roller_span_mm,
        young_modulus_mpa=YOUNG_MODULUS_MPA,
    )
    point_pin_config = MecanumRollerPinConfig(
        pin_diameter_mm=pin_diameter_mm,
        support_span_mm=support_span_mm,
        distributed_load_span_mm=0.0,
        young_modulus_mpa=YOUNG_MODULUS_MPA,
    )

    cases = contact_report.get("cases", [])
    if len(cases) != int(contact_report.get("scenario_count", -1)) or not cases:
        raise ValueError("contact report scenario count does not match its case list")

    details: list[dict[str, Any]] = []
    phase_summaries: list[dict[str, Any]] = []
    grouped: dict[str, list[dict[str, Any]]] = {}
    roller_count = int(geometry["rollers_per_wheel"])

    for case_index, case in enumerate(cases):
        handedness = str(case["handedness"])
        load_case = str(case["load_case"])
        if load_case not in expected_loads:
            raise ValueError(f"unknown contact load case: {load_case}")
        target_load = _finite(case["target_normal_load_n"], "target_normal_load_n")
        if not math.isclose(target_load, expected_loads[load_case], rel_tol=0.0, abs_tol=0.01):
            raise ValueError(f"{load_case} contact load does not match the current support-load basis")
        if not case.get("equilibrium_screen_pass"):
            raise ValueError(f"contact case {case_index} failed its equilibrium screen")

        roller_loads = [_finite(value, "roller normal load") for value in case["roller_normal_loads_n"]]
        if len(roller_loads) != roller_count or any(value < -1e-9 for value in roller_loads):
            raise ValueError(f"contact case {case_index} has invalid roller load data")
        threshold = max(0.5, target_load * 0.001)
        active_indices = [index for index, value in enumerate(roller_loads) if value >= threshold]
        recorded_indices = [int(value) for value in case["active_roller_indices"]]
        if active_indices != recorded_indices:
            raise ValueError(f"contact case {case_index} active roller indices are inconsistent")
        normal_sum = sum(roller_loads)
        if not math.isclose(normal_sum, target_load, rel_tol=2e-5, abs_tol=0.02):
            raise ValueError(f"contact case {case_index} does not balance the target normal load")
        if not active_indices:
            raise ValueError(f"contact case {case_index} has no active load-bearing roller")

        maximum_roller_load = max(roller_loads)
        phase_deg = _finite(case["wheel_phase_deg"], "wheel_phase_deg")
        phase_summaries.append({
            "handedness": handedness,
            "load_case": load_case,
            "wheel_phase_deg": phase_deg,
            "target_normal_load_n": target_load,
            "active_roller_count": len(active_indices),
            "active_roller_indices": active_indices,
            "maximum_roller_normal_load_n": maximum_roller_load,
            "maximum_roller_load_share_percent": 100.0 * maximum_roller_load / target_load,
            "normal_load_balance_error_percent": _finite(case["normal_load_balance_error_percent"], "balance error"),
        })
        group_key = f"{handedness}:{load_case}"
        grouped.setdefault(group_key, []).append(phase_summaries[-1])

        for roller_index in active_indices:
            roller_load = roller_loads[roller_index]
            share_percent = 100.0 * roller_load / target_load
            for factor in DYNAMIC_FACTORS:
                uniform = calculate_mecanum_roller_pin_screen(
                    roller_load,
                    base_pin_config,
                    load_sharing_roller_count=1,
                    dynamic_load_factor=factor,
                )
                point = calculate_mecanum_roller_pin_screen(
                    roller_load,
                    point_pin_config,
                    load_sharing_roller_count=1,
                    dynamic_load_factor=factor,
                )
                details.append({
                    "handedness": handedness,
                    "load_case": load_case,
                    "wheel_phase_deg": phase_deg,
                    "roller_index": roller_index,
                    "active_roller_count": len(active_indices),
                    "wheel_target_normal_load_n": target_load,
                    "roller_normal_load_n": roller_load,
                    "roller_load_share_percent": share_percent,
                    "dynamic_load_factor": factor,
                    "pin_load_n": uniform.load_per_pin_n,
                    "reaction_per_inboard_cartridge_n": uniform.load_per_pin_n / 2.0,
                    "uniform_load_max_bending_moment_nmm": uniform.maximum_bending_moment_nmm,
                    "uniform_load_bending_stress_mpa": uniform.maximum_bending_stress_mpa,
                    "uniform_load_transverse_shear_stress_mpa": uniform.maximum_transverse_shear_stress_mpa,
                    "uniform_load_midspan_deflection_mm": uniform.midspan_deflection_mm,
                    "point_bound_max_bending_moment_nmm": point.maximum_bending_moment_nmm,
                    "point_bound_bending_stress_mpa": point.maximum_bending_stress_mpa,
                    "point_bound_transverse_shear_stress_mpa": point.maximum_transverse_shear_stress_mpa,
                    "point_bound_midspan_deflection_mm": point.midspan_deflection_mm,
                })

    group_summaries: dict[str, Any] = {}
    for group_key, rows in grouped.items():
        group_details = [row for row in details if f"{row['handedness']}:{row['load_case']}" == group_key]
        factor_summaries: dict[str, Any] = {}
        for factor in DYNAMIC_FACTORS:
            factor_rows = [row for row in group_details if row["dynamic_load_factor"] == factor]
            uniform_peak = _max_record(factor_rows, "uniform_load_bending_stress_mpa")
            point_peak = _max_record(factor_rows, "point_bound_bending_stress_mpa")
            reaction_peak = _max_record(factor_rows, "reaction_per_inboard_cartridge_n")
            factor_summaries[str(factor)] = {
                "maximum_pin_load_n": max(float(row["pin_load_n"]) for row in factor_rows),
                "maximum_symmetric_cartridge_reaction_n": float(reaction_peak["reaction_per_inboard_cartridge_n"]),
                "maximum_uniform_load_bending_stress_mpa": float(uniform_peak["uniform_load_bending_stress_mpa"]),
                "uniform_load_worst_phase_deg": float(uniform_peak["wheel_phase_deg"]),
                "maximum_point_load_bound_bending_stress_mpa": float(point_peak["point_bound_bending_stress_mpa"]),
                "point_load_bound_worst_phase_deg": float(point_peak["wheel_phase_deg"]),
                "uniform_screen_exceeds_150_mpa_scenario": float(uniform_peak["uniform_load_bending_stress_mpa"]) > ILLUSTRATIVE_BENDING_THRESHOLD_MPA,
                "point_bound_exceeds_150_mpa_scenario": float(point_peak["point_bound_bending_stress_mpa"]) > ILLUSTRATIVE_BENDING_THRESHOLD_MPA,
            }
        group_summaries[group_key] = {
            "phase_case_count": len(rows),
            "single_active_roller_case_count": sum(row["active_roller_count"] == 1 for row in rows),
            "two_active_roller_case_count": sum(row["active_roller_count"] == 2 for row in rows),
            "maximum_active_roller_count": max(int(row["active_roller_count"]) for row in rows),
            "maximum_roller_load_share_percent": max(float(row["maximum_roller_load_share_percent"]) for row in rows),
            "minimum_roller_load_share_percent_when_one_active": min(
                float(row["maximum_roller_load_share_percent"]) for row in rows if row["active_roller_count"] == 1
            ),
            "dynamic_factor_sensitivity": factor_summaries,
        }

    factor_global: dict[str, Any] = {}
    for factor in DYNAMIC_FACTORS:
        factor_rows = [row for row in details if row["dynamic_load_factor"] == factor]
        uniform_peak = _max_record(factor_rows, "uniform_load_bending_stress_mpa")
        point_peak = _max_record(factor_rows, "point_bound_bending_stress_mpa")
        factor_global[str(factor)] = {
            "maximum_uniform_load_bending_stress_mpa": float(uniform_peak["uniform_load_bending_stress_mpa"]),
            "uniform_worst_case": {key: uniform_peak[key] for key in ("handedness", "load_case", "wheel_phase_deg", "roller_index", "roller_load_share_percent")},
            "maximum_point_load_bound_bending_stress_mpa": float(point_peak["point_bound_bending_stress_mpa"]),
            "point_bound_worst_case": {key: point_peak[key] for key in ("handedness", "load_case", "wheel_phase_deg", "roller_index", "roller_load_share_percent")},
            "maximum_cartridge_reaction_n": max(float(row["reaction_per_inboard_cartridge_n"]) for row in factor_rows),
        }

    one_active_total = sum(int(row["active_roller_count"] == 1) for row in phase_summaries)
    two_active_total = sum(int(row["active_roller_count"] == 2) for row in phase_summaries)
    report = {
        "audit": "compact_v2_mecanum_phase_aware_roller_pin_load_v1",
        "status": "PHASE_AWARE_STATIC_ROLLER_PIN_LOAD_SCREEN_NOT_STRUCTURAL_VALIDATION",
        "source_revisions": {
            "source_scene_sha256": scene_sha,
            "roller_mesh_sha256": contact_source.get("roller_mesh_sha256"),
            "contact_report": str(CONTACT_REPORT.relative_to(ROOT)),
            "physical_load_path_report": str(LOAD_PATH_REPORT.relative_to(ROOT)),
        },
        "contact_screen": {
            "engine": contact_model.get("engine"),
            "scenario_count": len(cases),
            "all_equilibrium_screens_pass": bool(contact_report["all_equilibrium_screens_pass"]),
            "phase_interval_deg": contact_model.get("phase_interval_deg"),
            "phase_step_deg": contact_model.get("phase_step_deg"),
            "wheel_roller_count": roller_count,
            "single_active_roller_cases": one_active_total,
            "two_active_roller_cases": two_active_total,
            "maximum_roller_load_share_percent": max(float(row["maximum_roller_load_share_percent"]) for row in phase_summaries),
            "interpretation": "In this rigid static proxy, one roller carries essentially the full wheel reaction in most sampled phases; only the symmetric handoff phase has two active rollers.",
        },
        "current_scene_geometry": {
            "pin_diameter_mm": pin_diameter_mm,
            "roller_bore_diameter_mm": _finite(geometry["roller_bore_diameter_mm"], "roller bore"),
            "bearing_support_span_mm": support_span_mm,
            "roller_axis_length_mm": roller_span_mm,
            "cartridges_per_roller": int(geometry["cartridges_per_roller"]),
            "cartridge_outer_diameter_mm": _finite(geometry["cartridge_outer_diameter_mm"], "cartridge OD"),
            "cartridge_axial_width_mm": _finite(geometry["cartridge_axial_width_mm"], "cartridge width"),
            "bearing_is_selected": bool(geometry["bearing_is_selected"]),
            "cartridge_is_solid_envelope_not_bearing": bool(geometry["cartridge_is_a_solid_envelope_not_a_rolling_element_bearing_model"]),
            "pin_axial_retention_defined": bool(geometry["pin_axial_retention_defined"]),
        },
        "load_basis": {
            "vehicle_mass_kg": _finite(load_basis["vehicle_mass_kg"], "vehicle mass"),
            "front_share_assumption": _finite(load_basis["front_share_assumption"], "front share"),
            "front_mecanum_wheel_normal_load_n": expected_loads["front_provisional"],
            "rear_mecanum_wheel_normal_load_n": expected_loads["rear_provisional"],
            "measured_physical_wheel_reaction": bool(load_basis["measured_physical_wheel_reaction"]),
        },
        "beam_model": {
            "support_model": "simply_supported_circular_pin_between_two_inboard_cartridge_support_centres",
            "uniform_case": "roller normal load distributed uniformly over the full roller axial length",
            "point_bound": "entire roller normal load concentrated at pin midspan",
            "young_modulus_mpa": YOUNG_MODULUS_MPA,
            "young_modulus_is_material_selection": False,
            "illustrative_bending_threshold_mpa": ILLUSTRATIVE_BENDING_THRESHOLD_MPA,
            "threshold_is_material_allowable": False,
            "dynamic_load_factors": list(DYNAMIC_FACTORS),
            "cartridge_reaction_model": "symmetric two-support reaction; half the roller load per cartridge",
        },
        "group_summaries": group_summaries,
        "global_dynamic_factor_sensitivity": factor_global,
        "phase_records": phase_summaries,
        "limitations": [
            "The roller contact model is a rigid-body static MuJoCo proxy with simplified roller inertia, contact parameters and a vertical-only support degree of freedom.",
            "Front/rear wheel reactions are provisional synthetic vehicle-load inputs, not measured physical reactions.",
            "The pin beam model is simply supported and uses idealized uniform-load and concentrated-midspan bounds; it is not a nonlinear contact or finite-element model.",
            "The 200 GPa modulus and 150 MPa comparison threshold are illustrative calculation inputs, not selected material properties or allowables.",
            "The cartridge bodies are solid packaging envelopes, not selected bearings or bushings; no bearing rating, life, fit, preload, lubrication or sealing is established.",
            "Pin axial retention, cartridge/standoff attachment, carrier flexibility, stress concentrations, fatigue, impact spectrum and load coupling remain unresolved.",
            "No measured load, material certificate, structural FEA, proof test, roller capacity, loaded operation or manufacturing release is established.",
        ],
        "authorizations": {
            "pin_strength_validated": False,
            "bearing_capacity_or_life_validated": False,
            "roller_contact_capacity_validated": False,
            "loaded_motion_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    return report, details


def write_outputs(report: dict[str, Any], details: list[dict[str, Any]]) -> None:
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if details:
        with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(details[0]))
            writer.writeheader()
            writer.writerows(details)


def run_audit() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    contact_report = json.loads(CONTACT_REPORT.read_text(encoding="utf-8"))
    load_path_report = json.loads(LOAD_PATH_REPORT.read_text(encoding="utf-8"))
    return build_audit(contact_report, load_path_report)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compute and print summary without writing result artifacts")
    args = parser.parse_args()
    report, details = run_audit()
    if not args.check:
        write_outputs(report, details)
    print(json.dumps({
        "status": report["status"],
        "contact_screen": report["contact_screen"],
        "current_scene_geometry": report["current_scene_geometry"],
        "global_dynamic_factor_sensitivity": report["global_dynamic_factor_sensitivity"],
        "detail_rows": len(details),
        "output_json": str(OUTPUT_JSON.relative_to(ROOT)) if not args.check else None,
        "output_csv": str(OUTPUT_CSV.relative_to(ROOT)) if not args.check else None,
    }, indent=2))


if __name__ == "__main__":
    main()
