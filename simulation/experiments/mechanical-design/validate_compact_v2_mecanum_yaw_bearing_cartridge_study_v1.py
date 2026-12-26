#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the Compact V2 yaw cartridge geometry.

Checks mesh topology, the web removal and spindle passage, bearing-stack
clearances, yoke/arm separation, and 181-frame AABB packaging against the
Mecanum drive and provisional underbody obstacles. All checks are study-level.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import bpy
import bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_bearing_cartridge_study_v1.blend"
BUILD=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1.json"
UNDERBODY=ROOT/"cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUTPUT=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_bearing_cartridge_study_v1_validation.json"
DRIVE_ROLES={"CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY","HOLLOW_BARREL_MECANUM_ROLLER_PROXY","MECANUM_SIDE_PLATE_PROXY","HOLLOW_MECANUM_HUB_SLEEVE_PROXY","ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION"}
KEYFRAMES=(1,11,51,96,111,126,166,176,181)


def sha256(path:Path)->str:
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()


def bounds_mm(obj:bpy.types.Object)->tuple[list[float],list[float]]:
    points=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    return ([min(float(p[i]) for p in points)*1000 for i in range(3)],
            [max(float(p[i]) for p in points)*1000 for i in range(3)])


def aabb_gap(a:tuple[list[float],list[float]],b:tuple[list[float],list[float]])->float:
    g=[]
    for i in range(3):
        if a[1][i]<b[0][i]:g.append(b[0][i]-a[1][i])
        elif b[1][i]<a[0][i]:g.append(a[0][i]-b[1][i])
        else:g.append(0.0)
    return sum(x*x for x in g)**0.5


def aabb_overlap(a:tuple[list[float],list[float]],b:tuple[list[float],list[float]])->bool:
    return all(a[0][i]<b[1][i]-1e-8 and b[0][i]<a[1][i]-1e-8 for i in range(3))


def mesh_quality(obj:bpy.types.Object)->dict[str,Any]:
    bm=bmesh.new();bm.from_mesh(obj.data);bm.normal_update()
    boundary=sum(len(e.link_faces)==1 for e in bm.edges)
    loose=sum(len(e.link_faces)==0 for e in bm.edges)
    nonman=sum(not e.is_manifold for e in bm.edges)
    seen=set();components=0
    for v in bm.verts:
        if v.index in seen:continue
        components+=1;seen.add(v.index);stack=[v]
        while stack:
            q=stack.pop()
            for edge in q.link_edges:
                other=edge.other_vert(q)
                if other.index not in seen:seen.add(other.index);stack.append(other)
    volume=abs(float(bm.calc_volume(signed=True)))*abs(float(obj.matrix_world.to_3x3().determinant()))*1e9
    out={"vertices":len(bm.verts),"edges":len(bm.edges),"faces":len(bm.faces),"boundary_edges":boundary,
         "loose_edges":loose,"non_manifold_edges":nonman,"connected_components":components,"volume_mm3":volume,
         "closed_manifold":boundary==0 and loose==0 and nonman==0,"single_component":components==1,"positive_volume":volume>0}
    bm.free();return out


def exact_intersection_mm3(a:bpy.types.Object,b:bpy.types.Object)->float:
    temp=bpy.data.objects.new("_TEMP_YAW_CARTRIDGE_BOOLEAN",a.data.copy())
    bpy.context.scene.collection.objects.link(temp);temp.matrix_world=a.matrix_world.copy()
    mod=temp.modifiers.new("_TEMP_EXACT_INTERSECTION","BOOLEAN");mod.operation="INTERSECT";mod.solver="EXACT";mod.object=b
    bpy.context.view_layer.objects.active=temp;temp.select_set(True);bpy.context.view_layer.update()
    result=bpy.ops.object.modifier_apply(modifier=mod.name);temp.select_set(False)
    if "FINISHED" not in result:
        mesh=temp.data;bpy.data.objects.remove(temp,do_unlink=True)
        if mesh.users==0:bpy.data.meshes.remove(mesh)
        raise RuntimeError(f"Boolean failed: {a.name} / {b.name}")
    bm=bmesh.new();bm.from_mesh(temp.data)
    volume=abs(float(bm.calc_volume(signed=True)))*abs(float(temp.matrix_world.to_3x3().determinant()))*1e9
    bm.free();mesh=temp.data;bpy.data.objects.remove(temp,do_unlink=True)
    if mesh.users==0:bpy.data.meshes.remove(mesh)
    return volume


def underbody_bounds(path:Path)->list[dict[str,Any]]:
    data=json.loads(path.read_text(encoding="utf-8"));out=[]
    for comp in data["component_models"]:
        shape=comp.get("shape")
        if shape=="tube":
            pts,r=comp["centerline"],float(comp["radius_mm"])
            lo=[min(p[i] for p in pts)-r for i in range(3)];hi=[max(p[i] for p in pts)+r for i in range(3)]
        elif shape=="ellipsoid":
            lo=[comp["center"][i]-comp["radii"][i] for i in range(3)];hi=[comp["center"][i]+comp["radii"][i] for i in range(3)]
        elif shape=="box":
            bd=comp["bounds"];lo=[bd[0],bd[2],bd[4]];hi=[bd[1],bd[3],bd[5]]
        else:continue
        out.append({"id":comp["id"],"bounds":([-hi[0],-hi[1],lo[2]],[-lo[0],-lo[1],hi[2]])})
    return out


def main()->None:
    for p in (SCENE,BUILD,UNDERBODY):
        if not p.is_file():raise FileNotFoundError(p)
    build=json.loads(BUILD.read_text(encoding="utf-8"))
    if sha256(SCENE)!=build["output_scene_sha256"]:raise RuntimeError("Output scene hash mismatch")
    bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
    modules=build["system"]["modules"]
    if len(modules)!=8:raise RuntimeError("Expected eight modules")
    study_collection=bpy.data.collections.get("09 | Yaw bearing cartridge and retained spindle study")
    if study_collection is None:raise KeyError("Yaw cartridge study collection is missing")
    roles={}
    for obj in study_collection.objects:
        role=obj.get("topology_role")
        if obj.type=="MESH" and role:roles.setdefault(role,[]).append(obj)
    expected={
      "FIXED_YOKE_BEARING_BRIDGE_PROXY":8,"FIXED_TWO_ROW_BEARING_HOUSING_PROXY":8,
      "FIXED_BEARING_OUTER_RACE_PROXY":16,"FIXED_OUTER_RACE_SPACER_PROXY":8,"ROTATING_ARM_ROOT_ADAPTER_PROXY":8,
      "ROTATING_SPINDLE_ROOT_HUB_PROXY":8,"ROTATING_SPINDLE_PROXY":8,
      "SPINDLE_AXIAL_COLLAR_ENVELOPE_PROXY":16,"ROTATING_BEARING_INNER_RACE_PROXY":16,
      "ROTATING_INNER_RACE_SPACER_PROXY":8,
    }
    inventory={role:len(roles.get(role,[])) for role in expected}
    inventory_ok=all(inventory[r]==n for r,n in expected.items())
    if not inventory_ok:raise RuntimeError(f"Inventory mismatch: {inventory}")
    mesh_groups=[*roles.values()]
    yokes=[bpy.data.objects[m["yoke"]] for m in modules]
    meshes=[obj for group in mesh_groups for obj in group]+yokes
    topology={o.name:mesh_quality(o) for o in meshes}
    topology_ok=all(q["closed_manifold"] and q["single_component"] and q["positive_volume"] for q in topology.values())

    drive=[o for o in bpy.data.objects if o.type=="MESH" and o.get("topology_role") in DRIVE_ROLES]
    if len(drive)!=176:raise RuntimeError(f"Expected 176 drive meshes, got {len(drive)}")
    drive_bounds=[(o,bounds_mm(o)) for o in drive]
    underbody=underbody_bounds(UNDERBODY)
    new_parts=[o for group in mesh_groups for o in group]
    fixed_by={};rotor_by={};drive_by_module={};underbody_by_module={}
    for m in modules:
        fixed_by[m["rotor"]]=[bpy.data.objects[n] for n in m["fixed_components"]]
        rotor_by[m["rotor"]]=[bpy.data.objects[n] for n in m["rotor_components"]]
        px,py=float(m["pivot_x_mm"]),float(m["pivot_y_mm"])
        # All added parts stay within 100mm of their pivot in XY; the 350mm
        # filter safely captures the corresponding corner wheel assembly.
        drive_by_module[m["rotor"]]=[(o,b) for o,b in drive_bounds
            if ((b[0][0]+b[1][0])*0.5-px)**2+((b[0][1]+b[1][1])*0.5-py)**2 <= 350.0**2]
        underbody_by_module[m["rotor"]]=[o for o in underbody
            if ((o["bounds"][0][0]+o["bounds"][1][0])*0.5-px)**2+
               ((o["bounds"][0][1]+o["bounds"][1][1])*0.5-py)**2 <= 450.0**2]
    exact_rows=[]
    def record(a,b,label):
        v=exact_intersection_mm3(a,b)
        exact_rows.append({"interface":label,"object_a":a.name,"object_b":b.name,"intersection_mm3":round(v,9),"clear":v<0.01})

    # Recheck the separation and clearances at the stowed and yawed poses.
    for frame in (1,51):
        scene.frame_set(frame);bpy.context.view_layer.update()
        for module in modules:
            yoke=bpy.data.objects[module["yoke"]];beam=bpy.data.objects[module["arm_beam"]]
            bridge=bpy.data.objects[module["bridge"]];housing=bpy.data.objects[module["housing"]]
            rotor_parts=rotor_by[module["rotor"]];fixed_parts=fixed_by[module["rotor"]]
            spindle=next(o for o in rotor_parts if o.get("topology_role")=="ROTATING_SPINDLE_PROXY")
            screw=bpy.data.objects[module["lead_screw"]]
            record(yoke,beam,f"yoke_to_arm_beam_frame_{frame}")
            record(yoke,spindle,f"yoke_to_spindle_passage_frame_{frame}")
            record(bridge,spindle,f"bridge_to_spindle_passage_frame_{frame}")
            record(housing,spindle,f"housing_to_spindle_bore_frame_{frame}")
            record(bridge,screw,f"bridge_to_lead_screw_bore_frame_{frame}")
            record(housing,screw,f"housing_to_lead_screw_frame_{frame}")
            for label in ("LOWER","UPPER"):
                outer=next(o for o in fixed_parts if o.get("topology_role")=="FIXED_BEARING_OUTER_RACE_PROXY" and o.get("row")==label)
                inner=next(o for o in rotor_parts if o.get("topology_role")=="ROTATING_BEARING_INNER_RACE_PROXY" and o.get("row")==label)
                record(outer,inner,f"{label.lower()}_bearing_outer_to_inner_race_frame_{frame}")
            outer_spacer=next(o for o in fixed_parts if o.get("topology_role")=="FIXED_OUTER_RACE_SPACER_PROXY")
            inner_spacer=next(o for o in rotor_parts if o.get("topology_role")=="ROTATING_INNER_RACE_SPACER_PROXY")
            record(outer_spacer,inner_spacer,f"outer_to_inner_spacer_frame_{frame}")

    exact_ok=all(row["clear"] for row in exact_rows)
    # All new bearing/arm parts are screened against drive and underbody envelopes.
    min_drive=float("inf");min_under=float("inf");drive_pairs=0;under_pairs=0;worst_drive=None;worst_under=None
    frame_summaries=[]
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame);bpy.context.view_layer.update()
        frame_drive=0;frame_under=0;frame_min_drive=float("inf");frame_min_under=float("inf")
        for module in modules:
            module_parts=fixed_by[module["rotor"]]+rotor_by[module["rotor"]]
            local_drive=drive_by_module[module["rotor"]]
            local_under=underbody_by_module[module["rotor"]]
            for obj in module_parts:
                obox=bounds_mm(obj)
                for drive_obj,dbox in local_drive:
                    gap=aabb_gap(obox,dbox);frame_min_drive=min(frame_min_drive,gap)
                    if gap<min_drive:min_drive=gap;worst_drive={"frame":frame,"part":obj.name,"obstacle":drive_obj.name,"gap_mm":round(gap,6)}
                    if aabb_overlap(obox,dbox):frame_drive+=1
                for obstacle in local_under:
                    gap=aabb_gap(obox,obstacle["bounds"]);frame_min_under=min(frame_min_under,gap)
                    if gap<min_under:min_under=gap;worst_under={"frame":frame,"part":obj.name,"obstacle":obstacle["id"],"gap_mm":round(gap,6)}
                    if aabb_overlap(obox,obstacle["bounds"]):frame_under+=1
        drive_pairs+=frame_drive;under_pairs+=frame_under
        frame_summaries.append({"frame":frame,"part_drive_aabb_pairs":frame_drive,"part_underbody_aabb_pairs":frame_under,
            "minimum_drive_gap_mm":round(frame_min_drive,6),"minimum_underbody_gap_mm":round(frame_min_under,6)})

    checks={
      "all_104_new_yaw_component_meshes_and_8_modified_yokes_closed_manifold_connected_positive":topology_ok and len(topology)==112,
      "all_8_yoke_risers_removed_and_spindle_passages_cut":all(y.get("solid_riser_web_removed") and y.get("rotary_spindle_passage_diameter_mm")==12.4 for y in yokes),
      "all_144_exact_interface_checks_clear_of_positive_intersection":len(exact_rows)==144 and exact_ok,
      "all_181_frames_clear_of_176_mecanum_drive_meshes_by_aabb":drive_pairs==0,
      "all_181_frames_clear_of_underbody_proxy_envelopes_by_aabb":under_pairs==0,
    }
    data={
      "schema_version":"1.0","study":"compact_v2_mecanum_yaw_bearing_cartridge_study_v1_validation",
      "status":"REOPENED_TWO_ROW_YAW_CARTRIDGE_GEOMETRY_SCREEN_PASSED_STUDY_ONLY" if all(checks.values()) else "YAW_CARTRIDGE_GEOMETRY_SCREEN_BLOCKED",
      "source_scene":str(SCENE.relative_to(ROOT)),"source_scene_sha256":sha256(SCENE),
      "build_report":str(BUILD.relative_to(ROOT)),"inventory":inventory,"mesh_quality":topology,
      "checks":checks,"all_checks_passed":all(checks.values()),"exact_interface_pairs":exact_rows,
      "exact_boolean_numerical_tolerance_mm3":0.01,
      "dynamic_summary":{"sampled_frames":scene.frame_end-scene.frame_start+1,"new_yaw_component_meshes":len(new_parts),
        "mecanum_drive_meshes":len(drive),"underbody_proxy_envelopes":len(underbody),
        "local_drive_candidates_per_yaw_module":{k:len(v) for k,v in drive_by_module.items()},
        "local_underbody_candidates_per_yaw_module":{k:len(v) for k,v in underbody_by_module.items()},
        "new_part_drive_aabb_pairs_all_frames":drive_pairs,"new_part_underbody_aabb_pairs_all_frames":under_pairs,
        "minimum_new_part_drive_aabb_gap_mm":round(min_drive,6),"minimum_new_part_underbody_aabb_gap_mm":round(min_under,6),
        "worst_drive_pair":worst_drive,"worst_underbody_pair":worst_under,"frame_summaries":frame_summaries},
      "limitations":["AABB collision-free results are geometric screening only and do not establish tolerance or dynamic clearance.",
        "The bearing rings and open housing sleeve are unselected geometric proxies, not a catalogue bearing or a rated support.",
        "Outer-race axial retention and housing retention on the bridge are not designed.",
        "No axial locking, preload, bearing life, moment capacity, shaft key/spline, fasteners or attachment strengths are checked.",
        "The root adapter pad does not yet define a complete fastener or beam-hole interface.",
        "The arm beam section morphs during yaw, so physical root compatibility remains open.",
        "No material, load, FEA, fatigue, physical testing, loaded motion, vehicle lift or manufacturing release is authorized."],
      "authorizations":{"rotary_bearing_selected":False,"spindle_selected":False,"axial_retention_approved":False,
        "bridge_attachment_approved":False,"arm_root_fasteners_selected":False,"yaw_drive_or_brake_selected":False,
        "structural_design_approved":False,"fea_authorized":False,"loaded_motion_authorized":False,
        "vehicle_lifting_authorized":False,"manufacturing_release_authorized":False},
      "outputs":{"validator":"simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_bearing_cartridge_study_v1.py",
        "report":str(OUTPUT.relative_to(ROOT))},
    }
    OUTPUT.parent.mkdir(parents=True,exist_ok=True);OUTPUT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("STATUS",data["status"],"CHECKS",sum(checks.values()),"/",len(checks),"EXACT",len(exact_rows),
          "DRIVE_AABB",drive_pairs,"UNDERBODY_AABB",under_pairs)
    print("MIN_CLEARANCES_MM",data["dynamic_summary"]["minimum_new_part_drive_aabb_gap_mm"],data["dynamic_summary"]["minimum_new_part_underbody_aabb_gap_mm"])
    for key,value in checks.items():print("CHECK",key,value)
    if not all(checks.values()):raise RuntimeError("Yaw cartridge validation did not pass")
    print("REPORT",OUTPUT)


if __name__=="__main__":main()
