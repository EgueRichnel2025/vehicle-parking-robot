#!/usr/bin/env python3
"""Extract V3 mounting-foot meshes and separate fastener visuals from GLB."""
from __future__ import annotations
import argparse,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
GLB=ROOT/"cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.glb"
MODULE=ROOT/"cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
PORTAL=ROOT/"simulation/results/tr24x5_portal_module_integration_v2/tr24x5_portal_module_integration_v2.json"
DEFAULT=ROOT/"simulation/results/tr24x5_v3_mounting_foot_geometry_audit_v1/tr24x5_v3_mounting_foot_geometry_audit_v1.json"
def read_glb():
    raw=GLB.read_bytes(); magic,version,total=struct.unpack_from("<4sII",raw,0)
    if magic!=b"glTF" or version!=2 or total!=len(raw): raise ValueError("Unexpected GLB v2 header")
    pos=12
    while pos+8<=len(raw):
        size,kind=struct.unpack_from("<I4s",raw,pos); pos+=8; chunk=raw[pos:pos+size]; pos+=size
        if kind==b"JSON": return json.loads(chunk.decode("utf-8"))
    raise ValueError("GLB JSON chunk missing")
def identity(): return [[float(i==j) for j in range(4)] for i in range(4)]
def mm(a,b): return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def local(n):
    if "matrix" in n:
        v=n["matrix"]; return [[v[c*4+r] for c in range(4)] for r in range(4)]
    x,y,z,w=n.get("rotation",[0,0,0,1]); sx,sy,sz=n.get("scale",[1,1,1]); t=n.get("translation",[0,0,0])
    r=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return [[r[0][0]*sx,r[0][1]*sy,r[0][2]*sz,t[0]],[r[1][0]*sx,r[1][1]*sy,r[1][2]*sz,t[1]],[r[2][0]*sx,r[2][1]*sy,r[2][2]*sz,t[2]],[0,0,0,1]]
def apply(m,p):
    q=[*p,1.0]; v=[sum(m[i][j]*q[j] for j in range(4)) for i in range(4)]
    return [v[i]/v[3] for i in range(3)]
def bounds(doc,mi):
    lo=[]; hi=[]
    for prim in doc["meshes"][mi].get("primitives",[]):
        ai=prim.get("attributes",{}).get("POSITION")
        if ai is not None:
            a=doc["accessors"][ai]
            if "min" in a and "max" in a: lo.append(a["min"]); hi.append(a["max"])
    if not lo:return None
    return [[min(v[k] for v in lo) for k in range(3)],[max(v[k] for v in hi) for k in range(3)]]
def dims(b):return [round(b[1][k]-b[0][k],3) for k in range(3)]
def centre(b):return [(b[0][k]+b[1][k])/2 for k in range(3)]
def world_aabb(b,m):
    pts=[]
    for mask in range(8):
        p=[b[(mask>>k)&1][k] for k in range(3)]
        pts.append(apply(m,p))
    return [[round(min(p[k] for p in pts),3) for k in range(3)],[round(max(p[k] for p in pts),3) for k in range(3)]]
def build():
    doc=read_glb(); nodes=doc["nodes"]; parents={}
    module=json.loads(MODULE.read_text())
    expected={x["name"] for x in module["geometry_audit"]["bearing_mounting_foot_checks"]}
    all_foot_nodes=sorted(n.get("name","") for n in nodes if n.get("name","").endswith("mounting foot"))
    unlisted_foot_nodes=sorted(set(all_foot_nodes)-expected)
    for i,n in enumerate(nodes):
        for child in n.get("children",[]):parents[child]=i
    cache={}
    def world(i):
        if i not in cache:
            m=local(nodes[i]); cache[i]=mm(world(parents[i]),m) if i in parents else m
        return cache[i]
    portal=json.loads(PORTAL.read_text()); tr=portal["transform"]; rot=tr["rotation_matrix"]; shift=tr["translation_xyz_mm"]
    feet={}
    for i,n in enumerate(nodes):
        name=n.get("name","")
        if name not in expected or "mesh" not in n:continue
        b=bounds(doc,n["mesh"])
        if b is None:continue
        wb=world_aabb(b,world(i)); prefix=name[:-len("mounting foot")].rstrip(); visuals=[]
        for j,bolt in enumerate(nodes):
            bn=bolt.get("name","")
            if not bn.startswith(prefix) or "foot bolt" not in bn.lower() or "mesh" not in bolt:continue
            bb=bounds(doc,bolt["mesh"])
            if bb is None:continue
            c=apply(world(j),centre(bb))
            visuals.append({"node_name":bn,"local_mesh_dimensions_mm":dims(bb),"module_mesh_centre_mm":[round(x,3) for x in c]})
        c=centre(wb); pc=[round(sum(rot[a][k]*c[k] for k in range(3))+shift[a],3) for a in range(3)]
        feet[name]={"node_index":i,"module_aabb_mm":wb,"module_aabb_dimensions_mm":dims(wb),"module_aabb_centre_mm":[round(x,3) for x in c],"portal_aabb_centre_xyz_mm":pc,"source_mesh_dimensions_mm":dims(b),"separate_fastener_visuals":visuals,"fastener_visual_count":len(visuals)}
    if set(feet)!=expected:raise ValueError(f"Metadata-listed mounting feet missing from GLB: {sorted(expected-set(feet))}")
    if {v["fastener_visual_count"] for v in feet.values()}!={2}:raise ValueError("Each foot must have exactly two associated visual fastener nodes")
    fast=[x for v in feet.values() for x in v["separate_fastener_visuals"]]
    if {tuple(x["local_mesh_dimensions_mm"]) for x in fast}!={(6.0,6.0,6.0)}:raise ValueError("Unexpected foot-fastener mesh envelope")
    return {"study":"tr24x5_v3_mounting_foot_geometry_audit_v1","status":"NINE_FOOT_ENVELOPES_AND_GRAPHIC_FASTENER_OBJECTS_EXTRACTED_NO_ENGINEERED_JOINT_DEFINED","source_glb":str(GLB.relative_to(ROOT)),"source_metadata":[str(MODULE.relative_to(ROOT)),str(PORTAL.relative_to(ROOT))],"method":"GLB v2 JSON and POSITION accessor bounds, transformed through node hierarchy. Mesh bounds are not certified contact areas or hole geometry.","module_coordinate_convention":"X across screw axes, Y along screw axes, Z vertical.","portal_transform":tr,"foot_count":len(feet),"unlisted_mounting_foot_nodes_in_glb":unlisted_foot_nodes,"separate_fastener_visual_object_count":len(fast),"fastener_visual_local_mesh_envelope_mm":[6.0,6.0,6.0],"feet":feet,"verified_observations":["Nine distinct mounting-foot mesh nodes exist in the V3 GLB.","Each foot has two separately exported objects named as foot bolts.","Each foot-bolt visual mesh has a local 6 x 6 x 6 mm envelope.","Foot mesh bounds and centres are recorded in module and portal coordinates.","Visual fastener objects do not prove defined holes, thread engagement, grade, washer, preload or a validated bolted joint.","No weld object, weld size, fastener specification, contact stiffness or interface load is established."],"not_inferred":["The 6 mm visual envelope is not labelled M6 and is not a fastener specification.","No hole diameter, edge distance, bolt-spacing approval, bearing pressure or plate capacity is inferred.","Mesh AABBs are not treated as qualified contact footprints."],"next_required_inputs":["Confirm whether the 18 bolt visuals are intended fasteners or presentation geometry.","Specify hole shape, diameter and centre coordinates for every foot.","Specify bolt size, grade, engagement, washers and preload, or selected weld design.","Provide material/thickness details and six-component design wrenches at every foot."],"decision":"Geometry audit only. Keep local plate FEA blocked until attachment topology, material data and concurrent interface wrenches are available."}
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,default=DEFAULT);a=p.parse_args()
    r=build();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2,ensure_ascii=False)+"\n")
    print(f"feet={r['foot_count']}, separate_visual_fasteners={r['separate_fastener_visual_object_count']}, status={r['status']}")
if __name__=="__main__":main()
