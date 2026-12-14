import bpy,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
f=base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"
bpy.ops.wm.open_mainfile(filepath=str(f))
out=[]
for axle in ("Front","Rear"):
 for side,sgn in (("Left",-1),("Right",1)):
  tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
  vs=[tyre.matrix_world@v.co for v in tyre.data.vertices]
  fs=[list(p.vertices) for p in tyre.data.polygons]
  tree=BVHTree.FromPolygons(vs,fs,all_triangles=False,epsilon=1e-7)
  for o in bpy.data.objects:
   if not o.name.startswith(axle+"_Compact_v2_deployed_") or o.type!="MESH": continue
   v=[o.matrix_world@x.co for x in o.data.vertices]
   b=[[min(q[i] for q in v),max(q[i] for q in v)] for i in range(3)]
   if sorted(round(b[i][1]-b[i][0],3) for i in range(3))!=[0.016,0.07,0.09]: continue
   if ((b[1][0]+b[1][1])/2)*sgn<=0: continue
   pt=Vector(tuple((a[0]+a[1])/2 for a in b))
   hit=tree.find_nearest(pt)
   # Also find grid samples on exposed face with the most lateral normals.
   ss=[]
   y=b[1][1] if sgn>0 else b[1][0]
   for ix in range(9):
    x=b[0][0]+(b[0][1]-b[0][0])*ix/8
    for iz in range(9):
     z=b[2][0]+(b[2][1]-b[2][0])*iz/8
     h=tree.find_nearest(Vector((x,y,z)))
     if h and h[0] is not None:
      ss.append((h[3],h[1].y if h[1] else 0,h[0],Vector((x,y,z))))
   best=sorted(ss,key=lambda x:x[0])[:8]
   sideface=[x for x in ss if x[1]*sgn>0.85]
   out.append({"pad":o.name,"center":list(pt),"nearest":{"surface":list(hit[0]),"normal":list(hit[1]),"distance_mm":hit[3]*1000},
       "closest_samples":[{"d_mm":round(x[0]*1000,2),"normal_y":round(x[1],3),"surface":list(x[2]),"padpoint":list(x[3])} for x in best],
       "count_outerface_samples_normal_sidewall":len(sideface),
       "sidewall_surface_distance_min_mm":round(min([x[0] for x in sideface])*1000,3) if sideface else None})
print(json.dumps(out,indent=2))
