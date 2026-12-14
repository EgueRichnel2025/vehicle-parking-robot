#!/usr/bin/env python3
"""Sampled exact triangle collision validation for the twin-rail guide concept."""
import bpy, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path("/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_twin_rail_captured_guide_study_v1.blend"
OUT=ROOT/"cad/reports/robot/front_arm_twin_rail_captured_guide_study_v1_collision_validation.json"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
scene=bpy.context.scene

INTERFACES={
 "I1":("Base","Stage_1"),
 "I2":("Stage_1","Stage_2"),
 "I3":("Stage_2","Stage_3"),
}
SIDES=("Left","Right")
FRAMES=(1,18,35,52,70)

def overlap(a,b,eps=1e-9):
 return all(a[i][0] <= b[i][1]+eps and b[i][0] <= a[i][1]+eps for i in range(3))

def bounds(points):
 return [(min(p[i] for p in points),max(p[i] for p in points)) for i in range(3)]

def tri_data(obj):
 mesh=obj.data
 mesh.calc_loop_triangles()
 points=[obj.matrix_world @ v.co for v in mesh.vertices]
 triangles=[]
 for tri in mesh.loop_triangles:
  ids=tri.vertices
  triangles.append((points[ids[0]],points[ids[1]],points[ids[2]]))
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
  axis.normalize()
  pa=[p.dot(axis) for p in a]; pb=[p.dot(axis) for p in b]
  if max(pa)<min(pb)-eps or max(pb)<min(pa)-eps:
   return False
 return True

def pair_check(a,b):
 ba,ta,va=tri_data(a); bb,tb,vb=tri_data(b)
 if not overlap(ba,bb):
  return {"aabb_overlap":False,"bvh_candidates":0,"exact_intersections":0}
 candidates=va.overlap(vb); hits=[]
 for i,j in candidates:
  if tri_intersect(ta[i],tb[j]):
   hits.append((i,j))
 return {"aabb_overlap":True,"bvh_candidates":len(candidates),
         "exact_intersections":len(hits),"examples":hits[:5]}

# Check the tube-to-tube nesting and child-to-host-liner interfaces at sampled extension states.
rows=[]; total_pairs=total_candidates=total_hits=0
for frame in FRAMES:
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

# Exact scene bounds for mechanical meshes only, with both stowed and deployed controls.
def mechanical_bounds(frame):
 scene.frame_set(frame); bpy.context.view_layer.update()
 points=[]
 for obj in bpy.data.objects:
  if obj.type!="MESH": continue
  if obj.name.startswith("TwinRail_") or obj.name.startswith("Guide_"):
   points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
 b=bounds(points)
 return {"frame":frame,"min_mm":[round(x[0]*1000,4) for x in b],
         "max_mm":[round(x[1]*1000,4) for x in b],
         "span_mm":[round(x[1]*1000-x[0]*1000,4) for x in b]}

stowed=mechanical_bounds(1)
deployed=mechanical_bounds(70)
report={
 "schema_version":"1.0","scene":str(SCENE),"status":"validated" if total_hits==0 else "collision_detected",
 "sampled_frames":list(FRAMES),"interfaces":list(INTERFACES),
 "pair_checks":total_pairs,"bvh_candidates":total_candidates,
 "exact_triangle_intersections":total_hits,"collision_free":total_hits==0,
 "bounds":{"stowed":stowed,"deployed":deployed},
 "excluded_checks":[
  "Crosshead/rail butt joints are intended mating interfaces and are not included in this pair audit.",
  "Guide pads are checked against their corresponding child rail only; adjacent-stage, noncorresponding clearances are not included.",
  "No vehicle, suspension, chassis, cables, actuators, neighbouring arms or ground obstacles are loaded in this separate scene.",
  "Only five discrete keyframes are sampled; continuous motion between frames is not proven."
 ],
 "rows":rows
}
OUT.write_text(json.dumps(report,indent=2),encoding="utf-8")
print("STATUS",report["status"])
print("FRAMES",FRAMES,"PAIR_CHECKS",total_pairs,"BVH_CANDIDATES",total_candidates,"EXACT_HITS",total_hits)
print("STOWED_BOUNDS_MM",stowed)
print("DEPLOYED_BOUNDS_MM",deployed)
if total_hits:
 for row in rows:
  if row.get("exact_intersections",0): print("HIT",row)
