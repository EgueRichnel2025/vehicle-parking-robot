import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_axial_key_v3_tongue_contact_sequence_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_v3_contact_sequence_screen_covers_all_fifteen_subsets_per_side_group():
 d=read();assert d['status']=='TONGUE_SUBSET_ENGAGEMENT_RANK_AND_REACTION_SENSITIVITY_ONLY'
 assert d['sweeps']['case_rows']==180*15==2700
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==2700

def test_v3_contact_sequence_uses_shifted_tongue_positions_and_clearance():
 g=read()['geometry'];assert '±29.5 mm' in g['tongue_positions'] and '±30.5 mm' not in g['tongue_positions']
 assert g['nominal_tongue_to_mortise_clearance_mm']=={'X':0.2,'Y':0.2,'Z':0.125}

def test_v3_active_subset_ranks_are_classified_for_each_contact_count():
 s=read()['summary_by_active_count']
 assert s['1']['rank_set']==[3]
 assert s['2']['rank_set']==[5]
 assert s['3']['rank_set']==[6]
 assert s['4']['rank_set']==[6]
 assert s['1']['compatible_rows']==0
 assert s['3']['compatible_rows']==720 and s['4']['compatible_rows']==180

def test_v3_full_contact_subset_reproduces_full_group_reference():
 d=read();f=d['all_four_tongues_baseline']
 assert f['compatible_rows']==180
 assert f['max_reaction_n']>0 and f['max_face_bearing_mpa']>0

def test_v3_partial_contact_cases_show_concentration_if_subset_is_compatible():
 w=read()['worst_compatible_subset_case']
 assert w['wrench_compatible'] is True
 assert w['active_count'] in (2,3,4)
 assert w['max_active_tongue_reaction_n']>=read()['all_four_tongues_baseline']['max_reaction_n']

def test_v3_partial_contact_analysis_is_not_a_predicted_assembly_sequence_or_release():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('not a predicted assembly sequence' in x for x in d['limitations'])
