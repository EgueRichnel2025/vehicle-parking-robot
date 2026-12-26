import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_root_m5_fastener_telescope_interference_v1.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_existing_m5_root_bolt_shanks_collide_with_telescopic_stages():
 d=read();assert d['status']=='ROOT_M5_FASTENERS_INTERFERE_WITH_TELESCOPE'
 assert d['inventory']['ROOT_M5_BOLT_SHAFT']==4
 assert d['inventory']['ROOT_M5_HEAD']==4 and d['inventory']['ROOT_M5_NUT']==4
 assert d['inventory']['exact_boolean_pairs']==120
 assert d['inventory']['collision_pairs']==12
def test_all_four_m5_shafts_hit_stage1_and_two_hit_stage2_when_stowed():
 rows=[r for r in read()['results'] if r['collision']]
 for frame in (1,241):
  at=[r for r in rows if r['frame']==frame]
  assert len(at)==6
  assert sum(r['category']=='ROOT_M5_BOLT_SHAFT' and 'STAGE1_OUTER' in r['moving_stage'] for r in at)==4
  assert sum(r['category']=='ROOT_M5_BOLT_SHAFT' and 'STAGE2_INNER' in r['moving_stage'] for r in at)==2
def test_m5_heads_and_nuts_do_not_account_for_the_collision():
 assert not [r for r in read()['results'] if r['collision'] and r['category']!='ROOT_M5_BOLT_SHAFT']
def test_root_m5_through_bolt_path_is_not_telescope_compatible():
 d=read();assert d['authorizations']['current_root_m5_through_bolt_path_telescope_compatible'] is False
 assert d['authorizations']['loaded_motion_authorized'] is False
