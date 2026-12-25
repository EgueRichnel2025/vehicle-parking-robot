import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_root_axial_key_group_demand_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_root_axial_key_group_demand_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_key_group_sweep_covers_all_source_cases_and_three_strength_factors():
 d=read();assert d['status']=='EXTERNAL_AXIAL_KEY_GROUP_REACTION_AND_BEARING_DEMAND_SCREEN_ONLY'
 assert d['sweeps']['source_case_count']==90
 assert d['case_count']==90*4*3==1080
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==1080
def test_four_key_group_reactions_satisfy_force_and_moment_equilibrium():
 d=read();summaries=d['equilibrium_summaries'];assert len(summaries)==90
 assert max(max(abs(s['equilibrium_error_n']['Fx']),abs(s['equilibrium_error_n']['Fy'])) for s in summaries)<1e-8
 assert max(abs(s['equilibrium_torsion_error_nmm']) for s in summaries)<1e-7
 for s in summaries:assert len(s['key_reactions'])==4

def test_critical_high_imbalance_case_redistributes_3000n_and_96000nmm():
 c=read()['critical_case'];assert c['total_axial_force_n']==3000.0
 assert c['torsion_magnitude_nmm']==96000.0
 keys=c['key_reactions']
 assert abs(keys[0]['fx_n']+78.05842056265)<1e-8
 assert abs(keys[2]['fx_n']-1578.05842056265)<1e-8
 assert abs(keys[2]['resultant_n']-1604.1772399124)<1e-8
 assert abs(c['equilibrium_error_n']['Fx'])<1e-9
 assert abs(c['equilibrium_torsion_error_nmm'])<1e-8

def test_key_pocket_and_side_web_demands_follow_actual_proxy_contact_areas():
 d=read();g=d['geometry'];assert abs(g['pocket_axial_face_area_mm2']-25.9)<1e-12
 assert abs(g['pocket_inboard_face_area_mm2']-54.76)<1e-12
 assert abs(g['residual_side_web_strip_area_mm2']-24.4496)<1e-9
 assert abs(g['key_neck_axial_section_mm2']-33.3)<1e-12
 rows=[r for r in d['rows'] if r['rope_tension_per_strand_n']==250 and r['block_reaction_factor']==6 and r['load_imbalance_fraction']==1 and r['imbalance_direction']=='retraction_heavy' and r['key_id']==3 and r['screening_factor']==2]
 assert len(rows)==1;r=rows[0]
 assert abs(r['pocket_axial_face_pressure_mpa']-60.928896546820454)<1e-9
 assert abs(r['required_pocket_axial_bearing_strength_mpa']-121.85779309364091)<1e-8
 assert abs(r['required_side_web_axial_strip_strength_mpa']-129.08664522631452)<1e-8

def test_group_model_records_its_equal_stiffness_and_contact_assumptions():
 d=read();m=d['model'];assert 'Four equal-stiffness keys' in m['equilibrium']
 assert 'full contact' in m['limitations'] if 'limitations' in m else any('full contact' in x for x in d['limitations'])
def test_no_material_allowable_or_structural_release_is_claimed():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('hypothetical sensitivities' in x for x in d['limitations'])
