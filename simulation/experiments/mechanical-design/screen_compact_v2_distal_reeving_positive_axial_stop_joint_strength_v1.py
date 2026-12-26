#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Demand and geometry sensitivity screen for the positive-axial-stop root joint.

No fastener grade, parent material, allowable or safety factor is selected.
M6 thread pull-out is treated separately from the transverse M6 screw shear
used by the current U-bracket load path.
"""
from __future__ import annotations
import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'simulation/results/compact_v2_distal_reeving_positive_axial_stop_fastener_demand_v1.json'
BUILD=ROOT/'cad/reports/robot/compact_v2_distal_reeving_positive_axial_stop_study_v1.json'
RESULTS=ROOT/'simulation/results'
REPORT=RESULTS/'compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.json'
CSV=RESULTS/'compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1.csv'

# ISO metric coarse basic geometry used for geometric demand sensitivities.
M5_MAJOR=5.0;M5_PITCH=0.8;M5_EXTERNAL_ROOT=M5_MAJOR-1.226869*M5_PITCH
M6_MAJOR=6.0;M6_PITCH=1.0;M6_PITCH_DIAMETER=M6_MAJOR-0.649519*M6_PITCH
M6_EXTERNAL_ROOT=M6_MAJOR-1.226869*M6_PITCH
M5_HOLE=5.5;M6_TAP_DRILL=5.0;M6_STRAP_HOLE=6.5
M5_BACKING_T=4.0;PAD_NOMINAL_T=5.0;M6_STRAP_T=5.0;M6_CHEEK_T=8.0
M6_THREAD_ENGAGEMENTS=(4.0,5.0,6.0,7.0,8.0)
INTERNAL_THREAD_SHEAR_STRENGTHS=(25.0,40.0,50.0,75.0,100.0,150.0,200.0)
THREAD_AXIAL_PRY_LOADS=(100.0,250.0,500.0,750.0,1000.0,1500.0)
SAFETY_FACTORS=(1.5,2.0,3.0)
BEAM_EFFECTIVE_WALL_THICKNESSES=(1.5,2.0,3.0,4.0,16.0)
M5_GROUP_POINTS=((7.0,-15.0),(7.0,15.0),(31.0,-15.0),(31.0,15.0))
M5_BACKING_BOUNDS_X=(-1.0,39.0);M5_BACKING_BOUNDS_Y=(-41.0,41.0)
M6_CHEEK_BOUNDS_X=(100.0,140.0);M6_STRAP_BOUNDS_X=(32.0,140.75)
M6_SCREW_CENTRES_X=(110.0,130.0)
M5_BEAM_START_X=0.0;M5_BEAM_HOLE_X=7.0


def area(d):return math.pi*d*d/4.0

def thread_pullout_capacity(fs_mpa:float,le_mm:float,dm_mm:float=M6_PITCH_DIAMETER)->float:
    # NASA RP-1228: P = pi * dm * Fs * Le / 3; 1/3 is empirical mismatch factor.
    return math.pi*dm_mm*fs_mpa*le_mm/3.0

def required_internal_thread_shear(pry_load_n:float,le_mm:float,sf:float,dm_mm:float=M6_PITCH_DIAMETER)->float:
    return 3.0*pry_load_n*sf/(math.pi*dm_mm*le_mm)

def bearing(load_n:float,d_mm:float,t_mm:float)->float:
    return load_n/(d_mm*t_mm)

def edge_distances():
    backing_m5=min(min(x-M5_BACKING_BOUNDS_X[0],M5_BACKING_BOUNDS_X[1]-x,
                       y-M5_BACKING_BOUNDS_Y[0],M5_BACKING_BOUNDS_Y[1]-y)
                   for x,y in M5_GROUP_POINTS)
    cheek_m6=min(min(x-M6_CHEEK_BOUNDS_X[0],M6_CHEEK_BOUNDS_X[1]-x) for x in M6_SCREW_CENTRES_X)
    strap_m6=min(min(x-M6_STRAP_BOUNDS_X[0],M6_STRAP_BOUNDS_X[1]-x) for x in M6_SCREW_CENTRES_X)
    beam_m5=M5_BEAM_HOLE_X-M5_BEAM_START_X
    return {
      'm5_backing_plate_centerline_to_edge_mm':backing_m5,
      'm5_backing_plate_minimum_1p5d_mm':1.5*M5_MAJOR,
      'm5_backing_plate_margin_to_1p5d_mm':backing_m5-1.5*M5_MAJOR,
      'm5_beam_hole_centerline_to_root_edge_mm':beam_m5,
      'm5_beam_minimum_1p5d_mm':1.5*M5_MAJOR,
      'm5_beam_margin_to_1p5d_mm':beam_m5-1.5*M5_MAJOR,
      'm6_cheek_tap_hole_centerline_to_edge_mm':cheek_m6,
      'm6_cheek_minimum_1p5d_mm':1.5*M6_MAJOR,
      'm6_cheek_margin_to_1p5d_mm':cheek_m6-1.5*M6_MAJOR,
      'm6_strap_clearance_hole_centerline_to_edge_mm':strap_m6,
      'm6_strap_minimum_1p5d_mm':1.5*M6_STRAP_HOLE,
      'm6_strap_margin_to_1p5d_mm':strap_m6-1.5*M6_STRAP_HOLE,
      'm6_screw_pitch_mm':M6_SCREW_CENTRES_X[1]-M6_SCREW_CENTRES_X[0],
      'm6_screw_pitch_over_nominal_diameter':(M6_SCREW_CENTRES_X[1]-M6_SCREW_CENTRES_X[0])/M6_MAJOR,
      'm6_nominal_4d_pitch_mm':4.0*M6_MAJOR,
    }

def summarize_case(row):
    m5=row['m5_max_bolt_resultant_shear_n'];m6=row['m6_max_screw_shear_n']
    # Conservative single-shear demand; report both plain shank and thread-root areas.
    m5_gross=m5/area(M5_MAJOR);m5_root=m5/area(M5_EXTERNAL_ROOT)
    m6_gross=m6/area(M6_MAJOR);m6_root=m6/area(M6_EXTERNAL_ROOT)
    m5_backing=bearing(m5,M5_MAJOR,M5_BACKING_T)
    m5_pad=bearing(m5,M5_MAJOR,PAD_NOMINAL_T)
    strap_tension=max(row['extension_block_reaction_n'],row['retraction_block_reaction_n'])
    strap_gross_area=16.0*5.0
    strap_net_area=(16.0-M6_STRAP_HOLE)*5.0
    strap_gross=strap_tension/strap_gross_area
    strap_net=strap_tension/strap_net_area
    m6_strap_bearing=bearing(m6,M6_MAJOR,M6_STRAP_T)
    m6_cheek_bearing=bearing(m6,M6_MAJOR,M6_CHEEK_T)
    backing_net_width=82.0-2.0*M5_HOLE
    backing_net_area=backing_net_width*M5_BACKING_T
    backing_net= row['total_axial_load_to_root_group_n']/backing_net_area
    return {
      'rope_tension_per_strand_n':row['rope_tension_per_strand_n'],
      'block_reaction_factor':row['block_reaction_factor'],
      'load_imbalance_fraction':row['load_imbalance_fraction'],
      'imbalance_direction':row['imbalance_direction'],
      'total_root_group_shear_n':row['total_axial_load_to_root_group_n'],
      'root_group_torsion_nmm':row['root_group_torsion_nmm'],
      'm5_max_bolt_shear_n':m5,
      'm5_gross_shank_single_shear_mpa':m5_gross,
      'm5_thread_root_single_shear_mpa':m5_root,
      'm5_backing_plate_hole_bearing_mpa':m5_backing,
      'm5_adapter_pad_hole_bearing_mpa':m5_pad,
      'm5_beam_hole_bearing_by_effective_wall_mpa':{str(t):bearing(m5,M5_MAJOR,t) for t in BEAM_EFFECTIVE_WALL_THICKNESSES},
      'm6_max_side_screw_shear_n':m6,
      'm6_gross_shank_single_shear_mpa':m6_gross,
      'm6_thread_root_single_shear_mpa':m6_root,
      'm6_strap_hole_bearing_mpa':m6_strap_bearing,
      'm6_cheek_hole_bearing_mpa':m6_cheek_bearing,
      'max_strap_axial_load_n':strap_tension,
      'strap_gross_axial_stress_mpa':strap_gross,
      'strap_net_axial_stress_mpa':strap_net,
      'backing_plate_net_section_stress_mpa':backing_net,
    }

def main():
    demands=json.loads(SOURCE.read_text(encoding='utf-8'))
    build=json.loads(BUILD.read_text(encoding='utf-8'))
    cases=[]
    # Preserve all 90 source rows by reconstructing the same reaction patterns.
    Tvals=demands['sweeps']['rope_tension_per_strand_n'];factors=demands['sweeps']['block_reaction_factors'];imbals=demands['sweeps']['load_imbalance_fractions']
    for T in Tvals:
      for factor in factors:
       R=T*factor
       for imbalance in imbals:
        dirs=('balanced',) if imbalance==0 else ('extension_heavy','retraction_heavy')
        for direction in dirs:
         if direction=='balanced':rext=R;rret=R
         elif direction=='extension_heavy':rext=R*(1+imbalance);rret=R*(1-imbalance)
         else:rext=R*(1-imbalance);rret=R*(1+imbalance)
         # Rebuild bolt group loads with the same centroid/polar sum used by the source screen.
         total=rext+rret;mz=abs(rext-rret)*32.0
         cx=sum(x for x,y in M5_GROUP_POINTS)/4;cy=sum(y for x,y in M5_GROUP_POINTS)/4
         J=sum((x-cx)**2+(y-cy)**2 for x,y in M5_GROUP_POINTS)
         resultants=[]
         for x,y in M5_GROUP_POINTS:
            rx=x-cx;ry=y-cy;qd=total/4.0
            qx=qd-mz*ry/J if J else qd
            qy=mz*rx/J if J else 0.0
            resultants.append(math.hypot(qx,qy))
         m5max=max(resultants);m6max=max(rext,rret)/2.0
         src={'rope_tension_per_strand_n':T,'block_reaction_factor':factor,
           'load_imbalance_fraction':imbalance,'imbalance_direction':direction,
           'total_axial_load_to_root_group_n':total,'root_group_torsion_nmm':mz,
           'm5_max_bolt_resultant_shear_n':m5max,'m6_max_screw_shear_n':m6max,
           'extension_block_reaction_n':rext,'retraction_block_reaction_n':rret}
         cases.append(summarize_case(src))
    max_bal=next(r for r in cases if r['rope_tension_per_strand_n']==250 and r['block_reaction_factor']==6 and r['load_imbalance_fraction']==0)
    max_half=next(r for r in cases if r['rope_tension_per_strand_n']==250 and r['block_reaction_factor']==6 and r['load_imbalance_fraction']==0.5 and r['imbalance_direction']=='retraction_heavy')
    max_full=next(r for r in cases if r['rope_tension_per_strand_n']==250 and r['block_reaction_factor']==6 and r['load_imbalance_fraction']==1 and r['imbalance_direction']=='retraction_heavy')
    edge=edge_distances()
    thread_rows=[]
    for le in M6_THREAD_ENGAGEMENTS:
      for fs in INTERNAL_THREAD_SHEAR_STRENGTHS:
       thread_rows.append({'effective_engagement_mm':le,'internal_material_shear_strength_mpa':fs,
         'NASA_RP1228_idealized_pullout_capacity_per_screw_n':thread_pullout_capacity(fs,le)})
    pry_rows=[]
    for le in M6_THREAD_ENGAGEMENTS:
      for load in THREAD_AXIAL_PRY_LOADS:
       for sf in SAFETY_FACTORS:
        pry_rows.append({'hypothetical_axial_separation_load_per_screw_n':load,'effective_engagement_mm':le,
          'screening_safety_factor':sf,'required_internal_material_shear_strength_mpa':required_internal_thread_shear(load,le,sf)})
    # Reference demand/required-strength values for the one-side-heavy case.
    summary={
      '250n_per_strand_6t_balanced':max_bal,
      '250n_per_strand_6t_half_imbalance_retraction_heavy':max_half,
      '250n_per_strand_6t_one_side_heavy_retraction':max_full,
      'm6_thread_pullout_le8mm_capacity_at_assumed_material_shear_strength_mpa':{
        str(fs):thread_pullout_capacity(fs,8.0) for fs in INTERNAL_THREAD_SHEAR_STRENGTHS},
      'm6_thread_pullout_required_material_shear_strength_for_hypothetical_1500n_axial_pry_load_per_screw_mpa':{
        str(sf):required_internal_thread_shear(1500,8.0,sf) for sf in SAFETY_FACTORS},
      'm6_transverse_shear_vs_tapped_thread_pullout_note':'Calculated axial support reaction is transverse to M6 screw axes; M6 screw shear and strap/cheek bearing govern the current idealized load path. Thread pull-out only applies to an axial separation/prying component along screw axes, which is not yet derived.',
    }
    result={
      'schema_version':'1.0','study':'compact_v2_distal_reeving_positive_axial_stop_joint_strength_v1',
      'status':'PARAMETRIC_JOINT_DEMAND_AND_THREAD_PULL_OUT_SCREEN_ONLY',
      'source_fastener_demand_report':str(SOURCE.relative_to(ROOT)),
      'source_positive_stop_build_report':str(BUILD.relative_to(ROOT)),
      'geometry_assumptions':{'m5_nominal_major_diameter_mm':M5_MAJOR,'m5_basic_pitch_mm':M5_PITCH,
        'm5_basic_external_thread_root_diameter_mm':M5_EXTERNAL_ROOT,'m5_clearance_hole_mm':M5_HOLE,
        'm6_nominal_major_diameter_mm':M6_MAJOR,'m6_basic_pitch_mm':M6_PITCH,
        'm6_basic_external_thread_root_diameter_mm':M6_EXTERNAL_ROOT,
        'm6_basic_internal_pitch_diameter_mm':M6_PITCH_DIAMETER,'m6_tap_drill_mm':M6_TAP_DRILL,
        'm6_strap_clearance_hole_mm':M6_STRAP_HOLE,'m5_backing_plate_thickness_mm':M5_BACKING_T,
        'pad_nominal_plate_thickness_mm':PAD_NOMINAL_T,'m6_strap_thickness_mm':M6_STRAP_T,
        'm6_cheek_thickness_mm':M6_CHEEK_T,'beam_effective_wall_thickness_sensitivity_mm':list(BEAM_EFFECTIVE_WALL_THICKNESSES),
        'm6_side_screws_per_strap':2,'m5_root_bolts':4,'edge_distances_mm':edge},
      'model_assumptions':{
        'M5_and_M6_screw_shear':'Single-shear conservative nominal demand; both gross shank and basic external thread-root area are shown because shear-plane/thread runout details are not selected.',
        'M5_root_group':'Recomputed with the same four-hole coordinates, centroid and elastic direct-plus-torsional shear model as the prior demand study.',
        'M6_side_group':'Each strap reaction split equally between its two screws; screw axis is Y and load direction is X.',
        'bearing':'Nominal F/(d*t) screen; no edge tear-out, ovalization, plate bending or local nonlinear contact.',
        'net_sections':'Axial net-area proxies use the current rectangular strap/backing plate envelopes and subtract the modeled clearance-hole width.',
        'M6_internal_thread_pullout':'NASA RP-1228 approximation P=pi*dm*Fs*Le/3; dm is basic M6x1 pitch diameter and 1/3 is empirical thread-mismatch factor.',
        'thread_pullout_load_case':'Separate axial screw-separation/prying sensitivity, not the calculated transverse M6 screw shear reaction.',
        'materials':'No material shear strength or allowable is assigned; values are sensitivity axes only.',
        'safety_factor':'1.5/2/3 values are used only to back-calculate required material shear strength for hypothetical axial-pry loads; they are not applied to the transverse shear demand tables.'},
      'edge_distance_guidance':{'source':'NASA RP-1228, Fastener Design Manual, section Fastener Edge Distance and Spacing',
        'minimum_centerline_to_edge_diameter_ratio':1.5,'nominal_centerline_to_edge_diameter_ratio':2.0,
        'm5_backing_plate_passes_1p5d':edge['m5_backing_plate_margin_to_1p5d_mm']>=-0.02,
        'm5_beam_root_hole_below_1p5d':edge['m5_beam_margin_to_1p5d_mm']<0,
        'm6_cheek_passes_1p5d':edge['m6_cheek_margin_to_1p5d_mm']>=-0.02,
        'm6_strap_passes_1p5d':edge['m6_strap_margin_to_1p5d_mm']>=-0.02,
        'm6_pitch_below_nominal_4d':edge['m6_screw_pitch_mm']<edge['m6_nominal_4d_pitch_mm']},
      'sweeps':{'effective_m6_thread_engagement_mm':list(M6_THREAD_ENGAGEMENTS),
        'assumed_internal_material_shear_strength_mpa':list(INTERNAL_THREAD_SHEAR_STRENGTHS),
        'hypothetical_axial_pry_load_per_m6_screw_n':list(THREAD_AXIAL_PRY_LOADS),
        'pry_screen_safety_factors':list(SAFETY_FACTORS)},
      'summary':summary,'per_case_joint_demands':cases,
      'm6_thread_pullout_sensitivity':thread_rows,'m6_hypothetical_axial_pry_required_strength':pry_rows,
      'limitations':[
        'The true continuous rope topology and force vectors do not exist yet; all rope tensions/reaction multipliers remain sensitivity cases rather than design loads.',
        'M6 screws are loaded transversely by the current idealized tie-strap force path. No prying or screw-axis tension component has been derived; thread pull-out is therefore a separate hypothetical sensitivity only.',
        'The NASA RP-1228 pull-out formula is an approximate empirical equation, not a substitute for thread-class-specific stripping analysis or a qualified joint calculation.',
        'Basic ISO metric thread dimensions are used for geometry only; no thread class, tolerance, tap quality, actual engagement length or runout allowance is specified.',
        'The nominal 8mm M6 engagement equals the CAD cheek thickness and is an upper-bound concept value; real effective full-thread engagement can be shorter due to chamfer and incomplete first/last threads.',
        'The M5 beam root hole centre is 7mm from the beam proxy end, below the NASA 1.5D minimum guideline of 7.5mm for a nominal 5mm fastener; the beam is a proxy and local reinforcement/edge geometry must be addressed.',
        'The M6 screw pitch is 20mm (3.33D), below the NASA 4D nominal spacing guidance of 24mm; this is flagged for joint-layout review, not treated as an automatic failure.',
        'Gross and thread-root bolt shear stresses are demand-only estimates; no fastener allowables, combined shear/tension interaction, preload or fatigue is checked.',
        'Bearing and net-section estimates use simplified rectangular geometry; actual hollow beam walls, pad material and bracket formed details are not established.',
        'No tear-out, block shear, pull-through, local bending, prying, weld, corrosion, fatigue, FEA, structural release or manufacturing release is included.'
      ],
      'authorizations':{'m5_grade_selected':False,'m6_grade_selected':False,'m5_joint_capacity_verified':False,
        'm6_screw_shear_capacity_verified':False,'m6_thread_pullout_capacity_verified':False,
        'beam_material_or_wall_thickness_verified':False,'rope_load_vectors_derived':False,
        'structural_release':False,'loaded_motion_authorized':False,'vehicle_lifting_authorized':False,'manufacturing_release_authorized':False},
      'outputs':{'report':str(REPORT.relative_to(ROOT)),'csv':str(CSV.relative_to(ROOT))},
      'case_count':len(cases),'m6_pullout_case_count':len(thread_rows),'m6_pry_strength_case_count':len(pry_rows),
    }
    RESULTS.mkdir(parents=True,exist_ok=True);REPORT.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    fields=[k for k,v in cases[0].items() if not isinstance(v,dict)]
    with CSV.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows([{k:v for k,v in row.items() if k in fields} for row in cases])
    print(json.dumps({'status':result['status'],'case_count':len(cases),'edge_distances':edge,
      'maximum_sensitivity_cases':{'balanced':max_bal,'half_imbalance':max_half,'one_side_heavy':max_full},
      'm6_pullout_at_8mm':summary['m6_thread_pullout_le8mm_capacity_at_assumed_material_shear_strength_mpa'],
      'm6_required_Fs_at_1500N_pry_load':summary['m6_thread_pullout_required_material_shear_strength_for_hypothetical_1500n_axial_pry_load_per_screw_mpa'],
      'outputs':[str(REPORT),str(CSV)]},indent=2))

if __name__=='__main__':main()
