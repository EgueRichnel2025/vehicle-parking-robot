import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_vehicle_envelope_v3.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_v3_cap_is_clear_of_all_fourteen_selected_front_vehicle_proxies():
 d=read();assert d['candidate_count']==14 and d['overlap_count']==0
 assert all(not r['AABB_overlap'] for r in d['results'])
def test_hidden_front_keepout_proxies_are_included():
 d=read();assert d['scope']['hidden_vehicle_keepout_proxies_are_included'] is True
 names={x['object'] for x in d['results']}
 assert 'KEEP_OUT_front_subframe_center_brace' in names
 assert 'KEEP_OUT_front_subframe_rear_crossmember' in names
 assert 'SE2025_Lower_Body_With_Wheel_Arches' in names
def test_aabb_report_is_not_a_complete_vehicle_or_yaw_clearance_claim():
 a=read()['authorizations']
 assert a['selected_proxy_vehicle_envelope_clearance_verified'] is True
 assert a['complete_vehicle_clearance_verified'] is False
 assert a['dynamic_yaw_clearance_verified'] is False
 assert a['manufacturing_release_authorized'] is False
