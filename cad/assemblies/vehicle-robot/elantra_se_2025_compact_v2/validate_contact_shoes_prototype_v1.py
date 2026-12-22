import bpy,json,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v6.blend"
UNDER=ROOT/"cad/reports/robot/underbody_component_collision_report_v1_1.json"
OUT=ROOT/"cad/reports/robot/wheel_contact_shoes_prototype_v6_validation.json"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
under=json.loads(UNDER.read_text(encoding="utf-8"))
components=list(under["component_models"])
components += [
 {"id":"rear_catalytic_converter_option","kind":"exhaust_canister","shape":"ellipsoid","center":[-1110,0,230],"radii":[140,72,55]},
 {"id":"center_pipe_to_rear_cat_option","kind":"exhaust_pipe","shape":"tube","centerline":[[-790,65,176],[-900,42,180],[-980,18,180]],"radius_mm":26},
 {"id":"rear_cat_to_rear_muffler_pipe_option","kind":"exhaust_pipe","shape":"tube","centerline":[[-1240,-18,180],[-1340,-24,176],[-1430,-25,174]],"radius_mm":26}
]
def comp_bounds(c):
 if c["shape"]=="box": return list(c["bounds"])
 if c["shape"]=="ellipsoid":
  x,y,z=c["center"]; rx,ry,rz=c["radii"]
  return [x-rx,x+rx,y-ry,y+ry,z-rz,z+rz]
 pts=c["centerline"]; r=c["radius_mm"]
 return [min(p[0] for p in pts)-r,max(p[0] for p in pts)+r,
         min(p[1] for p in pts)-r,max(p[1] for p in pts)+r,
         min(p[2] for p in pts)-r,max(p[2] for p in pts)+r]
def world_mesh(o):
 v=[o.matrix_world@x.co for x in o.data.vertices]
 f=[list(p.vertices) for p in o.data.polygons]
 return v,f
def bnd(v):
 return [[min(p[i] for p in v)*1000,max(p[i] for p in v)*1000] for i in range(3)]
def to_underbody_axes(b):
 # Blender scene is mirrored in X and Y relative to the underbody report: X+ front, Y+ vehicle left.
 return [-b[0][1],-b[0][0],-b[1][1],-b[1][0],b[2][0],b[2][1]]
def xy_overlap(a,b):
 return a[0]<=b[1] and b[0]<=a[1] and a[2]<=b[3] and b[2]<=a[3]
def overlap3(a,b):
 return xy_overlap(a,b) and a[4]<=b[5] and b[4]<=a[5]

robot_objs=[]
for o in bpy.data.objects:
 n=o.name
 if o.type!="MESH": continue
 if n.startswith("Front_Compact_v2_deployed_") or n.startswith("Rear_Compact_v2_deployed_") or any(k in n for k in ("_Contact_Rubber","_Contact_Backing","_Offset_Link","_Lift_Stem","_Spherical_Seat")):
  robot_objs.append(o)

pairs=[]
for o in robot_objs:
 v,f=world_mesh(o)
 rb=to_underbody_axes(bnd(v))
 for c in components:
  cb=comp_bounds(c)
  if xy_overlap(rb,cb):
   gap=cb[4]-rb[5]
   pairs.append({"robot_object":o.name,"underbody_component":c["id"],"vertical_aabb_gap_mm":round(gap,2),"aabb_intersection_3d":overlap3(rb,cb)})
pairs.sort(key=lambda x:x["vertical_aabb_gap_mm"])
intersections=[p for p in pairs if p["aabb_intersection_3d"]]

contact=[]
for axle in ("Front","Rear"):
 for side in ("Left","Right"):
  tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
  tv,tf=world_mesh(tyre)
  tree=BVHTree.FromPolygons(tv,tf,all_triangles=False,epsilon=1e-7)
  for sx in (-1,1):
   tag=f"{axle}_{side}_sx{sx:+d}"
   result={"pad":tag,"parts":{}}
   for suffix in ("_Contact_Rubber","_Contact_Backing","_Offset_Link","_Lift_Stem","_Spherical_Seat"):
    o=bpy.data.objects.get(tag+suffix)
    if not o:
     result["parts"][suffix]={"found":False}; continue
    ov,of=world_mesh(o)
    otree=BVHTree.FromPolygons(ov,of,all_triangles=False,epsilon=1e-7)
    overlaps=otree.overlap(tree)
    distances=[tree.find_nearest(p)[3]*1000 for p in ov]
    entry={"found":True,"mesh_overlap_triangle_pairs":len(overlaps),
           "min_vertex_to_tire_mm":round(min(distances),3),
           "max_vertex_to_tire_mm":round(max(distances),3)}
    if suffix=="_Contact_Rubber":
     front_n=121*89
     front_ds=[tree.find_nearest(ov[i])[3]*1000 for i in range(front_n)]
     entry["contact_face_vertex_gap_mm"]={"min":round(min(front_ds),3),"p95":round(sorted(front_ds)[int(.95*(len(front_ds)-1))],3),"max":round(max(front_ds),3)}
    result["parts"][suffix]=entry
   contact.append(result)
result={
 "scene":str(SCENE),
 "robot_mesh_object_count":len(robot_objs),
 "underbody_proxy_component_count":len(components),
 "underbody_aabb_screen":{
  "plan_overlap_robot_component_pairs":len(pairs),
  "aabb_intersection_3d_pairs":len(intersections),
  "minimum_vertical_gap_among_plan_overlaps_mm":round(min([p["vertical_aabb_gap_mm"] for p in pairs]),2) if pairs else None,
  "closest_pairs":pairs[:20],
  "intersection_pairs":intersections
 },
 "tire_contact_bvh_checks":contact,
 "qualification":"AABB screen against assumption-based underbody component proxies. BVH checks use the idealized tyre meshes in the current Blender scene; neither is a physical validation."
}
OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
print(json.dumps({
 "robot_mesh_object_count":len(robot_objs),
 "underbody_plan_overlaps":len(pairs),
 "underbody_aabb_intersections":len(intersections),
 "minimum_vertical_gap_mm":result["underbody_aabb_screen"]["minimum_vertical_gap_among_plan_overlaps_mm"],
 "contact_checks":[{"pad":x["pad"],"rubber":x["parts"]["_Contact_Rubber"],"backing":x["parts"]["_Contact_Backing"],"link":x["parts"]["_Offset_Link"]} for x in contact]
},indent=2))
print("REPORT",OUT)
