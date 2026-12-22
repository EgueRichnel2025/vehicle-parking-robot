import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))
rows=[]
for o in bpy.data.objects:
 if o.type!="MESH": continue
 n=o.name
 if "Compact_v2" not in n: continue
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 b=[[round(min(v[i] for v in vs)*1000,2),round(max(v[i] for v in vs)*1000,2)] for i in range(3)]
 rows.append({"name":n,"bounds_mm":b,"dimensions_mm":[round(x[1]-x[0],2) for x in b]})
print(json.dumps(rows,indent=2))
