import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_distal_reeving_m5_crush_sleeve_telescope_interference_v2.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_v2_bore_change_does_not_remove_sleeve_outer_envelope_collisions():
 d=read();assert d['status']=='M5_CRUSH_SLEEVES_INTERFERE_WITH_MOVING_TELESCOPE'
 assert d['inventory']['exact_boolean_pairs']==40
 assert d['inventory']['collision_pairs']==12
 assert {x['frame'] for x in d['collision_summary']}=={1,241}
def test_v2_has_the_same_six_colliding_sleeves_per_stowed_state():
 rows=[r for r in read()['results'] if r['collision']]
 for frame in (1,241):
  at=[r for r in rows if r['frame']==frame]
  assert len(at)==6
  assert sum('STAGE1_OUTER' in r['moving_member'] for r in at)==4
  assert sum('STAGE2_INNER' in r['moving_member'] for r in at)==2
def test_v2_remains_study_only():
 d=read();assert d['authorizations']['loaded_motion_authorized'] is False
 assert d['authorizations']['manufacturing_release_authorized'] is False
