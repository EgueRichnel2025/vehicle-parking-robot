#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and independently verify hard stops, lock pins and telescope motion."""
from __future__ import annotations
import hashlib,importlib.util,json,math,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json'
BASE_VALIDATION=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1_validation.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2_validation.json'
SAMPLE_FRAMES=list(range(1,242,12));SAMPLE_FRAMES[-1]=241 if SAMPLE_FRAMES[-1]>241 else SAMPLE_FRAMES[-1]
KEY_FRAMES=[1,61,121,181,241]
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
spec=importlib.util.spec_from_file_location('reach_validation_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py')
helpers=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helpers;spec.loader.exec_module(helpers)

def sha256(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def mesh_quality(o):
 bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
 boundary=sum(len(e.link_faces)==1 for e in bm.edges);loose=sum(len(e.link_faces)==0 for e in bm.edges);nonman=sum(not e.is_manifold for e in bm.edges)
 seen=set();components=0
 for v in bm.verts:
  if v.index in seen:continue
  components+=1;seen.add(v.index);stack=[v]
  while stack:
   q=stack.pop()
   for e in q.link_edges:
    other=e.other_vert(q)
    if other.index not in seen:seen.add(other.index);stack.append(other)
 vol=abs(float(bm.calc_volume(signed=True)))*abs(float(o.matrix_world.to_3x3().determinant()))*1e9
 result={'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'boundary_edges':boundary,'loose_edges':loose,
  'non_manifold_edges':nonman,'connected_components':components,'volume_mm3':vol,
  'closed_manifold':boundary==0 and loose==0 and nonman==0,'single_component':components==1,'positive_volume':vol>0}
 bm.free();return result
def bounds_local(obj,rotor):
 inv=rotor.matrix_world.inverted();pts=[inv@obj.matrix_world@Vector(c) for c in obj.bound_box]
 return ([min(float(p[i]) for p in pts)*1000 for i in range(3)],[max(float(p[i]) for p in pts)*1000 for i in range(3)])
def exact_intersection(a,b):
 tmp=bpy.data.objects.new('_TEMP_STOP_LOCK_INTERSECTION',a.data.copy());bpy.context.scene.collection.objects.link(tmp);tmp.matrix_world=a.matrix_world.copy()
 mod=tmp.modifiers.new('_TEMP_STOP_LOCK_BOOLEAN','BOOLEAN');mod.operation='INTERSECT';mod.solver='EXACT';mod.object=b
 bpy.context.view_layer.objects.active=tmp;tmp.select_set(True);bpy.context.view_layer.update();result=bpy.ops.object.modifier_apply(modifier=mod.name);tmp.select_set(False)
 if 'FINISHED' not in result:
  mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
  if mesh.users==0:bpy.data.meshes.remove(mesh)
  raise RuntimeError(f'Boolean failed {a.name} / {b.name}')
 bm=bmesh.new();bm.from_mesh(tmp.data);vol=abs(float(bm.calc_volume(signed=True)))*abs(float(tmp.matrix_world.to_3x3().determinant()))*1e9;bm.free()
 mesh=tmp.data;bpy.data.objects.remove(tmp,do_unlink=True)
 if mesh.users==0:bpy.data.meshes.remove(mesh)
 return vol
def stage_overlap(a,b):return max(0.0,min(a[1],b[1])-max(a[0],b[0]))
def main():
 for p in (SCENE,BUILD,BASE_VALIDATION):
  if not p.is_file():raise FileNotFoundError(p)
 build=json.loads(BUILD.read_text());base=json.loads(BASE_VALIDATION.read_text())
 if not base['all_checks_passed']:raise RuntimeError('The base two-stage telescope study does not pass')
 if sha256(SCENE)!=build['output_scene_sha256']:raise RuntimeError('Scene hash does not match build report')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;modules=build['system']['modules']
 under=helpers.underbody_models();drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 if len(drive)!=176:raise RuntimeError(f'Expected 176 Mecanum proxies; got {len(drive)}')
 drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 mesh_names=set();topology={}
 for m in modules:
  for key in ('arm_beam','stage1','stage2','distal_bracket'):
   o=bpy.data.objects[m[key]]
   if o.name not in mesh_names:topology[o.name]=mesh_quality(o);mesh_names.add(o.name)
 root_pins=[o for o in bpy.data.objects if o.get('topology_role')=='OUTER_STAGE_REMOVABLE_CROSS_PIN']
 inner_pins=[o for o in bpy.data.objects if o.get('topology_role')=='INNER_STAGE_REMOVABLE_CROSS_PIN']
 pin_heads=[o for o in bpy.data.objects if o.get('topology_role')=='TELESCOPIC_LOCK_PIN_HEAD_PROXY']
 pin_quality={}
 for o in root_pins+inner_pins:
  pin_quality[o.name]=mesh_quality(o)
 topology_ok=all(q['closed_manifold'] and q['single_component'] and q['positive_volume'] for q in topology.values())
 pin_topology_ok=all(q['closed_manifold'] and q['single_component'] and q['positive_volume'] for q in pin_quality.values())
 dims=build['design_scenario'];outer_body=[34.0,7.0];inner_body=[22.0,3.0]
 root_ap=dims['root_stop_aperture_mm'];outer_collar=dims['outer_capture_collar_mm'];inner_collar=dims['inner_capture_collar_mm']
 inner_lugs=dims['inner_stop_lugs_mm'];outer_channel=[40.0,12.0];inner_channel=[28.0,5.5]
 ROOT_STOP_REAR=56.0;ROOT_STOP_FRONT=158.0;INNER_STOP_REAR=15.0;INNER_STOP_FRONT=213.0
 stop_fit={
  'outer_member_passes_root_stop_aperture':outer_body[0]<root_ap[0] and outer_body[1]<root_ap[1],
  'outer_capture_collar_cannot_pass_root_stop_aperture':outer_collar[1]>root_ap[0] and outer_collar[2]>root_ap[1],
  'outer_capture_collar_fits_root_channel':outer_collar[1]<outer_channel[0] and outer_collar[2]<outer_channel[1],
  'inner_member_passes_stop_lug_opening':inner_body[0]<24.0 and inner_body[1]<inner_channel[1],
  'inner_capture_collar_cannot_pass_stop_lugs':inner_collar[1]>24.0 and inner_collar[2]>inner_body[1],
  'inner_capture_collar_fits_stage1_channel':inner_collar[1]<inner_channel[0] and inner_collar[2]<inner_channel[1],
 }
 # Stop-plane checks are independent of the builder's reported achieved travel.
 stop_fit['outer_stop_travel_matches_96mm']=abs((ROOT_STOP_FRONT-ROOT_STOP_REAR)-outer_collar[0]-96.0)<1e-6
 stop_fit['inner_stop_travel_matches_192mm']=abs((INNER_STOP_FRONT-INNER_STOP_REAR)-inner_collar[0]-192.0)<1e-6
 pin_counts={'outer_stage_lock_pins':len(root_pins),'inner_stage_lock_pins':len(inner_pins),'pin_heads':len(pin_heads)}
 pin_states=[];pose_rows=[];drive_collisions=[];rail_collisions=[];underbody_collisions=[]
 min_drive=float('inf');worst_drive=None;min_under=float('inf');worst_under=None;underbody_measurements=[]
 exact_stop_interfaces=[]
 # Verify end-stop faces remain separate at all five mechanical states.
 for frame in KEY_FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for m in modules:
   rotor=bpy.data.objects[m['arm_beam']].parent
   beam=bpy.data.objects[m['arm_beam']];s1=bpy.data.objects[m['stage1']];s2=bpy.data.objects[m['stage2']]
   exact_stop_interfaces.append({'frame':frame,'module':f"{m['robot']}_{m['sx']}_{m['sy']}",
    'root_to_stage1_intersection_mm3':round(exact_intersection(beam,s1),6),
    'stage1_to_stage2_intersection_mm3':round(exact_intersection(s1,s2),6)})
 # Verify the discrete lock states and that every cross pin is inserted only at a stop.
 expected={
  'OUTER_STAGE_STOWED':{1,241},'OUTER_STAGE_DEPLOYED':{61,121,181},
  'INNER_STAGE_NESTED':{1,61,181,241},'INNER_STAGE_EXTENDED':{121}}
 for frame in KEY_FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for pin in root_pins+inner_pins:
   station=next((k for k in expected if k in pin.name),None)
   if station is None:continue
   sign=1.0 if '_+1' in pin.name else -1.0
   module=next((m for m in modules if f"| {m['robot']} | sx{m['sx']:+d} sy{m['sy']:+d}" in pin.name),None)
   if module is None:raise RuntimeError(f'Cannot map pin to arm module: {pin.name}')
   beam=bpy.data.objects[module['arm_beam']]
   # Pins live in the root-rotor coordinate frame; the beam centreline is offset in Y.
   beam_y=float(beam.location.y)*1000.0
   measured=float(pin.location.y)*1000.0
   inserted=frame in expected[station]
   expected_offset=0.0 if inserted else sign*(13.0 if station.startswith('OUTER') else 10.0)
   nominal=beam_y+sign*(27.0 if station.startswith('OUTER') else 18.5)
   deviation=abs(measured-(nominal+expected_offset))
   pin_states.append({'frame':frame,'pin':pin.name,'station':station,'inserted':inserted,
    'expected_local_y_mm':round(nominal+expected_offset,4),'actual_local_y_mm':round(measured,4),
    'alignment_error_mm':round(deviation,6),'passed':deviation<0.02})
 # Sweep full stage, root stop-ring, pin and bracket envelope at 21 path samples.
 for frame in SAMPLE_FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for m in modules:
   rotor=bpy.data.objects[m['arm_beam']].parent
   beam=bpy.data.objects[m['arm_beam']];s1=bpy.data.objects[m['stage1']];s2=bpy.data.objects[m['stage2']];br=bpy.data.objects[m['distal_bracket']]
   b1=helpers.bounds(beam);a=helpers.bounds(s1);b=helpers.bounds(s2);c=helpers.bounds(br)
   root_local=bounds_local(beam,rotor);s1_local=bounds_local(s1,rotor);s2_local=bounds_local(s2,rotor)
   outer_pos=s1_local[0][0]-root_local[0][0]
   inner_rel=float(s2.location.x-s1.location.x)*1000.0
   root_overlap=stage_overlap((root_local[0][0],root_local[1][0]),(s1_local[0][0],s1_local[1][0]))
   inner_overlap=stage_overlap((s1_local[0][0],s1_local[1][0]),(s2_local[0][0],s2_local[1][0]))
   pose_rows.append({'frame':frame,'module':f"{m['robot']}_{m['sx']}_{m['sy']}",
    'outer_stage_translation_mm':round(outer_pos,4),'inner_stage_relative_translation_mm':round(inner_rel,4),
    'root_stage1_overlap_mm':round(root_overlap,4),'stage1_stage2_overlap_mm':round(inner_overlap,4)})
   if root_overlap<50.0-0.05 or inner_overlap<69.0-0.05:
    underbody_collisions.append({'frame':frame,'module':m['robot'],'part':'stage_engagement','root_overlap_mm':root_overlap,'inner_overlap_mm':inner_overlap})
   parts=[beam,s1,s2,br]
   # Add pin shafts and pin heads; their intentional overlaps with their parent guides are not treated as collisions.
   parts.extend(o for o in root_pins+inner_pins+pin_heads if m['robot'] in o.name and f"sx{m['sx']:+d} sy{m['sy']:+d}" in o.name)
   for obj in parts:
    ob=helpers.bounds(obj)
    for obstacle,box in drive_boxes:
     g=helpers.gap(ob,box);min_drive=min(min_drive,g)
     if helpers.overlap(ob,box):drive_collisions.append({'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':obstacle.name})
     elif g==min_drive:worst_drive={'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,6)}
    for obstacle,box in rail_boxes:
     if helpers.overlap(ob,box):rail_collisions.append({'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':obstacle.name})
    for u in under:
     method='';g=0.0;collision=False;vol=None;sampled=None
     if u['shape']=='tube':
      broad=helpers.tube_clearance(obj,u);g=broad;method='SEGMENT_TO_ORIENTED_BOX'
      if broad<5.0:
       if broad<0.0:vol=helpers.tube_exact_intersection_volume(obj,u)
       sampled=helpers.mesh_sampled_tube_clearance(obj,u);g=sampled
       collision=(vol is not None and vol>0.05) or sampled<=0.0
       method='MESH_VERTEX_EDGE_FACE_SAMPLES' if vol is None else 'BOOLEAN_EXACT_PLUS_MESH_SAMPLES'
       underbody_measurements.append({'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':u['id'],
        'broadphase_gap_mm':round(broad,6),'sampled_surface_gap_mm':round(sampled,6),
        'intersection_volume_mm3':None if vol is None else round(vol,9),'method':method})
     elif u['shape']=='box':
      g=helpers.box_sat_gap(obj,u['bounds']);collision=g<0.0;method='ORIENTED_BOX_SAT'
     else:
      g=helpers.gap(ob,u['bounds']);collision=helpers.overlap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY'
     if g<min_under:
      min_under=g;worst_under={'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method}
     if collision:underbody_collisions.append({'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method})

 # Evaluate exact lock station errors from independent kinematic coordinates.
 kinematic_lock_errors=[]
 for frame in KEY_FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for m in modules:
   s1=bpy.data.objects[m['stage1']];s2=bpy.data.objects[m['stage2']]
   outer=float(s1.location.x)*1000.0;inner_rel=(float(s2.location.x)-float(s1.location.x))*1000.0
   if frame in (1,241):
    target_outer=0.0;target_inner=0.0
   elif frame in (61,181):
    target_outer=96.0;target_inner=0.0
   else:
    target_outer=96.0;target_inner=192.0
   kinematic_lock_errors.append({'frame':frame,'module':m['robot'],'outer_stage_mm':round(outer,4),
    'inner_relative_mm':round(inner_rel,4),'target_outer_mm':target_outer,'target_inner_mm':target_inner,
    'passed':abs(outer-target_outer)<0.02 and abs(inner_rel-target_inner)<0.02})

 checks={
  'all_32_structural_arm_meshes_closed_connected_positive':len(topology)==32 and topology_ok,
  'all_64_lock_pin_shafts_closed_connected_positive':len(pin_quality)==64 and pin_topology_ok,
  '64_pin_heads_and_16_root_stop_rings_and_32_inner_stop_lugs_present':len(pin_heads)==64 and len(root_pins)==32 and len(inner_pins)==32 and build['system']['root_hard_stop_rings_fused']==16 and build['system']['inner_stage_hard_stop_lugs_fused']==32,
  'all_stop_and_collar_section_fits_are_geometrically_consistent':all(stop_fit.values()),
  'all_40_exact_stop_interface_checks_have_no_interference':len(exact_stop_interfaces)==40 and all(r['root_to_stage1_intersection_mm3']<0.05 and r['stage1_to_stage2_intersection_mm3']<0.05 for r in exact_stop_interfaces),
  'all_pin_states_align_at_the_five_end_positions':len(pin_states)==len(KEY_FRAMES)*64 and all(p['passed'] for p in pin_states),
  'all_40_outer_and_inner_stage_kinematic_lock_station_checks_pass':len(kinematic_lock_errors)==40 and all(x['passed'] for x in kinematic_lock_errors),
  'all_moving_arms_and_lock_pins_clear_of_176_mecanum_proxies':len(drive_collisions)==0,
  'all_moving_arms_and_lock_pins_clear_of_rail_and_access_cover_proxies':len(rail_collisions)==0,
  'all_moving_arms_and_lock_pins_clear_of_underbody_proxy_envelopes':len(underbody_collisions)==0,
  'underbody_sampled_surface_margin_at_least_2_5mm':min_under>=2.5,
  'candidate_drive_leads_produce_288mm_synchronized_output':abs(build['drive_synchronization_candidate']['outer_stage_screw_lead_mm_per_revolution']*24-96)<1e-8 and abs(build['drive_synchronization_candidate']['inner_stage_screw_lead_mm_per_revolution']*24-192)<1e-8 and abs(build['drive_synchronization_candidate']['total_tip_translation_mm']-288)<1e-8,
 }
 data={'schema_version':'1.0','study':'compact_v2_mecanum_arm_telescopic_stops_locks_study_v2_validation',
  'status':'REOPENED_HARD_STOPS_AND_LOCK_PIN_SWEEP_PASSED_STUDY_ONLY' if all(checks.values()) else 'HARD_STOP_LOCK_VALIDATION_BLOCKED',
  'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':sha256(SCENE),'build_report':str(BUILD.relative_to(ROOT)),
  'inventory':{'modules':len(modules),'structural_arm_meshes':len(topology),'lock_pin_shafts':len(root_pins)+len(inner_pins),
   'lock_pin_heads':len(pin_heads),'mecanum_drive_meshes':len(drive),'side_rail_and_access_cover_meshes':len(rails),
   'underbody_proxy_models':len(under),'sampled_animation_frames':len(SAMPLE_FRAMES)},
  'mesh_quality':topology,'lock_pin_mesh_quality':pin_quality,'pin_counts':pin_counts,
  'stop_fit_checks':stop_fit,'checks':checks,'all_checks_passed':all(checks.values()),
  'sampled_frames':SAMPLE_FRAMES,'stage_kinematic_sweep':pose_rows,'kinematic_lock_station_checks':kinematic_lock_errors,
  'pin_state_checks':pin_states,'exact_stop_interface_checks':exact_stop_interfaces,
  'drive_collision_pair_count':len(drive_collisions),'drive_collision_pairs':drive_collisions,
  'rail_access_collision_pair_count':len(rail_collisions),'rail_access_collision_pairs':rail_collisions,
  'underbody_collision_pair_count':len(underbody_collisions),'underbody_collision_pairs':underbody_collisions,
  'minimum_drive_aabb_gap_mm':round(min_drive,6),'worst_drive_pair':worst_drive,
  'minimum_underbody_sampled_gap_mm':round(min_under,6),'worst_underbody_pair':worst_under,
  'underbody_sampled_clearance_measurements':underbody_measurements,
  'drive_synchronization_candidate':build['drive_synchronization_candidate'],
  'limitations':['Stop rings, collars and internal shoulders are geometric hard stops only; material, fasteners and stop-impact energy are not dimensioned.',
   'Cross-pin models show removable positive locks; retaining clips, spring detents and their operating forces are not designed.',
   'Pin timing is a discrete animation proxy and does not demonstrate a fault-tolerant interlock.',
   'The dual-lead 4/8mm-per-revolution arrangement gives a 96+192=288mm kinematic law over 24 input turns, but the motor, lead screws, nuts, bearings and telescopic spline are not present or packaged.',
   'No screw torque, buckling, critical speed, wear, backlash, efficiency, motor sizing or synchronization fault response has been evaluated.',
   'All vehicle and suspension envelopes remain proxies; the underbody minimum is a sampled clearance screen, not OEM fitment evidence.',
   'No FEA, loaded movement, vehicle lifting or manufacturing release is authorized.'],
  'authorizations':build['authorizations'],'outputs':{'validator':'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.py','report':str(OUTPUT.relative_to(ROOT))}}
 OUTPUT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',data['status'],'CHECKS',sum(checks.values()),'/',len(checks),'FRAMES',len(SAMPLE_FRAMES))
 print('MESHES',len(topology),'PINS',len(root_pins)+len(inner_pins),'PIN_STATES',len(pin_states),'STOP_INTERFACES',len(exact_stop_interfaces))
 print('COLLISIONS drive/rail/underbody',len(drive_collisions),len(rail_collisions),len(underbody_collisions))
 print('MIN_GAPS drive/underbody',round(min_drive,4),round(min_under,4))
 for k,v in checks.items():print('CHECK',k,v)
 if not all(checks.values()):raise RuntimeError('Hard-stop and lock-pin validation failed')
 print('REPORT',OUTPUT)
if __name__=='__main__':main()
