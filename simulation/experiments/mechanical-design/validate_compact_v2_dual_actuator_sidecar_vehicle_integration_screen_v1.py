#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen one imported sidecar through the complete Compact V2 vehicle proxy scene."""
from __future__ import annotations
import hashlib,importlib.util,json,math
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.json'
BASE_VALIDATION=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2_validation.json'
OUTPUT=ROOT/'cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1_validation.json'
PREFIX='FRONT_LEFT_SIDECAR_'
SAMPLE_FRAMES=list(range(1,242,12))
KEY_FRAMES=(1,61,121,181,241)
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
spec=importlib.util.spec_from_file_location('compact_v2_reach_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py')
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

def sha256(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def main():
 for p in (SCENE,BUILD,BASE_VALIDATION):
  if not p.is_file():raise FileNotFoundError(p)
 build=json.loads(BUILD.read_text());base=json.loads(BASE_VALIDATION.read_text())
 if not base['all_checks_passed']:raise RuntimeError('The base V2 stop/lock screen must pass before sidecar integration')
 if sha256(SCENE)!=build['output_scene_sha256']:raise RuntimeError('Integrated scene hash does not match builder report')
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene
 names=build['imported_objects'];parts=[bpy.data.objects[n] for n in names if bpy.data.objects.get(n) and bpy.data.objects[n].type=='MESH']
 if len(parts)!=14:raise RuntimeError(f'Expected 14 sidecar mesh components, got {len(parts)}')
 s1=bpy.data.objects[PREFIX+'STAGE1_CARRIER'];s2=bpy.data.objects[PREFIX+'STAGE2_CARRIER']
 # Vehicle obstacles, kept as independent geometry proxies from the source assembly.
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 under=helpers.underbody_models()
 if len(drive)!=176:raise RuntimeError(f'Expected 176 Mecanum drive proxies, got {len(drive)}')
 drive_boxes=[(o,helpers.bounds(o)) for o in drive]
 rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 sidecar_drive_collisions=[];sidecar_rail_collisions=[];sidecar_underbody_collisions=[]
 underbody_samples=[];min_drive=float('inf');min_under=float('inf');worst_drive=None;worst_under=None
 pose_rows=[]
 for frame in KEY_FRAMES:
  scene.frame_set(frame);scene.view_layers.update()
  s1x=float(s1.location.x)*1000;s2x=float(s2.location.x)*1000
  expected={1:(13.0,13.0),61:(-83.0,-83.0),121:(-83.0,-275.0),181:(-83.0,-83.0),241:(13.0,13.0)}[frame]
  pose_rows.append({'frame':frame,'stage1_carrier_rotor_local_x_mm':s1x,'stage2_carrier_rotor_local_x_mm':s2x,
                    'stage2_relative_to_stage1_mm':s2x-s1x,
                    'passed':abs(s1x-expected[0])<0.05 and abs(s2x-expected[1])<0.05})
 for frame in SAMPLE_FRAMES:
  scene.frame_set(frame);scene.view_layers.update()
  for obj in parts:
   ob=helpers.bounds(obj)
   for obstacle,box in drive_boxes:
    g=helpers.gap(ob,box);min_drive=min(min_drive,g)
    if helpers.overlap(ob,box):
     sidecar_drive_collisions.append({'frame':frame,'sidecar_part':obj.name,'obstacle':obstacle.name,'aabb_gap_mm':round(g,6)})
    elif g==min_drive:worst_drive={'frame':frame,'sidecar_part':obj.name,'obstacle':obstacle.name,'aabb_gap_mm':round(g,6)}
   for obstacle,box in rail_boxes:
    g=helpers.gap(ob,box)
    if helpers.overlap(ob,box):
     sidecar_rail_collisions.append({'frame':frame,'sidecar_part':obj.name,'obstacle':obstacle.name,'aabb_gap_mm':round(g,6)})
   for u in under:
    if u['shape']=='tube':
     broad=helpers.tube_clearance(obj,u)
     if broad<=8.0:
      sampled=helpers.mesh_sampled_tube_clearance(obj,u)
      g=sampled;method='MESH_VERTEX_EDGE_FACE_SAMPLES'
      underbody_samples.append({'frame':frame,'sidecar_part':obj.name,'obstacle':u['id'],
                                'broadphase_gap_mm':round(broad,6),'sampled_surface_gap_mm':round(sampled,6),'method':method})
      collision=sampled<=0.0
     else:g=broad;method='SEGMENT_TO_ORIENTED_BOX';collision=False
    elif u['shape']=='box':
     g=helpers.box_sat_gap(obj,u['bounds']);method='ORIENTED_BOX_SAT';collision=g<0.0
    else:
     g=helpers.gap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY';collision=helpers.overlap(ob,u['bounds'])
    min_under=min(min_under,g)
    if g==min_under:worst_under={'frame':frame,'sidecar_part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method}
    if collision:sidecar_underbody_collisions.append({'frame':frame,'sidecar_part':obj.name,'obstacle':u['id'],'gap_mm':round(g,6),'method':method})
 # Distinguish collision-free geometry from margin adequacy. AABB drive and rail checks can be conservative.
 checks={
  'all_14_sidecar_drive_components_present':len(parts)==14,
  '176_mecanum_drive_meshes_loaded_for_screen':len(drive)==176,
  'all_five_sidecar_carrier_pose_checks_pass':len(pose_rows)==5 and all(r['passed'] for r in pose_rows),
  'no_sidecar_aabb_overlap_with_mecanum_drive_proxies':len(sidecar_drive_collisions)==0,
  'no_sidecar_aabb_overlap_with_rails_or_access_covers':len(sidecar_rail_collisions)==0,
  'no_sidecar_collision_with_underbody_proxy_screen':len(sidecar_underbody_collisions)==0,
  'underbody_clearance_measurements_computed':len(underbody_samples)>0,
 }
 status='FRONT_LEFT_SIDECAR_CLEARANCE_SCREEN_PASSED_STUDY_ONLY' if all(checks.values()) else 'FRONT_LEFT_SIDECAR_REQUIRES_REPACKAGING'
 report={
  'schema_version':'1.0','study':'compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1_validation','status':status,
  'source_scene':str(SCENE.relative_to(ROOT)),'source_scene_sha256':sha256(SCENE),'build_report':str(BUILD.relative_to(ROOT)),
  'inventory':{'sidecar_mesh_components':len(parts),'mecanum_drive_meshes':len(drive),'rail_and_access_cover_meshes':len(rails),'underbody_proxy_models':len(under),'sampled_frames':len(SAMPLE_FRAMES)},
  'key_pose_checks':pose_rows,'checks':checks,'all_checks_passed':all(checks.values()),
  'drive_aabb_collision_pair_count':len(sidecar_drive_collisions),'drive_aabb_collision_pairs':sidecar_drive_collisions,
  'rail_aabb_collision_pair_count':len(sidecar_rail_collisions),'rail_aabb_collision_pairs':sidecar_rail_collisions,
  'underbody_collision_pair_count':len(sidecar_underbody_collisions),'underbody_collision_pairs':sidecar_underbody_collisions,
  'minimum_drive_aabb_gap_mm':None if math.isinf(min_drive) else round(min_drive,6),'worst_drive_pair':worst_drive,
  'minimum_underbody_sampled_or_proxy_gap_mm':None if math.isinf(min_under) else round(min_under,6),'worst_underbody_pair':worst_under,
  'underbody_sampled_clearance_measurements':underbody_samples,
  'limitations':[
   'Only the front-left sidecar is integrated; seven other arm modules are not replicated.',
   'Mecanum and rail collision checks use conservative AABB overlaps, not exact mesh/mesh intersections.',
   'Underbody tubes use mesh vertex/edge/face samples only when broadphase gap is <=8 mm; boxes use oriented-box SAT and ellipsoids use AABB proxies.',
   'All suspension, exhaust, underbody and vehicle surfaces are reference proxies; this is not OEM fitment validation.',
   'No flexible service harness, actuation force, motor, screw thread, bearing, structural, thermal or fatigue design is included.',
   'No loaded motion, vehicle lifting or manufacturing release is authorized.',
  ],
  'authorizations':build['authorizations'],'outputs':{'report':str(OUTPUT.relative_to(ROOT))},
 }
 OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',status,'CHECKS',sum(checks.values()),'/',len(checks))
 print('COLLISIONS drive/rails/underbody',len(sidecar_drive_collisions),len(sidecar_rail_collisions),len(sidecar_underbody_collisions))
 print('GAPS drive/underbody',report['minimum_drive_aabb_gap_mm'],report['minimum_underbody_sampled_or_proxy_gap_mm'])
 for k,v in checks.items():print('CHECK',k,v)
 print('REPORT',OUTPUT)
 if not report['all_checks_passed']:raise SystemExit(2)
if __name__=='__main__':main()
