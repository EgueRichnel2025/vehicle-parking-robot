import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_axial_key_v3_cheek_cap_tongue_group_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_v3_tongue_group_screen_uses_shifted_y_coordinate():
 d=read();assert d['status']=='CHEEK_CAP_TONGUE_3D_ELASTIC_REACTION_AND_BEARING_DEMAND_SCREEN_ONLY'
 assert d['geometry']['tongue_y_abs_mm']==29.5
 assert d['geometry']['tongue_centres_x_mm']==[118.0,124.0]
 assert d['geometry']['total_tongues']==8

def test_v3_sweep_covers_all_ninety_source_cases_two_cheeks_and_four_tongues():
 d=read();assert d['summary']['group_count']==180
 assert d['case_count']==90*2*4*3==2160
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==2160

def test_v3_all_full_contact_group_solutions_close_equilibrium():
 d=read();assert d['summary']['max_force_equilibrium_error_n']<1e-8
 assert d['summary']['max_moment_equilibrium_error_nmm']<1e-7
 for g in d['groups']:
  assert len(g['tongues'])==4
  assert max(abs(x) for x in g['equilibrium_errors']['force_n'])<1e-8
  assert max(abs(x) for x in g['equilibrium_errors']['moment_nmm'])<1e-7

def test_v3_high_asymmetric_case_has_four_updated_tongue_reactions_per_cheek():
 c=read()['critical_case'];assert c['source_case']['imbalance_direction']=='retraction_heavy'
 assert c['source_case']['rope_tension_per_strand_n']==250
 assert c['source_case']['block_reaction_factor']==6
 assert all(len(g['tongues'])==4 for g in c['side_group_results'])

def test_v3_face_areas_and_reaction_components_remain_explicit():
 d=read();a=d['geometry']['bearing_areas_mm2']
 assert a=={'axial_x_mm2':5.1,'lateral_y_mm2':10.2,'vertical_z_mm2':8.0}
 assert all(all(k in t for k in ('force_x_n','force_y_n','force_z_n','resultant_n','maximum_nominal_face_bearing_mpa')) for g in d['groups'] for t in g['tongues'])

def test_v3_group_screen_does_not_claim_stiffness_or_material_capacity():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert 'equal isotropic stiffness' in d['model']['contact_assumption'].lower()
