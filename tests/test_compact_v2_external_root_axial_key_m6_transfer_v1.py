import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_root_axial_key_m6_transfer_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_root_axial_key_m6_transfer_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_m6_transfer_screen_covers_all_key_cases_sides_bolts_and_sfs():
 d=read();assert d['status']=='EXTERNAL_AXIAL_KEY_TO_M6_CHEEK_BOLT_DEMAND_SCREEN_ONLY'
 assert len(d['case_summaries'])==90 and d['case_count']==90*2*2*3==1080
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==1080
def test_two_bolt_groups_balance_in_plane_force_and_moments():
 d=read();groups=[g for c in d['case_summaries'] for g in c['side_groups']]
 assert max(abs(g['equilibrium'][k]) for g in groups for k in ('force_x_error_n','force_y_error_n','force_z_error_n'))<1e-9
 assert max(abs(g['equilibrium'][k]) for g in groups for k in ('moment_y_error_n','moment_z_error_n'))<1e-8
 assert max(abs(g['equilibrium']['moment_x_unresolved_nmm']) for g in groups)<1e-9
def test_critical_negative_side_m6_screws_take_1730n_shear_and_711n_tension():
 c=read()['critical_case'];negative=next(g for g in c['side_groups'] if g['side']=='negative')
 assert abs(negative['key_force_x_n']-3156.1168411253)<1e-8
 assert abs(negative['key_moment_about_bolt_group_nmm']['My']+14202.525785063848)<1e-8
 assert abs(negative['key_moment_about_bolt_group_nmm']['Mz']+14220.738916009594)<1e-8
 bolts=negative['bolts']
 assert all(abs(b['bolt_shear_resultant_n']-1730.4761556858257)<1e-8 for b in bolts)
 assert abs(bolts[0]['bolt_tension_n']-711.0369458004798)<1e-8
 assert abs(bolts[1]['bolt_compression_contact_n']-711.0369458004798)<1e-8
def test_m6_thread_root_combined_demand_and_pullout_are_separate():
 d=read();s=d['summary']
 assert abs(s['maximum_thread_root_combined_von_mises_demand_mpa']-172.15458487789044)<1e-8
 neg=next(g for g in d['critical_case']['side_groups'] if g['side']=='negative')
 b=neg['bolts'][0]
 assert abs(b['thread_pullout_required_material_shear_mpa_by_sf']['2.0']-31.725664845397198)<1e-9
 assert b['thread_root_single_shear_mpa']>b['gross_shank_single_shear_mpa']
def test_effective_thread_plane_and_eccentricity_are_explicit_assumptions():
 d=read();g=d['geometry']
 assert g['assumed_effective_thread_plane_y_mm']=={'positive':32.0,'negative':-32.0}
 assert g['key_z_mm']==-1.0 and g['M6_screw_z_mm']==3.5
 assert 'equal stiffness' in d['model']['M6_bolt_group'].lower()
def test_no_M6_fastener_grade_capacity_or_release_is_claimed():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('No fastener class' in x for x in d['limitations'])
