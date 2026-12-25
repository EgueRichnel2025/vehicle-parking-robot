#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Worst-case dimensional sensitivity for the M5 internal crush-sleeve fit."""
from __future__ import annotations
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v1.json'
SECTION=ROOT/'cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1.json'
CSV=OUT/'compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1.csv'
FACE_TOLS=(0.05,0.1,0.2,0.3,0.5)
SLEEVE_LENGTH_TOLS=(0.05,0.1,0.2,0.3)
SIDE_FEATURE_TOLS=(0.05,0.1,0.2,0.3,0.5)

def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));section=json.loads(SECTION.read_text(encoding='utf-8'))
 g=build['geometry_mm'];ss=section['representative_section_summary']
 gap=g['inner_gap'];L=g['sleeve_length'];OD=g['outer_diameter'];ID=g['inner_diameter']
 cavity_half=54.0/2.0-ss['side_wall_thickness_mm_min_max'][1];row=15.0;web=ss['side_wall_thickness_mm_min_max'][1]
 face_rows=[]
 for ft in FACE_TOLS:
  for lt in SLEEVE_LENGTH_TOLS:
   gap_low=gap-2*ft;gap_high=gap+2*ft
   length_low=L-lt;length_high=L+lt
   max_interference=length_high-gap_low
   max_unbridged_gap=gap_high-length_low
   face_rows.append({'individual_inner_face_location_tolerance_mm':ft,'sleeve_length_tolerance_mm':lt,
     'proxy_gap_low_mm':gap_low,'proxy_gap_high_mm':gap_high,
     'sleeve_length_low_mm':length_low,'sleeve_length_high_mm':length_high,
     'worst_case_sleeve_proud_interference_mm':max_interference,
     'worst_case_sleeve_end_gap_mm':max_unbridged_gap,
     'both_contact_planes_guaranteed_without_selection_or_matching':False})
 side_rows=[]
 for tol in SIDE_FEATURE_TOLS:
  # Conservatively: outer width low, both inner webs high, row offset high, sleeve OD high.
  inner_half_low=(54.0-tol)/2.0-(web+tol)
  row_offset_high=row+tol
  od_high=OD+tol
  id_low=ID-tol;shank_high=5.0+tol
  side_clear=inner_half_low-row_offset_high-od_high/2.0
  bore_clear=(id_low-shank_high)/2.0
  side_rows.append({'bounded_tolerance_assumption_mm_per_feature':tol,
    'internal_half_width_min_mm':inner_half_low,'row_offset_max_mm':row_offset_high,
    'sleeve_outer_diameter_max_mm':od_high,'minimum_radial_side_web_clearance_mm':side_clear,
    'sleeve_bore_diameter_min_mm':id_low,'M5_shank_diameter_max_mm':shank_high,
    'minimum_radial_bore_clearance_mm':bore_clear,
    'side_web_clearance_nonnegative':side_clear>=0,'m5_shank_clearance_nonnegative':bore_clear>=0})
 result={'schema_version':'1.0','study':'compact_v2_distal_reeving_m5_crush_sleeve_tolerance_stack_v1',
  'status':'M5_CRUSH_SLEEVE_WORST_CASE_TOLERANCE_SENSITIVITY_ONLY',
  'source_build_report':str(BUILD.relative_to(ROOT)),'source_section_audit':str(SECTION.relative_to(ROOT)),
  'nominal_proxy_geometry':{'inner_gap_mm':gap,'sleeve_length_mm':L,'OD_mm':OD,'ID_mm':ID,
    'M5_shank_mm':5.0,'radial_side_web_clearance_mm':g['minimum_radial_clearance_to_inner_side_web_mm'],
    'radial_sleeve_id_clearance_mm':g['radial_clearance_between_sleeve_id_and_m5_shank_mm']},
  'model':{'axial_stack':'Worst case gap uses both inner-face location tolerances in the same opening/closing direction; sleeve length is bounded separately.',
    'side_stack':'Worst case uses smaller cavity width, thicker inner side webs, larger hole-row offset, larger sleeve OD.',
    'bore_stack':'Worst case uses smaller sleeve ID and larger M5 shank.',
    'interpretation':'Positive sleeve-proud interference can preload/distort skins; positive unbridged end gap means the sleeve may not engage both skins. Neither is a desired design condition without a controlled tolerance strategy.',
    'tolerance_axes':'Illustrative symmetric dimensional bands, not selected process capabilities or standards.'},
  'sweeps':{'individual_inner_face_location_tolerance_mm':list(FACE_TOLS),
    'sleeve_length_tolerance_mm':list(SLEEVE_LENGTH_TOLS),'side_feature_tolerance_mm':list(SIDE_FEATURE_TOLS)},
  'axial_stack_rows':face_rows,'radial_clearance_rows':side_rows,
  'summary':{'axial_case_count':len(face_rows),'side_case_count':len(side_rows),
    'nominally_exact_fit_is_not_tolerance_robust':True,
    'largest_side_feature_tolerance_with_nonnegative_side_and_bore_clearance_mm':max((r['bounded_tolerance_assumption_mm_per_feature'] for r in side_rows if r['side_web_clearance_nonnegative'] and r['m5_shank_clearance_nonnegative']),default=None),
    'no_axial_tolerance_combination_guarantees_both_contact_planes':True},
  'authorizations':{'manufacturing_tolerances_selected':False,'sleeve_length_tolerance_selected':False,
    'physical_cavity_dimensions_verified':False,'sleeve_fit_robustness_verified':False,
    'bolt_preload_selected':False,'structural_release':False,'manufacturing_release_authorized':False},
  'limitations':['All base dimensions come from the proxy mesh, not a physical drawing or metrology.',
    'Symmetric tolerance bands are sensitivity assumptions only.',
    'The study shows that exact nominal matching is not robust without a tolerance strategy, selective assembly or a compliant/adjustable interface.',
    'Contact pressure, elastic compliance, thermal effects, burrs, coating and surface flatness are not modeled.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 rows=[{'group':'axial',**r} for r in face_rows]+[{'group':'radial',**r} for r in side_rows]
 fields=sorted({k for r in rows for k in r})
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'axial_cases':len(face_rows),'radial_cases':len(side_rows),
  'max_side_tol_with_positive_clearance':result['summary']['largest_side_feature_tolerance_with_nonnegative_side_and_bore_clearance_mm'],
  'axial_examples':[face_rows[0],face_rows[-1]],'radial_rows':side_rows,'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
