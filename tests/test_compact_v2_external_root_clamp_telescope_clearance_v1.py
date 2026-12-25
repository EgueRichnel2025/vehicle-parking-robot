import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_external_root_clamp_telescope_clearance_v1.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_external_root_clamp_is_collision_free_at_all_five_key_states():
 d=read();assert d['status']=='EXTERNAL_ROOT_CLAMP_CLEAR_OF_MOVING_TELESCOPE_AT_SAMPLED_STATES'
 assert d['inventory']['external_root_clamp_meshes']==20
 assert d['inventory']['exact_boolean_pairs']==200
 assert d['inventory']['collision_pairs']==0
 assert all(x['collision_pair_count']==0 for x in d['frame_summary'])
def test_external_clamp_clearance_screen_covers_both_telescopic_stages():
 d=read();stages={r['moving_stage'] for r in d['results']}
 assert len(stages)==2
 assert all(r['intersection_volume_mm3']==0.0 for r in d['results'])
def test_external_clamp_is_only_a_packaging_direction_not_a_positive_stop():
 d=read();assert d['authorizations']['external_clamp_packaging_compatible_at_sampled_states'] is True
 assert d['authorizations']['positive_axial_retention_designed'] is False
 assert d['authorizations']['manufacturing_release_authorized'] is False
