import bpy,json,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
bpy.ops.wm.open_mainfile(filepath=str(base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"))
out=[]
for axle in ("Front","Rear"):
 t=bpy.data.objects[f"{axle}_Left_Tyre_195_65_R15"]
 vs=[t.matrix_world@v.co for v in t.data.vertices]; fs=[list(p.vertices) for p in t.data.polygons]
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=False,epsilon=1e-7); xc=(min(v.x for v in vs)+max(v.x for v in vs))/2
 for xo,zc in [(163,115),(163,120),(150,110),(140,105),(130,95),(100,85)]:
  q=tree.find_nearest(Vector((xc+xo/1000,-.70,zc/1000))); y=q[0].y+.0005
  for w,h in [(70,50),(60,45),(50,40),(45,35),(40,30),(35,30)]:
   ds=[]; ns=[]
   for i in range(11):
    x=xc+xo/1000-w/2000+w/1000*i/10
    for j in range(9):
     z=zc/1000-h/2000+h/1000*j/8
     hit=tree.find_nearest(Vector((x,y,z)))
     ds.append(hit[3]*1000); ns.append(-hit[1].y)
   out.append({"axle":axle.lower(),"center":[xo,zc],"size":[w,h],
    "median":round(statistics.median(ds),2),"p95":round(sorted(ds)[int(.95*(len(ds)-1))],2),
    "max":round(max(ds),2),"normal_gt_075":sum(n>.75 for n in ns),"normal_gt_09":sum(n>.9 for n in ns)})
print(json.dumps([x for x in out if x["center"] in ([163,115],[150,110],[100,85])],indent=2))
