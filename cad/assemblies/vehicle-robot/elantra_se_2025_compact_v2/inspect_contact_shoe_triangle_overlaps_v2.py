import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base="/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot"
p=base+"/cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v2.blend"
bpy.ops.wm.open_mainfile(filepath=p)
for tag in ["Front_Left_sx-1","Front_Left_sx+1","Rear_Left_sx-1"]:
 tyre=bpy.data.objects["Front_Left_Tyre_195_65_R15" if tag.startswith("Front") else "Rear_Left_Tyre_195_65_R15"]
 tv=[tyre.matrix_world@v.co for v in tyre.data.vertices]
 tf=[list(f.vertices) for f in tyre.data.polygons]
 tt=BVHTree.FromPolygons(tv,tf,all_triangles=False,epsilon=1e-7)
 for suffix in ["_Contact_Rubber","_Contact_Backing"]:
  o=bpy.data.objects[tag+suffix]
  ov=[o.matrix_world@v.co for v in o.data.vertices]
  of=[list(f.vertices) for f in o.data.polygons]
  ot=BVHTree.FromPolygons(ov,of,all_triangles=False,epsilon=1e-7)
  pairs=ot.overlap(tt)
  print("\\n",tag+suffix,"pairs",len(pairs))
  for oi,ti in pairs[:20]:
   poly=o.data.polygons[oi]; v=[ov[i] for i in poly.vertices]
   c=sum(v,Vector())/len(v)
   h=tt.find_nearest(c)
   print("shoe_face",oi,"tire_face",ti,"centroid",tuple(round(x*1000,2) for x in c),
         "centroid_distance_mm",round(h[3]*1000,3),"shoe_face_verts",len(poly.vertices))
