#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen symmetric outward spread of the front-left dual-actuator sidecar tracks."""
from __future__ import annotations
import csv,importlib.util,json,math
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.json'
OUT_JSON=ROOT/'simulation/results/compact_v2_dual_actuator_sidecar_lateral_spread_sweep_v1.json'
OUT_CSV=ROOT/'simulation/results/compact_v2_dual_actuator_sidecar_lateral_spread_sweep_v1.csv'
PREFIX='FRONT_LEFT_SIDECAR_'
FRAMES=list(range(1,242,12));SPREADS=tuple(range(0,61,5))
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
spec=importlib.util.spec_from_file_location('compact_v2_reach_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py')
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

PLUS_SIDE=(
 'STAGE1_LEADSCREW_SHAFT_D8_ROOT_FIXED','STAGE1_ROOT_MOTOR_ENVELOPE','STAGE1_ROOT_BEARING_A','STAGE1_ROOT_BEARING_B',
 'STAGE1_MOVING_NUT_BLOCK','STAGE1_NUT_BRIDGE','STAGE1_NUT_STANDOFF')
MINUS_SIDE=(
 'STAGE2_LEADSCREW_SHAFT_D8_STAGE1_CARRIED','STAGE2_MOTOR_ENVELOPE_CARRIED_BY_STAGE1',
 'STAGE2_STAGE1_BEARING_A','STAGE2_STAGE1_BEARING_B','STAGE2_MOVING_NUT_BLOCK','STAGE2_NUT_BRIDGE','STAGE2_NUT_STANDOFF')

def main():
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;build=json.loads(BUILD.read_text())
 parts={name[len(PREFIX):]:bpy.data.objects[name] for name in build['imported_objects'] if name not in (PREFIX+'STAGE1_CARRIER',PREFIX+'STAGE2_CARRIER')}
 roots={name[len(PREFIX):]:bpy.data.objects[name] for name in build['imported_objects'] if name in (PREFIX+'STAGE1_CARRIER',PREFIX+'STAGE2_CARRIER',PREFIX+'STAGE1_LEADSCREW_SHAFT_D8_ROOT_FIXED',PREFIX+'STAGE1_ROOT_MOTOR_ENVELOPE',PREFIX+'STAGE1_ROOT_BEARING_A',PREFIX+'STAGE1_ROOT_BEARING_B')}
 plus=[parts[n] for n in PLUS_SIDE];minus=[parts[n] for n in MINUS_SIDE]
 base_plus={o.name:o.location.y for o in plus};base_minus={o.name:o.location.y for o in minus}
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 under=helpers.underbody_models();drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 rows=[]
 for spread in SPREADS:
  for o in plus:o.location.y=base_plus[o.name]+spread*0.001
  for o in minus:o.location.y=base_minus[o.name]-spread*0.001
  scene.frame_set(1);bpy.context.view_layer.update()
  drive_pairs=rail_pairs=under_pairs=0;min_drive=float('inf');min_under=float('inf');worst=None;sample_count=0
  for frame in FRAMES:
   scene.frame_set(frame);bpy.context.view_layer.update()
   for obj in parts.values():
    ob=helpers.bounds(obj)
    for obstacle,box in drive_boxes:
     g=helpers.gap(ob,box);min_drive=min(min_drive,g)
     if helpers.overlap(ob,box):drive_pairs+=1
    for obstacle,box in rail_boxes:
     if helpers.overlap(ob,box):rail_pairs+=1
    for u in under:
     if u['shape']=='tube':
      broad=helpers.tube_clearance(obj,u);g=broad;collision=False;method='SEGMENT_TO_ORIENTED_BOX'
      if broad<=8.0:
       g=helpers.mesh_sampled_tube_clearance(obj,u);collision=g<=0.0;method='MESH_VERTEX_EDGE_FACE_SAMPLES';sample_count+=1
     elif u['shape']=='box':g=helpers.box_sat_gap(obj,u['bounds']);collision=g<0.0;method='ORIENTED_BOX_SAT'
     else: g=helpers.gap(ob,u['bounds']);collision=helpers.overlap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY'
     min_under=min(min_under,g)
     if g==min_under:worst={'frame':frame,'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,5),'method':method}
     if collision:under_pairs+=1
  sidecar_width=90.0+2.0*spread
  rows.append({'outward_spread_per_side_mm':spread,'total_sidecar_width_mm':sidecar_width,
               'drive_aabb_overlap_pairs':drive_pairs,'rail_aabb_overlap_pairs':rail_pairs,'underbody_collision_pairs':under_pairs,
               'minimum_drive_aabb_gap_mm':round(min_drive,5),'minimum_underbody_sampled_or_proxy_gap_mm':round(min_under,5),
               'underbody_sample_count':sample_count,'worst_pair':worst,
               'passes_geometric_screen':drive_pairs==0 and rail_pairs==0 and under_pairs==0})
  print('SPREAD',spread,'WIDTH',sidecar_width,'collisions',drive_pairs,rail_pairs,under_pairs,'gaps',round(min_drive,2),round(min_under,2),'PASS',rows[-1]['passes_geometric_screen'])
 for o in plus:o.location.y=base_plus[o.name]
 for o in minus:o.location.y=base_minus[o.name]
 data={'schema_version':'1.0','study':'compact_v2_dual_actuator_sidecar_lateral_spread_sweep_v1',
       'status':'OUTWARD_LATERAL_SPREAD_SCREEN_COMPLETED','source_scene':str(SCENE.relative_to(ROOT)),
       'sampled_frames':FRAMES,'tested_outward_spread_per_side_mm':list(SPREADS),'results':rows,
       'first_zero_proxy_collision_spread_mm':next((r['outward_spread_per_side_mm'] for r in rows if r['passes_geometric_screen']),None),
       'note':'The paired drive groups are shifted symmetrically in opposite lateral directions. Nut and screw groups move together; support-bracket geometry and fastener paths are not redesigned.'}
 OUT_JSON.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with OUT_CSV.open('w',newline='',encoding='utf-8') as f:
  fields=[k for k in rows[0] if k!='worst_pair'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows([{k:r[k] for k in fields} for r in rows])
 print('FIRST_ZERO_COLLISION_SPREAD',data['first_zero_proxy_collision_spread_mm'])
 print('JSON',OUT_JSON,'CSV',OUT_CSV)
if __name__=='__main__':main()
