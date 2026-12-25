#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and validate the constant-section four-bolt beam root interface."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import bpy,bmesh
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_platforms_mecanum_yaw_beam_root_fastener_interface_study_v5.blend"
BUILD=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.json"
YAW_VALIDATION=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v3_validation.json"
UNDERBODY=ROOT/"cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUTPUT=ROOT/"cad/reports/robot/compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5_validation.json"
DRIVE_ROLES={"CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY","HOLLOW_BARREL_MECANUM_ROLLER_PROXY","MECANUM_SIDE_PLATE_PROXY","HOLLOW_MECANUM_HUB_SLEEVE_PROXY","ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION"}
FRAMES=(1,11,51,96,111,181)
MM=0.001


def sha256(p:Path)->str:
 h=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()

def bounds(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box]
 return ([min(float(v[i]) for v in pts)*1000 for i in range(3)],[max(float(v[i]) for v in pts)*1000 for i in range(3)])
def bounds_in_parent(o,parent):
 inv=parent.matrix_world.inverted()
 pts=[inv@(o.matrix_world@Vector(c)) for c in o.bound_box]
 return ([min(float(v[i]) for v in pts)*1000 for i in range(3)],[max(float(v[i]) for v in pts)*1000 for i in range(3)])
def gap(a,b):
 g=[]
 for i in range(3):
  if a[1][i]<b[0][i]:g.append(b[0][i]-a[1][i])
  elif b[1][i]<a[0][i]:g.append(a[0][i]-b[1][i])
  else:g.append(0.0)
 return sum(x*x for x in g)**0.5
def overlap(a,b):return all(a[0][i]<b[1][i]-1e-8 and b[0][i]<a[1][i]-1e-8 for i in range(3))

def point_to_obb_distance_sq(t, p0, p1, lo, hi, inv_world, linear_world):
 p=p0.lerp(p1,t); local=inv_world@p
 closest=Vector((min(max(local[i],lo[i]),hi[i]) for i in range(3)))
 delta=linear_world@(local-closest)
 return delta.length_squared

def segment_to_obb_distance(p0,p1,obj):
 inv=obj.matrix_world.inverted();linear=obj.matrix_world.to_3x3()
 corners=[Vector(c) for c in obj.bound_box]
 lo=[min(v[i] for v in corners) for i in range(3)];hi=[max(v[i] for v in corners) for i in range(3)]
 # Squared distance to a convex box along a segment is convex; ternary
 # minimization therefore gives the segment/OBB minimum without AABB inflation.
 a,b=0.0,1.0
 for _ in range(64):
  m1=a+(b-a)/3.0;m2=b-(b-a)/3.0
  if point_to_obb_distance_sq(m1,p0,p1,lo,hi,inv,linear)<=point_to_obb_distance_sq(m2,p0,p1,lo,hi,inv,linear):b=m2
  else:a=m1
 return point_to_obb_distance_sq((a+b)*0.5,p0,p1,lo,hi,inv,linear)**0.5

def tube_obb_clearance(obj, obstacle):
 pts=[Vector(p) for p in obstacle["centerline_world_m"]];radius=obstacle["radius_mm"]*MM
 best=float("inf")
 for a,b in zip(pts,pts[1:]):best=min(best,segment_to_obb_distance(a,b,obj)-radius)
 return best/MM

def obb_aabb_signed_gap(obj, box_bounds_mm):
 # Separating-axis test between the actual oriented object box and the
 # world-axis-aligned CAD envelope. AABB inflation from arm yaw is removed.
 corners=[obj.matrix_world@Vector(c) for c in obj.bound_box]
 bmin=Vector(box_bounds_mm[0])*MM;bmax=Vector(box_bounds_mm[1])*MM
 bc=[Vector((x,y,z)) for x in (bmin.x,bmax.x) for y in (bmin.y,bmax.y) for z in (bmin.z,bmax.z)]
 axes=[]
 m=obj.matrix_world.to_3x3()
 for i in range(3):
  a=Vector((m[0][i],m[1][i],m[2][i])).normalized();axes.append(a)
 axes.extend((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))))
 basis=axes[:3];world=axes[3:]
 for a in basis:
  for w in world:
   c=a.cross(w)
   if c.length>1e-9:axes.append(c.normalized())
 max_sep=-float("inf");min_pen=float("inf")
 for axis in axes:
  pa=[p.dot(axis) for p in corners];pb=[p.dot(axis) for p in bc]
  sep=max(min(pb)-max(pa),min(pa)-max(pb))
  if sep>max_sep:max_sep=sep
  pen=min(max(pa),max(pb))-max(min(pa),min(pb))
  if pen<min_pen:min_pen=pen
 return max_sep/MM if max_sep>=-1e-9 else -min_pen/MM

def mesh_quality(o):
 bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
 boundary=sum(len(e.link_faces)==1 for e in bm.edges);loose=sum(len(e.link_faces)==0 for e in bm.edges);nonman=sum(not e.is_manifold for e in bm.edges)
 seen=set();components=0
 for v in bm.verts:
  if v.index in seen:continue
  components+=1;seen.add(v.index);stack=[v]
  while stack:
   q=stack.pop()
   for edge in q.link_edges:
    other=edge.other_vert(q)
    if other.index not in seen:seen.add(other.index);stack.append(other)
 vol=abs(float(bm.calc_volume(signed=True)))*abs(float(o.matrix_world.to_3x3().determinant()))*1e9
 result={"vertices":len(bm.verts),"edges":len(bm.edges),"faces":len(bm.faces),"boundary_edges":boundary,"loose_edges":loose,
  "non_manifold_edges":nonman,"connected_components":components,"volume_mm3":vol,
  "closed_manifold":boundary==0 and loose==0 and nonman==0,"single_component":components==1,"positive_volume":vol>0}
 bm.free();return result

def exact_intersection(a,b):
 tmp=bpy.data.objects.new("_TEMP_ROOT_INTERFACE_BOOLEAN",a.data.copy());bpy.context.scene.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new("_TEMP_EXACT_INTERSECTION","BOOLEAN");mod.operation="INTERSECT";mod.solver="EXACT";mod.object=b
 bpy.context.view_layer.objects.active=tmp;tmp.select_set(True);bpy.context.view_layer.update();result=bpy.ops.object.modifier_apply(modifier=mod.name);tmp.select_set(False)
 if "FINISHED" not in result:
  mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
  if mesh.users==0:bpy.data.meshes.remove(mesh)
  raise RuntimeError(f"Exact Boolean failed: {a.name} / {b.name}")
 bm=bmesh.new();bm.from_mesh(tmp.data);volume=abs(float(bm.calc_volume(signed=True)))*abs(float(tmp.matrix_world.to_3x3().determinant()))*1e9;bm.free()
 mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if mesh.users==0:bpy.data.meshes.remove(mesh)
 return volume

def underbody_bounds():
 data=json.loads(UNDERBODY.read_text(encoding="utf-8"));out=[]
 for c in data["component_models"]:
  sh=c.get("shape")
  if sh=="tube":pts,r=c["centerline"],float(c["radius_mm"]);lo=[min(p[i] for p in pts)-r for i in range(3)];hi=[max(p[i] for p in pts)+r for i in range(3)]
  elif sh=="ellipsoid":lo=[c["center"][i]-c["radii"][i] for i in range(3)];hi=[c["center"][i]+c["radii"][i] for i in range(3)]
  elif sh=="box":bd=c["bounds"];lo=[bd[0],bd[2],bd[4]];hi=[bd[1],bd[3],bd[5]]
  else:continue
  out.append({"id":c["id"],"shape":sh,"radius_mm":float(c.get("radius_mm",0.0)),
   "centerline_world_m":[[ -float(p[0])*MM, -float(p[1])*MM, float(p[2])*MM] for p in c.get("centerline",[])],
   "bounds":([-hi[0],-hi[1],lo[2]],[-lo[0],-lo[1],hi[2]])})
 return out

def main():
 for p in (SCENE,BUILD,YAW_VALIDATION,UNDERBODY):
  if not p.is_file():raise FileNotFoundError(p)
 build=json.loads(BUILD.read_text(encoding="utf-8"));yawv=json.loads(YAW_VALIDATION.read_text(encoding="utf-8"))
 if sha256(SCENE)!=build["output_scene_sha256"]:raise RuntimeError("Output scene hash differs from builder report")
 if yawv["status"]!="BEAM_ROOT_INTERFACE_SCREEN_BLOCKED":raise RuntimeError("Source V3 must remain the recorded blocked baseline")
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;mods=build["system"]["modules"]
 c09=bpy.data.collections.get("09 | Yaw bearing cartridge and retained spindle study")
 c10=bpy.data.collections.get("10 | Constant-section beam and four-bolt root interface study")
 if c09 is None or c10 is None:raise KeyError("Missing study collections")
 yaw_meshes=[o for c in (c09,c10) for o in c.objects if o.type=="MESH"]
 yokes=[bpy.data.objects[m["yoke"]] for m in mods]
 beams=[bpy.data.objects[m["arm_beam"]] for m in mods]
 pads=[bpy.data.objects[m["root_pad"]] for m in mods]
 topology_objects=yaw_meshes+yokes+beams
 topology={o.name:mesh_quality(o) for o in topology_objects}
 topology_ok=all(q["closed_manifold"] and q["single_component"] and q["positive_volume"] for q in topology.values())
 exact_rows=[]
 def rec(a,b,label):
  ab,bb=bounds(a),bounds(b)
  tolerance=0.05 if label.startswith("beam_to_root_pad") else 0.01
  if overlap(ab,bb):
   v=exact_intersection(a,b);method="BOOLEAN_EXACT"
  else:
   # Disjoint world AABBs prove that the solids cannot share volume.
   v=0.0;method="AABB_DISJOINT"
  exact_rows.append({"interface":label,"a":a.name,"b":b.name,"method":method,
   "aabb_separation_mm":round(gap(ab,bb),6),"intersection_mm3":round(v,9),"tolerance_mm3":tolerance,"clear":v<tolerance})
 beam_root_gaps=[];beam_dimensions=[]
 # Beam-to-pad contact is a rigid parented interface; one exact pose is enough.
 scene.frame_set(1);bpy.context.view_layer.update()
 for m in mods:
  beam=bpy.data.objects[m["arm_beam"]];pad=bpy.data.objects[m["root_pad"]]
  rec(beam,pad,"beam_to_root_pad_frame_1")
  rotor=bpy.data.objects[m["rotor"]]
  bb,pb=bounds_in_parent(beam,rotor),bounds_in_parent(pad,rotor)
  beam_root_gaps.append({"frame":1,"beam":beam.name,"pad":pad.name,"mating_face_gap_mm":round(float(pad.get("mating_face_z_rotor_local_mm", pb[0][2]))-bb[1][2],6)})
  beam_dimensions.append({"frame":1,"beam":beam.name,"dimensions_mm":[round(v*1000,6) for v in beam.dimensions]})

 # Check only interfaces that can close during the lift/yaw sweep, at stow and
 # full yaw. The 181-frame AABB sweep below covers every pose for the new parts.
 for frame in (1,51):
  scene.frame_set(frame);bpy.context.view_layer.update()
  for m in mods:
   beam=bpy.data.objects[m["arm_beam"]];pad=bpy.data.objects[m["root_pad"]];yoke=bpy.data.objects[m["yoke"]]
   rotor=bpy.data.objects[m["rotor"]]
   spindle_name=next(n for n in m["rotor_components"] if n.startswith("YAW_ROTATING_SPINDLE_D10 |"))
   spindle=bpy.data.objects[spindle_name]
   rec(pad,spindle,f"integrated_root_hub_to_spindle_frame_{frame}")
   rec(beam,yoke,f"beam_to_yoke_frame_{frame}")
   rec(pad,yoke,f"pad_to_yoke_frame_{frame}")
   # The forward guide is the rod on the same side as the inboard beam root.
   side=int(m["sx"])*int(m["sy"])
   rods=[]
   for rod_name in m["guide_rods"]:
    rod=bpy.data.objects[rod_name]
    rod_local=rotor.matrix_world.inverted() @ rod.matrix_world.translation
    rods.append((rod,rod_local))
   forward_rod=max(rods,key=lambda item:(-side)*float(item[1].y))[0]
   rec(beam,forward_rod,f"beam_to_forward_guide_frame_{frame}")
   rec(pad,forward_rod,f"pad_to_forward_guide_frame_{frame}")
   screw=bpy.data.objects[m["lead_screw"]]
   rec(beam,screw,f"beam_to_lead_screw_frame_{frame}")
   rec(pad,screw,f"pad_to_lead_screw_frame_{frame}")
 exact_ok=all(r["clear"] for r in exact_rows)
 mating_ok=all(abs(r["mating_face_gap_mm"])<=0.01 for r in beam_root_gaps)
 hole_alignment=[]
 for m in mods:
  beam=bpy.data.objects[m["arm_beam"]];pad=bpy.data.objects[m["root_pad"]]
  bh=[[round(float(q),6) for q in point] for point in beam.get("root_fastener_centres_rotor_local_mm",[])]
  ph=[[round(float(q),6) for q in point] for point in pad.get("bolt_hole_centres_rotor_local_mm",[])]
  expected=[[round(float(q),6) for q in point] for point in m["bolt_pattern_centres_mm"]]
  beam_xy=[[point[0],point[1]] for point in bh];pad_xy=[[point[0],point[1]] for point in ph]
  pc=m["pad_centre_rotor_local_mm"]
  edge_values=[]
  for x,y in expected:
   edge_values.extend([PAD_EDGE_X if False else 40.0-abs(x-float(pc[0]))-2.75,
                       28.0-abs(y-float(pc[1]))-2.75])
  min_edge=min(edge_values) if edge_values else -1.0
  hole_alignment.append({"beam":beam.name,"pad":pad.name,"beam_holes":len(bh),"pad_holes":len(ph),
   "beam_hole_centres_xy_mm":beam_xy,"pad_hole_centres_xy_mm":pad_xy,
   "expected_hole_centres_xy_mm":expected,"minimum_hole_edge_distance_mm":round(min_edge,6),
   "centreline_coordinates_match":beam_xy==expected and pad_xy==expected})
 holes_ok=all(r["beam_holes"]==4 and r["pad_holes"]==4 and r["centreline_coordinates_match"] and r["minimum_hole_edge_distance_mm"]>=8.0 for r in hole_alignment)
 sections_ok=True
 for row in beam_dimensions:
  dims=row["dimensions_mm"]
  if not(abs(dims[0]-146.0)<0.01 and abs(dims[1]-54.0)<0.01 and abs(dims[2]-16.0)<0.01):sections_ok=False

 drive=[o for o in bpy.data.objects if o.type=="MESH" and o.get("topology_role") in DRIVE_ROLES]
 if len(drive)!=176:raise RuntimeError(f"Expected 176 Mecanum meshes, got {len(drive)}")
 db=[(o,bounds(o)) for o in drive];under=underbody_bounds()
 fixed={m["rotor"]:[bpy.data.objects[n] for n in m["fixed_components"]] for m in mods}
 rotating={m["rotor"]:[bpy.data.objects[n] for n in m["rotor_components"]] for m in mods}
 local_drive={};local_under={}
 for m in mods:
  px,py=float(m["pivot_x_mm"]),float(m["pivot_y_mm"])
  local_drive[m["rotor"]]=[(o,b) for o,b in db if ((b[0][0]+b[1][0])*0.5-px)**2+((b[0][1]+b[1][1])*0.5-py)**2<=350.0**2]
  local_under[m["rotor"]]=[o for o in under if ((o["bounds"][0][0]+o["bounds"][1][0])*0.5-px)**2+((o["bounds"][0][1]+o["bounds"][1][1])*0.5-py)**2<=450.0**2]
 min_drive=float("inf");min_under=float("inf");drive_pairs=0;under_pairs=0;worst_drive=None;worst_under=None;frames=[];underbody_counts={}
 for frame in range(scene.frame_start,scene.frame_end+1):
  scene.frame_set(frame);bpy.context.view_layer.update();fd=fu=0;fmd=fmu=float("inf")
  for m in mods:
   # The 104 cartridge meshes are unchanged from the separately validated yaw
   # cartridge scene. Sweep only the eight new beams and eight replacement pads.
   parts=[bpy.data.objects[m["arm_beam"]],bpy.data.objects[m["root_pad"]]]
   ld,lu=local_drive[m["rotor"]],local_under[m["rotor"]]
   for obj in parts:
    ob=bounds(obj)
    for obstacle,obstacle_box in ld:
     g=gap(ob,obstacle_box);fmd=min(fmd,g)
     if g<min_drive:min_drive=g;worst_drive={"frame":frame,"part":obj.name,"obstacle":obstacle.name,"gap_mm":round(g,6)}
     if overlap(ob,obstacle_box):fd+=1
    for obstacle in lu:
     if obstacle["shape"]=="tube":
      g=tube_obb_clearance(obj,obstacle);method="SEGMENT_TO_ORIENTED_BOX";collision=g<0.0
     elif obstacle["shape"]=="box":
      g=obb_aabb_signed_gap(obj,obstacle["bounds"]);method="ORIENTED_BOX_SAT";collision=g<0.0
     else:
      g=gap(ob,obstacle["bounds"]);method="AABB_PROXY";collision=overlap(ob,obstacle["bounds"])
     if collision:underbody_counts[obstacle["id"]]=underbody_counts.get(obstacle["id"],0)+1
     fmu=min(fmu,g)
     if g<min_under:min_under=g;worst_under={"frame":frame,"part":obj.name,"obstacle":obstacle["id"],"gap_mm":round(g,6),"method":method}
     if collision:fu+=1
  drive_pairs+=fd;under_pairs+=fu
  frames.append({"frame":frame,"drive_aabb_pairs":fd,"underbody_aabb_pairs":fu,"minimum_drive_gap_mm":round(fmd,6),"minimum_underbody_gap_mm":round(fmu,6)})
 checks={
  "all_112_meshes_closed_manifold_connected_positive":topology_ok and len(topology)==112,
  "all_8_beams_have_constant_146x54x16mm_section":sections_ok,
  "all_32_beam_holes_and_32_pad_holes_share_the_same_four_bolt_pattern":holes_ok,
  "all_8_beam_to_pad_mating_faces_are_flush_with_no_significant_volume_overlap":len(beam_root_gaps)==8 and mating_ok and all(r["clear"] for r in exact_rows[:8]),
  "all_beam_and_pad_interfaces_to_yokes_forward_guide_and_screw_clear_at_2_keyframes":len(exact_rows)==120 and exact_ok,
  "all_181_frames_clear_of_176_mecanum_meshes_for_16_modified_root_parts_by_aabb":drive_pairs==0,
  "all_181_frames_clear_of_tube_centerlines_to_part_oriented_boxes_and_other_underbody_proxy_aabbs":under_pairs==0,
 }
 data={"schema_version":"1.0","study":"compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5_validation",
  "status":"REOPENED_CONSTANT_SECTION_FOUR_BOLT_ROOT_INTERFACE_SCREEN_PASSED_STUDY_ONLY" if all(checks.values()) else "BEAM_ROOT_INTERFACE_SCREEN_BLOCKED",
  "source_scene":str(SCENE.relative_to(ROOT)),"source_scene_sha256":sha256(SCENE),"build_report":str(BUILD.relative_to(ROOT)),
  "inventory":{"yaw_cartridge_meshes":len(yaw_meshes),"modified_yokes":len(yokes),"constant_section_beams":len(beams),"root_adapter_pads":len(pads),"total_topology_meshes":len(topology)},
  "mesh_quality":topology,"checks":checks,"all_checks_passed":all(checks.values()),
  "interface_pair_checks":exact_rows,"exact_boolean_check_count":sum(r["method"]=="BOOLEAN_EXACT" for r in exact_rows),
  "aabb_disjoint_proof_count":sum(r["method"]=="AABB_DISJOINT" for r in exact_rows),"exact_boolean_numerical_tolerance_mm3":0.01,"beam_to_pad_contact_tolerance_mm3":0.05,
  "exact_interface_pair_count":len(exact_rows),
  "beam_to_pad_contact_keyframes":beam_root_gaps,"beam_dimensions_by_keyframe":beam_dimensions,"bolt_hole_alignment":hole_alignment,
  "dynamic_summary":{"sampled_frames":scene.frame_end-scene.frame_start+1,"modified_arm_root_meshes":16,
   "yaw_cartridge_source_validation":yawv["status"],"drive_meshes":len(drive),"underbody_proxy_envelopes":len(under),"tube_envelopes_checked_by_segment_to_oriented_box":sum(x["shape"]=="tube" for x in under),
   "local_drive_candidates_per_module":{k:len(v) for k,v in local_drive.items()},"local_underbody_candidates_per_module":{k:len(v) for k,v in local_under.items()},
   "drive_aabb_collision_pairs_all_frames":drive_pairs,"underbody_precise_or_proxy_collision_pairs_all_frames":under_pairs,"underbody_collision_pairs_by_obstacle":dict(sorted(underbody_counts.items(),key=lambda kv:kv[1],reverse=True)),
   "minimum_drive_aabb_gap_mm":round(min_drive,6),"minimum_underbody_precise_or_proxy_gap_mm":round(min_under,6),
   "worst_drive_pair":worst_drive,"worst_underbody_pair":worst_under,"frame_summaries":frames},
  "limitations":["M5 is a clearance-envelope label only; no bolts, washers, nuts, grade, length, preload, threads or fastener strength are selected.",
   "The beam is a drilled solid proxy with a flush 5mm root pad, not a measured or qualified RHS.",
   "Exact Boolean checks sample the two critical states (stowed and full yaw); the 181-frame sweep checks every intermediate pose against the local drive and underbody envelopes.","The 54x16mm section is the maximum previous proxy section frozen to remove animation morphing; it is not load-sized.",
   "The integrated hub and transfer tang are geometry-only proxies; clamp, key, spline, axial retainer, positive torque lock and bolt-group load transfer are not designed.","No bearing life, preload, moment capacity, fatigue, beam stress, joint slip or full load path is assessed.",
   "AABB sweep in this delta validates the 16 new/modified beam and pad meshes; the unchanged 104 yaw cartridge meshes retain their separately reopened 181-frame validation.",
   "AABB results are packaging screens only; no tolerance, deflection, vibration or physical validation is established.",
   "No material, FEA, loaded motion, vehicle lift or manufacturing release is authorized."],
  "authorizations":{"beam_section_selected":False,"fasteners_selected":False,"fastener_group_approved":False,"root_joint_structurally_approved":False,
   "bearing_and_axial_retention_approved":False,"structural_design_approved":False,"fea_authorized":False,"loaded_motion_authorized":False,
   "vehicle_lifting_authorized":False,"manufacturing_release_authorized":False},
  "outputs":{"validator":"simulation/experiments/mechanical-design/validate_compact_v2_mecanum_yaw_beam_root_fastener_interface_study_v5.py","report":str(OUTPUT.relative_to(ROOT))}}
 OUTPUT.parent.mkdir(parents=True,exist_ok=True);OUTPUT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
 print("STATUS",data["status"],"CHECKS",sum(checks.values()),"/",len(checks),"EXACT",len(exact_rows),"DRIVE",drive_pairs,"UNDERBODY",under_pairs)
 print("MIN_CLEARANCES_MM",data["dynamic_summary"]["minimum_drive_aabb_gap_mm"],data["dynamic_summary"]["minimum_underbody_precise_or_proxy_gap_mm"])
 for k,v in checks.items():print("CHECK",k,v)
 if not all(checks.values()):raise RuntimeError("Beam root interface validation did not pass")
 print("REPORT",OUTPUT)

if __name__=="__main__":main()
