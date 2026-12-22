import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
path=base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"
bpy.ops.wm.open_mainfile(filepath=str(path))
def world_mesh(o):
    verts=[o.matrix_world @ v.co for v in o.data.vertices]
    polys=[list(p.vertices) for p in o.data.polygons]
    return verts,polys
def bounds(verts):
    return [[min(v[i] for v in verts),max(v[i] for v in verts)] for i in range(3)]
def tree(o):
    v,p=world_mesh(o)
    return BVHTree.FromPolygons(v,p,all_triangles=False,epsilon=1e-7),v,p
results=[]
for axle in ("Front","Rear"):
    for side,sign in (("Left",-1),("Right",1)):
        tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
        tv,tp=world_mesh(tyre)
        ttree=BVHTree.FromPolygons(tv,tp,all_triangles=False,epsilon=1e-7)
        candidates=[]
        for o in bpy.data.objects:
            if not o.name.startswith(axle+"_Compact_v2_deployed_"): continue
            if o.type!="MESH": continue
            v,p=world_mesh(o)
            bb=bounds(v); cx=(bb[0][0]+bb[0][1])/2
            cy=(bb[1][0]+bb[1][1])/2
            cz=(bb[2][0]+bb[2][1])/2
            dims=[a[1]-a[0] for a in bb]
            if sorted(round(x,3) for x in dims)==[0.016,0.07,0.09] and cy*sign>0:
                ptree=BVHTree.FromPolygons(v,p,all_triangles=False,epsilon=1e-7)
                cross=ptree.overlap(ttree)
                distances=[]
                near=[]
                for q in v:
                    hit=ttree.find_nearest(q)
                    if hit and hit[3] is not None:
                        distances.append(hit[3]); near.append((q,hit[0]))
                if distances:
                    imin=min(range(len(distances)),key=lambda i:distances[i])
                    min_dist=distances[imin]
                    min_pt=tuple(v[imin])
                    closest=tuple(ttree.find_nearest(v[imin])[0])
                else: min_dist=None; min_pt=None; closest=None
                candidates.append({
                    "pad":o.name,"pad_bounds_m":bb,"pad_center_m":[cx,cy,cz],
                    "pad_tire_surface_min_vertex_distance_mm":round(min_dist*1000,4) if min_dist is not None else None,
                    "pad_near_point_m":min_pt,"tire_nearest_point_m":closest,
                    "mesh_triangle_overlap_pairs":len(cross),
                })
        for c in candidates:
            c["axle"]=axle.lower(); c["wheel"]=side.lower()
            results.append(c)
print(json.dumps(results,indent=2))
out=base/"cad/reports/robot/wheel_platform_contact_bvh_audit_v1.json"
out.write_text(json.dumps({"method":"world-coordinate BVH triangle mesh overlap; vertex-to-triangle nearest distance for pad vertices only","results":results},indent=2)+"\\n")
print("REPORT",out)
