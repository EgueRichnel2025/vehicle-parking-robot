#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric undamped first-peak energy screen for the Compact V2 yaw stop.

A single-degree-of-freedom torsional spring is used only to expose sensitivity
of the first elastic stop peak to inertia, contact speed, drive torque and
combined stop stiffness. All input axes are hypothetical until replaced by
measured/selected system data. This is not a transient contact FEA or rating.
"""
from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
INPUT_REGISTER = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_load_input_register_v1.json"
VARIANTS = (
    {
        "tag": "4x2-baseline",
        "width_mm": 4.0,
        "thickness_mm": 2.0,
        "build": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json",
        "validation": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json",
    },
    {
        "tag": "6x3",
        "width_mm": 6.0,
        "thickness_mm": 3.0,
        "build": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1.json",
        "validation": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1_validation.json",
    },
    {
        "tag": "8x4",
        "width_mm": 8.0,
        "thickness_mm": 4.0,
        "build": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1.json",
        "validation": ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1_validation.json",
    },
)

POLAR_INERTIAS_KG_M2 = (0.005, 0.02, 0.05, 0.1)
CONTACT_SPEEDS_DEG_S = (30.0, 60.0, 90.0, 120.0)
STOP_STIFFNESSES_NM_RAD = (25.0, 50.0, 100.0, 250.0)
DRIVE_TORQUES_NM = (0.0, 1.0, 2.0, 5.0)
COMPRESSION_REVIEW_THRESHOLDS_DEG = (1.0, 5.0, 10.0, 20.0)

STOP_RADIUS_MM = 13.0
DOG_ROOT_LEVER_MM = 13.0 - 4.8
FLAG_TO_STOP_RADIAL_OVERLAP_MM = 6.0
BOSS_RADIAL_FACE_MM = 6.0
BOSS_HEIGHT_MM = 4.1

OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_impact_energy_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_impact_energy_v1.csv"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_positive_finite(name: str, value: float, *, allow_zero: bool = False) -> float:
    converted = float(value)
    if not math.isfinite(converted) or converted < 0.0 or (not allow_zero and converted == 0.0):
        qualifier = "nonnegative" if allow_zero else "positive"
        raise ValueError(f"{name} must be finite and {qualifier}; got {value!r}")
    return converted


def screen_impact_case(
    polar_inertia_kg_m2: float,
    contact_speed_deg_s: float,
    equivalent_stop_stiffness_nm_rad: float,
    drive_torque_into_stop_nm: float,
    flag_width_mm: float,
    flag_thickness_mm: float,
) -> dict[str, float]:
    """Return first-peak undamped spring response and nominal dog stress proxies.

    Initial conditions: a rigid yaw assembly reaches first stop contact with
    angular speed directed into the stop; the equivalent torsional spring is
    initially uncompressed; nonnegative actuator torque remains constant and
    points into the stop until first peak compression. Damping and rebound are
    deliberately excluded.
    """
    inertia = validate_positive_finite("polar_inertia_kg_m2", polar_inertia_kg_m2)
    speed_deg = validate_positive_finite("contact_speed_deg_s", contact_speed_deg_s, allow_zero=True)
    stiffness = validate_positive_finite("equivalent_stop_stiffness_nm_rad", equivalent_stop_stiffness_nm_rad)
    drive_torque = validate_positive_finite("drive_torque_into_stop_nm", drive_torque_into_stop_nm, allow_zero=True)
    width = validate_positive_finite("flag_width_mm", flag_width_mm)
    thickness = validate_positive_finite("flag_thickness_mm", flag_thickness_mm)

    speed_rad_s = math.radians(speed_deg)
    kinetic_energy_j = 0.5 * inertia * speed_rad_s**2
    natural_frequency_rad_s = math.sqrt(stiffness / inertia)

    # Energy balance at first maximum compression:
    # 1/2*k*theta^2 = 1/2*I*omega^2 + T_drive*theta.
    peak_torque_nm = drive_torque + math.sqrt(drive_torque**2 + stiffness * inertia * speed_rad_s**2)
    peak_compression_rad = peak_torque_nm / stiffness
    peak_compression_deg = math.degrees(peak_compression_rad)
    steady_drive_deflection_rad = drive_torque / stiffness
    dynamic_overshoot_rad = peak_compression_rad - steady_drive_deflection_rad
    motor_work_j = drive_torque * peak_compression_rad
    stored_spring_energy_j = 0.5 * stiffness * peak_compression_rad**2
    energy_balance_residual_j = stored_spring_energy_j - kinetic_energy_j - motor_work_j

    # From I*theta_ddot + k*theta = T_drive, with the stated initial
    # conditions, this is the first positive time at which angular speed is 0.
    if speed_rad_s == 0.0 and drive_torque == 0.0:
        first_peak_time_s = 0.0
    else:
        drive_acceleration_scale = drive_torque / math.sqrt(stiffness * inertia)
        first_peak_time_s = (
            math.pi - math.atan2(speed_rad_s, drive_acceleration_scale)
        ) / natural_frequency_rad_s

    tangential_force_n = peak_torque_nm * 1000.0 / STOP_RADIUS_MM
    root_bending_moment_nmm = tangential_force_n * DOG_ROOT_LEVER_MM
    root_section_modulus_mm3 = thickness * width**2 / 6.0
    nominal_root_bending_mpa = root_bending_moment_nmm / root_section_modulus_mm3
    nominal_root_average_shear_mpa = tangential_force_n / (width * thickness)

    flag_contact_area_mm2 = FLAG_TO_STOP_RADIAL_OVERLAP_MM * thickness
    boss_contact_area_mm2 = BOSS_RADIAL_FACE_MM * BOSS_HEIGHT_MM
    average_contact_area_mm2 = min(flag_contact_area_mm2, boss_contact_area_mm2)
    average_stop_face_pressure_mpa = tangential_force_n / average_contact_area_mm2
    average_boss_base_shear_mpa = tangential_force_n / boss_contact_area_mm2

    return {
        "polar_inertia_kg_m2": inertia,
        "contact_speed_deg_s": speed_deg,
        "contact_speed_rad_s": speed_rad_s,
        "equivalent_stop_stiffness_nm_rad": stiffness,
        "drive_torque_into_stop_nm": drive_torque,
        "impact_kinetic_energy_j": kinetic_energy_j,
        "torsional_natural_frequency_rad_s": natural_frequency_rad_s,
        "first_peak_time_s_undamped_model": first_peak_time_s,
        "peak_stop_torque_nm_undamped_model": peak_torque_nm,
        "peak_stop_tangential_force_n": tangential_force_n,
        "peak_stop_compression_rad": peak_compression_rad,
        "peak_stop_compression_deg": peak_compression_deg,
        "static_drive_deflection_rad": steady_drive_deflection_rad,
        "dynamic_overshoot_rad_above_static_drive_deflection": dynamic_overshoot_rad,
        "actuator_work_during_compression_j": motor_work_j,
        "stored_spring_energy_at_peak_j": stored_spring_energy_j,
        "energy_balance_residual_j": energy_balance_residual_j,
        "flag_width_mm": width,
        "flag_thickness_mm": thickness,
        "root_section_modulus_mm3": root_section_modulus_mm3,
        "root_bending_moment_nmm": root_bending_moment_nmm,
        "nominal_root_bending_stress_mpa": nominal_root_bending_mpa,
        "nominal_root_average_shear_mpa": nominal_root_average_shear_mpa,
        "flag_to_stop_contact_area_mm2": flag_contact_area_mm2,
        "boss_contact_area_mm2": boss_contact_area_mm2,
        "assumed_average_contact_area_mm2": average_contact_area_mm2,
        "average_stop_face_pressure_mpa": average_stop_face_pressure_mpa,
        "average_boss_base_shear_mpa": average_boss_base_shear_mpa,
    }


def load_validated_variants() -> list[dict[str, Any]]:
    if not INPUT_REGISTER.is_file():
        raise FileNotFoundError(INPUT_REGISTER)
    register = json.loads(INPUT_REGISTER.read_text(encoding="utf-8"))
    if register.get("status") != "LOAD_INPUTS_NOT_SPECIFIED_DYNAMIC_SCREEN_SCENARIOS_ONLY":
        raise RuntimeError("Load input register status is unexpected.")
    output = []
    for item in VARIANTS:
        for path in (item["build"], item["validation"]):
            if not path.is_file():
                raise FileNotFoundError(path)
        build = json.loads(item["build"].read_text(encoding="utf-8"))
        validation = json.loads(item["validation"].read_text(encoding="utf-8"))
        architecture = build["stop_architecture"]
        if not validation.get("all_checks_passed") or validation.get("scene_sha256") != build.get("output_scene_sha256"):
            raise RuntimeError(f"CAD geometry validation/provenance failed for {item['tag']}")
        if (float(architecture["flag_width_mm"]), float(architecture["flag_thickness_mm"])) != (item["width_mm"], item["thickness_mm"]):
            raise RuntimeError(f"CAD geometry does not match dynamic screen section for {item['tag']}")
        output.append({
            **item,
            "scene_sha256": build["output_scene_sha256"],
            "validation_status": validation["status"],
            "validation_all_checks_passed": validation["all_checks_passed"],
        })
    return output


def main() -> None:
    variants = load_validated_variants()
    axis_cases = list(itertools.product(
        POLAR_INERTIAS_KG_M2,
        CONTACT_SPEEDS_DEG_S,
        STOP_STIFFNESSES_NM_RAD,
        DRIVE_TORQUES_NM,
    ))
    rows: list[dict[str, Any]] = []
    for inertia, speed, stiffness, drive_torque in axis_cases:
        for variant in variants:
            rows.append({
                "variant": variant["tag"],
                **screen_impact_case(inertia, speed, stiffness, drive_torque, variant["width_mm"], variant["thickness_mm"]),
            })

    by_variant = []
    for variant in variants:
        subset = [row for row in rows if row["variant"] == variant["tag"]]
        worst = max(subset, key=lambda row: row["nominal_root_bending_stress_mpa"])
        by_variant.append({
            "variant": variant["tag"],
            "case_count": len(subset),
            "maximum_peak_stop_torque_nm": max(row["peak_stop_torque_nm_undamped_model"] for row in subset),
            "maximum_peak_tangential_force_n": max(row["peak_stop_tangential_force_n"] for row in subset),
            "maximum_peak_stop_compression_deg": max(row["peak_stop_compression_deg"] for row in subset),
            "maximum_nominal_root_bending_stress_mpa": worst["nominal_root_bending_stress_mpa"],
            "maximum_average_stop_face_pressure_mpa": max(row["average_stop_face_pressure_mpa"] for row in subset),
            "worst_root_bending_case": {
                key: worst[key] for key in (
                    "polar_inertia_kg_m2", "contact_speed_deg_s", "equivalent_stop_stiffness_nm_rad",
                    "drive_torque_into_stop_nm", "peak_stop_torque_nm_undamped_model",
                    "peak_stop_compression_deg", "nominal_root_bending_stress_mpa",
                )
            },
        })

    residual = max(abs(row["energy_balance_residual_j"]) for row in rows)
    compression_flags = {
        variant["tag"]: {
            f"greater_than_{threshold:g}_deg": sum(
                row["peak_stop_compression_deg"] > threshold
                for row in rows if row["variant"] == variant["tag"]
            )
            for threshold in COMPRESSION_REVIEW_THRESHOLDS_DEG
        }
        for variant in variants
    }
    checks = {
        "input_register_exists_and_marks_real_system_inputs_unspecified": INPUT_REGISTER.is_file()
        and all(item["status"] == "NOT_SPECIFIED" for item in json.loads(INPUT_REGISTER.read_text())["required_inputs"]),
        "all_three_cad_candidates_have_passed_independent_geometry_validation": len(variants) == 3
        and all(item["validation_all_checks_passed"] for item in variants),
        "all_768_variant_and_load_sensitivity_cases_are_present": len(rows) == 768,
        "all_energy_balance_residuals_are_within_numerical_tolerance": residual <= 1e-10,
        "all_outputs_are_finite_and_nonnegative": all(
            math.isfinite(value) and value >= 0.0
            for row in rows for key, value in row.items()
            if key not in {"variant", "energy_balance_residual_j"}
        ) and all(math.isfinite(row["energy_balance_residual_j"]) for row in rows),
        "larger_dog_sections_reduce_nominal_root_bending_for_every_scenario": all(
            next(row for row in rows if row["variant"] == "4x2-baseline" and all(row[key] == case[key] for key in (
                "polar_inertia_kg_m2", "contact_speed_deg_s", "equivalent_stop_stiffness_nm_rad", "drive_torque_into_stop_nm")))
            ["nominal_root_bending_stress_mpa"]
            > next(row for row in rows if row["variant"] == "6x3" and all(row[key] == case[key] for key in (
                "polar_inertia_kg_m2", "contact_speed_deg_s", "equivalent_stop_stiffness_nm_rad", "drive_torque_into_stop_nm")))
            ["nominal_root_bending_stress_mpa"]
            > next(row for row in rows if row["variant"] == "8x4" and all(row[key] == case[key] for key in (
                "polar_inertia_kg_m2", "contact_speed_deg_s", "equivalent_stop_stiffness_nm_rad", "drive_torque_into_stop_nm")))
            ["nominal_root_bending_stress_mpa"]
            for case in rows if case["variant"] == "4x2-baseline"
        ),
    }
    result = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_stop_impact_energy_v1",
        "status": "UNDAMPED_FIRST_PEAK_ENERGY_SENSITIVITY_COMPLETE_NOT_RATED",
        "input_register": str(INPUT_REGISTER.relative_to(ROOT)),
        "variants": [
            {"variant": item["tag"], "flag_width_mm": item["width_mm"], "flag_thickness_mm": item["thickness_mm"],
             "scene_sha256": item["scene_sha256"], "validation_status": item["validation_status"]}
            for item in variants
        ],
        "scenario_axes": {
            "polar_inertia_kg_m2": list(POLAR_INERTIAS_KG_M2),
            "contact_speed_deg_s": list(CONTACT_SPEEDS_DEG_S),
            "equivalent_stop_stiffness_nm_rad": list(STOP_STIFFNESSES_NM_RAD),
            "drive_torque_into_stop_nm": list(DRIVE_TORQUES_NM),
            "unique_load_scenarios": len(axis_cases),
            "candidate_variants": len(variants),
            "total_variant_cases": len(rows),
            "all_axes_are_hypothetical": True,
        },
        "model": {
            "type": "single_degree_of_freedom undamped linear torsional spring; first peak compression only",
            "initial_conditions": "positive yaw speed at first contact, zero initial spring compression, constant nonnegative actuator torque directed into stop until first peak",
            "kinetic_energy": "E_k = 0.5 * I_yaw * omega_contact^2",
            "peak_energy_balance": "0.5 * k_theta * delta_theta^2 = E_k + T_drive * delta_theta",
            "peak_stop_torque": "T_peak = T_drive + sqrt(T_drive^2 + k_theta * I_yaw * omega_contact^2)",
            "peak_compression": "delta_theta = T_peak / k_theta",
            "first_peak_time": "t_peak = (pi - atan2(omega_contact, T_drive / sqrt(k_theta * I_yaw))) / sqrt(k_theta / I_yaw), for the stated undamped initial-value problem",
            "tangential_contact_force": "F_peak = T_peak / stop_radius",
            "dog_root_bending": "sigma_nom = (F_peak * 8.2 mm) / (thickness * width^2 / 6)",
            "stress_areas": "same nominal root, stop-face and boss-base projected areas as the prior static screen",
            "assumptions": [
                "Equivalent inertia, stiffness and torque are referred to the yaw output/stop axis.",
                "One stop/dog pair carries the entire peak yaw-axis reaction; no load sharing is assumed.",
                "The actuator torque remains constant and acts into the stop during compression.",
                "The stop is a linear torsional spring with no damping; no plasticity, gap/tolerance impact history or restitution is modeled.",
                "Calculated dog stresses and face pressures remain nominal projected-area proxies, not local contact stresses.",
            ],
        },
        "summary_by_variant": by_variant,
        "large_compression_sensitivity_flags": {
            "review_thresholds_deg_not_acceptance_limits": list(COMPRESSION_REVIEW_THRESHOLDS_DEG),
            "cases_above_threshold_by_variant": compression_flags,
            "interpretation": "A high predicted compression is a prompt to verify the effective stiffness, damping and load path; it is not a claim that the physical robot will twist by this angle.",
        },
        "results": rows,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "maximum_absolute_energy_balance_residual_j": residual,
        "limitations": [
            "All inertia, contact speed, equivalent stiffness and drive torque axes are illustrative numerical scenarios, not measured or specified robot properties.",
            "This single-degree-of-freedom linear undamped first-peak model is not transient contact FEA, a validated impact simulation or a guaranteed upper bound on real peak loads.",
            "Damping, friction, backlash, nonlinear contact, local compliance, yielding, rebound, brake timing, control latency and structural wave propagation are excluded.",
            "Effective stiffness must represent the dog, boss, bridge, spindle, bearings and attachments in series; it is not a material property and cannot be selected without the real load path.",
            "No material allowables, stress concentration factors, safety factors, fatigue life or impact-capacity pass/fail are calculated.",
            "The 0..90 degree travel remains an inherited packaging scenario, not an operating requirement.",
            "No CAD candidate is selected; structural release, loaded yaw motion, vehicle lifting and manufacturing release are not authorized.",
        ],
        "authorizations": {
            "parametric_undamped_energy_sensitivity_calculated": all(checks.values()),
            "real_yaw_inertia_known": False,
            "real_contact_speed_known": False,
            "real_output_drive_torque_known": False,
            "real_stop_stiffness_known": False,
            "damping_and_rebound_verified": False,
            "peak_impact_capacity_verified": False,
            "material_allowables_selected": False,
            "design_candidate_selected": False,
            "structural_design_approved": False,
            "loaded_yaw_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    CSV.parent.mkdir(parents=True, exist_ok=True)
    with CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["variant", *rows[0].keys() - {"variant"}], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({
        "status": result["status"],
        "checks": checks,
        "scenario_count": len(axis_cases),
        "variant_case_count": len(rows),
        "max_energy_balance_residual_j": residual,
        "summary_by_variant": by_variant,
        "report": str(OUTPUT),
        "csv": str(CSV),
    }, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f"Yaw-stop impact-energy screen failed: {checks}")


if __name__ == "__main__":
    main()
