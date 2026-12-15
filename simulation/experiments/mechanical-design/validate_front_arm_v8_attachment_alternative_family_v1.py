#!/usr/bin/env python3
"""Independent topology and generic tool-envelope checks for V8 alternatives."""
from __future__ import annotations
import json, math
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_attachment_alternative_family_v1.blend"
REPORT=ROOT/"cad/reports/robot/front_arm_v8_attachment_alternative_family_v1.json"
OUT=ROOT/"cad/reports/robot/front_arm_v8_attachment_alternative_family_v1_validation.json"
MM=.001

def topo(obj):
    bm=bmesh.new();bm.from_mesh(obj.data);boundary=sum(len(e.link_faces)==1 for e in bm.edges);nonman=sum(not e.is_manifold for e in bm.edges);loose=sum(not e.link_faces for e in bm.edges);seen=set();components=0
    for v in bm.verts:
        if v.index in seen:continue
        components+=1;seen.add(v.index);stack=[v]
        while stack:
            q=stack.pop()
            for e in q.link_edges:
                w=e.other_vert(q)
                if w.index not in seen:seen.add(w.index);stack.append(w)
    volume=abs(bm.calc_volume(signed=True))/(MM**3);result={"vertices":len(bm.verts),"edges":len(bm.edges),"faces":len(bm.faces),"boundary_edges":boundary,"non_manifold_edges":nonman,"loose_edges":loose,"components":components,"euler":len(bm.verts)-len(bm.edges)+len(bm.faces),"volume_mm3":volume,"closed_manifold":boundary==0 and nonman==0 and loose==0,"positive_volume":volume>0};bm.free();return result

def object_bvh(obj):
    bm=bmesh.new();bm.from_mesh(obj.data);bm.transform(obj.matrix_world);tree=BVHTree.FromBMesh(bm,epsilon=1e-9);return bm,tree

def make_tool(radius_mm,length_mm,center_mm,axis,name):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=radius_mm*MM,depth=length_mm*MM,location=tuple(x*MM for x in center_mm))
    obj=bpy.context.object;obj.name=name;obj.rotation_mode="QUATERNION";obj.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector(axis).normalized());return obj

def tool_access_sample(target_mm,axis,obstacles,prefix):
    axis=Vector(axis).normalized();target=Vector(target_mm)
    nozzle_center=target-axis*15.0;body_center=target-axis*37.0
    tools=[make_tool(4,14,nozzle_center,axis,f"{prefix}_NOZZLE"),make_tool(8,30,body_center,axis,f"{prefix}_BODY")]
    trees=[];bms=[]
    for name,obj in obstacles:
        bm,tree=object_bvh(obj);trees.append((name,tree));bms.append(bm)
    results=[]
    for tool in tools:
        bm_tool,tree_tool=object_bvh(tool);hits=[];mins=[]
        for name,tree in trees:
            if tree_tool.overlap(tree):hits.append(name)
            for v in bm_tool.verts:
                near=tree.find_nearest(v.co)
                if near and near[0] is not None:mins.append(near[3]/MM)
        results.append({"tool":tool.name,"collisions":sorted(set(hits)),"minimum_sampled_vertex_gap_mm":min(mins) if mins else None})
        bm_tool.free();bpy.data.objects.remove(tool,do_unlink=True)
    for bm in bms:bm.free()
    gaps=[x["minimum_sampled_vertex_gap_mm"] for x in results if x["minimum_sampled_vertex_gap_mm"] is not None]
    collision=any(x["collisions"] for x in results);gap=min(gaps) if gaps else None
    return {"target_mm":list(target_mm),"axis_toward_arc":list(axis),"collision":collision,"minimum_sampled_gap_mm":gap,"meets_2mm_proxy_clearance":not collision and gap is not None and gap>=2.0,"parts":results}

def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE));report=json.loads(REPORT.read_text(encoding="utf-8"))
    expected={"short_toe_plus_6mm_end_returns","external_ears_12mm"};assert {x["id"] for x in report["architectures"]}==expected
    mesh_topology={};objects_by_arch={}
    for arch in report["architectures"]:
        objs={name:bpy.data.objects.get(name) for name in arch["components"]};missing=[n for n,o in objs.items() if o is None];assert not missing,(arch["id"],missing)
        objects_by_arch[arch["id"]]=list(objs)
        for name,obj in objs.items():
            assert obj.type=="MESH",(name,obj.type)
            mesh_topology[name]=topo(obj)
            c=mesh_topology[name];assert c["closed_manifold"] and c["positive_volume"] and c["components"]==1,(name,c)
            if name.endswith("RHS"):assert c["euler"]==0,(name,c)
            else:assert c["euler"]==2,(name,c)
    # The visual M5 cylinders are markers only; independently verify counts and placement.
    marker_names=["A_M5_PILOT_MARKER_LEFT","A_M5_PILOT_MARKER_RIGHT","B_M5_PILOT_MARKER_LEFT_Z25","B_M5_PILOT_MARKER_RIGHT_Z25"]
    markers={n:bpy.data.objects.get(n) for n in marker_names};assert all(markers.values())
    assert all(o.type=="MESH" and abs(o.dimensions.z-0.0095)<1e-5 for o in markers.values())
    for n,o in markers.items():assert o.get("representation") is not None,n
    # Proxy torch envelope at end returns (axial approach) and at toe (oblique approach).
    a_rhs=bpy.data.objects["A_RHS"];a_saddle=bpy.data.objects["A_SHORT_LEG_SADDLE"]
    short_arch=next(x for x in report["architectures"] if x["id"]=="short_toe_plus_6mm_end_returns")
    ear_arch=next(x for x in report["architectures"] if x["id"]=="external_ears_12mm")
    row_a=short_arch["row_y_mm"];row_b=ear_arch["row_y_mm"]
    a_weld=[bpy.data.objects[f"A_{side}_{part}"] for side in ("LEFT","RIGHT") for part in ("TOE_WELD_PROXY","FRONT_RETURN_6MM_PROXY","REAR_RETURN_6MM_PROXY")]
    a_obstacles=[("RHS",a_rhs),("SADDLE",a_saddle)]+[(x.name,x) for x in a_weld]
    a_access=[]
    for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
        for end,x,dx in (("FRONT",3.0,1.0),("REAR",25.0,-1.0)):
            axis=(dx*math.sqrt(.5),-sign*math.sqrt(.5),0.0)
            a_access.append({"architecture":"short_return","side":side,"segment":end,
                **tool_access_sample((x,sign*38.0+row_a,33.0),axis,a_obstacles,f"A_{side}_{end}")})
        axis=(0.0,-sign*math.cos(math.radians(35)),math.sin(math.radians(35)))
        a_access.append({"architecture":"short_return","side":side,"segment":"TOE","approach_deg_upward":35,
            **tool_access_sample((14.0,sign*39.5+row_a,28.5),axis,a_obstacles,f"A_{side}_TOE")})
    # External perimeter proxy: oblique approaches to top/bottom and axial approaches to end returns.
    b_rhs=bpy.data.objects["B_RHS"];b_ears=[bpy.data.objects[f"B_{side}_EXTERNAL_EAR"] for side in ("LEFT","RIGHT")]
    b_weld=[bpy.data.objects[f"B_{side}_{edge}_PERIMETER_WELD_PROXY"] for side in ("LEFT","RIGHT") for edge in ("TOP","BOTTOM","FRONT","REAR")]
    b_obstacles=[("RHS",b_rhs)]+[(x.name,x) for x in b_ears+b_weld]
    b_access=[]
    for sign,side in ((-1,"LEFT"),(1,"RIGHT")):
        for edge,z,zsign in (("TOP",37.0,1.0),("BOTTOM",13.0,-1.0)):
            axis=(0.0,-sign*math.sqrt(.5),-zsign*math.sqrt(.5))
            b_access.append({"architecture":"external_ear","side":side,"segment":edge,
                **tool_access_sample((14.0,sign*38.0+row_b,z),axis,b_obstacles,f"B_{side}_{edge}")})
        for edge,x,dx in (("FRONT",3.0,1.0),("REAR",25.0,-1.0)):
            axis=(dx*math.sqrt(.5),-sign*math.sqrt(.5),0.0)
            b_access.append({"architecture":"external_ear","side":side,"segment":edge,
                **tool_access_sample((x,sign*38.0+row_b,25.0),axis,b_obstacles,f"B_{side}_{edge}")})
    # Validate geometry and analytic report consistency.
    short=short_arch
    ear=ear_arch
    assert short["weld_geometry"]["length_both_sides_mm"]==68
    assert ear["weld_geometry"]["total_path_both_sides_mm"]==184
    assert ear["mounting"]["delta_z_mm"]==-19.5 and ear["mounting"]["nominal_bottom_wall_mm"]==2.5
    assert all(v is False for v in report["authorization"].values())
    results={"status":"passed_independent_topology_m5_marker_and_midpoint_tool_proxy_validation",
        "architecture_count":2,"solid_mesh_count":len(mesh_topology),"mesh_topology":mesh_topology,
        "all_solids_closed_manifold":all(x["closed_manifold"] for x in mesh_topology.values()),
        "all_solids_positive_volume":all(x["positive_volume"] for x in mesh_topology.values()),
        "all_solids_single_component":all(x["components"]==1 for x in mesh_topology.values()),
        "M5_visual_marker_count":len(markers),"M5_marker_objects":marker_names,
        "short_return_tool_proxy_samples":a_access,"external_ear_tool_proxy_samples":b_access,
        "short_return_tool_samples_clear_2mm":sum(x["meets_2mm_proxy_clearance"] for x in a_access),
        "short_return_tool_samples_total":len(a_access),
        "external_ear_tool_samples_clear_2mm":sum(x["meets_2mm_proxy_clearance"] for x in b_access),
        "external_ear_tool_samples_total":len(b_access),
        "all_authorizations_false":all(v is False for v in report["authorization"].values()),
        "limitations":["Generic cylinders only: not manufacturer torch/nozzle/hand/robot/fixture data",
            "Six midpoint poses for the short-return variant and eight for external ears; not a continuous weld-path sweep or full 6-DOF certification",
            "Distance is sampled tool-vertex to obstacle-surface; no continuous minimum-distance proof",
            "M5 objects are visual markers; no bores, threads or fasteners modeled",
            "No weld procedure, structural strength, fatigue, local RHS wall analysis or FEA"]}
    OUT.write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    print("VALIDATION",json.dumps(results,sort_keys=True));print("OUT",OUT)

if __name__=="__main__":main()
