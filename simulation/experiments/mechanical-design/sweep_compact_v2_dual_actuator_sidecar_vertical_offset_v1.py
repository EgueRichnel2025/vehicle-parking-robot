#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen vertical relocation of the front-left dual-actuator sidecar against vehicle proxies."""
from __future__ import annotations
import csv,importlib.util,json,math
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_dual_actuator_sidecar_vehicle_integration_screen_v1.json'
OUT_JSON=ROOT/'simulation/results/compact_v2_dual_actuator_sidecar_vertical_offset_sweep_v1.json'
OUT_CSV=ROOT/'simulation/results/compact_v2_dual_actuator_sidecar_vertical_offset_sweep_v1.csv'
PREFIX='FRONT_LEFT_SIDECAR_'
FRAMES=list(range(1,242,12));OFFSETS=tuple(range(0,61,5))
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
spec=importlib.util.spec_from_file_location('compact_v2_reach_helpers',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_mecanum_arm_reach_integration_study_v2.py')
helpers=importlib.util.module_from_spec(spec);spec.loader.exec_module(helpers)

def main():
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;build=json.loads(BUILD.read_text())
 names=build['imported_objects'];parts=[bpy.data.objects[n] for n in names if bpy.data.objects.get(n) and bpy.data.objects[n].type=='MESH']
 rotor=bpy.data.objects[build['rotor']]
 roots=[bpy.data.objects[n] for n in names if bpy.data.objects[n].parent==rotor]
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 under=helpers.underbody_models();drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 base_z={o.name:float(o.location.z) for o in roots};rows=[]
 for offset in OFFSETS:
  for obj in roots:obj.location.z=base_z[obj.name]+offset*0.001
  scene.frame_set(1);bpy.context.view_layer.update()
  drive_pairs=0;rail_pairs=0;under_pairs=0;min_drive=float('inf');min_under=float('inf');worst=None;sampled_count=0
  for frame in FRAMES:
   scene.frame_set(frame);bpy.context.view_layer.update()
   for obj in parts:
    ob=helpers.bounds(obj)
    for obstacle,box in drive_boxes:
     gap=helpers.gap(ob,box);min_drive=min(min_drive,gap)
     if helpers.overlap(ob,box):drive_pairs+=1
    for obstacle,box in rail_boxes:
     if helpers.overlap(ob,box):rail_pairs+=1
    for u in under:
     collision=False
     if u['shape']=='tube':
      broad=helpers.tube_clearance(obj,u);gap=broad;method='SEGMENT_TO_ORIENTED_BOX'
      if broad<=8.0:
       gap=helpers.mesh_sampled_tube_clearance(obj,u);method='MESH_VERTEX_EDGE_FACE_SAMPLES';sampled_count+=1
       collision=gap<=0.0
     elif u['shape']=='box':gap=helpers.box_sat_gap(obj,u['bounds']);method='ORIENTED_BOX_SAT';collision=gap<0.0
     else:gap=helpers.gap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY';collision=helpers.overlap(ob,u['bounds'])
     if gap<min_under:
      min_under=gap;worst={'frame':frame,'part':obj.name,'obstacle':u['id'],'gap_mm':round(gap,5),'method':method}
     if collision:under_pairs+=1
  rows.append({'vertical_offset_mm':offset,'drive_aabb_overlap_pairs':drive_pairs,'rail_aabb_overlap_pairs':rail_pairs,
               'underbody_collision_pairs':under_pairs,'minimum_drive_aabb_gap_mm':round(min_drive,5),
               'minimum_underbody_sampled_or_proxy_gap_mm':round(min_under,5),'underbody_sample_count':sampled_count,
               'worst_pair':worst,'passes_geometric_screen':drive_pairs==0 and rail_pairs==0 and under_pairs==0})
  print('OFFSET',offset,'drive',drive_pairs,'rail',rail_pairs,'underbody',under_pairs,'gaps',round(min_drive,3),round(min_under,3),'PASS',rows[-1]['passes_geometric_screen'])
 for obj in roots:obj.location.z=base_z[obj.name]
 data={'schema_version':'1.0','study':'compact_v2_dual_actuator_sidecar_vertical_offset_sweep_v1',
       'status':'VERTICAL_OFFSET_SCREEN_COMPLETED_NOT_A_REDESIGN','source_scene':str(SCENE.relative_to(ROOT)),
       'sampled_frames':FRAMES,'tested_vertical_offsets_mm':list(OFFSETS),'results':rows,
       'first_zero_proxy_collision_offset_mm':next((r['vertical_offset_mm'] for r in rows if r['passes_geometric_screen']),None),
       'note':'Offsets translate the complete sidecar in the rotor-local vertical direction. They do not define mounts or preserve a structural load path; any promising offset requires a new support-bracket design and full validation.'}
 OUT_JSON.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with OUT_CSV.open('w',newline='',encoding='utf-8') as f:
  fields=[k for k,v in rows[0].items() if k!='worst_pair'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows([{k:r[k] for k in fields} for r in rows])
 print('FIRST_ZERO_COLLISION_OFFSET',data['first_zero_proxy_collision_offset_mm'])
 print('JSON',OUT_JSON,'CSV',OUT_CSV)
if __name__=='__main__':main()
