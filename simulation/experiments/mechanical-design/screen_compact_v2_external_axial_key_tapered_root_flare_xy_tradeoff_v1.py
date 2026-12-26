#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent root-footprint X/Y trade-off for the sharp tapered root flare V1."""
from __future__ import annotations
import csv
import importlib.util
import itertools
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
MODEL_PATH=ROOT/'simulation/experiments/mechanical-design/screen_compact_v2_external_axial_key_tapered_root_flare_anisotropic_load_share_v1.py'
SOURCE=ROOT/'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
CAD=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.json'
CSV=OUT/'compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1.csv'
X_LEVELS=(0.90,1.00,1.10)
Y_LEVELS=(0.90,1.00,1.10)
SIDE_CLEARANCE=0.20
X_STATION_PITCH=6.0


def load_model():
 spec=importlib.util.spec_from_file_location('sharp_flare_xy_tradeoff_model',MODEL_PATH)
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def main():
 model=load_model();source=json.loads(SOURCE.read_text(encoding='utf-8'));cad=json.loads(CAD.read_text(encoding='utf-8'))
 flares=cad.get('root_flare_inventory') or cad.get('flare_inventory') or [];flare=flares[0] if flares else {}
 z0,z1=(float(v) for v in (flare.get('z_bounds_mm') or [7.95,8.55]))
 base_root=tuple(float(v) for v in (flare.get('root_footprint_mm') or [5.,3.]))
 body=tuple(float(v) for v in (flare.get('body_footprint_mm') or [4.,2.]))
 xs=cad.get('geometry_mm',{}).get('tongue_x_centres_mm',[118.,124.]);pitch=abs(float(xs[1])-float(xs[0]))
 rows=[]
 for sx,sy in itertools.product(X_LEVELS,Y_LEVELS):
  root=(base_root[0]*sx,base_root[1]*sy)
  model.FLARE_ROOT_DIMS_MM=root;model.TONGUE_BODY_DIMS_MM=body;model.FLARE_ROOT_Z_MM=z0;model.FLARE_TIP_Z_MM=z1
  stiffness=model.integrate_beam_stiffness(z0,z1)
  kd=[stiffness['stiffness_x_normalized'],stiffness['stiffness_y_normalized'],stiffness['stiffness_z_normalized']]
  results=[model.solve_group(group,kd) for group in source['groups']]
  worst=max(results,key=lambda row:row['max_root_normal_stress_proxy_mpa'])
  relief=(root[0]+2*SIDE_CLEARANCE,root[1]+2*SIDE_CLEARANCE)
  rows.append({
   'root_x_scale':sx,'root_y_scale':sy,
   'root_footprint_x_mm':root[0],'root_footprint_y_mm':root[1],
   'root_area_mm2':root[0]*root[1],
   'relief_x_mm':relief[0],'relief_y_mm':relief[1],
   'remaining_x_web_mm':pitch-relief[0],
   'web_positive':pitch-relief[0]>0,
   'beam_kx_normalized':kd[0],'beam_ky_normalized':kd[1],'beam_kz_normalized':kd[2],
   'stiffness_kx_to_ky':kd[0]/kd[1],
   'max_root_normal_stress_proxy_mpa':worst['max_root_normal_stress_proxy_mpa'],
   'max_reaction_n':max(row['max_reaction_n'] for row in results),
   'worst_group_index':results.index(worst),
   'max_force_residual_n':max(row['force_residual_n'] for row in results),
   'max_moment_residual_nmm':max(row['moment_residual_nmm'] for row in results),
   'group_count':len(results),
  })
 baseline=next(row for row in rows if row['root_x_scale']==1.0 and row['root_y_scale']==1.0)
 for row in rows:row['stress_ratio_vs_nominal']=row['max_root_normal_stress_proxy_mpa']/baseline['max_root_normal_stress_proxy_mpa']
 result={
  'schema_version':'1.0','study':'compact_v2_external_axial_key_tapered_root_flare_xy_tradeoff_v1',
  'status':'INDEPENDENT_ROOT_XY_SECTION_STIFFNESS_AND_WEB_SENSITIVITY_ONLY',
  'sources':{'beam_model':str(MODEL_PATH.relative_to(ROOT)),'group_wrenches':str(SOURCE.relative_to(ROOT)),'sharp_flare_geometry':str(CAD.relative_to(ROOT))},
  'assumptions':{'root_x_scale_levels':list(X_LEVELS),'root_y_scale_levels':list(Y_LEVELS),'body_footprint_fixed_mm':list(body),'flare_z_bounds_fixed_mm':[z0,z1],'mortise_side_clearance_mm':SIDE_CLEARANCE,'x_station_pitch_mm':pitch,'all_four_tongues_engaged':True},
  'summary':{'candidate_count':len(rows),'positive_web_candidates':sum(row['web_positive'] for row in rows),'baseline_stress_proxy_mpa':baseline['max_root_normal_stress_proxy_mpa'],'minimum_stress_proxy_mpa':min(row['max_root_normal_stress_proxy_mpa'] for row in rows),'maximum_stress_proxy_mpa':max(row['max_root_normal_stress_proxy_mpa'] for row in rows),'minimum_x_web_mm':min(row['remaining_x_web_mm'] for row in rows),'maximum_x_web_mm':max(row['remaining_x_web_mm'] for row in rows)},
  'rows':rows,
  'authorizations':{'independent_width_thickness_tolerances_selected':False,'material_allowable_selected':False,'cap_web_strength_verified':False,'FEA_verified':False,'structural_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
  'limitations':['X and Y are varied independently across whole-design candidates; per-tongue mismatch is covered by a separate study.','The lower mortise relief is assumed to retain 0.20 mm clearance on both sides.','Positive residual web is a geometry metric, not a structural web allowable.','The beam model remains analytical, assumes all four tongues engaged, and holds V3 source wrenches fixed.','No local stress concentration, contact nonlinearity, fatigue, material strength or FEA is included.'],
  'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))},
 }
 OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
 print(json.dumps({'status':result['status'],'summary':result['summary'],'rows':rows},indent=2))

if __name__=='__main__':main()
