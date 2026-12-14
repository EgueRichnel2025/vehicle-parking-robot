import bpy, json, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_deployment_sequence_v4.blend'
OUT=ROOT/'cad/reports/robot/front_arm_deployment_sequence_v4_collision_validation.json'
bpy.ops.wm.open_mainfile(filepath=str(SCENE)); scene=bpy.context.scene

lift=bpy.data.objects['Front_Left_Lift_Control_V4']
yaw=bpy.data.objects['Front_Left_Yaw_Control_V4']
stage1=bpy.data.objects['Front_Left_Telescopic_Stage_1_Control_V4']
stage2=bpy.data.objects['Front_Left_Telescopic_Stage_2_Control_V4']
stage3=bpy.data.objects['Front_Left_Telescopic_Stage_3_Control_V4']
stow=bpy.data.objects['Front_Left_Tip_Stow_Slide_Control_V4']
hinge=bpy.data.objects['Front_Left_Tip_Fold_Hinge_Control_V4']
car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']

payload_names=['Front_Left_sx+1_Offset_Link','Front_Left_sx+1_Lift_Stem','Front_Left_sx+1_Spherical_Seat','Front_Left_sx+1_Contact_Rubber','Front_Left_sx+1_Contact_Backing']
payload=[bpy.data.objects[n] for n in payload_names]
stage_meshes=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('DropV3_')]
boom_meshes=[o for o in bpy.data.objects if o.type=='MESH' and (
 o.name.startswith('Front_Left_Telescopic_') or o.name.startswith('Front_Left_Tip_Stow_'))]
stowed_shoes=[bpy.data.objects[n] for n in ['Active_Stored_Front_Left_sx+1_Stowed_Contact_Rubber','Active_Stored_Front_Left_sx+1_Stowed_Contact_Backing']]
# The existing V6 pivot block is the intentional bolted/mating interface for the new boom.
allowed_mount_interfaces={
 'Front_Compact_v2_deployed_35':'Existing front-left pivot support; the base boom is mounted to this block.'
}
excluded_mount=set(allowed_mount_interfaces)

def bounds(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box]
 return [(min(v[i] for v in pts),max(v[i] for v in pts)) for i in range(3)]
def overlap(a,b):
 return all(a[i][0]<=b[i][1]+1e-8 and b[i][0]<=a[i][1]+1e-8 for i in range(3))
def tri_data(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 tris=[]
 for p in o.data.polygons:
  ids=list(p.vertices)
  for k in range(1,len(ids)-1): tris.append((vs[ids[0]],vs[ids[k]],vs[ids[k+1]]))
 flat=[v for t in tris for v in t]
 faces=[(3*i,3*i+1,3*i+2) for i in range(len(tris))]
 return tris,BVHTree.FromPolygons(flat,faces,all_triangles=True,epsilon=1e-8)
def tri_intersect(a,b):
 ea=[a[1]-a[0],a[2]-a[1],a[0]-a[2]]
 eb=[b[1]-b[0],b[2]-b[1],b[0]-b[2]]
 na=ea[0].cross(ea[1]); nb=eb[0].cross(eb[1])
 axes=[na,nb]+[x.cross(na) for x in ea]+[x.cross(nb) for x in eb]+[x.cross(y) for x in ea for y in eb]
 for ax in axes:
  if ax.length_squared<1e-18: continue
  ax.normalize(); pa=[p.dot(ax) for p in a]; pb=[p.dot(ax) for p in b]
  if max(pa)<min(pb)-1e-8 or max(pb)<min(pa)-1e-8:return False
 return True

all_meshes=[o for o in bpy.data.objects if o.type=='MESH']
moving_boom=list(dict.fromkeys(boom_meshes+stage_meshes))
moving_tip=list(dict.fromkeys(stage_meshes+payload))
static_candidates=[o for o in all_meshes if o not in moving_boom and o not in moving_tip and o.name not in excluded_mount]
static_cache={o.name:(bounds(o),*tri_data(o)) for o in static_candidates}

def check_pose(label,moving,obstacles_cache,detail=False):
 bpy.context.view_layer.update()
 hit_count=pair_count=candidate_count=0; examples=[]
 for m in moving:
  mb=bounds(m); mt,mtree=tri_data(m)
  for name,(ob,ot,otree) in obstacles_cache.items():
   if not overlap(mb,ob): continue
   pair_count+=1; cand=mtree.overlap(otree); candidate_count+=len(cand)
   for i,j in cand:
    if tri_intersect(mt[i],ot[j]):
     hit_count+=1
     if len(examples)<10: examples.append({'moving':m.name,'obstacle':name,'moving_tri':i,'obstacle_tri':j})
 return {'label':label,'moving_meshes':len(moving),'obstacle_meshes':len(obstacles_cache),
         'aabb_pairs':pair_count,'bvh_candidates':candidate_count,
         'exact_triangle_intersections':hit_count,'collision_free':hit_count==0,'examples':examples}

results={'lift':[],'yaw':[],'stow_slide':[],'telescope_extension':[],'tip_vertical_alignment':[],'tip_unfold':[],'tip_drop':[]}
# Stage 1 — lift, 1 mm samples with the beam retracted and folded.
for zmm in range(37):
 scene.frame_set(1); lift.location=(-1.15217,-.120,.062+zmm/1000)
 yaw.rotation_euler.z=0
 stage1.location=(-.015,0,0); stage2.location=(-.030,0,0); stage3.location=(-.045,0,.0011)
 stow.location=(0,.070,0); hinge.location=(-.120,0,-.0041); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose('lift_%02dmm'%zmm,moving_boom,static_cache)
 results['lift'].append(r)
 if r['exact_triangle_intersections']: print('LIFT_COLLISION',zmm,r['examples'][:3])

# Stage 2 — yaw, 1 degree samples at 36 mm lift; opposing arm and shoe are actual stowed geometry.
for deg in range(91):
 scene.frame_set(16); lift.location=(-1.15217,-.120,.098)
 yaw.rotation_euler.z=math.radians(deg)
 stage1.location=(-.015,0,0); stage2.location=(-.030,0,0); stage3.location=(-.045,0,.0011)
 stow.location=(0,.070,0); hinge.location=(-.120,0,-.0041); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose('yaw_%03ddeg'%deg,moving_boom,static_cache)
 results['yaw'].append(r)
 if r['exact_triangle_intersections']: print('YAW_COLLISION',deg,r['examples'][:3])

# Stage 3 — retract the 70 mm tip stow slide after yaw, 5 mm samples.
for slide_mm in range(70,-1,-5):
 scene.frame_set(34); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(-.015,0,0); stage2.location=(-.030,0,0); stage3.location=(-.045,0,.0011)
 stow.location=(0,slide_mm/1000,0); hinge.location=(-.120,0,-.0041); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose('stow_slide_%02dmm'%slide_mm,moving_boom,static_cache)
 results['stow_slide'].append(r)
 if r['exact_triangle_intersections']: print('STOW_SLIDE_COLLISION',slide_mm,r['examples'][:3])

# Stage 4 — telescope extension, 5 mm increments, with the arm yawed and tip folded.
extension_samples=[]
for x in range(-15,-139,-5):
 extension_samples.append(('stage1',x, -30,-45))
for x in range(-30,-277,-5):
 extension_samples.append(('stage2',-138,x,-45))
for x in range(-45,-414,-5):
 extension_samples.append(('stage3',-138,-276,x))
extension_samples.append(('full',-138,-276,-413.897))
for label,x1,x2,x3 in extension_samples:
 scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(x1/1000,0,0); stage2.location=(x2/1000,0,0); stage3.location=(x3/1000,0,.0011)
 stow.location=(0,0,0); hinge.location=(-.120,0,-.0041); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose(f'extend_{label}_{x1}_{x2}_{x3}',moving_boom,static_cache)
 results['telescope_extension'].append(r)
 if r['exact_triangle_intersections']: print('EXTENSION_COLLISION',label,x1,x2,x3,r['examples'][:3])

# Stage 5 — raise the folded tip by 8 mm to its deployed alignment datum.
for z_mm in range(14):
 scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(-.138,0,0); stage2.location=(-.276,0,0); stage3.location=(-.413897,0,.0011)
 stow.location=(0,0,0); hinge.location=(-.120,0,(-.0041+z_mm/1000))
 hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose('tip_vertical_align_%02dmm'%z_mm,moving_boom,static_cache)
 results['tip_vertical_alignment'].append(r)
 if r['exact_triangle_intersections']: print('TIP_ALIGN_COLLISION',z_mm,r['examples'][:3])

# Stage 6 — unfold the tip frame 1 degree at a time after full extension and vertical alignment.
for deg in range(-90,1,1):
 scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(-.138,0,0); stage2.location=(-.276,0,0); stage3.location=(-.413897,0,.0011)
 stow.location=(0,0,0); hinge.location=(-.120,0,.0089); hinge.rotation_euler=(math.radians(deg),0,0); hinge.scale=(1,1,1)
 r=check_pose('tip_unfold_%+03ddeg'%deg,moving_boom,static_cache)
 results['tip_unfold'].append(r)
 if r['exact_triangle_intersections']: print('UNFOLD_COLLISION',deg,r['examples'][:3])

# Stage 6 — final deployed V6 payload and tip-drop path. The arm boom is the fixed mounting structure.
drop_keys=[(0,10),(4.5,8),(9,8),(13.5,6),(18,6),(22.5,4),(27,4),(31.5,2),(36,0)]
drop_cache={o.name:(bounds(o),*tri_data(o)) for o in static_candidates if o not in stowed_shoes}
for drop in range(37):
 for (d0,y0),(d1,y1) in zip(drop_keys,drop_keys[1:]):
  if d0<=drop<=d1:
   t=(drop-d0)/(d1-d0); y=y0+(y1-y0)*t; break
 scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(-.138,0,0); stage2.location=(-.276,0,0); stage3.location=(-.413897,0,.0011)
 stow.location=(0,0,0); hinge.location=(-.120,0,.0089); hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
 car.location=(0,0,-drop/1000); radial.location=(0,y/1000,0)
 r=check_pose('tip_drop_%02dmm'%drop,moving_tip,drop_cache)
 r['drop_mm']=drop; r['radial_slide_mm']=round(y,3)
 results['tip_drop'].append(r)
 if r['exact_triangle_intersections']: print('DROP_COLLISION',drop,y,r['examples'][:3])

# Envelope check for the stored assembly at the frame-1 pose.
scene.frame_set(1); lift.location=(-1.15217,-.120,.062); yaw.rotation_euler.z=0
stage1.location=(-.015,0,0); stage2.location=(-.030,0,0); stage3.location=(-.045,0,.0011)
stow.location=(0,.070,0); hinge.location=(-.120,0,-.0041); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
bpy.context.view_layer.update()
stored_objects=moving_boom+stowed_shoes
stored_bounds=[]
for o in stored_objects:
 b=bounds(o); stored_bounds.append(b)
envelope=[[round(min(b[i][0] for b in stored_bounds)*1000,2),round(max(b[i][1] for b in stored_bounds)*1000,2)] for i in range(3)]
nominal={'x':[-1670,-1050],'y':[-192,192],'z':[0,90]}
within=(envelope[0][0]>=nominal['x'][0] and envelope[0][1]<=nominal['x'][1] and
        envelope[1][0]>=nominal['y'][0] and envelope[1][1]<=nominal['y'][1] and
        envelope[2][0]>=nominal['z'][0] and envelope[2][1]<=nominal['z'][1])

def summarize(items):
 return {'states':len(items),'moving_meshes':items[0]['moving_meshes'] if items else 0,
         'obstacle_meshes':items[0]['obstacle_meshes'] if items else 0,
         'total_exact_intersections':sum(x['exact_triangle_intersections'] for x in items),
         'collision_free_all_samples':all(x['collision_free'] for x in items),
         'colliding_states':[x['label'] for x in items if not x['collision_free']][:30]}
summary={k:summarize(v) for k,v in results.items()}
summary['stored_envelope_mm']={'x':envelope[0],'y':envelope[1],'z':envelope[2]}
summary['within_nominal_compact_envelope']=within
summary['allowed_mount_interfaces']=allowed_mount_interfaces
summary['nominal_compact_envelope_mm']=nominal
summary['scope']='Exact triangle SAT/BVH screening of the four-stage boom, V3 tip stage, stored shoe and V6 deployed payload. Checks lift at 1 mm, yaw at 1 degree, the 70 mm tip stow slide at 5 mm, telescope strokes at 5 mm, 13 mm total tip vertical alignment at 1 mm, including the additional 5 mm storage compaction drop, tip unfolding at 1 degree, and the 37-state tip-drop path. The existing pivot block Front_Compact_v2_deployed_35 is excluded as the single intentional bolted/mating base interface. Nested boom-to-boom interfaces are intentional and are not tested against each other. The V6 pad handover is still a visibility-only representation; continuous collision between discrete samples, sliding fits, strength, load, deflection and lifting safety are not established.'
summary['decisions']={
 'boom_stowed_length_mm':195,'boom_deployed_reach_mm':563.897,
 'boom_stage_overlap_mm':[12,12,12],
 'tip_stow_slide_mm':70,'stored_shoe_inboard_offset_mm':135,'tip_fold_deg':-90,'tip_vertical_alignment_mm':13,'extra_stow_compaction_drop_mm':5,
 'active_shoe_handover':'stored shoe hidden / deployed V6 shoe shown; pickup coupling not modelled'
}
OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
# Update main sequence report with actual validator results.
main=ROOT/'cad/reports/robot/front_arm_deployment_sequence_v4.json'
d=json.loads(main.read_text(encoding='utf-8')); d['collision_validation']=summary
d['status']='validated' if all(x['collision_free_all_samples'] for x in summary.values() if isinstance(x,dict) and 'collision_free_all_samples' in x) and within else 'validation_has_issues'
main.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('SUMMARY',json.dumps(summary,indent=2,ensure_ascii=False))
print('REPORT',OUT)
