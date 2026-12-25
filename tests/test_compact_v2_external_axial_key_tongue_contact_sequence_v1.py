import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_axial_key_tongue_contact_sequence_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_axial_key_tongue_contact_sequence_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_all_fifteen_nonempty_tongue_contact_subsets_are_swept():
 d=read();assert d['status']=='TONGUE_SUBSET_ENGAGEMENT_RANK_AND_REACTION_SENSITIVITY_ONLY'
 assert len(d['sweeps']['all_nonempty_contact_subsets'])==15
 assert d['sweeps']['case_rows']==180*15==2700
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==2700
def test_single_tongue_contact_is_incompatible_with_all_source_wrenches():
 s=read()['summary_by_active_count']['1']
 assert s['rank_set']==[3]
 assert s['compatible_rows']==0 and s['incompatible_rows']==720
def test_two_tongue_subsets_are_rank_five_and_only_some_wrenches_are_compatible():
 s=read()['summary_by_active_count']['2']
 assert s['rank_set']==[5]
 assert s['compatible_rows']==360 and s['incompatible_rows']==720
 assert s['subset_count']==6
def test_three_or_four_engaged_tongues_can_carry_all_analysed_wrenches():
 d=read();three=d['summary_by_active_count']['3'];four=d['summary_by_active_count']['4']
 assert three['rank_set']==[6] and three['compatible_rows']==720
 assert four['rank_set']==[6] and four['compatible_rows']==180
 assert d['all_four_tongues_baseline']['compatible_rows']==180
def test_four_tongue_baseline_reproduces_the_previous_group_model():
 s=read()['all_four_tongues_baseline']
 assert abs(s['max_reaction_n']-1173.12073658359)<1e-8
 assert abs(s['max_face_bearing_mpa']-169.87850806990863)<1e-8
def test_two_engaged_tongues_can_produce_nearly_fivefold_reaction_and_bearing():
 d=read();w=d['worst_compatible_subset_case']
 assert w['active_tongue_ids']=='1-3' and w['active_count']==2
 assert w['wrench_compatible'] is True and w['equilibrium_rank']==5
 assert abs(w['max_active_tongue_reaction_n']-5823.994937726564)<1e-8
 assert abs(w['max_face_bearing_mpa']-672.3186395938777)<1e-8
 assert w['max_face_bearing_mpa']>3.9*d['all_four_tongues_baseline']['max_face_bearing_mpa']
def test_retraction_heavy_negative_side_two_tongue_subset_is_highly_loaded():
 c=read()['critical_case_retraction_heavy'];g=next(x for x in c['side_results'] if x['side']=='negative' and x['active_tongue_ids']==[1,3])
 assert g['wrench_compatible'] is True
 assert abs(g['max_reaction_n']-5823.994937726564)<1e-8
 assert abs(g['max_face_bearing_mpa']-672.3186395938777)<1e-8
def test_all_full_contact_and_subset_equilibrium_errors_are_reported():
 rows=[r for r in read()['rows'] if r['active_count']==4];assert len(rows)==180
 assert max(r['relative_wrench_residual'] for r in rows)<1e-8
 assert all(r['wrench_compatible'] for r in rows)
def test_contact_sequence_is_a_sensitivity_not_a_prediction_or_release():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('not a predicted assembly sequence' in x for x in d['limitations'])
