import bpy
from pathlib import Path
base = Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
files = [
 base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend",
 base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend",
]
for path in files:
    bpy.ops.wm.open_mainfile(filepath=str(path))
    print("\\n=== SCENE", path.name, "===")
    for o in sorted(bpy.data.objects, key=lambda x:x.name):
        n=o.name.lower()
        if any(k in n for k in ("tyre","tire","wheel","pad","platform","compact_v2")):
            print(o.name, o.type, "loc", tuple(round(v,4) for v in o.location), "dim", tuple(round(v,4) for v in o.dimensions), "collection", (o.users_collection[0].name if o.users_collection else "-"))
