#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Layer-aware demand screen for M5 holes through separated root-beam skins.

Loads are inherited hypothetical sensitivities. Skin gauges are measured only
from the current Blender proxy mesh, not from physical hardware.
"""
from __future__ import annotations
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.json'
SECTION=ROOT/'cad/reports/robot/compact_v2_root_beam_section_evidence_audit_v1.json'
OUT=ROOT/'simulation/results'
REPORT=OUT/'compact_v2_distal_reeving_m5_two_skin_joint_demand_v1.json'
CSV=OUT/'compact_v2_distal_reeving_m5_two_skin_joint_demand_v1.csv'
D=5.0;HOLE=5.5;EDGE=7.0;CLEAR=EDGE-HOLE/2
ALPHA=(0.0,0.244,0.25,0.5,0.75,1.0)
SFS=(1.5,2.0,3.0)

def calc(load,alpha,t_bottom,t_top,sf):
    bottom=load*alpha;top=load*(1-alpha)
    a_bottom=2*CLEAR*t_bottom;a_top=2*CLEAR*t_top
    return {'bottom_load_share':alpha,'top_load_n':top,'bottom_load_n':bottom,
      'top_tearout_area_mm2':a_top,'bottom_tearout_area_mm2':a_bottom,
      'top_nominal_tearout_demand_mpa':top/a_top,
      'bottom_nominal_tearout_demand_mpa':bottom/a_bottom,
      'top_required_shear_strength_mpa':top*sf/a_top,
      'bottom_required_shear_strength_mpa':bottom*sf/a_bottom,
      'top_nominal_bearing_demand_mpa':top/(D*t_top),
      'bottom_nominal_bearing_demand_mpa':bottom/(D*t_bottom),
      'screening_factor':sf}

def main():
    src=json.loads(SOURCE.read_text(encoding='utf-8'));sec=json.loads(SECTION.read_text(encoding='utf-8'))
    cases=src['per_case_joint_demands']
    summary=sec['representative_section_summary']
    # Use the minimum observed mesh thickness across the eight proxy arms.
    tb=summary['bottom_wall_thickness_mm_min_max'][0]
    tt=summary['top_wall_thickness_mm_min_max'][0]
    rows=[]
    for case in cases:
      for alpha in ALPHA:
       for sf in SFS:
        item=calc(case['m5_max_bolt_shear_n'],alpha,tb,tt,sf)
        rows.append({'rope_tension_per_strand_n':case['rope_tension_per_strand_n'],
          'block_reaction_factor':case['block_reaction_factor'],
          'load_imbalance_fraction':case['load_imbalance_fraction'],
          'imbalance_direction':case['imbalance_direction'],
          'm5_max_bolt_shear_n':case['m5_max_bolt_shear_n'],**item})
    critical=next(c for c in cases if c['rope_tension_per_strand_n']==250 and c['block_reaction_factor']==6 and c['load_imbalance_fraction']==1 and c['imbalance_direction']=='retraction_heavy')
    load=critical['m5_max_bolt_shear_n']
    special={str(a):calc(load,a,tb,tt,2.0) for a in (0.0, tb/(tb+tt),0.5,1.0)}
    old_16=load/(2*CLEAR*16.0)
    report={'schema_version':'1.0','study':'compact_v2_distal_reeving_m5_two_skin_joint_demand_v1',
      'status':'M5_TWO_SKIN_LOAD_SHARE_DEMAND_SCREEN_ONLY',
      'source_joint_demand_report':str(SOURCE.relative_to(ROOT)),
      'source_section_audit':str(SECTION.relative_to(ROOT)),
      'proxy_geometry':{'outer_section_mm':[54.0,16.0], 'top_skin_mm':tt,'bottom_skin_mm':tb,
        'inner_gap_mm':16.0-tt-tb,'hole_diameter_mm':HOLE,'hole_centerline_edge_distance_mm':EDGE,
        'clear_edge_ligament_mm':CLEAR,'M5_hole_rows_root_y_mm':[-15.0,15.0],
        'no_crush_sleeve_in_scene':True},
      'model':{'load_basis':'Maximum resultant on one M5 bolt from the existing 90-case elastic bolt-group sensitivity study.',
        'skin_load_share':'alpha is the fraction of the bolt resultant assigned to the bottom skin; the remainder is assigned to the top skin.',
        'tearout_area':'Each skin is screened independently with 2*clear_edge_ligament*skin_thickness.',
        'bearing':'Each skin uses F_skin/(nominal_bolt_diameter*skin_thickness).',
        'proportional_share':'alpha=t_bottom/(t_bottom+t_top), an idealized equal-shear-stress split only.',
        'scope':'Demand-side screens only; actual skin load sharing, fastener bending, panel crushing and contact are unresolved.'},
      'sweeps':{'bottom_skin_load_share':list(ALPHA),'screening_factors':list(SFS),'source_load_case_count':len(cases)},
      'critical_case':{'rope_tension_per_strand_n':critical['rope_tension_per_strand_n'],
        'block_reaction_factor':critical['block_reaction_factor'],'load_imbalance_fraction':critical['load_imbalance_fraction'],
        'imbalance_direction':critical['imbalance_direction'],'max_m5_bolt_resultant_n':load,
        'share_scenarios_sf2':special},
      'legacy_16mm_envelope_comparison':{'nominal_demand_if_misread_as_solid_16mm_mpa':old_16,
        'bottom_skin_only_nominal_demand_mpa':special['1.0']['bottom_nominal_tearout_demand_mpa'],
        'ratio_bottom_skin_to_16mm_envelope':special['1.0']['bottom_nominal_tearout_demand_mpa']/old_16,
        'warning':'The 16mm outside depth spans a hollow cavity and is not a valid single wall thickness.'},
      'rows':rows,'case_count':len(rows),
      'authorizations':{'physical_skin_gauges_verified':False,'top_bottom_load_share_verified':False,
        'crush_sleeve_selected':False,'m5_tearout_capacity_verified':False,'m5_bearing_capacity_verified':False,
        'bolt_bending_checked':False,'structural_release':False,'loaded_motion_authorized':False,
        'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
      'limitations':['Skin thicknesses are sampled from the Blender proxy only and are not physical gauges.',
        'The source cable tensions and block reaction multipliers are hypothetical sensitivity values.',
        'Top/bottom skin load sharing is unknown; proportional sharing is an idealized comparison, not credited capacity.',
        'No crush sleeve exists in the current scene; bolt preload may locally crush the hollow beam.',
        'The 12mm internal gap can create bolt bending and panel bending that are not included.',
        'No material allowables, tear-out capacity, local buckling, block shear, fatigue, nonlinear contact or FEA are included.'],
      'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))}}
    REPORT.parent.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    fields=list(rows[0])
    with CSV.open('w',newline='',encoding='utf-8') as f:
      w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    print(json.dumps({'status':report['status'],'case_count':len(rows),'top_skin_mm':tt,'bottom_skin_mm':tb,
      'critical_load_n':load,'critical_share_scenarios_sf2':special,'legacy_comparison':report['legacy_16mm_envelope_comparison'],
      'outputs':report['outputs']},indent=2))
if __name__=='__main__':main()
