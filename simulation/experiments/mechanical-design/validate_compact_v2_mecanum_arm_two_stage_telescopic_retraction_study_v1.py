#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Reopen and validate the sequential two-stage telescope over its full timeline."""
from __future__ import annotations
import hashlib,importlib.util,json,math,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.json'
BASE_VALIDATION=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_reach_integration_study_v2_validation.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1_validation.json'
MM=0.001
SAMPLE_FRAMES=list(range(1,242,12))
if SAMPLE_FRAMES[-1]!=241:SAMPLE_FRAMES.append(241)
KEY_FRAMES=[1,61,121,181,241]
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
validator_spec=importlib.util.spec_from_file_location('reach_validation_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py')
helpers=importlib.util.module_from_spec(validator_spec);sys.modules[validator_spec.name]=helpers;validator_spec.loader.exec_module(helpers)

def sha256(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def local_bounds(obj,rotor):
 inv=rotor.matrix_world.inverted();pts=[inv@obj.matrix_world@Vector(c) for c in obj.bound_box]
 return ([min(float(p[i]) for p in pts)*1000 for i in range(3)],[max(float(p[i]) for p in pts)*1000 for i in range(3)])
def overlap_len(a,b):return max(0.0,min(a[1],b[1])-max(a[0],b[0]))
def mesh_quality(obj):
 bm=bmesh.new();bm.from_mesh(obj.data);bm.normal_update()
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
 vol=abs(float(bm.calc_volume(signed=True)))*abs(float(obj.matrix_world.to_3x3().determinant()))*1e9
 result={'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),'boundary_edges':boundary,'loose_edges':loose,
  'non_manifold_edges':nonman,'connected_components':components,'volume_mm3':vol,
  'closed_manifold':boundary==0 and loose==0 and nonman==0,'single_component':components==1,'positive_volume':vol>0}
 bm.free();return result
def exact_check(a,b,label,expect='clear'):
 ba=helpers.bounds(a);bb=helpers.bounds(b)
 if not helpers.overlap(ba,bb):vol=0.0;method='AABB_DISJOINT'
 else:vol=helpers.exact_intersection(a,b);method='BOOLEAN_EXACT'
 passed=vol<0.05 if expect=='clear' else vol>0.05
 return {'interface':label,'a':a.name,'b':b.name,'method':method,'intersection_mm3':round(vol,6),'expected':expect,'passed':passed}
def main():
 for p in (SCENE,BUILD,BASE_VALIDATION):
  if not p.is_file():raise FileNotFoundError(p)
 build=json.loads(BUILD.read_text(encoding='utf-8'));baseval=json.loads(BASE_VALIDATION.read_text(encoding='utf-8'))
 if baseval['status']!='REOPENED_DEPLOYED_ARM_REACH_GEOMETRY_SCREEN_PASSED_STUDY_ONLY':raise RuntimeError('V2 deployed reach validation no longer passes')
 if sha256(SCENE)!=build['output_scene_sha256']:raise RuntimeError('Scene hash does not match builder report')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;modules=build['system']['modules']
 if len(modules)!=8:raise RuntimeError('Expected eight telescope modules')
 under=helpers.underbody_models();drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 if len(drive)!=176:raise RuntimeError(f'Expected 176 Mecanum drive meshes, got {len(drive)}')
 drive_boxes=[(o,helpers.bounds(o)) for o in drive]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 tyre_trees={}
 for axle in ('Front','Rear'):
  for side in ('Left','Right'):
   name=f'{axle}_{side}_Tyre_195_65_R15';tyre_trees[(axle,side)]=helpers.world_bvh(bpy.data.objects[name])[0]
 moving_rows=[];collision_pairs=[];rail_pairs=[];underbody_pairs=[];minimum_drive=float('inf');worst_drive=None
 minimum_under=float('inf');worst_under=None;underbody_tube_measurements=[];tyre_rows=[];interfaces=[];topology={}
 for m in modules:
  for k in ('stage1','stage2','distal_bracket'):
   obj=bpy.data.objects[m[k]];topology[obj.name]=mesh_quality(obj)
  for key in ('stage1','stage2','distal_bracket'):
   if m['robot']=='Front' and m['sx']==-1 and m['sy']==1:
    # This module's stage 1 contains two relief saddles for the assumed RH control-arm tube.
    pass
 # Representative exact interface checks at both fully nested and fully deployed poses.
 for frame in (1,121):
  scene.frame_set(frame);bpy.context.view_layer.update()
  for m in modules:
   root=bpy.data.objects[m['arm_beam']];stage1=bpy.data.objects[m['stage1']];stage2=bpy.data.objects[m['stage2']];bracket=bpy.data.objects[m['distal_bracket']]
   interfaces.append(exact_check(root,stage1,f'root_to_stage1_clear_frame_{frame}'))
   interfaces.append(exact_check(stage1,stage2,f'stage1_to_stage2_clear_frame_{frame}'))
   interfaces.append(exact_check(stage2,bracket,f'stage2_to_distal_bracket_mate_frame_{frame}','mate'))
   if frame==121:
    stem=bpy.data.objects[m['contact_stem']]
    interfaces.append(exact_check(bracket,stem,'distal_bracket_to_contact_stem_mate_frame_121','mate'))
 # Check every sampled animation pose against drive, rail, underbody and tyre proxy envelopes.
 for frame in SAMPLE_FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  for m in modules:
   rotor=bpy.data.objects[m['rotor']];beam=bpy.data.objects[m['arm_beam']]
   stage1=bpy.data.objects[m['stage1']];stage2=bpy.data.objects[m['stage2']];bracket=bpy.data.objects[m['distal_bracket']]
   root_x=local_bounds(beam,rotor);a=local_bounds(stage1,rotor);b=local_bounds(stage2,rotor)
   root_overlap=overlap_len((root_x[0][0],root_x[1][0]),(a[0][0],a[1][0]))
   inter_overlap=overlap_len((a[0][0],a[1][0]),(b[0][0],b[1][0]))
   tip= b[1][0]
   moving_rows.append({'frame':frame,'module':f"{m['robot']}_{m['sx']}_{m['sy']}",
    'stage1_translation_mm':round(float(stage1.location.x)*1000,4),'stage2_translation_mm':round(float(stage2.location.x)*1000,4),
    'root_stage1_overlap_mm':round(root_overlap,4),'stage1_stage2_overlap_mm':round(inter_overlap,4),
    'stage2_tip_local_x_mm':round(tip,4),'distal_bracket_tip_local_x_mm':round(local_bounds(bracket,rotor)[1][0],4)})
   if root_overlap<50.0-1e-3:collision_pairs.append({'frame':frame,'module':m['robot'],'part':'stage1_root_engagement','overlap_mm':root_overlap})
   if inter_overlap<69.0-1e-3:collision_pairs.append({'frame':frame,'module':m['robot'],'part':'stage1_stage2_engagement','overlap_mm':inter_overlap})
   parts=[stage1,stage2,bracket]
   for obj in parts:
    ob=helpers.bounds(obj)
    for obstacle,box in drive_boxes:
     g=helpers.gap(ob,box);minimum_drive=min(minimum_drive,g)
     if helpers.overlap(ob,box):collision_pairs.append({'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':obstacle.name,'kind':'MECANUM_AABB'})
     elif g==minimum_drive:worst_drive={'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,6)}
    for obstacle,box in rail_boxes:
     if helpers.overlap(ob,box):rail_pairs.append({'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(helpers.gap(ob,box),6)})
    for u in under:
     method='';vol=None;sampled=None
     if u['shape']=='tube':
      broad=helpers.tube_clearance(obj,u);g=broad;method='SEGMENT_TO_ORIENTED_BOX';vol=None;sampled=None
      if broad<5.0:
       if broad<0.0:vol=helpers.tube_exact_intersection_volume(obj,u)
       sampled=helpers.mesh_sampled_tube_clearance(obj,u)
       collision=(vol is not None and vol>0.05) or sampled<=0.0
       g=sampled;method='MESH_VERTEX_EDGE_FACE_SAMPLES' if vol is None else 'BOOLEAN_EXACT_PLUS_MESH_SAMPLES'
       underbody_tube_measurements.append({'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':u['id'],
        'broadphase_gap_mm':round(broad,6),'intersection_volume_mm3':None if vol is None else round(vol,9),
        'sampled_surface_gap_mm':round(sampled,6),'method':method})
      else:collision=False
     elif u['shape']=='box':
      g=helpers.box_sat_gap(obj,u['bounds']);collision=g<0.0;method='ORIENTED_BOX_SAT'
     else:
      g=helpers.gap(ob,u['bounds']);collision=helpers.overlap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY'
     minimum_under=min(minimum_under,g)
     if g==minimum_under:worst_under={'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method}
     if collision:underbody_pairs.append({'frame':frame,'module':m['robot'],'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method})
   if frame in KEY_FRAMES:
    tyre=tyre_trees[(m['robot'],m['wheel_side'])]
    trow={'frame':frame,'module':f"{m['robot']}_{m['sx']}_{m['sy']}",'parts':{}}
    for obj in parts:
     tree,_=helpers.world_bvh(obj);trow['parts'][obj.name]={'triangle_overlap_pairs':len(tyre.overlap(tree))}
    tyre_rows.append(trow)
 # Verify exact key poses and stroke sequence.
 pose_metrics={}
 for label,frame in build['timeline']['poses'].items():
  scene.frame_set(frame);bpy.context.view_layer.update();rows=[]
  for m in modules:
   rotor=bpy.data.objects[m['rotor']];s1=bpy.data.objects[m['stage1']];s2=bpy.data.objects[m['stage2']];br=bpy.data.objects[m['distal_bracket']]
   root=bpy.data.objects[m['arm_beam']]
   r=local_bounds(root,rotor);a=local_bounds(s1,rotor);b=local_bounds(s2,rotor);bb=local_bounds(br,rotor)
   rows.append({'module':f"{m['robot']}_{m['sx']}_{m['sy']}",'stage1_x_mm':round(float(s1.location.x)*1000,3),
    'stage2_x_mm':round(float(s2.location.x)*1000,3),'root_overlap_mm':round(overlap_len((r[0][0],r[1][0]),(a[0][0],a[1][0])),3),
    'interstage_overlap_mm':round(overlap_len((a[0][0],a[1][0]),(b[0][0],b[1][0])),3),
    'bracket_tip_x_mm':round(bb[1][0],3),'stage2_tip_x_mm':round(b[1][0],3)})
  pose_metrics[label]=rows
 stage_meshes_ok=all(q['closed_manifold'] and q['single_component'] and q['positive_volume'] for q in topology.values())
 checks={
  'all_24_moving_stage_and_bracket_meshes_closed_connected_positive':len(topology)==24 and stage_meshes_ok,
  'all_8_root_and_interstage_overlaps_maintained_through_21_sampled_frames':len(collision_pairs)==0,
  'all_8_stage1_to_stage2_nested_interfaces_clear_and_brackets_mated':len(interfaces)==(8*7) and all(x['passed'] for x in interfaces),
  'all_moving_stages_and_brackets_clear_of_176_mecanum_meshes_over_full_sweep':not any(x.get('kind')=='MECANUM_AABB' for x in collision_pairs),
  'all_moving_stages_and_brackets_clear_of_side_rails_and_access_covers':len(rail_pairs)==0,
  'all_moving_stages_and_brackets_clear_of_25_underbody_proxy_envelopes':len(underbody_pairs)==0,
  'all_24_stage_and_bracket_pose_checks_clear_of_idealized_tyre_meshes':len(tyre_rows)==40 and all(p['triangle_overlap_pairs']==0 for r in tyre_rows for p in r['parts'].values()),
  'stage1_reaches_96mm_and_stage2_reaches_190mm_relative_stroke':all(abs(r['stage1_x_mm']-96.0)<0.05 and abs(r['stage2_x_mm']-286.0)<0.05 for r in pose_metrics['fully_extended']),
  'fully_stowed_bracket_retracts_286mm_from_fully_extended_pose':all(abs(b['bracket_tip_x_mm']-a['bracket_tip_x_mm']-286.0)<0.05 for a,b in zip(pose_metrics['fully_retracted'],pose_metrics['fully_extended'])),
  'minimum_root_and_interstage_engagements_meet_design_assumptions':all(r['root_stage1_overlap_mm']>=50.0-0.05 and r['stage1_stage2_overlap_mm']>=69.0-0.05 for r in moving_rows),
  'sampled_underbody_clearance_has_at_least_2_5mm_margin':minimum_under>=2.5,
 }
 data={'schema_version':'1.0','study':'compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1_validation',
  'status':'REOPENED_FULL_SWEEP_TWO_STAGE_RETRACTION_SCREEN_PASSED_STUDY_ONLY' if all(checks.values()) else 'TWO_STAGE_RETRACTION_SCREEN_BLOCKED',
  'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':sha256(SCENE),'build_report':str(BUILD.relative_to(ROOT)),
  'inventory':{'modules':len(modules),'moving_stage_and_bracket_meshes':len(topology),'mecanum_drive_meshes':len(drive),
   'side_rail_and_cover_meshes':len(rails),'underbody_proxy_models':len(under),'sampled_animation_frames':len(SAMPLE_FRAMES)},
  'mesh_quality':topology,'checks':checks,'all_checks_passed':all(checks.values()),
  'sampled_frames':SAMPLE_FRAMES,'key_pose_metrics':pose_metrics,'engagement_and_extension_sweep':moving_rows,
  'exact_interface_checks':interfaces,'drive_collision_pair_count':sum(1 for x in collision_pairs if x.get('kind')=='MECANUM_AABB'),
  'engagement_violation_count':sum(1 for x in collision_pairs if not x.get('kind')),'drive_minimum_aabb_gap_mm':round(minimum_drive,6),
  'worst_drive_pair':worst_drive,'rail_access_collision_pair_count':len(rail_pairs),'rail_access_collision_pairs':rail_pairs,
  'underbody_collision_pair_count':len(underbody_pairs),'underbody_collision_pairs':underbody_pairs,
  'minimum_underbody_proxy_gap_mm':round(minimum_under,6),'worst_underbody_pair':worst_under,
  'underbody_tube_clearance_measurements':underbody_tube_measurements,'tyre_bvh_checks':tyre_rows,
  'limitations':['The 21-frame sweep samples the imposed sequential kinematic path; it is not a dynamic simulation or actuator test.',
   'Moving stages are idealized solids with open-ended guide channels, not manufacturable telescopic tubes or bearing rails.',
   'No mechanical end stops, positive retention, anti-rotation keys, wear strips, lubrication, actuator, motor, gearbox, belt, cable, chain or screw drive is designed.',
   'The 259mm stage length and 34x8 / 22x4mm cross-sections are packaging assumptions, not structural selections.',
   'Underbody and suspension obstacles remain conceptual envelopes; tube-radius clearance is not an OEM surface survey.',
   'No material, fastener, stiffness, buckling, bending, fatigue, load distribution or tolerance stack is qualified.',
   'No FEA, loaded motion, vehicle lifting or manufacturing release is authorized.'],
  'authorizations':build['authorizations'],'outputs':{'validator':'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_two_stage_telescopic_retraction_study_v1.py',
   'report':str(OUTPUT.relative_to(ROOT))}}
 OUTPUT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',data['status'],'CHECKS',sum(checks.values()),'/',len(checks),'FRAMES',len(SAMPLE_FRAMES),'INTERFACES',len(interfaces),'TYRE_POSES',len(tyre_rows))
 print('COLLISIONS','drive',data['drive_collision_pair_count'],'rails',len(rail_pairs),'underbody',len(underbody_pairs))
 print('MIN_GAPS_MM','drive',data['drive_minimum_aabb_gap_mm'],'underbody',data['minimum_underbody_proxy_gap_mm'])
 for k,v in checks.items():print('CHECK',k,v)
 if not all(checks.values()):raise RuntimeError('Two-stage telescopic full-sweep validation failed')
 print('REPORT',OUTPUT)
if __name__=='__main__':main()
