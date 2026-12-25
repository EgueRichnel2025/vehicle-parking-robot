#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sweep cap mortise Y offset and M6 headwell diameter for residual cap land."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
HEAD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_m6_head_seat_clearance_v1.json'
KEY=ROOT/'cad/reports/robot/compact_v2_external_axial_key_study_v2.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_axial_key_mortise_counterbore_separation_v1.json'
CSV=OUT/'compact_v2_external_axial_key_mortise_counterbore_separation_v1.csv'
Y_CENTRES=(29.0,29.25,29.5,29.75,30.0,30.25,30.5)
BORES=(11.5,11.75,12.0,12.25,12.5,13.0)
REQUIRED_LAND=0.5;CHEEK_Y=(28.0,36.0);TONGUE_Y_SIZE=2.0
SLOT_X_SIZE=4.4;SLOT_Y_SIZE=2.4;SLOT_X=(118.0,124.0)
BOLT_X=(112.0,130.0);BOLT_Y=(36.0,)
HEAD_ACROSS_CORNERS=11.54

def calc(yc,d):
 best=None
 for side in (-1,1):
  for sx in SLOT_X:
   for bx in BOLT_X:
    dy=abs(abs(36.0)-abs(yc))-SLOT_Y_SIZE/2
    dx=abs(bx-sx)-SLOT_X_SIZE/2
    dx=max(dx,0.0);dy=max(dy,0.0)
    dist=math.hypot(dx,dy);land=dist-d/2
    rec={'side':'positive' if side>0 else 'negative','slot_x_mm':sx,'bolt_x_mm':bx,
      'rectangle_to_bolt_x_gap_mm':dx,'rectangle_to_bolt_y_gap_mm':dy,
      'nearest_xy_distance_mm':dist,'counterbore_radius_mm':d/2,'minimum_material_land_mm':land}
    if best is None or land<best['minimum_material_land_mm']:best=rec
 inner_lig=abs(yc)-TONGUE_Y_SIZE/2-CHEEK_Y[0]
 outer_lig=CHEEK_Y[1]-(abs(yc)+TONGUE_Y_SIZE/2)
 radial_head_clear=(d-HEAD_ACROSS_CORNERS)/2
 z_overlap=10.75-9.5
 return {'tongue_mortise_centre_abs_y_mm':yc,'counterbore_diameter_mm':d,
  'minimum_land_between_headwell_and_mortise_mm':best['minimum_material_land_mm'],
  'nearest_pair':best,'minimum_cheek_edge_ligament_at_tongue_mm':min(inner_lig,outer_lig),
  'inboard_cheek_ligament_mm':inner_lig,'outboard_cheek_ligament_mm':outer_lig,
  'head_clearance_if_11p54_across_corners_radial_mm':radial_head_clear,
  'head_envelope_fit_without_interference':radial_head_clear>=0,
  'vertical_overlap_between_headwell_and_top_mortise_mm':z_overlap,
  'meets_0p5mm_land_target':best['minimum_material_land_mm']>=REQUIRED_LAND,
  'meets_0p5mm_cheek_ligament_target':min(inner_lig,outer_lig)>=0.5,
  'overall_geometric_candidate':best['minimum_material_land_mm']>=REQUIRED_LAND and min(inner_lig,outer_lig)>=0.5 and radial_head_clear>=0}

def main():
 rows=[calc(y,d) for y in Y_CENTRES for d in BORES]
 candidates=[r for r in rows if r['overall_geometric_candidate']]
 chosen=next(r for r in candidates if r['tongue_mortise_centre_abs_y_mm']==29.5 and r['counterbore_diameter_mm']==12.0)
 current=next(r for r in rows if r['tongue_mortise_centre_abs_y_mm']==30.5 and r['counterbore_diameter_mm']==11.5)
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_mortise_counterbore_separation_v1',
  'status':'MORTISE_TO_M6_HEADWELL_LAND_AND_HEAD_CLEARANCE_SWEEP_ONLY',
  'source_head_audit':str(HEAD.relative_to(ROOT)),'source_key_geometry':str(KEY.relative_to(ROOT)),
  'geometry':{'top_mortise_x_centres_mm':list(SLOT_X),'M6_x_centres_mm':list(BOLT_X),
    'M6_y_abs_mm':36.0,'top_mortise_size_xy_mm':[SLOT_X_SIZE,SLOT_Y_SIZE],
    'tongue_y_width_mm':TONGUE_Y_SIZE,'cheek_y_bounds_abs_mm':list(CHEEK_Y),
    'source_head_across_corners_mm':HEAD_ACROSS_CORNERS,
    'required_material_land_mm':REQUIRED_LAND,'required_cheek_edge_ligament_mm':0.5,
    'headwell_mortise_vertical_overlap_mm':1.25},
  'model':{'planar_clearance':'Distance from nearest corner of the mortise rectangle to each M6 headwell centre, minus the circular headwell radius.',
    'positive_land':'A positive value is the nominal residual web between the projected openings; negative means projected overlap.',
    'head_fit':'Radial clearance is evaluated against the separate 11.54 mm source across-corners metadata, not the simplified Ø11 mm mesh.',
    'scope':'Planar geometry screen only; no local stress, cap bending, contact, socket access or manufacturing tolerance.'},
  'sweeps':{'tongue_mortise_abs_y_centres_mm':list(Y_CENTRES),'headwell_diameters_mm':list(BORES)},
  'current_v2_geometry':current,'candidate_y29p5_d12':chosen,
  'candidates':candidates,'rows':rows,'case_count':len(rows),
  'summary':{'candidate_count_meeting_both_land_and_head_fit':len(candidates),
    'current_v2_projected_land_mm':current['minimum_land_between_headwell_and_mortise_mm'],
    'current_v2_has_projected_opening_overlap':current['minimum_land_between_headwell_and_mortise_mm']<0,
    'candidate_projected_land_mm':chosen['minimum_land_between_headwell_and_mortise_mm'],
    'candidate_head_clearance_radial_mm':chosen['head_clearance_if_11p54_across_corners_radial_mm'],
    'candidate_cheek_inboard_ligament_mm':chosen['inboard_cheek_ligament_mm'],
    'candidate_selection_basis':'Move mortise centre 1 mm inward to abs(Y)=29.5 mm, enlarge headwell to Ø12.0 mm, retain at least 0.5 mm projected land to the counterbore and 0.5 mm cheek edge ligament.'},
  'authorizations':{'mortise_y_shift_selected_for_cad':False,'headwell_diameter_selected':False,
    'physical_head_envelope_verified':False,'cap_land_strength_verified':False,
    'tongue_cheek_root_strength_verified':False,'socket_access_verified':False,
    'structural_release':False,'loaded_motion_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['The 11.54 mm across-corners metadata may describe a head type different from the simplified cylindrical Ø11mm mesh.',
    'The planar distance is a minimum nominal web estimate; rounded pocket corners and actual 3D surface transitions are not represented.',
    'The top counterbore and mortise intersect in Z by 1.25 mm, so their projected land is relevant to the remaining wall continuity.',
    'No positional tolerance, head tolerance, tool access, cap bending, tear-out, local bearing or fatigue is analysed.',
    'The proposed Y offset and Ø12mm headwell are geometric candidates only, not selected or validated physical dimensions.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 flat=[]
 for r in rows:flat.append({k:v for k,v in r.items() if k!='nearest_pair'})
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(flat[0]));w.writeheader();w.writerows(flat)
 print(json.dumps({'status':result['status'],'rows':len(rows),'current_v2':current,
  'candidate_y29p5_d12':chosen,'candidate_count':len(candidates),'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
