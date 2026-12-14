#!/usr/bin/env python3
"""Exact sampled mesh checks for the independent twin-rail V2 study."""
import bpy, json
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v3.blend"
OUT=ROOT/"cad/reports/robot/front_arm_twin_rail_captured_guide_study_v3_collision_validation.json"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
scene=bpy.context.scene
INTERFACES={"I1":("Base","Stage_1"),"I2":("Stage_1","Stage_2"),"I3":("Stage_2","Stage_3")}
SIDES=("Left","Right")
CORE_FRAMES=(1,10,18,27,35,44,52,61,70)
RETENTION_FRAMES=tuple(range(1,71))

def overlap(a,b,eps=1e-9):
 return all(a[i][0] <= b[i][1]+eps and b[i][0] <= a[i][1]+eps for i in range(3))
def bounds(points):
 return [(min(p[i] for p in points),max(p[i] for p in points)) for i in range(3)]
def tri_data(obj):
 mesh=obj.data; mesh.calc_loop_triangles()
 points=[obj.matrix_world @ v.co for v in mesh.vertices]
 triangles=[]
 for tri in mesh.loop_triangles:
  ids=tri.vertices; triangles.append((points[ids[0]],points[ids[1]],points[ids[2]]))
 flat=[p for tri in triangles for p in tri]
 faces=[(3*i,3*i+1,3*i+2) for i in range(len(triangles))]
 tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
 return bounds(points),triangles,tree
def tri_intersect(a,b,eps=1e-8):
 ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
 eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
 na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
 axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
 for axis in axes:
  if axis.length_squared<1e-18: continue
  axis.normalize(); pa=[p.dot(axis) for p in a]; pb=[p.dot(axis) for p in b]
  if max(pa)<min(pb)-eps or max(pb)<min(pa)-eps: return False
 return True
def pair_check(a,b):
 ba,ta,va=tri_data(a); bb,tb,vb=tri_data(b)
 if not overlap(ba,bb): return {"aabb_overlap":False,"bvh_candidates":0,"exact_intersections":0}
 candidates=va.overlap(vb); hits=[]
 for i,j in candidates:
  if tri_intersect(ta[i],tb[j]): hits.append((i,j))
 return {"aabb_overlap":True,"bvh_candidates":len(candidates),"exact_intersections":len(hits),"examples":hits[:3]}

rows=[]; total_pairs=total_candidates=total_hits=0
# Core nested profile / guide-pad interfaces at 9 motion states.
for frame in CORE_FRAMES:
 scene.frame_set(frame); bpy.context.view_layer.update()
 for ident,(host,child) in INTERFACES.items():
  for side in SIDES:
   host_obj=bpy.data.objects[f"TwinRail_{host}_{side}"]
   child_obj=bpy.data.objects[f"TwinRail_{child}_{side}"]
   result=pair_check(host_obj,child_obj)
   rows.append({"frame":frame,"interface":ident,"side":side,"pair":"host_RHS_vs_child_RHS",**result})
   total_pairs+=1; total_candidates+=result["bvh_candidates"]; total_hits+=result["exact_intersections"]
   pads=[o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith(f"Guide_{ident}_{side}_")]
   for pad in pads:
    result=pair_check(child_obj,pad)
    rows.append({"frame":frame,"interface":ident,"side":side,"pair":"child_RHS_vs_host_guide_pad","pad":pad.name,**result})
    total_pairs+=1; total_candidates+=result["bvh_candidates"]; total_hits+=result["exact_intersections"]
   # Cassette inserts, backers, clips and low-profile fastener heads in the same track.
   cassette_parts=[o for o in bpy.data.objects if o.type=="MESH"
                   and o.name.startswith(f"Cassette_{ident}_{side}_")
                   and not o.name.endswith("_External_Doubler_1")
                   and not o.name.endswith("_External_Doubler_2")]
   for part in cassette_parts:
    result=pair_check(child_obj,part)
    rows.append({"frame":frame,"interface":ident,"side":side,
                 "pair":"moving_RHS_vs_cassette_component","component":part.name,**result})
    total_pairs+=1; total_candidates+=result["bvh_candidates"]; total_hits+=result["exact_intersections"]

# Full 70-frame sweep of each retention lug against host slot rails and endpoint stops.
retention_pairs=retention_candidates=retention_hits=0
for frame in RETENTION_FRAMES:
 scene.frame_set(frame); bpy.context.view_layer.update()
 for ident,(host,child) in INTERFACES.items():
  lug=bpy.data.objects[f"Retention_{ident}_Moving_Lug"]
  obstacles=[bpy.data.objects[f"Retention_{ident}_Host_SlotRail_Upper"],
             bpy.data.objects[f"Retention_{ident}_Host_SlotRail_Lower"],
             bpy.data.objects[f"Retention_{ident}_Host_EndStop_Stowed"],
             bpy.data.objects[f"Retention_{ident}_Host_EndStop_Deployed"]]
  for obstacle in obstacles:
   result=pair_check(lug,obstacle)
   rows.append({"frame":frame,"interface":ident,"pair":"moving_lug_vs_retention_cage","obstacle":obstacle.name,**result})
   retention_pairs+=1; retention_candidates+=result["bvh_candidates"]; retention_hits+=result["exact_intersections"]

# Check the lug centre aligns with its host-side endpoint datum at both end states.
alignment=[]
for frame,state in ((1,"Stowed"),(70,"Deployed")):
 scene.frame_set(frame); bpy.context.view_layer.update()
 for ident in INTERFACES:
  lug=bpy.data.objects[f"Retention_{ident}_Moving_Lug"]
  datum=bpy.data.objects[f"Retention_{ident}_PinAxisReference_{state}"]
  lug_centre=lug.matrix_world @ Vector((-0.048,0.0,0.0))
  error=(lug_centre-datum.matrix_world.translation).length*1000
  alignment.append({"frame":frame,"interface":ident,"state":state,"centre_error_mm":error})

def mechanical_bounds(frame):
 scene.frame_set(frame); bpy.context.view_layer.update(); points=[]
 for obj in bpy.data.objects:
  if obj.type!="MESH": continue
  if obj.name.startswith(("TwinRail_","Guide_","Retention_","Cassette_")):
   points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
 b=bounds(points)
 return {"frame":frame,"min_mm":[round(x[0]*1000,4) for x in b],
  "max_mm":[round(x[1]*1000,4) for x in b],
  "span_mm":[round(x[1]*1000-x[0]*1000,4) for x in b]}
stowed=mechanical_bounds(1); deployed=mechanical_bounds(70)
all_hits=total_hits+retention_hits
max_alignment=max((x["centre_error_mm"] for x in alignment),default=0.0)
guide_objects=[o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith("Guide_")]
tagged_guide_objects=[o for o in guide_objects if o.get("material_candidate")=="igus iglide G (previously G300)"
                     and o.get("material_status")=="preliminary_candidate_not_approved"
                     and o.get("flat_pad_qualification","").startswith("not_confirmed")]
cassette_objects=[o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith("Cassette_")]
backers=[o for o in cassette_objects if o.get("component")=="0.30mm_backing_sheet"]
side_lips=[o for o in cassette_objects if o.get("component")=="recessed_edge_capture_lip"]
keepers=[o for o in cassette_objects if o.get("component")=="insert_axial_keeper"]
fastener_heads=[o for o in cassette_objects if o.get("component")=="M3_countersunk_fastener_head"]
doublers=[o for o in cassette_objects if o.get("component")=="external_M3_tapped_wall_doubler"]
cassette_ids={o.get("cassette_id") for o in cassette_objects if o.get("cassette_id")}
cassette_metadata_ok=(len(guide_objects)==48 and len(tagged_guide_objects)==48
 and len(backers)==48 and len(side_lips)==96 and len(keepers)==96
 and len(fastener_heads)==96 and len(doublers)==96 and len(cassette_ids)==12)
report={
 "schema_version":"1.0","scene":str(SCENE),
 "status":"validated_sampled_geometry" if all_hits==0 and max_alignment<1e-3 and cassette_metadata_ok else "issues_detected",
 "guide_pad_material_metadata_audit":{
  "guide_pad_mesh_objects":len(guide_objects),
  "candidate_metadata_complete_objects":len(tagged_guide_objects),
  "candidate_grade":"igus iglide G (previously G300)",
  "status":"all_pads_tagged_as_unapproved_candidate" if len(guide_objects)==48 and len(tagged_guide_objects)==48 else "metadata_incomplete"
 },
 "guide_cassette_component_audit":{
  "cassette_groups":len(cassette_ids),"backing_sheets":len(backers),
  "recessed_edge_lips":len(side_lips),"end_keepers":len(keepers),
  "M3_countersunk_fastener_heads":len(fastener_heads),
  "external_M3_tapped_doublers":len(doublers),
  "status":"expected_component_counts_present" if cassette_metadata_ok else "component_count_mismatch"
 },
 "core_sampled_frames":list(CORE_FRAMES),"retention_sweep_frame_range":[1,70],
 "retention_frame_count":len(RETENTION_FRAMES),
 "core_pair_checks":total_pairs,"core_bvh_candidates":total_candidates,"core_exact_intersections":total_hits,
 "retention_pair_checks":retention_pairs,"retention_bvh_candidates":retention_candidates,
 "retention_exact_intersections":retention_hits,"total_exact_intersections":all_hits,
 "endpoint_alignment":alignment,"max_endpoint_alignment_error_mm":max_alignment,
 "bounds":{"stowed":stowed,"deployed":deployed},
 "nominal_envelope_limits_mm":{"maximum_pair_width_mm":160.0,"maximum_height_mm":90.0},
 "envelope_headroom_mm":{
  "stowed_Y":160.0-stowed["span_mm"][1],"stowed_Z":90.0-stowed["span_mm"][2],
  "deployed_Y":160.0-deployed["span_mm"][1],"deployed_Z":90.0-deployed["span_mm"][2]
 },
 "excluded_checks":[
  "Crosshead-to-rail distal butt contacts, tie-web-to-inner-wall weld lands, and lug-neck-to-yoke contact are intentional joint interfaces and are not collision-tested.",
  "Cassette backing sheets, lips, end keepers and low-profile heads are checked against the moving child RHS. Their intentional attachments to the host wall/backing sheet and external doublers are not collision pairs.",
  "External tapped doublers are attached to the host RHS by conceptual welds; weld size, pull-out and wall net-section strength are not analysed.",
  "Retention slot rails/end stops are checked against their moving lug, not against their conceptual weld interfaces on the host rails.",
  "No pin, pin receiver, actuator, weld geometry, fastener or end-stop impact rating is defined.",
  "Only the nested rail/liner interfaces and the moving retention lug/cage are checked; external robot, vehicle, suspension, cables and terminal mechanisms are not present.",
  "Core interfaces are sampled at nine keyframes; the retention lug/cage is checked at all 70 integer frames, not continuously between frames."
 ],
 "rows":rows}
OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("STATUS",report["status"])
print("CORE",total_pairs,"pairs",total_candidates,"BVH candidates",total_hits,"exact intersections")
print("RETENTION",retention_pairs,"pairs",retention_candidates,"BVH candidates",retention_hits,"exact intersections")
print("ALIGNMENT_MAX_MM",max_alignment)
print("STOWED_BOUNDS",stowed)
print("DEPLOYED_BOUNDS",deployed)
if all_hits or max_alignment>=1e-3:
 for row in rows:
  if row.get("exact_intersections",0): print("HIT",row)
