#!/usr/bin/env python3
"""Parameterised M6x1 internal-thread stripping and preload screen for the Mecanum shaft concept."""
from __future__ import annotations
import csv, json, math, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
VARIANT_REPORT=ROOT/'simulation/results/compact_v2_mecanum_m6_tap_runout_variant_v3.json'
OUT=ROOT/'simulation/results/compact_v2_mecanum_m6_thread_strip_preload_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_m6_thread_strip_preload_v1.csv'
THREAD_SWEEP=ROOT/'simulation/results/compact_v2_mecanum_m6_thread_engagement_sweep_v1.csv'

# ISO metric M6x1 coarse thread, 6H internal / 6g external, normal engagement
# dimensional limits (ISO 965-2:2024, 3 mm < L_e <= 9 mm). The 10 mm case
# deliberately carries an out-of-normal-engagement warning; it is not released.
D=6.0; P=1.0; n=1.0/P
D2_MAX=5.500   # 6H internal pitch diameter maximum
D1_MAX=5.153   # 6H internal minor diameter maximum
D1_MIN=4.917   # 6H internal minor diameter minimum
D2_MIN=5.350   # 6H internal pitch diameter minimum
d_MIN=5.794    # 6g external major diameter minimum
d_MAX=5.974    # 6g external major diameter maximum
d2_MIN=5.212   # 6g external pitch diameter minimum
d2_MAX=5.324   # 6g external pitch diameter maximum
AS=20.1        # ISO 898-1 nominal tensile stress area for M6x1
TAN30=math.tan(math.radians(30.0))

PROOF_LOADS_N={'8.8':11600.0,'10.9':16700.0,'12.9':19500.0}
PRELOAD_FRACTION=0.70
NUT_FACTORS=[0.15,0.20,0.25]
EXTERNAL_AXIAL_LOADS_N=[0.0,250.0,500.0,1000.0,2000.0,3000.0,5000.0]
SHAFT_STRENGTH_BENCHMARKS={'S235_like':235.0,'S355_like':355.0,'S460_like':460.0,'S690_like':690.0}
SAFETY_FACTORS=[1.5,2.0,3.0]


def sha(p:Path)->str:
 h=hashlib.sha256(); h.update(p.read_bytes()); return h.hexdigest()

def internal_thread_shear_area_mm2(engagement_mm:float)->float:
 # Parallel ISO thread shear-area equation, expressed in the form shown in
 # ISO 9809-1:2019 Annex G / FED-STD-H28 (internal-thread shear cylinder).
 # A_int = pi*n*Le*d_min*[1/(2n) + tan(30)*(d_min - D2max)]
 return math.pi*n*engagement_mm*d_MIN*(1/(2*n)+TAN30*(d_MIN-D2_MAX))

def external_thread_shear_area_mm2(engagement_mm:float)->float:
 # Matching external-thread shear-area form.
 # A_ext = pi*n*Le*D1max*[1/(2n) + tan(30)*(d2min - D1max)]
 return math.pi*n*engagement_mm*D1_MAX*(1/(2*n)+TAN30*(d2_MIN-D1_MAX))

def build():
 v3=json.loads(VARIANT_REPORT.read_text(encoding='utf-8'))
 shaft_depths=[float(r['new_straight_drill_depth_mm']) for r in v3['per_corner']]
 if v3['corner_count']!=8 or len(set(round(x,6) for x in shaft_depths))!=1:
  raise RuntimeError('V3 runout geometry is not consistent across all eight shafts')
 drill_depth=shaft_depths[0]
 if drill_depth < 13.0: raise RuntimeError('V3 blind-hole reserve not present')
 le_target=10.0
 runout=drill_depth-le_target
 Aint10=internal_thread_shear_area_mm2(le_target)
 Aext10=external_thread_shear_area_mm2(le_target)
 target_preload=[]; bolt_axial=[]; thread_material=[]; engagement=[]
 for cls,proof in PROOF_LOADS_N.items():
  preload=PRELOAD_FRACTION*proof
  torque={str(k):k*preload*D/1000 for k in NUT_FACTORS} # N*mm -> N*m
  target_preload.append({'property_class':cls,'M6_proof_load_N':proof,'target_preload_fraction':PRELOAD_FRACTION,'target_preload_N':preload,'remaining_proof_load_margin_N':proof-preload,'torque_estimates_Nm':torque,'thread_tensile_area_mm2':AS,'preload_tensile_stress_MPa':preload/AS,'internal_thread_shear_stress_at_target_preload_MPa':preload/Aint10,'internal_thread_shear_strength_required_for_FOS2_MPa':2*preload/Aint10,'shaft_yield_strength_required_for_FOS2_MPa':2*preload/Aint10*math.sqrt(3),'external_load_capacity_before_bolt_proof_load_N':proof-preload})
  for fext in EXTERNAL_AXIAL_LOADS_N:
   total=preload+fext # bounding case: all external separating load increases bolt tension
   bolt_axial.append({'property_class':cls,'proof_load_N':proof,'preload_N':preload,'assumed_external_axial_load_N':fext,'upper_bound_bolt_tension_N':total,'proof_load_utilisation':total/proof,'within_proof_load':total<=proof,'remaining_to_proof_load_N':proof-total,'assumption':'Conservative load-sharing bound: 100% of external separating load is added to bolt tension; actual joint stiffness and load fraction are unknown.'})
 for fy_name,fy in SHAFT_STRENGTH_BENCHMARKS.items():
  for fs in SAFETY_FACTORS:
   tau_y=fy/math.sqrt(3.0)
   tau_allow=tau_y/fs
   cap=Aint10*tau_allow
   thread_material.append({'shaft_strength_benchmark':fy_name,'benchmark_yield_strength_MPa':fy,'von_mises_shear_yield_estimate_MPa':tau_y,'factor_of_safety':fs,'screening_allowable_shear_MPa':tau_allow,'internal_thread_strip_capacity_at_10mm_N':cap,'capacity_vs_8p8_target_preload_ratio':cap/(0.70*PROOF_LOADS_N['8.8']),'capacity_vs_10p9_target_preload_ratio':cap/(0.70*PROOF_LOADS_N['10.9']),'capacity_vs_12p9_target_preload_ratio':cap/(0.70*PROOF_LOADS_N['12.9']),'status':'PARAMETRIC_BENCHMARK_ONLY_NOT_ASSIGNED_TO_SHAFT'})
 for le in (5.0,6.0,7.0,8.0,9.0,10.0):
  ai=internal_thread_shear_area_mm2(le); ae=external_thread_shear_area_mm2(le)
  for fy_name,fy in SHAFT_STRENGTH_BENCHMARKS.items():
   for fs in (2.0,3.0):
    tau=fy/math.sqrt(3.0)/fs
    engagement.append({'full_form_engagement_mm':le,'threads_engaged_nominal':le/P,'internal_thread_shear_area_mm2':ai,'external_thread_shear_area_mm2':ae,'shaft_strength_benchmark':fy_name,'yield_strength_MPa':fy,'factor_of_safety':fs,'allowable_shear_MPa':tau,'internal_thread_strip_capacity_N':ai*tau,'within_iso_965_2_normal_engagement_table':le<=9.0,'status':'PARAMETRIC_BENCHMARK_ONLY'})
 # Net cross-section reference at the tapped shaft end: subtract blind axial core
 # hole and keyseat area from gross Ø22 section. No local stress concentration.
 gross=math.pi*22.0**2/4
 bore=math.pi*5.0**2/4
 keyseat=6.1*3.5
 net=gross-bore-keyseat
 report={'audit':'compact_v2_mecanum_m6_thread_strip_preload_v1','status':'PARAMETERISED_THREAD_AND_PRELOAD_SCREEN_COMPLETE_MATERIAL_AND_FASTENER_NOT_SELECTED','date':'2026-12-28','input_v3_scene':v3['variant_scene'],'input_v3_report':str(VARIANT_REPORT.relative_to(ROOT)),'input_v3_report_sha256':sha(VARIANT_REPORT),'v3_geometry':{'shaft_count':v3['corner_count'],'tap_drill_diameter_mm':5.0,'straight_hole_depth_mm':drill_depth,'target_full_form_thread_engagement_mm':le_target,'straight_depth_reserve_mm':runout,'drill_point_angle_deg':118.0,'drill_point_depth_mm':float(v3['per_corner'][0]['drill_point_depth_mm']),'total_depth_mm':float(v3['per_corner'][0]['total_drilled_depth_mm']),'screw_nominal':'M6x1','thread_flanks_modeled':False},'thread_geometry_basis':{'standard':'ISO metric M6x1 coarse, nominal 6H internal / 6g external reference limits','pitch_mm':P,'threads_per_mm':n,'internal_pitch_diameter_6H_min_mm':D2_MIN,'internal_pitch_diameter_6H_max_mm':D2_MAX,'internal_minor_diameter_6H_min_mm':D1_MIN,'internal_minor_diameter_6H_max_mm':D1_MAX,'external_major_diameter_6g_min_mm':d_MIN,'external_major_diameter_6g_max_mm':d_MAX,'external_pitch_diameter_6g_min_mm':d2_MIN,'external_pitch_diameter_6g_max_mm':d2_MAX,'nominal_tensile_stress_area_mm2':AS,'iso_965_normal_engagement_range_for_M6x1_mm':[3.0,9.0],'10mm_target_exceeds_normal_engagement_range':True,'warning':'The 6H/6g limits are standard normal-engagement reference values. The 10 mm full-form target is longer than the normal 3–9 mm M6 range and requires the applicable long-engagement tolerance/gauging basis; the 10 mm area calculation is an engineering screen, not a standards release.'},'thread_strip_method':{'reference_formula':'ISO 9809-1:2019 Annex G, parallel-thread internal/external shear-area form based on FED-STD-H28; cross-check final sizing with ISO 16224:2026 for internally threaded parts.','internal_area_formula':'pi*n*Le*d_min*(1/(2*n) + tan(30deg)*(d_min - D2_max))','external_area_formula':'pi*n*Le*D1_max*(1/(2*n) + tan(30deg)*(d2_min - D1_max))','internal_thread_shear_area_at_10mm_mm2':Aint10,'external_thread_shear_area_at_10mm_mm2':Aext10,'capacity_model':'shear_area x assumed allowable shear stress; assumed shear yield = shaft yield / sqrt(3), divided by screening factor of safety','limitations':['The selected 10 mm full-form engagement is not confirmed by tap, thread gauge or screw drawing.','Load distribution among threads, thread tolerances, tapped-part rigidity, first-thread peak load, root radius, tap damage and local plasticity are not represented.','ISO 16224:2026 methods are relevant to internally threaded parts but the full standard calculation has not been executed; dimensions and stiffness of this shaft end need a proper design check.']},'m6_fastener_preload_sensitivity':{'source_standard':'ISO 898-1:2013 Table 5 M6 coarse-thread proof loads; ISO confirms this edition was reviewed and remains current as of 2025.','target_preload_fraction_of_proof_load':PRELOAD_FRACTION,'nut_factor_sensitivity_values':NUT_FACTORS,'torque_equation':'T = K * F_preload * d; K is an illustrative nut factor only, not a specified friction coefficient or tightening instruction.','cases':target_preload,'external_axial_bolt_tension_sensitivity':bolt_axial,'warning':'No screw class or torque is selected. Low-head/socket geometry, under-head friction, thread friction, lubrication and torque-tension scatter are unverified.'},'shaft_internal_thread_material_sensitivity':{'benchmark_yield_strengths_MPa':SHAFT_STRENGTH_BENCHMARKS,'shear_yield_relation':'tau_y ~= Re/sqrt(3) (von Mises screening only)','factors_of_safety':SAFETY_FACTORS,'cases':thread_material,'warning':'These are hypothetical strength benchmarks. The Blender shaft has no material/grade/heat-treatment assignment, so none of these cases describes the project part.'},'engagement_length_sweep':engagement,'shaft_end_net_section_reference':{'shaft_nominal_diameter_mm':22.0,'gross_area_mm2':gross,'axial_tap_core_bore_area_mm2':bore,'nominal_keyseat_removed_area_mm2':keyseat,'simple_net_area_mm2':net,'net_area_fraction_of_gross':net/gross,'limitations':'A gross-minus-holes arithmetic screen only; it omits the 3D interaction of axial blind hole and longitudinal keyseat, thread stress concentration, shoulder stress concentration, bending/torsion and local contact.'},'decision':{'M6_thread_strip_capacity_approved':False,'shaft_material_selected':False,'bolt_property_class_selected':False,'preload_or_torque_selected':False,'thread_gauge_or_tap_process_validated':False,'low_head_screw_product_standard_selected':False,'structural_release':False,'manufacturing_release':False,'loaded_operation':False},'limitations':['Shaft remains a packaging proxy and its material is unset.','No real screw manufacturer drawing, property class, head geometry or coating/lubrication is selected.','Preload uses 70% proof load as a sensitivity target only; this is not an approved preload.','The torque range K=0.15–0.25 is a broad illustrative uncertainty sweep, not an instruction to tighten to those values.','The external separating load is conservatively added 100% to bolt tension in the bound; actual joint stiffness/load fraction is unknown.','A low-head socket screw may have reduced tensile/torsional loadability; the actual head standard and head strength need product-specific verification.','No physical load case, FEA, fatigue assessment, vibration loosening test, thread stripping test or manufacturing inspection has been completed.'],'authorizations':{'thread_geometry_screened':True,'thread_strip_parametric_sensitivity_completed':True,'bolt_preload_sensitivity_completed':True,'material_strength_assigned':False,'bolt_grade_selected':False,'tap_process_released':False,'structural_release':False,'manufacturing_release':False,'loaded_operation':False}}
 OUT.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
 with CSV.open('w',newline='',encoding='utf-8') as f:
  fields=list(target_preload[0]); w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(target_preload)
 with THREAD_SWEEP.open('w',newline='',encoding='utf-8') as f:
  fields=list(engagement[0]); w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(engagement)
 print(json.dumps({'status':report['status'],'A_internal_10mm_mm2':Aint10,'A_external_10mm_mm2':Aext10,'drill_runout_mm':runout,'preloads':target_preload,'S355_FOS2_capacity_N':next(x['internal_thread_strip_capacity_at_10mm_N'] for x in thread_material if x['shaft_strength_benchmark']=='S355_like' and x['factor_of_safety']==2.0),'required_yield_for_8p8_preload_FS2_MPa':target_preload[0]['shaft_yield_strength_required_for_FOS2_MPa'],'net_area_mm2':net},indent=2))
if __name__=='__main__':build()
