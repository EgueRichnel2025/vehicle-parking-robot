#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric M5 root-hole edge tear-out / net-ligament demand screen.

This is a geometry-and-demand sensitivity, not a joint capacity check. It
keeps the existing 7 mm hole-centre edge distance and varies effective wall
thickness, hypothetical parent-material ultimate strength and screening SF.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_distal_reeving_m5_root_edge_tearout_v1.json'
CSV=OUT/'compact_v2_distal_reeving_m5_root_edge_tearout_v1.csv'
D=5.0; HOLE=5.5; E_CENTER=7.0
WALLS=(1.5,2.0,3.0,4.0,6.0,8.0,16.0)
ULTIMATE_STRENGTHS=(250.0,350.0,450.0)
SFS=(1.5,2.0,3.0)

def required_shear_strength(load_n:float, clear_ligament_mm:float, thickness_mm:float, sf:float)->float:
    area_mm2=2.0*clear_ligament_mm*thickness_mm
    return load_n*sf/area_mm2

def main():
    src=json.loads(SOURCE.read_text(encoding='utf-8'))
    case=src['summary']['250n_per_strand_6t_one_side_heavy_retraction']
    demand=case['m5_max_bolt_shear_n']
    clear=E_CENTER-HOLE/2
    rows=[]
    for t in WALLS:
      for fu in ULTIMATE_STRENGTHS:
       for sf in SFS:
        req=required_shear_strength(demand,clear,t,sf)
        rows.append({'effective_wall_thickness_mm':t,'hypothetical_parent_ultimate_strength_mpa':fu,
          'screening_safety_factor':sf,'max_m5_bolt_shear_demand_n':demand,
          'hole_centerline_edge_distance_mm':E_CENTER,'hole_diameter_mm':HOLE,
          'clear_edge_ligament_mm':clear,'two_plane_shearout_area_mm2':2*clear*t,
          'required_parent_shear_strength_mpa':req,
          'illustrative_fu_over_sqrt3_mpa':fu/math.sqrt(3),
          'demand_to_illustrative_shear_strength_ratio':req/(fu/math.sqrt(3)),
          'nominal_bearing_demand_mpa':demand/(D*t)})
    # A deliberately separate geometry-only result: no assumed material strength.
    report={'schema_version':'1.0','study':'compact_v2_distal_reeving_m5_root_edge_tearout_v1',
      'status':'M5_ROOT_EDGE_TEAROUT_DEMAND_SENSITIVITY_ONLY',
      'source_joint_strength_report':str(SOURCE.relative_to(ROOT)),
      'critical_case':'250 N/strand, reaction factor 6, one-side-heavy retraction',
      'geometry':{'M5_nominal_diameter_mm':D,'M5_clearance_hole_mm':HOLE,
        'existing_hole_centerline_to_beam_edge_mm':E_CENTER,'clear_edge_ligament_mm':clear,
        'hole_pattern_pitch_mm':[24.0,30.0]},
      'load':{'maximum_M5_bolt_resultant_shear_n':demand,
        'source_total_root_group_shear_n':case['total_root_group_shear_n'],
        'source_root_group_torsion_nmm':case['root_group_torsion_nmm'],
        'note':'Inherited hypothetical load case only; rope tension and block reaction factor are not measured design loads.'},
      'model':{'tearout_area':'Two parallel shear planes from the hole edge to the free beam edge: 2*(e_center-d_hole/2)*t.',
        'required_shear_strength':'F_bolt*SF/A_shearout; demand-side back-calculation only.',
        'illustrative_shear_strength':'Fu/sqrt(3), shown only as a comparison axis; not an allowable or code check.',
        'bearing':'F/(d*t), nominal average only.',
        'not_included':['anisotropy or formed-section effects','local bending and prying','block shear across interacting holes','stress concentration and plastic redistribution','bolt clearance/load sharing tolerance','fatigue, corrosion and manufacturing defects']},
      'sweeps':{'effective_wall_thickness_mm':list(WALLS),'hypothetical_parent_ultimate_strength_mpa':list(ULTIMATE_STRENGTHS),'screening_safety_factors':list(SFS)},
      'summary':{'case_count':len(rows),'required_shear_strength_mpa_at_2mm_and_sf2':required_shear_strength(demand,clear,2.0,2.0),
        'required_shear_strength_mpa_at_4mm_and_sf2':required_shear_strength(demand,clear,4.0,2.0),
        'required_shear_strength_mpa_at_16mm_and_sf2':required_shear_strength(demand,clear,16.0,2.0),
        'edge_distance_shortfall_to_1p5d_mm':1.5*D-E_CENTER},
      'rows':rows,'authorizations':{'beam_wall_thickness_verified':False,'parent_material_verified':False,
        'm5_capacity_verified':False,'structural_release':False,'loaded_motion_authorized':False,
        'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
      'limitations':['The 7 mm edge distance and 16 mm outer envelope are inherited proxy geometry, not a measured physical beam section.',
        'The effective wall thickness is unknown; the 1.5–16 mm values are sensitivity inputs.',
        'The M5 force is an elastic bolt-group demand from an assumed 250 N/strand and 6T reaction scenario.',
        'The two-plane tear-out expression is a simplified nominal ligament model and does not establish capacity.',
        'No material allowable, fastener grade, design code compliance or safety approval is claimed.'],
      'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
    OUT.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with CSV.open('w',newline='',encoding='utf-8') as f:
      w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps({'status':report['status'],'case_count':len(rows),'critical_m5_bolt_shear_n':demand,
      'clear_edge_ligament_mm':clear,'summary':report['summary'],'outputs':report['outputs']},indent=2))
if __name__=='__main__':main()
