import bpy,json,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
bpy.ops.wm.open_mainfile(filepath=str(base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"))
rows=[]
for axle in ("Front","Rear"):
 t=bpy.data.objects[f"{axle}_Left_Tyre_195_65_R15"]
 v=[t.matrix_world@x.co for x in t.data.vertices]; f=[list(p.vertices) for p in t.data.polygons]
 tree=BVHTree.FromPolygons(v,f,all_triangles=False,epsilon=1e-7); xc=(min(x.x for x in v)+max(x.x for x in v))/2
 for w,h in [(90,70),(80,60),(75,55),(70,50),(65,50),(60,45),(55,45),(50,40)]:
  cx=xc+.100; cz=.085
  q=tree.find_nearest(Vector((cx,-.70,cz))); y=q[0].y+.0005
  ds=[]; ns=[]
  for i in range(15):
   x=cx-w/2000+w/1000*i/14
   for j in range(11):
    z=cz-h/2000+h/1000*j/10
    hq=tree.find_nearest(Vector((x,y,z)))
    ds.append(hq[3]*1000); ns.append(-hq[1].y)
  rows.append({"axle":axle.lower(),"size":[w,h],"min":round(min(ds),2),"median":round(statistics.median(ds),2),
   "p95":round(sorted(ds)[int(.95*(len(ds)-1))],2),"max":round(max(ds),2),
   "n_y_gt_075":sum(n>.75 for n in ns),"n_y_gt_09":sum(n>.9 for n in ns),"samples":len(ds)})
print(json.dumps(rows,indent=2))
