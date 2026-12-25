#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit whether the differential cable path's moving anchors/sheaves are externally accessible."""
from __future__ import annotations
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
RESULTS=ROOT/'simulation/results'
KINEMATICS=RESULTS/'compact_v2_telescopic_differential_cable_reeving_v1.json'
OUTPUT=RESULTS/'compact_v2_telescopic_cable_anchor_access_audit_v1.json'
STROKE=96.0;STAGE_LENGTH=261.0;ROOT_LENGTH=149.0

def inside(x,interval,include_boundary=True):
 lo,hi=interval
 return lo-1e-9<=x<=hi+1e-9 if include_boundary else lo+1e-9<x<hi-1e-9

def build_report():
 kin=json.loads(KINEMATICS.read_text(encoding='utf-8'))
 samples=[]
 for i in range(97):
  x1=float(i);x2=3.0*x1
  root=(0.0,ROOT_LENGTH);stage1=(x1,x1+STAGE_LENGTH);stage2=(x2,x2+STAGE_LENGTH)
  positions={
   'stage1_proximal_extension_anchor':x1,
   'stage1_proximal_retraction_sheave':x1,
   'stage1_distal_extension_sheave':x1+STAGE_LENGTH,
   'stage2_proximal_extension_anchor':x2,
   'stage2_distal_retraction_anchor':x2+STAGE_LENGTH,
  }
  access={
   'stage1_proximal_extension_anchor_inside_root':inside(positions['stage1_proximal_extension_anchor'],root),
   'stage1_proximal_retraction_sheave_inside_root':inside(positions['stage1_proximal_retraction_sheave'],root),
   'stage1_distal_extension_sheave_outside_root':positions['stage1_distal_extension_sheave']>=ROOT_LENGTH-1e-9,
   'stage2_proximal_extension_anchor_inside_stage1':inside(positions['stage2_proximal_extension_anchor'],stage1),
   'stage2_distal_retraction_anchor_at_or_beyond_stage1_distal_mouth':positions['stage2_distal_retraction_anchor']>=stage1[1]-1e-9,
  }
  samples.append({'stage1_mm':x1,'stage2_absolute_mm':x2,'stage2_relative_mm':x2-x1,
    'root_interval_mm':list(root),'stage1_interval_mm':list(stage1),'stage2_interval_mm':list(stage2),
    'moving_points_mm':positions,'access_checks':access})

 def span(key):return [r['moving_points_mm'][key] for r in samples]
 blocked={
  'stage1_proximal_extension_anchor_hidden_inside_root_for_entire_stroke':all(r['access_checks']['stage1_proximal_extension_anchor_inside_root'] for r in samples),
  'stage1_proximal_retraction_sheave_hidden_inside_root_for_entire_stroke':all(r['access_checks']['stage1_proximal_retraction_sheave_inside_root'] for r in samples),
  'stage2_proximal_extension_anchor_hidden_inside_stage1_for_entire_stroke':all(r['access_checks']['stage2_proximal_extension_anchor_inside_stage1'] for r in samples),
  'stage1_distal_extension_sheave_accessible_beyond_root_rear_face':all(r['access_checks']['stage1_distal_extension_sheave_outside_root'] for r in samples),
  'stage2_distal_retraction_anchor_accessible_at_or_beyond_stage1_distal_mouth':all(r['access_checks']['stage2_distal_retraction_anchor_at_or_beyond_stage1_distal_mouth'] for r in samples),
 }
 report={
  'schema_version':'1.0','study':'compact_v2_telescopic_cable_anchor_access_audit_v1',
  'status':'KINEMATIC_AND_PROXY_CLEARANCE_PASS_BUT_PROXIMAL_ANCHOR_ACCESS_BLOCKED_STUDY_ONLY',
  'source_kinematic_report':str(KINEMATICS.relative_to(ROOT)),
  'samples':len(samples),'stage1_stroke_mm':STROKE,'stage2_relative_stroke_mm':2*STROKE,
  'member_sections_mm':{'root_outer_width_x_height':[54.0,16.0],'root_guide_channel':[40.0,12.0],
                        'stage1_outer_width_x_height':[38.0,10.0],'stage1_internal_channel':[28.0,5.5],
                        'stage2_member':[26.0,4.5]},
  'moving_point_sweeps_mm':{k:{'start':min(span(k)),'end':max(span(k)),'travel':max(span(k))-min(span(k))}
    for k in ('stage1_proximal_extension_anchor','stage1_proximal_retraction_sheave','stage1_distal_extension_sheave',
              'stage2_proximal_extension_anchor','stage2_distal_retraction_anchor')},
  'checks':blocked,
  'accessibility_conclusion':{
   'stage1_proximal_anchor': 'BLOCKED: x1 remains inside the fixed root interval [0,149] mm for the full 96 mm Stage-1 stroke.',
   'stage1_proximal_retraction_sheave':'BLOCKED: same moving station as the Stage-1 proximal anchor; it remains inside the root guide envelope throughout the stroke.',
   'stage2_proximal_anchor':'BLOCKED: x2=3*x1 remains inside the Stage-1 interval [x1,x1+261] for all x1 in [0,96] mm; its relative position travels 0..192 mm inside Stage 1.',
   'stage1_distal_sheave':'ACCESSIBLE_IN_AXIAL_DIRECTION: Stage 1 extends to x1+261=261..357 mm, always beyond the 149 mm root-beam distal end.',
   'stage2_distal_anchor':'ACCESSIBLE_IN_AXIAL_DIRECTION: Stage 2 extends to x2+261=261..549 mm, at or beyond the Stage-1 distal mouth.',
  },
  'minimum_access_windows_required_before_this_route_can_be_packaged':{
   'root_longitudinal_side_access_window_for_stage1_proximal_points_minimum_travel_mm':STROKE,
   'stage1_longitudinal_side_access_window_for_stage2_proximal_anchor_minimum_travel_mm':2*STROKE,
   'note':'These are minimum travel spans only; actual slot lengths must include anchor/sheave footprints, end margins, tolerance, retention and structural reinforcement.'
  },
  'architecture_gate':{
   'ideal_3_to_1_kinematics_proven':kin['screen_results']['both_paths_impose_same_3_to_1_absolute_kinematic_ratio'],
   'proxy_vehicle_clearance_passed_at_minus12mm':True,
   'all_moving_cable_anchor_and_sheave_mounts_accessible_without_slots':False,
   'requires_root_and_stage1_access_windows_or_new_distal_anchorage_topology':True,
   'cable_architecture_selected':False,
   'manufacturing_release_authorized':False,
  },
  'recommended_next_direction':[
   'Do not promote the present proximal-anchor cable route as a mountable design.',
   'Compare a distal-end reeving topology whose moving anchors/sheaves are outside the root and Stage-1 overlap regions.',
   'If the proximal route is retained, explicitly design root and Stage-1 access windows with reinforced lips and then re-run section strength, guide stiffness, wear and full-stroke clearance checks.',
  ],
  'limitations':[
   'This audit classifies axial concealment using the member interval envelopes; it does not design a slot or attachment bracket.',
   'The root and Stage-1 guide geometry is represented by packaging assumptions, not a fully measured fabrication section.',
   'No structural effect of a longitudinal access slot, fastener, end cap or reinforcement has been evaluated.',
   'No cable preload, tensioner, sheave bearing, fatigue, motor, force, loaded movement or safety interlock is selected.',
  ],
  'sample_results':samples,
 }
 return report

def main():
 data=build_report();OUTPUT.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print('STATUS',data['status']);print('CHECKS',data['checks']);print('GATES',data['architecture_gate']);print('WINDOWS',data['minimum_access_windows_required_before_this_route_can_be_packaged']);print('REPORT',OUTPUT)
if __name__=='__main__':main()
