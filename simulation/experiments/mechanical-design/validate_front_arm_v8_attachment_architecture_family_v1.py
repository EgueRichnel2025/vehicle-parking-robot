#!/usr/bin/env python3
"""Independently validate the V8 attachment architecture family scene/report."""
from __future__ import annotations
import json
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_attachment_architecture_family_v1.blend"
REPORT=ROOT/"cad/reports/robot/front_arm_v8_attachment_architecture_family_v1.json"
OUT=ROOT/"cad/reports/robot/front_arm_v8_attachment_architecture_family_v1_validation.json"
MM=0.001


def mesh_checks(obj):
    bm=bmesh.new();bm.from_mesh(obj.data);bm.normal_update()
    boundary=sum(1 for e in bm.edges if len(e.link_faces)==1)
    nonmanifold=sum(1 for e in bm.edges if not e.is_manifold)
    loose=sum(1 for e in bm.edges if not e.link_faces)
    seen=set();components=0
    for v in bm.verts:
        if v.index in seen:continue
        components+=1;seen.add(v.index);stack=[v]
        while stack:
            cur=stack.pop()
            for edge in cur.link_edges:
                other=edge.other_vert(cur)
                if other.index not in seen:seen.add(other.index);stack.append(other)
    volume=abs(bm.calc_volume(signed=True))/(MM**3)
    checks={"boundary_edges":boundary,"non_manifold_edges":nonmanifold,"loose_edges":loose,"connected_components":components,"euler_characteristic":len(bm.verts)-len(bm.edges)+len(bm.faces),"volume_mm3":volume}
    checks["closed_manifold"]=boundary==0 and nonmanifold==0 and loose==0
    checks["positive_volume"]=volume>0
    bm.free();return checks


def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE))
    report=json.loads(REPORT.read_text(encoding="utf-8"))
    expected={"split_clamp","external_ears","toe_edge_weld"}
    assert {row["id"] for row in report["architectures"]}==expected
    all_objects={};all_mesh_checks={}
    for row in report["architectures"]:
        objects={name:bpy.data.objects.get(name) for name in row["components"]}
        missing=[name for name,obj in objects.items() if obj is None]
        assert not missing,(row["id"],missing)
        all_objects[row["id"]]=list(objects)
        meshes={name:obj for name,obj in objects.items() if obj.type=="MESH"}
        checks={name:mesh_checks(obj) for name,obj in meshes.items()}
        assert all(c["closed_manifold"] and c["positive_volume"] for c in checks.values()),row["id"]
        all_mesh_checks[row["id"]]=checks

    toe=bpy.data.objects["C_SHORT_LEG_SADDLE"]
    bm=bmesh.new();bm.from_mesh(toe.data);bm.transform(toe.matrix_world);bvh=BVHTree.FromBMesh(bm,epsilon=1e-8)
    rays=[]
    for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
        for x in (5.0,10.0,15.0,20.0,24.0):
            for z in (27.5,29.0):
                origin=Vector((x*MM,(130.0+sign*70.0)*MM,z*MM))
                direction=Vector((0,-sign,0))
                hit=bvh.ray_cast(origin,direction,0.06)[0]
                rays.append({"side":side,"x_mm":x,"z_mm":z,"saddle_obstruction":hit is not None})
    bm.free()
    access_clear=sum(not x["saddle_obstruction"] for x in rays)
    assert access_clear==20

    toe_row=next(x for x in report["architectures"] if x["id"]=="toe_edge_weld")
    screens=toe_row["section_intersection_screens"]
    assert screens["saddle_rhs"]["no_positive_area_overlap_detected"]
    assert all(x["no_positive_area_overlap_detected"] for group in ("weld_rhs","weld_saddle") for x in screens[group])
    assert all(x["below_tolerance"] for x in toe_row["coplanar_boolean_diagnostics_not_used_as_acceptance"]["weld_saddle"])
    assert all(value is False for value in report["authorization"].values())

    validation={"status":"passed_geometry_and_scene_integrity_screen","scene":str(SCENE.relative_to(ROOT)),"report":str(REPORT.relative_to(ROOT)),"architecture_count":3,"objects_by_architecture":all_objects,"mesh_topology":all_mesh_checks,"toe_edge_side_access":{"rays":len(rays),"clear":access_clear,"blocked":len(rays)-access_clear,"all_clear":access_clear==len(rays)},"section_overlap_screens_pass":True,"weld_saddle_boolean_diagnostics_below_tolerance":True,"all_authorizations_false":True,"limitations":["No full 6-DOF torch or insertion envelope","Section overlap uses discrete 2D sampling and does not certify all 3D tolerance conditions","Coplanar RHS/saddle and RHS/weld Boolean diagnostics are ambiguous and are not used as acceptance checks","No fastener, weld, structural, fatigue, FEA or manufacturing qualification"]}
    OUT.write_text(json.dumps(validation,indent=2)+"\n",encoding="utf-8")
    print("VALIDATION",json.dumps(validation,sort_keys=True))
    print("OUT",OUT)

if __name__=="__main__":main()
