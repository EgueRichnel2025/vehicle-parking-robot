#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Screen selective shim increments and residual play for four cap-tongue interfaces."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
TOL=ROOT/'simulation/results/compact_v2_external_axial_key_tongue_fit_tolerance_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_axial_key_selective_shim_stack_v1.json'
CSV=OUT/'compact_v2_external_axial_key_selective_shim_stack_v1.csv'
FEATURE_TOLS=(0.025,0.05,0.075,0.1)
SHIM_STEPS=(0.0125,0.025,0.05,0.075,0.1,0.125,0.2)
MEASURE_UNCERTAINTIES=(0.0,0.005,0.01,0.025)
TARGET_RESIDUAL=0.05

def evaluate(axis,gap_nominal,tol,step,uncertainty):
 gap_min=gap_nominal-2*tol;gap_max=gap_nominal+2*tol
 interference=gap_min<0
 # The measurement may overstate the true gap by u; subtract another u for a
 # conservative lower bound before rounding the shim stack down to the next increment.
 conservative_gap_upper_for_stack=max(0.0,gap_max-2*uncertainty)
 max_stack=math.floor((conservative_gap_upper_for_stack+1e-12)/step)*step
 # Over a continuous gap interval, downward-rounding residue can approach the
 # full shim increment just before the next multiple (not merely the endpoint remainder).
 max_quantization_residual=step
 # With ±u measurement error, actual gap minus the safely selected shim can
 # exceed the nominal quantization residue by up to another 2u.
 worst_residual=max_quantization_residual+2*uncertainty
 return {'axis':axis,'nominal_one_sided_gap_mm':gap_nominal,
  'feature_location_tolerance_plus_minus_mm':tol,'measured_gap_min_mm':gap_min,
  'measured_gap_max_mm':gap_max,'interference_possible_before_shim':interference,
  'shim_increment_mm':step,'measurement_uncertainty_plus_minus_mm':uncertainty,
  'maximum_selective_shim_stack_mm':max_stack,
  'maximum_foil_count_at_max_stack':int(round(max_stack/step)),
  'maximum_quantization_residual_upper_bound_mm':max_quantization_residual,
  'conservative_gap_lower_bound_for_shim_mm':conservative_gap_upper_for_stack,
  'conservative_residual_backlash_mm':worst_residual,
  'meets_0p05mm_residual_target':(not interference) and worst_residual<=TARGET_RESIDUAL+1e-12,
  'requires_rework_or_rejection_for_interference':interference}

def main():
 tol=json.loads(TOL.read_text(encoding='utf-8'))
 rows=[]
 nominal={'X':0.2,'Y':0.2,'Z':0.125}
 for axis,gap in nominal.items():
  for feature in FEATURE_TOLS:
   for step in SHIM_STEPS:
    for uncertainty in MEASURE_UNCERTAINTIES:
     rows.append(evaluate(axis,gap,feature,step,uncertainty))
 groups={}
 for feature in FEATURE_TOLS:
  for step in SHIM_STEPS:
   for uncertainty in MEASURE_UNCERTAINTIES:
    subset=[r for r in rows if r['feature_location_tolerance_plus_minus_mm']==feature and r['shim_increment_mm']==step and r['measurement_uncertainty_plus_minus_mm']==uncertainty]
    key=f't{feature:g}_s{step:g}_u{uncertainty:g}'
    groups[key]={'feature_location_tolerance_plus_minus_mm':feature,'shim_increment_mm':step,
      'measurement_uncertainty_plus_minus_mm':uncertainty,
      'all_axes_fit_without_interference':all(not r['interference_possible_before_shim'] for r in subset),
      'all_axes_meet_0p05mm_residual_target':all(r['meets_0p05mm_residual_target'] for r in subset),
      'maximum_stack_by_axis_mm':{r['axis']:r['maximum_selective_shim_stack_mm'] for r in subset},
      'maximum_residual_by_axis_mm':{r['axis']:r['conservative_residual_backlash_mm'] for r in subset}}
 candidates=[v for v in groups.values() if v['all_axes_fit_without_interference'] and v['all_axes_meet_0p05mm_residual_target']]
 result={'schema_version':'1.0','study':'compact_v2_external_axial_key_selective_shim_stack_v1',
  'status':'SELECTIVE_SHIM_INCREMENT_AND_MEASUREMENT_SENSITIVITY_ONLY',
  'source_tolerance_report':str(TOL.relative_to(ROOT)),
  'model':{'shim_application':'Each tongue/mortise face gap is measured independently and receives a one-sided shim stack that is rounded down to the next available increment.',
    'no_interference_rule':'Negative worst-case gap before shimming cannot be repaired with a positive shim; the interface needs rework or rejection.',
    'residual_backlash':'Remaining geometric gap after downward shim rounding, plus twice the measurement uncertainty.',
    'measurement_uncertainty':'Independent ±u uncertainty on the measured interface gap.',
    'target':'Maximum conservative residual backlash of 0.05 mm on all three axes. This is an internal screening target, not a standard or proof of equal loading.',
    'limitations':'The model does not predict actual contact pressure, shim compressibility, retention, preload or fatigue.'},
  'sweeps':{'feature_location_tolerance_plus_minus_mm':list(FEATURE_TOLS),
    'shim_increment_mm':list(SHIM_STEPS),'measurement_uncertainty_plus_minus_mm':list(MEASURE_UNCERTAINTIES),
    'axes':list(nominal),'rows':len(rows)},
  'candidate_configurations_meeting_all_axis_target':candidates,
  'groups':list(groups.values()),'rows':rows,'case_count':len(rows),
  'summary':{'configurations_screened':len(groups),'configurations_meeting_target':len(candidates),
    'maximum_feature_tolerance_without_interference_for_all_axes_mm':0.0625,
    'recommended_screening_candidate':{'feature_location_tolerance_plus_minus_mm':0.05,
      'shim_increment_mm':0.025,'measurement_uncertainty_plus_minus_mm':0.005,
      'reason':'A ±0.05 mm feature-location band avoids geometric interference in the current proxy. 0.025 mm shim increments with ±0.005 mm measurement uncertainty keep the conservative residual backlash at or below 0.035 mm on all axes.'},
    'caution':'This is a fit-up candidate for prototyping and metrology planning only, not a released tolerance or shim schedule.'},
  'authorizations':{'physical_gap_measurement_process_selected':False,'shim_material_selected':False,
    'shim_retention_selected':False,'manufacturing_tolerances_released':False,
    'all_tongues_simultaneous_load_share_verified':False,'contact_pressure_verified':False,
    'structural_release':False,'loaded_motion_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['The dimensional base is a Blender proxy and not measured hardware.',
    'The assumed shim stock increments and measurement uncertainties are sensitivity axes, not selected commercial stock or inspection capabilities.',
    'Shims are represented as ideal rigid thickness increments; their compression, embedment, creep, fretting, retention and surface flatness are not modelled.',
    'The method fills geometric clearance but does not establish a preload or guarantee simultaneous four-tongue contact under deformation.',
    'Any negative fit gap requires rework/rejection; no force-fit or elastic interference is credited.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'cases':len(rows),'configurations':len(groups),
  'meeting_target':len(candidates),'recommended':result['summary']['recommended_screening_candidate'],
  'sample_candidate':next((x for x in groups.values() if x['feature_location_tolerance_plus_minus_mm']==0.05 and x['shim_increment_mm']==0.025 and x['measurement_uncertainty_plus_minus_mm']==0.005),None),
  'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
