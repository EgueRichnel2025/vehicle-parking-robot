#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Estimate bolt-group and tie-strap demand for the positive axial-stop concept."""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
RESULTS=ROOT/'simulation/results'
REPORT=RESULTS/'compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.json'
CSV=RESULTS/'compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.csv'
TENSIONS=(5.0,10.0,25.0,50.0,100.0,250.0)
FACTORS=(2.0,4.0,6.0)
IMBALANCES=(0.0,0.5,1.0)
M5_POINTS=((7.0,-15.0),(7.0,15.0),(31.0,-15.0),(31.0,15.0))
M5_D=5.0
M6_D=6.0
M5_COUNT=4
M6_PER_STRAP=2
STRAP_CROSS_SECTION_MM2=5.0*16.0
STRAP_THICKNESS_MM=5.0
BEAM_BEARING_THICKNESS_MM=16.0
LANE_CENTRE_OFFSET_MM=32.0
M6_THREAD_ENGAGEMENT_MM=8.0
M6_PILOT_D_MM=5.0


def m5_bolt_group(Fx:float,Mz:float)->dict:
    cx=sum(p[0] for p in M5_POINTS)/len(M5_POINTS)
    cy=sum(p[1] for p in M5_POINTS)/len(M5_POINTS)
    pts=[(x-cx,y-cy) for x,y in M5_POINTS]
    J=sum(x*x+y*y for x,y in pts)
    direct=Fx/M5_COUNT
    rows=[]
    for (x,y),point in zip(M5_POINTS,pts):
        rx,ry=point
        tors_x=-Mz*ry/J if J else 0.0
        tors_y=Mz*rx/J if J else 0.0
        qx=direct+tors_x;qy=tors_y
        rows.append({'bolt_xy_root_local_mm':[x,y],'direct_shear_n':direct,
                     'torsion_shear_x_n':tors_x,'torsion_shear_y_n':tors_y,
                     'resultant_shear_n':math.hypot(qx,qy)})
    worst=max(rows,key=lambda r:r['resultant_shear_n'])
    area=math.pi*M5_D*M5_D/4.0
    return {'bolt_pattern_centroid_mm':[cx,cy],'polar_group_sum_mm2':J,
            'direct_shear_per_bolt_n':direct,'bolt_results':rows,
            'maximum_bolt_resultant_n':worst['resultant_shear_n'],
            'maximum_bolt_xy_root_local_mm':worst['bolt_xy_root_local_mm'],
            'maximum_nominal_M5_shank_shear_mpa':worst['resultant_shear_n']/area,
            'maximum_nominal_M5_beam_hole_bearing_mpa':worst['resultant_shear_n']/(M5_D*BEAM_BEARING_THICKNESS_MM)}


def build_rows():
    rows=[]
    for T in TENSIONS:
        for k in FACTORS:
            R=T*k
            for d in IMBALANCES:
                dirs=('balanced',) if d==0 else ('extension_heavy','retraction_heavy')
                for direction in dirs:
                    if direction=='balanced':rext=R;rret=R
                    elif direction=='extension_heavy':rext=R*(1+d);rret=R*(1-d)
                    else:rext=R*(1-d);rret=R*(1+d)
                    fax=rext+rret
                    mz=abs(rext-rret)*LANE_CENTRE_OFFSET_MM
                    group=m5_bolt_group(fax,mz)
                    m6_ext=rext/M6_PER_STRAP;m6_ret=rret/M6_PER_STRAP
                    max_m6=max(m6_ext,m6_ret)
                    m6_area=math.pi*M6_D*M6_D/4.0
                    strap_stress=max(rext,rret)/STRAP_CROSS_SECTION_MM2
                    rows.append({
                      'rope_tension_per_strand_n':T,'block_reaction_factor':k,
                      'nominal_single_block_reaction_n':R,'load_imbalance_fraction':d,
                      'imbalance_direction':direction,'extension_block_reaction_n':rext,
                      'retraction_block_reaction_n':rret,'total_axial_load_to_root_group_n':fax,
                      'root_group_torsion_nmm':mz,
                      'm5_direct_shear_per_bolt_n':group['direct_shear_per_bolt_n'],
                      'm5_max_bolt_resultant_shear_n':group['maximum_bolt_resultant_n'],
                      'm5_bolt_group':group,
                      'm5_max_bolt_shear_stress_mpa':group['maximum_nominal_M5_shank_shear_mpa'],
                      'm5_max_beam_hole_bearing_stress_mpa':group['maximum_nominal_M5_beam_hole_bearing_mpa'],
                      'm6_positive_strap_load_per_screw_n':m6_ext,
                      'm6_negative_strap_load_per_screw_n':m6_ret,
                      'm6_max_screw_shear_n':max_m6,
                      'm6_max_nominal_shank_shear_mpa':max_m6/m6_area,
                      'm6_max_nominal_strap_hole_bearing_mpa':max_m6/(M6_D*STRAP_THICKNESS_MM),
                      'max_nominal_strap_axial_stress_mpa':strap_stress,
                    })
    return rows


def key(rows,T,k,d,direction='balanced'):
    return next(r for r in rows if r['rope_tension_per_strand_n']==T and r['block_reaction_factor']==k and r['load_imbalance_fraction']==d and r['imbalance_direction']==direction)


def main():
    rows=build_rows()
    balanced=key(rows,250.0,6.0,0.0)
    half=key(rows,250.0,6.0,0.5,'retraction_heavy')
    full=key(rows,250.0,6.0,1.0,'retraction_heavy')
    mid=key(rows,100.0,6.0,0.0)
    report={
      'schema_version':'1.0','study':'compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1',
      'status':'PARAMETRIC_POSITIVE_STOP_BOLT_GROUP_DEMAND_SCREEN_ONLY',
      'geometry_assumptions':{'m5_group_points_root_local_mm':[list(p) for p in M5_POINTS],
        'm5_count':M5_COUNT,'m5_nominal_shank_diameter_mm':M5_D,
        'm6_side_screws_per_strap':M6_PER_STRAP,'m6_nominal_shank_diameter_mm':M6_D,
        'm6_nominal_thread_engagement_mm':M6_THREAD_ENGAGEMENT_MM,
        'm6_tap_drill_placeholder_mm':M6_PILOT_D_MM,
        'strap_cross_section_mm2':STRAP_CROSS_SECTION_MM2,
        'beam_bearing_thickness_placeholder_mm':BEAM_BEARING_THICKNESS_MM,
        'strap_bearing_thickness_mm':STRAP_THICKNESS_MM,
        'reaction_lane_centre_offset_mm':LANE_CENTRE_OFFSET_MM},
      'model_assumptions':{
        'root_bolt_group':'Elastic in-plane bolt group with direct shear shared equally and torsional shear proportional to bolt radius.',
        'root_bolt_group_polar_sum':'J = Σ(xi² + yi²) about the four-bolt group centroid.',
        'torsional_shear_vector':'qtx = -Mz*yi/J ; qty = Mz*xi/J.',
        'root_group_load':'Both support-block axial reactions are summed; imbalance creates Mz = |Rext-Rret|*32mm.',
        'm6_screw_load_share':'Each side strap load is divided equally between its two side screws.',
        'bolt_shear_area':'Gross circular shank area; thread-root reduction is not included.',
        'bearing_stress':'Simple load/(nominal diameter × member thickness) estimate.',
        'no_capacity_claim':'No fastener grade, material allowable, joint slip, prying, preload, thread-strip or fatigue capacity is checked.'},
      'sweeps':{'rope_tension_per_strand_n':list(TENSIONS),'block_reaction_factors':list(FACTORS),
        'load_imbalance_fractions':list(IMBALANCES),'direction_cases':['balanced','extension_heavy','retraction_heavy']},
      'summary':{
        '100n_per_strand_6t_balanced':mid,
        '250n_per_strand_6t_balanced':balanced,
        '250n_per_strand_6t_half_imbalance_retraction_heavy':half,
        '250n_per_strand_6t_one_side_heavy_retraction':full,
      },
      'limitations':[
        'Cable tensions and true sheave-block force vectors remain unknown; reaction multipliers 2/4/6 and line tensions 5..250N are sensitivity inputs only.',
        'The actual continuous rope path may create different force directions and load sharing from the same-direction axial resultant assumed here.',
        'Four M5 bolts are assumed to share the in-plane force elastically; clearance, preload, slip, joint contact, bearing nonlinearities and uneven stiffness are omitted.',
        'Two M6 screws per side are assumed to share each tie-strap reaction equally; the actual thread load distribution and local tapped-hole strength are not calculated.',
        'The beam and strap bearing thicknesses and material properties are nominal geometry placeholders.',
        'Gross-shank shear and simple hole-bearing stresses are demand estimates only; no allowable or safety factor is applied.',
        'No thread stripping, proof load, bolt tension, combined stress, fatigue, prying, backing plate bending, local beam/pad stress or FEA is included.',
        'No structural, loaded-motion, vehicle-lifting or manufacturing release is authorized.'
      ],
      'authorizations':{'m5_grade_selected':False,'m6_grade_selected':False,'M5_group_capacity_verified':False,
        'M6_thread_capacity_verified':False,'root_joint_preload_selected':False,'load_vectors_derived_from_rope_topology':False,
        'structural_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
      'case_count':len(rows),'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))},
    }
    RESULTS.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    fields=list(rows[0].keys())
    with CSV.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    print(json.dumps({'status':report['status'],'case_count':len(rows),
      '100N_6T_balanced':{k:mid[k] for k in ('m5_max_bolt_resultant_shear_n','m5_max_bolt_shear_stress_mpa','m6_max_screw_shear_n','m6_max_nominal_shank_shear_mpa')},
      '250N_6T_balanced':{k:balanced[k] for k in ('m5_max_bolt_resultant_shear_n','m5_max_bolt_shear_stress_mpa','m6_max_screw_shear_n','m6_max_nominal_shank_shear_mpa')},
      '250N_6T_half_imbalance':{k:half[k] for k in ('m5_max_bolt_resultant_shear_n','m5_max_bolt_shear_stress_mpa','m6_max_screw_shear_n','m6_max_nominal_shank_shear_mpa')},
      '250N_6T_one_side_heavy':{k:full[k] for k in ('m5_max_bolt_resultant_shear_n','m5_max_bolt_shear_stress_mpa','m6_max_screw_shear_n','m6_max_nominal_shank_shear_mpa')},
      'outputs':[str(REPORT),str(CSV)]},indent=2))

if __name__=='__main__':main()
