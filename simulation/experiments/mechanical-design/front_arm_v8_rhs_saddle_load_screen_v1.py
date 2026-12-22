#!/usr/bin/env python3
"""Comparative first-order attachment screen for the V8 U-saddle; not a weld-code design."""
from __future__ import annotations
import csv, json, math
from pathlib import Path
ROOT=Path('/media/richnel/Richnel_disque/Projet/vehicle-parking-robot')
CAD=ROOT/'cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept.json'
VALIDATION=ROOT/'cad/reports/robot/front_arm_v8_rhs_wraparound_saddle_concept_validation.json'
V7_SCREEN=ROOT/'simulation/results/front_arm_v7_rhs_cheek_attachment_screen_v1.json'
ACT=ROOT/'simulation/results/twin_rail_v2_actuator_force_screen_v1.json'
OUT=ROOT/'simulation/results/front_arm_v8_rhs_saddle_load_screen_v1.json'
CSV=ROOT/'simulation/results/front_arm_v8_rhs_saddle_load_screen_v1.csv'
cad=json.loads(CAD.read_text()); val=json.loads(VALIDATION.read_text()); v7=json.loads(V7_SCREEN.read_text()); act=json.loads(ACT.read_text())
if val['status']!='validated_sampled_geometry_and_service_envelopes':
    raise SystemExit('V8 CAD validation is not in the expected successful state')
F_BASE=1228.831542077611
F_HIGH=float(act['scenarios']['interface_summary']['I1']['conservative_screen']['candidate_rated_thrust_with_service_factor_2_N'])
SCENARIOS=[
 ('V6_reported_load_1p229kN',F_BASE,'Legacy V2/V6 drag-screen basis; not recalibrated to final V8 mass.'),
 ('prior_actuator_high_sensitivity_2p176kN',F_HIGH,'Legacy I1 sensitivity with mu=0.30, slope 5 deg, hypothetical 500 N lateral tip load, 2 s and factor 2; not verified rated or stall thrust.'),
]
# V8 saddle side leg contacts the RHS side wall from Z=18 to44 mm.
# The load line remains Z=44.5 mm and y=16.75 mm outside the RHS side-wall plane.
B=22.0; H=26.0; E_Z=44.5-(18.0+44.0)/2.0; E_Y=16.75
THROAT=2.0 # sensitivity only; no weld throat selected.
PERIMETER=2*(B+H)
RMAX=math.hypot(B/2,H/2)
J_LINE=B**3/6+B*H**2/2+H**3/6+B**2*H/2
I_Z_LINE=B**3/6+H*B**2/2
rows=[]
for name,F,basis in SCENARIOS:
    qd=F/PERIMETER
    mt=F*E_Z
    qt=mt*RMAX/J_LINE
    qn=F*E_Y*(B/2)/I_Z_LINE
    qshear=qd+qt # conservative scalar bound
    tau=qshear/THROAT
    sigma=qn/THROAT
    vm=math.sqrt(sigma**2+3*tau**2)
    rows.append({
      'scenario':name,'component':'V8_saddle_side_wall_attachment_surrogate',
      'check':'22x26_rectangular_weld_group_indicator_not_code_check',
      'load_N':round(F,6),'side_patch_perimeter_mm':PERIMETER,
      'effective_throat_assumed_mm':THROAT,'in_plane_eccentricity_mm':E_Z,
      'out_of_plane_eccentricity_mm':E_Y,
      'direct_line_shear_N_per_mm':round(qd,6),
      'in_plane_torsional_line_shear_N_per_mm':round(qt,6),
      'out_of_plane_normal_line_force_N_per_mm':round(qn,6),
      'weld_shear_indicator_MPa':round(tau,6),
      'weld_normal_indicator_MPa':round(sigma,6),
      'weld_von_mises_indicator_MPa':round(vm,6),
      'allowable_MPa':None,'screen_pass':None,
      'notes':basis+' Side-leg patch is idealized as a fully welded 22 x 26 mm rectangle with 2 mm effective throat. No credit is taken for additional roof weld/contact. Not an AWS/EN code check; local RHS shell, weld-metal strength, corner and fatigue remain unresolved.'
    })
    # Global closed-section response after the load is diffused is reported separately.
    host_w,host_h,host_t=[76.0,88.0,4.5]
    side_area=host_t*(host_h-2*host_t)
    membrane=F/side_area
    am=(host_w-host_t)*(host_h-host_t)
    torque=F*E_Y
    tau_global=torque/(2*am*host_t)
    rows.append({
      'scenario':name,'component':'host_RHS_global_response_after_load_spread',
      'check':'uniform_side_wall_membrane_and_Bredt_torsion_idealizations',
      'load_N':round(F,6),'side_patch_perimeter_mm':None,
      'effective_throat_assumed_mm':None,'in_plane_eccentricity_mm':None,
      'out_of_plane_eccentricity_mm':E_Y,
      'direct_line_shear_N_per_mm':None,'in_plane_torsional_line_shear_N_per_mm':None,
      'out_of_plane_normal_line_force_N_per_mm':None,
      'weld_shear_indicator_MPa':round(tau_global,6),
      'weld_normal_indicator_MPa':round(membrane,6),
      'weld_von_mises_indicator_MPa':None,
      'allowable_MPa':None,'screen_pass':None,
      'notes':basis+f' Global estimates only after load spreads: one side-wall membrane area={side_area:.1f} mm2; closed-cell midline area={am:.1f} mm2. Not local wall checks.'
    })

# Compare the matched high-load side-wall weld-group indicators (not allowables).
high='prior_actuator_high_sensitivity_2p176kN'
v8_hi=next(r for r in rows if r['scenario']==high and r['component']=='V8_saddle_side_wall_attachment_surrogate')
v7_hi=next(r for r in v7['rows'] if r['scenario']==high and r['component']=='V7_cheek_to_RHS_actual_flat_overlap_surrogate')
ratio=v8_hi['weld_von_mises_indicator_MPa']/v7_hi['weld_von_mises_indicator_MPa']
report={
 'schema_version':'1.0','study':'front_arm_v8_rhs_saddle_load_screen_v1',
 'status':'preliminary_comparative_screen_only_no_code_pass_fail',
 'source_cad':str(CAD),'source_validation':str(VALIDATION),'source_v7_rhs_screen':str(V7_SCREEN),
 'geometry':{
  'side_wall_overlap_X_by_Z_mm':[B,H],
  'side_wall_overlap_height_gain_vs_V7':H/7.0,
  'roof_coverage_area_mm2':22.0*76.0,
  'side_wall_overlap_area_per_side_mm2':B*H,
  'two_side_plus_roof_nominal_contact_area_mm2':2*B*H+22.0*76.0,
  'assumed_weld_throat_mm_not_selected':THROAT,
  'side_patch_perimeter_mm':PERIMETER,
  'load_line_eccentricity_in_plane_mm':E_Z,
  'load_line_eccentricity_out_of_plane_mm':E_Y,
 },
 'matched_high_load_comparison':{
  'load_N':F_HIGH,
  'V7_actual_22x7_indicator_MPa':v7_hi['weld_von_mises_indicator_MPa'],
  'V8_22x26_indicator_MPa':v8_hi['weld_von_mises_indicator_MPa'],
  'V8_to_V7_indicator_ratio':ratio,
  'indicator_reduction_percent':100*(1-ratio),
  'interpretation':'Geometry-driven sensitivity comparison only; it is not a prediction of actual weld capacity and does not account for roof load sharing.'
 },
 'load_scenarios':[{'id':n,'axial_design_load_N':F,'basis':note} for n,F,note in SCENARIOS],
 'rows':rows,
 'decision':'V8_IMPROVES_THE_GEOMETRIC_LOAD_SPREADING_CONCEPT_BUT_DOES_NOT_QUALIFY_THE_RHS_WALL_OR_WELD',
 'limitations':[
  'The 2.176 kN value remains an old sensitivity, not actual actuator stall force, current limit or stop-impact force.',
  'The 2 mm effective throat is illustrative only. No weld metal, process, joint preparation, weld direction, WPS/PQR or inspection plan is selected.',
  'The rectangular 22 x 26 mm side-weld group is a theoretical perimeter, not a fabrication detail. The U saddle roof contact is not credited in the side-weld result.',
  'Local 4.5 mm RHS side-wall bending, roof wall yielding, corner/HAZ stress, shear lag, local buckling/crippling, tear-out and fatigue are not modelled.',
  'Global wall membrane and Bredt torsion values apply only after load spreads into the closed RHS shell; they do not resolve the joint introduction zone.',
  'Actual RHS grade, radii, seam location, thickness tolerance and surface condition remain unknown.',
  'No FEA, fatigue, proof test, physical prototype or vehicle test has been performed.'
 ],
 'next_action':'Select a manufacturing route and weld path for the U saddle, then build a local shell model of the complete RHS/saddle joint and assess local wall stress and fatigue under a measured actuator force envelope.'
}
OUT.write_text(json.dumps(report,indent=2),encoding='utf-8')
with CSV.open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
# Back-link the comparative screen from the V8 concept report.
cad['load_screen']={'status':report['status'],'report':str(OUT),'validation':str(VALIDATION),
                    'high_load_side_weld_group_indicator_MPa':v8_hi['weld_von_mises_indicator_MPa'],
                    'matched_V7_indicator_MPa':v7_hi['weld_von_mises_indicator_MPa'],
                    'indicator_reduction_percent':round(100*(1-ratio),2)}
CAD.write_text(json.dumps(cad,indent=2),encoding='utf-8')
print('STATUS',report['status'])
print('V7_HIGH_INDICATOR_MPA',v7_hi['weld_von_mises_indicator_MPa'])
print('V8_HIGH_INDICATOR_MPA',v8_hi['weld_von_mises_indicator_MPa'])
print('INDICATOR_REDUCTION_PERCENT',round(100*(1-ratio),2))
print('ALLOWABLES_ASSIGNED',sum(r['allowable_MPa'] is not None for r in rows))
print('RESULT_JSON',OUT)
print('RESULT_CSV',CSV)
