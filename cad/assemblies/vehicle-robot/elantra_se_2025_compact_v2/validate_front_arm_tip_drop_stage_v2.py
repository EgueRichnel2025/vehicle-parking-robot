import bpy, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path('/run/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_tip_drop_stage_v2.blend'
OUT=ROOT/'cad/reports/robot/front_arm_tip_drop_stage_v2_collision_validation.json'
bpy.ops.wm.open_mainfile(filepath=str(SCENE)); scene=bpy.context.scene
payload_names={'Front_Left_sx+1_Offset_Link','Front_Left_sx+1_Lift_Stem','Front_Left_sx+1_Spherical_Seat','Front_Left_sx+1_Contact_Rubber','Front_Left_sx+1_Contact_Backing'}
arm_name='Front_Compact_v2_deployed_36'; tel_name='Front_Compact_v2_deployed_37'
stage=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('DropV2_')]
payload=[bpy.data.objects[n] for n in payload_names]
excluded={arm_name,tel_name}
obstacles=[o for o in bpy.data.objects if o.type=='MESH' and o not in stage and o not in payload and o.name not in excluded]

def bounds(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box]
 return [(min(v[i] for v in pts),max(v[i] for v in pts)) for i in range(3)]
def aabb_overlap(a,b,tol=1e-8):
 return all(a[i][0]<=b[i][1]+tol and b[i][0]<=a[i][1]+tol for i in range(3))
def tri_data(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices]; tris=[]
 for poly in o.data.polygons:
  ids=list(poly.vertices)
  for k in range(1,len(ids)-1): tris.append((vs[ids[0]],vs[ids[k]],vs[ids[k+1]]))
 flat=[p for tri in tris for p in tri]; faces=[(3*i,3*i+1,3*i+2) for i in range(len(tris))]
 tree=BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
 return tris,tree
def tri_intersect(a,b,eps=1e-8):
 ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]; eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
 na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
 axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
 for axis in axes:
  if axis.length_squared<1e-18: continue
  axis.normalize(); pa=[p.dot(axis) for p in a]; pb=[p.dot(axis) for p in b]
  if max(pa)<min(pb)-eps or max(pb)<min(pa)-eps: return False
 return True

results=[]; total_candidates=0; total_exact=0
for frame in (34,36,38,40):
 scene.frame_set(frame); bpy.context.view_layer.update()
 obs_bounds={o.name:bounds(o) for o in obstacles}
 frame_details=[]; tested=0; candidates_count=0; hits=0
 for moving in stage+payload:
  mb=bounds(moving)
  near=[o for o in obstacles if aabb_overlap(mb,obs_bounds[o.name])]
  for other in near:
   tested+=1
   mtree_data=tri_data(moving); otree_data=tri_data(other)
   mt,mtree=mtree_data; ot,otree=otree_data
   cands=mtree.overlap(otree); candidates_count+=len(cands)
   exact=[(i,j) for i,j in cands if tri_intersect(mt[i],ot[j])]
   if exact:
    hits+=len(exact); frame_details.append({'stage_object':moving.name,'obstacle':other.name,'bvh_candidates':len(cands),'exact_triangle_intersections':len(exact),'examples':exact[:8]})
 total_candidates+=candidates_count; total_exact+=hits
 results.append({'frame':frame,'drop_mm':round(-scene.objects['Tip_Drop_V2_Moving_Carriage'].location.z*1000,3),'aabb_candidate_pairs_tested':tested,'bvh_triangle_candidates':candidates_count,'exact_triangle_intersections':hits,'details':frame_details})
summary={'schema_version':'1.0','status':'collision_screen_completed','scene':str(SCENE),'frames_checked':[34,36,38,40],'stage_mesh_objects':len(stage),'payload_mesh_objects':len(payload),'obstacle_mesh_objects_available':len(obstacles),'excluded_mount_interfaces':[arm_name,tel_name],'total_aabb_candidate_pairs_tested':sum(x['aabb_candidate_pairs_tested'] for x in results),'total_bvh_triangle_candidates':total_candidates,'total_exact_triangle_intersections':total_exact,'all_sampled_frames_collision_free':total_exact==0,'frame_results':results,'scope':'Exact triangle-BVH screen for new V2 fixed/moving stage meshes plus the V6 front-left link/stem/seat/rubber/backing against all other scene meshes. The selected arm and telescope are excluded as intentional mount interfaces. Stage-internal interfaces are not tested. This is a discrete four-frame screen, not continuous collision detection or a structural/safety validation.'}
OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps({k:summary[k] for k in ['status','frames_checked','stage_mesh_objects','payload_mesh_objects','obstacle_mesh_objects_available','total_aabb_candidate_pairs_tested','total_bvh_triangle_candidates','total_exact_triangle_intersections','all_sampled_frames_collision_free']},indent=2))
for r in results:
 print('FRAME',r['frame'],'DROP_MM',r['drop_mm'],'HITS',r['exact_triangle_intersections'])
 if r['details']: print(json.dumps(r['details'],indent=2))
print('REPORT',OUT)
