import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_root_axial_key_m6_pitch_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_root_axial_key_m6_pitch_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_pitch_sweep_covers_all_nine_pitches_and_90_source_cases():
 d=read();assert d['status']=='M6_CHEEK_BOLT_PITCH_AND_KEY_TRANSFER_DEMAND_SCREEN_ONLY'
 assert d['case_count']==9*90*2*2==3240
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==3240
def test_22mm_is_maximum_pitch_meeting_both_existing_edge_distance_screens():
 d=read();s=d['summary'];assert s['maximum_pitch_meeting_both_1p5d_edge_screens_mm']==22.0
 by={r['pitch_mm']:r for r in s['candidate_results']}
 assert by[22.0]['passes_both_1p5d'] is True
 assert abs(by[22.0]['cheek_edge_distance_mm']-9.0)<1e-12
 assert abs(by[22.0]['strap_hole_edge_distance_mm']-9.75)<1e-12
 assert by[23.0]['passes_both_1p5d'] is False
 assert by[24.0]['passes_nominal_4d_pitch'] is True
 assert by[24.0]['passes_both_1p5d'] is False
def test_pitch_increase_reduces_the_critical_m6_tension_and_shear_demands():
 by={r['pitch_mm']:r for r in read()['summary']['candidate_results']}
 assert by[22.0]['max_bolt_tension_n']<by[20.0]['max_bolt_tension_n']
 assert by[22.0]['max_bolt_shear_n']<by[20.0]['max_bolt_shear_n']
 assert 0.08<read()['summary']['pitch22_reduces_tension_vs_pitch20_fraction']<0.10
def test_four_d_pitch_cannot_fit_current_cheek_and_strap_edge_margins():
 s=read()['summary'];assert s['4d_nominal_pitch_possible_with_current_cheek_and_strap_bounds'] is False
 by={r['pitch_mm']:r for r in s['candidate_results']}
 assert by[24.0]['cheek_edge_distance_mm']==8.0
 assert by[24.0]['strap_hole_edge_distance_mm']==8.75
def test_m6_pitch_screen_remains_a_layout_study_not_a_fastener_release():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert any('strength checks' in x for x in d['limitations'])
