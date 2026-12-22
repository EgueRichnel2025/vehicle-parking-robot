import bpy,json,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
bpy.ops.wm.open_mainfile(filepath=str(base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"))
out=[]
for axle, side, sgn in [("Front","Left",-1),("Rear","Left",-1)]:
 tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
 vs=[tyre.matrix_world@v.co for v in tyre.data.vertices]
 fs=[list(p.vertices) for p in tyre.data.polygons]
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=False,epsilon=1e-7)
 cx=(min(v.x for v in vs)+max(v.x for v in vs))/2
 zc=.080
 for w,h in [(90,70),(80,60),(70,55),(60,45),(50,40),(40,35),(35,30),(30,25)]:
  ds=[]; ns=[]
  # Use y plane determined from surface query at target centre, offset outward slightly.
  q=tree.find_nearest(Vector((cx+sgn*0.065,sgn*.70,zc)))
  y=q[0].y-sgn*.001
  for ix in range(13):
   x=cx+sgn*.065-w/2000+w/1000*ix/12
   for iz in range(11):
    z=zc-h/2000+h/1000*iz/10
    hit=tree.find_nearest(Vector((x,y,z)))
    ds.append(hit[3]*1000); ns.append(sgn*hit[1].y)
  out.append({"axle":axle.lower(),"patch_mm":[w,h],"plane_y_mm":round(y*1000,3),"min":round(min(ds),2),"median":round(statistics.median(ds),2),"p95":round(sorted(ds)[int(.95*(len(ds)-1))],2),"max":round(max(ds),2),"normal_y_gt_0.9":sum(n>.9 for n in ns),"normal_y_gt_0.75":sum(n>.75 for n in ns),"samples":len(ds)})
print(json.dumps(out,indent=2))
