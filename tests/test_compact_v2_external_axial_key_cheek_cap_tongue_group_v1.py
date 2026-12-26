import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_axial_key_cheek_cap_tongue_group_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_axial_key_cheek_cap_tongue_group_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_tongue_group_screen_covers_all_90_cases_two_sides_four_tongues_and_three_factors():
 d=read();assert d['status']=='CHEEK_CAP_TONGUE_3D_ELASTIC_REACTION_AND_BEARING_DEMAND_SCREEN_ONLY'
 assert d['summary']['group_count']==180
 assert d['case_count']==90*2*4*3==2160
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==2160
def test_three_dimensional_group_reactions_close_force_and_moment_equilibrium():
 d=read();groups=d['groups'];assert len(groups)==180
 assert d['summary']['max_force_equilibrium_error_n']<1e-9
 assert d['summary']['max_moment_equilibrium_error_nmm']<1e-8
 for g in groups:
  assert len(g['tongues'])==4
  assert max(abs(x) for x in g['equilibrium_errors']['force_n'])<1e-9
  assert max(abs(x) for x in g['equilibrium_errors']['moment_nmm'])<1e-8
def test_critical_retraction_heavy_side_group_load_is_transferred_to_four_tongues():
 c=read()['critical_case'];assert c['source_case']['imbalance_direction']=='retraction_heavy'
 neg=next(g for g in c['side_group_results'] if g['side']=='negative')
 assert abs(neg['resultant_force_n'][0]-3156.1168411253)<1e-8
 assert abs(neg['moment_at_tongue_centroid_nmm'][1]+3156.1168411253)<1e-8
 assert abs(neg['moment_at_tongue_centroid_nmm'][2]+9486.563654321644)<1e-8
 assert len(neg['tongues'])==4
def test_torsion_and_eccentricity_raise_the_worst_tongue_above_uniform_axial_share():
 c=read()['critical_case'];neg=next(g for g in c['side_group_results'] if g['side']=='negative')
 worst=max(neg['tongues'],key=lambda x:x['resultant_n'])
 assert worst['tongue_id']==2
 assert abs(worst['force_x_n']-866.380391156534)<1e-8
 assert abs(worst['force_y_n']-790.5469711934704)<1e-8
 assert abs(worst['resultant_n']-1173.12073658359)<1e-8
 assert worst['force_x_n']>neg['resultant_force_n'][0]/4
def test_face_bearing_areas_match_actual_tongue_contact_faces():
 g=read()['geometry'];a=g['bearing_areas_mm2']
 assert abs(a['axial_x_mm2']-5.1)<1e-12
 assert abs(a['lateral_y_mm2']-10.2)<1e-12
 assert abs(a['vertical_z_mm2']-8.0)<1e-12
def test_highest_nominal_face_bearing_demand_is_about_170mpa():
 d=read();r=d['critical_case']['maximum_tongue_face_bearing_demand_in_all_90_cases']
 assert abs(r['maximum_nominal_face_bearing_mpa']-169.87850806990863)<1e-8
 assert abs(r['required_maximum_face_bearing_strength_mpa']-254.81776210486294)<1e-8
 assert abs(d['summary']['max_required_face_bearing_strength_at_SF2_mpa']-339.75701613981727)<1e-8
def test_the_elastic_four_tongue_model_is_explicitly_not_a_capacity_check():
 d=read();m=d['model'];assert 'equal-stiffness' in m['elastic_group']
 assert 'all four cheek/cap tongues' in m['contact_assumption'].lower()
 assert all(v is False for v in d['authorizations'].values())
 assert any('clearance/backlash' in x for x in d['limitations'])
