import bpy,json,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
bpy.ops.wm.open_mainfile(filepath=str(base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"))
out=[]
for axle in ("Front","Rear"):
 tyre=bpy.data.objects[f"{axle}_Left_Tyre_195_65_R15"]
 vs=[tyre.matrix_world@v.co for v in tyre.data.vertices]; fs=[list(p.vertices) for p in tyre.data.polygons]
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=False,epsilon=1e-7)
 xc=(min(v.x for v in vs)+max(v.x for v in vs))/2
 candidates=[]
 for xo in range(100,211,5):
  for zc in range(75,156,5):
   q=tree.find_nearest(Vector((xc+xo/1000,-.70,zc/1000)))
   if not q or q[0] is None: continue
   y=q[0].y+.5/1000
   ds=[]; ns=[]
   for ix in range(11):
    x=xc+xo/1000-.025+.05*ix/10
    for iz in range(9):
     z=zc/1000-.02+.04*iz/8
     h=tree.find_nearest(Vector((x,y,z)))
     ds.append(h[3]*1000); ns.append(-h[1].y)
   side=sum(n>.75 for n in ns)
   p95=sorted(ds)[int(.95*(len(ds)-1))]
   if side>=90:
    candidates.append({"xoff_mm":xo,"z_mm":zc,"y_mm":round(y*1000,2),"min":round(min(ds),2),
      "median":round(statistics.median(ds),2),"p95":round(p95,2),"max":round(max(ds),2),"side_normal_count":side})
 candidates.sort(key=lambda a:(a["p95"],a["median"],a["max"]))
 out.append({"axle":axle.lower(),"best":candidates[:15]})
print(json.dumps(out,indent=2))
