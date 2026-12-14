import bpy,json
from pathlib import Path
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
files={"retracted":base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend",
       "deployed":base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"}
def bnd(o):
 v=[o.matrix_world@x.co for x in o.data.vertices]
 return [[min(p[i] for p in v),max(p[i] for p in v)] for i in range(3)]
def ov(a,b): return all(a[i][0]<=b[i][1] and b[i][0]<=a[i][1] for i in range(3))
res={}
for st,f in files.items():
 bpy.ops.wm.open_mainfile(filepath=str(f))
 body=bnd(bpy.data.objects["SE2025_Lower_Body_With_Wheel_Arches"])
 rows=[]
 for o in bpy.data.objects:
  if o.type=="MESH" and (o.name.startswith("Front_Compact_v2_") or o.name.startswith("Rear_Compact_v2_")):
   bb=bnd(o)
   if all(bb[i][0]<=body[i][1] and body[i][0]<=bb[i][1] for i in (0,1)):
    rows.append({"object":o.name,"bounds":bb,"body_aabb_intersection_3d":ov(bb,body)})
 res[st]={"body_shell_bounds_m":body,"robot_parts_overlapping_body_xy":len(rows),
          "robot_parts_intersecting_body_aabb_3d":sum(x["body_aabb_intersection_3d"] for x in rows),
          "minimum_vertical_aabb_gap_mm":round((body[2][0]-max(bnd(o)[2][1] for o in bpy.data.objects if o.type=="MESH" and (o.name.startswith("Front_Compact_v2_") or o.name.startswith("Rear_Compact_v2_"))))*1000,3)}
print(json.dumps(res,indent=2))
out=base/"cad/reports/robot/wheel_platform_body_clearance_aabb_audit_v1.json"
out.write_text(json.dumps({"method":"part-wise AABB against stylized lower body shell AABB; conservative and not OEM underbody validation","results":res},indent=2)+"\\n")
print("REPORT",out)
