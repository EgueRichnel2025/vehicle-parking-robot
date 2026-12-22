import bpy,json,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
bpy.ops.wm.open_mainfile(filepath=str(base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"))
out=[]
for axle,side,sgn in [("Front","Left",-1),("Rear","Left",-1)]:
 tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
 vs=[tyre.matrix_world@v.co for v in tyre.data.vertices]; fs=[list(p.vertices) for p in tyre.data.polygons]
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=False,epsilon=1e-7)
 xc=(min(v.x for v in vs)+max(v.x for v in vs))/2
 for xoff in [130,140,150,160,163,170,180,190,200,208]:
  for zc in [95,105,110,115,120,125,130]:
   cx=xc+xoff/1000
   q=tree.find_nearest(Vector((cx,-.70,zc/1000)))
   if not q or q[0] is None: continue
   y=q[0].y+0.5/1000
   ds=[]; ns=[]
   for ix in range(11):
    x=cx-.045+.09*ix/10
    for iz in range(9):
     z=zc/1000-.035+.07*iz/8
     h=tree.find_nearest(Vector((x,y,z)))
     ds.append(h[3]*1000); ns.append(-h[1].y)
   out.append({"axle":axle.lower(),"xoff":xoff,"z":zc,"y":round(y*1000,3),
    "min":round(min(ds),2),"median":round(statistics.median(ds),2),
    "p95":round(sorted(ds)[int(.95*(len(ds)-1))],2),"max":round(max(ds),2),
    "side_normal_gt_0.9":sum(n>.9 for n in ns)})
out.sort(key=lambda r:(r["p95"],r["median"]))
print(json.dumps(out[:30],indent=2))
print("TARGETS",json.dumps([r for r in out if r["xoff"] in (160,163,170,180) and r["z"] in (110,115,120)],indent=2))
