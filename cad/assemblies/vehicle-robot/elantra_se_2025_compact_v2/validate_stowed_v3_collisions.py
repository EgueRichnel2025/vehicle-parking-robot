import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v3.blend"
OUT=ROOT/"cad/reports/robot/wheel_contact_shoes_stowed_v3_collision_validation.json"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))

def tri_data(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 tris=[]
 for p in o.data.polygons:
  ids=list(p.vertices)
  for k in range(1,len(ids)-1):
   tris.append((vs[ids[0]],vs[ids[k]],vs[ids[k+1]]))
 flat=[v for t in tris for v in t]
 faces=[list(range(3*i,3*i+3)) for i in range(len(tris))]
 tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
 return tris,tree

def triangle_intersect(a,b,eps=1e-8):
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

shoes=[o for o in bpy.data.objects if o.type=="MESH" and "_Stowed_Contact_" in o.name]
robot=[o for o in bpy.data.objects if o.type=="MESH" and "_Compact_v2_retracted_" in o.name]
# Cache triangle trees once.
cache={o.name:tri_data(o) for o in shoes+robot}
results=[]
for shoe in shoes:
 st,stree=cache[shoe.name]
 for other in robot:
  ot,otree=cache[other.name]
  candidates=stree.overlap(otree)
  exact=[]
  for i,j in candidates:
   if triangle_intersect(st[i],ot[j]):
    exact.append((i,j))
  results.append({"shoe":shoe.name,"robot_component":other.name,
                  "bvh_candidates":len(candidates),"exact_triangle_intersections":len(exact),
                  "examples":[{"shoe_tri":i,"robot_tri":j} for i,j in exact[:8]] if exact else []})

# Also test interactions between the eight rubber/backing pairs, excluding intended bonded same-shoe rubber/backing interface.
shoe_pairs=[]
for i,a in enumerate(shoes):
 for b in shoes[i+1:]:
  if a.name.rsplit("_Stowed_Contact_",1)[0]==b.name.rsplit("_Stowed_Contact_",1)[0]:
   continue
  at,ab=cache[a.name]; bt,bb=cache[b.name]
  candidates=ab.overlap(bb)
  exact=[]
  for x,y in candidates:
   if triangle_intersect(at[x],bt[y]): exact.append((x,y))
  if exact:
   shoe_pairs.append({"shoe_a":a.name,"shoe_b":b.name,"bvh_candidates":len(candidates),
                      "exact_triangle_intersections":len(exact),"examples":exact[:8]})

# Envelope checks for all eight shoe pairs and all robot parts in the 620x384x90 mm box.
envelope=[]
for shoe in shoes:
 vs=[shoe.matrix_world@v.co for v in shoe.data.vertices]
 bb=[[min(v[i] for v in vs)*1000,max(v[i] for v in vs)*1000] for i in range(3)]
 envelope.append({"shoe":shoe.name,"bounds_mm":bb,
  "within_x":bb[0][0]>=-1700 and bb[0][1]<=1700,
  "within_y":bb[1][0]>=-192 and bb[1][1]<=192,
  "within_z":bb[2][0]>=0 and bb[2][1]<=90})

exact_robot=sum(x["exact_triangle_intersections"] for x in results)
summary={
 "scene":str(SCENE),
 "shoe_mesh_objects":len(shoes),
 "robot_retracted_mesh_objects":len(robot),
 "shoe_vs_robot_pairs_tested":len(results),
 "exact_shoe_vs_robot_intersections":exact_robot,
 "shoe_vs_shoe_non_bonded_intersections":sum(x["exact_triangle_intersections"] for x in shoe_pairs),
 "all_shoes_within_envelope":all(x["within_x"] and x["within_y"] and x["within_z"] for x in envelope),
 "shoe_envelopes":envelope,
 "shoe_vs_robot_details":[x for x in results if x["exact_triangle_intersections"]>0],
 "shoe_vs_shoe_details":shoe_pairs,
 "qualification":"Exact mesh triangle tests for stowed shoes vs retracted robot parts. This does not validate fold path kinematics, hinge load, retention, or physical safety."
}
OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print(json.dumps({k:summary[k] for k in ("shoe_mesh_objects","robot_retracted_mesh_objects","shoe_vs_robot_pairs_tested","exact_shoe_vs_robot_intersections","shoe_vs_shoe_non_bonded_intersections","all_shoes_within_envelope")},indent=2))
print("SHOE_VS_ROBOT_HITS",json.dumps(summary["shoe_vs_robot_details"],indent=2))
print("SHOE_VS_SHOE_HITS",json.dumps(shoe_pairs,indent=2))
print("REPORT",OUT)
