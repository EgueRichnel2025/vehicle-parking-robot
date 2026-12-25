import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_axial_key_v3_land_tolerance_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_axial_key_v3_land_tolerance_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_v3_land_tolerance_sweep_covers_position_size_and_headwell_bands():
 d=read();assert d['status']=='V3_MORTISE_HEADWELL_LAND_AND_HEAD_FIT_TOLERANCE_SCREEN_ONLY'
 assert d['case_count']==7*5*5==175
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==175
def test_selected_point_zero_one_tolerance_example_keeps_all_nominal_geometry_margins_positive():
 r=read()['selected_example_p001']
 assert abs(r['worst_case_residual_land_mm']-0.4832186230246859)<1e-9
 assert abs(r['worst_case_inboard_cheek_ligament_mm']-0.475)<1e-12
 assert abs(r['worst_case_radial_head_clearance_mm']-0.22)<1e-12
 assert r['all_three_geometric_margins_nonnegative'] is True
 assert r['land_at_least_0p25mm'] is True

def test_worst_case_land_loss_includes_xy_position_and_feature_size_growth():
 r=read()['selected_example_p001']
 assert abs(r['relative_xy_position_loss_mm']-2*(2**0.5)*0.01)<1e-12
 assert abs(r['feature_size_land_loss_mm']-0.01)<1e-12
 assert abs(r['nominal_planar_land_mm']-r['relative_xy_position_loss_mm']-r['feature_size_land_loss_mm']-r['worst_case_residual_land_mm'])<1e-12
def test_selected_example_keeps_positive_radial_head_clearance_to_11p54_metadata():
 r=read()['selected_example_p001']
 assert r['headwell_head_interference_possible'] is False
 assert r['worst_case_radial_head_clearance_mm']>0

def test_tighter_geometry_bands_reduce_land_and_ligament_loss():
 rows=read()['rows']
 a=next(r for r in rows if r['independent_xy_position_tolerance_plus_minus_mm']==0.005 and r['mortise_linear_size_tolerance_plus_minus_mm']==0 and r['headwell_diameter_tolerance_plus_minus_mm']==0)
 b=next(r for r in rows if r['independent_xy_position_tolerance_plus_minus_mm']==0.05 and r['mortise_linear_size_tolerance_plus_minus_mm']==0.05 and r['headwell_diameter_tolerance_plus_minus_mm']==0.05)
 assert a['worst_case_residual_land_mm']>b['worst_case_residual_land_mm']
 assert a['worst_case_inboard_cheek_ligament_mm']>b['worst_case_inboard_cheek_ligament_mm']

def test_tolerance_budget_is_not_a_manufacturing_or_strength_release():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('not a realistic released process specification' in x.lower() for x in d['limitations'])
