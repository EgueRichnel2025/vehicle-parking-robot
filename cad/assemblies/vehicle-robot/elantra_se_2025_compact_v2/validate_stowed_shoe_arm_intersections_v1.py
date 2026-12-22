import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v1.blend"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
def tri_data(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 ts=[]
 for p in o.data.polygons:
  ids=list(p.vertices)
  for k in range(1,len(ids)-1): ts.append((vs[ids[0]],vs[ids[k]],vs[ids[k+1]]))
 flat=[v for t in ts for v in t]
 faces=[list(range(3*i,3*i+3)) for i in range(len(ts))]
 tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
 return ts,tree
def intersects(a,b,eps=1e-8):
 ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
 eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
 na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
 axes=[na,nb]+[e.cross(na) for e in ea]+[e.cross(nb) for e in eb]+[x.cross(y) for x in ea for y in eb]
 for ax in axes:
  if ax.length_squared<1e-18: continue
  ax.normalize(); pa=[p.dot(ax) for p in a]; pb=[p.dot(ax) for p in b]
  if max(pa)<min(pb)-eps or max(pb)<min(pa)-eps: return False
 return True
map_idx={
 (1,1):(30,31),(1,-1):(35,36),(-1,1):(40,41),(-1,-1):(45,46)
}
rows=[]
for axle in ("Front","Rear"):
 for side,sy in (("Left",-1),("Right",1)):
  for sx in (-1,1):
   tag=f"{axle}_{side}_sx{sx:+d}"
   shoe=bpy.data.objects[tag+"_Stowed_Contact_Backing"]
   st,stree=tri_data(shoe)
   aidx,tidx=map_idx[(sx,sy)]
   for label,idx in (("folded_arm",aidx),("folded_telescope",tidx)):
    other=bpy.data.objects[f"{axle}_Compact_v2_retracted_{idx:02d}"]
    ot,otree=tri_data(other)
    candidates=stree.overlap(otree)
    exact=sum(1 for i,j in candidates if intersects(st[i],ot[j]))
    rows.append({"shoe":tag,"other":other.name,"kind":label,
                 "bvh_candidates":len(candidates),"exact_triangle_intersections":exact})
out=ROOT/"cad/reports/robot/wheel_contact_shoes_stowed_v1_arm_collision_validation.json"
out.write_text(json.dumps({"scene":str(SCENE),"results":rows,"exact_intersections":sum(x["exact_triangle_intersections"] for x in rows)},indent=2)+"\n")
print(json.dumps(rows,indent=2));print("TOTAL_EXACT",sum(x["exact_triangle_intersections"] for x in rows));print("REPORT",out)
