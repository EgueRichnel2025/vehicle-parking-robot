import csv
import json
import math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1.json'
CSV=ROOT/'simulation/results/compact_v2_mecanum_internal_c93200_actual_mesh_wall_v1.csv'
def report(): return json.loads(REPORT.read_text())
def test_source_scene_hash_is_reconciled_and_unchanged():
 d=report(); assert d['source_scene_unchanged'] is True; assert d['source_scene_sha256_before']==d['source_scene_sha256_after']; assert len(d['source_scene_sha256_before'])==64
 assert d['authorization']['source_scene_modified'] is False

def test_all_72_study_proxy_rollers_and_144_ends_are_audited():
 d=report(); assert d['roller_count']==72; assert d['study_proxy_count']==72; assert d['roller_end_count']==144; assert len(d['ends'])==144
 assert d['mesh_sampling']['total_mesh_vertices']==86400

def test_discrete_ring_sampling_covers_each_max_length_seat():
 m=report()['mesh_sampling']; assert m['axial_ring_count_min']==25 and m['axial_ring_count_max']==25
 assert m['ring_vertex_count_patterns']==[[48,48]]
 assert m['inner_outer_loop_vertex_count_patterns']==[[24,24]]
 assert math.isclose(m['maximum_axial_sampling_interval_mm'],1.09,abs_tol=1e-9)
 assert all(r['sampled_ring_count_within_depth']==8 for r in report()['ends'])

def test_hypothetical_radial_wall_reconciles_to_actual_mesh_endpoint_radii():
 d=report(); s=d['summary']; assert 1.9960 < s['hypothetical_remaining_radial_wall_min_mm'] < 1.9962
 assert 1.9960 < s['hypothetical_remaining_radial_wall_max_mm'] < 1.9962
 assert s['sampled_end_count_below_2_0mm']==144
 assert s['sampled_end_count_below_1_9mm']==0
 for r in d['ends']:
  expected=r['open_end_outer_radius_mm']-d['input_assumption']['hypothetical_seat_radius_mm']
  assert math.isclose(r['hypothetical_remaining_radial_wall_min_mm'],expected,abs_tol=1e-9)

def test_existing_bore_radius_is_reconciled_across_mesh_samples():
 m=report()['mesh_sampling']; assert 4.0441 < m['through_bore_radius_min_mm'] < 4.0443; assert 4.0441 < m['through_bore_radius_max_mm'] < 4.0443

def test_result_is_not_a_boolean_fit_or_strength_approval():
 d=report(); assert d['status']=='READ_ONLY_DISCRETE_MESH_WALL_SCREEN_NOT_CAD_DESIGN_RELEASE'
 assert all(v is False for v in d['authorization'].values())
 assert d['input_assumption']['no_fit_selected'] is True

def test_csv_has_one_row_per_roller_end():
 with CSV.open(newline='') as f: rows=list(csv.DictReader(f))
 assert len(rows)==144
