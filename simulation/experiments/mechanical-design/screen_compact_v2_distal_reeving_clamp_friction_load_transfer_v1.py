#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Parametric friction-clamp and support-boom load-transfer sensitivity screen.

This does not qualify a clamp. It highlights the required preload sensitivity
when the current smooth-beam collar has no positive axial stop.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[3]
RESULTS=ROOT/'simulation/results'
REPORT=RESULTS/'compact_v2_distal_reeving_clamp_friction_load_transfer_v1.json'
CSV=RESULTS/'compact_v2_distal_reeving_clamp_friction_load_transfer_v1.csv'

# Reuse the previous support screen's assumptions only as explicit placeholders.
E_MPA=200_000.0
FY_MPA=250.0
ALLOWABLE_STRESS_MPA=0.60*FY_MPA
BOOM_SECTION_MM=14.0
BOOM_LENGTHS_MM={'extension':251.0,'retraction':451.0}
BOOM_LOCAL_ECCENTRICITY_MM=16.0
ROPE_LINE_TENSIONS_N=(5.0,10.0,25.0,50.0,100.0,250.0)
BLOCK_REACTION_FACTORS=(2.0,4.0,6.0)
LOAD_IMBALANCE_FRACTIONS=(0.0,0.5,1.0)
CLAMP_BOLT_COUNT=4
CLAMP_BOLT_PRELOADS_N=(1000.0,2000.0,3000.0,4000.0,5000.0,6000.0,8000.0)
FRICTION_COEFFICIENTS=(0.08,0.10,0.12,0.16,0.20)
CLAMP_CONTACT_LENGTH_MM=34.0
CLAMP_CONTACT_WIDTH_MM=54.0
CLAMP_CONTACT_FACE_COUNT=2
REACTION_LINE_Y_MM=32.0
DEFLECTION_LIMIT_MM=2.0


def beam_response(length_mm:float, force_n:float, side_mm:float=BOOM_SECTION_MM,
                  eccentricity_mm:float=BOOM_LOCAL_ECCENTRICITY_MM)->dict[str,float]:
    if force_n <= 0.0:
        return {'axial_stress_mpa':0.0,'bending_stress_mpa':0.0,
                'combined_normal_stress_mpa':0.0,'combined_tip_deflection_mm':0.0,
                'end_moment_nmm':0.0}
    area=side_mm**2
    inertia=side_mm**4/12.0
    axial=force_n/area
    moment=force_n*eccentricity_mm
    bending=moment*(side_mm/2.0)/inertia
    delta_axial=force_n*length_mm/(E_MPA*area)
    delta_moment=moment*length_mm**2/(2.0*E_MPA*inertia)
    return {'axial_stress_mpa':axial,'bending_stress_mpa':bending,
            'combined_normal_stress_mpa':axial+bending,
            'combined_tip_deflection_mm':delta_axial+delta_moment,
            'end_moment_nmm':moment}


def rectangle_mean_radius(length_mm:float,width_mm:float,steps:int=301)->float:
    """Midpoint integration of mean radius for a uniformly loaded rectangle."""
    dx=length_mm/steps;dy=width_mm/steps
    total=0.0
    for ix in range(steps):
        x=-length_mm/2.0+(ix+0.5)*dx
        for iy in range(steps):
            y=-width_mm/2.0+(iy+0.5)*dy
            total+=math.hypot(x,y)
    return total/(steps*steps)


R_EFFECTIVE_MM=rectangle_mean_radius(CLAMP_CONTACT_LENGTH_MM,CLAMP_CONTACT_WIDTH_MM)


def friction_capacities(mu:float,preload_per_bolt_n:float)->dict[str,float]:
    total_normal_per_face=CLAMP_BOLT_COUNT*preload_per_bolt_n
    axial=CLAMP_CONTACT_FACE_COUNT*mu*total_normal_per_face
    moment=CLAMP_CONTACT_FACE_COUNT*mu*total_normal_per_face*R_EFFECTIVE_MM
    return {'normal_load_per_contact_face_n':total_normal_per_face,
            'axial_friction_capacity_n':axial,
            'torsional_friction_capacity_nmm':moment}


def required_preload_per_bolt(axial_load_n:float,moment_nmm:float,mu:float)->float:
    """Linear interaction screen; no positive axial stop or torsional key assumed."""
    denominator=CLAMP_CONTACT_FACE_COUNT*mu*CLAMP_BOLT_COUNT
    return axial_load_n/denominator + abs(moment_nmm)/(denominator*R_EFFECTIVE_MM)


def make_cases()->list[dict[str,Any]]:
    rows=[]
    for tension in ROPE_LINE_TENSIONS_N:
        for factor in BLOCK_REACTION_FACTORS:
            nominal_block_reaction=tension*factor
            for imbalance in LOAD_IMBALANCE_FRACTIONS:
                directions=('balanced',) if imbalance==0.0 else ('extension_heavy','retraction_heavy')
                for direction in directions:
                    if direction=='balanced':
                        ext_force=nominal_block_reaction
                        ret_force=nominal_block_reaction
                    elif direction=='extension_heavy':
                        ext_force=nominal_block_reaction*(1.0+imbalance)
                        ret_force=nominal_block_reaction*(1.0-imbalance)
                    else:
                        ext_force=nominal_block_reaction*(1.0-imbalance)
                        ret_force=nominal_block_reaction*(1.0+imbalance)
                    # Conservative first-pass assumption: both fixed-block resultants
                    # act in the same axial direction and enter the same root clamp.
                    total_axial=ext_force+ret_force
                    root_torsion=abs(ext_force-ret_force)*REACTION_LINE_Y_MM
                    ext=beam_response(BOOM_LENGTHS_MM['extension'],ext_force)
                    ret=beam_response(BOOM_LENGTHS_MM['retraction'],ret_force)
                    worst_branch='extension' if ext['combined_tip_deflection_mm']>=ret['combined_tip_deflection_mm'] else 'retraction'
                    worst=ext if worst_branch=='extension' else ret
                    required_by_mu={f'{mu:.2f}':required_preload_per_bolt(total_axial,root_torsion,mu)
                                    for mu in FRICTION_COEFFICIENTS}
                    row={
                        'rope_tension_per_strand_n':tension,
                        'block_reaction_factor':factor,
                        'nominal_single_block_reaction_n':nominal_block_reaction,
                        'load_imbalance_fraction':imbalance,
                        'imbalance_direction':direction,
                        'extension_block_reaction_n':ext_force,
                        'retraction_block_reaction_n':ret_force,
                        'total_clamp_axial_reaction_n':total_axial,
                        'root_clamp_torsion_nmm':root_torsion,
                        'extension_boom_deflection_mm':ext['combined_tip_deflection_mm'],
                        'retraction_boom_deflection_mm':ret['combined_tip_deflection_mm'],
                        'worst_support_branch':worst_branch,
                        'worst_support_deflection_mm':worst['combined_tip_deflection_mm'],
                        'worst_support_combined_stress_mpa':max(ext['combined_normal_stress_mpa'],ret['combined_normal_stress_mpa']),
                        'passes_2mm_boom_deflection_screen':worst['combined_tip_deflection_mm']<=DEFLECTION_LIMIT_MM,
                        'passes_150mpa_placeholder_stress_screen':max(ext['combined_normal_stress_mpa'],ret['combined_normal_stress_mpa'])<=ALLOWABLE_STRESS_MPA,
                        'required_preload_per_bolt_n_by_friction':required_by_mu,
                    }
                    # Reference utilizations under an illustrative, not selected, clamp setup.
                    for mu in (0.08,0.12,0.20):
                        for preload in (4000.0,6000.0):
                            caps=friction_capacities(mu,preload)
                            util=(total_axial/caps['axial_friction_capacity_n']+
                                  root_torsion/caps['torsional_friction_capacity_nmm'])
                            row[f'linear_friction_utilization_mu{mu:.2f}_preload{int(preload/1000)}kn']=util
                    rows.append(row)
    return rows


def main():
    rows=make_cases()
    by_key={(r['rope_tension_per_strand_n'],r['block_reaction_factor'],r['load_imbalance_fraction'],r['imbalance_direction']):r for r in rows}
    def get(t,f,d,dir='balanced'):
        return by_key[(float(t),float(f),float(d),dir)]
    ref100=get(100,6,0)
    ref250=get(250,6,0)
    ref250half=get(250,6,0.5,'retraction_heavy')
    ref250unbal=get(250,6,1,'retraction_heavy')
    report={
      'schema_version':'1.0',
      'study':'compact_v2_distal_reeving_clamp_friction_load_transfer_v1',
      'status':'PARAMETRIC_CLAMP_FRICTION_AND_ROOT_SUPPORT_LOAD_SCREEN_ONLY',
      'geometry_assumptions':{
        'clamp_bolt_count':CLAMP_BOLT_COUNT,
        'nominal_fastener_label':'M6 placeholders; grade and proof strength not selected',
        'contact_faces_count':CLAMP_CONTACT_FACE_COUNT,
        'contact_patch_mm':[CLAMP_CONTACT_LENGTH_MM,CLAMP_CONTACT_WIDTH_MM],
        'uniform_pressure_mean_friction_radius_mm':R_EFFECTIVE_MM,
        'load_line_offset_from_clamp_centre_mm':REACTION_LINE_Y_MM,
        'support_booms':{'section_mm':[BOOM_SECTION_MM,BOOM_SECTION_MM],
                         'lengths_mm':BOOM_LENGTHS_MM,
                         'local_rope_lane_eccentricity_mm':BOOM_LOCAL_ECCENTRICITY_MM},
      },
      'model_assumptions':{
        'support_boom_model':'Euler-Bernoulli cantilever with axial force and eccentric end moment',
        'elastic_modulus_mpa_placeholder':E_MPA,
        'yield_strength_mpa_placeholder':FY_MPA,
        'allowable_stress_screen_mpa_placeholder':ALLOWABLE_STRESS_MPA,
        'boom_deflection_screen_limit_mm':DEFLECTION_LIMIT_MM,
        'block_reaction_factors_are_sensitivity_cases_not_derived_loads':list(BLOCK_REACTION_FACTORS),
        'load_imbalance_definition':'Rext=Rnom*(1+d), Rret=Rnom*(1-d), mirrored for retraction-heavy; total axial clamp load remains 2*Rnom',
        'force_vector_assumption':'Both fixed-block resultant forces act in the same axial direction; the resulting clamp torque is the difference of reactions times the 32mm lane-centre offset.',
        'friction_model':'Two rectangular contact faces, uniform normal-pressure assumption, Coulomb friction, translation-plus-torsion linear interaction.',
        'friction_interaction':'U = F/F_axial_capacity + |Mz|/M_torsion_capacity; U<=1 is only an idealized screen, not a joint qualification.',
        'contact_pressure_assumption':'The total bolt preload is treated as normal load on each of the two clamp contact faces; cap/side-contact pressure is not separately solved.',
      },
      'sweeps':{'rope_tension_per_strand_n':list(ROPE_LINE_TENSIONS_N),
        'block_reaction_factors':list(BLOCK_REACTION_FACTORS),
        'load_imbalance_fractions':list(LOAD_IMBALANCE_FRACTIONS),
        'friction_coefficients':list(FRICTION_COEFFICIENTS),
        'illustrative_preload_per_bolt_n':list(CLAMP_BOLT_PRELOADS_N)},
      'summary':{
        '100n_per_strand_6t_balanced':{
          'max_boom_deflection_mm':ref100['worst_support_deflection_mm'],
          'max_boom_stress_mpa':ref100['worst_support_combined_stress_mpa'],
          'clamp_axial_load_n':ref100['total_clamp_axial_reaction_n'],
          'clamp_torsion_nmm':ref100['root_clamp_torsion_nmm'],
          'required_preload_per_bolt_at_mu0p12_n':ref100['required_preload_per_bolt_n_by_friction']['0.12'],
        },
        '250n_per_strand_6t_balanced':{
          'max_boom_deflection_mm':ref250['worst_support_deflection_mm'],
          'max_boom_stress_mpa':ref250['worst_support_combined_stress_mpa'],
          'clamp_axial_load_n':ref250['total_clamp_axial_reaction_n'],
          'clamp_torsion_nmm':ref250['root_clamp_torsion_nmm'],
          'required_preload_per_bolt_at_mu0p12_n':ref250['required_preload_per_bolt_n_by_friction']['0.12'],
        },
        '250n_per_strand_6t_half_imbalance_retraction_heavy':{
          'retraction_boom_reaction_n':ref250half['retraction_block_reaction_n'],
          'retraction_boom_deflection_mm':ref250half['retraction_boom_deflection_mm'],
          'clamp_axial_load_n':ref250half['total_clamp_axial_reaction_n'],
          'clamp_torsion_nmm':ref250half['root_clamp_torsion_nmm'],
          'required_preload_per_bolt_at_mu0p12_n':ref250half['required_preload_per_bolt_n_by_friction']['0.12'],
        },
        '250n_per_strand_6t_one_side_heavy_retraction':{
          'retraction_boom_reaction_n':ref250unbal['retraction_block_reaction_n'],
          'retraction_boom_deflection_mm':ref250unbal['retraction_boom_deflection_mm'],
          'retraction_boom_stress_mpa':ref250unbal['worst_support_combined_stress_mpa'],
          'clamp_axial_load_n':ref250unbal['total_clamp_axial_reaction_n'],
          'clamp_torsion_nmm':ref250unbal['root_clamp_torsion_nmm'],
          'required_preload_per_bolt_at_mu0p12_n':ref250unbal['required_preload_per_bolt_n_by_friction']['0.12'],
        },
      },
      'limitations':[
        'This screen exposes the friction dependence of the smooth-beam clamp; no positive axial stop or key is present in the current CAD concept.',
        'No bolt grade, proof strength, thread engagement, torque/preload relationship, lubrication, surface finish, coating or friction coefficient has been selected.',
        'The two-contact-face uniform-pressure assumption is idealized; the clamp cap and side-cheek bending, contact pressure distribution, prying and load sharing are not modeled.',
        'The linear translation-plus-torsion interaction is a screening approximation, not a validated friction-joint design rule.',
        'The actual continuous-rope path, sheave wrap angles, fleet angle, rope tension and block reaction vectors are not yet defined; factors 2/4/6 are sensitivity multipliers only.',
        'The two fixed-block forces are assumed to act in the same axial direction; the real sign and vector directions must be extracted from the final continuous rope topology.',
        'The 14mm boom screen omits shear, torsion, local plate/joint stress, buckling, dynamic shock, fatigue, welds, bolts and chassis flexibility.',
        'Generic steel E=200GPa and yield strength 250MPa are placeholders; no material or fastener selection is made.',
        'No FEA, loaded motion, structural qualification, manufacturing release or vehicle lifting is authorized.',
      ],
      'authorizations':{'positive_axial_stop_designed':False,'bolt_grade_selected':False,
        'bolt_preload_selected':False,'friction_coefficient_measured':False,
        'continuous_rope_load_vector_derived':False,'support_reaction_verified':False,
        'support_section_selected':False,'structural_release':False,
        'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,
        'manufacturing_release_authorized':False},
      'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))},
      'case_count':len(rows),
    }
    RESULTS.mkdir(parents=True,exist_ok=True)
    REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    fields=['rope_tension_per_strand_n','block_reaction_factor','nominal_single_block_reaction_n',
      'load_imbalance_fraction','imbalance_direction','extension_block_reaction_n','retraction_block_reaction_n',
      'total_clamp_axial_reaction_n','root_clamp_torsion_nmm','extension_boom_deflection_mm',
      'retraction_boom_deflection_mm','worst_support_branch','worst_support_deflection_mm',
      'worst_support_combined_stress_mpa','passes_2mm_boom_deflection_screen',
      'passes_150mpa_placeholder_stress_screen']
    for mu in (0.08,0.10,0.12,0.16,0.20):fields.append(f'required_preload_per_bolt_mu{mu:.2f}_n')
    for mu in (0.08,0.12,0.20):
      for preload in (4000.0,6000.0):fields.append(f'linear_friction_utilization_mu{mu:.2f}_preload{int(preload/1000)}kn')
    with CSV.open('w',newline='',encoding='utf-8') as f:
      w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
      for row in rows:
        flat={k:v for k,v in row.items() if k in fields}
        for mu in FRICTION_COEFFICIENTS:flat[f'required_preload_per_bolt_mu{mu:.2f}_n']=row['required_preload_per_bolt_n_by_friction'][f'{mu:.2f}']
        w.writerow(flat)
    print(json.dumps({'status':report['status'],'case_count':len(rows),'effective_friction_radius_mm':R_EFFECTIVE_MM,
      'summary':report['summary'],'outputs':[str(REPORT),str(CSV)]},indent=2))

if __name__=='__main__':main()
