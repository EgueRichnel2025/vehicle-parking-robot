#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Sweep M6 cheek-bolt pitch against the torsion-driven key reaction demand."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
KEY_REPORT=ROOT/'simulation/results/compact_v2_external_root_axial_key_group_demand_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_root_axial_key_m6_pitch_v1.json'
CSV=OUT/'compact_v2_external_root_axial_key_m6_pitch_v1.csv'
PITCHES=(18.0,19.0,20.0,21.0,22.0,23.0,24.0,25.0,26.0)
CHEEK_X=(100.0,140.0);STRAP_X=(32.0,140.75)
M6_D=6.0;STRAP_HOLE=6.5
CHEEK_MIN_EDGE=1.5*M6_D;STRAP_MIN_EDGE=1.5*STRAP_HOLE;NOMINAL_4D=4*M6_D
M6_ROOT_D=M6_D-1.226869;M6_ROOT_AREA=math.pi*M6_ROOT_D**2/4
M6_GROSS_AREA=math.pi*M6_D**2/4

def evaluate(keys,side,pitch):
 sign=1.0 if side=='positive' else -1.0
 active=[k for k in keys if (k['y_mm']>0)==(side=='positive')]
 cx=120.0;cy=sign*32.0;cz=3.5
 fx=sum(k['fx_n'] for k in active);fy=sum(k['fy_n'] for k in active);fz=0.0
 mx=my=mz=0.0
 for k in active:
  rx=k['x_mm']-cx;ry=k['y_mm']-cy;rz=-1.0-cz
  mx+=-rz*k['fy_n'];my+=rz*k['fx_n'];mz+=rx*k['fy_n']-ry*k['fx_n']
 half=pitch/2;J=2*half**2;bolts=[]
 for i,(x,rx) in enumerate(((cx-half,-half),(cx+half,half)),1):
  bx=fx/2;bz=-my*rx/J;by=fy/2+mz*rx/J
  shear=math.hypot(bx,bz);tension=max(by,0)
  tau=shear/M6_ROOT_AREA;sig=tension/M6_ROOT_AREA
  bolts.append({'side':side,'bolt_id':i,'x_mm':x,'shear_n':shear,'tension_n':tension,
    'compression_contact_n':max(-by,0),'root_shear_mpa':tau,'root_tension_mpa':sig,
    'root_combined_von_mises_mpa':math.sqrt(sig**2+3*tau**2)})
 return {'side':side,'key_force_x_n':fx,'key_force_y_n':fy,'Mx_nmm':mx,'My_nmm':my,'Mz_nmm':mz,
  'Jx_mm2':J,'bolts':bolts}

def main():
 data=json.loads(KEY_REPORT.read_text(encoding='utf-8'));rows=[];summaries=[]
 for pitch in PITCHES:
  cheek_edge=min(120-pitch/2-CHEEK_X[0],CHEEK_X[1]-(120+pitch/2))
  strap_edge=min(120-pitch/2-STRAP_X[0],STRAP_X[1]-(120+pitch/2))
  cases=[]
  for case in data['equilibrium_summaries']:
   sides=[evaluate(case['key_reactions'],s,pitch) for s in ('positive','negative')]
   cases.append({'source_case':case['source_case'],'sides':sides})
   for g in sides:
    for b in g['bolts']:
     rows.append({'M6_pitch_mm':pitch,'pitch_over_d':pitch/M6_D,
       'cheek_edge_distance_mm':cheek_edge,'strap_hole_edge_distance_mm':strap_edge,
       'passes_cheek_1p5d':cheek_edge>=CHEEK_MIN_EDGE-1e-9,
       'passes_strap_1p5d':strap_edge>=STRAP_MIN_EDGE-1e-9,
       'passes_both_1p5d':cheek_edge>=CHEEK_MIN_EDGE-1e-9 and strap_edge>=STRAP_MIN_EDGE-1e-9,
       'passes_nominal_4d_pitch':pitch>=NOMINAL_4D-1e-9,
       'rope_tension_per_strand_n':case['source_case']['rope_tension_per_strand_n'],
       'block_reaction_factor':case['source_case']['block_reaction_factor'],
       'load_imbalance_fraction':case['source_case']['load_imbalance_fraction'],
       'imbalance_direction':case['source_case']['imbalance_direction'],
       'side':g['side'],'bolt_id':b['bolt_id'],'bolt_shear_n':b['shear_n'],
       'bolt_tension_n':b['tension_n'],'bolt_compression_contact_n':b['compression_contact_n'],
       'root_shear_mpa':b['root_shear_mpa'],'root_tension_mpa':b['root_tension_mpa'],
       'root_combined_von_mises_mpa':b['root_combined_von_mises_mpa']})
  pitch_rows=[r for r in rows if r['M6_pitch_mm']==pitch]
  summaries.append({'pitch_mm':pitch,'pitch_over_d':pitch/M6_D,'cheek_edge_distance_mm':cheek_edge,
   'strap_hole_edge_distance_mm':strap_edge,'passes_both_1p5d':cheek_edge>=CHEEK_MIN_EDGE-1e-9 and strap_edge>=STRAP_MIN_EDGE-1e-9,
   'passes_nominal_4d_pitch':pitch>=NOMINAL_4D-1e-9,
   'max_bolt_shear_n':max(r['bolt_shear_n'] for r in pitch_rows),
   'max_bolt_tension_n':max(r['bolt_tension_n'] for r in pitch_rows),
   'max_thread_root_combined_von_mises_mpa':max(r['root_combined_von_mises_mpa'] for r in pitch_rows),
   'high_case_negative_side':next(x for c in cases if c['source_case']['rope_tension_per_strand_n']==250 and c['source_case']['block_reaction_factor']==6 and c['source_case']['load_imbalance_fraction']==1 and c['source_case']['imbalance_direction']=='retraction_heavy' for x in c['sides'] if x['side']=='negative')})
 feasible=[s for s in summaries if s['passes_both_1p5d']]
 recommended=max(feasible,key=lambda s:s['pitch_mm'])['pitch_mm'] if feasible else None
 result={'schema_version':'1.0','study':'compact_v2_external_root_axial_key_m6_pitch_v1',
  'status':'M6_CHEEK_BOLT_PITCH_AND_KEY_TRANSFER_DEMAND_SCREEN_ONLY',
  'source_key_group_report':str(KEY_REPORT.relative_to(ROOT)),
  'geometry':{'M6_diameter_mm':M6_D,'M6_strap_clearance_hole_mm':STRAP_HOLE,
    'existing_cheek_x_bounds_mm':list(CHEEK_X),'existing_strap_x_bounds_mm':list(STRAP_X),
    'cheek_minimum_edge_distance_1p5d_mm':CHEEK_MIN_EDGE,
    'strap_hole_minimum_edge_distance_1p5d_mm':STRAP_MIN_EDGE,'nominal_4d_pitch_mm':NOMINAL_4D,
    'existing_pitch_mm':20.0},
  'model':{'bolt_group':'Two M6 screws per cheek at X=120±pitch/2, Y=±32 mm, Z=3.5 mm.',
    'key_centres':'Source four-key reactions at X=112/130 mm, Y=±25.85 mm, Z=−1 mm.',
    'load_transfer':'Same equal-stiffness 2-screw group formula as the separate M6 transfer screen; only X pitch changes.',
    'edge_distances':'Centreline to cheek x-bounds and strap hole centreline to strap x-bounds.',
    'sensitivity':'All 90 key-group load cases are evaluated for every pitch; source cable loads remain hypothetical.'},
  'sweeps':{'pitch_mm':list(PITCHES),'source_cases':len(data['equilibrium_summaries']),'sides_per_case':2,'bolts_per_side':2},
  'summary':{'candidate_results':summaries,'maximum_pitch_meeting_both_1p5d_edge_screens_mm':recommended,
    '4d_nominal_pitch_possible_with_current_cheek_and_strap_bounds':any(s['passes_both_1p5d'] and s['passes_nominal_4d_pitch'] for s in summaries),
    'pitch22_reduces_tension_vs_pitch20_fraction':1-next(s['max_bolt_tension_n'] for s in summaries if s['pitch_mm']==22)/next(s['max_bolt_tension_n'] for s in summaries if s['pitch_mm']==20)},
  'rows':rows,'case_count':len(rows),
  'authorizations':{'M6_pitch_selected_for_fabrication':False,'cheek_bounds_released':False,
    'strap_bounds_released':False,'bolt_grade_selected':False,'joint_capacity_verified':False,
    'structural_release':False,'loaded_motion_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Edge-distance rules are geometric screening references only, not strength checks.',
    'The 4D pitch is a nominal layout guide; 1.5D centreline edge distance is a minimum geometry screen.',
    'No head bearing, wrench access, thread engagement, strap net-section or cheek bending is checked for the swept positions.',
    'Bolt forces assume equal stiffness and full engagement of both screws; clearances and face contact may redistribute them.',
    'Cable loads, key stiffness and physical dimensions remain unverified.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'case_count':len(rows),'pitch_summary':[{k:v for k,v in s.items() if k!='high_case_negative_side'} for s in summaries],
  'recommended_pitch_mm':recommended,'4d_possible':result['summary']['4d_nominal_pitch_possible_with_current_cheek_and_strap_bounds'],
  'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
