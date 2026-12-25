#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reconstruct paired cable paths through the full vehicle proxy scene and screen clearances."""
from __future__ import annotations
import hashlib,importlib.util,json,math
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.json'
KINEMATICS=ROOT/'simulation/results/compact_v2_telescopic_differential_cable_reeving_v1.json'
ANCHOR_ACCESS=ROOT/'simulation/results/compact_v2_telescopic_cable_anchor_access_audit_v1.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_telescopic_cable_reeving_vehicle_integration_v1_validation.json'
PREFIX='FRONT_LEFT_CABLE_REEVING_'
SAMPLE_FRAMES=list(range(1,242,12));KEY_FRAMES=(1,61,121,181,241)
SHEAVE_R=5.0;SHEAVE_T=2.5;CABLE_D=1.0
CABLE_TRACK_VERTICAL_OFFSET_MM=-12.0
REQUIRED_UNDERBODY_MARGIN_MM=2.5
LOCK_KEY_FRAMES=(1,61,121,181,241)
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}

spec=importlib.util.spec_from_file_location('compact_v2_reach_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py')
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)


def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def root_transform(beam):
 vs=[v.co for v in beam.data.vertices];mins=[min(float(v[i]) for v in vs) for i in range(3)];maxs=[max(float(v[i]) for v in vs) for i in range(3)]
 local=Vector((mins[0],(mins[1]+maxs[1])/2,(mins[2]+maxs[2])/2));world=beam.matrix_world@local
 basis=beam.matrix_world.to_3x3();axes=[(basis@Vector(v)).normalized() for v in ((1,0,0),(0,1,0),(0,0,1))]
 M=Matrix.Identity(4)
 for i,a in enumerate(axes):M.col[i].xyz=a
 M.translation=world
 return M

def to_world(M,p_mm):return M@Vector(tuple(float(v)*0.001 for v in p_mm))

def arc(cx,cy,cz,r,a0,a1,steps=20):
 return [(cx+r*math.cos(a0+(a1-a0)*i/steps),cy,cz+r*math.sin(a0+(a1-a0)*i/steps)) for i in range(steps+1)]

def cable_paths(x1,x2):
 # Extension: dead-end on Stage 1 -> root rear sheave -> Stage 1 distal sheave -> Stage 2 proximal anchor.
 ext=[(x1,30.0,SHEAVE_R),(-30.0,30.0,SHEAVE_R)]
 ext+=arc(-30.0,30.0,0.0,SHEAVE_R,math.pi/2,3*math.pi/2,20)[1:]
 ext.append((x1+261.0,30.0,-SHEAVE_R))
 ext+=arc(x1+261.0,30.0,0.0,SHEAVE_R,3*math.pi/2,5*math.pi/2,20)[1:]
 ext.append((x2,30.0,SHEAVE_R))
 # Retraction: Stage 2 distal -> Stage 1 proximal sheave -> root front sheave -> separated return lane.
 ret=[(x2+261.0,-30.0,-SHEAVE_R),(x1,-30.0,-SHEAVE_R)]
 ret+=arc(x1,-30.0,0.0,SHEAVE_R,-math.pi/2,math.pi/2,20)[1:]
 ret.append((149.0,-30.0,SHEAVE_R))
 ret+=arc(149.0,-30.0,0.0,SHEAVE_R,math.pi/2,-math.pi/2,20)[1:]
 ret.append((149.0,-36.0,-SHEAVE_R))
 ret.append((x1,-36.0,-SHEAVE_R))
 return ext,ret

def combined_tube_mesh(name,local_points,M,diam_mm=CABLE_D,sides=10):
 verts=[];faces=[];radius=diam_mm*0.0005
 points=[to_world(M,p) for p in local_points]
 for a,b in zip(points,points[1:]):
  axis=b-a
  if axis.length<1e-9:continue
  direction=axis.normalized();u=direction.cross(Vector((0,0,1)))
  if u.length<1e-8:u=direction.cross(Vector((0,1,0)))
  u.normalize();v=direction.cross(u).normalized();base=len(verts)
  for point in (a,b):
   for i in range(sides):
    theta=2*math.pi*i/sides;verts.append(tuple(point+radius*(u*math.cos(theta)+v*math.sin(theta))))
  faces.append(tuple(reversed([base+i for i in range(sides)])))
  faces.append(tuple(base+sides+i for i in range(sides)))
  for i in range(sides):j=(i+1)%sides;faces.append((base+i,base+j,base+sides+j,base+sides+i))
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(verts,[],faces);mesh.update()
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()
 return mesh

def pulley_mesh(name,center_local,M):
 x,y,z=center_local;verts=[];faces=[];n=48
 for yy in (y-SHEAVE_T/2,y+SHEAVE_T/2):
  for i in range(n):
   a=2*math.pi*i/n;loc=(x+SHEAVE_R*math.cos(a),yy,z+SHEAVE_R*math.sin(a));verts.append(tuple(to_world(M,loc)))
 faces.append(tuple(reversed(range(n))));faces.append(tuple(range(n,2*n)))
 for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(verts,[],faces);mesh.update()
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update();return mesh

def box_mesh(name,center,dims,M):
 x,y,z=center;dx,dy,dz=(v/2 for v in dims)
 local=[(x-dx,y-dy,z-dz),(x+dx,y-dy,z-dz),(x+dx,y+dy,z-dz),(x-dx,y+dy,z-dz),
        (x-dx,y-dy,z+dz),(x+dx,y-dy,z+dz),(x+dx,y+dy,z+dz),(x-dx,y+dy,z+dz)]
 verts=[tuple(to_world(M,p)) for p in local]
 faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
 mesh=bpy.data.meshes.new(name+'_MESH');mesh.from_pydata(verts,[],faces);mesh.update();return mesh

def make_temp(name,mesh):
 obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj);return obj

def clear_temp(objects):
 for obj in objects:
  mesh=obj.data;bpy.data.objects.remove(obj,do_unlink=True)
  if mesh.users==0:bpy.data.meshes.remove(mesh)

def main():
 for p in (SCENE,BUILD,KINEMATICS,ANCHOR_ACCESS):
  if not p.is_file():raise FileNotFoundError(p)
 build=json.loads(BUILD.read_text());kin=json.loads(KINEMATICS.read_text());anchor_access=json.loads(ANCHOR_ACCESS.read_text())
 if not kin['screen_results']['both_paths_impose_same_3_to_1_absolute_kinematic_ratio']:
  raise RuntimeError('Cable kinematic screen did not pass before CAD integration')
 if sha256(SCENE)!=build['output_scene_sha256']:raise RuntimeError('Integrated scene hash mismatch')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
 beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'];rotor=beam.parent;M=root_transform(beam)
 s1=bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'];s2=bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']
 cable_names=[n for n in build['imported_cable_components']]
 static_imports=[bpy.data.objects[n] for n in cable_names if bpy.data.objects.get(n)]
 # Dynamic collision checks use reconstructed cable tubes and sheaves; the saved cable scene remains a full-extension display pose.
 pins=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in {'OUTER_STAGE_REMOVABLE_CROSS_PIN','INNER_STAGE_REMOVABLE_CROSS_PIN'} and 'Front | sx-1 sy-1' in o.name]
 pin_heads=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role')=='TELESCOPIC_LOCK_PIN_HEAD_PROXY' and 'Front | sx-1 sy-1' in o.name]
 if len(pins)!=8 or len(pin_heads)!=8:raise RuntimeError(f'Expected 8 shafts and 8 heads on the front-left module; got {len(pins)} / {len(pin_heads)}')
 pins_by_name={o.name:o for o in pins}
 pin_rows=[];pin_collision_pairs=[]
 beam_y=float(beam.location.y)*1000.0
 for pin in pins:
  token=pin.name.split(' |')[0];sign=1.0 if token.rsplit('_',1)[-1]=='+1' else -1.0
  if 'OUTER_STAGE_STOWED' in token:nominal=beam_y+sign*27.0;withdraw=13.0;station='OUTER_STAGE_STOWED';inserted_frames={1,241}
  elif 'OUTER_STAGE_DEPLOYED' in token:nominal=beam_y+sign*27.0;withdraw=13.0;station='OUTER_STAGE_DEPLOYED';inserted_frames={121}
  elif 'INNER_STAGE_NESTED' in token:nominal=beam_y+sign*18.5;withdraw=10.0;station='INNER_STAGE_NESTED';inserted_frames={1,241}
  elif 'INNER_STAGE_EXTENDED' in token:nominal=beam_y+sign*18.5;withdraw=10.0;station='INNER_STAGE_EXTENDED';inserted_frames={121}
  else:raise RuntimeError(f'Unclassified lock pin: {pin.name}')
  for frame in LOCK_KEY_FRAMES:
   scene.frame_set(frame);bpy.context.view_layer.update();inserted=frame in inserted_frames
   measured=float(pin.location.y)*1000.0;expected=nominal+(0.0 if inserted else sign*withdraw)
   pin_rows.append({'frame':frame,'pin':pin.name,'station':station,'inserted':inserted,
                    'expected_local_y_mm':round(expected,4),'actual_local_y_mm':round(measured,4),
                    'alignment_error_mm':round(abs(measured-expected),6),'passed':abs(measured-expected)<0.02})
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 under=helpers.underbody_models()
 if len(drive)!=176:raise RuntimeError(f'Expected 176 Mecanum meshes, got {len(drive)}')
 drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 drive_pairs=[];rail_pairs=[];under_pairs=[];under_samples=[];underbody_pair_checks=0;pose_rows=[];min_drive=float('inf');min_rail=float('inf');min_under=float('inf');worst_drive=None;worst_rail=None;worst_under=None
 collision_objects=[]
 for frame in SAMPLE_FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  x1=max(0.0,min(96.0,round(float(s1.location.x)*1000.0,5)));x2=max(0.0,min(288.0,round(float(s2.location.x)*1000.0,5)))
  u=(frame-1)/120.0 if frame<=121 else (241-frame)/120.0
  expected_x1=96.0*max(0.0,min(1.0,u));expected_x2=3.0*expected_x1
  ext,ret=cable_paths(x1,x2)
  ext=[(x,y,z+CABLE_TRACK_VERTICAL_OFFSET_MM) for x,y,z in ext]
  ret=[(x,y,z+CABLE_TRACK_VERTICAL_OFFSET_MM) for x,y,z in ret]
  expected_paths=__import__('importlib').util.spec_from_file_location('cable_kin',ROOT/'simulation/experiments/mechanical-design/screen_compact_v2_telescopic_differential_cable_reeving_v1.py')
  kinmod=__import__('importlib').util.module_from_spec(expected_paths);expected_paths.loader.exec_module(kinmod)
  e=kinmod.extension_path(x1);r=kinmod.retraction_path(x1)
  # Cable tubes, sheaves, end anchors and the fixed return-lane guide.
  objects=[]
  objects.append(make_temp('TEMP_EXTENSION_CABLE',combined_tube_mesh('TEMP_EXTENSION_CABLE',ext,M)))
  objects.append(make_temp('TEMP_RETRACTION_CABLE',combined_tube_mesh('TEMP_RETRACTION_CABLE',ret,M)))
  sheaves=[(-30.0,30.0,CABLE_TRACK_VERTICAL_OFFSET_MM),(x1+261.0,30.0,CABLE_TRACK_VERTICAL_OFFSET_MM),(x1,-30.0,CABLE_TRACK_VERTICAL_OFFSET_MM),(149.0,-30.0,CABLE_TRACK_VERTICAL_OFFSET_MM)]
  for i,c in enumerate(sheaves):objects.append(make_temp(f'TEMP_SHEAVE_{i}',pulley_mesh(f'TEMP_SHEAVE_{i}',c,M)))
  anchors=[(x1,30.0,5.0+CABLE_TRACK_VERTICAL_OFFSET_MM),(x2,30.0,5.0+CABLE_TRACK_VERTICAL_OFFSET_MM),(x2+261.0,-30.0,-5.0+CABLE_TRACK_VERTICAL_OFFSET_MM),(x1,-36.0,-5.0+CABLE_TRACK_VERTICAL_OFFSET_MM),(149.0,-36.0,-5.0+CABLE_TRACK_VERTICAL_OFFSET_MM)]
  for i,c in enumerate(anchors):objects.append(make_temp(f'TEMP_ANCHOR_{i}',box_mesh(f'TEMP_ANCHOR_{i}',c,(5.0,3.0,3.0),M)))
  objects_bounds=[(obj,helpers.bounds(obj)) for obj in objects]
  pin_boxes=[(obj,helpers.bounds(obj)) for obj in pins+pin_heads]
  for cable_obj,cable_box in objects_bounds:
   for pin_obj,pin_box in pin_boxes:
    if helpers.overlap(cable_box,pin_box):
     pin_collision_pairs.append({'frame':frame,'cable_part':cable_obj.name,'lock_part':pin_obj.name})
  for obj,ob in objects_bounds:
   for obstacle,box in drive_boxes:
    g=helpers.gap(ob,box)
    min_drive=min(min_drive,g)
    if helpers.overlap(ob,box):drive_pairs.append({'frame':frame,'part':obj.name,'obstacle':obstacle.name,'aabb_gap_mm':round(g,6)})
    elif g==min_drive:worst_drive={'frame':frame,'part':obj.name,'obstacle':obstacle.name,'aabb_gap_mm':round(g,6)}
   for obstacle,box in rail_boxes:
    g=helpers.gap(ob,box)
    if g<min_rail:
     min_rail=g;worst_rail={'frame':frame,'part':obj.name,'obstacle':obstacle.name,'aabb_gap_mm':round(g,6)}
    if helpers.overlap(ob,box):rail_pairs.append({'frame':frame,'part':obj.name,'obstacle':obstacle.name,'aabb_gap_mm':round(g,6)})
   for u in under:
    underbody_pair_checks+=1
    if u['shape']=='tube':
     broad=helpers.tube_clearance(obj,u);g=broad;method='SEGMENT_TO_ORIENTED_BOX';collision=False
     if broad<=8.0:
      g=helpers.mesh_sampled_tube_clearance(obj,u);method='MESH_VERTEX_EDGE_FACE_SAMPLES';collision=g<=0.0
      under_samples.append({'frame':frame,'part':obj.name,'obstacle':u['id'],'broadphase_gap_mm':round(broad,6),'sampled_gap_mm':round(g,6),'method':method})
    elif u['shape']=='box':g=helpers.box_sat_gap(obj,u['bounds']);method='ORIENTED_BOX_SAT';collision=g<0.0
    else:g=helpers.gap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY';collision=helpers.overlap(ob,u['bounds'])
    min_under=min(min_under,g)
    if g==min_under:worst_under={'frame':frame,'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method}
    if collision:under_pairs.append({'frame':frame,'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method})
  # Validate analytic path length constants and stage overlaps at this actual animation sample.
  root_overlap=149.0-x1;interstage_overlap=261.0-(x2-x1)
  expected_x2=3.0*x1
  pose_rows.append({'frame':frame,'stage1_mm':round(x1,5),'stage2_absolute_mm':round(x2,5),
   'stage2_relative_mm':round(x2-x1,5),'expected_stage2_absolute_mm':round(expected_x2,5),
   'root_stage1_overlap_mm':round(root_overlap,5),'stage1_stage2_overlap_mm':round(interstage_overlap,5),
   'extension_cable_length_mm':e['total_geometric_cable_length_mm'],
   'retraction_cable_length_mm':r['total_geometric_cable_length_mm'],
   'passed':abs(x1-expected_x1)<0.05 and abs(x2-expected_x2)<0.05 and root_overlap>=53.0-0.05 and interstage_overlap>=69.0-0.05})
  clear_temp(objects)

 # Static import inventory describes the full-extension display geometry.
 cable_meshes=[o for o in static_imports if o.type=='MESH']
 # Compute display geometry bounds without including the vehicle body members.
 display_bounds=[helpers.bounds(o) for o in cable_meshes]
 max_y=max(b[1][0] for b in display_bounds) if False else None
 checks={
  'front_left_stage_motion_follows_simultaneous_3_to_1_cable_law_through_full_round_trip':len(pose_rows)==len(SAMPLE_FRAMES) and all(r['passed'] for r in pose_rows) and pose_rows[0]['stage1_mm']==0.0 and pose_rows[-1]['stage1_mm']==0.0 and max(r['stage1_mm'] for r in pose_rows)==96.0,
  'all_eight_front_left_cross_pins_relock_at_both_end_states_and_at_full_extension':len(pin_rows)==40 and all(r['passed'] for r in pin_rows) and sum(1 for r in pin_rows if r['inserted'])==12,
  'all_cable_sheave_and_anchor_aabbs_clear_of_front_left_pin_shafts_and_heads':len(pin_collision_pairs)==0,
  'both_analytic_cable_paths_remain_constant_at_all_samples':max(r['extension_cable_length_mm'] for r in pose_rows)-min(r['extension_cable_length_mm'] for r in pose_rows)<1e-8 and max(r['retraction_cable_length_mm'] for r in pose_rows)-min(r['retraction_cable_length_mm'] for r in pose_rows)<1e-8,
  'no_cable_or_sheave_aabb_overlap_with_176_mecanum_drive_proxies':len(drive_pairs)==0,
  'no_cable_or_sheave_aabb_overlap_with_rails_or_access_covers':len(rail_pairs)==0,
  'minimum_rail_access_clearance_at_least_2p5mm':min_rail>=REQUIRED_UNDERBODY_MARGIN_MM,
  'no_cable_or_sheave_collision_with_underbody_proxy_screen':len(under_pairs)==0,
  'underbody_geometry_proxy_screen_completed':underbody_pair_checks>0,
  'underbody_clearance_margin_at_least_2p5mm':min_under>=REQUIRED_UNDERBODY_MARGIN_MM,
 }
 report={
  'schema_version':'1.0','study':'compact_v2_telescopic_cable_reeving_vehicle_integration_v1_validation',
  'status':'PROXY_CLEARANCE_PASSED_BUT_PROXIMAL_ANCHOR_ACCESS_BLOCKED_STUDY_ONLY' if all(checks.values()) else 'FRONT_LEFT_PAIRED_CABLE_REEVING_PROXY_CLEARANCE_FAILED',
  'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':sha256(SCENE),'build_report':str(BUILD.relative_to(ROOT)),
  'cable_track_vertical_offset_mm':CABLE_TRACK_VERTICAL_OFFSET_MM,'required_underbody_margin_mm':REQUIRED_UNDERBODY_MARGIN_MM,
  'anchor_accessibility_audit':str(ANCHOR_ACCESS.relative_to(ROOT)),
  'architecture_gate':{'ideal_3_to_1_kinematics_proven':kin['screen_results']['both_paths_impose_same_3_to_1_absolute_kinematic_ratio'],
    'proxy_vehicle_clearance_passed':all(checks.values()),
    'all_moving_cable_anchor_and_sheave_mounts_accessible_without_slots':anchor_access['architecture_gate']['all_moving_cable_anchor_and_sheave_mounts_accessible_without_slots'],
    'requires_root_and_stage1_access_windows_or_new_distal_anchorage_topology':anchor_access['architecture_gate']['requires_root_and_stage1_access_windows_or_new_distal_anchorage_topology'],
    'overall_physical_mountability_proven':False,'cable_architecture_selected':False},
  'inventory':{'dynamic_cable_paths':2,'dynamic_sheaves':4,'dynamic_anchor_blocks':5,'front_left_lock_pin_shafts':len(pins),'front_left_lock_pin_heads':len(pin_heads),'mecanum_drive_meshes':len(drive),
               'rail_and_access_cover_meshes':len(rails),'underbody_proxy_models':len(under),'sampled_frames':len(SAMPLE_FRAMES),
               'underbody_part_pair_checks':underbody_pair_checks,'refined_tube_sample_checks':len(under_samples)},
  'key_pose_and_reeving_checks':pose_rows,'lock_pin_state_checks':pin_rows,'cable_lock_pin_collision_pairs':pin_collision_pairs,'checks':checks,'all_checks_passed':all(checks.values()),
  'drive_aabb_collision_pair_count':len(drive_pairs),'drive_aabb_collision_pairs':drive_pairs,
  'rail_aabb_collision_pair_count':len(rail_pairs),'rail_aabb_collision_pairs':rail_pairs,
  'underbody_collision_pair_count':len(under_pairs),'underbody_collision_pairs':under_pairs,
  'minimum_drive_aabb_gap_mm':None if math.isinf(min_drive) else round(min_drive,6),'worst_drive_pair':worst_drive,
  'minimum_rail_aabb_gap_mm':None if math.isinf(min_rail) else round(min_rail,6),'worst_rail_pair':worst_rail,
  'minimum_underbody_sampled_or_proxy_gap_mm':None if math.isinf(min_under) else round(min_under,6),'worst_underbody_pair':worst_under,
  'underbody_sampled_clearance_measurements':under_samples,
  'minimum_underbody_gap_method':'proxy lower-bound / mesh vertex-edge-face refinement when broadphase gap <=8mm',
  'limitations':[
   'This is one front-left arm only; the other seven arm modules retain the sequential reference motion.',
   'The imported cable geometry in the saved scene is a static full-extension display; the validator reconstructs the dynamic cable centreline at each sample.',
   'Mecanum and rail checks use conservative AABB overlaps; underbody checks use proxy tube/box/ellipsoid methods.',
   'The minimum 2.5 mm threshold is a geometric concept-screen margin only; it is not a dynamic tolerance or validated service clearance.',
   'The return cable uses a separate lane with a short crossover guide; full groove and fleet-angle contact geometry is not modelled.',
   'The Stage-1 proximal extension anchor and Stage-1 proximal return sheave are hidden inside the root guide; the Stage-2 proximal anchor is hidden inside Stage 1 throughout its travel. The present cable route therefore needs root/Stage-1 access windows or must be replaced with a distal-end anchorage topology.',
   'No minimum rope bend ratio, cable construction, preload/tensioner, anchor strength, fatigue, sheave bearing design or root-side Stage-1 actuator is selected.',
   'The motion profile is simultaneous and differs from the earlier sequential telescope sequence.',
   'The front-left lock pins are retimed to engage at stow and full extension only; pin actuation, sensor confirmation, preload and safety interlocking are not designed.',
   'No loaded motion, vehicle lifting or manufacturing release is authorized.',
  ],
  'authorizations':build['authorizations'],'outputs':{'report':str(OUTPUT.relative_to(ROOT))},
 }
 OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status'],'CHECKS',sum(checks.values()),'/',len(checks))
 print('COLLISIONS drive/rail/underbody',len(drive_pairs),len(rail_pairs),len(under_pairs))
 print('MINIMUM_GAPS drive/rail/underbody',report['minimum_drive_aabb_gap_mm'],report['minimum_rail_aabb_gap_mm'],report['minimum_underbody_sampled_or_proxy_gap_mm'])
 for k,v in checks.items():print('CHECK',k,v)
 print('REPORT',OUTPUT)
 if not report['all_checks_passed']:raise SystemExit(2)

if __name__=='__main__':main()
