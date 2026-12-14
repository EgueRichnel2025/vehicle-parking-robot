import bpy,json,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
bpy.ops.wm.open_mainfile(filepath=str(base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"))
rows=[]
for axle in ("Front","Rear"):
 for side,sign in (("Left",-1),("Right",1)):
  tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
  tv=[tyre.matrix_world@v.co for v in tyre.data.vertices]; tf=[list(p.vertices) for p in tyre.data.polygons]
  tree=BVHTree.FromPolygons(tv,tf,all_triangles=False,epsilon=1e-7)
  for o in bpy.data.objects:
   if not o.name.startswith(axle+"_Compact_v2_deployed_") or o.type!="MESH": continue
   vs=[o.matrix_world@v.co for v in o.data.vertices]
   bb=[[min(v[i] for v in vs),max(v[i] for v in vs)] for i in range(3)]
   if sorted(round(bb[i][1]-bb[i][0],3) for i in range(3))!=[0.016,0.07,0.09]: continue
   cy=(bb[1][0]+bb[1][1])/2
   if cy*sign<=0: continue
   y=bb[1][1] if sign>0 else bb[1][0]
   ds=[]; normys=[]
   for ix in range(31):
    x=bb[0][0]+(bb[0][1]-bb[0][0])*ix/30
    for iz in range(25):
     z=bb[2][0]+(bb[2][1]-bb[2][0])*iz/24
     h=tree.find_nearest(Vector((x,y,z)))
     if h and h[0] is not None:
      ds.append(h[3]*1000); normys.append(abs(h[1].y))
   center=Vector(((bb[0][0]+bb[0][1])/2,y,(bb[2][0]+bb[2][1])/2))
   hc=tree.find_nearest(center)
   rows.append({"axle":axle.lower(),"wheel":side.lower(),"pad":o.name,
    "min_mm":round(min(ds),3),"median_mm":round(statistics.median(ds),3),"mean_mm":round(statistics.mean(ds),3),
    "max_mm":round(max(ds),3),"center_point_distance_mm":round(hc[3]*1000,3),
    "samples_within_2mm":sum(x<=2 for x in ds),"samples_within_5mm":sum(x<=5 for x in ds),
    "samples_within_10mm":sum(x<=10 for x in ds),
    "samples_within_5mm_with_sidewall_normal":sum(1 for i,x in enumerate(ds) if x<=5 and normys[i]>=0.9),
    "samples_total":len(ds)})
out=base/"cad/reports/robot/wheel_platform_contact_area_audit_v1.json"
out.write_text(json.dumps({"surface_sample_grid":"31x25 on outer contact face","thresholds_mm":[2,5,10],"results":rows},indent=2)+"\\n")
print(json.dumps(rows,indent=2)); print("REPORT",out)
