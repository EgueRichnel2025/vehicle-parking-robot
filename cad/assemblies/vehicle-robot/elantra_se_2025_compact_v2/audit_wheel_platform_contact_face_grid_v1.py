import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
blend=base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"
bpy.ops.wm.open_mainfile(filepath=str(blend))
def world_data(o):
    vs=[o.matrix_world@v.co for v in o.data.vertices]
    fs=[list(p.vertices) for p in o.data.polygons]
    return vs,fs
rows=[]
for axle in ("Front","Rear"):
  for side,sign in (("Left",-1),("Right",1)):
    tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
    tv,tf=world_data(tyre)
    ttree=BVHTree.FromPolygons(tv,tf,all_triangles=False,epsilon=1e-7)
    pads=[]
    for o in bpy.data.objects:
      if not o.name.startswith(axle+"_Compact_v2_deployed_") or o.type!="MESH": continue
      vs,fs=world_data(o)
      bb=[[min(v[i] for v in vs),max(v[i] for v in vs)] for i in range(3)]
      dims=sorted(round(bb[i][1]-bb[i][0],3) for i in range(3))
      cy=(bb[1][0]+bb[1][1])/2
      if dims==[0.016,0.07,0.09] and cy*sign>0:
        outer_y=bb[1][1] if sign>0 else bb[1][0]
        distances=[]; nearest=None
        # Grid over the broad X-Z face of the pad facing the tire.
        for ix in range(31):
          x=bb[0][0]+(bb[0][1]-bb[0][0])*ix/30
          for iz in range(25):
            z=bb[2][0]+(bb[2][1]-bb[2][0])*iz/24
            p=Vector((x,outer_y,z))
            hit=ttree.find_nearest(p)
            if hit and hit[0] is not None:
              dist=hit[3]
              distances.append(dist)
              if nearest is None or dist<nearest["distance"]:
                nearest={"pad_sample_world_m":list(p),"tire_surface_world_m":list(hit[0]),"distance":dist,"normal":list(hit[1]) if hit[1] is not None else None}
        pads.append({"pad":o.name,"outer_face_y_m":outer_y,"grid_count":len(distances),
                     "min_face_to_tire_mm":round(min(distances)*1000,4),
                     "mean_face_to_tire_mm":round(sum(distances)/len(distances)*1000,4),
                     "max_face_to_tire_mm":round(max(distances)*1000,4),
                     "closest_grid_sample":nearest})
    for p in pads: rows.append({"axle":axle.lower(),"wheel":side.lower(),**p})
out=base/"cad/reports/robot/wheel_platform_contact_face_grid_audit_v1.json"
out.write_text(json.dumps({"sampling":"31 x 25 grid on each external pad face, nearest point query against tire triangle mesh","results":rows},indent=2)+"\\n")
print(json.dumps(rows,indent=2)); print("REPORT",out)
