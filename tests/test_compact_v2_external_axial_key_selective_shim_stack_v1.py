import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_axial_key_selective_shim_stack_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_axial_key_selective_shim_stack_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_shim_screen_covers_all_axes_steps_tolerances_and_measurement_uncertainties():
 d=read();assert d['status']=='SELECTIVE_SHIM_INCREMENT_AND_MEASUREMENT_SENSITIVITY_ONLY'
 assert d['case_count']==3*4*7*4==336
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==336
def test_candidate_point_zero_five_tolerance_point_zero_two_five_shim_and_point_zero_zero_five_measurement_passes():
 d=read();c=d['summary']['recommended_screening_candidate']
 assert c['feature_location_tolerance_plus_minus_mm']==0.05
 assert c['shim_increment_mm']==0.025
 assert c['measurement_uncertainty_plus_minus_mm']==0.005
 group=next(g for g in d['groups'] if g['feature_location_tolerance_plus_minus_mm']==0.05 and g['shim_increment_mm']==0.025 and g['measurement_uncertainty_plus_minus_mm']==0.005)
 assert group['all_axes_fit_without_interference'] is True
 assert group['all_axes_meet_0p05mm_residual_target'] is True
 assert max(group['maximum_residual_by_axis_mm'].values())==0.035
def test_safe_shim_stack_rounds_down_from_the_gap_lower_bound():
 group=next(g for g in read()['groups'] if g['feature_location_tolerance_plus_minus_mm']==0.05 and g['shim_increment_mm']==0.025 and g['measurement_uncertainty_plus_minus_mm']==0.005)
 assert group['maximum_stack_by_axis_mm']=={'X':0.275,'Y':0.275,'Z':0.2}
 assert group['maximum_residual_by_axis_mm']=={'X':0.035,'Y':0.035,'Z':0.035}
def test_worst_quantization_bound_is_increment_plus_twice_measurement_uncertainty():
 rows=[r for r in read()['rows'] if r['feature_location_tolerance_plus_minus_mm']==0.05 and r['shim_increment_mm']==0.025]
 assert all(abs(r['conservative_residual_backlash_mm']-(0.025+2*r['measurement_uncertainty_plus_minus_mm']))<1e-12 for r in rows)
def test_finer_shim_step_can_pass_when_coarser_step_fails():
 d=read();fine=next(g for g in d['groups'] if g['feature_location_tolerance_plus_minus_mm']==0.05 and g['shim_increment_mm']==0.025 and g['measurement_uncertainty_plus_minus_mm']==0.01)
 coarse=next(g for g in d['groups'] if g['feature_location_tolerance_plus_minus_mm']==0.05 and g['shim_increment_mm']==0.05 and g['measurement_uncertainty_plus_minus_mm']==0.01)
 assert fine['all_axes_meet_0p05mm_residual_target'] is True
 assert coarse['all_axes_meet_0p05mm_residual_target'] is False
def test_negative_vertical_gap_cannot_be_repaired_with_positive_shims():
 row=next(r for r in read()['rows'] if r['axis']=='Z' and r['feature_location_tolerance_plus_minus_mm']==0.1 and r['shim_increment_mm']==0.025 and r['measurement_uncertainty_plus_minus_mm']==0.005)
 assert row['interference_possible_before_shim'] is True
 assert row['requires_rework_or_rejection_for_interference'] is True
def test_recommendation_is_a_fit_up_candidate_not_a_released_shim_schedule():
 d=read();assert len(d['candidate_configurations_meeting_all_axis_target'])>0
 assert all(v is False for v in d['authorizations'].values())
 assert any('no preload' in x.lower() for x in d['limitations']) or 'preload' in d['model']['limitations']
