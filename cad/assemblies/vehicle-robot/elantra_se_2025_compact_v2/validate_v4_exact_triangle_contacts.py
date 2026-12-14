import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
SCENE=ROOT/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_contact_shoes_prototype_v6.blend"
OUT=ROOT/"cad/reports/robot/wheel_contact_shoes_v6_exact_triangle_validation.json"
bpy.ops.wm.open_mainfile(filepath=str(SCENE))

def triangulate_mesh(obj):
    verts=[obj.matrix_world@v.co for v in obj.data.vertices]
    tris=[]
    for poly in obj.data.polygons:
        ids=list(poly.vertices)
        for i in range(1,len(ids)-1):
            tris.append((verts[ids[0]],verts[ids[i]],verts[ids[i+1]]))
    return verts,tris

def triangle_intersect(a,b,eps=1e-8):
    # 3D separating-axis test: triangle normals and all edge cross-products.
    ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
    eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
    na=ea[0].cross(ea[1])
    nb=eb[0].cross(eb[1])
    axes=[na,nb]
    # In-plane perpendicular axes are essential when the triangles are coplanar.
    axes.extend(x.cross(na) for x in ea)
    axes.extend(x.cross(nb) for x in eb)
    axes.extend(x.cross(y) for x in ea for y in eb)
    for axis in axes:
        if axis.length_squared < 1e-18:
            continue
        axis=axis.normalized()
        pa=[p.dot(axis) for p in a]
        pb=[p.dot(axis) for p in b]
        if max(pa)<min(pb)-eps or max(pb)<min(pa)-eps:
            return False
    return True

def nearest_mesh_gap(tree,verts):
    ds=[tree.find_nearest(p)[3]*1000 for p in verts]
    ds.sort()
    return {"vertex_min_mm":round(ds[0],3),"vertex_p05_mm":round(ds[int(.05*(len(ds)-1))],3),
            "vertex_median_mm":round(ds[len(ds)//2],3),"vertex_max_mm":round(ds[-1],3)}

results=[]
for axle in ("Front","Rear"):
  for side in ("Left","Right"):
    tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
    tyre_verts,tyre_tris=triangulate_mesh(tyre)
    tyre_flat=[v for tri in tyre_tris for v in tri]
    tyre_faces=[list(range(3*i,3*i+3)) for i in range(len(tyre_tris))]
    tyre_tree=BVHTree.FromPolygons(tyre_flat,tyre_faces,all_triangles=True,epsilon=1e-8)
    for sx in (-1,1):
      tag=f"{axle}_{side}_sx{sx:+d}"
      for layer in ("_Contact_Rubber","_Contact_Backing","_Offset_Link","_Lift_Stem","_Spherical_Seat"):
        obj=bpy.data.objects[tag+layer]
        verts,tris=triangulate_mesh(obj)
        tri_tree=BVHTree.FromPolygons([v for tri in tris for v in tri],
                                     [list(range(3*i,3*i+3)) for i in range(len(tris))],
                                     all_triangles=True,epsilon=1e-8)
        candidates=tri_tree.overlap(tyre_tree)
        exact=[]
        for i,j in candidates:
            if triangle_intersect(tris[i],tyre_tris[j]):
                exact.append((i,j))
        dist=nearest_mesh_gap(tyre_tree,verts)
        results.append({
          "pad":tag,"layer":layer,"mesh_triangles":len(tris),
          "bvh_candidate_triangle_pairs":len(candidates),
          "exact_triangle_intersections":len(exact),
          "exact_examples":[{"shoe_triangle":i,"tyre_triangle":j} for i,j in exact[:20]],
          "vertex_to_tyre_surface":dist
        })

summary={
 "scene":str(SCENE),
 "test":"BVH candidate pairs followed by 3D triangle-triangle separating-axis test",
 "exact_intersection_pairs":sum(x["exact_triangle_intersections"] for x in results),
 "bvh_candidate_pairs":sum(x["bvh_candidate_triangle_pairs"] for x in results),
 "parts_tested":len(results),
 "results":results,
 "qualification":"This validates geometric non-intersection only against the idealized tyre meshes. It does not establish tyre contact pressure, elastomer deformation or load capacity."
}
OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n")
print(json.dumps({k:summary[k] for k in ("test","exact_intersection_pairs","bvh_candidate_pairs","parts_tested")},indent=2))
for r in results:
 print(r["pad"],r["layer"],"candidate",r["bvh_candidate_triangle_pairs"],"exact",r["exact_triangle_intersections"],"gap",r["vertex_to_tyre_surface"])
print("REPORT",OUT)
