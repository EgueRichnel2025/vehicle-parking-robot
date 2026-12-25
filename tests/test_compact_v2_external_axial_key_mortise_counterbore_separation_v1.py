import csv,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_external_axial_key_mortise_counterbore_separation_v1.json'
CSV=ROOT/'simulation/results/compact_v2_external_axial_key_mortise_counterbore_separation_v1.csv'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_sweep_covers_all_y_offsets_and_headwell_diameters():
 d=read();assert d['status']=='MORTISE_TO_M6_HEADWELL_LAND_AND_HEAD_CLEARANCE_SWEEP_ONLY'
 assert d['case_count']==7*6==42
 with CSV.open(newline='',encoding='utf-8') as f:assert len(list(csv.DictReader(f)))==42
def test_current_v2_has_projected_overlap_between_mortise_and_counterbore():
 r=read()['current_v2_geometry']
 assert r['minimum_land_between_headwell_and_mortise_mm']<0
 assert abs(r['minimum_land_between_headwell_and_mortise_mm']+0.011533305838571373)<1e-9
 assert r['vertical_overlap_between_headwell_and_top_mortise_mm']==1.25
 assert r['head_envelope_fit_without_interference'] is False
def test_shifted_mortise_and_diameter_12_leave_positive_land_and_head_clearance():
 r=read()['candidate_y29p5_d12']
 assert r['tongue_mortise_centre_abs_y_mm']==29.5
 assert r['counterbore_diameter_mm']==12.0
 assert abs(r['minimum_land_between_headwell_and_mortise_mm']-0.5215028942721478)<1e-9
 assert abs(r['head_clearance_if_11p54_across_corners_radial_mm']-0.23)<1e-12
 assert r['meets_0p5mm_land_target'] is True
 assert r['meets_0p5mm_cheek_ligament_target'] is True
 assert r['head_envelope_fit_without_interference'] is True
def test_only_mortise_y_29p5_candidates_meet_both_geometric_filters():
 candidates=read()['candidates'];assert len(candidates)==2
 assert {r['tongue_mortise_centre_abs_y_mm'] for r in candidates}=={29.5}
 assert {r['counterbore_diameter_mm'] for r in candidates}=={11.75,12.0}
def test_tongues_remain_inside_the_external_cheek_width():
 r=read()['candidate_y29p5_d12']
 assert abs(r['inboard_cheek_ligament_mm']-0.5)<1e-12
 assert abs(r['outboard_cheek_ligament_mm']-5.5)<1e-12
def test_sweep_is_not_a_strength_or_manufacturing_release():
 d=read();assert all(v is False for v in d['authorizations'].values())
 assert 'local bearing' in ' '.join(d['limitations'])
