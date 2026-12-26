#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Elastic four-key group reaction under axial force and root-group torsion."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.json'
BUILD=ROOT/'cad/reports/robot/compact_v2_external_root_axial_key_study_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_root_axial_key_group_demand_v1.json'
CSV=OUT/'compact_v2_external_root_axial_key_group_demand_v1.csv'
POINTS=((112.0,25.85),(130.0,25.85),(112.0,-25.85),(130.0,-25.85))
SF=(1.5,2.0,3.0)
POCKET_X_FACE_AREA=3.5*7.4
POCKET_INBOARD_FACE_AREA=7.4*7.4
SIDE_WEB_STRIP_AREA=3.304*7.4
KEY_NECK_X_AREA=4.5*7.4
KEY_NECK_Y_AREA=7.4*7.4

def reactions(fx_total:float,mz:float):
 cx=sum(x for x,y in POINTS)/len(POINTS);cy=sum(y for x,y in POINTS)/len(POINTS)
 J=sum((x-cx)**2+(y-cy)**2 for x,y in POINTS)
 result=[]
 for i,(x,y) in enumerate(POINTS,1):
  rx=x-cx;ry=y-cy
  fx=fx_total/4.0-mz*ry/J
  fy=mz*rx/J
  result.append({'key_id':i,'x_mm':x,'y_mm':y,'fx_n':fx,'fy_n':fy,'resultant_n':math.hypot(fx,fy)})
 return result,J

def main():
 src=json.loads(SOURCE.read_text(encoding='utf-8'));build=json.loads(BUILD.read_text(encoding='utf-8'))
 cases=src['per_case_joint_demands'];rows=[];summaries=[]
 for case in cases:
  fx=case['total_root_group_shear_n'];mz=abs(case['root_group_torsion_nmm'])
  key_forces,J=reactions(fx,mz)
  eq_fx=sum(k['fx_n'] for k in key_forces);eq_fy=sum(k['fy_n'] for k in key_forces)
  eq_mz=sum((k['x_mm']-121.0)*k['fy_n']-(k['y_mm']-0.0)*k['fx_n'] for k in key_forces)
  summaries.append({'source_case':{k:case[k] for k in ('rope_tension_per_strand_n','block_reaction_factor','load_imbalance_fraction','imbalance_direction')},
    'total_axial_force_n':fx,'torsion_magnitude_nmm':mz,'polar_sum_mm2':J,
    'equilibrium_error_n':{'Fx':eq_fx-fx,'Fy':eq_fy},'equilibrium_torsion_error_nmm':eq_mz-mz,
    'key_reactions':key_forces})
  for key in key_forces:
   px=abs(key['fx_n'])/POCKET_X_FACE_AREA
   py=abs(key['fy_n'])/POCKET_INBOARD_FACE_AREA
   for sf in SF:
    rows.append({'rope_tension_per_strand_n':case['rope_tension_per_strand_n'],
      'block_reaction_factor':case['block_reaction_factor'],'load_imbalance_fraction':case['load_imbalance_fraction'],
      'imbalance_direction':case['imbalance_direction'],'total_axial_force_n':fx,'torsion_magnitude_nmm':mz,
      'key_id':key['key_id'],'key_x_root_local_mm':key['x_mm'],'key_y_root_local_mm':key['y_mm'],
      'key_fx_n':key['fx_n'],'key_fy_n':key['fy_n'],'key_resultant_n':key['resultant_n'],
      'pocket_axial_face_pressure_mpa':px,'required_pocket_axial_bearing_strength_mpa':px*sf,
      'pocket_inboard_face_pressure_mpa':py,'required_pocket_inboard_bearing_strength_mpa':py*sf,
      'side_web_axial_strip_stress_mpa':abs(key['fx_n'])/SIDE_WEB_STRIP_AREA,
      'required_side_web_axial_strip_strength_mpa':abs(key['fx_n'])/SIDE_WEB_STRIP_AREA*sf,
      'key_neck_axial_stress_mpa':abs(key['fx_n'])/KEY_NECK_X_AREA,
      'required_key_neck_axial_strength_mpa':abs(key['fx_n'])/KEY_NECK_X_AREA*sf,
      'key_neck_inboard_stress_mpa':abs(key['fy_n'])/KEY_NECK_Y_AREA,
      'required_key_neck_inboard_strength_mpa':abs(key['fy_n'])/KEY_NECK_Y_AREA*sf,
      'screening_factor':sf})
 critical=next(s for s in summaries if s['source_case']['rope_tension_per_strand_n']==250 and s['source_case']['block_reaction_factor']==6 and s['source_case']['load_imbalance_fraction']==1 and s['source_case']['imbalance_direction']=='retraction_heavy')
 result={'schema_version':'1.0','study':'compact_v2_external_root_axial_key_group_demand_v1',
  'status':'EXTERNAL_AXIAL_KEY_GROUP_REACTION_AND_BEARING_DEMAND_SCREEN_ONLY',
  'source_load_report':str(SOURCE.relative_to(ROOT)),'source_key_build_report':str(BUILD.relative_to(ROOT)),
  'geometry':{'key_points_root_local_xy_mm':[list(p) for p in POINTS],
    'centroid_root_local_xy_mm':[121.0,0.0],'polar_sum_mm2':sum((x-121.0)**2+y**2 for x,y in POINTS),
    'pocket_axial_face_area_mm2':POCKET_X_FACE_AREA,'pocket_inboard_face_area_mm2':POCKET_INBOARD_FACE_AREA,
    'residual_side_web_strip_area_mm2':SIDE_WEB_STRIP_AREA,'key_neck_axial_section_mm2':KEY_NECK_X_AREA,
    'key_neck_inboard_section_mm2':KEY_NECK_Y_AREA},
  'model':{'elastic_group_distribution':'Each key receives direct Fx/4 plus a torsional correction −Mz·ry/J in X and +Mz·rx/J in Y.',
    'equilibrium':'Four equal-stiffness keys at the four listed positions; reaction sums match total Fx, zero net Fy and applied Mz.',
    'contact_faces':'Axial X reaction uses the 3.5 × 7.4 mm pocket end face; Y reaction uses the 7.4 × 7.4 mm blind-pocket base.',
    'side_web':'Axial force is also shown over the 3.304 × 7.4 mm remaining proxy strip.',
    'key_neck':'Key stresses are simple nominal section demands in two orthogonal directions.',
    'torsion_sign':'Only source torsion magnitude is used; the symmetric layout gives the same peak absolute force for either sign.',
    'safety_factors':'1.5/2/3 multiply demand to show required strengths; they are not code factors or material allowables.'},
  'sweeps':{'source_case_count':len(cases),'screening_factors':list(SF)},
  'critical_case':{'rope_tension_per_strand_n':250,'block_reaction_factor':6,'load_imbalance_fraction':1.0,
    'imbalance_direction':'retraction_heavy','total_axial_force_n':critical['total_axial_force_n'],
    'torsion_magnitude_nmm':critical['torsion_magnitude_nmm'],'key_reactions':critical['key_reactions'],
    'equilibrium_error_n':critical['equilibrium_error_n'],'equilibrium_torsion_error_nmm':critical['equilibrium_torsion_error_nmm']},
  'rows':rows,'equilibrium_summaries':summaries,'case_count':len(rows),
  'authorizations':{'cable_loads_verified':False,'key_stiffness_equal_share_verified':False,
    'joint_contact_and_gap_effects_verified':False,'key_bearing_capacity_verified':False,
    'side_web_capacity_verified':False,'key_neck_capacity_verified':False,
    'fatigue_verified':False,'structural_release':False,'loaded_motion_authorized':False,
    'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['Source cable tensions, block reaction multipliers and torsion remain hypothetical sensitivities.',
    'Equal key stiffness and full contact are assumed; actual clearance, friction and compliance may cause unequal load sharing.',
    'The elastic group model neglects nonlinear contact, backlash, local yielding and key bending.',
    'The root torsion is based on the prior differential cable reaction model; no continuous cable path or measured rope tension is available.',
    'Bearing areas, residual wall strip and key sections are nominal proxy geometry, not measured physical dimensions.',
    'No material allowable, fastener/weld connection capacity or design-code check is included.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 fields=list(rows[0])
 with CSV.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 print(json.dumps({'status':result['status'],'case_count':len(rows),'critical_case':result['critical_case'],
  'max_key_resultant_n':max(r['key_resultant_n'] for r in rows),'max_pocket_axial_pressure_mpa':max(r['pocket_axial_face_pressure_mpa'] for r in rows),
  'max_side_web_strip_stress_mpa':max(r['side_web_axial_strip_stress_mpa'] for r in rows),
  'max_equilibrium_force_error_n':max(max(abs(s['equilibrium_error_n']['Fx']),abs(s['equilibrium_error_n']['Fy'])) for s in summaries),
  'max_equilibrium_torsion_error_nmm':max(abs(s['equilibrium_torsion_error_nmm']) for s in summaries),'outputs':result['outputs']},indent=2))
if __name__=='__main__':main()
