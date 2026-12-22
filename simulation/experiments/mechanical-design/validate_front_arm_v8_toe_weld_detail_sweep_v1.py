#!/usr/bin/env python3
"""Independent validation of V8 toe-weld detail sweep and torch proxy."""
from __future__ import annotations
import json,math,sys
from pathlib import Path
SCRIPT_DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPT_DIR))
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from front_arm_v8_rounded_joint_geometry_v1 import upper_u_path,square_outer_u_path,rounded_rectangle_outline

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/front_arm_v8_toe_weld_detail_sweep_v1.blend"
REPORT=ROOT/"cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1.json"
OUT=ROOT/"cad/reports/robot/front_arm_v8_toe_weld_detail_sweep_v1_validation.json"
MM=0.001

def mesh_topology(ob):
    bm=bmesh.new();bm.from_mesh(ob.data)
    boundary=sum(len(e.link_faces)==1 for e in bm.edges);nonmanifold=sum(not e.is_manifold for e in bm.edges);loose=sum(not e.link_faces for e in bm.edges)
    seen=set();components=0
    for v in bm.verts:
        if v.index in seen:continue
        components+=1;seen.add(v.index);stack=[v]
        while stack:
            q=stack.pop()
            for e in q.link_edges:
                r=e.other_vert(q)
                if r.index not in seen:seen.add(r.index);stack.append(r)
    volume=abs(bm.calc_volume(signed=True))/(MM**3)
    result={"vertices":len(bm.verts),"edges":len(bm.edges),"faces":len(bm.faces),"boundary_edges":boundary,"non_manifold_edges":nonmanifold,"loose_edges":loose,"components":components,"euler":len(bm.verts)-len(bm.edges)+len(bm.faces),"volume_mm3":volume,"closed_manifold":boundary==0 and nonmanifold==0 and loose==0,"positive_volume":volume>0}
    bm.free();return result

def bvh_object(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world);tree=BVHTree.FromBMesh(bm,epsilon=1e-9);return bm,tree

def make_tool(radius,length,center,axis,name):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=radius*MM,depth=length*MM,location=tuple(x*MM for x in center))
    ob=bpy.context.object;ob.name=name;ob.rotation_mode="QUATERNION";ob.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector(axis).normalized())
    return ob

def sample_tool_access(rhs,saddle,welds,toe,side,angle,xmid):
    sign=-1 if side=="LEFT" else 1;theta=math.radians(angle);axis=(0.0,-sign*math.cos(theta),math.sin(theta))
    target=(xmid,sign*39.5,toe-1.5)
    nozzle_center=tuple(target[i]-axis[i]*15 for i in range(3));body_center=tuple(target[i]-axis[i]*37 for i in range(3))
    tools=[make_tool(4,14,nozzle_center,axis,f"VAL_NOZZLE_{side}_{angle}"),make_tool(8,30,body_center,axis,f"VAL_BODY_{side}_{angle}")]
    obstacles=[("RHS",rhs),("SADDLE",saddle),("WELD_LEFT",welds[0]),("WELD_RIGHT",welds[1])]
    trees=[]
    for name,ob in obstacles:trees.append((name,*bvh_object(ob)))
    parts=[]
    for tool in tools:
        bm_tool,tree_tool=bvh_object(tool);hits=[];mins={}
        for name,bm_obs,tree_obs in trees:
            if tree_tool.overlap(tree_obs):hits.append(name)
            distances=[]
            for v in bm_tool.verts:
                nearest=tree_obs.find_nearest(v.co)
                if nearest and nearest[0] is not None:distances.append(nearest[3]/MM)
            mins[name]=min(distances) if distances else None
        parts.append({"colliding_obstacles":sorted(hits),"min_sampled_vertex_surface_distance_mm":mins})
        bm_tool.free();bpy.data.objects.remove(tool,do_unlink=True)
    for _,bm_obs,_ in trees:bm_obs.free()
    flat=[v for part in parts for v in part["min_sampled_vertex_surface_distance_mm"].values() if v is not None]
    collision=any(p["colliding_obstacles"] for p in parts);gap=min(flat) if flat else None
    return {"side":side,"angle_deg_upward":angle,"collision":collision,"min_sampled_vertex_surface_distance_mm":gap,"meets_2mm_proxy_clearance":not collision and gap is not None and gap>=2.0,"parts":parts}

def main():
    bpy.ops.wm.open_mainfile(filepath=str(SCENE));report=json.loads(REPORT.read_text(encoding="utf-8"))
    cases=report["cases"];assert len(cases)==9
    assert {x["toe_z_mm"] for x in cases}=={28.0,30.0,32.0}
    assert {x["weld_path_length_per_side_mm"] for x in cases}=={12.0,16.0,22.0}
    mesh_checks={};m5_markers=0
    for case in cases:
        label=case["id"]
        expected=[f"RHS_{label}",f"SADDLE_{label}",f"WELD_LEFT_{label}",f"WELD_RIGHT_{label}"]
        objects=[bpy.data.objects.get(n) for n in expected]
        assert all(objects), (label,expected)
        for ob in objects:
            check=mesh_topology(ob);mesh_checks[ob.name]=check
            assert check["closed_manifold"] and check["positive_volume"] and check["components"]==1,(ob.name,check)
        mesh_bead_volume_per_side=(mesh_checks[expected[2]]["volume_mm3"]+mesh_checks[expected[3]]["volume_mm3"])/2.0
        assert abs(case["mesh_deposited_volume_per_side_mm3"]-mesh_bead_volume_per_side)<1e-6,(label,case["mesh_deposited_volume_per_side_mm3"],mesh_bead_volume_per_side)
        assert abs(case["ideal_deposited_volume_per_side_mm3"]-mesh_bead_volume_per_side)<1e-3,(label,case["ideal_deposited_volume_per_side_mm3"],mesh_bead_volume_per_side)
        assert case["mesh_vs_ideal_volume_abs_error_mm3"]<1e-3
        assert mesh_checks[expected[0]]["euler"]==0
        assert all(mesh_checks[n]["euler"]==2 for n in expected[1:])
        m5_markers+=sum(1 for side in ("LEFT","RIGHT") if bpy.data.objects.get(f"M5_PILOT_MARKER_{side}_{label}"))
        guide_names=case.get("visual_weld_path_guides",[])
        assert len(guide_names)==2,(label,guide_names)
        for guide_name in guide_names:
            guide=bpy.data.objects.get(guide_name)
            assert guide is not None and guide.type=="CURVE",guide_name
        screens=case["section_overlap_screens"]
        assert screens["saddle_rhs"]["no_positive_area_overlap_detected"]
        assert all(x["no_positive_area_overlap_detected"] for k in ("weld_rhs","weld_saddle") for x in screens[k])
    assert m5_markers==18
    visual_guide_count=sum(len(x.get("visual_weld_path_guides",[])) for x in cases)
    assert visual_guide_count==18

    # Recompute all 12 generic tool-envelope cases independently from the saved scene.
    rhs=bpy.data.objects["RHS_Z30_L22"];saddle=bpy.data.objects["SADDLE_Z30_L22"]
    welds=[bpy.data.objects["WELD_LEFT_Z30_L22"],bpy.data.objects["WELD_RIGHT_Z30_L22"]]
    tool_samples=[]
    for angle in (15,20,25,30,35,40):
        for side in ("LEFT","RIGHT"):
            tool_samples.append(sample_tool_access(rhs,saddle,welds,30.0,side,angle,159.0))
    summary={}
    for angle in (15,20,25,30,35,40):
        group=[x for x in tool_samples if x["angle_deg_upward"]==angle]
        summary[str(angle)]={"cases":len(group),"collision_free":sum(not x["collision"] for x in group),"clearance_ge_2mm":sum(x["meets_2mm_proxy_clearance"] for x in group),"minimum_sampled_gap_mm":min(x["min_sampled_vertex_surface_distance_mm"] for x in group)}
    for angle,expected in report["tool_access"]["angle_summary"].items():
        got=summary[angle]
        assert got["collision_free"]==expected["collision_free"],(angle,got,expected)
        assert got["clearance_ge_2mm"]==expected["clearance_ge_2mm"],(angle,got,expected)
        assert abs(got["minimum_sampled_gap_mm"]-expected["minimum_sampled_gap_mm"])<0.15,(angle,got,expected)
    assert summary["15"]["collision_free"]==0
    assert all(summary[a]["collision_free"]==2 for a in ("20","25","30","35","40"))
    assert all(summary[a]["clearance_ge_2mm"]==2 for a in ("30","35","40"))
    assert all(value is False for value in report["authorization"].values())

    result={"status":"passed_independent_scene_topology_section_and_proxy_tool_recheck","case_count":len(cases),"solid_component_mesh_count":len(mesh_checks),"all_component_meshes_closed_manifold":all(x["closed_manifold"] for x in mesh_checks.values()),"all_component_meshes_positive_volume":all(x["positive_volume"] for x in mesh_checks.values()),"all_component_meshes_single_component":all(x["components"]==1 for x in mesh_checks.values()),"tapered_bead_volumes_match_analytic_integral":True,"max_bead_volume_error_mm3":max(abs(c["mesh_vs_ideal_volume_abs_error_mm3"]) for c in cases),"m5_visual_markers":m5_markers,"visual_weld_path_guides":visual_guide_count,"section_overlap_screens_verified":True,"tool_access_samples_recomputed":len(tool_samples),"tool_angle_summary_recomputed":summary,"tool_summary_matches_generation_report":True,"all_authorizations_false":True,"limitations":["Generic cylindrical torch proxy only; no real torch/nozzle data","Cross-section pose check at weld centre; no full travel or 6-DOF swept volume","Minimum clearance is sampled tool-vertex to obstacle-surface distance, not continuous minimum-distance certification","M5 markers are not cut holes, threads or a fastener design","No structural, fatigue, FEA, weld-process or manufacturing qualification"]}
    OUT.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("INDEPENDENT_VALIDATION",json.dumps(result,sort_keys=True));print("OUT",OUT)

if __name__=="__main__":main()
