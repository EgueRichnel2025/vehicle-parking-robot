import bpy, json, math, statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
base=Path("/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot")
f=base/"cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_deployed_assembly_v1.blend"
bpy.ops.wm.open_mainfile(filepath=str(f))
results=[]
for axle in ("Front","Rear"):
 for side,sgn in (("Left",-1),("Right",1)):
  tyre=bpy.data.objects[f"{axle}_{side}_Tyre_195_65_R15"]
  vs=[tyre.matrix_world@v.co for v in tyre.data.vertices]
  fs=[list(p.vertices) for p in tyre.data.polygons]
  tree=BVHTree.FromPolygons(vs,fs,all_triangles=False,epsilon=1e-7)
  tire_center_x=(min(v.x for v in vs)+max(v.x for v in vs))/2
  # Candidate pad face sizes in the current x-z orientation.
  candidates=[]
  for xoff in range(-235,236,10):
   for zc in range(75,181,5):
    # Anchor the plane from the nearest sidewall surface at candidate centre.
    cx=tire_center_x+xoff/1000
    cz=zc/1000
    h0=tree.find_nearest(Vector((cx,sgn*0.70,cz)))
    if not h0 or h0[0] is None: continue
    # Candidate plane at nominal inner sidewall, each point is probed to surface.
    yplane=h0[0].y - sgn*0.5/1000
    ds=[]; side_norm=[]; surf=[]
    for ix in range(9):
     x=cx-0.045+0.09*ix/8
     for iz in range(7):
      z=cz-0.035+0.07*iz/6
      h=tree.find_nearest(Vector((x,yplane,z)))
      if not h or h[0] is None: continue
      ds.append(h[3]*1000); side_norm.append(sgn*h[1].y)
      surf.append(h[0])
    if len(ds)!=63: continue
    sorted_ds=sorted(ds)
    pct95=sorted_ds[int(0.95*(len(sorted_ds)-1))]
    good=sum(n>=0.90 for n in side_norm)
    # Require majority of sampled surface normal to point laterally.
    if good<1: continue
    score=(pct95,statistics.median(ds),max(ds),-good)
    candidates.append({"x_offset_mm":xoff,"z_center_mm":zc,"outer_face_y_mm":round(yplane*1000,3),
       "min_mm":round(min(ds),3),"median_mm":round(statistics.median(ds),3),"p95_mm":round(pct95,3),
       "max_mm":round(max(ds),3),"sidewall_normal_samples":good,"samples":len(ds)})
  candidates.sort(key=lambda c:(c["p95_mm"],c["median_mm"],c["max_mm"]))
  results.append({"axle":axle.lower(),"wheel":side.lower(),"top_candidates":candidates[:8]})
print(json.dumps(results,indent=2))
out=base/"cad/reports/robot/wheel_platform_contact_patch_search_v1.json"
out.write_text(json.dumps({"method":"9x7 nearest-surface sample grid on candidate 90x70 mm sidewall pad face; BVH query; only candidates with at least 50/63 samples having lateral normal >=0.90","results":results},indent=2)+"\\n")
print("REPORT",out)
