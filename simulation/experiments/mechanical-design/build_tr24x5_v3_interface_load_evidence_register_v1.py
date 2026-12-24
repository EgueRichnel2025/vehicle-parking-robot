#!/usr/bin/env python3
"""Build a provenance-first load-evidence register for V3 plate interfaces.

This inventories existing analytical evidence without promoting beam reactions
or subsystem loads into complete six-component interface wrenches.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
INPUTS = {
    "assembly": ROOT / "cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json",
    "joint_template": ROOT / "simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json",
    "cross_shaft_v3": ROOT / "simulation/results/tr24x5_reduced_cross_shaft_v1/tr24x5_reduced_cross_shaft_v1.json",
    "bearing_screen_v3": ROOT / "simulation/results/tr24x5_bearing_load_screen_v3/tr24x5_bearing_load_screen_v3.json",
    "portal_reactions_v3": ROOT / "simulation/results/tr24x5_support_reaction_envelope_v3/tr24x5_support_reaction_envelope_v3.json",
    "load_action_audit": ROOT / "simulation/results/tr24x5_load_action_register_v1/tr24x5_load_action_register_audit_v1.json",
    "motor_sizing": ROOT / "simulation/results/motor_gearbox_design_load_sizing_v1.json",
}
DEFAULT_OUTPUT = ROOT / "simulation/results/tr24x5_v3_interface_load_evidence_register_v1/tr24x5_v3_interface_load_evidence_register_v1.json"


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Required evidence file is missing: {path.relative_to(ROOT)}")
    return json.loads(path.read_text(encoding="utf-8"))


def close_list(a: list[float], b: list[float], tol: float = 0.01) -> bool:
    return len(a) == len(b) and all(abs(float(x) - float(y)) <= tol for x, y in zip(a, b))


def null_wrench() -> dict[str, Any]:
    return {
        "reference_point": "bearing_foot_centre_or_standoff_joint_centre; not yet an approved load transfer reference",
        "force_N": {"Fx": None, "Fy": None, "Fz": None},
        "moment_Nm": {"Mx": None, "My": None, "Mz": None},
        "status": "NOT_ESTABLISHED",
    }


def build_register() -> dict[str, Any]:
    assembly = read_json(INPUTS["assembly"])
    joint_template = read_json(INPUTS["joint_template"])
    cross = read_json(INPUTS["cross_shaft_v3"])
    bearing = read_json(INPUTS["bearing_screen_v3"])
    portal = read_json(INPUTS["portal_reactions_v3"])
    action_audit = read_json(INPUTS["load_action_audit"])
    motor = read_json(INPUTS["motor_sizing"])

    drive = assembly["updated_drive_geometry"]
    cross_geom = cross["V3_geometry"]
    cross_geom_match = (
        abs(cross_geom["crossshaft_length_mm"] - drive["cross_shaft_length_mm"]) <= 0.01
        and close_list(cross_geom["crossshaft_supports_x_mm"], drive["cross_shaft_support_stations_x_mm"])
        and close_list(cross_geom["gear_stations_x_mm"], drive["cross_shaft_gear_stations_x_mm"])
    )
    legacy_geom = bearing["geometry"]
    screw_geom_match = (
        close_list(legacy_geom["screw_support_centres_y_mm"], drive["fixed_7204_pair_centres_y_mm"] + [drive["distal_NU204_centre_y_mm"]])
        and abs(legacy_geom["screw_gear_station_y_mm"] - drive["gear_plane_y_mm"]) <= 0.01
    )
    motor_geom_match = (
        close_list(legacy_geom["motor_input_support_centres_y_mm"], drive["input_shaft_bearing_centres_y_mm"])
        and abs(legacy_geom["motor_input_shaft_length_mm"] - drive["input_shaft_envelope_length_mm"]) <= 0.01
        and close_list(legacy_geom["motor_input_shaft_y_bounds_mm"], drive["input_shaft_envelope_y_bounds_mm"])
    )
    cross_legacy_length_match = abs(legacy_geom["cross_shaft_physical_length_mm"] - drive["cross_shaft_length_mm"]) <= 0.01

    cross_cases: list[dict[str, Any]] = []
    for case in cross["load_cases"]:
        support_records = []
        for station in cross_geom["crossshaft_supports_x_mm"]:
            key = str(float(station))
            support_records.append({
                "station_x_module_mm": station,
                "source_signed_reaction_planes_N": {
                    "gear_plane_unresolved_axis": case["reactions"]["gear_plane_N"][key],
                    "shaft_self_weight_plane_unresolved_axis": case["reactions"]["weight_plane_N"][key],
                },
                "source_combined_radial_resultant_N": case["reactions"]["combined_radial_N"][key],
                "six_component_wrench": None,
                "why_not_a_wrench": "The gear plane is not tied to a resolved module XYZ direction, the beam model supplies support reactions rather than a housing/foot contact model, and no complete moment vector is reported.",
            })
        cross_cases.append({
            "case_id": case["case_id"],
            "case_name": case["case_name"],
            "classification": (
                "UNCALIBRATED_SIMULATION_SENSITIVITY_NOT_DESIGN_CASE"
                if "damping002" in case["case_id"]
                else "PRELIMINARY_ANALYTICAL_OR_SIMULATION_LOAD_ENVELOPE"
            ),
            "per_screw_output_torque_Nm": case["per_screw_output_torque_Nm"],
            "crossshaft_branch_torque_Nm": case["crossshaft_branch_torque_Nm"],
            "crossshaft_total_at_central_input_Nm": case["crossshaft_total_at_central_input_Nm"],
            "motor_input_torque_Nm": case["motor_input_torque_Nm"],
            "gear_mesh_transverse_resultants_N": {
                "left_right_lateral_pair": case["gear_loads"]["left_right_lateral_transverse_resultant_N"],
                "central_input_mesh": case["gear_loads"]["central_input_transverse_resultant_N"],
            },
            "support_reactions": support_records,
            "central_7204_pair_axial_thrust_bracket_N": case["axial_thrust_cases_for_central_7204_pair"],
            "central_7204_pair_external_radial_resultant_N": case["reactions"]["central_7204_pair_external_Fr_N"],
            "concurrency_with_other_subsystems": "NOT_ESTABLISHED",
            "load_combination_authorized": False,
            "interface_wrench_population_authorized": False,
        })

    # Retain the legacy beam screen as traceable evidence, but never silently
    # promote it to the V3 concurrent interface-load set.
    legacy_reactions = bearing["reactions"]
    legacy_reaction_inventory: dict[str, Any] = {}
    for subsystem, subsystem_data in legacy_reactions.items():
        legacy_reaction_inventory[subsystem] = {
            "gear_plane_signed_N_axis_unresolved": subsystem_data["gear_plane_N"],
            "self_weight_plane_signed_N_axis_unresolved": subsystem_data["weight_plane_N"],
            "combined_radial_resultant_N": subsystem_data["combined_radial_N"],
            "aggregate_pair_or_locating_bearing_values": {
                k: v for k, v in subsystem_data.items()
                if k.endswith("_Fr_N") or k.endswith("_Fa_N") or k.endswith("_external_Fr_N") or k.endswith("_axial_Fa_N")
            },
        }

    # Map source evidence only to the correct geometric feet. This is an index
    # to candidate evidence, not a load assignment or fastener design.
    interface_rows: list[dict[str, Any]] = []
    for foot in joint_template["bearing_foot_joints"]:
        iid = foot["interface_id"]
        entry: dict[str, Any] = {
            "interface_id": iid,
            "component": foot["component"],
            "foot_centre_module_xyz_mm": foot["foot_centre_module_xyz_mm"],
            "foot_centre_portal_xyz_mm": foot["foot_centre_portal_xyz_mm"],
            "foot_envelope_dimensions_xyz_mm": foot["foot_envelope_dimensions_xyz_mm"],
            "evidence_links": [],
            "six_component_wrench": null_wrench(),
        }
        if iid.startswith("cross_shaft_") and cross_geom_match:
            if iid == "cross_shaft_left_nu204": stations = [-420.0]
            elif iid == "cross_shaft_central_7204_db_o": stations = [-250.0, -236.0]
            else: stations = [-20.0]
            entry["evidence_links"].append({
                "source": str(INPUTS["cross_shaft_v3"].relative_to(ROOT)),
                "source_subsystem": "cross_shaft",
                "source_station_x_module_mm": stations,
                "evidence_status": "V3_GEOMETRY_MATCHED_PRELIMINARY_BEAM_REACTIONS_ONLY",
                "note": "Raw signed plane reactions are retained per bearing station in each case; the paired central 7204 reactions are not collapsed into a foot wrench.",
            })
        elif iid.startswith("screw_"):
            entry["evidence_links"].append({
                "source": str(INPUTS["bearing_screen_v3"].relative_to(ROOT)),
                "source_subsystem": "screw",
                "source_station_y_module_mm": [-326.0, -312.0] if "fixed_7204" in iid else [240.0],
                "evidence_status": "GEOMETRY_MATCHED_LEGACY_LOAD_BASIS_UNRECONCILED",
                "note": "V3 screw support stations match, but the source load basis uses a legacy 2.5-module/20-tooth bevel screen and 3.4229 N.m screw torque; it is not reconciled to the current V3 load cases or a left/right concurrent split.",
            })
        elif iid.startswith("motor_input_"):
            entry["evidence_links"].append({
                "source": str(INPUTS["bearing_screen_v3"].relative_to(ROOT)),
                "source_subsystem": "motor_input",
                "source_station_y_module_mm": [-366.0] if "6204" in iid else [-312.0],
                "evidence_status": "GEOMETRY_MATCHED_LEGACY_LOAD_BASIS_UNRECONCILED",
                "note": "Bearing stations and 150 mm shaft envelope match V3, but the source is a legacy subsystem screen and is not a concurrent six-component V3 interface load.",
            })
        entry["raw_source_results_are_not_wrench_components"] = True
        interface_rows.append(entry)

    standoff_rows = []
    for stand in joint_template["module_standoff_joints"]:
        standoff_rows.append({
            "standoff_id": stand["id"],
            "centre_portal_xyz_mm": stand["portal_centre_xyz_mm"],
            "plate_to_standoff_wrench": null_wrench(),
            "standoff_to_portal_frame_wrench": null_wrench(),
            "evidence_status": "NO_INTERFACE_LOAD_EVIDENCE_OR_CONNECTION_DEFINITION",
        })

    portal_support_positions = portal["geometry"]["support_positions_xyz_mm"]
    standoff_positions = [x["portal_centre_xyz_mm"] for x in joint_template["module_standoff_joints"]]
    portal_case_example = portal["cases"][0]

    return {
        "schema": "tr24x5_v3_interface_load_evidence_register_v1",
        "status": "EVIDENCE_INVENTORY_COMPLETE_CONCURRENT_SIX_COMPONENT_WRENCHES_NOT_AVAILABLE",
        "purpose": "Trace existing subsystem load evidence and geometry applicability before preparing concurrent interface wrenches for the V3 module foundation plate FEA.",
        "units": {"length": "mm", "force": "N", "moment": "N.m", "torque": "N.m"},
        "wrench_convention": {
            "reference_frame": "TR24x5 V3 mechanical module XYZ; right-handed convention required for future load transfer",
            "force_vector_order": ["Fx", "Fy", "Fz"],
            "moment_vector_order": ["Mx", "My", "Mz"],
            "moment_reference": "Each physical interface centre, after an approved coordinate transform and force-line transfer",
            "source_beam_plane_axes": "UNRESOLVED: source gear-plane and self-weight-plane reaction components are not both identified as module XYZ axes in the result schema",
            "sign_convention": "Source signed values are preserved verbatim. No sign or axis remapping is inferred.",
            "rule": "A scalar radial reaction, bearing equivalent load, shaft torque, or four-support portal reaction is not a six-component interface wrench.",
        },
        "geometry_applicability_audit": {
            "v3_cross_shaft_screen": {
                "source": str(INPUTS["cross_shaft_v3"].relative_to(ROOT)),
                "source_status": cross["status"],
                "geometry_match_to_v3_assembly": cross_geom_match,
                "source_length_mm": cross_geom["crossshaft_length_mm"],
                "v3_length_mm": drive["cross_shaft_length_mm"],
                "source_support_stations_x_mm": cross_geom["crossshaft_supports_x_mm"],
                "v3_support_stations_x_mm": drive["cross_shaft_support_stations_x_mm"],
                "reuse_scope": "PRELIMINARY_SIGNED_BEAM_REACTION_EVIDENCE_ONLY",
                "not_reusable_as": ["complete bearing-foot wrench", "housing contact pressure", "bolt/weld load", "approved concurrent load case", "shaft or bearing validation"],
            },
            "legacy_bearing_screen": {
                "source": str(INPUTS["bearing_screen_v3"].relative_to(ROOT)),
                "source_status": bearing["status"],
                "screw_support_geometry_matches_v3": screw_geom_match,
                "motor_input_geometry_matches_v3": motor_geom_match,
                "cross_shaft_geometry_matches_v3": cross_legacy_length_match,
                "source_cross_shaft_length_mm": legacy_geom["cross_shaft_physical_length_mm"],
                "v3_cross_shaft_length_mm": drive["cross_shaft_length_mm"],
                "cross_shaft_length_difference_mm": round(drive["cross_shaft_length_mm"] - legacy_geom["cross_shaft_physical_length_mm"], 6),
                "load_basis": bearing["load_basis"],
                "reaction_inventory_by_subsystem": legacy_reaction_inventory,
                "reuse_scope": "GEOMETRY_MATCH_FOR_SCREW_AND_MOTOR_INPUT_STATIONS_ONLY; LEGACY LOAD BASIS UNRECONCILED",
                "cross_shaft_reuse": "EXCLUDED_GEOMETRY_SPAN_MISMATCH_AND_LEGACY_LOAD_BASIS",
                "not_reusable_as": ["current V3 concurrent loads", "six-component wrench", "fastener design load", "FEA load case"],
            },
        },
        "candidate_cross_shaft_load_cases": {
            "source": str(INPUTS["cross_shaft_v3"].relative_to(ROOT)),
            "case_count": len(cross_cases),
            "cases": cross_cases,
            "case_concurrency": "Cases are alternatives/sensitivities in one subsystem screen. They have not been combined with screw, motor, reducer, portal, or standoff reactions.",
        },
        "other_load_evidence": {
            "portal_frame_support_reactions": {
                "source": str(INPUTS["portal_reactions_v3"].relative_to(ROOT)),
                "source_status": portal["status"],
                "case_count": portal["case_count"],
                "support_positions_xyz_mm": portal_support_positions,
                "module_standoff_positions_portal_xyz_mm": standoff_positions,
                "support_positions_match_module_standoffs": any(
                    close_list(pos, standoff) for pos in portal_support_positions.values() for standoff in standoff_positions
                ),
                "sample_case_id": portal_case_example["case_id"],
                "payload_reference_N": portal_case_example["payload_reference_N"],
                "use_restriction": "These are frame-to-floor support reactions at a different physical boundary. They are not module bearing-foot or module-plate standoff loads and must not be copied into the plate FEA.",
            },
            "load_action_governance": {
                "source": str(INPUTS["load_action_audit"].relative_to(ROOT)),
                "intake_status": action_audit["intake_status"],
                "definition_readiness": action_audit["definition_readiness"],
                "total_missing_items": action_audit["total_missing_items"],
                "load_combinations_generated": action_audit["load_combinations_generated"],
                "connection_dimensioning_authorized": action_audit["connection_dimensioning_authorized"],
                "local_fea_authorized": action_audit["local_fea_authorized"],
            },
            "motor_and_reducer_basis": {
                "source": str(INPUTS["motor_sizing"].relative_to(ROOT)),
                "source_status": motor["status"],
                "legacy_reduction_ratio": motor["load_only_design_case"]["reduction_ratio"],
                "v3_overall_motor_to_screw_ratio": drive["overall_motor_to_screw_ratio"],
                "legacy_transmission_efficiency_assumption": motor["load_only_design_case"]["transmission_efficiency_assumption"],
                "known_model_discrepancies": motor["model_discrepancies_to_close"],
                "use_restriction": "Motor sizing is a preliminary power/torque screen; it is not a reducer or motor mounting wrench at the foundation plate.",
            },
        },
        "bearing_foot_interface_inventory": interface_rows,
        "standoff_interface_inventory": standoff_rows,
        "completion_gate": {
            "bearing_foot_count": len(interface_rows),
            "standoff_count": len(standoff_rows),
            "bearing_foot_six_component_wrenches_available": False,
            "standoff_six_component_wrenches_available": False,
            "concurrent_load_cases_established": False,
            "coordinate_axes_and_signs_resolved_for_all_sources": False,
            "load_action_register_complete": action_audit["definition_readiness"] == "COMPLETE",
            "load_combinations_authorized": action_audit["combination_authorization"],
            "connection_dimensioning_authorized": False,
            "local_plate_fea_authorized": False,
            "decision": "DO_NOT_POPULATE_FEA_WITH_SYNTHETIC_OR_MIXED_SOURCE_LOADS",
        },
        "limitations": [
            "The cross-shaft V3 screen is an idealized beam and torsion screen. It has V3 shaft dimensions but does not define rolling-bearing stiffness, contact, preload, housing compliance, or foot attachment reactions.",
            "The gear-plane direction, actual bevel contact orientation, rotation hand, and complete signed three-dimensional mesh-force vectors remain unresolved.",
            "The central cross-shaft 7204 pair has two distinct support stations on one common mounting foot; their forces and the associated force-line couple cannot be collapsed into a foot wrench from the available output.",
            "Screw and motor-input bearing reaction screens match selected support geometry, but retain a legacy load basis and are not concurrent with the current V3 cross-shaft cases.",
            "Shaft torque is an internal transmission action and is not automatically a moment applied to a bearing foot.",
            "Portal support reactions are at the frame-to-floor boundary, not at the module plate/standoff interfaces.",
            "No material, fastener/weld topology, contact definition, stiffness, preload, load factor, or approved operating load has been inferred.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = build_register()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": result["status"],
        "output": str(args.output),
        "cross_shaft_geometry_match": result["geometry_applicability_audit"]["v3_cross_shaft_screen"]["geometry_match_to_v3_assembly"],
        "legacy_cross_shaft_geometry_match": result["geometry_applicability_audit"]["legacy_bearing_screen"]["cross_shaft_geometry_matches_v3"],
        "bearing_feet": result["completion_gate"]["bearing_foot_count"],
        "standoffs": result["completion_gate"]["standoff_count"],
        "fea_authorized": result["completion_gate"]["local_plate_fea_authorized"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
