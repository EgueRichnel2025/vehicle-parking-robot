#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Worst-case fit, backlash and selective-shim budget for four cap interlock tongues."""
from __future__ import annotations
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
GEOMETRY=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_interlock_study_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_axial_key_tongue_fit_tolerance_v1.json'
CSV=OUT/'compact_v2_external_axial_key_tongue_fit_tolerance_v1.csv'
FEATURE_TOLS=(0.005,0.01,0.0125,0.025,0.05,0.0625,0.075,0.1,0.125,0.15)
TARGET_GAP_SPREADS=(0.025,0.05,0.1)

def main():
 g=json.loads(GEOMETRY.read_text(encoding='utf-8'))['geometry_mm']
 # Full clearance between tongue and mortise; the relevant one-sided gap is half this.
 total_clearance={'X':g['nominal_clearance_each_side_mm']['x']*2,
  'Y':g['nominal_clearance_each_side_mm']['y']*2,
  'Z':g['nominal_clearance_each_side_mm']['z']*2}
 rows=[]
 for axis,total in total_clearance.items():
  one=total/2
  for tol in FEATURE_TOLS:
   # Each tongue and its mortise have independent location error ±tol.
   # Relative gap at one tongue can therefore move by ±2*tol.
   min_gap=one-2*tol;max_gap=one+2*tol;spread=4*tol
   rows.append({'axis':axis,'feature_location_tolerance_plus_minus_mm':tol,
    'nominal_total_clearance_mm':total,'nominal_one_sided_gap_mm':one,
    'worst_case_minimum_one_sided_gap_mm':min_gap,
    'worst_case_maximum_one_sided_gap_mm':max_gap,
    'worst_case_gap_spread_between_four_tongues_mm':spread,
    'interference_possible':min_gap<0,
    'all_four_can_be_clear_without_selective_fit':min_gap>=0,
    'maximum_selective_shim_thickness_to_remove_backlash_mm':max_gap,
    'meets_0p05mm_gap_spread_target':spread<=0.05+1e-12,
    'meets_0p10mm_gap_spread_target':spread<=0.10+1e-12})
 summaries={}
 for axis,total in total_clearance.items():
  one=total/2
  summaries[axis]={'nominal_total_clearance_mm':total,'nominal_one_sided_gap_mm':one,
   'maximum_feature_tolerance_for_no_interference_mm':one/2,
   'maximum_feature_tolerance_for_0p05mm_gap_spread_mm':0.05/4,
   'maximum_feature_tolerance_for_0p10mm_gap_spread_mm':0.10/4,
   'one_sided_gap_if_feature_tolerance_0p05mm_mm':[one-0.1,one+0.1],
   'one_sided_gap_if_feature_tolerance_0p10mm_mm':[one-0.2,one+0.2]}
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_tongue_fit_tolerance_v1',
  'status':'FOUR_TONGUE_FIT_AND_ENGAGEMENT_TOLERANCE_SENSITIVITY_ONLY',
  'source_geometry_report':str(GEOMETRY.relative_to(ROOT)),
  'nominal_geometry':{'total_clearance_mm':total_clearance,
    'tongue_size_mm':g['tongue_size'],'mortise_size_mm':g['mortise_size'],
    'tongues_per_cheek':4,'total_tongues':8},
  'model':{'feature_location_tolerance':'Independent tongue and mortise location errors are each bounded by ±t per axis.',
    'relative_gap_variation':'The one-sided gap at one tongue is bounded by nominal_gap ±2t.',
    'four_tongue_gap_spread':'Worst-case spread across the four interfaces is 4t if their errors occur at opposite extremes.',
    'interference':'Negative minimum one-sided gap indicates possible geometric interference before assembly.',
    'shim':'Maximum selective shim thickness equals the largest possible one-sided gap and is a geometric fit-up budget, not a selected shim design.',
    'targets':'0.05 and 0.10 mm gap-spread targets are internal comparison bands only, not a standard or proof of equal load sharing.'},
  'feature_tolerance_sweep_mm':list(FEATURE_TOLS),'target_gap_spreads_mm':list(TARGET_GAP_SPREADS),
  'axis_summary':summaries,'rows':rows,'case_count':len(rows),
  'design_implications':{'no_interference_limits_by_axis_mm':{a:v['maximum_feature_tolerance_for_no_interference_mm'] for a,v in summaries.items()},
    'shared_feature_tolerance_for_no_interference_all_axes_mm':min(v['maximum_feature_tolerance_for_no_interference_mm'] for v in summaries.values()),
    'shared_feature_tolerance_for_0p05mm_gap_spread_all_axes_mm':0.0125,
    'shared_feature_tolerance_for_0p10mm_gap_spread_all_axes_mm':0.025,
    'selective_assembly_or_shimming_needed_for_tighter_gap_spread':True},
  'authorizations':{'manufacturing_tolerances_selected':False,'selective_fit_process_selected':False,
    'shim_geometry_selected':False,'simultaneous_four_tongue_contact_verified':False,
    'equal_load_sharing_verified':False,'structural_release':False,'manufacturing_release_authorized':False},
  'limitations':['Only independent location errors are modelled; size, flatness, angularity, burr, coating and thermal effects are omitted.',
    'The four interfaces are treated independently; cap/cheek deformation and datum correlations are not modelled.',
    'A small geometric gap spread does not guarantee equal reaction without known joint stiffness and contact preload.',
    'Shim thickness is a fit-up allowance only; shim material, retention, contact pressure and fatigue are not checked.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'case_count':len(rows),'axis_summary':summaries,
  'design_implications':result['design_implications'],'sample_0p05mm_tolerance':[r for r in rows if r['feature_location_tolerance_plus_minus_mm']==0.05],
  'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
