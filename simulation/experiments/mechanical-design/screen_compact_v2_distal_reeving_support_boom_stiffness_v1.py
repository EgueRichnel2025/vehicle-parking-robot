#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""First-order stiffness screen for the distal reeving fixed-block support booms.

The support booms run axially from the root return station to the two fixed
pulley blocks. The block force is assumed parallel to the boom axis but offset
by a 16mm lateral eccentricity. This produces axial stress plus a constant
end-moment bending approximation. It is not a structural or fatigue design.
"""
from __future__ import annotations
import csv,json,math
from pathlib import Path
from typing import Any
ROOT=Path(__file__).resolve().parents[3]
RESULTS=ROOT/'simulation/results'
REPORT=RESULTS/'compact_v2_distal_reeving_support_boom_stiffness_v1.json'
CSV=RESULTS/'compact_v2_distal_reeving_support_boom_stiffness_sweep_v1.csv'

E=200000.0                 # N/mm², generic steel modulus placeholder
FY=250.0                   # MPa, placeholder yield strength, not a material selection
ALLOWABLE=0.60*FY          # MPa, first-pass screen only
MAX_DEFLECTIONS=(1.0,2.0)  # mm, chosen concept-screen displacement limits
LENGTHS={'extension':251.0,'retraction':451.0}
ECCENTRICITY=16.0           # mm, estimated block/sheave lane offset from boom neutral axis
LINE_TENSIONS=(5.0,10.0,25.0,50.0,100.0,250.0)  # N per rope strand, illustrative load sweep
REACTION_FACTORS=(2.0,4.0,6.0)                   # approximate strand-resultant multipliers
PARALLEL_BOOMS=(1,2,4)
SQUARE_SECTIONS=(8.0,10.0,12.0,14.0,16.0,18.0,20.0,25.0,30.0,35.0,40.0)

def beam_response(length_mm:float,side_mm:float,force_n:float,ecc_mm:float=ECCENTRICITY)->dict[str,float]:
    area=side_mm**2
    inertia=side_mm**4/12.0
    c=side_mm/2.0
    axial_stress=force_n/area
    moment_nmm=force_n*ecc_mm
    bending_stress=moment_nmm*c/inertia
    total_normal_stress=axial_stress+bending_stress
    axial_deflection=force_n*length_mm/(E*area)
    end_moment_deflection=moment_nmm*length_mm**2/(2.0*E*inertia)
    total_deflection=axial_deflection+end_moment_deflection
    return {'area_mm2':area,'second_moment_mm4':inertia,'axial_stress_mpa':axial_stress,
            'bending_stress_mpa':bending_stress,'combined_normal_stress_mpa':total_normal_stress,
            'axial_deflection_mm':axial_deflection,'eccentric_moment_deflection_mm':end_moment_deflection,
            'combined_tip_deflection_mm':total_deflection,'end_moment_nmm':moment_nmm}

def minimum_square_side(length_mm:float,force_n:float,deflection_limit_mm:float)->float:
    lo,hi=1.0,200.0
    for _ in range(80):
        mid=(lo+hi)/2.0
        if beam_response(length_mm,mid,force_n)['combined_tip_deflection_mm']<=deflection_limit_mm:hi=mid
        else:lo=mid
    return hi

def build_report()->tuple[dict[str,Any],list[dict[str,Any]]]:
    rows=[]
    for support_name,length in LENGTHS.items():
        for tension in LINE_TENSIONS:
            for reaction_factor in REACTION_FACTORS:
                total_block_reaction=tension*reaction_factor
                for n_booms in PARALLEL_BOOMS:
                    per_boom=total_block_reaction/n_booms
                    for side in SQUARE_SECTIONS:
                        resp=beam_response(length,side,per_boom)
                        rows.append({'support':support_name,'cantilever_span_mm':length,
                          'rope_tension_per_strand_n':tension,'block_reaction_factor':reaction_factor,
                          'total_block_reaction_n':total_block_reaction,'parallel_boom_count':n_booms,
                          'load_per_boom_n':per_boom,'square_section_side_mm':side,
                          **resp,'passes_150mpa_allowable':resp['combined_normal_stress_mpa']<=ALLOWABLE,
                          'passes_1mm_deflection':resp['combined_tip_deflection_mm']<=1.0,
                          'passes_2mm_deflection':resp['combined_tip_deflection_mm']<=2.0})
    # Explicit reference cases using the current single 8x8 boom envelope.
    ref=[]
    for support_name,length in LENGTHS.items():
        for tension in LINE_TENSIONS:
            for factor in REACTION_FACTORS:
                p=tension*factor
                r=beam_response(length,8.0,p)
                ref.append({'support':support_name,'span_mm':length,'tension_per_strand_n':tension,
                            'reaction_factor':factor,'block_reaction_n':p,'single_8x8_boom':r,
                            'passes_stress':r['combined_normal_stress_mpa']<=ALLOWABLE,
                            'passes_1mm_deflection':r['combined_tip_deflection_mm']<=1.0,
                            'passes_2mm_deflection':r['combined_tip_deflection_mm']<=2.0})
    sizing=[]
    for support_name,length in LENGTHS.items():
        for tension in LINE_TENSIONS:
            for factor in REACTION_FACTORS:
                p=tension*factor
                sizing.append({'support':support_name,'span_mm':length,'tension_per_strand_n':tension,
                  'reaction_factor':factor,'total_block_reaction_n':p,
                  'min_square_side_for_1mm_deflection_mm':minimum_square_side(length,p,1.0),
                  'min_square_side_for_2mm_deflection_mm':minimum_square_side(length,p,2.0),
                  'min_square_side_for_150mpa_stress_mm':minimum_square_side_stress(length,p,ALLOWABLE)})
    report={
      'schema_version':'1.0','study':'compact_v2_distal_reeving_support_boom_stiffness_v1',
      'status':'PARAMETRIC_ECCENTRIC_CANTILEVER_STIFFNESS_SCREEN_ONLY',
      'model':{'beam_model':'Euler-Bernoulli cantilever, axial force plus eccentric end moment',
        'modulus_mpa':E,'yield_strength_placeholder_mpa':FY,'allowable_stress_screen_mpa':ALLOWABLE,
        'max_deflection_screen_mm':list(MAX_DEFLECTIONS),'boom_lengths_mm':LENGTHS,
        'block_force_eccentricity_mm':ECCENTRICITY,
        'current_envelope_square_section_mm':[8.0,8.0],
        'reason_for_eccentricity':'sheave/rope lane centre is approximately 16mm away from the support-boom neutral axis in the current package sketch'},
      'load_sweep':{'rope_tension_per_strand_n':list(LINE_TENSIONS),
        'block_reaction_multipliers':list(REACTION_FACTORS),'parallel_boom_counts':list(PARALLEL_BOOMS),
        'square_section_sides_mm':list(SQUARE_SECTIONS)},
      'current_8x8_reference_cases':ref,
      'required_section_sizing':sizing,
      'summary':{
        '8x8_retraction_boom_deflection_at_10n_per_strand_and_6t_reaction_mm':beam_response(LENGTHS['retraction'],8.0,60.0)['combined_tip_deflection_mm'],
        '8x8_retraction_boom_stress_at_10n_per_strand_and_6t_reaction_mpa':beam_response(LENGTHS['retraction'],8.0,60.0)['combined_normal_stress_mpa'],
        '8x8_retraction_boom_deflection_at_25n_per_strand_and_6t_reaction_mm':beam_response(LENGTHS['retraction'],8.0,150.0)['combined_tip_deflection_mm'],
        '8x8_retraction_boom_stress_at_25n_per_strand_and_6t_reaction_mpa':beam_response(LENGTHS['retraction'],8.0,150.0)['combined_normal_stress_mpa'],
        '14x14_retraction_boom_deflection_at_100n_per_strand_and_6t_reaction_mm':beam_response(LENGTHS['retraction'],14.0,600.0)['combined_tip_deflection_mm'],
        '14x14_retraction_boom_combined_stress_at_100n_per_strand_and_6t_reaction_mpa':beam_response(LENGTHS['retraction'],14.0,600.0)['combined_normal_stress_mpa'],
        'first_retraction_case_passing_2mm_with_single_8x8_boom':next((r for r in ref if r['support']=='retraction' and r['passes_2mm_deflection']),None),
      },
      'limitations':[
        'Cable line tension is not yet known; the 5..250N values are illustrative only.',
        'The actual fixed-block reaction vector and distribution among sheaves/booms depend on the final rope path, groove wrap and fleet angles; multipliers 2,4,6 are screening cases, not a calculated load.',
        'The 16mm eccentricity is a current packaging estimate, not measured geometry.',
        'Steel E=200GPa and yield strength 250MPa are placeholders only; no alloy, temper, weld or fastener is selected.',
        'This simple cantilever model omits shear deformation, local plate bending, torsion, buckling, dynamic shock, fatigue, joints, welds, bolts and chassis flexibility.',
        'No structural qualification, FEA, loaded motion or manufacturing release is authorized.',
      ],
      'authorizations':{'support_boom_section_selected':False,'material_selected':False,
        'cable_tension_known':False,'support_reactions_verified':False,'joint_and_fastener_design_complete':False,
        'fea_authorized':False,'loaded_motion_authorized':False,'manufacturing_release_authorized':False},
      'outputs':{'report':str(REPORT.relative_to(ROOT)),'sweep':str(CSV.relative_to(ROOT))},
    }
    return report,rows

def minimum_square_side_stress(length_mm:float,force_n:float,allowable_mpa:float)->float:
    lo,hi=1.0,200.0
    for _ in range(80):
        mid=(lo+hi)/2.0
        if beam_response(length_mm,mid,force_n)['combined_normal_stress_mpa']<=allowable_mpa:hi=mid
        else:lo=mid
    return hi

def main():
    report,rows=build_report();RESULTS.mkdir(parents=True,exist_ok=True)
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    with CSV.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print('STATUS',report['status']);print('MODEL',report['model']);print('SUMMARY',report['summary'])
    print('REPORT',REPORT,'CSV',CSV)
if __name__=='__main__':main()
