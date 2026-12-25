import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_root_axial_key_vertical_position_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_root_axial_key_vertical_position_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_vertical_position_sweep_covers_expected_candidates():
 d=read();assert d['status']=='EXTERNAL_AXIAL_KEY_VERTICAL_LIGAMENT_POSITION_SCREEN_ONLY'
 assert len(d['rows'])==12
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==12
def test_minus_one_mm_position_balances_channel_ligaments():
 c=read()['comparison']['rounded_v2_z_minus1']
 assert abs(c['top_ligament_to_channel_mm']-2.024)<1e-12
 assert abs(c['bottom_ligament_to_channel_mm']-2.04)<1e-12
 assert c['fits_with_minimum_ligament'] is True
def test_v2_doubles_minimum_remaining_ligament_relative_to_v1():
 s=read()['summary']
 assert abs(s['v1_minimum_ligament_mm']-1.024)<1e-12
 assert abs(s['rounded_v2_minimum_ligament_mm']-2.024)<1e-12
 assert s['rounded_v2_minimum_ligament_improvement_factor']>1.97
def test_rounded_v2_is_close_to_analytical_equal_ligament_optimum():
 d=read();assert abs(d['comparison']['analytical_optimum']['minimum_channel_ligament_mm']-2.032)<1e-12
 assert abs(d['comparison']['rounded_v2_z_minus1']['minimum_channel_ligament_mm']-2.024)<1e-12
 assert d['authorizations']['ligament_strength_verified'] is False
