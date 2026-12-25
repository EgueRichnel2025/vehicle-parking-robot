#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Demand-only bearing/net-strip sensitivity for four external axial keys."""
from __future__ import annotations
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.json'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_root_axial_key_demand_v1.json'
CSV=OUT/'compact_v2_external_root_axial_key_demand_v1.csv'
KEY_W=7.4;KEY_H=7.4;KEY_DEPTH=4.5;POCKET_EMBED=3.5;RESIDUAL_WEB=3.304
DISTRIBUTIONS={
 'balanced_four_keys':(0.25,0.25,0.25,0.25),
 'one_side_two_keys':(0.5,0.5,0.0,0.0),
 'one_side_75_percent':(0.375,0.375,0.125,0.125),
 'single_key_carries_all':(1.0,0.0,0.0,0.0),
}
SFS=(1.5,2.0,3.0)

def main():
 src=json.loads(SOURCE.read_text(encoding='utf-8'));build=json.loads(BUILD.read_text(encoding='utf-8'))
 cases=src['per_case_joint_demands'];bearing_area=POCKET_EMBED*KEY_H;web_strip_area=RESIDUAL_WEB*KEY_H;key_neck_area=KEY_DEPTH*KEY_H
 rows=[]
 for case in cases:
  total=case['total_root_group_shear_n']
  for name,shares in DISTRIBUTIONS.items():
   for i,share in enumerate(shares,1):
    load=total*share
    for sf in SFS:
     rows.append({'rope_tension_per_strand_n':case['rope_tension_per_strand_n'],
      'block_reaction_factor':case['block_reaction_factor'],'load_imbalance_fraction':case['load_imbalance_fraction'],
      'imbalance_direction':case['imbalance_direction'],'root_group_total_axial_demand_n':total,
      'root_group_torsion_omitted_nmm':case['root_group_torsion_nmm'],
      'load_distribution':name,'key_id':i,'key_load_share':share,'key_axial_load_n':load,
      'pocket_bearing_area_mm2':bearing_area,'nominal_pocket_bearing_stress_mpa':load/bearing_area,
      'required_pocket_bearing_strength_mpa':load/bearing_area*sf,
      'residual_side_web_strip_area_mm2':web_strip_area,
      'nominal_residual_side_web_strip_stress_mpa':load/web_strip_area,
      'required_side_web_strip_strength_mpa':load/web_strip_area*sf,
      'key_neck_area_mm2':key_neck_area,'nominal_key_neck_stress_mpa':load/key_neck_area,
      'required_key_neck_strength_mpa':load/key_neck_area*sf,'screening_factor':sf})
 max_case=next(c for c in cases if c['rope_tension_per_strand_n']==250 and c['block_reaction_factor']==6 and c['load_imbalance_fraction']==1 and c['imbalance_direction']=='retraction_heavy')
 total=max_case['total_root_group_shear_n'];summary={}
 for name,shares in DISTRIBUTIONS.items():
  vals=[]
  for i,share in enumerate(shares,1):
   load=total*share
   vals.append({'key_id':i,'share':share,'load_n':load,
    'pocket_bearing_stress_mpa':load/bearing_area,
    'required_pocket_bearing_strength_sf2_mpa':load/bearing_area*2,
    'side_web_strip_stress_mpa':load/web_strip_area,
    'required_side_web_strip_strength_sf2_mpa':load/web_strip_area*2,
    'key_neck_stress_mpa':load/key_neck_area})
  summary[name]=vals
 result={'schema_version':'1.0','study':'compact_v2_external_root_axial_key_demand_v1',
  'status':'EXTERNAL_AXIAL_KEY_BEARING_AND_NET_STRIP_DEMAND_SCREEN_ONLY',
  'source_load_report':str(SOURCE.relative_to(ROOT)),'source_key_build_report':str(BUILD.relative_to(ROOT)),
  'proxy_geometry':{'key_lug_size_mm':[KEY_W,KEY_DEPTH,KEY_H],'pocket_embed_depth_mm':POCKET_EMBED,
    'pocket_contact_face_mm2':bearing_area,'key_neck_section_mm2':key_neck_area,
    'residual_side_web_mm':RESIDUAL_WEB,'residual_side_web_strip_area_mm2':web_strip_area,
    'key_count':4,'key_layout':'two axial stations per side cheek; symmetric left/right placement'},
  'model':{'load_basis':'Total axial reaction from prior differential-cable sensitivity study, reused as an inherited hypothetical load.',
    'load_sharing':'Four prescribed distributions: balanced four-key, two keys on one side, 75/25 side split, or one key carries all.',
    'pocket_bearing':'Key load divided by pocket face depth × key height.',
    'side_web_strip':'Key load divided by residual side-web strip thickness × key height. This is a simplified local net-strip demand, not an ultimate capacity formula.',
    'key_neck':'Key load divided by its nominal cross-section normal to the beam axis (4.5 × 7.4 mm²).',
    'torsion':'Source root-group torsion is recorded but not redistributed to keys in this first demand screen.',
    'safety_factors':'1.5/2/3 are only demand multipliers used to back-calculate required strengths; no allowable is selected.'},
  'sweeps':{'source_case_count':len(cases),'load_distributions':list(DISTRIBUTIONS),'screening_factors':list(SFS)},
  'critical_case':{'rope_tension_per_strand_n':250,'block_reaction_factor':6,'load_imbalance_fraction':1.0,
    'imbalance_direction':'retraction_heavy','total_root_group_axial_demand_n':total,
    'distribution_results':summary},
  'rows':rows,'case_count':len(rows),
  'authorizations':{'actual_cable_loads_verified':False,'key_load_sharing_verified':False,
    'torsional_key_group_demand_checked':False,'beam_material_verified':False,
    'key_bearing_capacity_verified':False,'side_web_capacity_verified':False,
    'key_neck_capacity_verified':False,'fatigue_verified':False,'structural_release':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Cable line tensions and block reaction multipliers remain hypothetical sensitivity inputs.',
    'The prescribed load-sharing distributions are not proven by the clamp stiffness or contact fit.',
    'The source torsion is recorded but not converted into a key-force vector in this screen.',
    'Areas are nominal geometry projections; no stress concentration, local plasticity, partial contact, key bending or fastener/weld failure is included.',
    'The residual side web thickness comes from the current Blender channelled beam proxy, not a measured physical beam.',
    'No material, allowable, fastener grade or code-based capacity is selected.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 fields=list(rows[0])
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'case_count':len(rows),'max_total_load_n':total,
  'critical_case_distribution_results':summary,'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
