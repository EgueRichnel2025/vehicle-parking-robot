import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.blend'
BUILD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_rounded_root_flare_study_v2.json'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_rounded_root_flare_vehicle_envelope_v1.json'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_vehicle_envelope_audit_is_tied_to_the_saved_rounded_flare_scene():
    d = read()
    digest = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert digest == d['scene_sha256']
    assert digest == json.loads(BUILD.read_text(encoding='utf-8'))['output_scene_sha256']


def test_all_four_structural_clamp_solids_are_checked_against_fourteen_vehicle_proxies():
    d = read()
    assert len(d['tested_clamp_objects']) == 4
    assert d['candidate_count'] == 14
    assert d['pair_count'] == 56
    assert len(d['results']) == 56
    assert {r['clamp_object'] for r in d['results']} == set(d['tested_clamp_objects'])
    assert {r['vehicle_proxy'] for r in d['results']} == {
        'HOLLOW_SIDE_RAIL | Front | LEFT', 'HOLLOW_SIDE_RAIL | Front | RIGHT',
        'KEEP_OUT_front_engine_sump_guard', 'KEEP_OUT_front_left_lower_arm_inner',
        'KEEP_OUT_front_left_lower_arm_outer', 'KEEP_OUT_front_subframe_center_brace',
        'KEEP_OUT_front_subframe_rear_crossmember', 'KEEP_OUT_front_under_cover_left',
        'KEEP_OUT_front_under_cover_right', 'RAIL_TOP_ACCESS_COVER | Front | -1',
        'RAIL_TOP_ACCESS_COVER | Front | 1', 'SE2025_Front_Lower_Bumper_Lip',
        'SE2025_Lower_Body_With_Wheel_Arches', 'YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1',
    }


def test_no_selected_vehicle_proxy_aabb_overlaps_any_clamp_solid():
    d = read()
    assert d['AABB_overlap_count'] == 0
    assert d['exact_intersection_count'] == 0
    assert d['exact_intersection_count_above_threshold'] == 0
    assert all(not row['AABB_overlap'] for row in d['results'])
    assert all(not row['intersection'] for row in d['results'])
    assert d['all_checks_passed'] is True


def test_nearest_selected_vehicle_proxy_is_108_mm_from_the_upper_cap_in_root_local_x():
    n = read()['nearest_candidate']
    assert n['vehicle_proxy'] == 'YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1'
    assert n['clamp_object'] == 'ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH'
    assert n['separation_vector_mm'] == [108.0, 0.0, 0.0]
    assert n['minimum_AABB_distance_mm'] == 108.0


def test_reported_axis_clearance_gaps_remain_in_millimetres_not_metres_scaled_twice():
    d = read()
    assert d['minimum_positive_AABB_gap_by_axis_mm'] == {'x': 93.0, 'y': 10.6, 'z': 57.5}
    assert max(row['minimum_AABB_distance_mm'] for row in d['results']) < 2000.0


def test_audit_includes_hidden_keepout_and_chassis_proxy_meshes():
    d = read()
    assert d['scope']['hidden_vehicle_keepout_proxies_included'] is True
    assert any(row['hidden_in_viewport'] or row['hidden_in_render'] for row in d['results'])
    assert any('KEEP_OUT_' in row['vehicle_proxy'] for row in d['results'])


def test_selected_proxy_clearance_does_not_claim_complete_vehicle_or_dynamic_yaw_release():
    d = read()
    assert d['authorizations']['selected_proxy_vehicle_envelope_clearance_verified'] is True
    assert d['authorizations']['complete_vehicle_clearance_verified'] is False
    assert d['authorizations']['dynamic_yaw_clearance_verified'] is False
    assert d['authorizations']['loaded_motion_authorized'] is False
