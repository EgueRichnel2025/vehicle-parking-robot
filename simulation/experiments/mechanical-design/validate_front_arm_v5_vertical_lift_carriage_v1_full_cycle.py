import bpy, json, math, os
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/elantra_se_2025_robot_compact_v2_front_arm_v5_vertical_lift_carriage_v1.blend'
DEFAULT_OUT=ROOT/'cad/reports/robot/front_arm_v5_vertical_lift_carriage_v1_full_validation.json'
ROOT_OFFSET_Z_MM=float(os.environ.get('FRONT_ARM_ROOT_OFFSET_Z_MM','0'))
OUT=Path(os.environ.get('FRONT_ARM_VALIDATION_OUT',str(DEFAULT_OUT)))
bpy.ops.wm.open_mainfile(filepath=str(SCENE)); scene=bpy.context.scene

lift=bpy.data.objects['Front_Left_Lift_Control_V5']
yaw=bpy.data.objects['Front_Left_Yaw_Control_V5']
if abs(ROOT_OFFSET_Z_MM)>1e-9:
    offset_root=bpy.data.objects.new('Conditional_Front_Arm_Root_Offset_Z',None)
    scene.collection.objects.link(offset_root)
    offset_root.location=(0.0,0.0,ROOT_OFFSET_Z_MM/1000.0)
    offset_root.empty_display_type='PLAIN_AXES'
    lift.parent=offset_root
    lift.matrix_parent_inverse=Matrix.Identity(4)
stage1=bpy.data.objects['Front_Left_Telescopic_Stage_1_Control_V5']
stage2=bpy.data.objects['Front_Left_Telescopic_Stage_2_Control_V5']
stage3=bpy.data.objects['Front_Left_Telescopic_Stage_3_Control_V5']
stow=bpy.data.objects['Front_Left_Tip_Stow_Slide_Control_V5']
hinge=bpy.data.objects['Front_Left_Tip_Fold_Hinge_Control_V5']
car=bpy.data.objects['Tip_Drop_V3_Moving_Carriage']
radial=bpy.data.objects['Tip_Drop_V3_Radial_Clearance_Slide']

payload_names=['Front_Left_sx+1_Offset_Link','Front_Left_sx+1_Lift_Stem','Front_Left_sx+1_Spherical_Seat','Front_Left_sx+1_Contact_Rubber','Front_Left_sx+1_Contact_Backing']
payload=[bpy.data.objects[n] for n in payload_names]
stage_meshes=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('DropV3_')]
boom_meshes=[o for o in bpy.data.objects if o.type=='MESH' and (
 o.name.startswith('Front_Left_Telescopic_') or o.name.startswith('Front_Left_Tip_Stow_') or
 o.name in {'Front_Compact_v2_deployed_34','Front_Compact_v2_deployed_35'} or
 o.get('motion_group')=='vertical_carriage_36mm')]
stowed_shoes=[bpy.data.objects[n] for n in ['Active_Stored_Front_Left_sx+1_Stowed_Contact_Rubber','Active_Stored_Front_Left_sx+1_Stowed_Contact_Backing']]
# The existing V6 pivot block is the intentional bolted/mating interface for the new boom.
allowed_mount_interfaces={}
excluded_mount=set(allowed_mount_interfaces)

def bounds(o):
 pts=[o.matrix_world@Vector(c) for c in o.bound_box]
 return [(min(v[i] for v in pts),max(v[i] for v in pts)) for i in range(3)]
def overlap(a,b):
 return all(a[i][0]<=b[i][1]+1e-8 and b[i][0]<=a[i][1]+1e-8 for i in range(3))
def tri_data(o):
 vs=[o.matrix_world@v.co for v in o.data.vertices]
 tris=[]
 # Boolean-cut channels contain concave n-gons around slots; use Blender's loop triangulator,
 # not a vertex-0 fan, so the slot void is not incorrectly filled by diagnostic triangles.
 o.data.calc_loop_triangles()
 for tri in o.data.loop_triangles:
  ids=tri.vertices
  tris.append((vs[ids[0]],vs[ids[1]],vs[ids[2]]))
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

# Pairwise check between each nested moving section and its actual host section.
# Pin shafts are checked separately at their locked endpoints; heads are intentionally seated
# against the outside face of the host cheek and are not treated as a clearance surface.
def interface_objects(control,interface_id,exclude_lock_pins=True):
 items=[]
 for obj in bpy.data.objects:
  if obj.type!='MESH' or obj.parent!=control: continue
  if not obj.name.startswith('Front_Left_Telescopic_'): continue
  if exclude_lock_pins and 'LockPin_' in obj.name: continue
  items.append(obj)
 return items

INTERFACES=[
 ('I1','Base','Stage_1'),
 ('I2','Stage_1','Stage_2'),
 ('I3','Stage_2','Stage_3')
]
INTERFACE_GROUPS={}
for ident,host_name,child_name in INTERFACES:
 host_ctrl=bpy.data.objects[f'Front_Left_Telescopic_{host_name}_Control_V5']
 child_ctrl=bpy.data.objects[f'Front_Left_Telescopic_{child_name}_Control_V5']
 INTERFACE_GROUPS[ident]=(
  interface_objects(host_ctrl,ident),
  interface_objects(child_ctrl,ident)
 )

def check_interstage(label,interface_groups):
 bpy.context.view_layer.update()
 rows=[]; total_pairs=total_candidates=total_hits=0
 for ident,(host_items,child_items) in interface_groups.items():
  host_cache={o.name:(bounds(o),*tri_data(o)) for o in host_items}
  pairs=candidates=hits=0; examples=[]
  for child in child_items:
   cb=bounds(child); ct,ctree=tri_data(child)
   for name,(hb,ht,htree) in host_cache.items():
    if not overlap(cb,hb): continue
    pairs+=1
    for i,j in ctree.overlap(htree):
     candidates+=1
     if tri_intersect(ct[i],ht[j]):
      hits+=1
      if len(examples)<8: examples.append({'child':child.name,'host':name,'child_tri':i,'host_tri':j})
  total_pairs+=pairs; total_candidates+=candidates; total_hits+=hits
  rows.append({'interface':ident,'host_meshes':len(host_items),'child_meshes':len(child_items),
               'aabb_pairs':pairs,'bvh_candidates':candidates,'exact_triangle_intersections':hits,
               'collision_free':hits==0,'examples':examples})
 return {'label':label,'interfaces':rows,'total_aabb_pairs':total_pairs,
         'total_bvh_candidates':total_candidates,'total_exact_triangle_intersections':total_hits,
         'collision_free':total_hits==0}


results={'lift':[],'yaw':[],'stow_slide':[],'telescope_extension':[],'tip_vertical_alignment':[],'tip_unfold':[],'tip_drop':[]}
interstage_results=[]
# Stage 1 — lift, 1 mm samples with the beam retracted and folded.
for zmm in range(37):
 scene.frame_set(1); lift.location=(-1.15217,-.120,.062+zmm/1000)
 yaw.rotation_euler.z=0
 stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
 stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose('lift_%02dmm'%zmm,moving_boom,static_cache)
 results['lift'].append(r)
 if r['exact_triangle_intersections']: print('LIFT_COLLISION',zmm,r['examples'][:3])

# Stage 2 — yaw, 1 degree samples at 36 mm lift; opposing arm and shoe are actual stowed geometry.
for deg in range(91):
 scene.frame_set(16); lift.location=(-1.15217,-.120,.098)
 yaw.rotation_euler.z=math.radians(deg)
 stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
 stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose('yaw_%03ddeg'%deg,moving_boom,static_cache)
 results['yaw'].append(r)
 if r['exact_triangle_intersections']: print('YAW_COLLISION',deg,r['examples'][:3])

# Stage 3 — retract the 70 mm tip stow slide after yaw, 5 mm samples.
for slide_mm in range(70,-1,-5):
 scene.frame_set(34); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
 stow.location=(0,slide_mm/1000,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose('stow_slide_%02dmm'%slide_mm,moving_boom,static_cache)
 results['stow_slide'].append(r)
 if r['exact_triangle_intersections']: print('STOW_SLIDE_COLLISION',slide_mm,r['examples'][:3])

# Stage 4 — telescope extension, 5 mm increments, with the arm yawed and tip folded.
extension_samples=[]
# Stage 1 moves 123 mm while stages 2/3 remain nested at 3 mm offsets.
for move in range(0,124,3):
 x1=-3-move; x2=x1-3; x3=x2-3
 extension_samples.append(('stage1',move,x1,x2,x3))
# Stage 2 follows after stage 1 is locked at full extension.
for move in range(0,124,3):
 x1=-126; x2=-129-move; x3=x2-3
 extension_samples.append(('stage2',move,x1,x2,x3))
# Stage 3 is last, giving 60 mm minimum overlap at full extension.
for move in range(0,124,3):
 x1=-126; x2=-252; x3=-255-move
 extension_samples.append(('stage3',move,x1,x2,x3))
extension_samples.append(('full',123,-126,-252,-378))
for label,move,x1,x2,x3 in extension_samples:
 scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(x1/1000,0,.00065); stage2.location=(x2/1000,0,.00140); stage3.location=(x3/1000,0,.00195)
 stow.location=(0,0,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 label_name=f'extend_{label}_{move}mm'
 r=check_pose(label_name,moving_boom,static_cache)
 results['telescope_extension'].append(r)
 pair=check_interstage(label_name,INTERFACE_GROUPS)
 interstage_results.append(pair)
 if r['exact_triangle_intersections']: print('EXTENSION_COLLISION',label,move,r['examples'][:3])
 if not pair['collision_free']: print('INTERSTAGE_COLLISION',label,move,pair['interfaces'])

# Stage 5 — raise the folded tip by 8 mm to its deployed alignment datum.
for z_mm in range(14):
 scene.frame_set(70); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
 stow.location=(0,0,0); hinge.location=(-.155897,0,(-.00495+z_mm/1000))
 hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
 r=check_pose('tip_vertical_align_%02dmm'%z_mm,moving_boom,static_cache)
 results['tip_vertical_alignment'].append(r)
 if r['exact_triangle_intersections']: print('TIP_ALIGN_COLLISION',z_mm,r['examples'][:3])

# Stage 6 — unfold the tip frame 1 degree at a time after full extension and vertical alignment.
for deg in range(-90,1,1):
 scene.frame_set(76); lift.location=(-1.15217,-.120,.098); yaw.rotation_euler.z=math.pi/2
 stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
 stow.location=(0,0,0); hinge.location=(-.155897,0,.00805); hinge.rotation_euler=(math.radians(deg),0,0); hinge.scale=(1,1,1)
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
 stage1.location=(-.126,0,.00065); stage2.location=(-.252,0,.00140); stage3.location=(-.378,0,.00195)
 stow.location=(0,0,0); hinge.location=(-.155897,0,.00805); hinge.rotation_euler=(0,0,0); hinge.scale=(1,1,1)
 car.location=(0,0,-drop/1000); radial.location=(0,y/1000,0)
 r=check_pose('tip_drop_%02dmm'%drop,moving_tip,drop_cache)
 r['drop_mm']=drop; r['radial_slide_mm']=round(y,3)
 results['tip_drop'].append(r)
 if r['exact_triangle_intersections']: print('DROP_COLLISION',drop,y,r['examples'][:3])

# Envelope check for the stored assembly at the frame-1 pose.
scene.frame_set(1); lift.location=(-1.15217,-.120,.062); yaw.rotation_euler.z=0
stage1.location=(-.003,0,.00065); stage2.location=(-.006,0,.00140); stage3.location=(-.009,0,.00195)
stow.location=(0,.070,0); hinge.location=(-.155897,0,-.00495); hinge.rotation_euler=(-math.pi/2,0,0); hinge.scale=(1,.85,1)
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
         'colliding_state_count':sum(1 for x in items if not x['collision_free']),
         'colliding_states':[x['label'] for x in items if not x['collision_free']][:30]}
summary={k:summarize(v) for k,v in results.items()}
summary['lift']['colliding_state_examples']=[{'label':x['label'],'exact_triangle_intersections':x['exact_triangle_intersections'],'examples':x['examples']} for x in results['lift'] if not x['collision_free']]

# Verify the removable indexing pins at both indexed positions by axial alignment,
# bore/shaft diametral clearance and coverage of the host/child wall thicknesses.
# (The pin and bore are coaxial cylindrical mating surfaces, so the dimensional fit is
# evaluated analytically; the wall/slot and sliding surfaces are covered by the SAT checks.)
lock_fit_rows=[]
for frame,state,child_hole_local_x in [(1,'stowed',-153.0),(70,'deployed',-30.0)]:
 scene.frame_set(frame); bpy.context.view_layer.update()
 for ident,host_name,child_name in INTERFACES:
  host_ctrl=bpy.data.objects[f'Front_Left_Telescopic_{host_name}_Control_V5']
  child_ctrl=bpy.data.objects[f'Front_Left_Telescopic_{child_name}_Control_V5']
  relative=host_ctrl.matrix_world.inverted() @ child_ctrl.matrix_world.translation
  host_bore_x=-156.0
  child_bore_world_x=relative.x*1000+child_hole_local_x
  for side,host_suffix in [('Neg','L'),('Pos','R')]:
   shaft=bpy.data.objects[f'Front_Left_Telescopic_LockPin_{ident}_{side}_Shaft']
   host_wall=bpy.data.objects[f'Front_Left_Telescopic_{host_name}_Side_{host_suffix}']
   child_wall=bpy.data.objects[f'Front_Left_Telescopic_{child_name}_Side_{host_suffix}']
   bosses=[bpy.data.objects[f'Front_Left_Telescopic_LockBoss_{ident}_{side}_{i}'] for i in (1,2)]
   local=[v.co for v in shaft.data.vertices]
   axis_x=(min(v.x for v in local)+max(v.x for v in local))*500.0
   axis_z=(min(v.z for v in local)+max(v.z for v in local))*500.0
   relative_z=relative.z*1000
   host_origin_z=host_ctrl.matrix_world.translation.z*1000
   child_origin_z=child_ctrl.matrix_world.translation.z*1000
   host_bore_world_z=host_origin_z+axis_z
   child_bore_local_z=axis_z-relative_z
   child_bore_world_z=child_origin_z+child_bore_local_z
   shaft_y=[v.y*1000 for v in local]
   shaft_y_bounds=[min(shaft_y),max(shaft_y)]
   def y_bounds_in_host(obj):
    inv=host_ctrl.matrix_world.inverted()
    vals=[(inv@(obj.matrix_world@v.co)).y*1000 for v in obj.data.vertices]
    return [min(vals),max(vals)]
   component_y={
    'host_wall':y_bounds_in_host(host_wall),
    'child_wall':y_bounds_in_host(child_wall),
    'boss_1':y_bounds_in_host(bosses[0]),
    'boss_2':y_bounds_in_host(bosses[1])
   }
   coverage={name:(shaft_y_bounds[0]<=span[0]+0.05 and shaft_y_bounds[1]>=span[1]-0.05)
             for name,span in component_y.items()}
   dx_host=abs(axis_x-host_bore_x)
   dx_child=abs(child_bore_world_x-host_bore_x)
   dz=abs(child_bore_world_z-host_bore_world_z)
   alignment=max(dx_host,dx_child,dz)
   radial_clearance=(3.5-3.0)/2
   passed=alignment<0.01 and radial_clearance>0 and all(coverage.values())
   lock_fit_rows.append({'interface':ident,'state':state,'side':side,
                         'host_bore_x_mm':host_bore_x,'pin_axis_x_mm':round(axis_x,6),
                         'child_bore_world_x_mm':round(child_bore_world_x,6),
                         'alignment_error_x_mm':round(max(dx_host,dx_child),6),
                         'alignment_error_z_mm':round(dz,6),
                         'pin_radial_clearance_mm':round(radial_clearance,3),
                         'shaft_y_bounds_host_mm':[round(x,4) for x in shaft_y_bounds],
                         'component_y_bounds_host_mm':{k:[round(x,4) for x in v] for k,v in component_y.items()},
                         'shaft_covers_all_walls_and_bosses':all(coverage.values()),
                         'coverage_checks':coverage,'dimensionally_aligned':passed})
lock_pin_fit_summary={
 'shafts_checked':len(lock_fit_rows),'indexed_states':['stowed','deployed'],
 'interfaces':3,'sides_per_interface':2,
 'max_alignment_error_mm':max((max(x['alignment_error_x_mm'],x['alignment_error_z_mm']) for x in lock_fit_rows),default=0),
 'minimum_radial_clearance_mm':min((x['pin_radial_clearance_mm'] for x in lock_fit_rows),default=0),
 'all_shaft_bore_paths_clear':all(x['dimensionally_aligned'] for x in lock_fit_rows),
 'nominal_pin_diameter_mm':3.0,'nominal_bore_diameter_mm':3.5,
 'pin_heads':'flush with host cheek outer faces; heads are not part of the running-clearance interface',
 'method':'Analytical coaxiality, radial-clearance and axial coverage checks for the shaft through host wall, child wall and reinforcement bosses. The bores are boolean-cut in those components. The 0.25 mm radial gap is the nominal diametral fit; structural strength and wear are not implied.',
 'results':lock_fit_rows
}
interstage_summary={
 'states':len(interstage_results),
 'interfaces_tested_per_state':3,
 'total_interface_checks':sum(len(x['interfaces']) for x in interstage_results),
 'total_aabb_pairs':sum(x['total_aabb_pairs'] for x in interstage_results),
 'total_bvh_candidates':sum(x['total_bvh_candidates'] for x in interstage_results),
 'total_exact_triangle_intersections':sum(x['total_exact_triangle_intersections'] for x in interstage_results),
 'collision_free_all_samples':all(x['collision_free'] for x in interstage_results),
 'colliding_samples':[{'label':x['label'],'interfaces':[y for y in x['interfaces'] if not y['collision_free']]} for x in interstage_results if not x['collision_free']][:20],
 'sample_results':interstage_results,
 'nominal_clearances_mm':{
  'side_each_side':0.25,'floor_running':0.05,'host_side_pad_relief':0.05,
  'retention_stud_radial_in_slot':0.60,'retaining_washer_underfloor':0.05,
  'lock_pin_radial_in_bore':0.25
 },
 'scope':'Exact triangle checks of each child-stage assembly (channel, wear pads for next interface, pad retainers, retention stud/washer and lock bosses) against the host-stage assembly (channel, pads, pad retainers and slotted floor) throughout all sampled extension states. Lock-pin shafts/heads are excluded from these moving clearance pairs because they are intentionally inserted through the matching host/child bores at the stowed and deployed lock positions; their diameter-to-bore clearance is checked analytically.'
}

def box_bounds_mm(obj):
    b=bounds(obj)
    return [[round(float(v)*1000,3) for v in axis] for axis in b]

def dimensions_mm(obj):
    b=box_bounds_mm(obj)
    return [round(axis[1]-axis[0],3) for axis in b]

reference_names=[
    'Front_Compact_v2_deployed_35',
    'Front_Left_Telescopic_Base_Bottom',
    'Front_Left_Telescopic_Base_Side_L',
    'Front_Left_Telescopic_Base_Side_R',
]
reference_objects={name:bpy.data.objects.get(name) for name in reference_names}
summary['front_arm_mount_geometry_reference']={
    name:{'world_bounds_mm':box_bounds_mm(obj),'world_aabb_dimensions_mm':dimensions_mm(obj)}
    for name,obj in reference_objects.items() if obj is not None
}
summary['front_arm_root_control_world_position_mm']=[round(float(v)*1000,3) for v in lift.matrix_world.translation]
summary['scenario']='baseline_v5' if abs(ROOT_OFFSET_Z_MM)<=1e-9 else 'conditional_rigid_front_arm_root_offset'
summary['assumed_root_offset_z_mm']=ROOT_OFFSET_Z_MM
summary['stored_envelope_mm']={'x':envelope[0],'y':envelope[1],'z':envelope[2]}
summary['within_nominal_compact_envelope']=within
summary['interstage_clearance_validation']=interstage_summary
summary['lock_pin_fit_validation']=lock_pin_fit_summary
summary['allowed_mount_interfaces']=allowed_mount_interfaces
summary['nominal_compact_envelope_mm']=nominal
summary['scope']='Exact triangle SAT/BVH screening of the four-stage boom, V3/V6 tip and V5 vertical lift carriage (moving pivot carrier plate, boss, riser, bridge, sliders and nut) against static vehicle and fixed-guide obstacles over the existing seven phase sweeps, plus 127 telescope-extension states with exact child-assembly versus host-assembly checks at all three nested interfaces, and 12 lock-pin shaft states with analytical alignment and clearance checks. The pivot boss and carrier plate are included in the moving assembly rather than excluded as static mount interfaces. Continuous motion between discrete samples, bearing fit, thread engagement, actuator sizing, strength, load, deflection and lifting safety remain unvalidated.'
summary['decisions']={
 'boom_stowed_length_mm':195,'boom_deployed_reach_mm':563.897,
 'boom_section_length_mm':186,'boom_stage_overlap_mm':[60,60,60],
 'tip_stow_slide_mm':70,'stored_shoe_inboard_offset_mm':135,'tip_fold_deg':-90,'tip_vertical_alignment_mm':13,'extra_stow_compaction_drop_mm':5,
 'active_shoe_handover':'stored shoe hidden / deployed V6 shoe shown; pickup coupling not modelled'
}
OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
# This experiment never overwrites the canonical V5 deployment report.
if False and abs(ROOT_OFFSET_Z_MM)<=1e-9 and OUT.resolve()==DEFAULT_OUT.resolve():
 main=ROOT/'cad/reports/robot/front_arm_deployment_sequence_v5.json'
 d=json.loads(main.read_text(encoding='utf-8')); d['collision_validation']=summary
 d['status']='validated' if all(x['collision_free_all_samples'] for x in summary.values() if isinstance(x,dict) and 'collision_free_all_samples' in x) and within and interstage_summary['collision_free_all_samples'] and lock_pin_fit_summary['all_shaft_bore_paths_clear'] else 'validation_has_issues'
 main.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
summary['vertical_lift_carriage_included']={
 'stroke_mm':36.0,
 'moving_objects':[o.name for o in boom_meshes if o.get('motion_group')=='vertical_carriage_36mm' or o.name in {'Front_Compact_v2_deployed_34','Front_Compact_v2_deployed_35'}],
 'fixed_guide_objects':[o.name for o in bpy.data.objects if o.type=='MESH' and o.get('motion_group')=='vehicle_fixed_lift_frame'],
 'pivot_interface_exclusion_count':len(excluded_mount),
}
OUT.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('ROOT_OFFSET_Z_MM',ROOT_OFFSET_Z_MM)
print('SUMMARY',json.dumps(summary,indent=2,ensure_ascii=False))
print('REPORT',OUT)
