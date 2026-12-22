import bpy,json
from pathlib import Path
ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_stowed_v2.blend"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
def bnd(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 return [[round(min(v[i] for v in vs)*1000,2),round(max(v[i] for v in vs)*1000,2)] for i in range(3)]
for axle in ("Front","Rear"):
 for side in ("Left","Right"):
  for sx,slot,other in ((1,32,31),(-1,37,36)):
   tag=f"{axle}_{side}_sx{sx:+d}"
   print("\\n",tag)
   for suf in ("_Stowed_Contact_Rubber","_Stowed_Contact_Backing"):
    o=bpy.data.objects[tag+suf];print(suf,bnd(o))
   for idx in (other-1,other):
    o=bpy.data.objects.get(f"{axle}_Compact_v2_retracted_{idx:02d}")
    print(o.name,bnd(o))
