#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independently reopen and validate the distal-anchor reeving full-vehicle CAD mockup."""
from __future__ import annotations
import hashlib,json,math,importlib.util
from pathlib import Path
import bpy,bmesh
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.json'
SCREEN=ROOT/'simulation/results/compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1_validation.json'
KEY_FRAMES=(1,61,121,181,241)
COLLECTION='95 | Distal-anchor differential cable reeving | front-left'
spec=importlib.util.spec_from_file_location('compact_v2_reach_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py')
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}

def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
 return h.hexdigest()

def parent_local_y_mm(obj):return float(obj.location.y)*1000.0

def main():
 for p in (SCENE,BUILD,SCREEN):
  if not p.is_file():raise FileNotFoundError(p)
 build=json.loads(BUILD.read_text());screen=json.loads(SCREEN.read_text())
 if sha256(SCENE)!=build['output_scene_sha256']:raise RuntimeError('Integrated distal reeving scene hash mismatch')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;scene.frame_set(121);bpy.context.view_layer.update()
 if COLLECTION not in bpy.data.collections:raise RuntimeError('Distal reeving collection missing')
 col=bpy.data.collections[COLLECTION];rotor=bpy.data.objects[build['rotor']];parts=[o for o in col.objects if o.type=='MESH']
 required=[
  'EXTENSION_FIXED_SUPPORT_BOOM','RETRACTION_FIXED_SUPPORT_BOOM',
  'EXTENSION_ROOT_MOUNT_PLATE','RETRACTION_ROOT_MOUNT_PLATE',
  'EXTENSION_DISTAL_MOUNT_PLATE','RETRACTION_DISTAL_MOUNT_PLATE',
  'EXTENSION_FIXED_MULTIGROOVE_BLOCK_HOUSING','RETRACTION_FIXED_MULTIGROOVE_BLOCK_HOUSING',
  'EXTENSION_ROOT_RETURN_BLOCK_HOUSING','RETRACTION_ROOT_RETURN_BLOCK_HOUSING',
  'STAGE1_DISTAL_REEVING_CROSSHEAD','STAGE2_DISTAL_ROPE_ANCHOR_CROSSHEAD',
  'STAGE2_EXTENSION_DEAD_END_CLAMP','STAGE2_RETRACTION_DEAD_END_CLAMP']
 objects={o.name:o for o in parts}
 missing=[n for n in required if n not in objects]
 if missing:raise RuntimeError(f'Missing support/anchor objects: {missing}')
 # All generated hardware meshes should be closed, single-component solids with positive volume.
 mesh_stats={o.name:helpers.mesh_quality(o) for o in parts}
 mesh_pass=all(q['closed_manifold'] and q['single_component'] and q['positive_volume'] for q in mesh_stats.values())
 # Check that the real front-left stage carriers and pins have the new round-trip motion.
 stage1=bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1']
 stage2=bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']
 pose_targets={1:(0.0,0.0),61:(48.0,144.0),121:(96.0,288.0),181:(48.0,144.0),241:(0.0,0.0)}
 pose_rows=[]
 for frame,(x1,x2) in pose_targets.items():
  scene.frame_set(frame);bpy.context.view_layer.update()
  a=float(stage1.location.x)*1000.0;b=float(stage2.location.x)*1000.0
  rel=b-a;pose_rows.append({'frame':frame,'stage1_mm':a,'stage2_absolute_mm':b,'stage2_relative_mm':rel,
   'target_stage1_mm':x1,'target_stage2_absolute_mm':x2,
   'passed':abs(a-x1)<0.05 and abs(b-x2)<0.05 and abs(rel-(x2-x1))<0.05})
 pins=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in {'OUTER_STAGE_REMOVABLE_CROSS_PIN','INNER_STAGE_REMOVABLE_CROSS_PIN'} and 'Front | sx-1 sy-1' in o.name]
 heads=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role')=='TELESCOPIC_LOCK_PIN_HEAD_PROXY' and 'Front | sx-1 sy-1' in o.name]
 if len(pins)!=8 or len(heads)!=8:raise RuntimeError(f'Expected 8 front-left lock pins and heads, got {len(pins)} and {len(heads)}')
 pin_rows=[];beam_y=float(bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'].location.y)*1000.0
 for pin in pins:
  token=pin.name.split(' |')[0];sgn=1.0 if token.rsplit('_',1)[-1]=='+1' else -1.0
  if 'OUTER_STAGE_STOWED' in token:nom=beam_y+sgn*27.0;wd=13.0;station='OUTER_STAGE_STOWED';inserted={1,241}
  elif 'OUTER_STAGE_DEPLOYED' in token:nom=beam_y+sgn*27.0;wd=13.0;station='OUTER_STAGE_DEPLOYED';inserted={121}
  elif 'INNER_STAGE_NESTED' in token:nom=beam_y+sgn*18.5;wd=10.0;station='INNER_STAGE_NESTED';inserted={1,241}
  elif 'INNER_STAGE_EXTENDED' in token:nom=beam_y+sgn*18.5;wd=10.0;station='INNER_STAGE_EXTENDED';inserted={121}
  else:raise RuntimeError(f'Unknown pin station {pin.name}')
  for frame in KEY_FRAMES:
   scene.frame_set(frame);bpy.context.view_layer.update();actual=parent_local_y_mm(pin);exp=nom+(0 if frame in inserted else sgn*wd)
   pin_rows.append({'frame':frame,'pin':pin.name,'station':station,'inserted':frame in inserted,
    'expected_parent_local_y_mm':exp,'actual_parent_local_y_mm':actual,'passed':abs(actual-exp)<0.02})
 # The distal cable/hardware geometry is a full-extension display. Recheck all its pieces against vehicle proxies.
 scene.frame_set(121);bpy.context.view_layer.update()
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 under=helpers.underbody_models();drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 drive_coll=[];rail_coll=[];under_coll=[];min_drive=float('inf');min_rail=float('inf');min_under=float('inf');worst_drive=worst_rail=worst_under=None
 for obj in parts:
  ob=helpers.bounds(obj)
  for obstacle,bb in drive_boxes:
   g=helpers.gap(ob,bb);min_drive=min(min_drive,g)
   if helpers.overlap(ob,bb):drive_coll.append({'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,6)})
   elif g==min_drive:worst_drive={'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,6)}
  for obstacle,bb in rail_boxes:
   g=helpers.gap(ob,bb);min_rail=min(min_rail,g)
   if helpers.overlap(ob,bb):rail_coll.append({'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,6)})
   elif g==min_rail:worst_rail={'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,6)}
  for u in under:
   if u['shape']=='tube':g=helpers.tube_clearance(obj,u);method='SEGMENT_TO_ORIENTED_BOX';collision=g<=0.0
   elif u['shape']=='box':g=helpers.box_sat_gap(obj,u['bounds']);method='ORIENTED_BOX_SAT';collision=g<0.0
   else:g=helpers.gap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY';collision=helpers.overlap(ob,u['bounds'])
   min_under=min(min_under,g)
   if g==min_under:worst_under={'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method}
   if collision:under_coll.append({'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method})
 # Re-check hardware envelope values vs the dynamic 21-frame screening result.
 source=screen['clearance_results']
 checks={
  'all_required_support_blocks_booms_plates_and_anchors_present':all(n in objects for n in required),
  'all_generated_hardware_meshes_closed_connected_positive':len(parts)>0 and mesh_pass,
  'all_generated_hardware_meshes_follow_the_front_left_yaw_rotor':len(parts)==44 and all(o.parent==rotor and o.get('rotor_attached') is True for o in parts),
  'full_round_trip_stage_motion_matches_the_3_to_1_schedule':len(pose_rows)==5 and all(r['passed'] for r in pose_rows),
  'eight_front_left_cross_pins_relock_at_stow_and_full_extension':len(pin_rows)==40 and all(r['passed'] for r in pin_rows) and sum(r['inserted'] for r in pin_rows)==12,
  'static_distal_reeving_hardware_clear_of_mecanum_meshes':len(drive)==176 and len(drive_coll)==0,
  'static_distal_reeving_hardware_clear_of_rails_and_access_covers':len(rails)==8 and len(rail_coll)==0,
  'static_distal_reeving_hardware_clear_of_underbody_proxies':len(under_coll)==0,
  'screen_source_has_no_dynamic_proxy_collisions':source['drive_aabb_collision_pairs']==0 and source['rail_aabb_collision_pairs']==0 and source['underbody_collision_pairs']==0,
 }
 report={
  'schema_version':'1.0','study':'compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1_validation',
  'status':'DISTAL_REEVING_CAD_SCENE_REOPENED_GEOMETRY_AND_PROXY_SCREEN_PASSED_STUDY_ONLY' if all(checks.values()) else 'DISTAL_REEVING_CAD_SCENE_VALIDATION_BLOCKED',
  'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':sha256(SCENE),'build_report':str(BUILD.relative_to(ROOT)),
  'inventory':{'generated_hardware_meshes':len(parts),'yaw_rotor_parented_hardware_meshes':sum(o.parent==rotor for o in parts),'front_left_lock_pin_shafts':len(pins),'front_left_lock_pin_heads':len(heads),
   'mecanum_drive_meshes':len(drive),'rail_access_meshes':len(rails),'underbody_proxy_models':len(under)},
  'mesh_quality':mesh_stats,'round_trip_pose_checks':pose_rows,'lock_pin_checks':pin_rows,
  'static_scene_clearance':{'drive_collision_pairs':len(drive_coll),'rail_collision_pairs':len(rail_coll),'underbody_collision_pairs':len(under_coll),
   'minimum_drive_aabb_gap_mm':None if math.isinf(min_drive) else round(min_drive,6),
   'minimum_rail_aabb_gap_mm':None if math.isinf(min_rail) else round(min_rail,6),
   'minimum_underbody_proxy_gap_mm':None if math.isinf(min_under) else round(min_under,6),
   'worst_drive_pair':worst_drive,'worst_rail_pair':worst_rail,'worst_underbody_pair':worst_under,
   'drive_collisions':drive_coll,'rail_collisions':rail_coll,'underbody_collisions':under_coll},
  'dynamic_proxy_screen_source':screen['clearance_results'],'checks':checks,'all_checks_passed':all(checks.values()),
  'authorizations':build['authorizations'],
  'limitations':[
   'Cable ropes and pulley blocks are static full-extension display geometry; the 21-position dynamic proxy sweep is a separate analytical reconstruction.',
   'Meshes are closed schematic solids, not detailed grooved sheaves, rope wraps, fasteners, welded joints or bearing assemblies.',
   'The support booms and plates are unqualified envelope proxies with no chassis crossmember attachment, load path or strength assessment.',
   'The Stage-1/Stage-2 crossheads and rope anchors are not engineered end-cap fastener interfaces.',
   'No continuous-rope topology, tensioner, preload, equalizer, wire-rope supplier selection, actuator or actual deployment forces are validated.',
   'The full vehicle and underbody remain proxy geometry; no physical OEM scan, dynamic sag or loaded motion is included.',
   'No FEA, loaded movement, vehicle lifting or manufacturing release is authorized.',
  ],
  'outputs':{'validator':'simulation/experiments/mechanical-design/validate_compact_v2_telescopic_distal_anchor_reeving_vehicle_study_v1.py','report':str(OUTPUT.relative_to(ROOT))},
 }
 OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status'],'CHECKS',sum(checks.values()),'/',len(checks))
 print('INVENTORY',report['inventory'])
 print('COLLISIONS drive/rail/underbody',len(drive_coll),len(rail_coll),len(under_coll))
 print('GAPS drive/rail/underbody',report['static_scene_clearance']['minimum_drive_aabb_gap_mm'],report['static_scene_clearance']['minimum_rail_aabb_gap_mm'],report['static_scene_clearance']['minimum_underbody_proxy_gap_mm'])
 for k,v in checks.items():print('CHECK',k,v)
 print('REPORT',OUTPUT)
 if not report['all_checks_passed']:raise SystemExit(2)
if __name__=='__main__':main()
