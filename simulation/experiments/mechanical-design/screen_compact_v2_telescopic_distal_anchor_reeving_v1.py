#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen a distal-end 3:1 reeving alternative with all moving cable attachments exposed."""
from __future__ import annotations
import csv,json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
RESULTS=ROOT/'simulation/results'
OUTPUT=RESULTS/'compact_v2_telescopic_distal_anchor_reeving_v1.json'
SWEEP=RESULTS/'compact_v2_telescopic_distal_anchor_reeving_sweep_v1.csv'
STAGE1_STROKE=96.0;STAGE2_REL=192.0;STAGE2_ABS=288.0
STAGE_LENGTH=261.0;ROOT_LENGTH=149.0
ROOT_RETURN_SHEAVE=149.0
FIXED_EXTENSION_BLOCK=400.0
FIXED_RETRACTION_BLOCK=600.0
SHEAVE_D=10.0;ROPE_D=1.0

def build_report():
 rows=[]
 for x1 in range(97):
  x2=3.0*x1;p1=x1+STAGE_LENGTH;p2=x2+STAGE_LENGTH
  ext_stage2=p2-ROOT_RETURN_SHEAVE
  ext_root_to_fixed=FIXED_EXTENSION_BLOCK-ROOT_RETURN_SHEAVE
  ext_stage1=FIXED_EXTENSION_BLOCK-p1
  ret_stage2=FIXED_RETRACTION_BLOCK-p2
  ret_fixed_to_root=FIXED_RETRACTION_BLOCK-ROOT_RETURN_SHEAVE
  ret_stage1=p1-ROOT_RETURN_SHEAVE
  ext_length=ext_stage2+ext_root_to_fixed+3.0*ext_stage1
  ret_length=ret_stage2+ret_fixed_to_root+3.0*ret_stage1
  root_overlap=ROOT_LENGTH-x1
  interstage_overlap=STAGE_LENGTH-(x2-x1)
  rows.append({
   'stage1_mm':float(x1),'stage2_absolute_mm':x2,'stage2_relative_mm':x2-x1,
   'stage1_distal_attachment_x_mm':p1,'stage2_distal_attachment_x_mm':p2,
   'extension_stage2_to_root_span_mm':ext_stage2,
   'extension_root_to_fixed_block_span_mm':ext_root_to_fixed,
   'extension_stage1_three_strand_span_mm':ext_stage1,
   'retraction_stage2_to_fixed_block_span_mm':ret_stage2,
   'retraction_fixed_to_root_span_mm':ret_fixed_to_root,
   'retraction_stage1_three_strand_span_mm':ret_stage1,
   'extension_total_variable_cable_length_mm':ext_length,
   'retraction_total_variable_cable_length_mm':ret_length,
   'root_stage1_overlap_mm':root_overlap,'stage1_stage2_overlap_mm':interstage_overlap,
  })
 ext=[r['extension_total_variable_cable_length_mm'] for r in rows]
 ret=[r['retraction_total_variable_cable_length_mm'] for r in rows]
 min_ext_stage1=min(r['extension_stage1_three_strand_span_mm'] for r in rows)
 min_ret_stage2=min(r['retraction_stage2_to_fixed_block_span_mm'] for r in rows)
 min_root=min(r['root_stage1_overlap_mm'] for r in rows)
 min_inner=min(r['stage1_stage2_overlap_mm'] for r in rows)
 report={
  'schema_version':'1.0','study':'compact_v2_telescopic_distal_anchor_reeving_v1',
  'status':'DISTAL_MOVING_ATTACHMENTS_ACCESSIBLE_3_TO_1_KINEMATICS_PROVEN_FIXED_BLOCK_PACKAGE_OPEN_STUDY_ONLY',
  'motion':{'stage1_stroke_mm':STAGE1_STROKE,'stage2_relative_stroke_mm':STAGE2_REL,
   'stage2_absolute_stroke_mm':STAGE2_ABS,'constraint':'x2=3*x1','profile':'simultaneous Stage 1 and Stage 2 motion',
   'not_equivalent_to_previous_sequential_motion_profile':True},
  'route_geometry_mm':{
   'stage1_length':STAGE_LENGTH,'stage2_length':STAGE_LENGTH,'root_length':ROOT_LENGTH,
   'root_fixed_sheave':ROOT_RETURN_SHEAVE,'fixed_extension_multigroove_block':FIXED_EXTENSION_BLOCK,
   'fixed_retraction_multigroove_block':FIXED_RETRACTION_BLOCK,
   'stage1_moving_block_position':'x1+261mm (distal Stage-1 end)',
   'stage2_moving_anchor_position':'x2+261mm (distal Stage-2 end)',
  },
  'extension_path':{
   'route':['Stage-2 distal anchor at x2+261','root fixed sheave at149','fixed extension block at400',
            'three reeved strands between fixed block at400 and Stage-1 distal moving block at x1+261'],
   'equation_mm':'(x2+261-149) + (400-149) + 3*(400-(x1+261)) = x2 - 3*x1 + 780',
   'fixed_length_constraint':'x2=3*x1','total_variable_length_at_stow_mm':ext[0],
   'total_variable_length_at_full_extension_mm':ext[-1],
   'max_length_variation_mm':max(ext)-min(ext),
   'minimum_stage1_three_strand_span_mm':min_ext_stage1,
  },
  'retraction_path':{
   'route':['Stage-2 distal anchor at x2+261','fixed retraction block at600','root fixed block at149',
            'three reeved strands between root block at149 and Stage-1 distal moving block at x1+261'],
   'equation_mm':'(600-(x2+261)) + (600-149) + 3*((x1+261)-149) = 3*x1 - x2 + 1126',
   'fixed_length_constraint':'x2=3*x1','total_variable_length_at_stow_mm':ret[0],
   'total_variable_length_at_full_extension_mm':ret[-1],
   'max_length_variation_mm':max(ret)-min(ret),
   'minimum_stage2_to_fixed_retraction_block_span_mm':min_ret_stage2,
  },
  'distal_attachment_accessibility':{
   'stage1_distal_attachment_axial_interval_mm':[STAGE_LENGTH,STAGE_LENGTH+STAGE1_STROKE],
   'stage1_minimum_exposure_beyond_root_distal_face_mm':STAGE_LENGTH-ROOT_LENGTH,
   'stage2_distal_attachment_axial_interval_mm':[STAGE_LENGTH,STAGE_LENGTH+STAGE2_ABS],
   'stage2_minimum_exposure_beyond_stage1_distal_mouth_mm':0.0,
   'stage2_distal_attachment_moves_outboard_of_stage1_distal_mouth_after_stroke_starts':True,
   'no_proximal_anchor_inside_root_or_stage1_channel_required':True,
   'three_strand_stage1_moving_block_and_stage2_anchor_can_mount_at_distal_ends_in_principle':True,
  },
  'fixed_support_reach':{
   'extension_fixed_block_x_mm':FIXED_EXTENSION_BLOCK,
   'extension_block_beyond_root_distal_face_mm':FIXED_EXTENSION_BLOCK-ROOT_LENGTH,
   'extension_block_beyond_fully_extended_stage1_tip_mm':FIXED_EXTENSION_BLOCK-(STAGE1_STROKE+STAGE_LENGTH),
   'retraction_fixed_block_x_mm':FIXED_RETRACTION_BLOCK,
   'retraction_block_beyond_root_distal_face_mm':FIXED_RETRACTION_BLOCK-ROOT_LENGTH,
   'retraction_block_beyond_fully_extended_stage2_tip_mm':FIXED_RETRACTION_BLOCK-(STAGE2_ABS+STAGE_LENGTH),
   'warning':'These stationary pulley blocks are far beyond the root beam; a chassis-fixed support structure and its full-vehicle clearance must be proven.',
  },
  'screen_results':{
   'samples':len(rows),'max_extension_length_variation_mm':max(ext)-min(ext),
   'max_retraction_length_variation_mm':max(ret)-min(ret),
   'minimum_root_stage1_overlap_mm':min_root,'minimum_stage1_stage2_overlap_mm':min_inner,
   'minimum_extension_stage1_span_mm':min_ext_stage1,'minimum_retraction_stage2_span_mm':min_ret_stage2,
   'all_variable_spans_positive':min_ext_stage1>0 and min_ret_stage2>0,
   'both_paths_impose_3_to_1_absolute_motion':max(ext)-min(ext)<1e-9 and max(ret)-min(ret)<1e-9,
  },
  'mechanical_force_ratio':{'stage1_reaction_per_stage2_cable_tension':3.0,
    'stage2_output_per_cable_tension':1.0,'stage1_actuator_load_implication':'root-side Stage-1 actuator must be sized against approximately 3*T reaction plus losses'},
  'required_next_checks':[
   'Model a three-groove fixed/moving reeving block at x400 and x600, with two Stage-1 sheaves and dead-end anchors at the Stage-1 distal end.',
   'Prove that the stationary fixed block supports can be mounted to the chassis while remaining fixed relative to the root frame; their 400/600 mm axial reach may be an integration blocker.',
   'Build a complete 3D rope centreline with wrap arcs, groove fleet angles, a separate return lane and rope crossover transfer.',
   'Run a full vehicle swept clearance screen for the stationary support booms, sheaves, cable runs and distal moving blocks.',
   'Prove anchor bracket access/fastening at the distal ends and evaluate Stage-1/Stage-2 distal block collision with tyre contact pad and stop locks.',
   'Size rope tension, sheave bearings, cable fatigue, anchors and root-side Stage-1 actuator from the real load envelope.',
  ],
  'authorizations':{'cable_architecture_selected':False,'fixed_chassis_pulley_support_designed':False,
    'wire_rope_selected':False,'sheaves_and_reeving_blocks_selected':False,'distal_anchors_designed':False,
    'stage1_actuator_selected':False,'full_vehicle_clearance_validated':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':[
   'This is a one-dimensional length-derivative proof, not a full continuous cable topology or CAD scene.',
   'Three parallel strands are treated as a reeved block; the actual single-rope routing, groove count, rope crossover and end terminations are not drawn.',
   'The fixed blocks at400 and600mm are stationary support candidates, not existing chassis attachment points.',
   'No full vehicle clearance, motor, cable force, fatigue, sheave bearing, structural, FEA or manufacturing assessment is included.',
  ],
  'outputs':{'report':str(OUTPUT.relative_to(ROOT)),'sweep':str(SWEEP.relative_to(ROOT))},
 }
 return report,rows

def main():
 report,rows=build_report();OUTPUT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with SWEEP.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print('STATUS',report['status']);print('SCREEN',report['screen_results']);print('ACCESS',report['distal_attachment_accessibility']);print('FIXED_SUPPORT_REACH',report['fixed_support_reach'])
 print('REPORT',OUTPUT,'SWEEP',SWEEP)
if __name__=='__main__':main()
