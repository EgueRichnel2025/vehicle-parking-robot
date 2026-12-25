#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen vertical offsets of the paired cable runs against vehicle proxy obstacles."""
from __future__ import annotations
import csv,importlib.util,json,math
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[3]
SCENE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.blend'
BUILD=ROOT/'cad/reports/robot/compact_v2_telescopic_cable_reeving_vehicle_integration_v1.json'
OUT_JSON=ROOT/'simulation/results/compact_v2_telescopic_cable_reeving_vertical_offset_sweep_v1.json'
OUT_CSV=ROOT/'simulation/results/compact_v2_telescopic_cable_reeving_vertical_offset_sweep_v1.csv'
OFFSETS=tuple(range(-12,13,2));FRAMES=list(range(1,242,12))
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}
val_spec=importlib.util.spec_from_file_location('cable_vehicle_validator',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_telescopic_cable_reeving_vehicle_integration_v1.py')
val=importlib.util.module_from_spec(val_spec);val_spec.loader.exec_module(val)
helpers=val.helpers

def main():
 bpy.ops.wm.open_mainfile(filepath=str(SCENE));scene=bpy.context.scene;build=json.loads(BUILD.read_text())
 beam=bpy.data.objects['Front_Arm_-1_-1_RAISED_PATH_beam'];M=val.root_transform(beam)
 s1=bpy.data.objects['TELESCOPE_STAGE1_OUTER | Front | sx-1 sy-1'];s2=bpy.data.objects['TELESCOPE_STAGE2_INNER | Front | sx-1 sy-1']
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 under=helpers.underbody_models();drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 rows=[]
 for offset in OFFSETS:
  dp=rp=up=0;min_drive=float('inf');min_under=float('inf');worst=None;sample_count=0
  for frame in FRAMES:
   scene.frame_set(frame);bpy.context.view_layer.update()
   x1=max(0.0,min(96.0,round(float(s1.location.x)*1000.0,5)));x2=max(0.0,min(288.0,round(float(s2.location.x)*1000.0,5)))
   ext,ret=val.cable_paths(x1,x2)
   ext=[(x,y,z+offset) for x,y,z in ext];ret=[(x,y,z+offset) for x,y,z in ret]
   objs=[val.make_temp('TEMP_E',val.combined_tube_mesh('TEMP_E',ext,M)),val.make_temp('TEMP_R',val.combined_tube_mesh('TEMP_R',ret,M))]
   sheaves=[(-30.0,30.0,offset),(x1+261.0,30.0,offset),(x1,-30.0,offset),(149.0,-30.0,offset)]
   for i,c in enumerate(sheaves):objs.append(val.make_temp(f'TEMP_P{i}',val.pulley_mesh(f'TEMP_P{i}',c,M)))
   anchors=[(x1,30.0,5.0+offset),(x2,30.0,5.0+offset),(x2+261.0,-30.0,-5.0+offset),(x1,-36.0,-5.0+offset),(149.0,-36.0,-5.0+offset)]
   for i,c in enumerate(anchors):objs.append(val.make_temp(f'TEMP_A{i}',val.box_mesh(f'TEMP_A{i}',c,(5.0,3.0,3.0),M)))
   for obj in objs:
    ob=helpers.bounds(obj)
    for _,box in drive_boxes:
     g=helpers.gap(ob,box);min_drive=min(min_drive,g)
     if helpers.overlap(ob,box):dp+=1
    for _,box in rail_boxes:
     if helpers.overlap(ob,box):rp+=1
    for u in under:
     if u['shape']=='tube':
      broad=helpers.tube_clearance(obj,u);g=broad;collision=False;method='SEGMENT_TO_ORIENTED_BOX'
      if broad<=8.0:
       g=helpers.mesh_sampled_tube_clearance(obj,u);collision=g<=0.0;method='MESH_VERTEX_EDGE_FACE_SAMPLES';sample_count+=1
     elif u['shape']=='box':g=helpers.box_sat_gap(obj,u['bounds']);collision=g<0.0;method='ORIENTED_BOX_SAT'
     else:g=helpers.gap(ob,u['bounds']);collision=helpers.overlap(ob,u['bounds']);method='ELLIPSOID_AABB_PROXY'
     min_under=min(min_under,g)
     if g==min_under:worst={'frame':frame,'part':obj.name,'obstacle':u['id'],'gap_mm':round(g,5),'method':method}
     if collision:up+=1
   val.clear_temp(objs)
  passes=dp==0 and rp==0 and up==0 and min_under>=2.5
  rows.append({'vertical_offset_mm':offset,'drive_aabb_overlap_pairs':dp,'rail_aabb_overlap_pairs':rp,
    'underbody_collision_pairs':up,'minimum_drive_aabb_gap_mm':round(min_drive,5),
    'minimum_underbody_sampled_or_proxy_gap_mm':round(min_under,5),'underbody_sample_count':sample_count,
    'worst_pair':worst,'passes_2p5mm_geometric_margin_screen':passes})
  print('Z_OFFSET',offset,'collisions',dp,rp,up,'gaps',round(min_drive,3),round(min_under,3),'PASS',passes)
 data={'schema_version':'1.0','study':'compact_v2_telescopic_cable_reeving_vertical_offset_sweep_v1',
  'status':'CABLE_TRACK_VERTICAL_OFFSET_SWEEP_COMPLETED','source_scene':str(SCENE.relative_to(ROOT)),
  'sampled_frames':FRAMES,'tested_vertical_offsets_mm':list(OFFSETS),'results':rows,
  'first_offset_with_2p5mm_margin':next((r['vertical_offset_mm'] for r in rows if r['passes_2p5mm_geometric_margin_screen']),None),
  'note':'The full paired cable/sheave/anchor package is shifted vertically as a group in the root-beam coordinate frame; attachment brackets and structural mounts are not modelled.'}
 OUT_JSON.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with OUT_CSV.open('w',newline='',encoding='utf-8') as f:
  fields=[k for k in rows[0] if k!='worst_pair'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows([{k:r[k] for k in fields} for r in rows])
 print('FIRST_OFFSET_WITH_2P5MM_MARGIN',data['first_offset_with_2p5mm_margin'])
 print('JSON',OUT_JSON,'CSV',OUT_CSV)
if __name__=='__main__':main()
