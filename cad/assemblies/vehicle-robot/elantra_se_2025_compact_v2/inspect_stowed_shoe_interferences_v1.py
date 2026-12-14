import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v1.blend"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
def bnd(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 return [[min(v[i] for v in vs)*1000,max(v[i] for v in vs)*1000] for i in range(3)]
def hit(a,b): return all(a[i][0]<=b[i][1] and b[i][0]<=a[i][1] for i in range(3))
for o in bpy.data.objects:
 if "_Stowed_Contact_Rubber" in o.name or "_Stowed_Contact_Backing" in o.name:
  bb=bnd(o)
  print("SHOE",o.name,"bounds",[[round(v,2) for v in a] for a in bb])
  overlaps=[]
  for q in bpy.data.objects:
   if q==o or q.type!="MESH" or "Compact_v2_retracted_" not in q.name: continue
   qb=bnd(q)
   if hit(bb,qb): overlaps.append(q.name)
  print("  AABB_OVERLAPS",overlaps)
