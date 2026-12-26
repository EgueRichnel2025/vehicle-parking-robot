import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_root_axial_key_demand_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_root_axial_key_demand_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_key_demand_screen_covers_all_source_loads_shares_and_factors():
 d=read();assert d['status']=='EXTERNAL_AXIAL_KEY_BEARING_AND_NET_STRIP_DEMAND_SCREEN_ONLY'
 assert d['sweeps']['source_case_count']==90
 assert d['case_count']==90*4*4*3==4320
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==4320
def test_four_key_balanced_distribution_spreads_3000n_to_750n_each():
 d=read();vals=d['critical_case']['distribution_results']['balanced_four_keys']
 assert [v['load_n'] for v in vals]==[750.0]*4
 assert abs(vals[0]['pocket_bearing_stress_mpa']-750/25.9)<1e-12
 assert abs(vals[0]['required_pocket_bearing_strength_sf2_mpa']-1500/25.9)<1e-12
def test_one_side_distribution_doubles_each_active_key_demand():
 vals=read()['critical_case']['distribution_results']['one_side_two_keys']
 assert [v['load_n'] for v in vals]==[1500.0,1500.0,0.0,0.0]
 assert abs(vals[0]['pocket_bearing_stress_mpa']-1500/25.9)<1e-12
def test_single_key_load_case_is_explicit_and_governs_screened_key_demand():
 vals=read()['critical_case']['distribution_results']['single_key_carries_all']
 assert vals[0]['load_n']==3000.0
 assert all(v['load_n']==0 for v in vals[1:])
 assert abs(vals[0]['required_pocket_bearing_strength_sf2_mpa']-6000/25.9)<1e-12
 assert abs(vals[0]['required_side_web_strip_strength_sf2_mpa']-6000/(3.304*7.4))<1e-12
def test_net_strip_and_key_neck_areas_are_derived_from_proxy_geometry():
 g=read()['proxy_geometry']
 assert abs(g['pocket_contact_face_mm2']-25.9)<1e-12
 assert abs(g['residual_side_web_strip_area_mm2']-3.304*7.4)<1e-12
 assert abs(g['key_neck_section_mm2']-4.5*7.4)<1e-12
def test_no_cable_load_sharing_or_structural_allowables_are_assumed_verified():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert 'not proven' in ' '.join(d['limitations'])
