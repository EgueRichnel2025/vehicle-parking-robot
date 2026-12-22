#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail-closed, topology- and process-aware preflight for local joint FEA."""
from __future__ import annotations
import argparse, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
DEFAULT_INPUT=ROOT/"simulation/inputs/mechanical-design/tr24x5_connection_definition_template_v1.json"
DEFAULT_OUTPUT=ROOT/"simulation/results/tr24x5_connection_local_fea_readiness_v1/tr24x5_connection_local_fea_readiness_v1.json"
STATIC_REQUIRED={
 "material":["specification_and_grade","certificate_or_source","young_modulus_mpa","poisson_ratio","yield_strength_mpa","ultimate_strength_mpa"],
 "member_profiles.crosshead":["section_type","outer_width_mm","outer_height_mm","wall_thickness_mm","corner_radius_mm","orientation","product_standard"],
 "member_profiles.columns":["section_type","outer_width_mm","outer_height_mm","wall_thickness_mm","corner_radius_mm","orientation","product_standard"],
 "member_profiles.base_members":["section_type","outer_width_mm","outer_height_mm","wall_thickness_mm","corner_radius_mm","orientation","product_standard"],
 "top_joint":["selected_topology","connection_process","assembly_geometry_reference"],
 "base_column_joint":["selected_topology","connection_process","assembly_geometry_reference"],
 "floor_support":["selected_topology","plate_geometry_reference","plate_length_mm","plate_width_mm","plate_thickness_mm","anchor_product_and_grade","anchor_diameter_mm","anchor_embedment_mm","anchor_coordinates_mm","edge_distances_mm","concrete_specification","concrete_compressive_strength_mpa","slab_thickness_mm","reinforcement_drawing_reference","grout_or_bearing_detail"],
 "load_cases":["source_register_and_case_ids","physical_interface_force_vectors_N","physical_interface_moment_vectors_Nmm","load_combinations_and_factors","sign_convention_and_coordinate_system"],
 "analysis_definition":["solver_and_version","model_type_shell_or_solid","element_type_and_order","contact_definition","friction_coefficient_and_source","weld_or_bolt_representation","boundary_conditions_reference","mesh_size_global_mm","mesh_refinement_levels_mm","convergence_acceptance_criteria","geometric_and_material_nonlinearity"],
 "fabrication_and_quality":["fabrication_process_and_capabilities","welding_procedure_reference","inspection_and_acceptance_standard","manufacturing_tolerances","corrosion_protection"],
}
TOPOLOGY_FIELDS={
 "top_joint":{"external_side_plates":"plate_thickness_mm","paired_external_gussets":"gusset_thickness_mm","internal_diaphragms":"diaphragm_thickness_mm"},
 "base_column_joint":{"paired_base_gussets":"gusset_thickness_mm","seat_saddle":"seat_thickness_mm","internal_base_diaphragms":"diaphragm_thickness_mm"},
}
PROCESS_FIELDS={
 "welded":["weld_specification_and_size"],
 "bolted":["bolt_specification_and_grade","bolt_coordinates_mm","bolt_preload_and_hole_type"],
 "hybrid":["weld_specification_and_size","bolt_specification_and_grade","bolt_coordinates_mm","bolt_preload_and_hole_type"],
}
FLOOR_TOPOLOGY_FIELDS={"outboard_anchor_wings":[],"enlarged_baseplate":[],"shear_key_assisted":["shear_key_geometry_reference","shear_key_dimensions_mm"]}

def is_missing(value):
    return value is None or value=="" or value==[] or value=={}

def _get_group(data,path):
    node=data
    for part in path.split("."):
        node=node.get(part,{}) if isinstance(node,dict) else {}
    return node if isinstance(node,dict) else {}

def audit(data:dict)->dict:
    missing=[]
    for group,fields in STATIC_REQUIRED.items():
        node=_get_group(data,group)
        for field in fields:
            if is_missing(node.get(field)): missing.append(f"{group}.{field}")
    # The required reinforcement package depends on the chosen topology.
    for group, choices in TOPOLOGY_FIELDS.items():
        node=_get_group(data,group); topology=node.get("selected_topology")
        if topology not in choices:
            if not is_missing(topology): missing.append(f"{group}.selected_topology_allowed_value")
            else: missing.append(f"{group}.selected_topology_allowed_value")
        else:
            field=choices[topology]
            if is_missing(node.get(field)): missing.append(f"{group}.{field}")
        process=node.get("connection_process")
        if process not in PROCESS_FIELDS:
            missing.append(f"{group}.connection_process_allowed_value")
        else:
            for field in PROCESS_FIELDS[process]:
                if is_missing(node.get(field)): missing.append(f"{group}.{field}")
    floor=_get_group(data,"floor_support"); topology=floor.get("selected_topology")
    if topology not in FLOOR_TOPOLOGY_FIELDS:
        missing.append("floor_support.selected_topology_allowed_value")
    else:
        for field in FLOOR_TOPOLOGY_FIELDS[topology]:
            if is_missing(floor.get(field)): missing.append(f"floor_support.{field}")
    missing=sorted(set(missing))
    return {
      "case":"tr24x5_connection_local_fea_readiness_v1",
      "status":"READY_FOR_INDEPENDENT_MODEL_REVIEW" if not missing else "BLOCKED_MISSING_ENGINEERING_INPUTS",
      "solver_execution_performed":False,
      "static_required_field_count":sum(map(len,STATIC_REQUIRED.values())),
      "missing_field_count":len(missing),
      "missing_fields":missing,
      "conditional_rules":"Topology determines which plate/gusset/diaphragm thickness is required; welded, bolted and hybrid processes require the corresponding joining details only.",
      "warning":"A complete input file is only eligible for independent model-formulation review. It is not proof of convergence, strength, code compliance, fabrication adequacy or load approval.",
      "decision":"LOCAL_FEA_MUST_NOT_START" if missing else "REVIEW_MODEL_FORMULATION_AND_BOUNDARY_CONDITIONS_BEFORE_SOLVER_RUN",
    }

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--input",type=Path,default=DEFAULT_INPUT); parser.add_argument("--output",type=Path,default=DEFAULT_OUTPUT); args=parser.parse_args()
    result=audit(json.loads(args.input.read_text(encoding="utf-8"))); args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8"); print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=="__main__": main()
