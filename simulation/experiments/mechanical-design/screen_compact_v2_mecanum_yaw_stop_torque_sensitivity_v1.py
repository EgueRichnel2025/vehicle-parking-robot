#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric static torque sensitivity of the Compact V2 positive yaw-stop dog.

This intentionally does not infer a rated torque, impact energy or material
allowable. It screens nominal cantilever-root bending, average root shear and
average stop-face pressure for explicit hypothetical torque cases and geometry
variants. It is not FEA or an impact/contact solution.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUILD_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json"
VALIDATION_REPORT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.csv"

TORQUE_CASES_NM = (1.0, 2.0, 5.0, 10.0, 15.0, 20.0)
FLAG_WIDTHS_MM = (4.0, 6.0, 8.0)
FLAG_THICKNESSES_MM = (2.0, 3.0, 4.0)
STOP_OVERLAP_RADIAL_MM = 6.0
STOP_BOSS_RADIAL_MM = 6.0
STOP_BOSS_HEIGHT_MM = 4.1
ROOT_LEVER_MM = 13.0 - 4.8


def load_inputs() -> tuple[dict, dict]:
    for path in (BUILD_REPORT, VALIDATION_REPORT):
        if not path.is_file():
            raise FileNotFoundError(path)
    build = json.loads(BUILD_REPORT.read_text(encoding="utf-8"))
    validation = json.loads(VALIDATION_REPORT.read_text(encoding="utf-8"))
    if validation.get("status") != "POSITIVE_YAW_STOPS_PASS_SAVED_SCENE_GEOMETRY_SCREEN_STUDY_ONLY":
        raise RuntimeError("Positive yaw-stop geometry validation is not green.")
    if not validation.get("all_checks_passed"):
        raise RuntimeError("Positive yaw-stop geometry checks did not all pass.")
    architecture = build["stop_architecture"]
    if architecture.get("modules") != 8 or architecture.get("total_fixed_stop_bosses") != 16:
        raise RuntimeError("Unexpected positive yaw-stop source architecture.")
    return build, validation


def screen_case(torque_nm: float, width_mm: float, thickness_mm: float, stop_radius_mm: float) -> dict:
    if min(torque_nm, width_mm, thickness_mm, stop_radius_mm) <= 0.0:
        raise ValueError("All torque, geometry and lever parameters must be positive.")

    tangential_force_n = torque_nm * 1000.0 / stop_radius_mm
    root_section_modulus_mm3 = thickness_mm * width_mm**2 / 6.0
    root_bending_moment_nmm = tangential_force_n * ROOT_LEVER_MM
    nominal_root_bending_mpa = root_bending_moment_nmm / root_section_modulus_mm3
    nominal_root_average_shear_mpa = tangential_force_n / (width_mm * thickness_mm)

    flag_contact_area_mm2 = STOP_OVERLAP_RADIAL_MM * thickness_mm
    boss_contact_area_mm2 = STOP_BOSS_RADIAL_MM * STOP_BOSS_HEIGHT_MM
    nominal_contact_area_mm2 = min(flag_contact_area_mm2, boss_contact_area_mm2)
    average_stop_face_pressure_mpa = tangential_force_n / nominal_contact_area_mm2
    average_boss_base_shear_mpa = tangential_force_n / boss_contact_area_mm2

    return {
        "torque_scenario_nm": torque_nm,
        "flag_width_mm": width_mm,
        "flag_thickness_mm": thickness_mm,
        "stop_radius_mm": stop_radius_mm,
        "root_lever_mm": ROOT_LEVER_MM,
        "tangential_stop_force_n": tangential_force_n,
        "root_bending_moment_nmm": root_bending_moment_nmm,
        "root_section_modulus_mm3": root_section_modulus_mm3,
        "nominal_root_bending_stress_mpa": nominal_root_bending_mpa,
        "nominal_root_average_shear_mpa": nominal_root_average_shear_mpa,
        "flag_to_stop_radial_contact_overlap_mm": STOP_OVERLAP_RADIAL_MM,
        "flag_contact_area_mm2": flag_contact_area_mm2,
        "boss_contact_area_mm2": boss_contact_area_mm2,
        "assumed_average_contact_area_mm2": nominal_contact_area_mm2,
        "average_stop_face_pressure_mpa": average_stop_face_pressure_mpa,
        "average_boss_base_shear_mpa": average_boss_base_shear_mpa,
    }


def main() -> None:
    build, validation = load_inputs()
    stop_arch = build["stop_architecture"]
    stop_radius = float(stop_arch["stop_radius_mm"])
    baseline_width = float(stop_arch["flag_width_mm"])
    baseline_thickness = float(stop_arch["flag_thickness_mm"])

    rows = [
        screen_case(torque, width, thickness, stop_radius)
        for torque in TORQUE_CASES_NM
        for width in FLAG_WIDTHS_MM
        for thickness in FLAG_THICKNESSES_MM
    ]
    baseline_rows = [
        row for row in rows
        if math.isclose(row["flag_width_mm"], baseline_width)
        and math.isclose(row["flag_thickness_mm"], baseline_thickness)
    ]
    if len(rows) != len(TORQUE_CASES_NM) * len(FLAG_WIDTHS_MM) * len(FLAG_THICKNESSES_MM):
        raise RuntimeError("Unexpected torque sensitivity row count.")
    if len(baseline_rows) != len(TORQUE_CASES_NM):
        raise RuntimeError("The source CAD baseline geometry is not represented in the sensitivity grid.")

    by_torque = []
    for torque in TORQUE_CASES_NM:
        subset = [row for row in rows if math.isclose(row["torque_scenario_nm"], torque)]
        baseline = next(row for row in subset if row["flag_width_mm"] == baseline_width and row["flag_thickness_mm"] == baseline_thickness)
        by_torque.append({
            "torque_scenario_nm": torque,
            "baseline_nominal_root_bending_stress_mpa": baseline["nominal_root_bending_stress_mpa"],
            "baseline_nominal_root_average_shear_mpa": baseline["nominal_root_average_shear_mpa"],
            "baseline_average_stop_face_pressure_mpa": baseline["average_stop_face_pressure_mpa"],
            "min_root_bending_stress_mpa_over_variants": min(r["nominal_root_bending_stress_mpa"] for r in subset),
            "max_root_bending_stress_mpa_over_variants": max(r["nominal_root_bending_stress_mpa"] for r in subset),
        })

    checks = {
        "input_build_and_validation_reports_exist": BUILD_REPORT.is_file() and VALIDATION_REPORT.is_file(),
        "input_stop_geometry_validation_passes": validation.get("all_checks_passed") is True,
        "baseline_geometry_matches_saved_stop_builder": math.isclose(baseline_width, 4.0) and math.isclose(baseline_thickness, 2.0),
        "all_54_torque_and_geometry_cases_screened": len(rows) == 54,
        "all_screened_forces_and_stresses_are_finite_and_nonnegative": all(
            math.isfinite(value) and value >= 0.0
            for row in rows
            for key, value in row.items()
            if key not in {"torque_scenario_nm", "flag_width_mm", "flag_thickness_mm", "stop_radius_mm", "root_lever_mm"}
        ),
        "higher_torque_increases_baseline_nominal_stress": all(
            a["baseline_nominal_root_bending_stress_mpa"] < b["baseline_nominal_root_bending_stress_mpa"]
            for a, b in zip(by_torque, by_torque[1:])
        ),
        "larger_flag_width_reduces_nominal_bending_stress_at_fixed_thickness": all(
            screen_case(10.0, 4.0, t, stop_radius)["nominal_root_bending_stress_mpa"]
            > screen_case(10.0, 8.0, t, stop_radius)["nominal_root_bending_stress_mpa"]
            for t in FLAG_THICKNESSES_MM
        ),
        "larger_flag_thickness_reduces_nominal_bending_stress_at_fixed_width": all(
            screen_case(10.0, w, 2.0, stop_radius)["nominal_root_bending_stress_mpa"]
            > screen_case(10.0, w, 4.0, stop_radius)["nominal_root_bending_stress_mpa"]
            for w in FLAG_WIDTHS_MM
        ),
    }

    result = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_stop_torque_sensitivity_v1",
        "status": "STATIC_YAW_STOP_TORQUE_SENSITIVITY_SCREEN_COMPLETE_NOT_RATED",
        "source_build_report": str(BUILD_REPORT.relative_to(ROOT)),
        "source_validation_report": str(VALIDATION_REPORT.relative_to(ROOT)),
        "source_stop_scene_sha256": build["output_scene_sha256"],
        "baseline_geometry": {
            "stop_radius_mm": stop_radius,
            "flag_width_mm": baseline_width,
            "flag_thickness_mm": baseline_thickness,
            "flag_radial_extent_mm": stop_arch["flag_radial_extent_mm"],
            "root_lever_mm": ROOT_LEVER_MM,
            "stop_boss_dimensions_mm": stop_arch["fixed_stop_boss_dimensions_mm"],
        },
        "sensitivity_design": {
            "torque_cases_nm": list(TORQUE_CASES_NM),
            "flag_width_variants_mm": list(FLAG_WIDTHS_MM),
            "flag_thickness_variants_mm": list(FLAG_THICKNESSES_MM),
            "case_count": len(rows),
        },
        "assumptions_and_equations": {
            "tangential_force": "F = T / stop_radius",
            "root_bending_moment": "M = F * radial_root_lever",
            "root_section_modulus": "Z = thickness * width^2 / 6 (rectangular section, in-plane bending about the axial axis)",
            "nominal_root_bending_stress": "sigma = M / Z",
            "nominal_root_average_shear": "tau_avg = F / (width * thickness)",
            "average_stop_face_pressure": "p_avg = F / min(radial_overlap * flag_thickness, boss_radial_face * boss_height)",
            "average_boss_base_shear": "tau_boss_avg = F / (boss_radial_face * boss_height)",
            "radial_root_lever_mm": ROOT_LEVER_MM,
            "assumed_flag_to_stop_radial_overlap_mm": STOP_OVERLAP_RADIAL_MM,
            "boss_radial_face_mm": STOP_BOSS_RADIAL_MM,
            "boss_height_mm": STOP_BOSS_HEIGHT_MM,
        },
        "baseline_by_torque": by_torque,
        "results": rows,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "Torque values are illustrative sensitivity cases, not a measured or specified yaw-drive stall torque or a system design load.",
            "This is a static nominal rectangular-cantilever screen; it is not FEA and does not model notch concentration, local three-dimensional contact, elastic contact redistribution or plasticity.",
            "No angular speed, yaw inertia, impact energy, deceleration, stop stiffness, damping or rebound is provided; peak impact force and stopping energy are not calculated.",
            "No material, yield strength, fatigue allowable, safety factor, wear limit or temperature condition is selected; no pass/fail strength classification is made.",
            "Average stop-face pressure and average boss-base shear use idealized nominal areas; edge contact and local stress concentration are excluded.",
            "Changing width/thickness is an analytical comparison only; the saved CAD scene still uses the 4 x 2 mm dog and modified stop bosses are not regenerated for each variant.",
            "No loaded movement, vehicle lifting, structural release or manufacturing release is authorized.",
        ],
        "authorizations": {
            "static_sensitivity_calculated": all(checks.values()),
            "design_torque_selected": False,
            "impact_load_capacity_verified": False,
            "material_allowable_selected": False,
            "fatigue_life_verified": False,
            "structural_design_approved": False,
            "fea_authorized": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    CSV.parent.mkdir(parents=True, exist_ok=True)
    with CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({
        "status": result["status"],
        "case_count": len(rows),
        "baseline_by_torque": by_torque,
        "checks": checks,
        "report": str(OUTPUT),
        "csv": str(CSV),
    }, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f"Yaw stop torque sensitivity checks failed: {checks}")


if __name__ == "__main__":
    main()
