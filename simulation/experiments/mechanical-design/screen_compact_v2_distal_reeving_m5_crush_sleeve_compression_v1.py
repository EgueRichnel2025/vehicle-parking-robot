#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""OD packaging and axial-compression demand screen for M5 crush sleeves.

Loads/material strengths are sensitivity axes, not selected preload or material.
"""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_study_v1.json'
SECTION=ROOT/'cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_distal_reeving_m5_crush_sleeve_compression_v1.json'
CSV=OUT/'compact_v2_distal_reeving_m5_crush_sleeve_compression_v1.csv'
ID=5.5;M5=5.0;CAVITY_W=54.0;WEB_THICKNESS_WORST=6.912;ROW_OFFSET=15.0
ODS=(6.0,7.0,8.0,9.0,10.0,11.0)
LOADS=(250.0,500.0,1000.0,2000.0,3000.0,5000.0,8000.0)
SFS=(1.5,2.0,3.0)

def geometry(od):
 half=(CAVITY_W-2*WEB_THICKNESS_WORST)/2
 return {'outer_diameter_mm':od,'inner_diameter_mm':ID,'radial_wall_mm':(od-ID)/2,
  'annular_area_mm2':math.pi/4*(od*od-ID*ID),
  'minimum_radial_clearance_to_inner_web_mm':half-ROW_OFFSET-od/2,
  'radial_clearance_to_5mm_m5_shank_mm':(ID-M5)/2,
  'length_to_od_ratio':12.064/od,
  'fits_proxy_with_nonnegative_clearance':half-ROW_OFFSET-od/2>=0,
  'fits_with_0p5mm_minimum_clearance':half-ROW_OFFSET-od/2>=0.5}

def main():
 build=json.loads(BUILD.read_text(encoding='utf-8'));section=json.loads(SECTION.read_text(encoding='utf-8'))
 rows=[]
 for od in ODS:
  g=geometry(od)
  for load in LOADS:
   stress=load/g['annular_area_mm2']
   for sf in SFS:
    rows.append({**g,'hypothetical_axial_compression_per_sleeve_n':load,
      'nominal_compressive_stress_mpa':stress,'screening_factor':sf,
      'required_compressive_strength_mpa':stress*sf})
 selected=geometry(8.0)
 selected_rows=[r for r in rows if r['outer_diameter_mm']==8.0]
 high=next(r for r in selected_rows if r['hypothetical_axial_compression_per_sleeve_n']==5000 and r['screening_factor']==2)
 summary={'candidate_od_comparison':[geometry(od) for od in ODS],
  'od8_stress_mpa_by_load':{str(load):load/selected['annular_area_mm2'] for load in LOADS},
  'od8_required_compressive_strength_mpa_sf2':{str(load):load/selected['annular_area_mm2']*2 for load in LOADS},
  'od8_5kn_sf2_case':high}
 result={'schema_version':'1.0','study':'compact_v2_distal_reeving_m5_crush_sleeve_compression_v1',
  'status':'CRUSH_SLEEVE_FIT_AND_AXIAL_COMPRESSION_DEMAND_SENSITIVITY_ONLY',
  'source_build_report':str(BUILD.relative_to(ROOT)),'source_section_audit':str(SECTION.relative_to(ROOT)),
  'proxy_geometry':{'inner_cavity_width_mm':CAVITY_W-2*WEB_THICKNESS_WORST,
    'half_cavity_width_mm':(CAVITY_W-2*WEB_THICKNESS_WORST)/2,'m5_row_offset_mm':ROW_OFFSET,
    'inner_gap_length_mm':12.064,'m5_shank_mm':M5,'m5_clearance_hole_mm':5.5},
  'model':{'annular_compression_area':'π/4 × (OD² − ID²)',
    'nominal_compressive_stress':'F_axial / annular_area',
    'required_compressive_strength':'nominal stress × sensitivity factor',
    'fit_clearance':'half cavity width − row offset − OD/2 using the maximum side-web thickness observed in the proxy audit.',
    'compression_loads':'Illustrative per-sleeve axial compression loads only. They are not derived bolt preload or the transverse cable-reaction demands.',
    'not_included':['local end-face contact pressure nonuniformity','sleeve eccentricity and bending','skin indentation and local bending','material yield/creep/fatigue','thread/preload/torque derivation','manufacturing tolerance stack']},
  'sweeps':{'outer_diameter_mm':list(ODS),'inner_diameter_mm':ID,'axial_compression_per_sleeve_n':list(LOADS),'screening_factors':list(SFS)},
  'selected_packaging_candidate':{'outer_diameter_mm':8.0,**selected,
    'selection_basis':'Retains over 1 mm nominal radial clearance to the inner webs in this proxy while providing 26.51 mm² annular area; it is not a strength-optimized or released choice.'},
  'summary':summary,'rows':rows,'case_count':len(rows),
  'authorizations':{'sleeve_od_selected_for_manufacture':False,'sleeve_material_selected':False,
    'bolt_preload_derived':False,'compressive_capacity_verified':False,'end_face_contact_verified':False,
    'skin_crushing_capacity_verified':False,'fatigue_verified':False,'structural_release':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Outer clearances and skin geometry come from the Blender proxy only.',
    'The axial loads are illustrative per sleeve sensitivities, not fastener preload calculations.',
    'Uniform axial stress assumes perfectly flat, parallel end faces and concentric loading.',
    'The screen does not verify shell buckling, sleeve bending, contact stress, skin indentation or local beam crushing.',
    'No sleeve material, strength allowable, tolerance or safety factor is selected for actual design.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 fields=list(rows[0])
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'case_count':len(rows),'candidate_od_comparison':summary['candidate_od_comparison'],
  'od8_stress_mpa_by_load':summary['od8_stress_mpa_by_load'],'od8_5kn_sf2':high,
  'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
