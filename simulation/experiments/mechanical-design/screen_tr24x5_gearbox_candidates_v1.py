#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen 4:1 planetary gearbox catalogue candidates against TR24x5 model cases."""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "simulation/inputs/mechanical-design/tr24x5_gearbox_candidate_screen_v1.json"
OUT_DIR = ROOT / "simulation/results/tr24x5_gearbox_candidate_screen_v1"
OUT_JSON = OUT_DIR / "tr24x5_gearbox_candidate_screen_v1.json"
OUT_CSV = OUT_DIR / "tr24x5_gearbox_candidate_ratio_screen_v1.csv"


def build() -> dict:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    baseline = data["system_baseline"]
    output_speed = float(baseline["screw_peak_speed_rpm"])
    ratio = float(baseline["overall_reduction_ratio_motor_to_screw"])
    motor_shaft_diameter = float(baseline["motor_shaft_diameter_mm"])
    if output_speed <= 0 or ratio <= 0 or motor_shaft_diameter <= 0:
        raise ValueError("Speed, ratio and motor shaft diameter must be positive.")

    rows: list[dict] = []
    for gearbox in data["gearbox_candidates"]:
        if float(gearbox["ratio"]) != ratio:
            raise ValueError(f"Unexpected gearbox ratio for {gearbox['id']}: expected {ratio}.")
        input_speed = output_speed * float(gearbox["ratio"])
        continuous_input_speed = gearbox.get("continuous_input_speed_rpm")
        nominal_input_speed = gearbox.get("nominal_input_speed_rpm")
        max_input_speed = gearbox.get(
            "maximum_mechanical_input_speed_rpm",
            gearbox.get("maximum_input_speed_rpm"),
        )
        speed_reference = (
            continuous_input_speed
            if continuous_input_speed is not None
            else nominal_input_speed
        )
        if speed_reference is None or max_input_speed is None:
            raise ValueError(f"Missing published input speed limits for {gearbox['id']}.")
        if input_speed <= float(speed_reference):
            speed_status = "WITHIN_PUBLISHED_CONTINUOUS_OR_NOMINAL_INPUT_SPEED"
        elif input_speed <= float(max_input_speed):
            speed_status = "ABOVE_CONTINUOUS_OR_NOMINAL_SPEED_WITHIN_MAXIMUM_ONLY"
        else:
            speed_status = "ABOVE_PUBLISHED_MAXIMUM_INPUT_SPEED"

        clamp_sizes = gearbox.get("input_clamping_system_diameters_mm", [])
        c3_max = gearbox.get("motor_mount_dimension_C3_max_mm")
        if motor_shaft_diameter in [float(v) for v in clamp_sizes]:
            interface_status = "NOMINAL_19MM_CLAMP_OPTION_FLANGE_AND_SHAFT_GEOMETRY_UNVERIFIED"
        elif c3_max is not None and motor_shaft_diameter <= float(c3_max):
            interface_status = "WITHIN_MOTOR_SPECIFIC_C3_MAX_ONLY_DESIGN_TOOL_MATCH_REQUIRED"
        elif clamp_sizes:
            interface_status = "NOMINAL_SHAFT_DIAMETER_MISMATCH_ADAPTER_REQUIRED"
        else:
            interface_status = "MOTOR_MOUNT_INTERFACE_UNRESOLVED"

        continuous_torque = gearbox.get("continuous_output_torque_Nm")
        nominal_torque = gearbox.get("nominal_output_torque_Nm")
        cyclic_torque = gearbox.get("cyclic_output_torque_Nm")
        rated_torque = (
            float(continuous_torque)
            if continuous_torque is not None
            else float(nominal_torque)
            if nominal_torque is not None
            else None
        )
        for case in data["load_cases"]:
            required_pair_torque = float(case["pair_screw_torque_Nm"])
            if rated_torque is None:
                utilisation = None
                margin = None
                torque_status = "NO_COMPARABLE_CATALOGUE_OUTPUT_TORQUE"
            else:
                utilisation = 100.0 * required_pair_torque / rated_torque
                margin = 100.0 * (rated_torque - required_pair_torque) / rated_torque
                if continuous_torque is not None:
                    torque_status = (
                        "BELOW_CONTINUOUS_CATALOG_RATING_MINIMUM_PROXY_ONLY"
                        if required_pair_torque <= rated_torque
                        else "ABOVE_CONTINUOUS_CATALOG_RATING_MINIMUM_PROXY"
                    )
                else:
                    torque_status = "BELOW_NOMINAL_RATING_CONTINUOUS_DUTY_NOT_ESTABLISHED"

            rows.append({
                "gearbox_id": gearbox["id"],
                "manufacturer": gearbox["manufacturer"],
                "model": gearbox["model"],
                "ratio": float(gearbox["ratio"]),
                "stage_count": int(gearbox["stage_count"]),
                "load_case_id": case["id"],
                "case_classification": case["classification"],
                "service_factor_already_included": bool(case["service_factor_already_included"]),
                "screw_output_peak_speed_rpm": output_speed,
                "gearbox_input_peak_speed_rpm": input_speed,
                "published_continuous_input_speed_rpm": continuous_input_speed,
                "published_nominal_input_speed_rpm": nominal_input_speed,
                "published_maximum_input_speed_rpm": float(max_input_speed),
                "speed_status": speed_status,
                "aggregate_pair_screw_torque_minimum_proxy_Nm": required_pair_torque,
                "catalog_continuous_output_torque_Nm": continuous_torque,
                "catalog_cyclic_output_torque_Nm": cyclic_torque,
                "catalog_maximum_output_torque_Nm": gearbox.get("maximum_output_torque_Nm"),
                "catalog_emergency_stop_output_torque_Nm": gearbox.get("emergency_stop_output_torque_Nm"),
                "emergency_stop_torque_permitted_count_catalogue": gearbox.get("emergency_stop_torque_permitted_count_catalogue"),
                "catalog_nominal_output_torque_Nm": nominal_torque,
                "catalog_efficiency_one_stage_percent": gearbox.get("catalog_efficiency_one_stage_percent"),
                "catalog_service_life_h": gearbox.get("catalog_service_life_h"),
                "standard_backlash_arcmin_max": gearbox.get("standard_backlash_arcmin_max"),
                "torsional_stiffness_one_stage_Nm_per_arcmin_range": gearbox.get("torsional_stiffness_one_stage_Nm_per_arcmin_range"),
                "input_inertia_one_stage_kg_cm2_reference_clamp_min": gearbox.get("input_inertia_one_stage_kg_cm2_reference_clamp_min"),
                "input_inertia_one_stage_kg_cm2_reference_clamp_max": gearbox.get("input_inertia_one_stage_kg_cm2_reference_clamp_max"),
                "average_idle_torque_one_stage_Nm_min": gearbox.get("average_idle_torque_one_stage_Nm_min"),
                "average_idle_torque_one_stage_Nm_max": gearbox.get("average_idle_torque_one_stage_Nm_max"),
                "maximum_input_bending_moment_Nm": gearbox.get("maximum_input_bending_moment_Nm"),
                "output_shaft_diameter_h7_mm": gearbox.get("output_shaft_diameter_h7_mm"),
                "output_shaft_key_DIN6885_1": gearbox.get("output_shaft_key_DIN6885_1"),
                "output_centering_diameter_h7_mm": gearbox.get("output_centering_diameter_h7_mm"),
                "housing_diameter_mm": gearbox.get("housing_diameter_mm"),
                "housing_mounting_threads": gearbox.get("housing_mounting_threads"),
                "temperature_range_C": gearbox.get("temperature_range_C"),
                "protection_class": gearbox.get("protection_class"),
                "ratio_input_clamp_code_19mm": gearbox.get("input_clamping_system_code_19mm"),
                "torque_rating_basis": gearbox["torque_rating_basis"],
                "required_to_catalog_rating_percent": utilisation,
                "catalog_rating_margin_percent": margin,
                "torque_status": torque_status,
                "standard_backlash_arcmin_max": gearbox.get("standard_backlash_arcmin_max"),
                "reduced_backlash_P1_arcmin_max": gearbox.get("reduced_backlash_P1_arcmin_max"),
                "mass_kg": float(gearbox["mass_kg"]),
                "motor_shaft_diameter_mm": motor_shaft_diameter,
                "motor_shaft_interface_status": interface_status,
                "flange_compatibility": gearbox["flange_compatibility"],
                "maximum_output_radial_force_N": gearbox.get("maximum_output_radial_force_N"),
                "maximum_output_axial_force_N": gearbox.get("maximum_output_axial_force_N"),
                "maximum_output_tilting_moment_Nm": gearbox.get("maximum_output_tilting_moment_Nm"),
                "maximum_output_radial_load_N_at_center_100rpm": gearbox.get("maximum_output_radial_load_N_at_center_100rpm"),
                "maximum_output_axial_load_N_at_center_100rpm": gearbox.get("maximum_output_axial_load_N_at_center_100rpm"),
            })

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summaries = []
    for gearbox in data["gearbox_candidates"]:
        gearbox_rows = [row for row in rows if row["gearbox_id"] == gearbox["id"]]
        base_case = next(row for row in gearbox_rows if row["load_case_id"] == "mujoco_720kg_sf2")
        damping_case = next(row for row in gearbox_rows if row["load_case_id"] == "mujoco_720kg_damping002_sf2")
        summaries.append({
            "gearbox_id": gearbox["id"],
            "model": gearbox["model"],
            "continuous_output_torque_Nm": gearbox.get("continuous_output_torque_Nm"),
            "nominal_output_torque_Nm": gearbox.get("nominal_output_torque_Nm"),
            "base_720kg_torque_status": base_case["torque_status"],
            "base_720kg_catalog_rating_margin_percent": base_case["catalog_rating_margin_percent"],
            "uncalibrated_damping_torque_status": damping_case["torque_status"],
            "uncalibrated_damping_catalog_rating_margin_percent": damping_case["catalog_rating_margin_percent"],
            "input_speed_status": base_case["speed_status"],
            "motor_shaft_interface_status": base_case["motor_shaft_interface_status"],
            "summary_status": "DOCUMENTARY_CANDIDATE_ONLY_NOT_SELECTED",
        })

    result = {
        "schema": "tr24x5_gearbox_candidate_screen_result_v1",
        "source": str(SOURCE.relative_to(ROOT)),
        "status": "DOCUMENTARY_GEARBOX_CANDIDATE_SCREEN_ONLY_NO_SELECTION",
        "candidate_count": len(data["gearbox_candidates"]),
        "load_case_count": len(data["load_cases"]),
        "screen_row_count": len(rows),
        "overall_reduction_ratio_motor_to_screw": ratio,
        "screw_output_peak_speed_rpm": output_speed,
        "gearbox_input_peak_speed_rpm": output_speed * ratio,
        "candidate_summary": summaries,
        "ratio_screen": rows,
        "decision_gates": data["decision_gates"],
        "limitations": data["limitations"],
        "outputs": {
            "csv": str(OUT_CSV.relative_to(ROOT)),
            "json": str(OUT_JSON.relative_to(ROOT)),
        },
    }
    OUT_JSON.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"{result['status']}: {result['candidate_count']} reducers, "
        f"{result['screen_row_count']} case rows at {ratio:g}:1"
    )
    for item in summaries:
        print(
            item["model"],
            "720kg:", item["base_720kg_torque_status"],
            "margin:", item["base_720kg_catalog_rating_margin_percent"],
            "motor interface:", item["motor_shaft_interface_status"],
        )
    return result


if __name__ == "__main__":
    build()
