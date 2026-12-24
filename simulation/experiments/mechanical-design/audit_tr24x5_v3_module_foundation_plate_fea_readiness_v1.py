#!/usr/bin/env python3
"""Fail-closed readiness audit for the V3 module foundation plate local FEA."""
from __future__ import annotations
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
DEFAULT_INPUT=ROOT/"simulation/inputs/mechanical-design/tr24x5_v3_module_foundation_plate_fea_input_template_v1.json"
DEFAULT_OUTPUT=ROOT/"simulation/results/tr24x5_v3_module_foundation_plate_fea_readiness_v1/tr24x5_v3_module_foundation_plate_fea_readiness_v1.json"
DEFAULT_JOINT_REGISTER=ROOT/"simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"
REQUIRED={
 "material":["specification_and_grade","certificate_or_source","young_modulus_mpa","poisson_ratio","yield_strength_mpa","ultimate_strength_mpa"],
 "connected_components.reducer_mount":["mounting_topology","bolt_or_weld_specification","bolt_coordinates_mm","contact_or_bearing_footprint_mm","load_wrench_file_and_case_ids"],
 "connected_components.screw_bearing_housings":["mounting_topology","fastener_specification_and_coordinates","load_wrench_file_and_case_ids"],
 "connected_components.cross_shaft_supports":["mounting_topology","fastener_specification_and_coordinates","load_wrench_file_and_case_ids"],
 "connected_components.load_cell_and_support_pedestals":["mounting_topology","fastener_specification_and_coordinates","load_wrench_file_and_case_ids"],
 "connected_components.other_attached_components":["complete_mass_and_cg_register","load_wrench_file_and_case_ids"],
 "connected_components.portal_base_frame":["member_section_and_material_register","rail_to_transverse_joint_definition_reference","transverse_to_upright_joint_definition_reference","upper_crosshead_to_upright_joint_definition_reference","base_foot_interface_definition_reference","physical_floor_slab_anchor_and_support_load_path_reference"],
 "support_interface":["four_standoff_contact_geometry_reference","standoff_to_plate_connection","standoff_to_frame_connection","contact_or_bolt_preload_definition","friction_coefficient_and_source","support_stiffness_or_boundary_condition_reference"],
 "load_cases":["governing_load_register_and_case_ids","concurrent_force_and_moment_vectors_at_each_physical_interface","reducer_and_motor_reaction_wrenches","screw_and_bearing_reaction_wrenches","cross_shaft_reaction_wrenches","load_cell_and_actuator_support_wrenches","component_self_weights_and_cg","load_combinations_and_factors","coordinate_system_and_sign_convention"],
 "analysis_definition":["solver_and_version","shell_or_solid_model_and_element_order","contact_and_fastener_representation","boundary_conditions_reference","global_and_local_mesh_sizes_mm","mesh_refinement_levels_mm","convergence_acceptance_criteria","geometric_and_material_nonlinearity","local_notch_and_edge_stress_treatment","fatigue_duty_and_assessment_method"],
 "fabrication_and_quality":["plate_process_and_tolerances","hole_and_cutout_process","weld_procedure_and_inspection","surface_protection"]
}
def missing(v): return v is None or v=="" or v==[] or v=={}
def geometry_summary(register):
 frame=register["portal_base_frame_interfaces"]
 feet=register["bearing_foot_joints"]
 relief_clearances=[f["plate_contact_geometry_reference"]["plate_planform_inclusion_check"]["reducer_relief_planar_clearance_mm"] for f in feet]
 edge_clearances=[value for f in feet for value in f["plate_contact_geometry_reference"]["plate_planform_inclusion_check"]["outer_edge_clearance_xy_mm"].values()]
 foot_overlaps=frame["base_member_to_foot_envelope_interactions"]
 floor=frame["studio_floor_reference"]
 markers=frame["base_frame_anchor_marker_references"]
 return {
  "bearing_foot_count":len(feet),
  "bearing_foot_contact_planes_z_portal_mm":sorted({f["plate_contact_geometry_reference"]["foot_lower_face_z_portal_mm"] for f in feet}),
  "minimum_bearing_foot_to_reducer_relief_planar_clearance_mm":min(relief_clearances),
  "minimum_bearing_foot_to_plate_outer_edge_clearance_mm":min(edge_clearances),
  "base_proxy_member_count":len(frame["members"]),
  "rail_to_transverse_proxy_overlap_count":len(frame["rail_to_transverse_member_interfaces"]),
  "transverse_to_upright_geometric_contact_count":len(frame["transverse_member_to_upright_interfaces"]),
  "upper_crosshead_to_upright_proxy_overlap_count":len(frame["upper_crosshead_to_upright_interfaces"]),
  "upper_crosshead_to_upright_proxy_overlap_dimensions_xyz_mm":[x["proxy_overlap_dimensions_xyz_mm"] for x in frame["upper_crosshead_to_upright_interfaces"]],
  "base_foot_interface_definition_slot_count":len(frame["base_foot_to_frame_interfaces"]),
  "base_foot_proxy_interference_count":len(foot_overlaps),
  "base_foot_proxy_interference_dimensions_xyz_mm":sorted(x["proxy_overlap_dimensions_xyz_mm"] for x in foot_overlaps),
  "base_foot_proxy_interference_member_groups":{group:sum(x["base_member_group"]==group for x in foot_overlaps) for group in sorted({x["base_member_group"] for x in foot_overlaps})},
  "studio_floor_geometry_status":floor["geometry_status"],
  "studio_floor_gap_to_base_foot_proxy_mm":floor["minimum_gap_to_base_foot_envelopes_mm"],
  "anchor_marker_count":len(markers),
  "anchor_markers_embedded_inside_transverse_proxy":all(x["marker_to_member_geometry"]["marker_aabb_contained_by_transverse_proxy"] for x in markers),
  "interpretation":"CAD_PROXY_GEOMETRY_ONLY_NOT_A_PHYSICAL_SUPPORT_OR_ANCHOR_MODEL"
 }
def interface_definition_summary(register):
 frame=register["portal_base_frame_interfaces"]
 feet=register["bearing_foot_joints"]
 standoffs=register["module_standoff_joints"]
 def undefined(items, key="joint_definition"):
  return sum(item.get(key,{}).get("connection_method") is None for item in items)
 standoff_connections=[joint for item in standoffs for joint in (item["plate_to_standoff_joint"],item["standoff_to_portal_frame_joint"])]
 marker_refs=frame["base_frame_anchor_marker_references"]
 return {
  "bearing_foot_to_plate":{"interface_count":len(feet),"connection_method_missing_count":undefined(feet)},
  "standoff_to_plate_and_frame":{"interface_count":len(standoff_connections),"connection_method_missing_count":sum(x.get("connection_method") is None for x in standoff_connections)},
  "longitudinal_to_transverse_base":{"interface_count":len(frame["rail_to_transverse_member_interfaces"]),"connection_method_missing_count":undefined(frame["rail_to_transverse_member_interfaces"])},
  "base_transverse_to_upright":{"interface_count":len(frame["transverse_member_to_upright_interfaces"]),"connection_method_missing_count":undefined(frame["transverse_member_to_upright_interfaces"])},
  "upper_crosshead_to_upright":{"interface_count":len(frame["upper_crosshead_to_upright_interfaces"]),"connection_method_missing_count":undefined(frame["upper_crosshead_to_upright_interfaces"])},
  "base_foot_to_frame":{
   "interface_count":len(frame["base_foot_to_frame_interfaces"]),
   "connection_method_missing_count":undefined(frame["base_foot_to_frame_interfaces"]),
   "proxy_interaction_count":len(frame["base_member_to_foot_envelope_interactions"]),
   "structural_joint_design_count":sum(x.get("joint_definition",{}).get("connection_method") is not None for x in frame["base_foot_to_frame_interfaces"])
  },
  "foundation_anchor_marker_references":{"visual_marker_count":len(marker_refs),"actual_anchor_definitions_present_count":sum(bool(x.get("anchor_definition",{}).get("anchor_type_and_specification")) for x in marker_refs)},
  "member_section_register":{"proxy_member_count":len(frame["members"]),"selected_structural_section_count":0},
  "status":"GEOMETRY_REGISTERED_STRUCTURAL_CONNECTION_DEFINITIONS_MISSING"
 }
def audit(d, register=None):
 out=[]
 for group,fields in REQUIRED.items():
  node=d
  for part in group.split('.'):
   node=node.get(part,{}) if isinstance(node,dict) else {}
  for field in fields:
   if missing(node.get(field) if isinstance(node,dict) else None): out.append(f"{group}.{field}")
 if register is None:
  register=json.loads(DEFAULT_JOINT_REGISTER.read_text())
 geom=geometry_summary(register)
 return {"case":"tr24x5_v3_module_foundation_plate_fea_readiness_v1","status":"BLOCKED_MISSING_INTERFACE_LOAD_AND_ANALYSIS_INPUTS" if out else "READY_FOR_INDEPENDENT_MODEL_FORMULATION_REVIEW","solver_execution_performed":False,"known_geometry":{"plate_nominal_thickness_mm":20.0,"remaining_local_thickness_mm":13.9,"relief_open_edge":"X_positive","standoff_count":4,"base_frame_support_path":geom},"interface_definition_status":interface_definition_summary(register),"required_field_count":sum(map(len,REQUIRED.values())),"missing_field_count":len(out),"missing_fields":out,"decision":"DO_NOT_START_LOCAL_FEA_OR_CLAIM_PLATE_STRENGTH" if out else "REVIEW_MODEL_FORMULATION_AND_BOUNDARY_CONDITIONS_BEFORE_SOLVER_RUN","warning":"Geometry is only a CAD envelope. The base-foot proxies interpenetrate the transverse-member proxies and remain 11 mm above the decorative studio floor; neither defines a physical floor support or anchor. No material, fastener topology, component interface wrench, support stiffness, contact, or load combination is assumed. Completion of inputs is not structural approval."}

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=DEFAULT_INPUT);p.add_argument('--output',type=Path,default=DEFAULT_OUTPUT);a=p.parse_args();r=audit(json.loads(a.input.read_text()));a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n');print(json.dumps(r,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
