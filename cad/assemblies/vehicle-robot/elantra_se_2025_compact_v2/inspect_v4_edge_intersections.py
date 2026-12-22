import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v4.blend"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
rows=[]
for axle in ("Front","Rear"):
 for side in ("Left","Right"):
  tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
  tv=[tyre.matrix_world@v.co for v in tyre.data.vertices]
  tf=[list(p.vertices) for p in tyre.data.polygons]
  tt=BVHTree.FromPolygons(tv,tf,all_triangles=False,epsilon=1e-7)
  for sx in (-1,1):
   tag=f"{axle}_{side}_sx{sx:+d}"
   for suffix in ("_Contact_Rubber","_Contact_Backing"):
    o=bpy.data.objects[tag+suffix]
    ov=[o.matrix_world@v.co for v in o.data.vertices]
    of=[list(p.vertices) for p in o.data.polygons]
    ot=BVHTree.FromPolygons(ov,of,all_triangles=False,epsilon=1e-7)
    pairs=ot.overlap(tt)
    faces=[]
    for oi,ti in pairs:
     poly=o.data.polygons[oi]
     c=sum((ov[i] for i in poly.vertices),Vector())/len(poly.vertices)
     h=tt.find_nearest(c)
     faces.append({
      "shoe_face":oi,"tire_face":ti,
      "shoe_face_center_mm":[round(x*1000,2) for x in c],
      "distance_of_face_center_to_tire_mm":round(h[3]*1000,3),
      "normal_y":round(h[1].y,3) if h[1] else None,
      "shoe_face_vertex_count":len(poly.vertices)
     })
    rows.append({"pad":tag,"layer":suffix,"triangle_overlap_pairs":len(pairs),"examples":faces[:15]})
out=ROOT/"cad/reports/robot/wheel_contact_shoes_v4_edge_intersection_diagnostics.json"
out.write_text(json.dumps({"scene":str(SCENE),"results":rows},indent=2)+"\n")
print(json.dumps(rows,indent=2));print("REPORT",out)
