import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_axial_key_tongue_fit_tolerance_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_axial_key_tongue_fit_tolerance_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_tolerance_screen_covers_three_axes_and_ten_feature_tolerance_bands():
 d=read();assert d['status']=='FOUR_TONGUE_FIT_AND_ENGAGEMENT_TOLERANCE_SENSITIVITY_ONLY'
 assert d['case_count']==3*10==30
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==30
def test_nominal_one_sided_gaps_match_the_interlock_geometry():
 g=read()['nominal_geometry']['total_clearance_mm']
 assert abs(g['X']-0.4)<1e-12
 assert abs(g['Y']-0.4)<1e-12
 assert abs(g['Z']-0.25)<1e-12
def test_no_interference_tolerance_is_governed_by_the_vertical_gap():
 d=read()['design_implications'];limits=d['no_interference_limits_by_axis_mm']
 assert abs(limits['X']-0.1)<1e-12
 assert abs(limits['Y']-0.1)<1e-12
 assert abs(limits['Z']-0.0625)<1e-12
 assert abs(d['shared_feature_tolerance_for_no_interference_all_axes_mm']-0.0625)<1e-12
def test_gap_spread_targets_require_tighter_location_control_than_simple_fit():
 d=read()['design_implications']
 assert abs(d['shared_feature_tolerance_for_0p05mm_gap_spread_all_axes_mm']-0.0125)<1e-12
 assert abs(d['shared_feature_tolerance_for_0p10mm_gap_spread_all_axes_mm']-0.025)<1e-12
 assert d['shared_feature_tolerance_for_0p05mm_gap_spread_all_axes_mm']<d['shared_feature_tolerance_for_no_interference_all_axes_mm']
def test_point_zero_five_location_tolerance_allows_fit_but_not_simultaneous_contact():
 rows=[r for r in read()['rows'] if r['feature_location_tolerance_plus_minus_mm']==0.05]
 assert len(rows)==3
 for r in rows:
  assert r['interference_possible'] is False
  assert abs(r['worst_case_gap_spread_between_four_tongues_mm']-0.2)<1e-12
  assert r['meets_0p10mm_gap_spread_target'] is False
  assert r['maximum_selective_shim_thickness_to_remove_backlash_mm']>0.2
def test_point_one_zero_tolerance_can_interfere_on_the_vertical_axis():
 z=next(r for r in read()['rows'] if r['axis']=='Z' and r['feature_location_tolerance_plus_minus_mm']==0.1)
 assert z['interference_possible'] is True
 assert abs(z['worst_case_minimum_one_sided_gap_mm']+0.075)<1e-12
def test_point_zero_one_two_five_tolerance_meets_only_the_tight_gap_spread_target():
 rows=[r for r in read()['rows'] if r['feature_location_tolerance_plus_minus_mm']==0.0125]
 assert all(r['meets_0p05mm_gap_spread_target'] for r in rows)
 assert all(not r['interference_possible'] for r in rows)
def test_report_does_not_claim_a_released_manufacturing_tolerance_or_shim():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert d['design_implications']['selective_assembly_or_shimming_needed_for_tighter_gap_spread'] is True
