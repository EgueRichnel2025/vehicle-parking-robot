import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_telescope_interference_v1.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_v1_sleeves_interfere_at_both_stowed_end_states():
 d=read();assert d['status']=='M5_CRUSH_SLEEVES_INTERFERE_WITH_MOVING_TELESCOPE'
 assert d['inventory']['exact_boolean_pairs']==40
 assert d['inventory']['collision_pairs']==12
 for frame in (1,241):
  rows=[r for r in d['results'] if r['frame']==frame and r['collision']]
  assert len(rows)==6
  assert sum('STAGE1_OUTER' in r['moving_member'] for r in rows)==4
  assert sum('STAGE2_INNER' in r['moving_member'] for r in rows)==2
def test_v1_all_four_sleeves_hit_outer_stage_and_inner_pair_hit_inner_stage():
 rows=[r for r in read()['results'] if r['collision']]
 for frame in (1,241):
  outer=[r for r in rows if r['frame']==frame and 'STAGE1_OUTER' in r['moving_member']]
  inner=[r for r in rows if r['frame']==frame and 'STAGE2_INNER' in r['moving_member']]
  assert len(outer)==4 and len(inner)==2
  assert all(r['intersection_volume_mm3']>0.001 for r in outer+inner)
def test_v1_mid_cycle_key_states_are_clear():
 assert not [r for r in read()['results'] if r['collision'] and r['frame'] in (61,121,181)]
def test_v1_is_not_authorized_for_loaded_motion_or_manufacture():
 d=read();assert d['authorizations']['loaded_motion_authorized'] is False
 assert d['authorizations']['manufacturing_release_authorized'] is False
