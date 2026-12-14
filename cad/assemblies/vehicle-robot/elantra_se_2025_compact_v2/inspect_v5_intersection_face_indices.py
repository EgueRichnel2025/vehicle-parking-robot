import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v5.blend"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
def tri_data(obj):
 vs=[obj.matrix_world@v.co for v in obj.data.vertices]
 tris=[]; polys=[]
 for pi,p in enumerate(obj.data.polygons):
  ids=list(p.vertices)
  for k in range(1,len(ids)-1):
   tris.append((vs[ids[0]],vs[ids[k]],vs[ids[k+1]])); polys.append(pi)
 flat=[v for t in tris for v in t]
 faces=[list(range(3*i,3*i+3)) for i in range(len(tris))]
 tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
 return vs,tris,polys,tree
def intersect(a,b,eps=1e-8):
 ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
 eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
 na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
 axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
 for ax in axes:
  if ax.length_squared<1e-18: continue
  ax.normalize(); pa=[p.dot(ax) for p in a]; pb=[p.dot(ax) for p in b]
  if max(pa)<min(pb)-eps or max(pb)<min(pa)-eps: return False
 return True
rows=[]
for axle in ("Front","Rear"):
 for side in ("Left","Right"):
  tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]; _,tt,_,tree=tri_data(tyre)
  for sx in (-1,1):
   tag=f"{axle}_{side}_sx{sx:+d}"
   for layer in ("_Contact_Rubber","_Contact_Backing"):
    o=bpy.data.objects[tag+layer]; ov,st,polys,ot=tri_data(o)
    ex=[]
    for i,j in ot.overlap(tree):
     if intersect(st[i],tt[j]):
      c=sum(st[i],Vector())/3; h=tree.find_nearest(c)
      ex.append({"shoe_triangle":i,"shoe_polygon":polys[i],"tyre_triangle":j,
       "centroid_mm":[round(v*1000,2) for v in c],"centroid_nearest_distance_mm":round(h[3]*1000,3)})
    if ex: rows.append({"part":tag+layer,"count":len(ex),"pairs":ex[:20]})
out=ROOT/"cad/reports/robot/wheel_contact_shoes_v5_intersection_face_indices.json"
out.write_text(json.dumps(rows,indent=2)+"\n")
for r in rows:
 print(r["part"],"count",r["count"],"unique polygons",sorted(set(x["shoe_polygon"] for x in r["pairs"])))
 for x in r["pairs"][:5]: print(" ",x)
print("REPORT",out)
