import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_m5_sleeve_bore_clearance_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_bore_screen_covers_od_id_and_tolerance_combinations():
 d=read();assert d['status']=='M5_SLEEVE_BORE_DIAMETER_AND_CLEARANCE_TRADE_SCREEN_ONLY'
 assert d['case_count']==60
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==180
def test_58mm_bore_retains_positive_clearance_at_point_two_sensitivity():
 r=next(x for x in read()['rows'] if x['outer_diameter_mm']==8.0 and x['inner_diameter_mm']==5.8 and x['tolerance_band_per_feature_mm']==0.2)
 assert abs(r['worst_case_sleeve_to_m5_radial_clearance_mm']-0.2)<1e-12
 assert r['assembly_fit_no_interference'] is True
 assert r['radial_wall_mm']>1.0
def test_55mm_bore_becomes_tighter_at_point_two_and_interferes_at_point_three():
 by={r['tolerance_band_per_feature_mm']:r for r in read()['rows'] if r['outer_diameter_mm']==8 and r['inner_diameter_mm']==5.5}
 assert by[0.2]['worst_case_sleeve_to_m5_radial_clearance_mm']<0.1
 assert by[0.3]['assembly_fit_no_interference'] is False
def test_larger_bore_reduces_annular_area_and_increases_compression_demand():
 rows=read()['summary']['od8_id_comparison'];by={r['ID_mm']:r for r in rows}
 assert by[5.8]['annular_area_mm2']<by[5.5]['annular_area_mm2']
 assert by[5.8]['stress_at_5kn_mpa']>by[5.5]['stress_at_5kn_mpa']
def test_no_bore_or_material_manufacturing_selection_is_claimed():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert d['summary']['preferred_bore_candidate_for_next_geometry_iteration_mm']==5.8
