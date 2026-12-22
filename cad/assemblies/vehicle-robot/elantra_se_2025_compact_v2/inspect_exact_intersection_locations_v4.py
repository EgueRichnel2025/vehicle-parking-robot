import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v4.blend"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
def tri_data(obj):
 vs=[obj.matrix_world@v.co for v in obj.data.vertices]
 tris=[]
 for p in obj.data.polygons:
  ids=list(p.vertices)
  for k in range(1,len(ids)-1): tris.append((vs[ids[0]],vs[ids[k]],vs[ids[k+1]]))
 flat=[v for t in tris for v in t]
 faces=[list(range(3*i,3*i+3)) for i in range(len(tris))]
 tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
 return vs,tris,tree
def intersect(a,b,eps=1e-8):
 ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
 eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
 axes=[ea[0].cross(ea[1]),eb[0].cross(eb[1])]
 axes += [x.cross(y) for x in ea for y in eb]
 for ax in axes:
  if ax.length_squared<1e-18: continue
  ax.normalize()
  x=[p.dot(ax) for p in a]; y=[p.dot(ax) for p in b]
  if max(x)<min(y)-eps or max(y)<min(x)-eps: return False
 return True
out=[]
for axle in ("Front","Rear"):
 for side in ("Left","Right"):
  tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
  _,tt,tree=tri_data(tyre)
  for sx in (-1,1):
   tag=f"{axle}_{side}_sx{sx:+d}"
   for layer in ("_Contact_Rubber","_Contact_Backing"):
    o=bpy.data.objects[tag+layer]
    ov,st,stree=tri_data(o)
    candidates=stree.overlap(tree)
    exact=[]
    for i,j in candidates:
     if intersect(st[i],tt[j]):
      a=st[i]; b=tt[j]
      ca=sum(a,Vector())/3; cb=sum(b,Vector())/3
      h=tree.find_nearest(ca)
      exact.append({
       "shoe_triangle":i,"tyre_triangle":j,
       "shoe_centroid_mm":[round(v*1000,2) for v in ca],
       "tyre_centroid_mm":[round(v*1000,2) for v in cb],
       "shoe_centroid_to_tyre_mm":round(h[3]*1000,3),
       "shoe_triangle_vertices_mm":[[round(v*1000,2) for v in p] for p in a],
       "tyre_triangle_vertices_mm":[[round(v*1000,2) for v in p] for p in b]
      })
    if exact: out.append({"part":tag+layer,"exact_count":len(exact),"pairs":exact[:12]})
path=ROOT/"cad/reports/robot/wheel_contact_shoes_v4_exact_intersection_locations.json"
path.write_text(json.dumps(out,indent=2)+"\n")
for item in out:
 print(item["part"],"count",item["exact_count"])
 for e in item["pairs"][:5]:
  print("  shoe cent",e["shoe_centroid_mm"],"nearest tyre mm",e["shoe_centroid_to_tyre_mm"])
print("REPORT",path)
