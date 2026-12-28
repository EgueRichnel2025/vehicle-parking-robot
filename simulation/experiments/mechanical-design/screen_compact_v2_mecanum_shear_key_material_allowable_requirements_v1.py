#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Convert idealized Mecanum key demands into material-allowable requirement sensitivities."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEMAND_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_shear_key_load_demand_v1.json"
KEY_BUILD_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1.json"
KEY_VALIDATION_REPORT = ROOT / "simulation/results/compact_v2_mecanum_integral_positive_shear_key_candidate_v1_validation.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_shear_key_material_allowable_requirements_v1.json"

COMPARISON_FACTORS = (1.5, 2.0, 3.0)


def main() -> None:
    demand = json.loads(DEMAND_REPORT.read_text(encoding="utf-8"))
    geometry_report = json.loads(KEY_BUILD_REPORT.read_text(encoding="utf-8"))
    validation = json.loads(KEY_VALIDATION_REPORT.read_text(encoding="utf-8"))
    if validation.get("status") != "INDEPENDENT_REOPEN_VALIDATION_PASSED_INTEGRAL_POSITIVE_SHEAR_KEY_V1_GEOMETRY_ONLY":
        raise RuntimeError("Independent key geometry validation is not passed")
    if demand.get("status") != "PARAMETRIC_POSITIVE_KEY_LOAD_DEMAND_ONLY_NOT_STRENGTH":
        raise RuntimeError("The source key load-demand report is not in its expected state")

    section = demand["geometry_and_idealized_sections"]
    bearing_area = float(section["nominal_flank_bearing_area_mm2"])
    root_shear_area = float(section["nominal_root_shear_area_mm2"])
    root_modulus = float(section["rectangular_root_section_modulus_mm3"])
    load_offset = float(section["load_resultant_offset_from_root_mm"])

    cases = []
    for torque_case in demand["scenarios"]:
        torque_case_rows = []
        for row in torque_case["assumed_key_engagement_cases"]:
            force = float(row["tangential_force_per_key_n"])
            flank_pressure = force / bearing_area
            root_shear = force / root_shear_area
            root_moment = force * load_offset
            root_bending = root_moment / root_modulus
            root_von_mises = (root_bending**2 + 3.0 * root_shear**2) ** 0.5
            requirements = []
            for factor in COMPARISON_FACTORS:
                requirements.append({
                    "comparison_factor": factor,
                    "minimum_yield_strength_for_idealized_root_von_mises_mpa": factor * root_von_mises,
                    "minimum_mean_flank_bearing_allowable_mpa": factor * flank_pressure,
                    "minimum_root_shear_allowable_mpa": factor * root_shear,
                    "interpretation": "Thresholds for the simplified nominal stresses only. They are not code allowables or certification limits.",
                })
            torque_case_rows.append({
                "keys_assumed_engaged": int(row["keys_assumed_engaged"]),
                "tangential_force_per_key_n": force,
                "average_flank_pressure_mpa": flank_pressure,
                "average_root_direct_shear_mpa": root_shear,
                "simple_root_bending_proxy_mpa": root_bending,
                "idealized_root_von_mises_mpa": root_von_mises,
                "allowable_requirement_sensitivity": requirements,
            })
        cases.append({
            "torque_multiplier": torque_case["torque_multiplier"],
            "applied_torque_nm": torque_case["applied_wheel_output_torque_nm"],
            "engagement_cases": torque_case_rows,
        })

    max_thresholds = {}
    for factor in COMPARISON_FACTORS:
        flat = [req for case in cases for engagement in case["engagement_cases"] for req in engagement["allowable_requirement_sensitivity"] if req["comparison_factor"] == factor]
        max_thresholds[str(factor)] = {
            "max_idealized_root_yield_strength_requirement_mpa": max(r["minimum_yield_strength_for_idealized_root_von_mises_mpa"] for r in flat),
            "max_mean_flank_bearing_allowable_requirement_mpa": max(r["minimum_mean_flank_bearing_allowable_mpa"] for r in flat),
            "max_root_shear_allowable_requirement_mpa": max(r["minimum_root_shear_allowable_mpa"] for r in flat),
        }

    output = {
        "audit": "compact_v2_mecanum_shear_key_material_allowable_requirements_v1",
        "status": "MATERIAL_ALLOWABLE_REQUIREMENT_SENSITIVITY_ONLY_NO_MATERIAL_SELECTION",
        "sources": {
            "key_load_demand": str(DEMAND_REPORT.relative_to(ROOT)),
            "key_geometry": str(KEY_BUILD_REPORT.relative_to(ROOT)),
            "independent_geometry_validation": str(KEY_VALIDATION_REPORT.relative_to(ROOT)),
        },
        "material_inventory": {
            "candidate_scene": geometry_report["output_scene"],
            "monoblock_object_study_status": "PACKAGING_AND_TOPOLOGY_SCREEN_ONLY_NOT_STRUCTURAL",
            "monoblock_physical_component": False,
            "monoblock_material_slot_label": "MECANUM | external spider reinforcement | concept proxy",
            "side_plate_object_study_status": "PACKAGING_STUDY_ONLY_NOT_RELEASED",
            "side_plate_physical_component": False,
            "side_plate_material_slot_label": "MECANUM | Side plate | alloy proxy",
            "material_specification_attached": False,
            "alloy_or_grade_identified": False,
            "temper_or_heat_treatment_identified": False,
            "certified_mechanical_properties_present": False,
            "interpretation": "Blender material names and display colours are visual labels only. They do not identify a physical alloy or its mechanical properties.",
        },
        "load_basis": {
            "nominal_mission_peak_wheel_output_torque_nm": demand["baseline"]["nominal_mission_peak_wheel_output_torque_nm"],
            "torque_limit_configured": demand["baseline"]["wheel_output_torque_limit_configured"],
            "torque_limit_interpretation": "No configured drive limit or validated upper-bound wheel torque exists; the 1.0x/1.5x/2.0x cases are screening scenarios only.",
        },
        "geometry_and_stress_model": {
            "key_radial_length_mm": geometry_report["geometry"]["key_radial_length_mm"],
            "key_tangential_width_mm": geometry_report["geometry"]["key_tangential_width_mm"],
            "key_projection_mm": geometry_report["geometry"]["key_projection_into_side_plate_mm"],
            "side_plate_residual_floor_mm": geometry_report["geometry"]["side_plate_residual_floor_mm"],
            "flank_bearing_area_mm2": bearing_area,
            "root_shear_area_mm2": root_shear_area,
            "root_section_modulus_mm3": root_modulus,
            "force_resultant_offset_mm": load_offset,
            "root_von_mises_formula": "sqrt(sigma_bending^2 + 3*tau_average^2)",
            "flank_pressure_formula": "F_key / (key_radial_length * key_projection)",
            "root_shear_formula": "F_key / (key_radial_length * key_tangential_width)",
        },
        "comparison_factors": {
            "values": list(COMPARISON_FACTORS),
            "status": "analyst-selected sensitivity axes only; no design factor or standard has been adopted",
        },
        "cases": cases,
        "maximum_requirements_across_all_screening_cases": max_thresholds,
        "limitations": [
            "The key load share is idealized for 1, 2, 4 or 9 equally engaged keys; real engagement depends on fit clearance, tolerance and deformation.",
            "Root von Mises stress is based on a simplified rectangular cantilever section and average direct shear; fillets, notches, local 3D stress concentrations and contact nonlinearity are omitted.",
            "Flank pressure is an average projected pressure over the full nominal flank; actual pressure may be highly nonuniform.",
            "The plate's 1.8 mm residual floor is not evaluated as an out-of-plane bending or fatigue feature in this in-plane torque screen.",
            "The material labels in the CAD are visual proxies; no alloy, temper, process, certificate, yield value, fatigue curve or bearing allowable is available.",
            "The nominal traction torque is not a verified upper bound and the drivetrain has no configured torque limit.",
            "No material capacity, factor of safety, fatigue life, joint strength, structural release, manufacturing release or loaded operation is authorized.",
        ],
        "authorizations": {
            "material_inventory_status_verified": True,
            "nominal_stress_demand_recalculated": True,
            "allowable_requirement_sensitivity_completed": True,
            "material_selected": False,
            "material_capacity_validated": False,
            "fatigue_validated": False,
            "joint_strength_validated": False,
            "structural_release": False,
            "manufacturing_release": False,
            "loaded_operation_authorized": False,
        },
    }
    OUTPUT.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    for factor, values in max_thresholds.items():
        print(f"comparison factor {factor}: root yield threshold={values['max_idealized_root_yield_strength_requirement_mpa']:.2f} MPa; mean flank bearing threshold={values['max_mean_flank_bearing_allowable_requirement_mpa']:.2f} MPa; root shear threshold={values['max_root_shear_allowable_requirement_mpa']:.2f} MPa")


if __name__ == "__main__":
    main()
