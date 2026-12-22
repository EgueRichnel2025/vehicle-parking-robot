import bpy, json
from pathlib import Path
from mathutils import Vector
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
files={
 "retracted":base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_retracted_assembly_v1.blend",
 "deployed":base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend",
}
def bounds(o):
    if o.type!="MESH" or not o.data.vertices: return None
    pts=[o.matrix_world @ v.co for v in o.data.vertices]
    return [[min(p[i] for p in pts),max(p[i] for p in pts)] for i in range(3)]
def union(bs):
    return [[min(b[i][0] for b in bs),max(b[i][1] for b in bs)] for i in range(3)] if bs else None
report={"scenes":{}}
for state,path in files.items():
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc={"file":str(path),"tires":{},"robot_axles":{},"deployed_pads":{},"body":{}}
    for o in bpy.data.objects:
        n=o.name
        b=bounds(o)
        if b is None: continue
        if "Tyre_195_65_R15" in n:
            sc["tires"][n]={"bounds_m":b,"center_m":[(a[0]+a[1])/2 for a in b],"dimensions_m":[a[1]-a[0] for a in b]}
        elif n=="SE2025_Lower_Body_With_Wheel_Arches":
            sc["body"][n]={"bounds_m":b,"dimensions_m":[a[1]-a[0] for a in b]}
        for axle in ("Front","Rear"):
            prefix=axle+"_Compact_v2_"
            if n.startswith(prefix):
                sc["robot_axles"].setdefault(axle,[]).append((n,b))
    for axle,items in sc["robot_axles"].items():
        allb=[b for _,b in items]
        sc["robot_axles"][axle]={
           "part_count":len(items),"union_bounds_m":union(allb),
           "union_dimensions_m":[a[1]-a[0] for a in union(allb)],
        }
        pads=[]
        for n,b in items:
            # Pad modules are the fourth mesh in each four-arm group: repeated 0.09 x 0.07 x 0.016 m geometry.
            dim=[a[1]-a[0] for a in b]
            if max(dim)<=0.105 and min(dim)>=0.012 and sorted(round(x,3) for x in dim)==[0.016,0.07,0.09]:
                pads.append({"object":n,"bounds_m":b,"center_m":[(a[0]+a[1])/2 for a in b],"dimensions_m":dim})
        if pads:
            sc["deployed_pads"][axle]=pads
    report["scenes"][state]=sc
out=base/"cad/reports/robot/wheel_platform_fitment_geometry_audit_v1.json"
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2)+"\\n")
for state,sc in report["scenes"].items():
    print("\\nSTATE",state)
    for n,v in sc["tires"].items(): print("TYRE",n,"center",v["center_m"],"dim",v["dimensions_m"],"bounds",v["bounds_m"])
    for axle,v in sc["robot_axles"].items(): print("ROBOT",axle,v)
    for axle,ps in sc["deployed_pads"].items():
        for p in ps: print("PAD",axle,p)
print("REPORT",out)
