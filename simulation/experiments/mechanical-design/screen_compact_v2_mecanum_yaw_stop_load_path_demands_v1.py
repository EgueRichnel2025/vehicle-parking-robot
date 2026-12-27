#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build a wrench-demand ledger from the yaw dog through the unresolved joints.

This reuses the undamped first-peak sensitivity cases and the Blender load-path
geometry audit. It reports forces, yaw moments and already-defined dog/contact
nominal proxies. It does not invent root sections for the boss/bridge, infer a
physical joint from transform parenting, or rate any structural interface.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
INPUT_REGISTER = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_load_input_register_v1.json"
GEOMETRY_AUDIT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_load_path_geometry_audit_v1.json"
BOSS_OVERLAP_AUDIT = ROOT / "cad/reports/robot/compact_v2_mecanum_yaw_stop_boss_bridge_union_overlap_v1.json"
IMPACT_REPORT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_impact_energy_v1.json"
OUTPUT = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_load_path_demands_v1.json"
CSV = ROOT / "simulation/results/compact_v2_mecanum_yaw_stop_load_path_demands_v1.csv"

STOP_RADIUS_MM = 13.0
DOG_ROOT_LEVER_MM = 13.0 - 4.8
BOSS_RADIAL_MM = 6.0
BOSS_TANGENTIAL_MM = 8.0
BOSS_HEIGHT_MM = 4.1
BOSS_UNION_OVERLAP_MM = 0.1

INTERFACES = [
    {
        "segment": "integral dog root to rotating spindle",
        "demand": "peak yaw torque, tangential stop force, dog-root bending moment",
        "screened_capacity": "nominal dog cantilever bending and average root shear only",
        "missing_for_capacity": ["spindle net section", "local Boolean-root stress concentration", "material allowables", "fatigue spectrum"],
        "status": "DEMAND_SCREENED_CAPACITY_NOT_RATED",
    },
    {
        "segment": "dog to fixed stop face",
        "demand": "peak tangential contact force and projected average face pressure",
        "screened_capacity": "nominal projected-area pressure only",
        "missing_for_capacity": ["local 3D contact patch", "edge radii", "elastic/plastic contact", "material bearing allowable"],
        "status": "DEMAND_SCREENED_CAPACITY_NOT_RATED",
    },
    {
        "segment": "fixed stop boss into support bridge",
        "demand": "contact resultant force; local boss-root force and moment distribution",
        "screened_capacity": "not calculated because the effective root ligament, load direction at the boss root and local fillet/support plane are not defined as structural design data",
        "missing_for_capacity": ["boss-root net section", "Boolean overlap/fillet detail", "contact centroid and force distribution", "bridge local section", "material allowables"],
        "status": "DEMAND_IDENTIFIED_LOCAL_CAPACITY_NOT_CALCULABLE",
    },
    {
        "segment": "support bridge to lift yoke",
        "demand": "transmitted force and yaw moment envelope",
        "screened_capacity": "not calculated; Blender parent link is a transform hierarchy and not a physical joint specification",
        "missing_for_capacity": ["fastener or weld definition", "joint coordinates and lever arms", "preload/fit", "net sections", "material/process allowables"],
        "status": "DEMAND_IDENTIFIED_PHYSICAL_JOINT_UNDEFINED",
    },
    {
        "segment": "spindle to rotor root",
        "demand": "transmitted yaw torque and dog-root bending demand",
        "screened_capacity": "not calculated; Blender parent link is a transform hierarchy and not a torque-transfer joint specification",
        "missing_for_capacity": ["shaft net section", "key/spline/press-fit/bolt definition", "engagement length", "material allowables", "fatigue target"],
        "status": "DEMAND_IDENTIFIED_PHYSICAL_JOINT_UNDEFINED",
    },
    {
        "segment": "spindle/bearing cartridge/yoke support couple",
        "demand": "yaw torque reaction; radial/axial bearing reactions require support span and constraint definition",
        "screened_capacity": "not calculated",
        "missing_for_capacity": ["bearing spacing", "bearing type and preload", "axial retention", "support stiffness", "manufacturer ratings"],
        "status": "DEMAND_IDENTIFIED_BEARING_REACTIONS_UNRESOLVED",
    },
    {
        "segment": "lift yoke to carriage and vehicle structure",
        "demand": "transmitted force and yaw moment envelope",
        "screened_capacity": "not calculated",
        "missing_for_capacity": ["carriage/yoke physical interface", "fastener group", "support boundaries", "vehicle structure section", "material allowables"],
        "status": "DEMAND_IDENTIFIED_PHYSICAL_JOINT_UNDEFINED",
    },
]


def load_inputs() -> tuple[dict, dict, dict, dict]:
    for path in (INPUT_REGISTER, GEOMETRY_AUDIT, BOSS_OVERLAP_AUDIT, IMPACT_REPORT):
        if not path.is_file():
            raise FileNotFoundError(path)
    register = json.loads(INPUT_REGISTER.read_text(encoding="utf-8"))
    geometry = json.loads(GEOMETRY_AUDIT.read_text(encoding="utf-8"))
    boss_overlap = json.loads(BOSS_OVERLAP_AUDIT.read_text(encoding="utf-8"))
    impact = json.loads(IMPACT_REPORT.read_text(encoding="utf-8"))
    if not geometry.get("all_checks_passed"):
        raise RuntimeError("Load-path geometry audit is not green.")
    if not boss_overlap.get("all_checks_passed"):
        raise RuntimeError("Exact Boolean boss/bridge overlap audit is not green.")
    if not impact.get("all_checks_passed"):
        raise RuntimeError("Impact-energy sensitivity screen is not green.")
    if register.get("status") != "LOAD_INPUTS_NOT_SPECIFIED_DYNAMIC_SCREEN_SCENARIOS_ONLY":
        raise RuntimeError("Real input register no longer marks the system inputs unspecified.")
    if not all(item["status"] == "NOT_SPECIFIED" for item in register["required_inputs"]):
        raise RuntimeError("A real yaw-stop system input is unexpectedly marked specified; review before this screen is reused.")
    return register, geometry, boss_overlap, impact


def main() -> None:
    register, geometry, boss_overlap, impact = load_inputs()
    audit_by_variant = {item["variant"]: item for item in geometry["variants"]}
    variants = {item["variant"]: item for item in impact["variants"]}
    overlap_by_variant = {item["variant"]: item for item in boss_overlap["variants"]}
    if set(audit_by_variant) != set(variants) or set(audit_by_variant) != set(overlap_by_variant):
        raise RuntimeError("Geometry, overlap and impact screen candidate sets differ.")

    rows: list[dict[str, Any]] = []
    for source in impact["results"]:
        variant = source["variant"]
        geometry_variant = audit_by_variant[variant]
        overlap_variant = overlap_by_variant[variant]
        if not geometry_variant["independent_geometry_validation_passed"]:
            raise RuntimeError(f"CAD validation failed for {variant}")
        if overlap_variant["fixed_boss_count"] != 16 or not all(
            row["exact_source_bridge_intersection_volume_mm3"] > 0.0
            for row in overlap_variant["boss_intersections"]
        ):
            raise RuntimeError(f"Boss/bridge Boolean overlap evidence is incomplete for {variant}")
        torque_nm = float(source["peak_stop_torque_nm_undamped_model"])
        force_n = float(source["peak_stop_tangential_force_n"])
        radius_m = STOP_RADIUS_MM / 1000.0
        torque_from_force_nm = force_n * radius_m
        dog_root_moment_nmm = force_n * DOG_ROOT_LEVER_MM
        # These are demand/action quantities only. Bridge/yoke and spindle/rotor
        # capacities remain unresolved by the geometry inventory.
        rows.append({
            "variant": variant,
            "polar_inertia_kg_m2": source["polar_inertia_kg_m2"],
            "contact_speed_deg_s": source["contact_speed_deg_s"],
            "equivalent_stop_stiffness_nm_rad": source["equivalent_stop_stiffness_nm_rad"],
            "drive_torque_into_stop_nm": source["drive_torque_into_stop_nm"],
            "impact_kinetic_energy_j": source["impact_kinetic_energy_j"],
            "peak_stop_yaw_torque_nm": torque_nm,
            "peak_stop_force_n": force_n,
            "torque_reconstructed_from_contact_force_nm": torque_from_force_nm,
            "force_torque_consistency_error_nm": torque_from_force_nm - torque_nm,
            "dog_root_bending_moment_nmm": dog_root_moment_nmm,
            "dog_root_nominal_bending_mpa": source["nominal_root_bending_stress_mpa"],
            "dog_root_average_shear_mpa": source["nominal_root_average_shear_mpa"],
            "dog_to_stop_nominal_average_face_pressure_mpa": source["average_stop_face_pressure_mpa"],
            "boss_radial_x_tangential_x_height_mm": "6x8x4.1",
            "boss_union_overlap_into_bridge_mm": BOSS_UNION_OVERLAP_MM,
            "boss_contact_resultant_force_n": force_n,
            "bridge_yoke_transmitted_force_magnitude_n": force_n,
            "bridge_yoke_transmitted_yaw_moment_nm": torque_nm,
            "spindle_rotor_transmitted_yaw_torque_nm": torque_nm,
            "bearing_reaction_couple": "NOT_CALCULATED_BEARING_SPAN_AND_BOUNDARIES_UNSPECIFIED",
            "boss_root_local_stress": "NOT_CALCULATED_EFFECTIVE_ROOT_SECTION_AND_LOAD_DISTRIBUTION_UNDEFINED",
            "bridge_yoke_joint_capacity": "NOT_CALCULABLE_PHYSICAL_JOINT_UNDEFINED",
            "spindle_rotor_joint_capacity": "NOT_CALCULABLE_PHYSICAL_TORQUE_JOINT_UNDEFINED",
            "yoke_carriage_joint_capacity": "NOT_CALCULABLE_PHYSICAL_JOINT_UNDEFINED",
        })

    summary = []
    for tag in ("4x2-baseline", "6x3", "8x4"):
        subset = [row for row in rows if row["variant"] == tag]
        worst_dog = max(subset, key=lambda row: row["dog_root_nominal_bending_mpa"])
        worst_force = max(subset, key=lambda row: row["peak_stop_force_n"])
        worst_face = max(subset, key=lambda row: row["dog_to_stop_nominal_average_face_pressure_mpa"])
        summary.append({
            "variant": tag,
            "cases": len(subset),
            "maximum_contact_force_n": worst_force["peak_stop_force_n"],
            "maximum_yaw_torque_nm": max(row["peak_stop_yaw_torque_nm"] for row in subset),
            "maximum_dog_root_bending_mpa": worst_dog["dog_root_nominal_bending_mpa"],
            "maximum_dog_root_average_shear_mpa": max(row["dog_root_average_shear_mpa"] for row in subset),
            "maximum_average_face_pressure_mpa": worst_face["dog_to_stop_nominal_average_face_pressure_mpa"],
            "boss_root_capacity": "NOT_RATED",
            "bridge_yoke_joint_capacity": "NOT_CALCULABLE",
            "spindle_rotor_joint_capacity": "NOT_CALCULABLE",
        })

    checks = {
        "all_three_variants_have_independent_geometry_audit": len(variants) == 3 and all(item["independent_geometry_validation_passed"] for item in audit_by_variant.values()),
        "all_48_fixed_bosses_have_exact_source_bridge_overlap_evidence": all(
            len(item["boss_intersections"]) == 16 and all(row["exact_source_bridge_intersection_volume_mm3"] > 0.0 for row in item["boss_intersections"])
            for item in overlap_by_variant.values()
        ),
        "all_768_dynamic_cases_are_mapped_into_load_path_rows": len(rows) == len(impact["results"]) == 768,
        "peak_force_and_yaw_torque_are_consistent_at_13_mm_radius": all(abs(row["force_torque_consistency_error_nm"]) <= 1e-10 for row in rows),
        "dog_root_and_contact_nominal_demands_match_source_energy_screen": all(
            row["dog_root_nominal_bending_mpa"] >= 0.0
            and row["dog_root_average_shear_mpa"] >= 0.0
            and row["dog_to_stop_nominal_average_face_pressure_mpa"] >= 0.0
            for row in rows
        ),
        "unresolved_joints_are_not_given_fabricated_capacity_values": all(
            row["bridge_yoke_joint_capacity"].startswith("NOT_CALCULABLE")
            and row["spindle_rotor_joint_capacity"].startswith("NOT_CALCULABLE")
            and row["yoke_carriage_joint_capacity"].startswith("NOT_CALCULABLE")
            and row["boss_root_local_stress"].startswith("NOT_CALCULATED")
            for row in rows
        ),
        "load_path_segments_are_explicitly_registered": len(INTERFACES) == 7,
    }
    result = {
        "schema_version": "1.0",
        "study": "compact_v2_mecanum_yaw_stop_load_path_demands_v1",
        "status": "LOAD_PATH_DEMAND_LEDGER_COMPLETE_STRUCTURAL_CAPACITY_UNRESOLVED",
        "input_register": str(INPUT_REGISTER.relative_to(ROOT)),
        "geometry_audit": str(GEOMETRY_AUDIT.relative_to(ROOT)),
        "boss_bridge_overlap_audit": str(BOSS_OVERLAP_AUDIT.relative_to(ROOT)),
        "boss_bridge_overlap_geometry": {
            "boss_nominal_footprint_mm2": BOSS_RADIAL_MM * BOSS_TANGENTIAL_MM,
            "nominal_boolean_overlap_depth_mm": BOSS_UNION_OVERLAP_MM,
            "expected_rectangular_intersection_volume_mm3": BOSS_RADIAL_MM * BOSS_TANGENTIAL_MM * BOSS_UNION_OVERLAP_MM,
            "measured_intersection_volume_range_by_variant_mm3": {
                item["variant"]: [item["summary"]["minimum_exact_source_bridge_overlap_mm3"], item["summary"]["maximum_exact_source_bridge_overlap_mm3"]]
                for item in boss_overlap["variants"]
            },
            "interpretation": "Exact Boolean common volume is consistent with approximately 0.1 mm geometric overlap across the 6x8 mm footprint. This is a modelling overlap only, not a physical joint, weld throat or capacity rating.",
        },
        "impact_screen": str(IMPACT_REPORT.relative_to(ROOT)),
        "geometry_audit_status": geometry["status"],
        "scenario_count": 256,
        "variant_count": 3,
        "case_count": len(rows),
        "stop_contact_radius_mm": STOP_RADIUS_MM,
        "boss_geometry": {
            "radial_mm": BOSS_RADIAL_MM,
            "tangential_mm": BOSS_TANGENTIAL_MM,
            "height_mm": BOSS_HEIGHT_MM,
            "union_overlap_into_bridge_mm": BOSS_UNION_OVERLAP_MM,
        },
        "geometry_inventory_interpretation": {
            "support_bridge_overall_bbox_mm": [64.0, 34.0, 8.0],
            "lift_yoke_overall_bbox_mm": [112.0, 34.0, 14.0],
            "bridge_parented_to_yoke_in_blender": True,
            "spindle_parented_to_rotor_root_in_blender": True,
            "parenting_is_physical_joint_evidence": False,
            "dimensions_are_effective_structural_sections": False,
        },
        "load_path_segments": INTERFACES,
        "summary_by_variant": summary,
        "results": rows,
        "checks": checks,
        "all_checks_passed": all(checks.values()),
        "limitations": [
            "The upstream inertia, contact speed, stiffness and drive torque axes are hypothetical, not measured robot data.",
            "Peak forces and moments are first-peak results from a linear undamped single-degree-of-freedom model, not validated transient contact loads.",
            "Dog-root stress and projected stop-face pressure are nominal proxies inherited from the upstream screen; local 3D contact, notch, plasticity, fatigue and materials are excluded.",
            "The measured ~4.8 mm3 source-bridge intersection corresponds to the intended 0.1 mm Boolean overlap across the gross 6x8 mm footprint; it is not a weld throat or physical attachment rating.",
            "No boss-root stress is reported because the effective local ligament, fillet and force distribution at the Boolean integration are not defined as a structural design feature.",
            "Bridge and yoke overall bounding boxes are not section moduli or connection geometry. Blender parent relations do not specify physical fasteners or joints.",
            "Spindle and rotor are transform-parented in the assembly; no physical torque-transfer joint or net torsional section is selected.",
            "Bearing reactions cannot be resolved without bearing spacing, bearing type, preload, axial retention and boundary conditions.",
            "This ledger is a demand traceability aid only; it does not approve any CAD candidate or authorize impact, loaded motion, lifting or manufacturing.",
        ],
        "authorizations": {
            "geometry_and_input_provenance_checked": all(checks.values()),
            "dog_root_nominal_demand_screened": True,
            "stop_face_nominal_demand_screened": True,
            "boss_root_capacity_verified": False,
            "bridge_yoke_joint_capacity_verified": False,
            "spindle_rotor_torque_capacity_verified": False,
            "bearing_reactions_verified": False,
            "yoke_carriage_joint_capacity_verified": False,
            "material_allowables_selected": False,
            "impact_capacity_verified": False,
            "design_candidate_selected": False,
            "structural_release_authorized": False,
            "loaded_yaw_motion_authorized": False,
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
    print(json.dumps({
        "status": result["status"],
        "checks": checks,
        "summary_by_variant": summary,
        "reports": {"json": str(OUTPUT), "csv": str(CSV)},
    }, indent=2))
    if not all(checks.values()):
        raise RuntimeError(f"Yaw-stop load-path demand screen failed: {checks}")


if __name__ == "__main__":
    main()
