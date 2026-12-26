#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Worst-case tolerance budget for V3 mortise/headwell land and cheek ligament."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
LAND=ROOT/'cad/reports/robot/compact_v2_external_axial_key_v3_mortise_headwell_boolean_land_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_axial_key_v3_land_tolerance_v1.json'
CSV=OUT/'compact_v2_external_axial_key_v3_land_tolerance_v1.csv'
POSITION_TOLS=(0.005,0.01,0.0125,0.025,0.05,0.075,0.1)
SIZE_TOLS=(0.0,0.01,0.02,0.025,0.05)
HEAD_SIZE_TOLS=(0.0,0.01,0.02,0.025,0.05)

def evaluate(p,s,h):
 land0=0.5215028942721478
 # Independent slot/headwell XY centre-position errors ±p each -> relative offset vector up to 2p per axis.
 relative_position_loss=2.0*math.sqrt(2.0)*p
 # Slot width/height can each grow by s; circle diameter can grow by h.
 feature_size_loss=s/2.0+h/2.0
 land=land0-relative_position_loss-feature_size_loss
 # Inboard cheek ligament is 0.5 mm nominal. Cheek edge and tongue centre each ±p;
 # tongue Y width may grow by s.
 cheek=0.5-2.0*p-s/2.0
 # Radial headwell clearance to the source 11.54 mm across-corners head metadata is 0.23mm nominal.
 head_clear=0.23-s/2.0-h/2.0
 return {'independent_xy_position_tolerance_plus_minus_mm':p,
  'mortise_linear_size_tolerance_plus_minus_mm':s,
  'headwell_diameter_tolerance_plus_minus_mm':h,
  'nominal_planar_land_mm':land0,'relative_xy_position_loss_mm':relative_position_loss,
  'feature_size_land_loss_mm':feature_size_loss,'worst_case_residual_land_mm':land,
  'nominal_inboard_cheek_ligament_mm':0.5,'worst_case_inboard_cheek_ligament_mm':cheek,
  'nominal_radial_head_clearance_to_11p54_metadata_mm':0.23,
  'worst_case_radial_head_clearance_mm':head_clear,
  'mortise_headwell_overlap_possible':land<0,
  'cheek_ligament_below_0p5mm':cheek<0.5,
  'headwell_head_interference_possible':head_clear<0,
  'all_three_geometric_margins_nonnegative':land>=0 and cheek>=0 and head_clear>=0,
  'land_at_least_0p25mm':land>=0.25,
  'land_at_least_0p5mm':land>=0.5}

def main():
 src=json.loads(LAND.read_text(encoding='utf-8'))
 rows=[evaluate(p,s,h) for p in POSITION_TOLS for s in SIZE_TOLS for h in HEAD_SIZE_TOLS]
 candidates=[r for r in rows if r['all_three_geometric_margins_nonnegative'] and r['land_at_least_0p25mm']]
 selected=next(r for r in rows if r['independent_xy_position_tolerance_plus_minus_mm']==0.01 and r['mortise_linear_size_tolerance_plus_minus_mm']==0.01 and r['headwell_diameter_tolerance_plus_minus_mm']==0.01)
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_v3_land_tolerance_v1',
  'status':'V3_MORTISE_HEADWELL_LAND_AND_HEAD_FIT_TOLERANCE_SCREEN_ONLY',
  'source_exact_boolean_land_audit':str(LAND.relative_to(ROOT)),
  'nominal_geometry':{'planar_land_mm':src['summary']['minimum_planar_land_mm'],
    'inboard_cheek_ligament_mm':0.5,'radial_clearance_to_11p54_head_metadata_mm':0.23,
    'mortise_y_abs_mm':29.5,'headwell_diameter_mm':12.0},
  'model':{'land_position_loss':'Relative XY centre position can vary by up to 2p in each orthogonal direction, giving a worst-case Euclidean loss of 2√2·p.',
    'land_size_loss':'Mortise width growth and headwell diameter growth reduce the projected land by s/2 + h/2.',
    'cheek_ligament':'The cheek inner face and tongue location each have ±p error; tongue width can grow by s, reducing the nominal inboard ligament by 2p + s/2.',
    'head_clearance':'Radial clearance reduces by half the headwell diameter tolerance plus half the maximum head-envelope growth.',
    'scope':'Independent worst-case tolerance envelopes. No RSS/statistical stack or material strength is inferred.'},
  'sweeps':{'position_tolerance_mm':list(POSITION_TOLS),'mortise_size_tolerance_mm':list(SIZE_TOLS),
    'headwell_diameter_tolerance_mm':list(HEAD_SIZE_TOLS),'case_count':len(rows)},
  'selected_example_p001':selected,'candidate_count_with_nonnegative_margins_and_0p25mm_land':len(candidates),
  'recommended_screening_limit':{'position_tolerance_plus_minus_mm':0.01,
    'mortise_size_tolerance_plus_minus_mm':0.01,'headwell_diameter_tolerance_plus_minus_mm':0.01,
    'minimum_land_mm':selected['worst_case_residual_land_mm'],
    'minimum_cheek_ligament_mm':selected['worst_case_inboard_cheek_ligament_mm'],
    'minimum_head_radial_clearance_mm':selected['worst_case_radial_head_clearance_mm'],
    'reason':'A ±0.01 mm illustrative tolerance on each position/size axis retains positive margins and over 0.25 mm worst-case residual land.'},
  'rows':rows,'case_count':len(rows),
  'authorizations':{'position_tolerance_selected_for_manufacture':False,'feature_size_tolerance_selected':False,
    'physical_head_envelope_verified':False,'cap_mortise_wall_strength_verified':False,
    'cheek_edge_ligament_strength_verified':False,'structural_release':False,
    'loaded_motion_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['The nominal land comes from exact Boolean cutters applied to proxy geometry; physical tool radii and cutter compensation are not included.',
    'Independent worst-case deviations are deliberately conservative and do not account for common datums/correlated machining.',
    'The 11.54 mm head envelope is unverified metadata, not a selected fastener drawing.',
    'No cap bending, local bearing, tear-out, fatigue, burr, coating, temperature or actual inspection capability is considered.',
    'The suggested ±0.01 mm values are sensitivity candidates, not a realistic released process specification without prototype metrology.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'case_count':len(rows),'candidate_count':len(candidates),
  'selected_example':selected,'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
