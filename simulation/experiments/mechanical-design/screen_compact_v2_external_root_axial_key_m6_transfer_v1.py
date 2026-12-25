#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Transfer the external key reactions into each side's two M6 cheek screws.

This is an elastic bolt-group demand screen. It assumes equal screw stiffness,
full contact and a centred effective thread engagement plane; it is not a
capacity or preload calculation.
"""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
KEY_REPORT=ROOT/'simulation/results/compact_v2_external_root_axial_key_group_demand_v1.json'
KEY_BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v2.json'
JOINT_REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_root_axial_key_m6_transfer_v1.json'
CSV=OUT/'compact_v2_external_root_axial_key_m6_transfer_v1.csv'
M6=6.0;PITCH=1.0;ROOT_D=M6-1.226869*PITCH;PITCH_D=M6-0.649519*PITCH
THREAD_AREA=math.pi*ROOT_D**2/4;GROSS_AREA=math.pi*M6**2/4
ENGAGEMENT=8.0;SF=(1.5,2.0,3.0)
BOLT_X=(110.0,130.0);BOLT_Z=3.5;KEY_Z=-1.0
THREAD_MATERIAL_PULL=(25.0,40.0,50.0,75.0,100.0,150.0,200.0)

def side_bolt_demands(keys,side):
 sign=1.0 if side=='positive' else -1.0
 active=[k for k in keys if (k['y_mm']>0)==(side=='positive')]
 cx=sum(BOLT_X)/2;cy=sign*32.0;cz=BOLT_Z
 fx=sum(k['fx_n'] for k in active);fy=sum(k['fy_n'] for k in active);fz=0.0
 mx=my=mz=0.0
 for k in active:
  rx=k['x_mm']-cx;ry=k['y_mm']-cy;rz=KEY_Z-cz
  kfx,kfy=k['fx_n'],k['fy_n']
  mx+=-rz*kfy
  my+=rz*kfx
  mz+=rx*kfy-ry*kfx
 jx=sum((x-cx)**2 for x in BOLT_X)
 outputs=[]
 for i,x in enumerate(BOLT_X,1):
  rx=x-cx
  bx=fx/2.0
  bz=fz/2.0-my*rx/jx
  by=fy/2.0+mz*rx/jx
  shear=math.hypot(bx,bz)
  tension=max(by,0.0);compression=max(-by,0.0)
  outputs.append({'side':side,'bolt_id':i,'bolt_x_mm':x,'bolt_z_mm':cz,
   'bolt_fx_shear_n':bx,'bolt_fz_shear_n':bz,'bolt_shear_resultant_n':shear,
   'bolt_fy_axial_signed_n':by,'bolt_tension_n':tension,'bolt_compression_contact_n':compression,
   'gross_shank_single_shear_mpa':shear/GROSS_AREA,
   'thread_root_single_shear_mpa':shear/THREAD_AREA,
   'thread_root_axial_tension_mpa':tension/THREAD_AREA,
   'thread_root_combined_von_mises_mpa':math.sqrt((tension/THREAD_AREA)**2+3*(shear/THREAD_AREA)**2),
   'thread_pullout_required_material_shear_mpa_by_sf':{str(sf):3*tension*sf/(math.pi*PITCH_D*ENGAGEMENT) for sf in SF}})
 equilibrium={'force_x_error_n':sum(o['bolt_fx_shear_n'] for o in outputs)-fx,
  'force_y_error_n':sum(o['bolt_fy_axial_signed_n'] for o in outputs)-fy,
  'force_z_error_n':sum(o['bolt_fz_shear_n'] for o in outputs)-fz,
  'moment_x_unresolved_nmm':mx,
  'moment_y_error_n':sum(-(o['bolt_x_mm']-cx)*o['bolt_fz_shear_n'] for o in outputs)-my,
  'moment_z_error_n':sum((o['bolt_x_mm']-cx)*o['bolt_fy_axial_signed_n'] for o in outputs)-mz}
 return {'side':side,'key_count':len(active),'key_force_x_n':fx,'key_force_y_n':fy,
  'key_moment_about_bolt_group_nmm':{'Mx':mx,'My':my,'Mz':mz},'bolt_group_polar_sum_xz_mm2':jx,
  'equilibrium':equilibrium,'bolts':outputs}

def main():
 kd=json.loads(KEY_REPORT.read_text(encoding='utf-8'));kb=json.loads(KEY_BUILD.read_text(encoding='utf-8'));joint=json.loads(JOINT_REPORT.read_text(encoding='utf-8'))
 rows=[];case_summaries=[]
 for summary in kd['equilibrium_summaries']:
  per_case={'source_case':summary['source_case'],'root_axial_force_n':summary['total_axial_force_n'],
    'root_torsion_magnitude_nmm':summary['torsion_magnitude_nmm'],
    'side_groups':[side_bolt_demands(summary['key_reactions'],side) for side in ('positive','negative')]}
  case_summaries.append(per_case)
  for group in per_case['side_groups']:
   for bolt in group['bolts']:
    for sf in SF:
     rows.append({'rope_tension_per_strand_n':summary['source_case']['rope_tension_per_strand_n'],
      'block_reaction_factor':summary['source_case']['block_reaction_factor'],
      'load_imbalance_fraction':summary['source_case']['load_imbalance_fraction'],
      'imbalance_direction':summary['source_case']['imbalance_direction'],
      'side':group['side'],'bolt_id':bolt['bolt_id'],'bolt_x_mm':bolt['bolt_x_mm'],
      'side_key_force_x_n':group['key_force_x_n'],'side_key_force_y_n':group['key_force_y_n'],
      'side_key_moment_mx_nmm':group['key_moment_about_bolt_group_nmm']['Mx'],
      'side_key_moment_my_nmm':group['key_moment_about_bolt_group_nmm']['My'],
      'side_key_moment_mz_nmm':group['key_moment_about_bolt_group_nmm']['Mz'],
      'bolt_shear_resultant_n':bolt['bolt_shear_resultant_n'],
      'bolt_tension_n':bolt['bolt_tension_n'],'bolt_compression_contact_n':bolt['bolt_compression_contact_n'],
      'gross_shank_single_shear_mpa':bolt['gross_shank_single_shear_mpa'],
      'thread_root_single_shear_mpa':bolt['thread_root_single_shear_mpa'],
      'thread_root_axial_tension_mpa':bolt['thread_root_axial_tension_mpa'],
      'thread_root_combined_von_mises_mpa':bolt['thread_root_combined_von_mises_mpa'],
      'required_internal_thread_shear_strength_mpa_for_pullout':bolt['thread_pullout_required_material_shear_mpa_by_sf'][str(sf)],
      'screening_factor':sf})
 critical=next(c for c in case_summaries if c['source_case']['rope_tension_per_strand_n']==250 and c['source_case']['block_reaction_factor']==6 and c['source_case']['load_imbalance_fraction']==1 and c['source_case']['imbalance_direction']=='retraction_heavy')
 max_shear=max(r['bolt_shear_resultant_n'] for r in rows);max_tension=max(r['bolt_tension_n'] for r in rows)
 max_combined=max(r['thread_root_combined_von_mises_mpa'] for r in rows)
 result={'schema_version':'1.0','study':'compact_v2_external_root_axial_key_m6_transfer_v1',
  'status':'EXTERNAL_AXIAL_KEY_TO_M6_CHEEK_BOLT_DEMAND_SCREEN_ONLY',
  'source_key_group_report':str(KEY_REPORT.relative_to(ROOT)),'source_key_geometry':str(KEY_BUILD.relative_to(ROOT)),
  'source_m6_joint_geometry':str(JOINT_REPORT.relative_to(ROOT)),
  'geometry':{'M6_nominal_diameter_mm':M6,'M6_pitch_mm':PITCH,'M6_root_diameter_mm':ROOT_D,
    'M6_pitch_diameter_mm':PITCH_D,'M6_thread_root_area_mm2':THREAD_AREA,'M6_gross_area_mm2':GROSS_AREA,
    'M6_thread_engagement_assumption_mm':ENGAGEMENT,'M6_screw_x_positions_mm':list(BOLT_X),
    'M6_screw_z_mm':BOLT_Z,'key_z_mm':KEY_Z,'positive_cheek_bounds_y_mm':[28.0,36.0],
    'negative_cheek_bounds_y_mm':[-36.0,-28.0],
    'assumed_effective_thread_plane_y_mm':{'positive':32.0,'negative':-32.0},
    'key_rows_y_mm':[-25.85,25.85]},
  'model':{'force_transfer':'All two key reactions on a cheek are summed and transferred to its two M6 screws.',
    'M6_bolt_group':'Two screws at X=110 and130 mm, same Z=3.5 mm, separated 20 mm. Equal stiffness assumed.',
    'eccentricity':'Key forces are applied at Z=−1 mm and Y=±25.85 mm. Screw-group reference plane is the centre of the 8 mm tapped cheek (Y=±32 mm).',
    'shear_distribution':'Direct Fx/2 and equal/opposite Fz shear couple to react My.',
    'axial_distribution':'Direct Fy/2 and equal/opposite axial Y force couple to react Mz.',
    'Mx':'Residual out-of-plane Mx is reported; the two-collinear-screw group cannot resist it alone and requires cheek-face/contact support.',
    'stress_areas':'M6 gross and basic external thread-root areas shown. Combined von Mises uses the thread-root area for both tension and shear as a conservative nominal demand.',
    'thread_pullout':'NASA RP-1228 empirical formula back-calculates internal material shear strength for positive axial bolt tension only; no internal material strength is assigned.',
    'safety_factors':'1.5/2/3 multiply demands for required-strength sensitivity only.'},
  'sweeps':{'source_key_group_cases':len(case_summaries),'sides_per_case':2,'bolts_per_side':2,'screening_factors':list(SF)},
  'critical_case':{'rope_tension_per_strand_n':250,'block_reaction_factor':6,'load_imbalance_fraction':1.0,
    'imbalance_direction':'retraction_heavy','side_groups':critical['side_groups']},
  'summary':{'row_count':len(rows),'maximum_bolt_shear_n':max_shear,'maximum_bolt_tension_n':max_tension,
    'maximum_thread_root_combined_von_mises_demand_mpa':max_combined,
    'maximum_absolute_unresolved_mx_nmm':max(abs(g['key_moment_about_bolt_group_nmm']['Mx']) for c in case_summaries for g in c['side_groups']),
    'max_force_equilibrium_error_n':max(max(abs(g['equilibrium'][k]) for k in ('force_x_error_n','force_y_error_n','force_z_error_n')) for c in case_summaries for g in c['side_groups']),
    'max_moment_yz_equilibrium_error_nmm':max(max(abs(g['equilibrium'][k]) for k in ('moment_y_error_n','moment_z_error_n')) for c in case_summaries for g in c['side_groups'])},
  'rows':rows,'case_summaries':case_summaries,'case_count':len(rows),
  'authorizations':{'actual_key_to_cheek_load_transfer_verified':False,'M6_preload_or_torque_selected':False,
    'M6_grade_selected':False,'cheek_contact_support_verified':False,'thread_pullout_capacity_verified':False,
    'combined_M6_capacity_verified':False,'fatigue_verified':False,'structural_release':False,
    'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Source cable tensions, block reaction factors and root torsion remain hypothetical sensitivity inputs.',
    'The group uses equal-stiffness M6 fasteners and full contact; clearances, preload and cheek flexibility may change load sharing.',
    'The effective M6 thread plane is assumed at the centre of the 8 mm cheek thickness; thread/runout and actual bearing interface are not modelled.',
    'The two-screw line group cannot carry Mx by itself; broad face contact or an additional fastener geometry must resist it. Mx residual is explicitly reported.',
    'No cheek local bending, strap bearing, M6 hole bearing/tear-out, prying, nonlinear contact or fatigue is calculated.',
    'The nominal thread-root area and NASA thread pull-out approximation are sensitivity models, not a fastener standard capacity check.',
    'No fastener class, torque, preload, material allowable or design code is selected.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'case_count':len(rows),'critical_case':critical,
  'summary':result['summary'],'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
