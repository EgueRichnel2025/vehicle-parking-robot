import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_distal_reeving_m5_two_skin_joint_demand_v1.json'
CSV=ROOT/'simulation/results/compact_v2_distal_reeving_m5_two_skin_joint_demand_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_two_skin_sweep_covers_original_load_cases_and_layer_shares():
 d=read();assert d['status']=='M5_TWO_SKIN_LOAD_SHARE_DEMAND_SCREEN_ONLY'
 assert d['case_count']==90*6*3==1620
 assert d['proxy_geometry']['no_crush_sleeve_in_scene'] is True
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==1620
def test_proxy_top_and_bottom_skin_gauges_are_distinct():
 g=read()['proxy_geometry'];assert abs(g['top_skin_mm']-2.976)<1e-9
 assert abs(g['bottom_skin_mm']-0.96)<1e-9
 assert abs(g['inner_gap_mm']-12.064)<1e-9
 assert g['outer_section_mm']==[54.0,16.0]
def test_bottom_only_load_is_the_critical_proxy_skin_scenario():
 s=read()['critical_case']['share_scenarios_sf2']
 assert abs(s['1.0']['bottom_required_shear_strength_mpa']-464.19331399793225)<1e-8
 assert s['1.0']['bottom_required_shear_strength_mpa']>s['0.0']['top_required_shear_strength_mpa']
 assert abs(s['0.5']['bottom_required_shear_strength_mpa']-232.09665699896613)<1e-8
def test_proportional_skin_share_equalizes_nominal_tearout_stress():
 d=read();alpha=d['proxy_geometry']['bottom_skin_mm']/(d['proxy_geometry']['top_skin_mm']+d['proxy_geometry']['bottom_skin_mm'])
 row=d['critical_case']['share_scenarios_sf2'][str(alpha)]
 assert abs(row['top_nominal_tearout_demand_mpa']-row['bottom_nominal_tearout_demand_mpa'])<1e-8
 assert abs(row['top_required_shear_strength_mpa']-113.21788146291031)<1e-8
def test_outer_16mm_depth_is_not_used_as_single_wall_thickness():
 d=read();legacy=d['legacy_16mm_envelope_comparison']
 assert legacy['ratio_bottom_skin_to_16mm_envelope']>16.0
 assert 'not a valid single wall thickness' in legacy['warning']
def test_no_joint_capacity_or_release_is_claimed():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('load sharing is unknown' in x for x in d['limitations'])
