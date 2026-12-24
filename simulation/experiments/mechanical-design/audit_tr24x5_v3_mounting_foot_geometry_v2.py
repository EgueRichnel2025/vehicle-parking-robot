#!/usr/bin/env python3
"""Correctly transform V3 GLB mounting-foot geometry into module and portal frames."""
from __future__ import annotations
import argparse, json, math, struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
GLB=ROOT/"cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.glb"
MODULE=ROOT/"cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v3/tr24x5_dual_support_module_v3.json"
PORTAL=ROOT/"simulation/results/tr24x5_portal_module_integration_v2/tr24x5_portal_module_integration_v2.json"
DEFAULT=ROOT/"simulation/results/tr24x5_v3_mounting_foot_geometry_audit_v2/tr24x5_v3_mounting_foot_geometry_audit_v2.json"

# GLB export axes -> mechanical module axes: X_m=X_g, Y_m=-Z_g, Z_m=Y_g.
GLB_TO_MODULE=[[1.0,0.0,0.0],[0.0,0.0,-1.0],[0.0,1.0,0.0]]

def read_glb():
    raw=GLB.read_bytes()
    magic,version,total=struct.unpack_from("<4sII",raw,0)
    if magic!=b"glTF" or version!=2 or total!=len(raw):
        raise ValueError("Unexpected GLB v2 header")
    pos=12
    while pos+8<=len(raw):
        size,kind=struct.unpack_from("<I4s",raw,pos); pos+=8
        chunk=raw[pos:pos+size]; pos+=size
        if kind==b"JSON": return json.loads(chunk.decode("utf-8"))
    raise ValueError("GLB JSON chunk missing")

def mm(a,b):
    return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]

def local(n):
    if "matrix" in n:
        v=n["matrix"]
        return [[v[c*4+r] for c in range(4)] for r in range(4)]
    x,y,z,w=n.get("rotation",[0,0,0,1])
    sx,sy,sz=n.get("scale",[1,1,1])
    t=n.get("translation",[0,0,0])
    r=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
       [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
       [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    return [[r[0][0]*sx,r[0][1]*sy,r[0][2]*sz,t[0]],
            [r[1][0]*sx,r[1][1]*sy,r[1][2]*sz,t[1]],
            [r[2][0]*sx,r[2][1]*sy,r[2][2]*sz,t[2]],[0,0,0,1]]

def apply4(m,p):
    q=[*p,1.0]
    v=[sum(m[i][j]*q[j] for j in range(4)) for i in range(4)]
    return [v[i]/v[3] for i in range(3)]

def bounds(doc,mesh_index):
    lows=[]; highs=[]
    for prim in doc["meshes"][mesh_index].get("primitives",[]):
        ai=prim.get("attributes",{}).get("POSITION")
        if ai is not None:
            a=doc["accessors"][ai]
            if "min" in a and "max" in a:
                lows.append(a["min"]); highs.append(a["max"])
    if not lows: return None
    return [[min(v[k] for v in lows) for k in range(3)],
            [max(v[k] for v in highs) for k in range(3)]]

def aabb_from_points(points):
    return [[round(min(p[k] for p in points),3) for k in range(3)],
            [round(max(p[k] for p in points),3) for k in range(3)]]

def corners(b):
    return [[b[(mask>>k)&1][k] for k in range(3)] for mask in range(8)]

def dims(b): return [round(b[1][k]-b[0][k],3) for k in range(3)]
def centre(b): return [(b[0][k]+b[1][k])/2 for k in range(3)]

def convert_aabb(b,rotation,translation=(0,0,0)):
    pts=[]
    for p in corners(b):
        q=[sum(rotation[i][j]*p[j] for j in range(3))+translation[i] for i in range(3)]
        pts.append(q)
    return aabb_from_points(pts)

def build():
    doc=read_glb()
    nodes=doc["nodes"]
    parents={}
    for i,n in enumerate(nodes):
        for child in n.get("children",[]): parents[child]=i
    cache={}
    def world(i):
        if i not in cache:
            m=local(nodes[i])
            cache[i]=mm(world(parents[i]),m) if i in parents else m
        return cache[i]
    module=json.loads(MODULE.read_text())
    portal=json.loads(PORTAL.read_text())
    tr=portal["transform"]
    pR=tr["rotation_matrix"]; pT=tr["translation_xyz_mm"]
    expected_names={x["name"] for x in module["geometry_audit"]["bearing_mounting_foot_checks"]}
    unlisted=sorted(n.get("name","") for n in nodes if n.get("name","").endswith("mounting foot") and n.get("name","") not in expected_names)

    # Cross-check GLB export-axis mapping against the source module plate bounds.
    plate_matches=[(i,n) for i,n in enumerate(nodes) if n.get("name")=="Common bearing foundation | 20 mm concept plate"]
    if len(plate_matches)!=1: raise ValueError(f"Expected one foundation plate mesh node; got {len(plate_matches)}")
    pi,pn=plate_matches[0]
    pb=bounds(doc,pn["mesh"])
    plate_glb=convert_aabb(pb,[[1,0,0],[0,1,0],[0,0,1]]) # first apply node world matrix below
    plate_world=aabb_from_points([apply4(world(pi),p) for p in corners(pb)])
    plate_module=convert_aabb(plate_world,GLB_TO_MODULE)
    exp=module["geometry_audit"]["foundation_plate_bounds_mm"]
    expected_plate=[[exp["x"][0],exp["y"][0],exp["z"][0]],[exp["x"][1],exp["y"][1],exp["z"][1]]]
    if any(abs(plate_module[a][k]-expected_plate[a][k])>0.01 for a in range(2) for k in range(3)):
        raise ValueError(f"GLB-to-module mapping failed plate bounds cross-check: {plate_module} != {expected_plate}")

    feet={}
    for i,n in enumerate(nodes):
        name=n.get("name","")
        if name not in expected_names or "mesh" not in n: continue
        local_b=bounds(doc,n["mesh"])
        if local_b is None: continue
        glb_b=aabb_from_points([apply4(world(i),p) for p in corners(local_b)])
        module_b=convert_aabb(glb_b,GLB_TO_MODULE)
        module_c=centre(module_b)
        portal_b=convert_aabb(module_b,pR,pT)
        prefix=name[:-len("mounting foot")].rstrip()
        fasteners=[]
        for j,bolt in enumerate(nodes):
            bn=bolt.get("name","")
            if not bn.startswith(prefix) or "foot bolt" not in bn.lower() or "mesh" not in bolt: continue
            bb=bounds(doc,bolt["mesh"])
            if bb is None: continue
            gb= aabb_from_points([apply4(world(j),p) for p in corners(bb)])
            gc=centre(gb)
            mc=[round(sum(GLB_TO_MODULE[a][k]*gc[k] for k in range(3)),3) for a in range(3)]
            pc=[round(sum(pR[a][k]*mc[k] for k in range(3))+pT[a],3) for a in range(3)]
            mb=convert_aabb(gb,GLB_TO_MODULE)
            fasteners.append({"node_name":bn,
                "glb_world_centre_mm":[round(x,3) for x in gc],
                "module_centre_mm":mc,"portal_centre_mm":pc,
                "module_mesh_envelope_dimensions_mm":dims(mb)})
        if len(fasteners)!=2: raise ValueError(f"{name}: expected two fastener visuals, got {len(fasteners)}")
        edge_margins=[]
        for f in fasteners:
            # Mechanical mounting plane is module X-Y. Report purely geometric
            # envelope-to-foot-edge margin, not a drilled-hole or design edge distance.
            half=[v/2 for v in f["module_mesh_envelope_dimensions_mm"]]
            clear=[]
            for axis in (0,1):
                clear.append(round(min(f["module_centre_mm"][axis]-module_b[0][axis],
                    module_b[1][axis]-f["module_centre_mm"][axis])-half[axis],3))
            edge_margins.append({"fastener":f["node_name"],"visual_envelope_margin_to_module_xy_foot_edges_mm":clear})
        feet[name]={
            "glb_world_aabb_mm":glb_b,
            "module_aabb_mm":module_b,
            "module_aabb_dimensions_mm":dims(module_b),
            "module_centre_mm":[round(x,3) for x in module_c],
            "portal_aabb_mm":portal_b,
            "portal_centre_mm":[round(x,3) for x in centre(portal_b)],
            "fastener_visuals":fasteners,
            "visual_fastener_count":len(fasteners),
            "visual_edge_margin_checks":edge_margins
        }
    if set(feet)!=expected_names: raise ValueError(f"Missing metadata-listed feet: {sorted(expected_names-set(feet))}")
    fast=[f for v in feet.values() for f in v["fastener_visuals"]]
    if len(fast)!=18: raise ValueError(f"Expected 18 separate visual fasteners, got {len(fast)}")
    fast_dims={tuple(f["module_mesh_envelope_dimensions_mm"]) for f in fast}
    if fast_dims!={(6.0,6.0,6.0)}: raise ValueError(f"Unexpected fastener visual mesh dimensions: {fast_dims}")
    return {
      "study":"tr24x5_v3_mounting_foot_geometry_audit_v2",
      "status":"GLB_AXIS_MAPPING_CROSSCHECKED_NINE_FEET_AND_VISUAL_FASTENERS_EXTRACTED_NO_ENGINEERED_JOINT_DEFINED",
      "source_glb":str(GLB.relative_to(ROOT)),
      "source_metadata":[str(MODULE.relative_to(ROOT)),str(PORTAL.relative_to(ROOT))],
      "method":"GLB v2 POSITION bounds transformed through node hierarchy, then through an explicit export-axis-to-module rotation. Eight AABB corners are transformed to preserve orientation.",
      "coordinate_frames":{
        "glb_export_to_module_rotation_matrix":GLB_TO_MODULE,
        "equations":["X_module = X_glb","Y_module = -Z_glb","Z_module = Y_glb"],
        "module_to_portal_transform":tr
      },
      "plate_crosscheck":{
        "glb_world_aabb_mm":plate_world,
        "transformed_module_aabb_mm":plate_module,
        "module_metadata_expected_aabb_mm":expected_plate,
        "maximum_absolute_coordinate_error_mm":round(max(abs(plate_module[a][k]-expected_plate[a][k]) for a in range(2) for k in range(3)),6),
        "passed":True
      },
      "foot_count":len(feet),
      "separate_fastener_visual_object_count":len(fast),
      "fastener_visual_module_mesh_envelope_mm":[6.0,6.0,6.0],
      "unlisted_mounting_foot_nodes_in_glb":unlisted,
      "feet":feet,
      "verified_observations":[
        "The GLB export frame is not the module mechanical frame; the axis mapping is cross-checked against the exact foundation-plate bounds in module metadata.",
        "Nine bearing mounting feet listed in the module geometry audit were found and transformed correctly.",
        "Each of the nine feet has two separate fastener visual meshes, for 18 objects total.",
        "Each fastener visual mesh has a 6 x 6 x 6 mm envelope in the corrected module frame.",
        "Visual fastener centre positions and visual envelope margins to the foot perimeter are recorded."
      ],
      "not_inferred":[
        "The 6 mm visual envelope is not labelled M6 and is not a fastener specification.",
        "Visual edge margin is not a drilled-hole edge distance; no hole or thread geometry is verified.",
        "No bolt grade, engagement, washer, preload, weld, material, contact pressure, connection capacity or plate strength is inferred.",
        "The additional hydraulic absorber mounting-foot object is not one of the nine bearing feet and remains outside this register."
      ],
      "decision":"Corrected geometry audit only. Keep local plate FEA blocked until actual attachment topology, material data and concurrent six-component interface wrenches are available."
    }

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,default=DEFAULT)
    a=p.parse_args()
    result=build()
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print("plate_crosscheck=PASS")
    print(f"feet={result['foot_count']} separate_visual_fasteners={result['separate_fastener_visual_object_count']}")
    for name,item in result["feet"].items():
        print(name, "module_dimensions=",item["module_aabb_dimensions_mm"],"module_centre=",item["module_centre_mm"],
              "portal_centre=",item["portal_centre_mm"])
if __name__=="__main__": main()
