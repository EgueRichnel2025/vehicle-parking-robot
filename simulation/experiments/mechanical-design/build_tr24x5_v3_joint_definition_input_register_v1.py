#!/usr/bin/env python3
"""Build fill-in joint-definition register from the corrected V3 geometry audits."""
from __future__ import annotations
import argparse,json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
GEOM=ROOT/"simulation/results/tr24x5_v3_mounting_foot_geometry_audit_v2/tr24x5_v3_mounting_foot_geometry_audit_v2.json"
INTERFACES=ROOT/"simulation/results/tr24x5_v3_module_plate_interface_register_v2/tr24x5_v3_module_plate_interface_register_v2.json"
FEA=ROOT/"simulation/inputs/mechanical-design/tr24x5_v3_module_foundation_plate_fea_input_template_v1.json"
DEFAULT=ROOT/"simulation/inputs/mechanical-design/tr24x5_v3_joint_definition_input_register_v1.json"

def empty_joint():
    return {
      "connection_method":None,
      "drawing_or_specification_reference":None,
      "hole_geometry_and_centres_module_xy_mm":None,
      "fastener_specification":None,
      "fastener_engagement_and_grip_length_mm":None,
      "washer_nut_or_insert_details":None,
      "preload_or_tightening_torque_and_source":None,
      "weld_geometry_process_and_inspection":None,
      "contact_surface_and_friction_definition":None,
      "connected_component_material_grade":None,
      "local_plate_material_and_grade":None,
      "six_component_wrench_file_and_case_ids":None,
      "installation_access_and_tolerance_notes":None
    }

def build():
    geom=json.loads(GEOM.read_text())
    interfaces=json.loads(INTERFACES.read_text())
    fea=json.loads(FEA.read_text())
    if not geom["plate_crosscheck"]["passed"]:
        raise ValueError("Corrected GLB axis map must pass plate cross-check first")
    if interfaces["registered_bearing_mounting_foot_count"]!=9:
        raise ValueError("Expected nine bearing feet in the corrected interface register")
    feet=[]
    for item in interfaces["interfaces"]:
        g=item.get("cad_mounting_foot_geometry")
        if not g: continue
        fasteners=[]
        foot_c=g["module_centre_xyz_mm"]
        for visual in g["visual_fastener_objects"]:
            vc=visual["module_centre_mm"]
            fasteners.append({
              "visual_node_name":visual["node_name"],
              "visual_centre_module_xyz_mm":vc,
              "visual_centre_portal_xyz_mm":visual["portal_centre_mm"],
              "visual_mesh_envelope_dimensions_mm":visual["module_mesh_envelope_dimensions_mm"],
              "centre_offset_from_foot_module_xyz_mm":[round(vc[i]-foot_c[i],3) for i in range(3)],
              "role":"REFERENCE_ONLY_NOT_A_HOLE_OR_FASTENER_REQUIREMENT"
            })
        feet.append({
          "interface_id":item["id"],
          "component":item["component"],
          "bearing_reference":item["bearing_reference"],
          "source_glb_foot_node":g["source_glb_node_name"],
          "foot_centre_module_xyz_mm":g["module_centre_xyz_mm"],
          "foot_centre_portal_xyz_mm":g["portal_centre_xyz_mm"],
          "foot_module_aabb_xyz_mm":g["module_aabb_xyz_mm"],
          "foot_envelope_dimensions_xyz_mm":g["module_envelope_dimensions_xyz_mm"],
          "foot_bottom_and_top_z_module_mm":[g["bottom_z_module_mm"],g["top_z_module_mm"]],
          "visual_fastener_references":fasteners,
          "joint_definition":empty_joint(),
          "status":"GEOMETRY_REFERENCE_ONLY_JOINT_UNDEFINED"
        })
    if len(feet)!=9:
        raise ValueError(f"Expected nine independent bearing foot interfaces; got {len(feet)}")
    standoff_interface=next(x for x in interfaces["interfaces"] if x["id"]=="four_module_foundation_standoffs")
    standoffs=[]
    for i,p in enumerate(standoff_interface["station_points"],1):
        standoffs.append({
          "id":f"module_standoff_{i}",
          "module_centre_xyz_mm":p["module_xyz_mm"],
          "portal_centre_xyz_mm":p["portal_xyz_mm"],
          "envelope_dimensions_xyz_mm":fea["geometry"]["standoff_envelope_mm"],
          "plate_outer_edge_envelope_margin_mm":{"x":19.0,"y":19.0},
          "plate_to_standoff_joint":empty_joint(),
          "standoff_to_portal_frame_joint":empty_joint(),
          "status":"GEOMETRY_REFERENCE_ONLY_BOTH_JOINTS_UNDEFINED"
        })
    return {
      "study":"tr24x5_v3_joint_definition_input_register_v1",
      "status":"INPUT_TEMPLATE_GEOMETRY_POPULATED_REAL_JOINT_DETAILS_AND_WRENCHES_MISSING",
      "purpose":"Collect real attachment geometry and design data for nine bearing feet and four module-to-frame standoffs before local plate FEA.",
      "units":{"length":"mm","force":"N","moment":"N.mm","torque":"N.m"},
      "source_files":[str(GEOM.relative_to(ROOT)),str(INTERFACES.relative_to(ROOT)),str(FEA.relative_to(ROOT))],
      "coordinate_system":geom["coordinate_frames"],
      "plate_geometry":{
        "bounds_xyz_mm":fea["geometry"]["plate_bounds_xyz_mm"],
        "nominal_thickness_mm":fea["geometry"]["plate_nominal_thickness_mm"],
        "relief_bounds_xyz_mm":fea["geometry"]["reducer_relief_bounds_xyz_mm"],
        "relief_open_edge":fea["geometry"]["reducer_relief_open_edge"],
        "minimum_local_thickness_mm":fea["geometry"]["remaining_local_thickness_mm"]
      },
      "bearing_foot_joints":feet,
      "module_standoff_joints":standoffs,
      "global_inputs":{
        "plate_material_grade_and_certificate":None,
        "bearing_housing_material_grade_and_certificate":None,
        "standoff_material_grade_and_certificate":None,
        "portal_frame_material_grade_and_certificate":None,
        "governing_concurrent_load_case_register":None,
        "solver_and_analysis_method_approval":None
      },
      "visual_geometry_warning":[
        "The foot blocks are solid visual boxes. The source builder does not cut bolt holes in them.",
        "The 6 mm diameter x 6 mm long cylinders are separate visual primitives overlapping the solid foot. They are not inserted fasteners and are not hole geometry.",
        "Visual cylinder centres are recorded only to help locate the presentation detail; do not copy them into hole_geometry_and_centres_module_xy_mm without an actual engineering decision.",
        "The visual cylinders are not M6 specifications and must not be treated as actual bolts."
      ],
      "completion_gate":{
        "all_nine_bearing_foot_joint_definitions_complete":False,
        "all_eight_standoff_connection_definitions_complete":False,
        "material_certificates_available":False,
        "concurrent_six_component_wrenches_available":False,
        "local_plate_fea_authorized":False
      },
      "decision":"This is an input collection template, not a joint design. No holes, fasteners, welds, loads or material properties have been invented. Local plate FEA remains blocked."
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=DEFAULT)
    a=p.parse_args()
    result=build()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print("bearing_feet=",len(result["bearing_foot_joints"]),
          "standoffs=",len(result["module_standoff_joints"]),
          "fea_authorized=",result["completion_gate"]["local_plate_fea_authorized"])
if __name__=="__main__":main()
