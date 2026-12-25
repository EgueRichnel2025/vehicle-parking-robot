import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / 'cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.blend'
BUILD = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_cap_tapered_root_flare_study_v1.json'
REPORT = ROOT / 'cad/reports/robot/compact_v2_external_axial_key_tapered_root_flare_vehicle_envelope_v1.json'


def read():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_vehicle_envelope_audit_matches_the_saved_sharp_flare_scene():
    d = read()
    digest = hashlib.sha256(SCENE.read_bytes()).hexdigest()
    assert digest == d['scene_sha256']
    assert digest == json.loads(BUILD.read_text(encoding='utf-8'))['output_scene_sha256']


def test_all_four_clamp_solids_are_screened_against_fourteen_vehicle_proxies():
    d = read()
    assert len(d['clamp_objects']) == 4
    assert d['candidate_count'] == 14
    assert d['pair_count'] == 56
    assert len(d['results']) == 56
    assert {r['clamp_object'] for r in d['results']} == set(d['clamp_objects'])
    assert len({r['vehicle_proxy'] for r in d['results']}) == 14


def test_selected_vehicle_proxy_aabbs_are_all_disjoint():
    d = read()
    assert d['AABB_overlap_count'] == 0
    assert d['overlaps'] == []
    assert all(not row['AABB_overlap'] for row in d['results'])
    assert d['all_checks_passed'] is True
    assert all(d['checks'].values())


def test_nearest_vehicle_proxy_remains_the_front_yaw_bearing_housing():
    n = read()['nearest_candidate']
    assert n['vehicle_proxy'] == 'YAW_BEARING_HOUSING_BODY | Front | sx-1 sy-1'
    assert n['clamp_object'] == 'ROOT_CLAMP_UPPER_CAP_AND_LATERAL_BRIDGE_MONOLITH'
    assert n['minimum_AABB_distance_mm'] == 108.0
    assert n['separation_vector_mm'] == [108.0, 0.0, 0.0]


def test_axis_gap_values_are_positive_and_remain_millimetres():
    d = read()
    gaps = d['minimum_positive_AABB_gap_by_axis_mm']
    assert set(gaps) == {'x', 'y', 'z'}
    assert all(value > 0 for value in gaps.values())
    assert all(row['minimum_AABB_distance_mm'] < 2000 for row in d['results'])


def test_hidden_keepout_proxies_are_included_in_vehicle_envelope_screen():
    d = read()
    assert any(row['hidden_in_viewport'] or row['hidden_in_render'] for row in d['results'])
    assert any('KEEP_OUT_' in row['vehicle_proxy'] for row in d['results'])


def test_audit_does_not_claim_complete_vehicle_or_dynamic_yaw_clearance():
    a = read()['authorizations']
    assert a['selected_proxy_clearance_verified'] is True
    assert a['complete_vehicle_clearance_verified'] is False
    assert a['dynamic_yaw_verified'] is False
    assert a['loaded_motion_authorized'] is False
