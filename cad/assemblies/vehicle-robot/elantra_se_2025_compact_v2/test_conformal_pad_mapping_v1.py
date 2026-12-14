import bpy,json,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
bpy.ops.wm.open_mainfile(filepath=str(base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"))
out=[]
for axle in ("Front","Rear"):
 for side,sgn in (("Left",-1),("Right",1)):
  o=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
  vs=[o.matrix_world@v.co for v in o.data.vertices]; fs=[list(p.vertices) for p in o.data.polygons]
  tree=BVHTree.FromPolygons(vs,fs,all_triangles=False,epsilon=1e-7)
  xc=(min(v.x for v in vs)+max(v.x for v in vs))/2
  cx=xc+sgn*0.100
  yprobe=sgn*0.70
  zs=[]; shifts=[]; norms=[]
  for iz in range(23):
   z=.085-.025+.05*iz/22
   for ix in range(31):
    x=cx-.035+.07*ix/30
    hit=tree.find_nearest(Vector((x,yprobe,z)))
    loc,n,idx,dist=hit
    norms.append(n.y*sgn)
    shifts.append(((loc.x-x)*1000,(loc.z-z)*1000))
    # proposed fixed XZ contact face
    test=Vector((x,loc.y-sgn*.0015,z))
    d_fixed=tree.find_nearest(test)[3]*1000
    # proposed projected contact face
    test2=Vector((loc.x,loc.y-sgn*.0015,loc.z))
    d_projected=tree.find_nearest(test2)[3]*1000
    zs.append((d_fixed,d_projected))
  fixed=[x[0] for x in zs]; proj=[x[1] for x in zs]
  out.append({"wheel":f"{axle}_{side}","fixed_xz":{"min":round(min(fixed),3),"p95":round(sorted(fixed)[int(.95*(len(fixed)-1))],3),"max":round(max(fixed),3)},
    "projected":{"min":round(min(proj),3),"p95":round(sorted(proj)[int(.95*(len(proj)-1))],3),"max":round(max(proj),3)},
    "min_sidewall_normal":round(min(norms),3),"max_abs_x_shift_mm":round(max(abs(x[0]) for x in shifts),3),
    "max_abs_z_shift_mm":round(max(abs(x[1]) for x in shifts),3),"count":len(zs)})
print(json.dumps(out,indent=2))
