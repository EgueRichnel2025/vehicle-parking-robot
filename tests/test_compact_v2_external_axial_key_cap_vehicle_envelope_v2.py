import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'cad/reports/robot/compact_v2_external_axial_key_cap_vehicle_envelope_v2.json'
def read():return json.loads(REPORT.read_text(encoding='utf-8'))
def test_selected_front_vehicle_proxy_inventory_has_no_aabb_overlap():
 d=read();assert d['status']=='V2_UPPER_CAP_CLEAR_OF_SELECTED_VEHICLE_PROXY_ENVELOPES'
 assert d['candidate_count']==14 and d['overlap_count']==0
 assert all(not r['AABB_overlap'] for r in d['results'])
def test_minimum_clearance_is_reported_to_nearest_selected_proxy():
 d=read();n=d['nearest_candidate']
 assert n['object']=='YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1'
 assert abs(n['minimum_AABB_distance_mm']-108.0)<1e-9
 assert d['minimum_AABB_distance_to_selected_vehicle_proxy_mm']==108.0
def test_axis_clearances_are_positive_and_derived_only_where_separated():
 g=read()['minimum_positive_AABB_gap_by_axis_mm']
 assert g=={'x':93.0,'y':14.0,'z':57.5}
def test_hidden_keepout_geometry_is_included_in_the_audit():
 d=read();assert d['scope']['hidden_vehicle_keepout_proxies_are_included'] is True
 names={r['object'] for r in d['results']}
 assert 'KEEP_OUT_front_subframe_center_brace' in names
 assert 'KEEP_OUT_front_subframe_rear_crossmember' in names
 assert 'SE2025_Lower_Body_With_Wheel_Arches' in names
def test_report_does_not_claim_complete_vehicle_or_yaw_release():
 a=read()['authorizations']
 assert a['selected_proxy_vehicle_envelope_clearance_verified'] is True
 assert a['complete_vehicle_clearance_verified'] is False
 assert a['dynamic_yaw_clearance_verified'] is False
 assert a['manufacturing_release_authorized'] is False
