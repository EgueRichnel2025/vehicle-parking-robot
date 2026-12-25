#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen distal-anchor 3:1 reeving paths and stationary blocks in the full vehicle proxy scene."""
from __future__ import annotations
import importlib.util,json,math
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.blend'
BASE_REPORT=ROOT/'cad/reports/robot/compact_v2_mecanum_arm_telescopic_stops_locks_study_v2.json'
OUTPUT=ROOT/'simulation/results/compact_v2_telescopic_distal_anchor_vehicle_envelope_v1.json'
SAMPLE_FRAMES=list(range(1,242,12))
STAGE1_LEN=261.0;STAGE2_LEN=261.0;ROOT_RETURN=149.0;FIXED_EXT=400.0;FIXED_RET=600.0
ROPE_D=1.0;SHEAVE_R=5.0;SHEAVE_T=2.5;Z=-12.0
LANES_EXT=(28.0,32.0,36.0);LANES_RET=(-28.0,-32.0,-36.0)
DRIVE_ROLES={'CONTINUOUS_OUTPUT_SHAFT_PACKAGING_PROXY','HOLLOW_BARREL_MECANUM_ROLLER_PROXY','MECANUM_SIDE_PLATE_PROXY','HOLLOW_MECANUM_HUB_SLEEVE_PROXY','ROLLER_AXLE_PIN_PROXY_NO_BUSHING_OR_RETENTION'}

spec=importlib.util.spec_from_file_location('compact_v2_cable_integrated_validator',ROOT/'simulation/experiments/mechanical-design/validate_compact_v2_telescopic_cable_reeving_vehicle_integration_v1.py')
val=importlib.util.module_from_spec(spec);spec.loader.exec_module(val);helpers=val.helpers

def add_temp(name,mesh):
 o=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(o);return o

def main():
 bpy.ops.wm.open_mainfile(filepath=str(BASE));scene=bpy.context.scene
 build=json.loads(BASE_REPORT.read_text());module=next(m for m in build['system']['modules'] if m['robot']=='Front' and m['sx']==-1 and m['sy']==-1)
 beam=bpy.data.objects[module['arm_beam']];s1=bpy.data.objects[module['stage1']];s2=bpy.data.objects[module['stage2']];M=val.root_transform(beam)
 drive=[o for o in bpy.data.objects if o.type=='MESH' and o.get('topology_role') in DRIVE_ROLES]
 rails=[o for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('HOLLOW_SIDE_RAIL') or o.name.startswith('RAIL_TOP_ACCESS_COVER'))]
 under=helpers.underbody_models()
 drive_boxes=[(o,helpers.bounds(o)) for o in drive];rail_boxes=[(o,helpers.bounds(o)) for o in rails]
 drive_coll=[];rail_coll=[];under_coll=[];rows=[];min_drive=float('inf');min_rail=float('inf');min_under=float('inf')
 worst_drive=worst_rail=worst_under=None
 for frame in SAMPLE_FRAMES:
  scene.frame_set(frame);bpy.context.view_layer.update()
  u=(frame-1)/120.0 if frame<=121 else (241-frame)/120.0
  x1=96.0*max(0.0,min(1.0,u));x2=3.0*x1;p1=x1+STAGE1_LEN;p2=x2+STAGE2_LEN
  s1.location.x=x1*0.001;s2.location.x=x2*0.001;bpy.context.view_layer.update()
  objects=[]
  # One Stage-2-to-root return span and one root-to-fixed-extension-block span.
  ext_segments=[((p2,LANES_EXT[0],Z),(ROOT_RETURN,LANES_EXT[0],Z)),
                ((ROOT_RETURN,LANES_EXT[0],Z),(FIXED_EXT,LANES_EXT[0],Z))]
  # Three strands between the fixed extension block and the Stage-1 distal moving block.
  ext_segments.extend(((FIXED_EXT,y,Z),(p1,y,Z)) for y in LANES_EXT)
  # Stage-2 line to the distal fixed return block, fixed transfer to the root block,
  # and three strands between the root block and the Stage-1 distal moving block.
  ret_segments=[((p2,LANES_RET[0],Z),(FIXED_RET,LANES_RET[0],Z)),
                ((FIXED_RET,LANES_RET[0],Z),(ROOT_RETURN,LANES_RET[0],Z))]
  ret_segments.extend(((ROOT_RETURN,y,Z),(p1,y,Z)) for y in LANES_RET)
  for i,(a,b) in enumerate(ext_segments+ret_segments):
   points=[a,b];mesh=val.combined_tube_mesh(f'DISTAL_ROPE_{i}',points,M,diam_mm=ROPE_D)
   objects.append(add_temp(f'DISTAL_ROPE_{i}',mesh))
  # Sheave discs: root return, fixed distal blocks, and the two Stage-1 moving blocks.
  sheave_centres=[]
  sheave_centres.append((ROOT_RETURN,LANES_EXT[0],Z))
  sheave_centres.extend((FIXED_EXT,y,Z) for y in LANES_EXT)
  sheave_centres.extend((p1,y,Z) for y in LANES_EXT)
  sheave_centres.extend((FIXED_RET,y,Z) for y in LANES_RET)
  sheave_centres.extend((ROOT_RETURN,y,Z) for y in LANES_RET)
  sheave_centres.extend((p1,y,Z) for y in LANES_RET)
  for i,c in enumerate(sheave_centres):objects.append(add_temp(f'DISTAL_SHEAVE_{i}',val.pulley_mesh(f'DISTAL_SHEAVE_{i}',c,M)))
  # Stationary frame block envelopes at the two long-reach positions.
  for name,x,ys in (('FIXED_EXTENSION_BLOCK',FIXED_EXT,LANES_EXT),('FIXED_RETRACTION_BLOCK',FIXED_RET,LANES_RET)):
   ymid=sum(ys)/len(ys);width=(max(ys)-min(ys))+10.0
   objects.append(add_temp(name,val.box_mesh(name,(x,ymid,Z),(24.0,width,18.0),M)))
  # Long stationary support booms from the root-end mounting plates to the distal fixed blocks.
  objects.append(add_temp('EXTENSION_FIXED_SUPPORT_BOOM',val.box_mesh('EXTENSION_FIXED_SUPPORT_BOOM',((ROOT_RETURN+FIXED_EXT)/2.0,48.0,Z),(FIXED_EXT-ROOT_RETURN,14.0,14.0),M)))
  objects.append(add_temp('RETRACTION_FIXED_SUPPORT_BOOM',val.box_mesh('RETRACTION_FIXED_SUPPORT_BOOM',((ROOT_RETURN+FIXED_RET)/2.0,-48.0,Z),(FIXED_RET-ROOT_RETURN,14.0,14.0),M)))
  objects.append(add_temp('ROOT_EXTENSION_SUPPORT_PLATE',val.box_mesh('ROOT_EXTENSION_SUPPORT_PLATE',(ROOT_RETURN,42.0,Z),(18.0,18.0,18.0),M)))
  objects.append(add_temp('ROOT_RETRACTION_SUPPORT_PLATE',val.box_mesh('ROOT_RETRACTION_SUPPORT_PLATE',(ROOT_RETURN,-42.0,Z),(18.0,18.0,18.0),M)))
  objects.append(add_temp('ROOT_EXTENSION_SADDLE_TIE',val.box_mesh('ROOT_EXTENSION_SADDLE_TIE',(ROOT_RETURN-10.0,34.0,Z),(28.0,22.0,20.0),M)))
  objects.append(add_temp('ROOT_RETRACTION_SADDLE_TIE',val.box_mesh('ROOT_RETRACTION_SADDLE_TIE',(ROOT_RETURN-10.0,-34.0,Z),(28.0,22.0,20.0),M)))
  objects.append(add_temp('EXTENSION_ROOT_RETURN_BLOCK_HOUSING',val.box_mesh('EXTENSION_ROOT_RETURN_BLOCK_HOUSING',(ROOT_RETURN,32.0,Z),(14.0,18.0,18.0),M)))
  objects.append(add_temp('RETRACTION_ROOT_RETURN_BLOCK_HOUSING',val.box_mesh('RETRACTION_ROOT_RETURN_BLOCK_HOUSING',(ROOT_RETURN,-32.0,Z),(14.0,18.0,18.0),M)))
  objects.append(add_temp('EXTENSION_DISTAL_SUPPORT_PLATE',val.box_mesh('EXTENSION_DISTAL_SUPPORT_PLATE',(FIXED_EXT,45.0,Z),(16.0,16.0,16.0),M)))
  objects.append(add_temp('RETRACTION_DISTAL_SUPPORT_PLATE',val.box_mesh('RETRACTION_DISTAL_SUPPORT_PLATE',(FIXED_RET,-45.0,Z),(16.0,16.0,16.0),M)))
  # Distal moving block envelopes and Stage-2 terminations.
  for name,x,ys in (('STAGE1_DISTAL_MOVING_BLOCK',p1,LANES_EXT+LANES_RET),('STAGE2_DISTAL_ANCHOR_BLOCK',p2,LANES_EXT+LANES_RET)):
   ymid=sum(ys)/len(ys);width=(max(ys)-min(ys))+8.0
   objects.append(add_temp(name,val.box_mesh(name,(x,ymid,Z),(22.0,width,16.0),M)))
  # Screen each rope, sheave and block envelope against vehicle proxies.
  for obj in objects:
   ob=helpers.bounds(obj)
   for obstacle,box in drive_boxes:
    g=helpers.gap(ob,box);min_drive=min(min_drive,g)
    if helpers.overlap(ob,box):drive_coll.append({'frame':frame,'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,5)})
    elif g==min_drive:worst_drive={'frame':frame,'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,5)}
   for obstacle,box in rail_boxes:
    g=helpers.gap(ob,box);min_rail=min(min_rail,g)
    if helpers.overlap(ob,box):rail_coll.append({'frame':frame,'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,5)})
    elif g==min_rail:worst_rail={'frame':frame,'part':obj.name,'obstacle':obstacle.name,'gap_mm':round(g,5)}
   for obstacle in under:
    if obstacle['shape']=='tube':g=helpers.tube_clearance(obj,obstacle);method='SEGMENT_TO_ORIENTED_BOX';collision=g<=0
    elif obstacle['shape']=='box':g=helpers.box_sat_gap(obj,obstacle['bounds']);method='ORIENTED_BOX_SAT';collision=g<0
    else:g=helpers.gap(ob,obstacle['bounds']);method='ELLIPSOID_AABB_PROXY';collision=helpers.overlap(ob,obstacle['bounds'])
    min_under=min(min_under,g)
    if g==min_under:worst_under={'frame':frame,'part':obj.name,'obstacle':obstacle['id'],'gap_mm':round(g,5),'method':method}
    if collision:under_coll.append({'frame':frame,'part':obj.name,'obstacle':obstacle['id'],'gap_mm':round(g,5),'method':method})
  rows.append({'frame':frame,'stage1_mm':x1,'stage2_absolute_mm':x2,'stage2_relative_mm':x2-x1,
    'stage1_distal_x_mm':p1,'stage2_distal_x_mm':p2,
    'extension_fixed_block_gap_to_stage1_block_mm':FIXED_EXT-p1,
    'retraction_fixed_block_gap_to_stage2_anchor_mm':FIXED_RET-p2,
    'stage1_moving_block_root_overlap_mm':max(0.0,ROOT_RETURN-p1)})
  val.clear_temp(objects)
 report={
  'schema_version':'1.0','study':'compact_v2_telescopic_distal_anchor_vehicle_envelope_v1',
  'status':'DISTAL_REEVING_PROXY_SCREEN_COMPLETED',
  'source_vehicle_scene':str(BASE.relative_to(ROOT)),
  'inventory':{'sampled_frames':len(SAMPLE_FRAMES),'mecanum_drive_meshes':len(drive),'rail_access_meshes':len(rails),'underbody_proxy_models':len(under)},
  'geometry':{'root_return_sheave_x_mm':ROOT_RETURN,'fixed_extension_block_x_mm':FIXED_EXT,'fixed_retraction_block_x_mm':FIXED_RET,
              'stage1_moving_block_x_range_mm':[STAGE1_LEN,STAGE1_LEN+96.0],
              'stage2_distal_anchor_x_range_mm':[STAGE2_LEN,STAGE2_LEN+288.0],
              'rope_diameter_mm':ROPE_D,'sheave_pitch_diameter_mm':2*SHEAVE_R,
              'lane_y_mm':{'extension':list(LANES_EXT),'retraction':list(LANES_RET)},'vertical_offset_mm':Z},
  'clearance_results':{'drive_aabb_collision_pairs':len(drive_coll),'rail_aabb_collision_pairs':len(rail_coll),
    'underbody_collision_pairs':len(under_coll),'minimum_drive_aabb_gap_mm':None if math.isinf(min_drive) else round(min_drive,5),
    'minimum_rail_aabb_gap_mm':None if math.isinf(min_rail) else round(min_rail,5),
    'minimum_underbody_proxy_gap_mm':None if math.isinf(min_under) else round(min_under,5),
    'worst_drive_pair':worst_drive,'worst_rail_pair':worst_rail,'worst_underbody_pair':worst_under},
  'collisions':{'drive':drive_coll,'rails':rail_coll,'underbody':under_coll},
  'pose_sweep':rows,
  'fixed_support_gate':{'extension_block_at_400mm_requires_chassis_mount_beyond_root_beam':True,
    'retraction_block_at_600mm_requires_chassis_mount_beyond_root_beam':True,
    'fixed_blocks_stationary_relative_to_root_frame':True,
    'two_long_stationary_support_booms_included':True,
    'root_and_distal_support_plates_included':True,
    'root_beam_saddle_ties_included':True,
    'root_return_block_housings_included':True,
    'full_vehicle_clearance_screen_passed':len(drive_coll)==0 and len(rail_coll)==0 and len(under_coll)==0,
    'support_structure_designed':False},
  'limitations':['Rope paths are straight line centreline proxies; no detailed wrap arcs, grooves, rope crossover or fleet angles are represented.',
   'Three parallel strands are represented geometrically, not as a complete continuous rope topology with a selected reeving block.',
   'The fixed blocks at400mm and600mm have schematic sheave-block and 16x16mm plate envelopes; the two 8x8mm support booms are simple static beams and their attachment to chassis crossmembers is not designed.',
   'Stage1/Stage2 moving blocks are envelope proxies at the distal member ends; real anchor/fastener interfaces are not designed.',
   'The screen uses 21 sampled positions and proxy vehicle surfaces; no actual OEM scan, dynamic cable sag or loaded motion is included.',
   'No wire-rope selection, tensioner, actuator, strength, fatigue, FEA or manufacturing release is included.'],
  'authorizations':{'distal_reeving_selected':False,'fixed_chassis_supports_designed':False,'rope_selected':False,
    'full_vehicle_clearance_validated':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
 }
 OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',report['status'],'COLLISIONS drive/rail/underbody',len(drive_coll),len(rail_coll),len(under_coll))
 print('GAPS',report['clearance_results']['minimum_drive_aabb_gap_mm'],report['clearance_results']['minimum_rail_aabb_gap_mm'],report['clearance_results']['minimum_underbody_proxy_gap_mm'])
 print('WORST',worst_under)
 print('REPORT',OUTPUT)

if __name__=='__main__':main()
