#!/usr/bin/env python3
"""Enrich V3 plate interfaces with axis-correct mounting-foot GLB geometry."""
from __future__ import annotations
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/"simulation/results/tr24x5_v3_module_plate_interface_register_v1/tr24x5_v3_module_plate_interface_register_v1.json"
GEOMETRY=ROOT/"simulation/results/tr24x5_v3_mounting_foot_geometry_audit_v2/tr24x5_v3_mounting_foot_geometry_audit_v2.json"
DEFAULT=ROOT/"simulation/results/tr24x5_v3_module_plate_interface_register_v2/tr24x5_v3_module_plate_interface_register_v2.json"

FOOT_MAP={
 "screw_1_fixed_7204_db_o_pair":"Screw 1 | TR24x5 stepped shaft | 7204 BEGAP DB/O cartridge | common mounting foot",
 "screw_1_floating_nu204":"Screw 1 | TR24x5 stepped shaft | SKF NU 204 ECP floating bearing | mounting foot",
 "screw_2_fixed_7204_db_o_pair":"Screw 2 | TR24x5 stepped shaft | 7204 BEGAP DB/O cartridge | common mounting foot",
 "screw_2_floating_nu204":"Screw 2 | TR24x5 stepped shaft | SKF NU 204 ECP floating bearing | mounting foot",
 "cross_shaft_left_nu204":"Cross shaft | left SKF NU 204 ECP floating bearing | mounting foot",
 "cross_shaft_central_7204_db_o":"Cross shaft | 7204 BEGAP DB/O cartridge | common mounting foot",
 "cross_shaft_right_nu204":"Cross shaft | right SKF NU 204 ECP floating bearing | mounting foot",
 "motor_input_6204_locating_support":"Motor input | SKF 6204 locating bearing | mounting foot",
 "motor_input_nu204_floating_support":"Motor input | SKF NU 204 ECP floating bearing | mounting foot",
}
def foot_geometry(name,geom):
    f=geom["feet"][name]
    return {
      "source_glb_node_name":name,
      "module_centre_xyz_mm":f["module_centre_mm"],
      "portal_centre_xyz_mm":f["portal_centre_mm"],
      "module_aabb_xyz_mm":f["module_aabb_mm"],
      "module_envelope_dimensions_xyz_mm":f["module_aabb_dimensions_mm"],
      "bottom_z_module_mm":f["module_aabb_mm"][0][2],
      "top_z_module_mm":f["module_aabb_mm"][1][2],
      "visual_fastener_objects":f["fastener_visuals"],
      "visual_edge_margin_checks":f["visual_edge_margin_checks"],
      "geometry_scope":"GLB mesh envelope and separate visual objects only; no validated hole or connection geometry"
    }
def build():
    base=json.loads(BASE.read_text())
    geom=json.loads(GEOMETRY.read_text())
    if not geom["plate_crosscheck"]["passed"]:
        raise ValueError("Mounting-foot GLB axis transform has not passed the plate bounds cross-check")
    by_name=geom["feet"]
    if set(FOOT_MAP.values()) != set(by_name):
        raise ValueError("Foot-name mapping does not exactly cover the nine audited bearing feet")
    interfaces=[]
    for item in base["interfaces"]:
        ident=item["id"]
        if ident=="motor_input_shaft_two_bearing_supports":
            specs=[
             ("motor_input_6204_locating_support", "Motor input | SKF 6204 locating bearing | mounting foot",
              "SKF 6204 locating deep-groove bearing; V3 GLB object label associates this foot with the -366 mm station; candidate only.",-366.0),
             ("motor_input_nu204_floating_support", "Motor input | SKF NU 204 ECP floating bearing | mounting foot",
              "SKF NU 204 ECP floating bearing; V3 GLB object label associates this foot with the -312 mm station; candidate only.",-312.0)
            ]
            for new_id,node_name,reference,station_y in specs:
                station=item["bearing_station_points"][0] if station_y==-366.0 else item["bearing_station_points"][1]
                new={
                  "id":new_id,"component":"Central motor-input shaft support",
                  "bearing_reference":reference,"shaft_axis":"module Y",
                  "bearing_station_points":[station],
                  "cad_foot_count":1,
                  "cad_foot_description":"Individual geometric mounting foot; exact label/station association is present in the V3 GLB.",
                  "cad_mounting_foot_geometry":foot_geometry(node_name,geom),
                  "attachment_topology":None,"six_component_interface_wrench":None,
                  "status":"POSITION_AND_FOOT_ENVELOPE_KNOWN_CONNECTION_AND_WRENCH_UNKNOWN"
                }
                interfaces.append(new)
            continue
        if ident in FOOT_MAP:
            name=FOOT_MAP[ident]
            item["cad_mounting_foot_geometry"]=foot_geometry(name,geom)
            item["status"]="POSITION_AND_FOOT_ENVELOPE_KNOWN_CONNECTION_AND_WRENCH_UNKNOWN"
        interfaces.append(item)
    count=sum(x.get("cad_foot_count",0) for x in interfaces if x["id"]!="four_module_foundation_standoffs")
    if count!=9: raise ValueError(f"Expected nine bearing feet after motor support split, got {count}")
    if sum(1 for x in interfaces if x.get("cad_mounting_foot_geometry"))!=9:
        raise ValueError("Not all nine bearing support interfaces have mounting-foot geometry")
    result={
      **base,
      "study":"tr24x5_v3_module_plate_interface_register_v2",
      "status":"GEOMETRY_ENRICHED_CONNECTIONS_AND_WRENCHES_OPEN",
      "supersedes":"tr24x5_v3_module_plate_interface_register_v1",
      "source_mounting_foot_geometry_audit":str(GEOMETRY.relative_to(ROOT)),
      "interface_method_note":"Mounting-foot centres and envelopes are sourced from the axis-corrected V2 GLB audit. GLB-to-module rotation is cross-checked against all six module foundation plate bounds. Fastener items are visual meshes only.",
      "interfaces":interfaces,
      "registered_bearing_mounting_foot_count":count,
      "geometry_completion":{
        "bearing_mounting_feet_with_axis_corrected_mesh_envelopes":9,
        "visual_fastener_objects":18,
        "holes_verified":False,
        "attachment_topology_defined":False,
        "six_component_interface_wrenches_available":False,
        "motor_input_bearing_type_to_station_association":"The V3 GLB labels the 6204 foot at module Y=-366 mm and the NU204 foot at module Y=-312 mm; physical arrangement still requires drawing/procurement confirmation."
      },
      "decision":"Use V2 for the current geometric interface register. Do not infer holes, bolt specifications or load wrenches from visual meshes. Local plate FEA remains blocked."
    }
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,default=DEFAULT);a=p.parse_args()
    r=build();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,ensure_ascii=False)+"\n")
    print("interfaces=",len(r["interfaces"]),"bearing_feet=",r["registered_bearing_mounting_foot_count"],"status=",r["status"])
    for x in r["interfaces"]:
        g=x.get("cad_mounting_foot_geometry")
        if g: print(x["id"],g["module_centre_xyz_mm"],g["module_envelope_dimensions_xyz_mm"])
if __name__=="__main__":main()
