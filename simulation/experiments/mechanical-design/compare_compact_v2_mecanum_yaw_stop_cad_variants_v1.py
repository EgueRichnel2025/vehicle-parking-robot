#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare validated yaw-stop CAD sections using the existing static screen.

This combines geometry-validation evidence with the same explicitly
hypothetical torque cases used by the prior nominal sensitivity study. It is
not a material rating, FEA, impact analysis or design selection.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCREEN_PATH = ROOT / "simulation/experiments/mechanical-design/screen_compact_v2_mecanum_yaw_stop_torque_sensitivity_v1.py"
VARIANTS = (
    {"tag": "4x2-baseline", "width_mm": 4.0, "thickness_mm": 2.0,
     "build": "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1.json",
     "validation": "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_study_v1_validation.json"},
    {"tag": "6x3", "width_mm": 6.0, "thickness_mm": 3.0,
     "build": "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1.json",
     "validation": "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_6x3_study_v1_validation.json"},
    {"tag": "8x4", "width_mm": 8.0, "thickness_mm": 4.0,
     "build": "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1.json",
     "validation": "cad/reports/robot/compact_v2_mecanum_yaw_positive_stops_variant_8x4_study_v1_validation.json"},
)
TORQUE_CASES_NM = (1.0, 2.0, 5.0, 10.0, 15.0, 20.0)
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_cad_variant_comparison_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_cad_variant_comparison_v1.csv"


def load_screen():
    spec = importlib.util.spec_from_file_location("compact_v2_yaw_stop_torque_screen", SCREEN_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load static screen: {SCREEN_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_evidence() -> list[dict]:
    evidence = []
    for variant in VARIANTS:
        build_path, validation_path = ROOT / variant["build"], ROOT / variant["validation"]
        if not build_path.is_file() or not validation_path.is_file():
            raise FileNotFoundError(f"Missing build/validation evidence for {variant['tag']}")
        build = json.loads(build_path.read_text(encoding="utf-8"))
        validation = json.loads(validation_path.read_text(encoding="utf-8"))
        arch = build["stop_architecture"]
        expected_geometry = (variant["width_mm"], variant["thickness_mm"])
        actual_geometry = (float(arch["flag_width_mm"]), float(arch["flag_thickness_mm"]))
        if actual_geometry != expected_geometry:
            raise RuntimeError(f"CAD section mismatch for {variant['tag']}: {actual_geometry}")
        if validation.get("all_checks_passed") is not True:
            raise RuntimeError(f"Independent geometry validation is not green for {variant['tag']}")
        if validation.get("scene_sha256") != build.get("output_scene_sha256"):
            raise RuntimeError(f"Scene/build evidence hash mismatch for {variant['tag']}")
        if validation.get("module_count") != 8 or validation.get("modified_bridge_count") != 8 or validation.get("modified_spindle_count") != 8:
            raise RuntimeError(f"Unexpected module evidence for {variant['tag']}")
        if not all(validation.get("checks", {}).values()):
            raise RuntimeError(f"One or more geometry checks are false for {variant['tag']}")
        evidence.append({"config": variant, "build": build, "validation": validation})
    return evidence


def main() -> None:
    screen = load_screen()
    evidence = load_evidence()
    stop_radius = float(evidence[0]["build"]["stop_architecture"]["stop_radius_mm"])
    expected_boss = evidence[0]["build"]["stop_architecture"]["fixed_stop_boss_dimensions_mm"]
    if any(item["build"]["stop_architecture"]["fixed_stop_boss_dimensions_mm"] != expected_boss for item in evidence):
        raise RuntimeError("Fixed stop boss geometry differs across candidates; common-area comparison is invalid.")

    baseline_rows: dict[float, dict] = {}
    rows = []
    geometry_rows = []
    for item in evidence:
        config, build, validation = item["config"], item["build"], item["validation"]
        width, thickness = config["width_mm"], config["thickness_mm"]
        dog_prism_volume = (float(build["stop_architecture"]["flag_radial_extent_mm"][1])
                            - float(build["stop_architecture"]["flag_radial_extent_mm"][0])) * width * thickness
        geometry_rows.append({
            "variant": config["tag"],
            "flag_width_mm": width,
            "flag_thickness_mm": thickness,
            "dog_nominal_prism_volume_mm3_not_net_added_volume": dog_prism_volume,
            "dog_prism_volume_ratio_to_4x2": dog_prism_volume / 91.2,
            "stop_tangential_offset_mm": float(build["stop_architecture"].get("stop_tangential_offset_mm", 6.25)),
            "minimum_stop_gap_mm": validation["stop_sweep"]["minimum_positive_aabb_gap_mm"],
            "permitted_motion_exact_collision_count": validation["stop_sweep"]["exact_collision_count"],
            "start_first_contact_overtravel_deg": validation["overtravel_verification"]["representative_first_contact_start_overtravel_deg"],
            "end_first_contact_overtravel_deg": validation["overtravel_verification"]["representative_first_contact_end_overtravel_deg"],
            "start_stop_modules_blocked": sum(bool(row["matching_start_stop_blocks"]) for row in validation["overtravel_verification"]["per_module"]),
            "end_stop_modules_blocked": sum(bool(row["matching_end_stop_blocks"]) for row in validation["overtravel_verification"]["per_module"]),
            "minimum_drive_proxy_gap_mm": validation["dynamic_clearance"]["minimum_drive_aabb_gap_mm"],
            "minimum_underbody_proxy_gap_mm": validation["dynamic_clearance"]["minimum_underbody_aabb_gap_mm"],
            "validation_status": validation["status"],
            "scene_sha256": build["output_scene_sha256"],
        })

    for torque in TORQUE_CASES_NM:
        baseline = screen.screen_case(torque, 4.0, 2.0, stop_radius)
        baseline_rows[torque] = baseline
        for item in evidence:
            config = item["config"]
            case = screen.screen_case(torque, config["width_mm"], config["thickness_mm"], stop_radius)
            baseline_stress = baseline["nominal_root_bending_stress_mpa"]
            case_stress = case["nominal_root_bending_stress_mpa"]
            row = {
                "variant": config["tag"],
                "torque_scenario_nm": torque,
                "flag_width_mm": config["width_mm"],
                "flag_thickness_mm": config["thickness_mm"],
                "tangential_stop_force_n": case["tangential_stop_force_n"],
                "nominal_root_bending_stress_mpa": case_stress,
                "root_bending_stress_reduction_vs_4x2_percent": (1.0 - case_stress / baseline_stress) * 100.0,
                "nominal_root_average_shear_mpa": case["nominal_root_average_shear_mpa"],
                "average_stop_face_pressure_mpa": case["average_stop_face_pressure_mpa"],
                "average_boss_base_shear_mpa": case["average_boss_base_shear_mpa"],
                "model_scope": "nominal static rectangular-section sensitivity only; not FEA or impact rating",
            }
            rows.append(row)

    by_torque = []
    for torque in TORQUE_CASES_NM:
        subset = {row["variant"]: row for row in rows if math.isclose(row["torque_scenario_nm"], torque)}
        by_torque.append({
            "torque_scenario_nm": torque,
            "root_bending_stress_mpa": {tag: subset[tag]["nominal_root_bending_stress_mpa"] for tag in subset},
            "root_bending_reduction_percent_vs_4x2": {tag: subset[tag]["root_bending_stress_reduction_vs_4x2_percent"] for tag in subset},
        })

    checks = {
        "baseline_and_both_variants_have_green_independent_geometry_validation": len(evidence) == 3 and all(item["validation"]["all_checks_passed"] for item in evidence),
        "all_three_candidates_use_the_same_stop_radius_and_boss_geometry": len({tuple(item["build"]["stop_architecture"]["fixed_stop_boss_dimensions_mm"]) for item in evidence}) == 1
        and len({float(item["build"]["stop_architecture"]["stop_radius_mm"]) for item in evidence}) == 1,
        "all_three_variants_have_eighteen_nominal_static_cases": len(rows) == 18,
        "all_calculated_values_are_finite_and_nonnegative": all(
            math.isfinite(float(value)) and float(value) >= 0.0
            for row in rows for key, value in row.items()
            if key not in {"variant", "model_scope"}
        ),
        "section_enlargement_reduces_nominal_root_bending_stress_at_all_torque_cases": all(
            subset["4x2-baseline"]["nominal_root_bending_stress_mpa"]
            > subset["6x3"]["nominal_root_bending_stress_mpa"]
            > subset["8x4"]["nominal_root_bending_stress_mpa"]
            for torque in TORQUE_CASES_NM
            for subset in [{tag: next(row for row in rows if row["variant"] == tag and math.isclose(row["torque_scenario_nm"], torque))
                            for tag in ("4x2-baseline", "6x3", "8x4")}]
        ),
        "all_validated_variants_preserve_sampled_motion_and_hard_stop_contact": all(
            item["validation"]["stop_sweep"]["frame_count"] == 181
            and item["validation"]["stop_sweep"]["exact_collision_count"] == 0
            and len(item["validation"]["overtravel_verification"]["per_module"]) == 8
            and all(row["matching_start_stop_blocks"] and row["matching_end_stop_blocks"]
                    for row in item["validation"]["overtravel_verification"]["per_module"])
            for item in evidence
        ),
    }
    result = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_stop_cad_variant_comparison_v1",
        "status": "THREE_YAW_STOP_GEOMETRY_CANDIDATES_VALIDATED_STATIC_SENSITIVITY_COMPARED_NOT_SELECTED",
        "variants": geometry_rows,
        "torque_sensitivity": {
            "hypothetical_torque_cases_nm": list(TORQUE_CASES_NM),
            "nominal_section_model": "F=T/r; M=F*(13.0-4.8 mm); Z=t*w^2/6; sigma=M/Z",
            "results": rows,
            "summary_by_torque": by_torque,
        },
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "The 0..90 degree yaw span is inherited from the saved source animation and remains a packaging scenario, not an approved operating range.",
            "Clearance checks use integer animation frames and selected AABB proxy envelopes; they do not prove continuous-time collision freedom or complete OEM surface clearance.",
            "The stop-pad analysis proves geometric engagement at 1 degree prohibited overtravel only; it does not establish impact force, peak contact stress, impact energy or stopping capacity.",
            "The static dog calculation is a nominal rectangular-cantilever sensitivity screen. It excludes stress concentration, three-dimensional contact, material behaviour, fasteners, fatigue, deformation and safety factors; it is not FEA.",
            "Dog prism volume is a standalone rectangular geometry proxy, not net added CAD volume or mass; it excludes collar overlap and material density.",
            "No yaw torque, inertia, angular speed, material allowable, operating temperature, safety factor or manufacturing tolerance has been specified.",
            "No variant is selected. No structural release, loaded movement, vehicle lifting or manufacturing release is authorized.",
        ],
        "authorizations": {
            "baseline_geometry_independently_validated": True,
            "6x3_geometry_independently_validated": True,
            "8x4_geometry_independently_validated": True,
            "nominal_static_sensitivity_compared": all(checks.values()),
            "design_torque_selected": False,
            "variant_selected": False,
            "impact_load_capacity_verified": False,
            "material_allowable_selected": False,
            "fatigue_life_verified": False,
            "structural_design_approved": False,
            "loaded_motion_authorized": False,
            "vehicle_lifting_authorized": False,
            "manufacturing_release_authorized": False,
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    CSV.parent.mkdir(parents=True, exist_ok=True)
    with CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"status": result["status"], "checks": checks, "variants": geometry_rows,
                      "summary_by_torque": by_torque, "report": str(OUTPUT), "csv": str(CSV)}, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f"Yaw-stop CAD variant comparison failed: {checks}")


if __name__ == "__main__":
    main()
