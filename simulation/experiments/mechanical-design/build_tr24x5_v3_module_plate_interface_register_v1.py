#!/usr/bin/env python3
"""Recheck V3 source geometry and the module-to-portal datum transform."""
from __future__ import annotations
import argparse, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
DEFAULT=ROOT/"simulation/results/tr24x5_v3_module_plate_interface_register_v1/tr24x5_v3_module_plate_interface_register_v1.json"
def build():
    module=json.loads((ROOT/"cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json").read_text())
    portal=json.loads((ROOT/"simulation/results/tr24x5_portal_module_integration_v2/tr24x5_portal_module_integration_v2.json").read_text())
    tr=portal["transform"]; m=tr["rotation_matrix"]; t=tr["translation_xyz_mm"]
    def pt(x,y,z):
        p=[x,y,z]
        return [round(sum(m[i][j]*p[j] for j in range(3))+t[i],6) for i in range(3)]
    f=module["foundation"]
    actual={tuple(pt(x,y,f["standoff_centre_z_mm"])) for x in f["standoff_centres_x_mm"] for y in f["standoff_centres_y_mm"]}
    expected={tuple(p) for p in portal["mounting_feet"]["centres_xyz_mm"]}
    if actual!=expected: raise ValueError("Foundation standoff transform differs from portal integration datums")
    g=module["updated_drive_geometry"]
    return {"status":"SOURCE_GEOMETRY_TRANSFORM_CHECKED","standoff_portal_centres_xyz_mm":sorted([list(p) for p in actual]),"cross_shaft_length_mm":g["cross_shaft_length_mm"],"cross_shaft_support_stations_x_mm":g["cross_shaft_support_stations_x_mm"],"screw_axes_x_mm":g["screw_axes_x_mm"],"screw_fixed_bearing_stations_y_mm":g["fixed_7204_pair_centres_y_mm"],"screw_floating_bearing_station_y_mm":g["distal_NU204_centre_y_mm"],"motor_input_bearing_stations_y_mm":g["input_shaft_bearing_centres_y_mm"],"warning":"This recheck does not generate loads, connections or FEA boundary conditions."}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--output",type=Path,default=DEFAULT); a=p.parse_args()
    result=build()
    if a.output==DEFAULT:
        data=json.loads(DEFAULT.read_text()); data["source_geometry_recheck"]=result
        DEFAULT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    else:
        a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=="__main__": main()
