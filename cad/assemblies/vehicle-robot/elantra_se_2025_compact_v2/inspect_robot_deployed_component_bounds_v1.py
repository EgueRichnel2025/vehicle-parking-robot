import bpy,json
from mathutils import Vector
from pathlib import Path
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
f=base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"
bpy.ops.wm.open_mainfile(filepath=str(f))
for n in ["Front_Compact_v2_deployed_30","Front_Compact_v2_deployed_31","Front_Compact_v2_deployed_32","Front_Compact_v2_deployed_33","Front_Compact_v2_deployed_36","Front_Compact_v2_deployed_38","Front_Compact_v2_deployed_42","Front_Compact_v2_deployed_44","Front_Compact_v2_deployed_48","Front_Compact_v2_deployed_50"]:
 o=bpy.data.objects[n]; vs=[o.matrix_world@v.co for v in o.data.vertices]
 b=[[min(v[i] for v in vs),max(v[i] for v in vs)] for i in range(3)]
 print(n, "bounds",b,"dims",[x[1]-x[0] for x in b],"matrix",[[round(o.matrix_world[r][c],4) for c in range(4)] for r in range(4)])
